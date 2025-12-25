#!/bin/bash

# Datastorm 2025 - Production Deployment Script
# ============================================
#
# This script provides automated deployment for the FMCG forecasting pipeline
# in production environments.

set -e

# Configuration
PROJECT_NAME="datastorm-2025"
DOCKER_COMPOSE_FILE="docker-compose.prod.yml"
BACKUP_DIR="./backups"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Logging functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Pre-deployment checks
pre_deployment_checks() {
    log_info "Running pre-deployment checks..."

    # Check if Docker is installed and running
    if ! command -v docker &> /dev/null; then
        log_error "Docker is not installed. Please install Docker first."
        exit 1
    fi

    if ! docker info &> /dev/null; then
        log_error "Docker is not running. Please start Docker service."
        exit 1
    fi

    # Check if Docker Compose is available
    if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
        log_error "Docker Compose is not available."
        exit 1
    fi

    # Check required files
    required_files=("Dockerfile" "$DOCKER_COMPOSE_FILE" "requirements.txt" "src/")
    for file in "${required_files[@]}"; do
        if [[ ! -e "$file" ]]; then
            log_error "Required file/directory missing: $file"
            exit 1
        fi
    done

    # Check available disk space (minimum 20GB)
    available_space=$(df / | tail -1 | awk '{print $4}')
    if [[ $available_space -lt 20971520 ]]; then  # 20GB in KB
        log_error "Insufficient disk space. Need at least 20GB available."
        exit 1
    fi

    log_success "Pre-deployment checks passed"
}

# Create backup
create_backup() {
    log_info "Creating backup of current deployment..."

    mkdir -p "$BACKUP_DIR"

    # Backup data directories
    if [[ -d "data" ]]; then
        tar -czf "$BACKUP_DIR/data_$TIMESTAMP.tar.gz" data/
        log_info "Data backup created: $BACKUP_DIR/data_$TIMESTAMP.tar.gz"
    fi

    if [[ -d "models" ]]; then
        tar -czf "$BACKUP_DIR/models_$TIMESTAMP.tar.gz" models/
        log_info "Models backup created: $BACKUP_DIR/models_$TIMESTAMP.tar.gz"
    fi

    if [[ -d "logs" ]]; then
        tar -czf "$BACKUP_DIR/logs_$TIMESTAMP.tar.gz" logs/
        log_info "Logs backup created: $BACKUP_DIR/logs_$TIMESTAMP.tar.gz"
    fi

    log_success "Backup completed"
}

# Stop existing deployment
stop_deployment() {
    log_info "Stopping existing deployment..."

    if [[ -f "$DOCKER_COMPOSE_FILE" ]]; then
        docker-compose -f "$DOCKER_COMPOSE_FILE" down || true
        log_info "Existing containers stopped"
    fi
}

# Clean up Docker resources
cleanup_docker() {
    log_info "Cleaning up Docker resources..."

    # Remove dangling images
    docker image prune -f || true

    # Remove unused volumes
    docker volume prune -f || true

    log_info "Docker cleanup completed"
}

# Build and deploy
deploy() {
    log_info "Building and deploying $PROJECT_NAME..."

    # Build images
    log_info "Building Docker images..."
    docker-compose -f "$DOCKER_COMPOSE_FILE" build --no-cache

    # Start services
    log_info "Starting services..."
    docker-compose -f "$DOCKER_COMPOSE_FILE" up -d

    # Wait for services to be healthy
    log_info "Waiting for services to be healthy..."
    max_attempts=30
    attempt=1

    while [[ $attempt -le $max_attempts ]]; do
        if docker-compose -f "$DOCKER_COMPOSE_FILE" ps | grep -q "healthy"; then
            break
        fi

        log_info "Waiting for services... (attempt $attempt/$max_attempts)"
        sleep 10
        ((attempt++))
    done

    if [[ $attempt -gt $max_attempts ]]; then
        log_error "Services failed to become healthy within timeout"
        exit 1
    fi

    log_success "Deployment completed successfully"
}

# Post-deployment verification
verify_deployment() {
    log_info "Verifying deployment..."

    # Check if services are running
    services=$(docker-compose -f "$DOCKER_COMPOSE_FILE" ps --services --filter "status=running")
    service_count=$(echo "$services" | wc -l)

    if [[ $service_count -lt 4 ]]; then  # pipeline, neo4j, prometheus, grafana
        log_error "Not all services are running. Expected 4, got $service_count"
        docker-compose -f "$DOCKER_COMPOSE_FILE" ps
        exit 1
    fi

    # Test pipeline health
    log_info "Testing pipeline health..."
    if docker-compose -f "$DOCKER_COMPOSE_FILE" exec -T datastorm-pipeline python -c "
from src.config import get_config
config = get_config()
print('Pipeline health check: PASSED')
print(f'Environment: {config.pipeline.environment}')
print(f'Version: {config.version}')
"; then
        log_success "Pipeline health check passed"
    else
        log_error "Pipeline health check failed"
        exit 1
    fi

    log_success "Deployment verification completed"
}

# Show status
show_status() {
    log_info "Deployment status:"
    echo ""
    docker-compose -f "$DOCKER_COMPOSE_FILE" ps
    echo ""
    log_info "Service URLs:"
    echo "  Neo4j Browser: http://localhost:7474 (neo4j/datastorm2025)"
    echo "  Grafana: http://localhost:3000 (admin/datastorm2025)"
    echo "  Prometheus: http://localhost:9090"
    echo ""
    log_info "To view logs: docker-compose -f $DOCKER_COMPOSE_FILE logs -f [service_name]"
    log_info "To stop: docker-compose -f $DOCKER_COMPOSE_FILE down"
}

# Main deployment function
main() {
    echo "=========================================="
    echo "Datastorm 2025 - Production Deployment"
    echo "=========================================="
    echo ""

    case "${1:-deploy}" in
        "deploy")
            pre_deployment_checks
            create_backup
            stop_deployment
            cleanup_docker
            deploy
            verify_deployment
            show_status
            ;;
        "stop")
            stop_deployment
            log_success "Deployment stopped"
            ;;
        "restart")
            stop_deployment
            deploy
            verify_deployment
            show_status
            ;;
        "status")
            show_status
            ;;
        "cleanup")
            cleanup_docker
            log_success "Cleanup completed"
            ;;
        *)
            echo "Usage: $0 [deploy|stop|restart|status|cleanup]"
            echo ""
            echo "Commands:"
            echo "  deploy   - Full deployment with backup and verification"
            echo "  stop     - Stop all services"
            echo "  restart  - Restart all services"
            echo "  status   - Show deployment status"
            echo "  cleanup  - Clean up Docker resources"
            exit 1
            ;;
    esac
}

# Run main function with all arguments
main "$@"