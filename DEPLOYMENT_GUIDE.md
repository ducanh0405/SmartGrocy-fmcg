# FMCG Sales Forecasting Pipeline - Deployment Guide

## Overview

This guide provides comprehensive instructions for deploying the FMCG Sales Forecasting Pipeline in production environments. The pipeline has been refactored for production readiness with enhanced reliability, monitoring, and maintainability.

## Architecture Overview

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Data Ingestion│    │  Feature Eng.   │    │   Model Training│
│   (Parquet Opt) │───▶│  (Leakage Safe) │───▶│   (Quantile Reg)│
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│  Data Validation│    │   Memory Opt.   │    │Business Insights│
│  (Quality Gates)│    │   (<500MB)      │    │  (Actionable)   │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

## Prerequisites

### System Requirements
- **OS**: Linux/Windows Server 2019+
- **CPU**: 8+ cores (12+ recommended)
- **RAM**: 32GB+ (64GB recommended)
- **Storage**: 100GB+ SSD
- **Python**: 3.11+
- **Docker**: 24.0+ (for containerized deployment)

### Software Dependencies
```bash
# Core data science stack
pandas>=2.0.0
numpy>=1.24.0
xgboost>=2.0.0
lightgbm>=4.0.0
scikit-learn>=1.3.0

# Infrastructure
pydantic>=2.0.0
pyarrow>=12.0.0
fastparquet>=2023.8.0

# Monitoring (optional)
prometheus-client>=0.17.0
```

## Quick Start Deployment

### 1. Environment Setup

```bash
# Clone repository
git clone <repository-url>
cd datastorm

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or
venv\Scripts\activate     # Windows

# Install dependencies
pip install -r requirements.txt
```

### 2. Configuration

```bash
# Create production configuration
python -c "from src.core.config.production_config import create_production_config_template"

# Edit configuration
nano config/production_config.json
```

**Key Configuration Settings:**
```json
{
  "pipeline": {
    "environment": "production",
    "strict_mode": true,
    "enable_temporal_validation": true,
    "enable_leakage_detection": true,
    "max_memory_gb": 32.0,
    "n_jobs": -1
  },
  "model": {
    "competition_targets": {
      "r2_min": 0.85,
      "mape_max": 0.30,
      "coverage_min": 85.0
    }
  }
}
```

### 3. Data Preparation

```bash
# Create data directories
mkdir -p data/{0_raw,1_parquet,2_cleaned,3_features,4_predictions,5_business}

# Place your data in data/0_raw/
# Supported formats: CSV, Parquet
cp your_sales_data.csv data/0_raw/
```

### 4. Pipeline Execution

```bash
# Full pipeline run
python pipeline.py full --config production

# With sample data for testing
python pipeline.py full --sample-training --config production

# Skip training (data pipeline only)
python pipeline.py full --skip-training --config production
```

## Docker Deployment

### Build Production Image

```bash
# Build optimized production image
docker build -f Dockerfile.production -t fmcg-pipeline:latest .

# Or use build script
./scripts/deployment/build_production.sh
```

### Run Container

```bash
# Basic execution
docker run --rm \
  -v $(pwd)/data:/app/data \
  -v $(pwd)/models:/app/models \
  -v $(pwd)/config:/app/config \
  fmcg-pipeline:latest

# With resource limits
docker run --rm \
  --cpus=12 \
  --memory=64g \
  --memory-swap=64g \
  -v $(pwd)/data:/app/data \
  -v $(pwd)/models:/app/models \
  fmcg-pipeline:latest \
  python pipeline.py full --config production
```

### Docker Compose Deployment

```yaml
# docker-compose.prod.yml
version: '3.8'
services:
  fmcg-pipeline:
    build:
      context: .
      dockerfile: Dockerfile.production
    volumes:
      - ./data:/app/data
      - ./models:/app/models
      - ./config:/app/config
      - ./logs:/app/logs
    environment:
      - FMCG_ENVIRONMENT=production
      - FMCG_PIPELINE_STRICT_MODE=true
    deploy:
      resources:
        limits:
          cpus: '12.0'
          memory: 64G
        reservations:
          cpus: '8.0'
          memory: 32G
    healthcheck:
      test: ["CMD", "python", "-c", "from src.core.config import get_config; print('OK')"]
      interval: 30s
      timeout: 10s
      retries: 3
```

## Monitoring and Observability

### Health Checks

```bash
# Container health check
curl http://localhost:8000/health

# Pipeline status
python -c "from src.monitoring.health_check import check_pipeline_status"

# Resource monitoring
python scripts/monitoring/check_resources.py
```

### Logging

```bash
# View recent logs
tail -f logs/production_pipeline_*.log

# Structured logging with levels
export LOG_LEVEL=INFO
python pipeline.py full --config production
```

### Metrics Collection

```bash
# Enable Prometheus metrics
export ENABLE_METRICS=true

# Access metrics endpoint
curl http://localhost:8000/metrics
```

## Quality Assurance

### Pre-deployment Checks

```bash
# Run comprehensive validation
python -m pytest tests/test_pipeline_integration.py -v

# Check data quality
python -c "from src.core.utils.temporal_validator import validate_and_report; validate_and_report()"

# Validate configuration
python -c "from src.core.config.production_config import get_production_config; config.validate_production_readiness()"
```

### Performance Benchmarks

```bash
# Memory usage validation
python scripts/monitoring/benchmark_memory.py

# Feature engineering performance
python scripts/monitoring/benchmark_features.py

# Model training validation
python scripts/monitoring/validate_model_performance.py
```

## Maintenance Procedures

### Regular Maintenance Tasks

```bash
# Weekly: Update dependencies
pip install --upgrade -r requirements.txt

# Weekly: Validate data quality
python scripts/maintenance/validate_data_quality.py

# Monthly: Retrain models with new data
python pipeline.py full --force --config production

# Monthly: Archive old logs
python scripts/maintenance/archive_logs.py
```

### Model Updates

```bash
# Incremental retraining
python scripts/model_retraining/retrain_incremental.py

# Full retraining with new data
python scripts/model_retraining/retrain_full.py

# A/B testing new models
python scripts/model_retraining/ab_test_models.py
```

### Data Pipeline Maintenance

```bash
# Update data sources
python scripts/etl/update_data_sources.py

# Validate data schema changes
python scripts/etl/validate_schema.py

# Refresh feature engineering
python scripts/feature_engineering/refresh_features.py
```

## Troubleshooting

### Common Issues

#### Memory Issues
```bash
# Check memory usage
python -c "import psutil; print(f'Memory: {psutil.virtual_memory().percent}%')"

# Reduce memory usage
export MAX_MEMORY_GB=16
python pipeline.py full --config production
```

#### Performance Issues
```bash
# Profile pipeline execution
python -m cProfile -o profile.out pipeline.py full --config production

# Analyze bottlenecks
python scripts/debugging/analyze_performance.py profile.out
```

#### Data Quality Issues
```bash
# Run data validation
python -c "from src.core.utils.temporal_validator import validate_and_report; validate_and_report()"

# Check for data leakage
python scripts/validation/check_leakage.py
```

### Emergency Procedures

```bash
# Stop running pipeline
pkill -f "python pipeline.py"

# Rollback to previous model version
python scripts/maintenance/rollback_model.py

# Emergency data recovery
python scripts/maintenance/emergency_recovery.py
```

## Security Considerations

### Production Security

```bash
# Use secrets management
export DATABASE_PASSWORD=$(vault read -field=password secret/fmcg/db)

# Enable audit logging
export AUDIT_LOGGING=true

# Network security
# Restrict container network access
docker run --network host fmcg-pipeline:latest

# File permissions
chmod 600 config/production_config.json
chmod 700 models/
```

### Access Control

```bash
# Create service account
useradd -r -s /bin/false fmcg-service

# Set proper permissions
chown -R fmcg-service:fmcg-service /app/data
chown -R fmcg-service:fmcg-service /app/models
```

## Scaling and Optimization

### Horizontal Scaling

```yaml
# Kubernetes deployment for scaling
apiVersion: apps/v1
kind: Deployment
metadata:
  name: fmcg-pipeline
spec:
  replicas: 3
  selector:
    matchLabels:
      app: fmcg-pipeline
  template:
    spec:
      containers:
      - name: pipeline
        image: fmcg-pipeline:latest
        resources:
          requests:
            cpu: "4"
            memory: "16Gi"
          limits:
            cpu: "8"
            memory: "32Gi"
```

### Performance Optimization

```bash
# Optimize for your hardware
export N_JOBS=8
export MAX_MEMORY_GB=32

# Use optimized libraries
export USE_OPTIMIZED_XGBOOST=true
export USE_GPU_ACCELERATION=false  # Set to true if GPU available
```

## Backup and Recovery

### Backup Strategy

```bash
# Daily data backup
0 2 * * * /app/scripts/backup/daily_backup.sh

# Weekly model backup
0 3 * * 0 /app/scripts/backup/model_backup.sh

# Monthly configuration backup
0 4 1 * * /app/scripts/backup/config_backup.sh
```

### Disaster Recovery

```bash
# Restore from backup
/app/scripts/recovery/restore_from_backup.sh /path/to/backup

# Failover procedure
/app/scripts/recovery/failover.sh

# Data integrity check
/app/scripts/recovery/validate_integrity.sh
```

## Support and Maintenance

### Monitoring Dashboards

- **Grafana**: Pipeline metrics and performance
- **Kibana**: Log aggregation and analysis
- **Prometheus**: Time-series metrics collection

### Alert Configuration

```yaml
# Alert rules
groups:
- name: fmcg_pipeline
  rules:
  - alert: PipelineFailed
    expr: fmcg_pipeline_status != 0
    for: 5m
    labels:
      severity: critical
  - alert: HighMemoryUsage
    expr: fmcg_memory_usage_percent > 90
    for: 10m
    labels:
      severity: warning
```

### Contact Information

- **Development Team**: datastorm@fmcg-analytics.com
- **Infrastructure**: infra@fmcg-analytics.com
- **Emergency**: +1-555-FMCG-911

---

## Appendix: Configuration Reference

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `FMCG_ENVIRONMENT` | Environment mode | `development` |
| `FMCG_PIPELINE_STRICT_MODE` | Enable strict validation | `false` |
| `MAX_MEMORY_GB` | Memory limit in GB | `20` |
| `N_JOBS` | Parallel jobs | `-1` |

### Configuration Files

- `config/production_config.json`: Main production configuration
- `config/production_config_template.json`: Configuration template
- `.env.production`: Environment-specific secrets

### Directory Structure

```
datastorm/
├── config/           # Configuration files
├── data/            # Data pipeline artifacts
├── models/          # Trained models
├── logs/            # Application logs
├── reports/         # Generated reports
├── scripts/         # Utility scripts
└── src/            # Source code
```