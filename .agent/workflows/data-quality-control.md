---
description: Quy trình kiểm soát chất lượng dữ liệu cho DataStorm
---

# Data Quality Control Workflow

Quy trình kiểm tra và đảm bảo chất lượng dữ liệu trước khi đưa vào pipeline.

## 1. Kiểm tra dữ liệu đầu vào

// turbo
```bash
python -c "from src.pipeline_steps import step1_ingestion; step1_ingestion.run()"
```

**Validation checks:**
- Schema consistency (columns, dtypes)
- Missing values threshold (< 5%)
- Date range validity
- Duplicate detection

## 2. Data Profiling

```python
from src.1_data_ingestion.data_explorer import DataExplorer
from src.1_data_ingestion.statistical_analyzer import StatisticalAnalyzer

explorer = DataExplorer(df)
stats = StatisticalAnalyzer(df)
report = stats.generate_report()
```

**Output locations:**
- `data/1_raw/` - Raw ingested data
- `reports/data_quality/` - Quality reports

## 3. Cleaning Pipeline

// turbo
```bash
python -c "from src.pipeline_steps import step2_processing; step2_processing.run()"
```

**Transformations applied:**
- Outlier handling (IQR method, upper_bound = Q3 + 3*IQR)
- Missing value imputation
- Type casting và normalization
- Duplicate removal

## 4. Validation Tests

// turbo
```bash
python -m pytest tests/ -m "unit" -v
```

**Test categories:**
- `data_quality_tests.py` - Schema, completeness, uniqueness
- `business_tests.py` - Business rule validation
- `feature_tests.py` - Feature engineering outputs

## 5. Data Validation Module

```python
from src.4_data_validation import DataQualityEvaluator

evaluator = DataQualityEvaluator(data_path="data/3_features")
results = evaluator.run_all_tests()
evaluator.generate_report(output_path="reports/validation")
```

## 6. Quality Thresholds

| Metric | Threshold | Action if Failed |
|--------|-----------|------------------|
| Missing values | < 5% | Impute or remove |
| Duplicates | < 1% | Remove duplicates |
| Outliers | < 3% | Cap hoặc log transform |
| Schema match | 100% | Fix schema issues |
| Date continuity | > 95% | Fill missing dates |

## 7. Monitoring Alerts

Khi chất lượng dữ liệu vi phạm thresholds:

```python
from src.core.utils.monitoring import DataQualityMonitor

monitor = DataQualityMonitor()
monitor.check_and_alert(
    df=processed_data,
    thresholds={
        "missing_pct": 0.05,
        "duplicate_pct": 0.01,
        "outlier_pct": 0.03
    }
)
```
