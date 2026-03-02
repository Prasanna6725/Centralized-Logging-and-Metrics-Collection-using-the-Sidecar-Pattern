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
SERVICE_NAME = os.environ.get("SERVICE_NAME", "order-service")
SERVICE_PORT = int(os.environ.get("ORDER_SERVICE_PORT", 3003))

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

@app.route("/orders", methods=["GET"])
def get_orders():
    """Get list of mock orders"""
    write_log("info", "Get orders endpoint called")
    orders = [
        {"id": 1, "user_id": 1, "product_id": 1, "quantity": 1, "total": 999.99},
        {"id": 2, "user_id": 2, "product_id": 2, "quantity": 2, "total": 59.98},
        {"id": 3, "user_id": 1, "product_id": 3, "quantity": 1, "total": 79.99}
    ]
    return jsonify(orders), 200

@app.route("/orders/<int:order_id>", methods=["GET"])
def get_order(order_id):
    """Get a specific order"""
    write_log("info", f"Get order {order_id} endpoint called")
    orders = {
        1: {"id": 1, "user_id": 1, "product_id": 1, "quantity": 1, "total": 999.99},
        2: {"id": 2, "user_id": 2, "product_id": 2, "quantity": 2, "total": 59.98},
        3: {"id": 3, "user_id": 1, "product_id": 3, "quantity": 1, "total": 79.99}
    }
    order = orders.get(order_id)
    if order:
        return jsonify(order), 200
    write_log("error", f"Order {order_id} not found")
    return jsonify({"error": "Order not found"}), 404

@app.route("/orders", methods=["POST"])
def create_order():
    """Create a new order"""
    write_log("info", "Create order endpoint called")
    data = request.get_json()
    if not data or "user_id" not in data or "product_id" not in data:
        write_log("error", "Invalid order data")
        return jsonify({"error": "Invalid data"}), 400
    order = {
        "id": 99,
        "user_id": data["user_id"],
        "product_id": data["product_id"],
        "quantity": data.get("quantity", 1),
        "total": data.get("total", 0.0)
    }
    write_log("info", f"Order created for user {order['user_id']}")
    return jsonify(order), 201

if __name__ == "__main__":
    write_log("info", f"{SERVICE_NAME} started on port {SERVICE_PORT}")
    app.run(host="0.0.0.0", port=SERVICE_PORT, debug=False)
