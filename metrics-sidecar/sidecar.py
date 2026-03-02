#!/usr/bin/env python3
import os
import time
import requests
import threading
from flask import Flask, Response

app = Flask(__name__)

SERVICE_NAME = os.environ.get("SERVICE_NAME", "unknown-service")
ENVIRONMENT = os.environ.get("ENVIRONMENT", "development")
APP_METRICS_URL = os.environ.get("APP_METRICS_URL", "http://localhost:3001/metrics")
METRICS_PORT = int(os.environ.get("METRICS_SIDECAR_PORT", 9100))

# Store current metrics
current_metrics = ""
metrics_lock = threading.Lock()

def add_labels_to_metric_line(line, service_name, environment):
    """Add service_name and environment labels to a metric line"""
    if not line or line.startswith("#"):
        return line
    
    # Parse the metric line
    if "{" in line and "}" in line:
        # Has existing labels: metric_name{label1="value1",...} value
        parts = line.split("}")
        metric_part = parts[0] + "}"
        value_part = parts[1]
        
        # Insert labels before closing brace
        insert_pos = metric_part.rfind("}")
        new_metric = (
            metric_part[:insert_pos] + 
            f',service_name="{service_name}",environment="{environment}"' + 
            metric_part[insert_pos:]
        )
        return new_metric + value_part
    elif "{" not in line and "}" not in line:
        # No labels: metric_name value
        parts = line.split()
        if len(parts) >= 2:
            metric_name = parts[0]
            value = " ".join(parts[1:])
            return f'{metric_name}{{service_name="{service_name}",environment="{environment}"}} {value}'
    
    return line

def scrape_app_metrics():
    """Periodically scrape application metrics and enrich them"""
    global current_metrics
    
    while True:
        try:
            response = requests.get(APP_METRICS_URL, timeout=5)
            if response.status_code == 200:
                raw_metrics = response.text
                
                # Enrich metrics with labels
                enriched_lines = []
                for line in raw_metrics.split("\n"):
                    if line.startswith("#"):
                        enriched_lines.append(line)
                    elif line.strip():
                        enriched_lines.append(add_labels_to_metric_line(line, SERVICE_NAME, ENVIRONMENT))
                    else:
                        enriched_lines.append(line)
                
                enriched_metrics = "\n".join(enriched_lines)
                
                with metrics_lock:
                    current_metrics = enriched_metrics
                
                print(f"Metrics scraped and enriched from {APP_METRICS_URL}")
            else:
                print(f"Failed to scrape metrics: {response.status_code}")
        except Exception as e:
            print(f"Error scraping metrics: {e}")
        
        # Scrape every 15 seconds
        time.sleep(15)

@app.route("/metrics", methods=["GET"])
def metrics_endpoint():
    """Expose enriched metrics"""
    with metrics_lock:
        return Response(current_metrics, mimetype="text/plain")

def run_flask():
    """Run Flask server"""
    app.run(host="0.0.0.0", port=METRICS_PORT, debug=False, use_reloader=False)

if __name__ == "__main__":
    print(f"Metrics sidecar started for {SERVICE_NAME}")
    print(f"Listening on port {METRICS_PORT}")
    print(f"Scraping metrics from {APP_METRICS_URL}")
    
    # Start metrics scraper in background thread
    scraper_thread = threading.Thread(target=scrape_app_metrics, daemon=True)
    scraper_thread.start()
    
    # Run Flask app in main thread
    run_flask()
