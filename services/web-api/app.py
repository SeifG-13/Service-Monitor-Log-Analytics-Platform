#!/usr/bin/env python3
"""
Simulated Web API Service
Generates realistic logs, metrics, and occasional errors for monitoring demo
"""

import os
import json
import random
import time
import logging
from datetime import datetime
from flask import Flask, jsonify, request
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST

# Configuration
SERVICE_NAME = os.getenv('SERVICE_NAME', 'web-api')
LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
PORT = 8080

# Flask app
app = Flask(__name__)

# Setup structured logging
class JSONFormatter(logging.Formatter):
    def format(self, record):
        log_record = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "level": record.levelname,
            "service": SERVICE_NAME,
            "message": record.getMessage(),
            "logger": record.name
        }
        if hasattr(record, 'extra'):
            log_record.update(record.extra)
        return json.dumps(log_record)

# Configure logging
logger = logging.getLogger(SERVICE_NAME)
logger.setLevel(getattr(logging, LOG_LEVEL))
handler = logging.StreamHandler()
handler.setFormatter(JSONFormatter())
logger.addHandler(handler)

# File handler for log collection
file_handler = logging.FileHandler(f'/var/log/services/{SERVICE_NAME}.log')
file_handler.setFormatter(JSONFormatter())
logger.addHandler(file_handler)

# Prometheus metrics
REQUEST_COUNT = Counter('http_requests_total', 'Total HTTP requests', ['method', 'endpoint', 'status'])
REQUEST_LATENCY = Histogram('http_request_duration_seconds', 'HTTP request latency', ['endpoint'])
ACTIVE_REQUESTS = Gauge('http_active_requests', 'Number of active requests')
ERROR_COUNT = Counter('http_errors_total', 'Total HTTP errors', ['error_type'])
SERVICE_UP = Gauge('service_up', 'Service health status')
SERVICE_UP.set(1)

# Simulated data
USERS = [f"user_{i}" for i in range(1, 101)]
ENDPOINTS_LATENCY = {
    '/api/users': (0.05, 0.2),
    '/api/products': (0.1, 0.5),
    '/api/orders': (0.2, 1.0),
    '/api/search': (0.3, 1.5),
}

@app.route('/health')
def health():
    """Health check endpoint"""
    # Simulate occasional health issues (2% chance)
    if random.random() < 0.02:
        SERVICE_UP.set(0)
        logger.warning("Health check degraded", extra={"status": "degraded"})
        return jsonify({"status": "degraded", "service": SERVICE_NAME}), 503
    
    SERVICE_UP.set(1)
    return jsonify({
        "status": "healthy",
        "service": SERVICE_NAME,
        "timestamp": datetime.utcnow().isoformat(),
        "uptime_seconds": time.time() - START_TIME
    })

@app.route('/metrics')
def metrics():
    """Prometheus metrics endpoint"""
    return generate_latest(), 200, {'Content-Type': CONTENT_TYPE_LATEST}

@app.route('/api/users', methods=['GET'])
def get_users():
    """Simulated users endpoint"""
    return simulate_request('/api/users', lambda: {
        "users": random.sample(USERS, min(10, len(USERS))),
        "total": len(USERS)
    })

@app.route('/api/users/<user_id>', methods=['GET'])
def get_user(user_id):
    """Get specific user"""
    return simulate_request('/api/users', lambda: {
        "id": user_id,
        "name": f"User {user_id}",
        "email": f"user{user_id}@example.com",
        "status": "active"
    })

@app.route('/api/products', methods=['GET'])
def get_products():
    """Simulated products endpoint"""
    return simulate_request('/api/products', lambda: {
        "products": [{"id": i, "name": f"Product {i}"} for i in range(1, 11)],
        "total": 100
    })

@app.route('/api/orders', methods=['GET', 'POST'])
def orders():
    """Simulated orders endpoint"""
    if request.method == 'POST':
        return simulate_request('/api/orders', lambda: {
            "order_id": f"ORD-{random.randint(10000, 99999)}",
            "status": "created"
        }, method='POST')
    return simulate_request('/api/orders', lambda: {
        "orders": [{"id": f"ORD-{i}", "status": "completed"} for i in range(1, 6)]
    })

@app.route('/api/search', methods=['GET'])
def search():
    """Simulated search endpoint (slower)"""
    query = request.args.get('q', 'default')
    return simulate_request('/api/search', lambda: {
        "query": query,
        "results": random.randint(0, 100),
        "items": []
    })

def simulate_request(endpoint, response_fn, method='GET'):
    """Simulate realistic request behavior with latency and errors"""
    ACTIVE_REQUESTS.inc()
    start_time = time.time()
    
    try:
        # Simulate latency
        min_lat, max_lat = ENDPOINTS_LATENCY.get(endpoint, (0.1, 0.5))
        latency = random.uniform(min_lat, max_lat)
        time.sleep(latency)
        
        # Simulate errors (5% chance)
        if random.random() < 0.05:
            error_types = ['timeout', 'database_error', 'validation_error', 'internal_error']
            error_type = random.choice(error_types)
            ERROR_COUNT.labels(error_type=error_type).inc()
            REQUEST_COUNT.labels(method=method, endpoint=endpoint, status='500').inc()
            
            logger.error(f"Request failed: {error_type}", extra={
                "endpoint": endpoint,
                "method": method,
                "error_type": error_type,
                "latency_ms": int(latency * 1000)
            })
            
            return jsonify({"error": error_type, "message": f"Simulated {error_type}"}), 500
        
        # Success response
        response = response_fn()
        REQUEST_COUNT.labels(method=method, endpoint=endpoint, status='200').inc()
        
        logger.info(f"Request completed: {endpoint}", extra={
            "endpoint": endpoint,
            "method": method,
            "status": 200,
            "latency_ms": int(latency * 1000)
        })
        
        return jsonify(response)
        
    finally:
        REQUEST_LATENCY.labels(endpoint=endpoint).observe(time.time() - start_time)
        ACTIVE_REQUESTS.dec()

@app.route('/')
def root():
    """Root endpoint"""
    return jsonify({
        "service": SERVICE_NAME,
        "version": "1.0.0",
        "endpoints": ["/health", "/metrics", "/api/users", "/api/products", "/api/orders", "/api/search"]
    })

# Background log generator
def generate_background_logs():
    """Generate random background activity logs"""
    import threading
    
    def log_generator():
        activities = [
            ("Cache hit for session", "DEBUG"),
            ("User authentication successful", "INFO"),
            ("Rate limit check passed", "DEBUG"),
            ("Database connection pool healthy", "INFO"),
            ("Scheduled cleanup task completed", "INFO"),
            ("Memory usage within threshold", "DEBUG"),
            ("SSL certificate valid", "INFO"),
            ("Slow query detected", "WARN"),
            ("Connection timeout to external service", "WARN"),
            ("Retry attempt for failed request", "WARN"),
        ]
        
        while True:
            time.sleep(random.uniform(5, 30))
            activity, level = random.choice(activities)
            log_fn = getattr(logger, level.lower())
            log_fn(activity, extra={"activity_type": "background"})
    
    thread = threading.Thread(target=log_generator, daemon=True)
    thread.start()

START_TIME = time.time()

if __name__ == '__main__':
    logger.info(f"Starting {SERVICE_NAME} on port {PORT}")
    generate_background_logs()
    app.run(host='0.0.0.0', port=PORT, threaded=True)
