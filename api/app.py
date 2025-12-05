#!/usr/bin/env python3
"""
Service Monitor API
Central API for managing monitored services, fetching logs, and triggering alerts
"""

import os
import json
import asyncio
import aiohttp
import logging
from datetime import datetime, timedelta
from typing import Optional
from flask import Flask, jsonify, request
from flask_cors import CORS
import psycopg2
from psycopg2.extras import RealDictCursor
from kafka import KafkaProducer, KafkaConsumer
from elasticsearch import Elasticsearch
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST
import threading
import time

# Configuration
POSTGRES_HOST = os.getenv('POSTGRES_HOST', 'localhost')
POSTGRES_PORT = os.getenv('POSTGRES_PORT', '5432')
POSTGRES_USER = os.getenv('POSTGRES_USER', 'monitor')
POSTGRES_PASSWORD = os.getenv('POSTGRES_PASSWORD', 'monitor_pwd_2024')
POSTGRES_DB = os.getenv('POSTGRES_DB', 'service_monitor')
KAFKA_BOOTSTRAP = os.getenv('KAFKA_BOOTSTRAP_SERVERS', 'localhost:9092')
ES_HOST = os.getenv('ELASTICSEARCH_HOST', 'localhost:9200')

app = Flask(__name__)
CORS(app)

# Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('monitor-api')

# Prometheus metrics
API_REQUESTS = Counter('monitor_api_requests_total', 'Total API requests', ['endpoint', 'method'])
HEALTH_CHECKS = Counter('monitor_health_checks_total', 'Health checks performed', ['service', 'status'])
API_LATENCY = Histogram('monitor_api_latency_seconds', 'API latency')

# Database connection
def get_db_connection():
    return psycopg2.connect(
        host=POSTGRES_HOST,
        port=POSTGRES_PORT,
        user=POSTGRES_USER,
        password=POSTGRES_PASSWORD,
        database=POSTGRES_DB,
        cursor_factory=RealDictCursor
    )

# Kafka producer
def get_kafka_producer():
    try:
        return KafkaProducer(
            bootstrap_servers=KAFKA_BOOTSTRAP,
            value_serializer=lambda v: json.dumps(v).encode('utf-8')
        )
    except Exception as e:
        logger.warning(f"Kafka not available: {e}")
        return None

# Elasticsearch client
def get_es_client():
    try:
        return Elasticsearch([f"http://{ES_HOST}"])
    except Exception as e:
        logger.warning(f"Elasticsearch not available: {e}")
        return None

# ==================== API ENDPOINTS ====================

@app.route('/health')
def health():
    """API health check"""
    return jsonify({"status": "healthy", "service": "monitor-api"})

@app.route('/metrics')
def metrics():
    """Prometheus metrics"""
    return generate_latest(), 200, {'Content-Type': CONTENT_TYPE_LATEST}

# ---------- SERVICE MANAGEMENT ----------

@app.route('/api/services', methods=['GET'])
def list_services():
    """List all monitored services"""
    API_REQUESTS.labels(endpoint='/api/services', method='GET').inc()
    
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT * FROM services ORDER BY name")
        services = cur.fetchall()
        cur.close()
        conn.close()
        return jsonify({"services": services, "total": len(services)})
    except Exception as e:
        logger.error(f"Error listing services: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/services', methods=['POST'])
def add_service():
    """Add a new service to monitor"""
    API_REQUESTS.labels(endpoint='/api/services', method='POST').inc()
    
    data = request.json
    required = ['name', 'type', 'endpoint', 'port']
    if not all(k in data for k in required):
        return jsonify({"error": f"Missing required fields: {required}"}), 400
    
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO services (name, type, endpoint, port, health_endpoint)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING *
        """, (data['name'], data['type'], data['endpoint'], data['port'], 
              data.get('health_endpoint', '/health')))
        service = cur.fetchone()
        conn.commit()
        cur.close()
        conn.close()
        
        logger.info(f"Service added: {data['name']}")
        return jsonify({"success": True, "service": service}), 201
    except psycopg2.IntegrityError:
        return jsonify({"error": "Service already exists"}), 409
    except Exception as e:
        logger.error(f"Error adding service: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/services/<service_id>', methods=['DELETE'])
def delete_service(service_id):
    """Remove a service from monitoring"""
    API_REQUESTS.labels(endpoint='/api/services', method='DELETE').inc()
    
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("DELETE FROM services WHERE id = %s RETURNING name", (service_id,))
        deleted = cur.fetchone()
        conn.commit()
        cur.close()
        conn.close()
        
        if deleted:
            return jsonify({"success": True, "deleted": deleted['name']})
        return jsonify({"error": "Service not found"}), 404
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ---------- HEALTH CHECKS ----------

@app.route('/api/services/<service_id>/health', methods=['GET'])
def check_service_health(service_id):
    """Check health of a specific service"""
    API_REQUESTS.labels(endpoint='/api/services/health', method='GET').inc()
    
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT * FROM services WHERE id = %s", (service_id,))
        service = cur.fetchone()
        
        if not service:
            return jsonify({"error": "Service not found"}), 404
        
        # Perform health check
        import requests
        health_url = f"{service['endpoint']}:{service['port']}{service['health_endpoint']}"
        
        try:
            start = time.time()
            resp = requests.get(health_url, timeout=5)
            response_time = int((time.time() - start) * 1000)
            status = 'healthy' if resp.status_code == 200 else 'unhealthy'
        except Exception as e:
            status = 'unhealthy'
            response_time = None
        
        # Record health check
        cur.execute("""
            INSERT INTO health_checks (service_id, status, response_time_ms, status_code)
            VALUES (%s, %s, %s, %s)
        """, (service_id, status, response_time, resp.status_code if 'resp' in dir() else None))
        conn.commit()
        
        HEALTH_CHECKS.labels(service=service['name'], status=status).inc()
        
        cur.close()
        conn.close()
        
        return jsonify({
            "service": service['name'],
            "status": status,
            "response_time_ms": response_time,
            "checked_at": datetime.utcnow().isoformat()
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/health/overview', methods=['GET'])
def health_overview():
    """Get health overview for all services"""
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT * FROM service_health_overview")
        overview = cur.fetchall()
        cur.close()
        conn.close()
        return jsonify({"overview": overview})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ---------- LOGS ----------

@app.route('/api/logs', methods=['GET'])
def get_logs():
    """Fetch logs with filtering"""
    API_REQUESTS.labels(endpoint='/api/logs', method='GET').inc()
    
    service = request.args.get('service')
    level = request.args.get('level')
    limit = request.args.get('limit', 100, type=int)
    since = request.args.get('since')  # ISO format
    
    try:
        # Try Elasticsearch first
        es = get_es_client()
        if es and es.ping():
            query = {"bool": {"must": []}}
            if service:
                query["bool"]["must"].append({"match": {"service": service}})
            if level:
                query["bool"]["must"].append({"match": {"level": level}})
            if since:
                query["bool"]["must"].append({"range": {"@timestamp": {"gte": since}}})
            
            if not query["bool"]["must"]:
                query = {"match_all": {}}
            
            result = es.search(
                index="logs-*",
                body={"query": query, "size": limit, "sort": [{"@timestamp": "desc"}]}
            )
            logs = [hit["_source"] for hit in result["hits"]["hits"]]
            return jsonify({"logs": logs, "source": "elasticsearch"})
        
        # Fallback to PostgreSQL
        conn = get_db_connection()
        cur = conn.cursor()
        
        sql = "SELECT l.*, s.name as service_name FROM logs l JOIN services s ON l.service_id = s.id WHERE 1=1"
        params = []
        
        if service:
            sql += " AND s.name = %s"
            params.append(service)
        if level:
            sql += " AND l.level = %s"
            params.append(level)
        if since:
            sql += " AND l.timestamp >= %s"
            params.append(since)
        
        sql += f" ORDER BY l.timestamp DESC LIMIT {limit}"
        
        cur.execute(sql, params)
        logs = cur.fetchall()
        cur.close()
        conn.close()
        
        return jsonify({"logs": logs, "source": "postgresql"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/logs/search', methods=['POST'])
def search_logs():
    """Full-text search in logs"""
    data = request.json
    query = data.get('query', '')
    
    try:
        es = get_es_client()
        if es:
            result = es.search(
                index="logs-*",
                body={
                    "query": {"multi_match": {"query": query, "fields": ["message", "service"]}},
                    "size": 50,
                    "sort": [{"@timestamp": "desc"}]
                }
            )
            return jsonify({"results": [h["_source"] for h in result["hits"]["hits"]]})
        return jsonify({"error": "Search not available"}), 503
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ---------- ALERTS ----------

@app.route('/api/alerts', methods=['GET'])
def list_alerts():
    """List all alert configurations"""
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT a.*, s.name as service_name 
            FROM alerts a 
            JOIN services s ON a.service_id = s.id
        """)
        alerts = cur.fetchall()
        cur.close()
        conn.close()
        return jsonify({"alerts": alerts})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/alerts', methods=['POST'])
def create_alert():
    """Create a new alert"""
    data = request.json
    required = ['service_id', 'name', 'condition_type']
    if not all(k in data for k in required):
        return jsonify({"error": f"Missing required fields: {required}"}), 400
    
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO alerts (service_id, name, condition_type, threshold_value, 
                               threshold_operator, notification_channel, notification_target)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            RETURNING *
        """, (data['service_id'], data['name'], data['condition_type'],
              data.get('threshold_value'), data.get('threshold_operator'),
              data.get('notification_channel'), data.get('notification_target')))
        alert = cur.fetchone()
        conn.commit()
        cur.close()
        conn.close()
        return jsonify({"success": True, "alert": alert}), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ---------- METRICS ----------

@app.route('/api/metrics/summary', methods=['GET'])
def metrics_summary():
    """Get metrics summary for dashboard"""
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        
        # Get service count
        cur.execute("SELECT COUNT(*) as total, status, COUNT(*) FILTER (WHERE status = 'healthy') as healthy FROM services GROUP BY status")
        service_stats = cur.fetchall()
        
        # Get recent health check stats
        cur.execute("""
            SELECT 
                COUNT(*) as total_checks,
                COUNT(*) FILTER (WHERE status = 'healthy') as healthy,
                AVG(response_time_ms) as avg_response_time
            FROM health_checks 
            WHERE checked_at > NOW() - INTERVAL '1 hour'
        """)
        health_stats = cur.fetchone()
        
        # Get log level distribution
        cur.execute("""
            SELECT level, COUNT(*) as count
            FROM logs
            WHERE timestamp > NOW() - INTERVAL '1 hour'
            GROUP BY level
        """)
        log_stats = cur.fetchall()
        
        cur.close()
        conn.close()
        
        return jsonify({
            "services": service_stats,
            "health": health_stats,
            "logs": log_stats,
            "timestamp": datetime.utcnow().isoformat()
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ==================== BACKGROUND HEALTH CHECKER ====================

def background_health_checker():
    """Periodically check all services"""
    import requests
    
    while True:
        try:
            conn = get_db_connection()
            cur = conn.cursor()
            cur.execute("SELECT * FROM services")
            services = cur.fetchall()
            
            for service in services:
                try:
                    health_url = f"{service['endpoint']}:{service['port']}{service['health_endpoint']}"
                    start = time.time()
                    resp = requests.get(health_url, timeout=5)
                    response_time = int((time.time() - start) * 1000)
                    status = 'healthy' if resp.status_code == 200 else 'unhealthy'
                except:
                    status = 'unhealthy'
                    response_time = None
                
                cur.execute("""
                    INSERT INTO health_checks (service_id, status, response_time_ms)
                    VALUES (%s, %s, %s)
                """, (service['id'], status, response_time))
                
                HEALTH_CHECKS.labels(service=service['name'], status=status).inc()
            
            conn.commit()
            cur.close()
            conn.close()
            
        except Exception as e:
            logger.error(f"Health checker error: {e}")
        
        time.sleep(30)  # Check every 30 seconds

# ==================== MAIN ====================

if __name__ == '__main__':
    # Start background health checker
    checker_thread = threading.Thread(target=background_health_checker, daemon=True)
    checker_thread.start()
    
    logger.info("Starting Monitor API on port 5000")
    app.run(host='0.0.0.0', port=5000, threaded=True)
