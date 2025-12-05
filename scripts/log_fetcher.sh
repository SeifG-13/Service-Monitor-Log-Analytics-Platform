#!/bin/bash
#===============================================================================
# Log Fetcher & Analyzer - Service Monitor Platform
# Fetches, aggregates, and analyzes logs from all services
#===============================================================================

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG_DIR="${SCRIPT_DIR}/../logs"
OUTPUT_DIR="${LOG_DIR}/aggregated"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Create directories
mkdir -p "$OUTPUT_DIR"

# Function: Print usage
usage() {
    cat << EOF
Usage: $0 [COMMAND] [OPTIONS]

Commands:
    fetch       Fetch logs from all containers
    search      Search logs for a pattern
    analyze     Analyze log patterns and errors
    tail        Tail logs from specific service
    export      Export logs to file
    stats       Show log statistics

Options:
    -s, --service   Specific service name
    -l, --level     Log level (INFO, WARN, ERROR, DEBUG)
    -n, --lines     Number of lines (default: 100)
    -f, --follow    Follow log output
    -p, --pattern   Search pattern
    -t, --time      Time range (e.g., "1h", "24h", "7d")
    -o, --output    Output file

Examples:
    $0 fetch --service web-api --lines 500
    $0 search --pattern "error" --level ERROR
    $0 analyze --time 24h
    $0 tail --service auth-service --follow
    $0 export --time 7d --output weekly_logs.json
EOF
}

# Function: Fetch logs from Docker containers
fetch_logs() {
    local service="$1"
    local lines="${2:-100}"
    local since="${3:-1h}"
    
    echo -e "${BLUE}Fetching logs...${NC}"
    
    if [[ -n "$service" ]]; then
        # Fetch from specific service
        docker logs --since "$since" --tail "$lines" "$service" 2>&1
    else
        # Fetch from all monitored services
        for container in $(docker ps --format '{{.Names}}' | grep -E 'web-api|database-service|auth-service|monitor-api'); do
            echo -e "\n${GREEN}=== $container ===${NC}"
            docker logs --since "$since" --tail "$lines" "$container" 2>&1
        done
    fi
}

# Function: Search logs
search_logs() {
    local pattern="$1"
    local level="$2"
    local service="$3"
    
    echo -e "${BLUE}Searching for: ${pattern}${NC}"
    
    local grep_cmd="grep -i \"$pattern\""
    [[ -n "$level" ]] && grep_cmd="$grep_cmd | grep -i \"$level\""
    
    if [[ -n "$service" ]]; then
        docker logs "$service" 2>&1 | eval "$grep_cmd" | tail -100
    else
        for container in $(docker ps --format '{{.Names}}'); do
            local results=$(docker logs "$container" 2>&1 | eval "$grep_cmd" 2>/dev/null | tail -20)
            if [[ -n "$results" ]]; then
                echo -e "\n${GREEN}=== $container ===${NC}"
                echo "$results"
            fi
        done
    fi
}

# Function: Analyze logs
analyze_logs() {
    local time_range="${1:-24h}"
    local output_file="${OUTPUT_DIR}/analysis_$(date +%Y%m%d_%H%M%S).txt"
    
    echo -e "${BLUE}Analyzing logs for the last $time_range...${NC}"
    
    {
        echo "=========================================="
        echo "Log Analysis Report"
        echo "Generated: $(date)"
        echo "Time Range: $time_range"
        echo "=========================================="
        echo ""
        
        # Error count by service
        echo "=== ERROR COUNT BY SERVICE ==="
        for container in $(docker ps --format '{{.Names}}'); do
            local error_count=$(docker logs --since "$time_range" "$container" 2>&1 | grep -ci "error" || echo "0")
            local warn_count=$(docker logs --since "$time_range" "$container" 2>&1 | grep -ci "warn" || echo "0")
            echo "$container: $error_count errors, $warn_count warnings"
        done
        echo ""
        
        # Top error messages
        echo "=== TOP ERROR MESSAGES ==="
        for container in $(docker ps --format '{{.Names}}'); do
            echo "--- $container ---"
            docker logs --since "$time_range" "$container" 2>&1 | \
                grep -i "error" | \
                sed 's/.*error[: ]*//' | \
                sort | uniq -c | sort -rn | head -5
        done
        echo ""
        
        # Log volume by hour
        echo "=== LOG VOLUME BY HOUR ==="
        for container in $(docker ps --format '{{.Names}}'); do
            local total=$(docker logs --since "$time_range" "$container" 2>&1 | wc -l)
            echo "$container: $total log entries"
        done
        
    } | tee "$output_file"
    
    echo -e "\n${GREEN}Analysis saved to: $output_file${NC}"
}

# Function: Tail logs
tail_logs() {
    local service="$1"
    local follow="$2"
    
    if [[ -z "$service" ]]; then
        echo -e "${RED}Error: Service name required for tail${NC}"
        exit 1
    fi
    
    if [[ "$follow" == "true" ]]; then
        docker logs -f "$service" 2>&1
    else
        docker logs --tail 100 "$service" 2>&1
    fi
}

# Function: Export logs to JSON
export_logs() {
    local time_range="${1:-24h}"
    local output_file="${2:-${OUTPUT_DIR}/export_$(date +%Y%m%d_%H%M%S).json}"
    
    echo -e "${BLUE}Exporting logs to: $output_file${NC}"
    
    echo "[" > "$output_file"
    local first=true
    
    for container in $(docker ps --format '{{.Names}}'); do
        docker logs --since "$time_range" "$container" 2>&1 | while read -r line; do
            # Try to parse as JSON, otherwise wrap in JSON
            if echo "$line" | jq -e . >/dev/null 2>&1; then
                if [[ "$first" == "true" ]]; then
                    first=false
                else
                    echo "," >> "$output_file"
                fi
                echo "$line" >> "$output_file"
            else
                if [[ "$first" == "true" ]]; then
                    first=false
                else
                    echo "," >> "$output_file"
                fi
                echo "{\"service\":\"$container\",\"raw\":\"$(echo "$line" | sed 's/"/\\"/g')\"}" >> "$output_file"
            fi
        done
    done
    
    echo "]" >> "$output_file"
    echo -e "${GREEN}Export complete: $output_file${NC}"
}

# Function: Show statistics
show_stats() {
    local time_range="${1:-1h}"
    
    echo -e "${BLUE}=== Log Statistics (last $time_range) ===${NC}\n"
    
    printf "%-20s %10s %10s %10s %10s\n" "SERVICE" "TOTAL" "INFO" "WARN" "ERROR"
    printf "%-20s %10s %10s %10s %10s\n" "-------" "-----" "----" "----" "-----"
    
    for container in $(docker ps --format '{{.Names}}'); do
        local logs=$(docker logs --since "$time_range" "$container" 2>&1)
        local total=$(echo "$logs" | wc -l)
        local info=$(echo "$logs" | grep -ci "info" || echo "0")
        local warn=$(echo "$logs" | grep -ci "warn" || echo "0")
        local error=$(echo "$logs" | grep -ci "error" || echo "0")
        
        printf "%-20s %10d %10d %10d %10d\n" "$container" "$total" "$info" "$warn" "$error"
    done
    
    echo ""
    
    # Disk usage
    echo -e "${BLUE}=== Log Storage ===${NC}"
    du -sh "$LOG_DIR" 2>/dev/null || echo "No local logs"
}

# Parse arguments
COMMAND="${1:-}"
shift || true

SERVICE=""
LEVEL=""
LINES=100
FOLLOW=false
PATTERN=""
TIME="1h"
OUTPUT=""

while [[ $# -gt 0 ]]; do
    case $1 in
        -s|--service) SERVICE="$2"; shift 2 ;;
        -l|--level) LEVEL="$2"; shift 2 ;;
        -n|--lines) LINES="$2"; shift 2 ;;
        -f|--follow) FOLLOW=true; shift ;;
        -p|--pattern) PATTERN="$2"; shift 2 ;;
        -t|--time) TIME="$2"; shift 2 ;;
        -o|--output) OUTPUT="$2"; shift 2 ;;
        -h|--help) usage; exit 0 ;;
        *) echo "Unknown option: $1"; usage; exit 1 ;;
    esac
done

# Execute command
case $COMMAND in
    fetch)   fetch_logs "$SERVICE" "$LINES" "$TIME" ;;
    search)  search_logs "$PATTERN" "$LEVEL" "$SERVICE" ;;
    analyze) analyze_logs "$TIME" ;;
    tail)    tail_logs "$SERVICE" "$FOLLOW" ;;
    export)  export_logs "$TIME" "$OUTPUT" ;;
    stats)   show_stats "$TIME" ;;
    "")      usage ;;
    *)       echo "Unknown command: $COMMAND"; usage; exit 1 ;;
esac
