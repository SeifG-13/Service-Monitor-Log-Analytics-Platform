#!/usr/bin/env python3
"""
Simulated Database Service
Simulates database operations with realistic metrics and logs
"""

import os
import json
import random
import time
import logging
from datetime import datetime
from flask import Flask, jsonify, request
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST

SERVICE_NAME = os.getenv('SERVICE_NAME', 'database-service')
LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
PORT = 8081

app = Flask(__name__)

# Structured logging
class JSONFormatter(logging.Formatter):
    def format(self, record):
        return json.dumps({
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "level": record.levelname,
            "service": SERVICE_NAME,
            "message": record.getMessage(),
            "logger": record.name,
            **(getattr(record, 'extra', {}))
        })

logger = logging.getLogger(SERVICE_NAME)
logger.setLevel(getattr(logging, LOG_LEVEL))
handler = logging.StreamHandler()
handler.setFormatter(JSONFormatter())
logger.addHandler(handler)

file_handler = logging.FileHandler(f'/var/log/services/{SERVICE_NAME}.log')
file_handler.setFormatter(JSONFormatter())
logger.addHandler(file_handler)

# Prometheus metrics
QUERY_COUNT = Counter('db_queries_total', 'Total database queries', ['operation', 'table'])
QUERY_LATENCY = Histogram('db_query_duration_seconds', 'Query execution time', ['operation'])
CONNECTION_POOL = Gauge('db_connection_pool_size', 'Database connection pool size')
ACTIVE_CONNECTIONS = Gauge('db_active_connections', 'Active database connections')
QUERY_ERRORS = Counter('db_query_errors_total', 'Database query errors', ['error_type'])
SERVICE_UP = Gauge('service_up', 'Service health status')

# Simulate connection pool
CONNECTION_POOL.set(20)
ACTIVE_CONNECTIONS.set(5)
SERVICE_UP.set(1)

TABLES = ['users', 'orders', 'products', 'sessions', 'logs', 'metrics']
OPERATIONS = ['SELECT', 'INSERT', 'UPDATE', 'DELETE']

@app.route('/health')
def health():
    # Simulate occasional connection issues
    if random.random() < 0.03:
        SERVICE_UP.set(0)
        logger.error("Database connection pool exhausted", extra={"pool_size": 0})
        return jsonify({"status": "unhealthy", "reason": "connection_pool_exhausted"}), 503
    
    SERVICE_UP.set(1)
    return jsonify({
        "status": "healthy",
        "service": SERVICE_NAME,
        "connections": {
            "pool_size": 20,
            "active": random.randint(3, 15),
            "idle": random.randint(5, 17)
        },
        "uptime_seconds": time.time() - START_TIME
    })

@app.route('/metrics')
def metrics():
    return generate_latest(), 200, {'Content-Type': CONTENT_TYPE_LATEST}

@app.route('/query', methods=['POST'])
def execute_query():
    """Simulate query execution"""
    data = request.json or {}
    operation = data.get('operation', random.choice(OPERATIONS))
    table = data.get('table', random.choice(TABLES))
    
    ACTIVE_CONNECTIONS.inc()
    start = time.time()
    
    try:
        # Simulate query latency based on operation
        latencies = {'SELECT': (0.01, 0.1), 'INSERT': (0.02, 0.15), 
                    'UPDATE': (0.03, 0.2), 'DELETE': (0.02, 0.1)}
        min_lat, max_lat = latencies.get(operation, (0.01, 0.1))
        latency = random.uniform(min_lat, max_lat)
        time.sleep(latency)
        
        # Simulate errors
        if random.random() < 0.03:
            errors = ['deadlock', 'timeout', 'constraint_violation', 'connection_lost']
            error = random.choice(errors)
            QUERY_ERRORS.labels(error_type=error).inc()
            logger.error(f"Query failed: {error}", extra={
                "operation": operation, "table": table, "error": error
            })
            return jsonify({"error": error}), 500
        
        QUERY_COUNT.labels(operation=operation, table=table).inc()
        logger.info(f"Query executed: {operation} on {table}", extra={
            "operation": operation, "table": table, "latency_ms": int(latency * 1000)
        })
        
        return jsonify({
            "success": True,
            "operation": operation,
            "table": table,
            "rows_affected": random.randint(1, 100),
            "execution_time_ms": int(latency * 1000)
        })
    finally:
        QUERY_LATENCY.labels(operation=operation).observe(time.time() - start)
        ACTIVE_CONNECTIONS.dec()

@app.route('/stats')
def stats():
    """Database statistics"""
    return jsonify({
        "tables": {t: {"rows": random.randint(1000, 100000)} for t in TABLES},
        "connections": {"active": random.randint(3, 15), "idle": random.randint(5, 17)},
        "cache_hit_ratio": round(random.uniform(0.85, 0.99), 3)
    })

@app.route('/')
def root():
    return jsonify({"service": SERVICE_NAME, "version": "1.0.0"})

START_TIME = time.time()

if __name__ == '__main__':
    logger.info(f"Starting {SERVICE_NAME} on port {PORT}")
    app.run(host='0.0.0.0', port=PORT, threaded=True)
