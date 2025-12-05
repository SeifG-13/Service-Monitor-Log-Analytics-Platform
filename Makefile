# Service Monitor Platform - Makefile
# Quick commands for managing the platform

.PHONY: help start stop restart status logs build clean health backup

# Default target
help:
	@echo "Service Monitor Platform - Available commands:"
	@echo ""
	@echo "  make start     - Start all services"
	@echo "  make stop      - Stop all services"
	@echo "  make restart   - Restart all services"
	@echo "  make status    - Show service status"
	@echo "  make logs      - Show all logs"
	@echo "  make build     - Build Docker images"
	@echo "  make clean     - Remove all containers and volumes"
	@echo "  make health    - Run health checks"
	@echo "  make backup    - Backup database"
	@echo "  make shell     - Open shell in web-api"
	@echo ""
	@echo "Access URLs:"
	@echo "  Grafana:    http://localhost:3000 (admin/admin123)"
	@echo "  Prometheus: http://localhost:9090"
	@echo "  API:        http://localhost:5000"

start:
	@./scripts/manage.sh start

stop:
	@./scripts/manage.sh stop

restart:
	@./scripts/manage.sh restart

status:
	@./scripts/manage.sh status

logs:
	@docker-compose logs -f --tail=100

build:
	@./scripts/manage.sh build

clean:
	@./scripts/manage.sh clean

health:
	@./scripts/health_check.sh

backup:
	@./scripts/manage.sh backup

shell:
	@./scripts/manage.sh shell web-api

# Development commands
dev-api:
	@docker-compose up -d postgres kafka elasticsearch
	@sleep 5
	@cd api && python app.py

test-api:
	@curl -s http://localhost:5000/health | jq .
	@curl -s http://localhost:5000/api/services | jq .

kafka-topics:
	@./scripts/manage.sh kafka-topics

es-status:
	@./scripts/manage.sh es-status

pg-connect:
	@./scripts/manage.sh pg-connect
