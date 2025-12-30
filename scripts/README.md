# Scripts Directory

This directory contains utility scripts for various operational tasks in the DataStorm platform.

## 📁 Directory Structure

```
scripts/
├── analytics/          # Neo4j graph analytics
├── automation/         # Scheduled tasks & monitoring
├── etl/               # Extract, Transform, Load processes
├── validation/        # Data & model validation (NEW)
├── create_dashboard_data.py
├── generate_charts.py
└── generate_alerts.py
```

---

## 📊 Analytics (`analytics/`)

**Purpose**: Neo4j graph database analytics and reporting

**Scripts**:
- `neo4j_core_analytics.py` - Core graph analytics (PageRank, community detection)
- `neo4j_insights_report.py` - Generate insights from graph
- `generate_mock_analytics.py` - Create sample analytics data

**Usage**:
```bash
python scripts/analytics/neo4j_core_analytics.py
```

---

## 🤖 Automation (`automation/`)

**Purpose**: Scheduled tasks and automated monitoring

**Scripts**:
- `run_daily_consistency_check.py` - Daily data quality checks
- `setup_alerts.py` - Configure alert thresholds

**Usage**:
```bash
# Run daily check
python scripts/automation/run_daily_consistency_check.py

# Setup alerts
python scripts/automation/setup_alerts.py
```

---

## 🔄 ETL (`etl/`)

**Purpose**: Data extraction, transformation, and loading

**Scripts**:
- `load_to_neo4j.py` - Load transaction data to Neo4j
- `load_sample_to_neo4j.py` - Load sample dataset
- `fmcg_analytics.py` - FMCG-specific transformations
- `sample_queries.py` - Example Cypher queries

**Usage**:
```bash
# Load full dataset
python scripts/etl/load_to_neo4j.py

# Load sample (faster)
python scripts/etl/load_sample_to_neo4j.py
```

---

## ✅ Validation (`validation/`)

**Purpose**: Validate data quality and model outputs

**Scripts**:
- `check_issues.py` - Check for data/model issues
- *(More to be added)*

**Usage**:
```bash
python scripts/validation/check_issues.py
```

---

## 📈 Visualization & Reporting

**Standalone Scripts**:

### `create_dashboard_data.py`
**Purpose**: Aggregate all module outputs into single dashboard file

**Output**: `data/5_business/dashboard_data.json`

**Usage**:
```bash
python scripts/create_dashboard_data.py
```

### `generate_charts.py`
**Purpose**: Generate visualizations from module outputs

**Output**: `reports/charts/` (6 chart types)

**Usage**:
```bash
python scripts/generate_charts.py
```

**Charts Created**:
1. Channel performance (bar charts)
2. ABC-XYZ matrix (heatmap)
3. Geographic distribution (regional demand)
4. Customer segments (pie + histogram)
5. Inventory risk (bar chart)
6. Market basket (scatter plot)

### `generate_alerts.py`
**Purpose**: Monitor KPIs and generate business alerts

**Output**: `reports/alerts/` (JSON files)

**Usage**:
```bash
python scripts/generate_alerts.py
```

**Alert Types**:
1. Stockout risks (HIGH priority)
2. Demand anomalies (MEDIUM)
3. Pricing alerts (MEDIUM)
4. Customer churn (HIGH for high-value)

---

## 🔧 Development Workflow

**Typical Sequence**:

```bash
# 1. Run main pipeline (creates data)
python run_modular_pipeline.py

# 2. Generate dashboard data
python scripts/create_dashboard_data.py

# 3. Create charts
python scripts/generate_charts.py

# 4. Generate alerts
python scripts/generate_alerts.py

# 5. Validate outputs
python scripts/validation/check_issues.py
```

---

## 📝 Adding New Scripts

**Guidelines**:

1. **Choose appropriate directory**:
   - ETL operations → `etl/`
   - Scheduled tasks → `automation/`
   - Analytics → `analytics/`
   - Validation → `validation/`

2. **Naming convention**: `verb_noun.py`
   - Examples: `load_data.py`, `generate_report.py`, `check_quality.py`

3. **Required structure**:
   ```python
   """
   Script Name
   
   Description of what it does.
   """
   
   def main():
       # Main logic
       pass
   
   if __name__ == "__main__":
       main()
   ```

4. **Update this README** with usage instructions

---

## 🚀 Quick Reference

| Task | Command |
|------|---------|
| Load to Neo4j | `python scripts/etl/load_to_neo4j.py` |
| Graph analytics | `python scripts/analytics/neo4j_core_analytics.py` |
| Dashboard data | `python scripts/create_dashboard_data.py` |
| Charts | `python scripts/generate_charts.py` |
| Alerts | `python scripts/generate_alerts.py` |
| Validation | `python scripts/validation/check_issues.py` |

---

*Last updated: December 30, 2024*
