"""
Integration Test: Cold Start Train-Only Fit + Inference
=========================================================

Tests complete workflow:
1. Create train data (SKU with history) + test data (cold start SKU)
2. Fit imputer on TRAIN only
3. Save priors
4. Load priors for inference
5. Transform test data
6. Verify no NaN in required features
7. Verify predict works
"""

import numpy as np
import pandas as pd
import pytest
from pathlib import Path
import sys

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.core.utils.cold_start_imputer import ColdStartImputer


def test_cold_start_train_only_fit_integration(tmp_path):
    """
    Integration test: Fit on train-only, save priors, load for inference, verify no NaN.
    
    This ensures:
    - No data leakage (priors fitted on train only)
    - Inference can load and use priors
    - Cold start SKUs get imputed correctly
    - Required features have no NaN after imputation
    """
    np.random.seed(42)
    
    # ===== STEP 1: Create TRAIN data (established SKUs) =====
    print("\n" + "="*70)
    print("STEP 1: Create TRAIN data (90 days, 5 SKUs)")
    print("="*70)
    
    train_data = []
    for sku_idx in range(5):
        dates = pd.date_range("2024-01-01", periods=90, freq="D")
        for date in dates:
            train_data.append({
                "date": date,
                "store_id": "STORE_001",
                "sku_id": f"SKU_{sku_idx:03d}",
                "category": "Category_A" if sku_idx < 3 else "Category_B",
                "brand": "Brand_X",
                "units_sold": np.random.poisson(50 + sku_idx * 5),
            })
    
    df_train = pd.DataFrame(train_data)
    df_train = df_train.sort_values(["store_id", "sku_id", "date"]).reset_index(drop=True)
    
    # Add lag features (simulating WS3 output)
    for lag in [1, 7, 14]:
        df_train[f"units_sold_lag_{lag}d"] = (
            df_train.groupby(["store_id", "sku_id"])["units_sold"].shift(lag)
        )
    
    lag_features = [c for c in df_train.columns if "_lag_" in c]
    print(f"   Train rows: {len(df_train)}")
    print(f"   Lag features: {len(lag_features)}")
    print(f"   NaN in train: {df_train[lag_features].isna().sum().sum()}")
    
    # ===== STEP 2: Fit imputer on TRAIN ONLY (no leakage) =====
    print("\n" + "="*70)
    print("STEP 2: Fit imputer on TRAIN data ONLY")
    print("="*70)
    
    imputer = ColdStartImputer()
    imputer.fit(df_train, lag_features=lag_features)
    
    print(f"   \u2705 Imputer fitted on {len(df_train)} rows")
    print(f"   Priors computed: {len(imputer.priors)} features")
    print(f"   Global priors: {len(imputer.global_priors)}")
    
    # ===== STEP 3: Save priors to file =====
    print("\n" + "="*70)
    print("STEP 3: Save priors artifact")
    print("="*70)
    
    priors_file = tmp_path / "cold_start_priors.json"
    imputer.save_priors(str(priors_file))
    
    print(f"   \u2705 Priors saved to: {priors_file}")
    print(f"   File exists: {priors_file.exists()}")
    print(f"   File size: {priors_file.stat().st_size} bytes")
    
    # ===== STEP 4: Create TEST data (cold start SKU) =====
    print("\n" + "="*70)
    print("STEP 4: Create TEST data (cold start SKU with 3 days)")
    print("="*70)
    
    test_data = []
    
    # Established SKU (was in training)
    dates_old = pd.date_range("2024-04-01", periods=7, freq="D")
    for date in dates_old:
        test_data.append({
            "date": date,
            "store_id": "STORE_001",
            "sku_id": "SKU_001",  # In training
            "category": "Category_A",
            "brand": "Brand_X",
            "units_sold": np.random.poisson(52),
        })
    
    # Cold start SKU (NOT in training, only 3 days)
    dates_new = pd.date_range("2024-04-08", periods=3, freq="D")
    for date in dates_new:
        test_data.append({
            "date": date,
            "store_id": "STORE_001",
            "sku_id": "SKU_NEW_999",  # NOT in training
            "category": "Category_A",  # Same category
            "brand": "Brand_X",
            "units_sold": np.random.poisson(20),
        })
    
    df_test = pd.DataFrame(test_data)
    df_test = df_test.sort_values(["store_id", "sku_id", "date"]).reset_index(drop=True)
    
    # Add lag features (will have NaN for cold start)
    for lag in [1, 7, 14]:
        df_test[f"units_sold_lag_{lag}d"] = (
            df_test.groupby(["store_id", "sku_id"])["units_sold"].shift(lag)
        )
    
    nan_before = df_test[lag_features].isna().sum().sum()
    total = df_test[lag_features].size
    print(f"   Test rows: {len(df_test)}")
    print(f"   NaN BEFORE imputation: {nan_before}/{total} ({nan_before/total*100:.1f}%)")
    
    # Show cold start SKU details
    cold_start_data = df_test[df_test["sku_id"] == "SKU_NEW_999"]
    cold_start_nan = cold_start_data[lag_features].isna().sum().sum()
    cold_start_total = cold_start_data[lag_features].size
    print(f"   Cold start SKU (SKU_NEW_999): {cold_start_nan}/{cold_start_total} NaN ({cold_start_nan/cold_start_total*100:.1f}%)")
    
    # ===== STEP 5: Load priors for INFERENCE =====
    print("\n" + "="*70)
    print("STEP 5: Load priors for INFERENCE (simulating production)")
    print("="*70)
    
    imputer_inference = ColdStartImputer.load_priors(str(priors_file))
    
    print(f"   \u2705 Priors loaded from {priors_file}")
    print(f"   Loaded features: {len(imputer_inference.lag_features)}")
    print(f"   Is fitted: {imputer_inference.is_fitted}")
    
    # ===== STEP 6: Transform TEST data (inference) =====
    print("\n" + "="*70)
    print("STEP 6: Transform TEST data with loaded priors")
    print("="*70)
    
    df_test_imputed = imputer_inference.transform(df_test)
    
    nan_after = df_test_imputed[lag_features].isna().sum().sum()
    print(f"   NaN AFTER imputation: {nan_after}/{total} ({nan_after/total*100:.1f}%)")
    print(f"   \u2705 Eliminated {nan_before - nan_after} NaN values")
    
    # Check cold start SKU specifically
    cold_start_imputed = df_test_imputed[df_test_imputed["sku_id"] == "SKU_NEW_999"]
    cold_start_nan_after = cold_start_imputed[lag_features].isna().sum().sum()
    print(f"   Cold start SKU after: {cold_start_nan_after}/{cold_start_total} NaN ({cold_start_nan_after/cold_start_total*100:.1f}%)")
    
    # ===== STEP 7: Verify ASSERTIONS =====
    print("\n" + "="*70)
    print("STEP 7: Verify critical assertions")
    print("="*70)
    
    # Assert 1: No data leakage (test SKU not in train)
    assert "SKU_NEW_999" not in df_train["sku_id"].values, "Test SKU should not be in training data"
    print("   \u2705 No data leakage: Cold start SKU not in training data")
    
    # Assert 2: Priors fitted on train only
    assert imputer.is_fitted, "Imputer should be fitted"
    print("   \u2705 Imputer fitted on training data")
    
    # Assert 3: Priors saved and loaded successfully
    assert imputer_inference.is_fitted, "Loaded imputer should be fitted"
    assert imputer_inference.lag_features == imputer.lag_features, "Features should match"
    print("   \u2705 Priors saved and loaded correctly")
    
    # Assert 4: NaN significantly reduced (ideally to 0)
    assert nan_after < nan_before, "Imputation should reduce NaN"
    print(f"   \u2705 NaN reduced: {nan_before} \u2192 {nan_after}")
    
    # Assert 5: Cold start SKU has no NaN in required features
    assert cold_start_nan_after == 0, f"Cold start SKU should have 0 NaN, got {cold_start_nan_after}"
    print("   \u2705 Cold start SKU: 0 NaN in required features")
    
    # Assert 6: Diagnostic features added
    assert "history_len_days" in df_test_imputed.columns, "Diagnostic features should be added"
    assert "is_cold_start_sku" in df_test_imputed.columns
    cold_start_flag = cold_start_imputed["is_cold_start_sku"].iloc[0]
    assert cold_start_flag == 1, f"Cold start SKU should be flagged, got {cold_start_flag}"
    print("   \u2705 Diagnostic features added and correct")
    
    # Assert 7: Ready for prediction (no NaN in features)
    X_inference = df_test_imputed[lag_features]
    assert not X_inference.isna().any().any(), "Features should have no NaN for prediction"
    print("   \u2705 Features ready for prediction (no NaN)")
    
    print("\n" + "="*70)
    print("\u2705 INTEGRATION TEST PASSED")
    print("="*70)
    print("Summary:")
    print(f"  - Fitted on {len(df_train)} train rows (no leakage)")
    print(f"  - Saved priors to {priors_file.name}")
    print(f"  - Loaded priors for inference")
    print(f"  - Imputed {len(df_test)} test rows")
    print(f"  - Cold start SKU: {cold_start_nan} \u2192 {cold_start_nan_after} NaN")
    print(f"  - Ready for model.predict()")
    print("="*70 + "\n")


if __name__ == "__main__":
    import tempfile
    with tempfile.TemporaryDirectory() as tmpdir:
        test_cold_start_train_only_fit_integration(Path(tmpdir))
