# FMCG Sales Forecasting - Data Validation Tests

## Tổng quan

Hệ thống data validation bao gồm **6 categories test** chính với tổng cộng **30+ individual tests** để đảm bảo chất lượng dữ liệu và model performance trong pipeline FMCG forecasting.

## 📊 Cấu trúc Test Categories

### 1. 🔥 SMOKE TESTS
Các test cơ bản để validate performance và ML functionality.

#### Tests:
- **load_performance**: Kiểm tra data load trong thời gian hợp lý (< 30s)
- **reasonable_dimensions**: Validate dataset có kích thước hợp lý (1K-5M rows, 10-500 cols)
- **memory_usage**: Kiểm tra memory usage < 500 MB
- **train_test_split**: Test train/test split functionality
- **model_fit_predict**: Test basic ML model fit & predict
- **predictions_not_constant**: Validate predictions không phải constant
- **valid_ranges**: Test predictions trong valid ranges
- **mape_computable**: Test MAPE có thể tính toán được
- **feature_scaling**: Test feature scaling hoạt động
- **cross_validation**: Test cross-validation hoạt động
- **reproducible_predictions**: Test predictions reproducible

**Mục đích**: Đảm bảo basic ML workflow hoạt động trước khi chạy các test nâng cao.

---

### 2. 📊 DATA QUALITY TESTS
Kiểm tra completeness, types, và target distribution.

#### Tests:
- **data_completeness**: Missing values < 5%
- **data_types**: Data types phù hợp, không có mixed types
- **column_names**: Column names sạch, không có special characters
- **target_distribution**: Target distribution hợp lý (mean 50-150, min ≥ 0, zeros < 5%)
- **target_outliers**: Target có reasonable outliers (không có negative, outliers < 5%)

**Mục đích**: Đảm bảo data quality cơ bản trước khi feature engineering.

---

### 3. 📦 FEATURE COMPLETENESS TESTS
Validate feature set đầy đủ và tính toán đúng.

#### Tests:
- **feature_calculations**: Feature calculations không có NaN/Inf values
- **temporal_features**: Temporal features valid (date range hợp lý, temporal patterns)
- **temporal_features_complete**: Temporal features đầy đủ (lag, rolling, etc.)
- **promotional_features**: Promotional features có đủ (promo_flag, discount, etc.)
- **core_features**: Core features có mặt (store, product, pricing, inventory)
- **feature_quantity**: Số lượng features hợp lý (20-200 features)
- **feature_coverage**: Feature coverage đa dạng (temporal, promotional, pricing, etc.)

**Mục đích**: Đảm bảo feature engineering tạo ra feature set comprehensive.

---

### 4. 🎯 PREDICTIVE POWER TESTS
Test model predictive power và data leakage.

#### Tests:
- **strong_predictors**: Features có predictive power (correlation > 0.3)
- **feature_importance**: Feature importance valid (không có NaN/negative values)
- **correlation_matrix**: Correlation matrix valid (diagonal = 1, no NaN)
- **leakage_check**: Không có data leakage (temporal ordering preserved)
- **split_ratio**: Train/test split ratio hợp lý (60-90% train)
- **standardization**: Feature scaling appropriate
- **model_training**: Models trained và saved thành công
- **validation_readiness**: Validation pipeline ready (metrics, predictions available)

**Mục đích**: Đảm bảo model có predictive power và không bị data leakage.

---

### 5. 💼 BUSINESS LOGIC TESTS
Validate business constraints và relationships.

#### Tests:
- **business_constraints**: Business rules enforced (non-negative sales, reasonable limits, margin constraints)
- **business_relationships**: Business relationships valid (price-sales correlation, promotional impact, seasonal patterns)

**Mục đích**: Đảm bảo predictions phù hợp với business logic và constraints.

---

### 6. 🔧 INTEGRATION TESTS
Test end-to-end pipeline và submission format.

#### Tests:
- **full_pipeline**: Full pipeline executed successfully
- **model_save_load**: Models có thể save/load thành công
- **submission_format**: Submission format đúng (q_05, q_25, q_50, q_75, q_95)
- **performance_regression**: No performance regression (R² ≥ 0.5, MAPE ≤ 50%)
- **pipeline_stability**: Pipeline stable (memory efficient, no duplicates)
- **data_format_compatibility**: Data format compatible (no special chars)
- **etl_processing**: ETL scripts available
- **neo4j_connectivity**: Neo4j integration configured

**Mục đích**: Đảm bảo toàn bộ pipeline hoạt động end-to-end.

---

## 📈 Test Results Structure

Mỗi test trả về kết quả với format:

```python
{
    "test_name": "test_result",
    "success": True/False,
    "status": "Detailed status message",
    "expected": "Expected outcome description"
}
```

### Success Criteria:
- **✅ PASS**: Test passed, data quality good
- **❌ FAIL**: Test failed, issues found
- **⚠️ WARNING**: Test passed but with warnings

---

## 🚀 Cách sử dụng

### Chạy toàn bộ tests:
```bash
python -m src.4_data_validation.comprehensive_data_evaluation
```

### Chạy specific category:
```python
from src.4_data_validation.tests import smoke_tests, data_quality_tests
# etc.
```

### Tích hợp vào pipeline:
Tests được tự động chạy trong pipeline step 5 (Data Validation).

---

## 📋 Quality Gates

### Critical Requirements:
- ✅ Data completeness > 95%
- ✅ No data leakage
- ✅ Model performance: R² ≥ 0.5, MAPE ≤ 50%
- ✅ Submission format correct
- ✅ Business constraints satisfied

### Recommended:
- ⚠️ Memory usage < 500MB
- ⚠️ Feature coverage across 5+ categories
- ⚠️ Temporal features > 10
- ⚠️ Promotional features > 5

---

## 🔧 Test Dependencies

### Required Files:
- `data/3_features/final_selected_features.parquet` - Master feature table
- `models/xgboost_quantile/` - Trained models
- `data/4_predictions/evaluation_metrics.json` - Model metrics
- `data/splits/` - Train/test splits

### Optional Files:
- `models/xgboost_quantile/feature_importance.csv` - Feature importance
- `models/xgboost_quantile/shap_importance.json` - SHAP analysis
- `data/splits/temporal_split_metadata.json` - Split metadata

---

## 🐛 Troubleshooting

### Common Issues:
1. **Memory issues**: Check data types, use memory optimization
2. **Missing features**: Verify feature engineering pipeline
3. **Model failures**: Check model training completed
4. **Data leakage**: Verify temporal split logic
5. **Performance regression**: Check feature quality and model parameters

### Debug Mode:
```python
# Run with verbose logging
import logging
logging.basicConfig(level=logging.DEBUG)
```

---

## 📊 Test Coverage

- **Data Quality**: 100% (completeness, types, distributions)
- **Feature Engineering**: 95% (calculations, temporal, promotional)
- **Model Validation**: 90% (predictive power, leakage, performance)
- **Business Logic**: 85% (constraints, relationships)
- **Integration**: 80% (pipeline, formats, connectivity)

**Total Coverage: ~90%**

---

*Generated automatically - Last updated: December 2025*