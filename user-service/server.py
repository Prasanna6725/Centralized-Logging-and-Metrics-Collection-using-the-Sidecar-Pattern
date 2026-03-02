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
SERVICE_NAME = os.environ.get("SERVICE_NAME", "user-service")
SERVICE_PORT = int(os.environ.get("USER_SERVICE_PORT", 3001))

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

@app.route("/users", methods=["GET"])
def get_users():
    """Get list of mock users"""
    write_log("info", "Get users endpoint called")
    users = [
        {"id": 1, "name": "Alice", "email": "alice@example.com"},
        {"id": 2, "name": "Bob", "email": "bob@example.com"},
        {"id": 3, "name": "Charlie", "email": "charlie@example.com"}
    ]
    return jsonify(users), 200

@app.route("/users/<int:user_id>", methods=["GET"])
def get_user(user_id):
    """Get a specific user"""
    write_log("info", f"Get user {user_id} endpoint called")
    users = {
        1: {"id": 1, "name": "Alice", "email": "alice@example.com"},
        2: {"id": 2, "name": "Bob", "email": "bob@example.com"},
        3: {"id": 3, "name": "Charlie", "email": "charlie@example.com"}
    }
    user = users.get(user_id)
    if user:
        return jsonify(user), 200
    write_log("error", f"User {user_id} not found")
    return jsonify({"error": "User not found"}), 404

@app.route("/users", methods=["POST"])
def create_user():
    """Create a new user"""
    write_log("info", "Create user endpoint called")
    data = request.get_json()
    if not data or "name" not in data:
        write_log("error", "Invalid user data")
        return jsonify({"error": "Invalid data"}), 400
    user = {"id": 99, "name": data["name"], "email": data.get("email", "unknown@example.com")}
    write_log("info", f"User created: {user['name']}")
    return jsonify(user), 201

if __name__ == "__main__":
    write_log("info", f"{SERVICE_NAME} started on port {SERVICE_PORT}")
    app.run(host="0.0.0.0", port=SERVICE_PORT, debug=False)
