# FMCG Sales Data Processing & Forecasting Platform

A production-ready data engineering platform for FMCG (Fast-Moving Consumer Goods) sales forecasting, featuring end-to-end ETL pipelines, advanced feature engineering, and automated data validation.

## 🚀 Key Features

- **Complete Data Pipeline**: Raw data → Cleaned → Features → ML-ready
- **6-Stage Feature Engineering**: Temporal, aggregated, exogenous, promotional, interaction, and selection
- **Multi-Database Support**: PostgreSQL (warehouse) + Neo4j (graph analytics)
- **Automated Quality Checks**: Daily consistency validation with alerting
- **Production-Ready**: Optimized for performance and scalability

## 🏗️ Production Structure

```
dataprocessing/
├── configs/                    # Configuration management
│   ├── data_config.yaml       # Data processing parameters
│   ├── feature_config.yaml    # Feature engineering settings
│   ├── credentials.yaml       # Database credentials
│   └── db.yaml               # Database connections
├── data/                      # Data pipeline stages
│   ├── 0_raw/                # Raw source data
│   ├── 1_parquet/            # Converted formats
│   ├── 2_cleaned/            # Cleaned datasets
│   └── 3_features/           # ML-ready features
├── scripts/                   # Production executables
│   ├── etl/                  # ETL pipelines
│   ├── automation/           # Scheduled jobs
│   └── gen_sample_data/      # Data utilities
├── src/                      # Core modules
│   ├── 1_data_ingestion/     # Data acquisition
│   ├── 2_data_processing/    # Cleaning & transformation
│   ├── 3_feaure_enrichmens/  # Feature engineering (6 workstreams)
│   └── 4_data_validation/    # Quality assurance
├── models/                   # dbt transformation models
├── logs/                     # Application logs
├── reports/                  # Quality & consistency reports
└── requirements.txt          # Production dependencies
```

## 🚀 Quick Start

### 1. Environment Setup

```bash
# Clone repository and navigate to project
cd dataprocessing

# Create virtual environment
python -m venv venv
venv\Scripts\activate  # On Windows

# Install Python dependencies
pip install -r requirements.txt
```

### 2. Sample Data Setup

**Main Sample File:** `data/sample/sample_fmcg_sales_1percent_timebased.parquet`

This is the **primary sample file** used across all project workflows:
- 10,950 rows (1% time-based sample)
- Date range: 2021-01-01 to 2023-12-31
- 33 columns with complete FMCG sales data

```bash
# Check sample data
python scripts/check_sample_data.py

# If sample file doesn't exist, create it
python scripts/gen_sample_data/create_time_based_sample.py
```

### 2. Configuration Setup

```bash
# Copy environment template and configure credentials
cp ENV_TEMPLATE.md .env
# Edit .env file with your actual database credentials
```

### 3. Database Setup

```bash
# Start Docker containers (PostgreSQL + Neo4j)
docker-compose up -d

# Setup database schemas
python scripts/setup/database_setup.py
```

### 4. Data Pipeline Execution

#### Option A: Full Production Pipeline
```bash
# Load and process full dataset (1M rows)
python scripts/etl/data_loader.py
python scripts/etl/main_pipeline.py

# Run feature engineering on full data
cd src/3_feaure_enrichmens
python feature_pipeline.py --input ../../../data/2_cleaned/fmcg_sales_cleaned.parquet --output ../../../data/3_features --target-features 100
```

#### Option B: Sample Data for Testing
```bash
# Load sample data (10K rows for testing)
python scripts/etl/load_sample_to_neo4j.py

# Run feature engineering on sample
cd src/3_feaure_enrichmens
python feature_pipeline.py  # Uses sample data by default
```

### 5. Quality Assurance

```bash
# Run automated consistency checks
python scripts/automation/run_daily_consistency_check.py

# Check reports in reports/ directory
cat reports/daily_summary_$(date +%Y%m%d).txt
```

## 📊 Data Pipeline Architecture

### 4-Stage Data Processing Pipeline

1. **📥 Data Ingestion** (`src/1_data_ingestion/`)
   - Raw data acquisition and initial validation
   - Statistical analysis and data profiling

2. **🧹 Data Processing** (`src/2_data_processing/`)
   - Data cleaning and normalization
   - Outlier detection and handling
   - Business rule validation

3. **🔧 Feature Engineering** (`src/3_feaure_enrichmens/`)
   - **6 Workstreams**: Temporal → Aggregated → Exogenous → Promotional → Interaction → Selection
   - Advanced feature creation with domain expertise
   - Automated feature selection and scaling

4. **✅ Data Validation** (`src/4_data_validation/`)
   - Automated quality checks and consistency validation
   - Statistical monitoring and alerting

### 🎯 Production Datasets

| Dataset | Location | Size | Purpose |
|---------|----------|------|---------|
| **Full Dataset** | `data/2_cleaned/fmcg_sales_cleaned.parquet` | ~1M rows | Production training |
| **Sample Dataset** | `data/sample/sample_fmcg_sales_1percent_timebased.parquet` | 10K rows | Testing & development |
| **Features** | `data/3_features/final_selected_features.parquet` | ML-ready | Model input |

## 🛠️ Technology Stack

### Core Technologies
- **Python 3.11+**: Primary development language
- **Polars**: High-performance DataFrame operations
- **Pandas**: Data manipulation and analysis

### Databases & Storage
- **PostgreSQL**: Relational data warehouse
- **Neo4j**: Graph database for relationship analytics
- **Parquet**: Optimized columnar storage
- **Docker**: Containerized database services

### Machine Learning & Analytics
- **Scikit-learn**: Feature preprocessing and scaling
- **LightGBM**: Gradient boosting algorithms
- **dbt**: Data transformation and modeling
- **Plotly**: Interactive visualizations

### Automation & Monitoring
- **SQLAlchemy**: Database ORM and connections
- **Loguru**: Structured logging
- **Automated Scripts**: Daily consistency checks
- **Configuration Management**: YAML-based configs

## 📁 Production Components

### 🔧 Core Modules (`src/`)

#### 1. Data Ingestion (`1_data_ingestion/`)
- `ingest.py`: Raw data acquisition and initial processing
- `data_explorer.py`: Data profiling and statistical analysis
- `statistical_analyzer.py`: Advanced analytics and insights

#### 2. Data Processing (`2_data_processing/`)
- `cleaning.py`: Data cleaning and standardization
- `normalization.py`: Feature scaling and transformation
- `outlier_handling.py`: Automated outlier detection
- `_1data_cleaner.py`: Legacy cleaning utilities

#### 3. Feature Engineering (`3_feaure_enrichmens/`)
**6-Workstream Advanced Feature Pipeline:**
- `WS1.py`: Temporal features (lags, rolling stats, seasonality)
- `WS2.py`: Aggregated features (store/category hierarchies)
- `WS3.py`: Exogenous features (weather, stock, supply chain)
- `WS4.py`: Promotional features (discounts, campaigns)
- `WS5.py`: Interaction features (cross-variable relationships)
- `WS6.py`: Feature selection (quality checks, scaling, selection)
- `feature_pipeline.py`: Main orchestration engine

#### 4. Data Validation (`4_data_validation/`)
- `consistency_checker.py`: Automated data quality validation
- `automated_consistency_checker.py`: Scheduled monitoring jobs
- `evaluation.py`: Model evaluation and metrics

### 🚀 Production Scripts (`scripts/`)

#### ETL Pipelines (`etl/`)
- `data_loader.py`: PostgreSQL bulk loading with chunking
- `main_pipeline.py`: Neo4j graph database loading
- `load_sample_to_neo4j.py`: Sample data loading utilities
- `fmcg_analytics.py`: Business intelligence queries
- `sample_queries.py`: Analytics and reporting queries

#### Automation (`automation/`)
- `run_daily_consistency_check.py`: Automated quality monitoring
- `setup_alerts.py`: Alert configuration and notifications

#### Utilities (`gen_sample_data/`, `setup/`)
- `create_time_based_sample.py`: Production sample generation
- `database_setup.py`: Database initialization and schema setup

### ⚙️ Configuration Management (`configs/`)
- `data_config.yaml`: Data processing parameters and thresholds
- `feature_config.yaml`: Feature engineering hyperparameters
- `credentials.yaml`: Database and service credentials
- `db.yaml`: Database connection configurations
- `automated_checks_config.json`: Quality monitoring rules

## 🔒 Production Deployment

### Environment Setup
```bash
# 1. Clone repository
git clone <repository-url>
cd dataprocessing

# 2. Setup virtual environment
python -m venv venv
venv\Scripts\activate  # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
cp ENV_TEMPLATE.md .env
# Edit .env with production credentials

# 5. Start services
docker-compose up -d

# 6. Initialize databases
python scripts/setup/database_setup.py

# 7. Run data pipeline
python scripts/etl/data_loader.py
cd src/3_feaure_enrichmens && python feature_pipeline.py
```

### Security & Configuration
- **Credentials**: Stored in `configs/credentials.yaml` (encrypted in production)
- **Environment Variables**: Sensitive data via `.env` file
- **Access Control**: Database-level authentication and authorization
- **Audit Logging**: All operations logged in `logs/` directory

### Monitoring & Maintenance
```bash
# Daily quality checks
python scripts/automation/run_daily_consistency_check.py

# Check system health
# - View reports/ for quality metrics
# - Check logs/ for system events
# - Monitor data/ for pipeline status
```

## 🔧 Development

### Adding New Data Sources
1. Add ingestion logic in `src/data_ingestion/`
2. Update configurations in `configs/`
3. Add loading logic to `scripts/etl/data_loader.py`

### Database Operations
```bash
# Test connection
python scripts/etl/utils.py

# Setup database
python scripts/setup/database_setup.py
```

## 📈 Data Schema

### Main Sales Table
```sql
CREATE TABLE fmcg_sales_data (
    date DATE,
    store_id VARCHAR(50),
    sku_id VARCHAR(50),
    units_sold INTEGER,
    gross_sales DECIMAL(12,2),
    net_sales DECIMAL(12,2),
    -- ... additional columns
);
```

## 🚀 Production Usage

### Quick Commands
```bash
# Feature Engineering Pipeline
cd src/3_feaure_enrichmens && python feature_pipeline.py

# Quality Monitoring
python scripts/automation/run_daily_consistency_check.py

# Database Operations
python scripts/etl/data_loader.py      # PostgreSQL loading
python scripts/etl/main_pipeline.py    # Neo4j loading
```

### API Endpoints (Future)
- `/health` - System health check
- `/features` - Feature engineering status
- `/quality` - Data quality metrics
- `/predictions` - ML model serving

## 🤝 Development & Contribution

### Code Standards
- Use type hints and docstrings
- Follow PEP 8 style guidelines
- Add unit tests for new features
- Update documentation for API changes

### Branch Strategy
- `main`: Production-ready code
- `develop`: Integration branch
- `feature/*`: Feature development
- `hotfix/*`: Critical fixes

### Testing
```bash
# Run feature engineering tests
cd src/3_feaure_enrichmens && python -m pytest

# Run data validation tests
cd src/4_data_validation && python -m pytest

# Run ETL tests
cd scripts/etl && python -m pytest
```

## 📋 Roadmap

### Phase 1 ✅ (Current)
- Complete ETL pipeline
- Advanced feature engineering (6 workstreams)
- Automated quality monitoring
- Multi-database architecture

### Phase 2 🔄 (Next)
- ML model training pipelines
- REST API for model serving
- Real-time data processing
- Advanced monitoring dashboard

### Phase 3 📅 (Future)
- Cloud deployment (AWS/GCP)
- Streaming data integration
- A/B testing framework
- Automated retraining pipelines

## 📞 Support & Documentation

- **Architecture Docs**: See individual module READMEs
- **API Reference**: Inline code documentation
- **Troubleshooting**: Check `logs/` and `reports/` directories
- **Issues**: Use GitHub issues for bug reports

---

**🎯 Ready for Production Deployment!**