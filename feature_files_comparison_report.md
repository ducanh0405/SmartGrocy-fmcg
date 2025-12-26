# FEATURE FILES COMPARISON REPORT
## Analysis of Two Feature Files

**Generated:** 2025-12-26  
**Files Compared:**
1. `data/3_features/final_selected_features.parquet`
2. `data/3_features/final_selected_features_cleaned.parquet`

---

## EXECUTIVE SUMMARY

### Critical Finding: **File 1 has only 1,000 rows instead of 1,100,000**

This is a **CRITICAL ISSUE** that explains why model performance is poor. The model is being trained on only 1,000 rows instead of the full 1.1M dataset.

---

## DETAILED COMPARISON

### 1. File Dimensions

| Metric | File 1 (final_selected_features.parquet) | File 2 (final_selected_features_cleaned.parquet) | Difference |
|--------|------------------------------------------|--------------------------------------------------|------------|
| **Rows** | 1,000 | 11,000 | -10,000 |
| **Columns** | 81 | 37 | +44 |
| **Memory** | 0.60 MB | 4.50 MB | -3.90 MB |
| **File Size** | 0.25 MB | 1.32 MB | -1.07 MB |

### 2. Data Characteristics

#### File 1: `final_selected_features.parquet`
- **Date Range:** 2023-01-01 to 2025-09-26 (FUTURE DATES - suspicious!)
- **Unique Dates:** 1,000
- **Unique Stores:** 10
- **Unique SKUs:** 100
- **store_id Type:** int32 (encoded)
- **sku_id Type:** int32 (encoded)
- **Missing Values:** 0

**Analysis:**
- This appears to be **TEST DATA** or **FUTURE DATA** (dates extend to 2025)
- Only 1,000 rows suggest this is a sample or test dataset
- Encoded IDs (int32) suggest this went through a different processing pipeline

#### File 2: `final_selected_features_cleaned.parquet`
- **Date Range:** 2021-01-01 to 2023-12-31 (VALID historical range)
- **Unique Dates:** 1,095
- **Unique Stores:** 13
- **Unique SKUs:** 102
- **store_id Type:** object (string like "STORE0001")
- **sku_id Type:** object (string like "SKU0001")
- **Missing Values:** 0

**Analysis:**
- This appears to be **SAMPLE DATA** (11,000 rows = 1% of 1.1M)
- Valid historical date range
- Original string IDs preserved
- Likely from sample data processing

---

## COLUMN ANALYSIS

### Columns Only in File 1 (62 columns):
- `cost`, `category_price_min_scaled`
- `units_sold_expanding_mean_21`
- `category_growth_rate_7d`
- `day_of_month`
- `units_sold_ewm_mean_28`
- `units_sold_volatility_7d`
- `units_sold_rolling_std_30d_scaled`
- `month`, `store_avg_price_scaled`
- ... and 53 more

**Observation:** File 1 has more advanced/complex features

### Columns Only in File 2 (18 columns):
- `stock_on_hand_scaled`
- `typical_promo_interval`
- `units_sold_lag_3d_scaled`
- `promo_rolling_effectiveness_7d_scaled`
- `promo_rolling_effectiveness_14d_scaled`
- `units_sold_ewm_mean_3`
- `units_sold_rolling_median_7d_scaled`
- `units_sold_ewm_mean_14`
- `units_sold_lag_2_scaled`
- `discounted_price_scaled`
- ... and 8 more

**Observation:** File 2 has more promotional and lag features

### Common Columns (19 columns):
- `date`, `store_id`, `sku_id`, `units_sold`
- `units_sold_expanding_mean_7`, `units_sold_expanding_std_7`
- `units_sold_expanding_mean_14`, `units_sold_expanding_std_14`
- `units_sold_ewma_7d`, `units_sold_ewma_14d`
- `units_sold_diff_1`, `units_sold_pct_change_1`
- `units_sold_lag_1d_scaled`
- `units_sold_rolling_mean_7d_scaled`, `units_sold_rolling_max_7d_scaled`
- ... and 6 more

---

## STATISTICAL DIFFERENCES

### Mean Value Differences (Common Numeric Columns):

| Column | File 1 Mean | File 2 Mean | Difference |
|--------|-------------|-------------|------------|
| `units_sold_expanding_std_7` | 4.41 | 27.86 | **23.45** (large!) |
| `units_sold_expanding_mean_7` | 49.63 | 60.18 | 10.54 |
| `units_sold` | 51.01 | 60.07 | 9.06 |
| `units_sold_ewma_14d` | 51.29 | 60.25 | 8.96 |
| `units_sold_ewma_7d` | 51.26 | 60.20 | 8.94 |
| `units_sold_pct_change_1` | 0.0025 | 0.4326 | 0.43 |

**Key Observation:** 
- File 1 has **significantly different statistics** than File 2
- `units_sold_expanding_std_7` differs by 23.45 (5.3x difference!)
- This suggests **completely different datasets**

---

## DATA TYPE DIFFERENCES

| Column | File 1 Type | File 2 Type |
|--------|------------|------------|
| `sku_id` | int32 | object |
| `store_id` | int32 | object |
| `units_sold` | int32 | int16 |
| `units_sold_diff_1` | float64 | float32 |

**Analysis:**
- File 1 has encoded IDs (int32) - suggests it went through label encoding
- File 2 has original string IDs (object)
- File 1 uses larger data types (int32, float64) vs File 2 (int16, float32)

---

## ROOT CAUSE ANALYSIS

### Why File 1 Only Has 1,000 Rows?

**Possible Causes:**
1. **Test Run Overwrite:** A test run with 1,000 rows overwrote the full dataset file
2. **Sampling Bug:** A bug in the pipeline sampled 1,000 rows instead of using full data
3. **Wrong File Path:** The pipeline saved to wrong location or used wrong input
4. **Cache Issue:** An old cached file with 1,000 rows was used

### Why File 1 Has Future Dates (2023-2025)?

**Possible Causes:**
1. **Test Data:** This is synthetic test data with future dates
2. **Date Bug:** Date parsing or generation error created future dates
3. **Wrong Dataset:** A different dataset (test/validation) was used

### Why Two Different Files Exist?

**Possible Causes:**
1. **Different Processing Paths:**
   - File 1: Created by WS6 feature selection (should have 1.1M rows)
   - File 2: Created by DataCleaner for model training (sample data)

2. **Validation vs Training:**
   - File 1: Used for validation (but wrong data!)
   - File 2: Used for training (sample data)

3. **Pipeline Confusion:**
   - Multiple pipelines creating files with similar names
   - No clear naming convention

---

## IMPACT ON MODEL PERFORMANCE

### Current Situation:
- **Model Training:** Likely using File 1 (1,000 rows) or File 2 (11,000 rows)
- **Expected:** Should use full dataset (1,100,000 rows)
- **Result:** Model trained on <1% of data → Poor performance

### Performance Impact:
- **R² = 0.6036** (should be ≥0.85) ❌
- **MAPE = 44.82%** (should be <30%) ❌
- **Coverage = 0.5%** (should be ≥85%) ❌

**Root Cause:** Model trained on insufficient data (1K-11K rows instead of 1.1M rows)

---

## RECOMMENDATIONS

### Immediate Actions (Critical):

1. **Verify Full Dataset File:**
   ```bash
   # Check if full dataset exists
   python -c "import pandas as pd; df = pd.read_parquet('data/3_features/final_selected_features.parquet'); print(f'Rows: {len(df):,}')"
   ```

2. **Re-run Feature Engineering with Full Data:**
   ```bash
   python pipeline.py full --force --skip-training
   ```

3. **Verify File After Feature Engineering:**
   - Check row count = 1,100,000
   - Check date range = 2021-01-01 to 2023-12-31
   - Verify all workstreams completed

4. **Fix File Naming:**
   - Use clear naming: `final_selected_features_FULL.parquet` vs `final_selected_features_SAMPLE.parquet`
   - Or use timestamps: `final_selected_features_20251226_1.1M.parquet`

### Short-term Fixes:

1. **Add File Validation:**
   - Check row count before saving
   - Validate date ranges
   - Compare with input data size

2. **Improve File Management:**
   - Clear naming convention
   - Version control for feature files
   - Automatic backup before overwrite

3. **Fix DataCleaner:**
   - Ensure it doesn't create duplicate files
   - Use consistent file naming
   - Document which file is which

### Long-term Improvements:

1. **Pipeline State Management:**
   - Track which files are created by which step
   - Prevent accidental overwrites
   - Maintain file metadata

2. **Data Validation:**
   - Automatic validation after each step
   - Row count checks
   - Date range validation
   - Statistical consistency checks

---

## CONCLUSION

**Critical Issue Identified:**
- `final_selected_features.parquet` contains only **1,000 rows** (should be 1,100,000)
- This explains poor model performance
- File appears to be test data with future dates (2023-2025)

**Action Required:**
1. **IMMEDIATE:** Re-run feature engineering with full dataset
2. **VERIFY:** Confirm file has 1,100,000 rows after re-run
3. **FIX:** Update pipeline to prevent this issue in future

**File 2 Analysis:**
- `final_selected_features_cleaned.parquet` has 11,000 rows (sample data)
- This is expected for sample runs
- Not suitable for full model training

---

**Report Generated:** 2025-12-26  
**Status:** CRITICAL ISSUE IDENTIFIED  
**Priority:** URGENT - Fix before model training
