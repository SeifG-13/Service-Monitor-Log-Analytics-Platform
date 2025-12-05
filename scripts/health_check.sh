#!/bin/bash
#===============================================================================
# Health Check Script - Service Monitor Platform
# Performs health checks on all services and sends alerts if issues detected
# Run via cron: */5 * * * * /path/to/health_check.sh
#===============================================================================

set -e

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG_DIR="${SCRIPT_DIR}/../logs"
CONFIG_FILE="${SCRIPT_DIR}/../config/services.conf"
ALERT_WEBHOOK="${ALERT_WEBHOOK:-}"
SLACK_WEBHOOK="${SLACK_WEBHOOK:-}"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Create log directory if not exists
mkdir -p "$LOG_DIR"

# Log file with date
LOG_FILE="${LOG_DIR}/health_check_$(date +%Y%m%d).log"

# Services to check (can be loaded from config)
declare -A SERVICES=(
    ["web-api"]="http://localhost:8080/health"
    ["database-service"]="http://localhost:8081/health"
    ["auth-service"]="http://localhost:8082/health"
    ["monitor-api"]="http://localhost:5000/health"
    ["grafana"]="http://localhost:3000/api/health"
    ["prometheus"]="http://localhost:9090/-/healthy"
    ["elasticsearch"]="http://localhost:9200/_cluster/health"
)

# Function: Log message
log() {
    local level=$1
    local message=$2
    local timestamp=$(date '+%Y-%m-%d %H:%M:%S')
    echo "[$timestamp] [$level] $message" >> "$LOG_FILE"
    
    case $level in
        "ERROR") echo -e "${RED}[$level]${NC} $message" ;;
        "WARN")  echo -e "${YELLOW}[$level]${NC} $message" ;;
        "INFO")  echo -e "${GREEN}[$level]${NC} $message" ;;
        *)       echo "[$level] $message" ;;
    esac
}

# Function: Check single service health
check_service() {
    local name=$1
    local url=$2
    local timeout=5
    
    local start_time=$(date +%s%N)
    local http_code=$(curl -s -o /dev/null -w "%{http_code}" --connect-timeout $timeout "$url" 2>/dev/null || echo "000")
    local end_time=$(date +%s%N)
    local response_time=$(( (end_time - start_time) / 1000000 ))  # Convert to ms
    
    if [[ "$http_code" == "200" ]]; then
        log "INFO" "Service $name is HEALTHY (${response_time}ms)"
        echo "healthy|$response_time"
        return 0
    else
        log "ERROR" "Service $name is UNHEALTHY (HTTP: $http_code)"
        echo "unhealthy|$response_time|$http_code"
        return 1
    fi
}

# Function: Send alert
send_alert() {
    local service=$1
    local status=$2
    local details=$3
    
    local alert_message="🚨 ALERT: Service '$service' is $status\nDetails: $details\nTime: $(date)"
    
    # Slack notification
    if [[ -n "$SLACK_WEBHOOK" ]]; then
        curl -s -X POST -H 'Content-type: application/json' \
            --data "{\"text\":\"$alert_message\"}" \
            "$SLACK_WEBHOOK" > /dev/null 2>&1
        log "INFO" "Slack alert sent for $service"
    fi
    
    # Generic webhook
    if [[ -n "$ALERT_WEBHOOK" ]]; then
        curl -s -X POST -H 'Content-type: application/json' \
            --data "{\"service\":\"$service\",\"status\":\"$status\",\"details\":\"$details\",\"timestamp\":\"$(date -Iseconds)\"}" \
            "$ALERT_WEBHOOK" > /dev/null 2>&1
        log "INFO" "Webhook alert sent for $service"
    fi
}

# Function: Auto-restart service
auto_restart() {
    local service=$1
    log "WARN" "Attempting to restart $service..."
    
    # Try Docker restart
    if docker ps -a --format '{{.Names}}' | grep -q "^${service}$"; then
        docker restart "$service" >> "$LOG_FILE" 2>&1
        sleep 5
        
        # Verify restart
        if docker ps --format '{{.Names}}' | grep -q "^${service}$"; then
            log "INFO" "Service $service restarted successfully"
            return 0
        fi
    fi
    
    log "ERROR" "Failed to restart $service"
    return 1
}

# Function: Generate health report
generate_report() {
    local report_file="${LOG_DIR}/health_report_$(date +%Y%m%d_%H%M%S).json"
    local healthy_count=0
    local unhealthy_count=0
    local results=()
    
    for service in "${!SERVICES[@]}"; do
        local url="${SERVICES[$service]}"
        local result=$(check_service "$service" "$url")
        local status=$(echo "$result" | cut -d'|' -f1)
        local response_time=$(echo "$result" | cut -d'|' -f2)
        
        if [[ "$status" == "healthy" ]]; then
            ((healthy_count++))
        else
            ((unhealthy_count++))
        fi
        
        results+=("{\"service\":\"$service\",\"status\":\"$status\",\"response_time_ms\":$response_time}")
    done
    
    # Create JSON report
    cat > "$report_file" << EOF
{
    "timestamp": "$(date -Iseconds)",
    "summary": {
        "total": ${#SERVICES[@]},
        "healthy": $healthy_count,
        "unhealthy": $unhealthy_count
    },
    "services": [$(IFS=,; echo "${results[*]}")]
}
EOF
    
    log "INFO" "Health report generated: $report_file"
    echo "$report_file"
}

# Function: Check disk space
check_disk_space() {
    local threshold=80
    local usage=$(df -h / | awk 'NR==2 {print $5}' | tr -d '%')
    
    if [[ $usage -gt $threshold ]]; then
        log "WARN" "Disk usage is at ${usage}% (threshold: ${threshold}%)"
        send_alert "system" "WARNING" "Disk usage at ${usage}%"
    else
        log "INFO" "Disk usage: ${usage}%"
    fi
}

# Function: Check memory
check_memory() {
    local threshold=80
    local usage=$(free | awk 'NR==2 {printf "%.0f", $3/$2 * 100}')
    
    if [[ $usage -gt $threshold ]]; then
        log "WARN" "Memory usage is at ${usage}% (threshold: ${threshold}%)"
        send_alert "system" "WARNING" "Memory usage at ${usage}%"
    else
        log "INFO" "Memory usage: ${usage}%"
    fi
}

# Function: Cleanup old logs
cleanup_logs() {
    local retention_days=7
    find "$LOG_DIR" -name "*.log" -mtime +$retention_days -delete 2>/dev/null
    find "$LOG_DIR" -name "*.json" -mtime +$retention_days -delete 2>/dev/null
    log "INFO" "Cleaned up logs older than $retention_days days"
}

# Main execution
main() {
    log "INFO" "========== Starting Health Check =========="
    
    local failed_services=()
    
    # Check all services
    for service in "${!SERVICES[@]}"; do
        local url="${SERVICES[$service]}"
        local result=$(check_service "$service" "$url")
        local status=$(echo "$result" | cut -d'|' -f1)
        
        if [[ "$status" != "healthy" ]]; then
            failed_services+=("$service")
            send_alert "$service" "DOWN" "Health check failed"
            
            # Attempt auto-restart if enabled
            if [[ "${AUTO_RESTART:-false}" == "true" ]]; then
                auto_restart "$service"
            fi
        fi
    done
    
    # System checks
    check_disk_space
    check_memory
    
    # Generate report
    generate_report
    
    # Cleanup
    cleanup_logs
    
    # Summary
    if [[ ${#failed_services[@]} -eq 0 ]]; then
        log "INFO" "All services are healthy ✓"
        exit 0
    else
        log "ERROR" "Failed services: ${failed_services[*]}"
        exit 1
    fi
}

# Run main function
main "$@"
