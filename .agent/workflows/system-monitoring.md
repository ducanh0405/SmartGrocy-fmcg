---
description: Quy trình giám sát hệ thống DataStorm
---

# System Monitoring Workflow

Quy trình giám sát và đảm bảo hoạt động ổn định của hệ thống DataStorm.

## 1. Health Check

// turbo
```bash
python -c "from src.monitoring.system_monitor import SystemMonitor; m = SystemMonitor(); m.health_check()"
```

## 2. Performance Monitoring

```python
from src.monitoring.performance_monitor import PerformanceMonitor

monitor = PerformanceMonitor()
metrics = monitor.collect_metrics()

print(f"CPU Usage: {metrics['cpu_percent']}%")
print(f"Memory Usage: {metrics['memory_percent']}%")
print(f"Disk Usage: {metrics['disk_percent']}%")
```

## 3. Pipeline Execution Monitoring

```python
from src.core.utils.monitoring import PipelineMonitor

monitor = PipelineMonitor(pipeline_name="training_pipeline")

# Start monitoring
monitor.start_run()

# Track steps
with monitor.step("data_ingestion"):
    step1_ingestion.run()

with monitor.step("feature_engineering"):
    step3_feature_eng.run()

# End and report
metrics = monitor.end_run()
```

## 4. Database Connections

### Neo4j Health Check
// turbo
```bash
python -c "from src.core.database.neo4j_manager import Neo4jManager; m = Neo4jManager(); print('Connected:', m.health_check())"
```

### PostgreSQL Health Check (nếu có)
```python
from src.core.database.postgres_manager import PostgresManager

pg = PostgresManager()
status = pg.health_check()
print(f"PostgreSQL: {'✓ OK' if status else '✗ Failed'}")
```

## 5. Model Performance Tracking

```python
from src.core.utils.monitoring import ModelMonitor

model_monitor = ModelMonitor(model_name="xgb_quantile")

# Track predictions vs actuals
model_monitor.log_predictions(
    predictions=predictions,
    actuals=actuals,
    timestamp=datetime.now()
)

# Check for drift
drift_report = model_monitor.detect_drift(
    baseline_data=training_data,
    current_data=new_data,
    threshold=0.1
)
```

## 6. Alert Configuration

```python
alert_config = {
    "channels": ["email", "slack"],
    "thresholds": {
        "cpu_percent": 85,
        "memory_percent": 90,
        "disk_percent": 85,
        "pipeline_latency_seconds": 3600,
        "model_mape_pct": 20,
        "data_freshness_hours": 24
    },
    "recipients": {
        "email": ["team@datastorm.io"],
        "slack": "#datastorm-alerts"
    }
}
```

## 7. Logging Standards

```python
import logging
from src.core.utils.logging_config import setup_logging

# Setup logging
logger = setup_logging(
    log_level="INFO",
    log_file="logs/datastorm.log",
    rotation="daily",
    retention_days=30
)

# Usage
logger.info("Pipeline started", extra={"pipeline": "training", "step": 1})
logger.warning("High memory usage", extra={"memory_pct": 85})
logger.error("Model training failed", exc_info=True)
```

**Log format:**
```
2026-01-14 21:30:00 | INFO | pipeline.training | Pipeline started | {"pipeline": "training", "step": 1}
```

## 8. Scheduled Monitoring

// turbo
```bash
# Run daily health check (crontab example)
# 0 6 * * * python -m src.monitoring.daily_check
python -m src.monitoring.system_monitor
```

## 9. Dashboard Metrics

Metrics được export to Neo4j cho dashboard:

```cypher
CREATE (m:SystemMetric {
    timestamp: datetime(),
    cpu_percent: $cpu,
    memory_percent: $memory,
    active_pipelines: $pipelines,
    model_accuracy: $accuracy
})
```

## 10. Incident Response

| Severity | Condition | Response Time | Action |
|----------|-----------|---------------|--------|
| **P1** | System down | < 15 min | Immediate escalation |
| **P2** | Pipeline failed | < 1 hour | Investigate & fix |
| **P3** | Performance degraded | < 4 hours | Monitor & optimize |
| **P4** | Warning alerts | < 24 hours | Review & plan |

## 11. Backup & Recovery

```bash
# Backup Neo4j database
python scripts/backup/backup_neo4j.py --output backups/

# Backup model artifacts
python scripts/backup/backup_models.py --output backups/models/

# Verify backups
python scripts/backup/verify_backups.py
```
