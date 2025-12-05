#!/bin/bash
#===============================================================================
# Service Manager - Service Monitor Platform
# Easy management of the monitoring platform
#===============================================================================

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="${SCRIPT_DIR}/.."
COMPOSE_FILE="${PROJECT_DIR}/docker-compose.yml"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m'

print_banner() {
    echo -e "${CYAN}"
    echo "╔═══════════════════════════════════════════╗"
    echo "║     Service Monitor Platform Manager      ║"
    echo "╚═══════════════════════════════════════════╝"
    echo -e "${NC}"
}

usage() {
    print_banner
    cat << EOF
Usage: $0 [COMMAND]

Commands:
    start           Start all services
    stop            Stop all services
    restart         Restart all services
    status          Show status of all services
    logs [service]  Show logs (all or specific service)
    build           Build all Docker images
    clean           Remove all containers and volumes
    health          Run health check on all services
    shell [service] Open shell in a container
    scale [n]       Scale worker services
    backup          Backup PostgreSQL database
    restore [file]  Restore PostgreSQL database

Infrastructure:
    kafka-topics    List Kafka topics
    es-status       Elasticsearch cluster status
    pg-connect      Connect to PostgreSQL

Monitoring:
    grafana         Open Grafana (port 3000)
    prometheus      Open Prometheus (port 9090)
    api-docs        Show API documentation

EOF
}

# Start all services
start_services() {
    echo -e "${BLUE}Starting all services...${NC}"
    cd "$PROJECT_DIR"
    docker-compose up -d
    
    echo -e "${GREEN}Waiting for services to be ready...${NC}"
    sleep 10
    
    show_status
    
    echo -e "\n${GREEN}Services started successfully!${NC}"
    echo -e "Grafana: http://localhost:3000 (admin/admin123)"
    echo -e "Prometheus: http://localhost:9090"
    echo -e "Monitor API: http://localhost:5000"
}

# Stop all services
stop_services() {
    echo -e "${YELLOW}Stopping all services...${NC}"
    cd "$PROJECT_DIR"
    docker-compose down
    echo -e "${GREEN}All services stopped.${NC}"
}

# Restart services
restart_services() {
    echo -e "${YELLOW}Restarting all services...${NC}"
    cd "$PROJECT_DIR"
    docker-compose restart
    sleep 5
    show_status
}

# Show status
show_status() {
    echo -e "${BLUE}=== Service Status ===${NC}\n"
    
    printf "%-25s %-15s %-10s %-20s\n" "SERVICE" "STATUS" "PORTS" "HEALTH"
    printf "%-25s %-15s %-10s %-20s\n" "-------" "------" "-----" "------"
    
    docker-compose -f "$COMPOSE_FILE" ps --format "table {{.Name}}\t{{.Status}}\t{{.Ports}}" 2>/dev/null | tail -n +2 | while read line; do
        name=$(echo "$line" | awk '{print $1}')
        status=$(echo "$line" | awk '{print $2}')
        ports=$(echo "$line" | awk '{print $3}')
        
        # Color based on status
        if [[ "$status" == *"Up"* ]]; then
            status_color="${GREEN}Up${NC}"
        else
            status_color="${RED}Down${NC}"
        fi
        
        printf "%-25s %-15b %-10s\n" "$name" "$status_color" "$ports"
    done
    
    echo ""
}

# Show logs
show_logs() {
    local service="$1"
    
    if [[ -n "$service" ]]; then
        docker-compose -f "$COMPOSE_FILE" logs -f "$service"
    else
        docker-compose -f "$COMPOSE_FILE" logs -f --tail=100
    fi
}

# Build images
build_images() {
    echo -e "${BLUE}Building Docker images...${NC}"
    cd "$PROJECT_DIR"
    docker-compose build --no-cache
    echo -e "${GREEN}Build complete!${NC}"
}

# Clean up
clean_all() {
    echo -e "${RED}WARNING: This will remove all containers, images, and volumes!${NC}"
    read -p "Are you sure? (y/N) " confirm
    
    if [[ "$confirm" == "y" || "$confirm" == "Y" ]]; then
        cd "$PROJECT_DIR"
        docker-compose down -v --rmi all --remove-orphans
        echo -e "${GREEN}Cleanup complete.${NC}"
    else
        echo "Cancelled."
    fi
}

# Health check
run_health_check() {
    echo -e "${BLUE}Running health checks...${NC}\n"
    bash "${SCRIPT_DIR}/health_check.sh"
}

# Open shell
open_shell() {
    local service="${1:-web-api}"
    echo -e "${BLUE}Opening shell in $service...${NC}"
    docker exec -it "$service" /bin/bash || docker exec -it "$service" /bin/sh
}

# List Kafka topics
list_kafka_topics() {
    echo -e "${BLUE}Kafka Topics:${NC}"
    docker exec kafka kafka-topics --bootstrap-server localhost:9092 --list
}

# Elasticsearch status
es_status() {
    echo -e "${BLUE}Elasticsearch Cluster Status:${NC}"
    curl -s http://localhost:9200/_cluster/health?pretty
    echo -e "\n${BLUE}Indices:${NC}"
    curl -s http://localhost:9200/_cat/indices?v
}

# Connect to PostgreSQL
pg_connect() {
    echo -e "${BLUE}Connecting to PostgreSQL...${NC}"
    docker exec -it postgres psql -U monitor -d service_monitor
}

# Backup database
backup_db() {
    local backup_file="backup_$(date +%Y%m%d_%H%M%S).sql"
    echo -e "${BLUE}Backing up database to $backup_file...${NC}"
    docker exec postgres pg_dump -U monitor service_monitor > "${PROJECT_DIR}/backups/${backup_file}"
    echo -e "${GREEN}Backup complete: backups/${backup_file}${NC}"
}

# Restore database
restore_db() {
    local backup_file="$1"
    if [[ -z "$backup_file" ]]; then
        echo -e "${RED}Error: Backup file required${NC}"
        exit 1
    fi
    
    echo -e "${YELLOW}Restoring database from $backup_file...${NC}"
    cat "$backup_file" | docker exec -i postgres psql -U monitor -d service_monitor
    echo -e "${GREEN}Restore complete!${NC}"
}

# API documentation
show_api_docs() {
    echo -e "${CYAN}"
    cat << EOF
=== Monitor API Documentation ===

Base URL: http://localhost:5000

SERVICES
  GET    /api/services              List all services
  POST   /api/services              Add new service
  DELETE /api/services/{id}         Remove service

HEALTH
  GET    /api/services/{id}/health  Check service health
  GET    /api/health/overview       Health overview

LOGS
  GET    /api/logs                  Get logs (query params: service, level, limit, since)
  POST   /api/logs/search           Search logs

ALERTS
  GET    /api/alerts                List alerts
  POST   /api/alerts                Create alert

METRICS
  GET    /api/metrics/summary       Get metrics summary
  GET    /metrics                   Prometheus metrics

EOF
    echo -e "${NC}"
}

# Main
cd "$PROJECT_DIR"
mkdir -p backups logs

case "${1:-}" in
    start)        start_services ;;
    stop)         stop_services ;;
    restart)      restart_services ;;
    status)       show_status ;;
    logs)         show_logs "$2" ;;
    build)        build_images ;;
    clean)        clean_all ;;
    health)       run_health_check ;;
    shell)        open_shell "$2" ;;
    kafka-topics) list_kafka_topics ;;
    es-status)    es_status ;;
    pg-connect)   pg_connect ;;
    backup)       backup_db ;;
    restore)      restore_db "$2" ;;
    api-docs)     show_api_docs ;;
    *)            usage ;;
esac
