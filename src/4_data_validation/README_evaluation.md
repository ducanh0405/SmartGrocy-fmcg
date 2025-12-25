# Comprehensive Data Evaluation Framework

## Overview
The `comprehensive_data_evaluation.py` script provides enterprise-grade data quality testing with 14 comprehensive test categories covering all aspects of ML pipeline readiness.

## Test Categories

### 🚀 SMOKE TESTS (Quick Validation)
- **Load & Shape Tests**: Dataset loads < 30s, reasonable dimensions, memory usage < 500MB
- **Basic Functionality Tests**: Train-test split, model.fit(), model.predict() work
- **Quick Sanity Tests**: Predictions not all zeros/same, valid ranges, MAPE computable
- **Pipeline Tests**: Feature scaling, cross-validation, reproducible predictions

### 🔧 UNIT TESTS (Individual Components)
- **Feature Calculations**: Lag/rolling/aggregation features have proper variation
- **Temporal Features**: Not all null values, proper shift calculations

### 🔗 INTEGRATION TESTS (End-to-End)
- **Full Pipeline**: Feature engineering → Model → Predictions complete workflow
- **Model Save/Load**: Joblib persistence works correctly
- **Submission Format**: Output format matches competition requirements

### 🔄 REGRESSION TESTS (No Degradation)
- **Performance Regression**: Model better than baseline predictor
- **Pipeline Stability**: Works with different feature subsets
- **Data Format Compatibility**: Handles various sample sizes

### 📊 DATA QUALITY TESTS
- **Completeness**: No missing values, duplicates, or infinite values
- **Data Types**: Proper numeric types, no object columns, clean column names

### 🎯 TARGET VARIABLE TESTS
- **Distribution**: Reasonable mean (80-90 units), min ≥ 0, zeros < 1%, no negatives
- **Outliers**: IQR outliers < 5%, max < 500 units

### 🏗️ FEATURE COMPLETENESS TESTS
- **Temporal Features**: Complete lag (1d-365d), rolling (min/max/median/std), expanding (sum/min/mean)
- **Promotional Features**: Sales, density, recency metrics
- **Core Features**: Sales decomposition, store aggregations, stock metrics

### 💪 PREDICTIVE POWER TESTS
- **Strong Predictors**: Top correlation > 0.70, ≥10 features with r > 0.50
- **Feature Importance**: Top 20 features capture >80% importance

### 🔗 MULTICOLLINEARITY TESTS
- **Correlation Matrix**: Pairs with r > 0.95 = 0, r > 0.90 < 5

### ✂️ TRAIN-TEST SPLIT TESTS
- **Leakage Check**: No target information in features
- **Split Ratio**: 70-80% train, temporal ordering preserved

### 📏 SCALING TESTS
- **Standardization**: Features scaled (mean~0, std~1), target unchanged

### 📈 FEATURE COUNT TESTS
- **Quantity**: 50-100 features, no constant features
- **Coverage**: ≥15% temporal, ≥20% sales, ≥20% store/product

### 💼 BUSINESS LOGIC TESTS
- **Constraints**: Stock ≥ 0, price > 0, discount ≤ 100%
- **Relationships**: net_sales ≤ gross_sales, promo logic

### ✅ FINAL READINESS TESTS
- **Model Training**: Can load, fit, predict without errors
- **Validation**: Predictions in range, MAPE computable, no NaN

## Usage

```bash
# From project root or any directory:
& python.exe "D:\datastorm\smartgrocy\src\4_data_validation\comprehensive_data_evaluation.py"
```

## Output
- **Real-time progress** for each test category
- **Pass/Fail status** with detailed explanations
- **Overall score** with performance level (Minimum/Good/Excellent)
- **Actionable recommendations** for improvements

## Performance Levels
- **Excellent (Top 10)**: ≥90% tests pass
- **Good (Competitive)**: ≥80% tests pass
- **Minimum (Trainable)**: ≥70% tests pass
- **Poor (Needs Work)**: <70% tests pass

## Dependencies
All required packages are listed in `requirements.txt`:
- polars>=1.36.0 (upgraded for stability)
- pyarrow>=22.0.0 (upgraded for compatibility)
- scikit-learn, pandas, numpy, scipy, joblib

## Auto Path Detection
The script automatically finds the correct data file path regardless of where it's run from, trying multiple common locations.







