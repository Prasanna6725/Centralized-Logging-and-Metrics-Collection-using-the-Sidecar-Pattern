#!/usr/bin/env python3
import os
import json
from datetime import datetime
from pathlib import Path
import logging
from flask import Flask, jsonify, request

app = Flask(__name__)

# Configuration
LOG_DIR = "/var/log/app"
LOG_FILE = os.path.join(LOG_DIR, "app.log")
SERVICE_NAME = os.environ.get("SERVICE_NAME", "product-service")
SERVICE_PORT = int(os.environ.get("PRODUCT_SERVICE_PORT", 3002))

# Metrics
metrics = {
    "http_requests_total": {"GET": 0, "POST": 0, "PUT": 0, "DELETE": 0},
    "active_connections": 0,
    "request_duration_seconds": 0.0
}

# Ensure log directory exists
Path(LOG_DIR).mkdir(parents=True, exist_ok=True)

def write_log(level, message):
    """Write structured log to file in JSON format"""
    log_entry = {
        "level": level,
        "message": message,
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }
    try:
        with open(LOG_FILE, "a") as f:
            f.write(json.dumps(log_entry) + "\n")
    except Exception as e:
        print(f"Error writing to log file: {e}")

@app.before_request
def before_request():
    """Track request metrics"""
    method = request.method
    if method in metrics["http_requests_total"]:
        metrics["http_requests_total"][method] += 1
    metrics["active_connections"] += 1
    write_log("info", f"{method} {request.path} started")

@app.after_request
def after_request(response):
    """Clear active connection"""
    metrics["active_connections"] -= 1
    write_log("info", f"Response status: {response.status_code}")
    return response

@app.route("/health", methods=["GET"])
def health():
    """Health check endpoint"""
    write_log("info", "Health check received")
    return jsonify({"status": "healthy", "service": SERVICE_NAME}), 200

@app.route("/metrics", methods=["GET"])
def metrics_endpoint():
    """Prometheus-compatible metrics endpoint"""
    write_log("info", "Metrics endpoint queried")
    
    # Build Prometheus format metrics
    metrics_text = "# HELP http_requests_total The total number of HTTP requests.\n"
    metrics_text += "# TYPE http_requests_total counter\n"
    
    for method, count in metrics["http_requests_total"].items():
        metrics_text += f'http_requests_total{{method="{method}"}} {count}\n'
    
    metrics_text += "# HELP active_connections The number of active connections.\n"
    metrics_text += "# TYPE active_connections gauge\n"
    metrics_text += f'active_connections {metrics["active_connections"]}\n'
    
    response = app.response_class(
        response=metrics_text,
        status=200,
        mimetype="text/plain"
    )
    return response

@app.route("/products", methods=["GET"])
def get_products():
    """Get list of mock products"""
    write_log("info", "Get products endpoint called")
    products = [
        {"id": 1, "name": "Laptop", "price": 999.99},
        {"id": 2, "name": "Mouse", "price": 29.99},
        {"id": 3, "name": "Keyboard", "price": 79.99}
    ]
    return jsonify(products), 200

@app.route("/products/<int:product_id>", methods=["GET"])
def get_product(product_id):
    """Get a specific product"""
    write_log("info", f"Get product {product_id} endpoint called")
    products = {
        1: {"id": 1, "name": "Laptop", "price": 999.99},
        2: {"id": 2, "name": "Mouse", "price": 29.99},
        3: {"id": 3, "name": "Keyboard", "price": 79.99}
    }
    product = products.get(product_id)
    if product:
        return jsonify(product), 200
    write_log("error", f"Product {product_id} not found")
    return jsonify({"error": "Product not found"}), 404

@app.route("/products", methods=["POST"])
def create_product():
    """Create a new product"""
    write_log("info", "Create product endpoint called")
    data = request.get_json()
    if not data or "name" not in data or "price" not in data:
        write_log("error", "Invalid product data")
        return jsonify({"error": "Invalid data"}), 400
    product = {"id": 99, "name": data["name"], "price": data["price"]}
    write_log("info", f"Product created: {product['name']}")
    return jsonify(product), 201

if __name__ == "__main__":
    write_log("info", f"{SERVICE_NAME} started on port {SERVICE_PORT}")
    app.run(host="0.0.0.0", port=SERVICE_PORT, debug=False)
