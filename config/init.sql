-- Service Monitor Database Schema
-- Initialize tables for service monitoring, logs, and alerts

-- Enable extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Services table: stores all monitored services
CREATE TABLE IF NOT EXISTS services (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(100) NOT NULL UNIQUE,
    type VARCHAR(50) NOT NULL, -- api, database, auth, cache, queue
    endpoint VARCHAR(255) NOT NULL,
    port INTEGER NOT NULL,
    health_endpoint VARCHAR(255) DEFAULT '/health',
    status VARCHAR(20) DEFAULT 'unknown', -- healthy, unhealthy, unknown
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Health checks history
CREATE TABLE IF NOT EXISTS health_checks (
    id SERIAL PRIMARY KEY,
    service_id UUID REFERENCES services(id) ON DELETE CASCADE,
    status VARCHAR(20) NOT NULL, -- healthy, unhealthy, timeout
    response_time_ms INTEGER,
    status_code INTEGER,
    error_message TEXT,
    checked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Logs table: stores aggregated log entries
CREATE TABLE IF NOT EXISTS logs (
    id SERIAL PRIMARY KEY,
    service_id UUID REFERENCES services(id) ON DELETE CASCADE,
    level VARCHAR(10) NOT NULL, -- DEBUG, INFO, WARN, ERROR, CRITICAL
    message TEXT NOT NULL,
    metadata JSONB,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Alerts table: stores alert configurations
CREATE TABLE IF NOT EXISTS alerts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    service_id UUID REFERENCES services(id) ON DELETE CASCADE,
    name VARCHAR(100) NOT NULL,
    condition_type VARCHAR(50) NOT NULL, -- health_check_failed, error_rate, response_time
    threshold_value DECIMAL,
    threshold_operator VARCHAR(10), -- gt, lt, eq, gte, lte
    notification_channel VARCHAR(50), -- email, slack, webhook
    notification_target VARCHAR(255),
    enabled BOOLEAN DEFAULT true,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Alert history
CREATE TABLE IF NOT EXISTS alert_history (
    id SERIAL PRIMARY KEY,
    alert_id UUID REFERENCES alerts(id) ON DELETE CASCADE,
    triggered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    resolved_at TIMESTAMP,
    status VARCHAR(20) DEFAULT 'active', -- active, acknowledged, resolved
    details JSONB
);

-- Metrics table: stores time-series metrics
CREATE TABLE IF NOT EXISTS metrics (
    id SERIAL PRIMARY KEY,
    service_id UUID REFERENCES services(id) ON DELETE CASCADE,
    metric_name VARCHAR(100) NOT NULL,
    metric_value DECIMAL NOT NULL,
    labels JSONB,
    recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for better query performance
CREATE INDEX idx_health_checks_service_id ON health_checks(service_id);
CREATE INDEX idx_health_checks_checked_at ON health_checks(checked_at DESC);
CREATE INDEX idx_logs_service_id ON logs(service_id);
CREATE INDEX idx_logs_timestamp ON logs(timestamp DESC);
CREATE INDEX idx_logs_level ON logs(level);
CREATE INDEX idx_metrics_service_id ON metrics(service_id);
CREATE INDEX idx_metrics_recorded_at ON metrics(recorded_at DESC);
CREATE INDEX idx_alert_history_alert_id ON alert_history(alert_id);

-- Insert default services for demo
INSERT INTO services (name, type, endpoint, port, health_endpoint) VALUES
    ('web-api', 'api', 'http://web-api', 8080, '/health'),
    ('database-service', 'database', 'http://database-service', 8081, '/health'),
    ('auth-service', 'auth', 'http://auth-service', 8082, '/health')
ON CONFLICT (name) DO NOTHING;

-- Create view for service health overview
CREATE OR REPLACE VIEW service_health_overview AS
SELECT 
    s.id,
    s.name,
    s.type,
    s.status,
    COUNT(CASE WHEN hc.status = 'healthy' THEN 1 END) as healthy_checks_24h,
    COUNT(CASE WHEN hc.status = 'unhealthy' THEN 1 END) as unhealthy_checks_24h,
    AVG(hc.response_time_ms) as avg_response_time_24h,
    MAX(hc.checked_at) as last_check
FROM services s
LEFT JOIN health_checks hc ON s.id = hc.service_id 
    AND hc.checked_at > NOW() - INTERVAL '24 hours'
GROUP BY s.id, s.name, s.type, s.status;

-- Create view for recent logs summary
CREATE OR REPLACE VIEW recent_logs_summary AS
SELECT 
    s.name as service_name,
    l.level,
    COUNT(*) as count,
    MAX(l.timestamp) as last_occurrence
FROM logs l
JOIN services s ON l.service_id = s.id
WHERE l.timestamp > NOW() - INTERVAL '1 hour'
GROUP BY s.name, l.level
ORDER BY s.name, l.level;

-- Function to update service status based on last health check
CREATE OR REPLACE FUNCTION update_service_status()
RETURNS TRIGGER AS $$
BEGIN
    UPDATE services 
    SET status = NEW.status, updated_at = CURRENT_TIMESTAMP
    WHERE id = NEW.service_id;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger to auto-update service status
CREATE TRIGGER trigger_update_service_status
AFTER INSERT ON health_checks
FOR EACH ROW
EXECUTE FUNCTION update_service_status();

-- Grant permissions
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO monitor;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO monitor;
