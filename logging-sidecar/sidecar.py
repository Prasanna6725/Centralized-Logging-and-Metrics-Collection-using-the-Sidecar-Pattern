#!/usr/bin/env python3
import os
import time
import json
import requests
from pathlib import Path

LOG_DIR = "/var/log/app"
LOG_FILE = os.path.join(LOG_DIR, "app.log")
LOG_AGGREGATOR_URL = os.environ.get("LOG_AGGREGATOR_URL", "http://log-aggregator:8080/logs")
SERVICE_NAME = os.environ.get("SERVICE_NAME", "unknown-service")
ENVIRONMENT = os.environ.get("ENVIRONMENT", "development")

def wait_for_log_file(timeout=30):
    """Wait for log file to be created"""
    start_time = time.time()
    while time.time() - start_time < timeout:
        if os.path.exists(LOG_FILE):
            print(f"Log file found at {LOG_FILE}")
            return True
        time.sleep(1)
    print(f"Log file not found after {timeout} seconds")
    return False

def tail_file(file_path, check_interval=0.5):
    """Tail a file and yield new lines"""
    with open(file_path, 'r') as file:
        # Start at end of file
        file.seek(0, 2)
        
        while True:
            line = file.readline()
            if line:
                yield line.rstrip('\n') if line.endswith('\n') else line
            else:
                time.sleep(check_interval)

def send_log_to_aggregator(log_entry):
    """Send enriched log entry to aggregator"""
    try:
        enriched_log = {
            **log_entry,
            "service_name": SERVICE_NAME,
            "environment": ENVIRONMENT
        }
        
        response = requests.post(
            LOG_AGGREGATOR_URL,
            json=enriched_log,
            timeout=5
        )
        
        if response.status_code == 202:
            print(f"Log sent successfully: {log_entry.get('message', 'N/A')}")
        else:
            print(f"Failed to send log: {response.status_code}")
    except Exception as e:
        print(f"Error sending log to aggregator: {e}")

def main():
    print(f"Logging sidecar started for {SERVICE_NAME}")
    print(f"Log aggregator URL: {LOG_AGGREGATOR_URL}")
    print(f"Environment: {ENVIRONMENT}")
    
    if not wait_for_log_file():
        print("Timeout waiting for log file, continuing anyway...")
    
    time.sleep(2)  # Give the app a moment to start
    
    try:
        for line in tail_file(LOG_FILE):
            if not line.strip():
                continue
            
            try:
                log_entry = json.loads(line)
                send_log_to_aggregator(log_entry)
            except json.JSONDecodeError as e:
                print(f"Failed to parse log line as JSON: {line}")
                print(f"Error: {e}")
            except Exception as e:
                print(f"Unexpected error processing log: {e}")
    except FileNotFoundError:
        print(f"Log file not found: {LOG_FILE}")
        # Keep sidecar running even if file doesn't exist yet
        time.sleep(5)
        main()
    except KeyboardInterrupt:
        print("Logging sidecar shutting down")

if __name__ == "__main__":
    main()
