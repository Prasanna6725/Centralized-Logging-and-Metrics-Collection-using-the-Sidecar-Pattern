#!/usr/bin/env python3
import os
from collections import deque
from flask import Flask, jsonify, request

app = Flask(__name__)

# Store last 10 logs in memory
logs_buffer = deque(maxlen=10)

@app.route("/health", methods=["GET"])
def health():
    """Health check endpoint"""
    return jsonify({"status": "healthy", "service": "log-aggregator"}), 200

@app.route("/logs", methods=["POST"])
def receive_logs():
    """Receive logs from sidecars"""
    try:
        log_entry = request.get_json()
        
        if not log_entry:
            return jsonify({"error": "Invalid JSON"}), 400
        
        # Validate required fields
        required_fields = ["level", "message", "timestamp", "service_name", "environment"]
        if not all(field in log_entry for field in required_fields):
            return jsonify({"error": "Missing required fields"}), 400
        
        # Store in buffer
        logs_buffer.append(log_entry)
        
        # Print to stdout for visibility
        print(f"[{log_entry['service_name']}] [{log_entry['level'].upper()}] {log_entry['message']}")
        
        # Return 202 Accepted
        return jsonify({"status": "accepted"}), 202
    except Exception as e:
        print(f"Error receiving log: {e}")
        return jsonify({"error": str(e)}), 400

@app.route("/logs", methods=["GET"])
def get_logs():
    """Retrieve last 10 logs"""
    return jsonify(list(logs_buffer)), 200

@app.route("/", methods=["GET"])
def root():
    """Root endpoint"""
    return jsonify({
        "service": "log-aggregator",
        "endpoints": {
            "/health": "GET - Health check",
            "/logs": "POST - Receive logs",
            "/logs": "GET - Get last 10 logs"
        }
    }), 200

if __name__ == "__main__":
    port = int(os.environ.get("LOG_AGGREGATOR_PORT", 8080))
    print(f"Log aggregator started on port {port}")
    app.run(host="0.0.0.0", port=port, debug=False)
