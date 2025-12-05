#!/usr/bin/env python3
"""
Simulated Authentication Service
Handles auth operations with realistic security logging
"""

import os
import json
import random
import time
import logging
import hashlib
from datetime import datetime
from flask import Flask, jsonify, request
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST

SERVICE_NAME = os.getenv('SERVICE_NAME', 'auth-service')
LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
PORT = 8082

app = Flask(__name__)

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

# Metrics
AUTH_ATTEMPTS = Counter('auth_attempts_total', 'Total authentication attempts', ['result', 'method'])
AUTH_LATENCY = Histogram('auth_duration_seconds', 'Authentication duration')
ACTIVE_SESSIONS = Gauge('auth_active_sessions', 'Number of active sessions')
TOKEN_OPERATIONS = Counter('auth_token_operations_total', 'Token operations', ['operation'])
FAILED_LOGINS = Counter('auth_failed_logins_total', 'Failed login attempts', ['reason'])
SERVICE_UP = Gauge('service_up', 'Service health status')

ACTIVE_SESSIONS.set(random.randint(100, 500))
SERVICE_UP.set(1)

# Simulated user database
USERS = {f"user{i}@example.com": f"hash_{i}" for i in range(1, 101)}

@app.route('/health')
def health():
    if random.random() < 0.02:
        SERVICE_UP.set(0)
        logger.warning("Auth service degraded - high latency detected")
        return jsonify({"status": "degraded"}), 503
    
    SERVICE_UP.set(1)
    return jsonify({
        "status": "healthy",
        "service": SERVICE_NAME,
        "active_sessions": ACTIVE_SESSIONS._value.get(),
        "uptime_seconds": time.time() - START_TIME
    })

@app.route('/metrics')
def metrics():
    return generate_latest(), 200, {'Content-Type': CONTENT_TYPE_LATEST}

@app.route('/auth/login', methods=['POST'])
def login():
    """Simulate login"""
    start = time.time()
    data = request.json or {}
    email = data.get('email', random.choice(list(USERS.keys())))
    
    time.sleep(random.uniform(0.05, 0.2))  # Simulate auth latency
    
    # Simulate login outcomes
    outcome = random.choices(
        ['success', 'invalid_password', 'user_not_found', 'account_locked', 'rate_limited'],
        weights=[0.85, 0.08, 0.03, 0.02, 0.02]
    )[0]
    
    if outcome == 'success':
        AUTH_ATTEMPTS.labels(result='success', method='password').inc()
        ACTIVE_SESSIONS.inc()
        token = hashlib.sha256(f"{email}{time.time()}".encode()).hexdigest()[:32]
        TOKEN_OPERATIONS.labels(operation='issue').inc()
        
        logger.info("Login successful", extra={"email": email, "method": "password"})
        AUTH_LATENCY.observe(time.time() - start)
        
        return jsonify({"success": True, "token": token, "expires_in": 3600})
    else:
        AUTH_ATTEMPTS.labels(result='failure', method='password').inc()
        FAILED_LOGINS.labels(reason=outcome).inc()
        
        logger.warning(f"Login failed: {outcome}", extra={
            "email": email, "reason": outcome, "ip": request.remote_addr
        })
        AUTH_LATENCY.observe(time.time() - start)
        
        return jsonify({"success": False, "error": outcome}), 401

@app.route('/auth/logout', methods=['POST'])
def logout():
    """Simulate logout"""
    ACTIVE_SESSIONS.dec()
    TOKEN_OPERATIONS.labels(operation='revoke').inc()
    logger.info("User logged out")
    return jsonify({"success": True})

@app.route('/auth/verify', methods=['POST'])
def verify_token():
    """Verify token"""
    time.sleep(random.uniform(0.01, 0.05))
    
    if random.random() < 0.95:
        TOKEN_OPERATIONS.labels(operation='verify').inc()
        logger.debug("Token verified successfully")
        return jsonify({"valid": True, "user_id": f"user_{random.randint(1, 100)}"})
    else:
        TOKEN_OPERATIONS.labels(operation='verify_failed').inc()
        logger.warning("Invalid token presented")
        return jsonify({"valid": False, "error": "token_expired"}), 401

@app.route('/auth/refresh', methods=['POST'])
def refresh_token():
    """Refresh token"""
    time.sleep(random.uniform(0.02, 0.1))
    TOKEN_OPERATIONS.labels(operation='refresh').inc()
    new_token = hashlib.sha256(f"refresh{time.time()}".encode()).hexdigest()[:32]
    logger.info("Token refreshed")
    return jsonify({"token": new_token, "expires_in": 3600})

@app.route('/')
def root():
    return jsonify({"service": SERVICE_NAME, "version": "1.0.0"})

START_TIME = time.time()

if __name__ == '__main__':
    logger.info(f"Starting {SERVICE_NAME} on port {PORT}")
    app.run(host='0.0.0.0', port=PORT, threaded=True)
