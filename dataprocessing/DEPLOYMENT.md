# FMCG Sales Platform - Production Deployment Guide

## 📋 Pre-Deployment Checklist

### ✅ System Requirements
- **OS**: Linux/Windows/macOS
- **Python**: 3.11+
- **Docker**: 24.0+
- **RAM**: 16GB+ recommended
- **Disk**: 50GB+ free space

### ✅ Network Requirements
- **PostgreSQL**: Port 5432
- **Neo4j**: Port 7474 (HTTP), 7687 (Bolt)
- **Internet**: Required for package installation

## 🚀 Production Deployment

### Step 1: Environment Setup
```bash
# Clone repository
git clone <repository-url>
cd dataprocessing

# Create production virtual environment
python -m venv venv_prod
source venv_prod/bin/activate  # Linux/Mac
# or: venv_prod\Scripts\activate  # Windows

# Install production dependencies
pip install -r requirements.txt
```

### Step 2: Configuration
```bash
# Copy and configure environment
cp ENV_TEMPLATE.md .env

# Edit .env with production values:
# - DATABASE_URL=postgresql://user:pass@host:5432/db
# - NEO4J_URI=bolt://host:7687
# - NEO4J_USER=user
# - NEO4J_PASSWORD=password
```

### Step 3: Database Infrastructure
```bash
# Start production databases
docker-compose -f docker-compose.prod.yml up -d

# Wait for services to be healthy
docker-compose ps

# Initialize database schemas
python scripts/setup/database_setup.py
```

### Step 4: Data Pipeline Execution
```bash
# Load production data (modify paths as needed)
python scripts/etl/data_loader.py \
  --input /path/to/production/data.csv \
  --batch-size 10000

# Load to Neo4j
python scripts/etl/main_pipeline.py \
  --data-path data/2_cleaned/fmcg_sales_cleaned.parquet
```

### Step 5: Feature Engineering
```bash
# Run production feature engineering
cd src/3_feaure_enrichmens

python feature_pipeline.py \
  --input ../../../data/2_cleaned/fmcg_sales_cleaned.parquet \
  --output ../../../data/3_features \
  --target-features 100 \
  --target-column units_sold
```

### Step 6: Quality Validation
```bash
# Run comprehensive quality checks
python scripts/automation/run_daily_consistency_check.py \
  --alert-threshold critical \
  --email-notifications true
```

## 🔧 Production Configuration

### Environment Variables (.env)
```bash
# Database Configuration
DATABASE_URL=postgresql://prod_user:secure_pass@prod-host:5432/fmcg_prod
NEO4J_URI=bolt://prod-neo4j-host:7687
NEO4J_USER=prod_user
NEO4J_PASSWORD=secure_neo4j_pass

# Application Settings
LOG_LEVEL=INFO
MAX_WORKERS=4
BATCH_SIZE=50000

# Monitoring
ALERT_EMAIL=alerts@company.com
SLACK_WEBHOOK=https://hooks.slack.com/services/...
```

### Docker Production Setup
```yaml
# docker-compose.prod.yml
version: '3.8'
services:
  postgres:
    image: postgres:15
    environment:
      POSTGRES_DB: fmcg_prod
      POSTGRES_USER: prod_user
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
    volumes:
      - postgres_prod_data:/var/lib/postgresql/data
      - ./configs/init.sql:/docker-entrypoint-initdb.d/init.sql
    ports:
      - "5432:5432"

  neo4j:
    image: neo4j:5.15
    environment:
      NEO4J_AUTH: ${NEO4J_AUTH}
      NEO4J_PLUGINS: '["graph-data-science"]'
    volumes:
      - neo4j_prod_data:/data
    ports:
      - "7474:7474"
      - "7687:7687"

volumes:
  postgres_prod_data:
  neo4j_prod_data:
```

## 📊 Monitoring & Maintenance

### Daily Operations
```bash
# Automated daily checks (via cron)
0 6 * * * /path/to/venv_prod/bin/python scripts/automation/run_daily_consistency_check.py

# Log rotation
0 2 * * * logrotate /etc/logrotate.d/fmcg-platform
```

### Health Checks
```bash
# Database connectivity
python -c "from src.utils.config import get_db_connection; conn = get_db_connection(); print('✅ DB Connected')"

# Pipeline status
python -c "import polars as pl; df = pl.read_parquet('data/3_features/final_selected_features.parquet'); print(f'✅ Features: {df.shape}')"

# System resources
df -h
free -h
```

### Backup Strategy
```bash
# Database backups
0 1 * * * pg_dump fmcg_prod > /backups/fmcg_$(date +\%Y\%m\%d).sql
0 2 * * * neo4j-admin database dump neo4j --to-path=/backups/neo4j_$(date +\%Y\%m\%d).dump

# Data pipeline backups
0 3 * * * tar -czf /backups/data_$(date +\%Y\%m\%d).tar.gz data/
```

## 🚨 Troubleshooting

### Common Issues

#### 1. Memory Issues
```bash
# Increase Docker memory limits
docker system prune -a
echo "vm.overcommit_memory=1" >> /etc/sysctl.conf

# Use chunked processing
python feature_pipeline.py --chunk-size 10000
```

#### 2. Database Connection Issues
```bash
# Check connectivity
telnet prod-host 5432
telnet prod-neo4j-host 7687

# Validate credentials
python -c "import os; from sqlalchemy import create_engine; engine = create_engine(os.getenv('DATABASE_URL')); engine.connect()"
```

#### 3. Pipeline Failures
```bash
# Check logs
tail -f logs/pipeline.log

# Debug mode
cd src/3_feaure_enrichmens
python feature_pipeline.py --debug --log-level DEBUG
```

## 📈 Performance Optimization

### Database Tuning
```sql
-- PostgreSQL optimizations
ALTER SYSTEM SET shared_buffers = '2GB';
ALTER SYSTEM SET work_mem = '64MB';
ALTER SYSTEM SET maintenance_work_mem = '512MB';
ALTER SYSTEM SET checkpoint_completion_target = 0.9;

-- Neo4j memory settings
dbms.memory.heap.initial_size=2G
dbms.memory.heap.max_size=4G
dbms.memory.pagecache.size=2G
```

### Pipeline Optimization
```python
# In feature_pipeline.py
config = {
    'n_workers': 4,           # Parallel processing
    'chunk_size': 50000,      # Memory-efficient chunks
    'cache_intermediate': True # Reuse computations
}
```

## 🔒 Security Considerations

### Data Protection
- Encrypt sensitive columns at rest
- Use HTTPS for all API communications
- Implement row-level security in databases
- Regular security audits and updates

### Access Control
- Principle of least privilege
- Database-level authentication
- SSH key-based access
- Audit all data access

### Compliance
- GDPR compliance for EU data
- Data retention policies
- Regular security assessments
- Incident response procedures

## 📞 Support & Escalation

### Monitoring Dashboard
- Production metrics: Grafana/Prometheus
- Alert management: PagerDuty/OpsGenie
- Log aggregation: ELK Stack

### Emergency Contacts
- DevOps Lead: devops@company.com
- Data Engineering: data-eng@company.com
- Database Admin: dba@company.com

---

**🎯 Deployment Complete - System Ready for Production!**
