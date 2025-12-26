#!/bin/bash
# Production Entrypoint Script for FMCG Pipeline
# Handles initialization, health checks, and graceful shutdown

set -euo pipefail

# =============================================================================
# Configuration
# =============================================================================
LOG_FILE="/app/logs/container_startup.log"
HEALTH_CHECK_FILE="/app/health.status"
PID_FILE="/app/pipeline.pid"

# Colors for logging
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# =============================================================================
# Logging Functions
# =============================================================================
log() {
    echo -e "$(date '+%Y-%m-%d %H:%M:%S') [${2:-INFO}] $1" | tee -a "$LOG_FILE"
}

log_info() {
    log "$1" "INFO"
}

log_warn() {
    log "${YELLOW}$1${NC}" "WARN"
}

log_error() {
    log "${RED}$1${NC}" "ERROR"
}

log_success() {
    log "${GREEN}$1${NC}" "SUCCESS"
}

# =============================================================================
# Health Check Functions
# =============================================================================
update_health() {
    echo "{\"status\": \"$1\", \"timestamp\": \"$(date -Iseconds)\", \"message\": \"$2\"}" > "$HEALTH_CHECK_FILE"
}

health_check() {
    # Basic health checks
    if [[ ! -f "$HEALTH_CHECK_FILE" ]]; then
        return 1
    fi

    # Check if pipeline process is still running
    if [[ -f "$PID_FILE" ]]; then
        local pid
        pid=$(cat "$PID_FILE")
        if ! kill -0 "$pid" 2>/dev/null; then
            log_error "Pipeline process $pid is not running"
            update_health "unhealthy" "Pipeline process died"
            return 1
        fi
    fi

    return 0
}

# =============================================================================
# Initialization Functions
# =============================================================================
check_system_resources() {
    log_info "Checking system resources..."

    # Check CPU cores
    local cpu_cores
    cpu_cores=$(nproc)
    if [[ $cpu_cores -lt 4 ]]; then
        log_warn "Low CPU cores detected: $cpu_cores (recommended: 8+)"
    else
        log_info "CPU cores: $cpu_cores ✓"
    fi

    # Check memory
    local total_mem_gb
    total_mem_gb=$(free -g | awk 'NR==2{printf "%.0f", $2}')
    if [[ $total_mem_gb -lt 16 ]]; then
        log_warn "Low memory detected: ${total_mem_gb}GB (recommended: 32GB+)"
    else
        log_info "Total memory: ${total_mem_gb}GB ✓"
    fi

    # Check disk space
    local available_space_gb
    available_space_gb=$(df /app | awk 'NR==2{printf "%.0f", $4/1024/1024}')
    if [[ $available_space_gb -lt 50 ]]; then
        log_warn "Low disk space: ${available_space_gb}GB available (recommended: 100GB+)"
    else
        log_info "Available disk space: ${available_space_gb}GB ✓"
    fi
}

validate_configuration() {
    log_info "Validating configuration..."

    # Check if config files exist
    if [[ ! -f "/app/config/production_config.json" ]]; then
        log_warn "Production config not found, using defaults"
    fi

    # Validate Python environment
    if ! python -c "import sys; print(f'Python {sys.version}')"; then
        log_error "Python environment validation failed"
        exit 1
    fi

    # Check critical imports
    if ! python -c "import pandas, numpy, xgboost"; then
        log_error "Critical Python packages not available"
        exit 1
    fi

    log_success "Configuration validation passed"
}

prepare_directories() {
    log_info "Preparing directories..."

    # Create necessary directories
    mkdir -p /app/data/{0_raw,1_parquet,2_cleaned,3_features,4_predictions,5_business,splits}
    mkdir -p /app/logs
    mkdir -p /app/models
    mkdir -p /app/reports
    mkdir -p /app/metrics

    # Set permissions
    chmod -R 755 /app/data
    chmod -R 755 /app/logs
    chmod -R 755 /app/models

    log_success "Directories prepared"
}

# =============================================================================
# Main Execution
# =============================================================================
main() {
    log_info "Starting FMCG Pipeline Container"
    log_info "================================="

    # Initialize health status
    update_health "starting" "Container initialization"

    # Run initialization checks
    check_system_resources
    validate_configuration
    prepare_directories

    update_health "ready" "Container ready for pipeline execution"

    # Set up signal handlers for graceful shutdown
    trap 'log_info "Received SIGTERM, initiating graceful shutdown..."; update_health "shutting_down" "Graceful shutdown initiated"; exit 0' SIGTERM
    trap 'log_info "Received SIGINT, initiating graceful shutdown..."; update_health "shutting_down" "Graceful shutdown initiated"; exit 0' SIGINT

    # Start health check background process
    (
        while true; do
            if health_check; then
                update_health "healthy" "Pipeline running normally"
            fi
            sleep 30
        done
    ) &

    local health_check_pid=$!
    log_info "Health check process started (PID: $health_check_pid)"

    # Execute the main command
    log_info "Executing pipeline command: $@"

    # Store PID for health checks
    echo $$ > "$PID_FILE"

    # Execute the pipeline
    if "$@"; then
        log_success "Pipeline completed successfully"
        update_health "completed" "Pipeline finished successfully"
    else
        local exit_code=$?
        log_error "Pipeline failed with exit code: $exit_code"
        update_health "failed" "Pipeline failed with exit code $exit_code"
        exit $exit_code
    fi

    # Clean up
    rm -f "$PID_FILE"
    kill $health_check_pid 2>/dev/null || true

    log_info "Container execution completed"
}

# =============================================================================
# Health Endpoint (for external monitoring)
# =============================================================================
if [[ "${1:-}" == "health" ]]; then
    if health_check; then
        echo '{"status": "healthy"}'
        exit 0
    else
        echo '{"status": "unhealthy"}'
        exit 1
    fi
fi

# Execute main function with all arguments
main "$@"