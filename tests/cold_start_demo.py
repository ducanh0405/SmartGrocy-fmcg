"""
Cold Start Demo: Before vs After Fix
=====================================

Demonstrates the improvement from using ColdStartImputer.
"""

import numpy as np
import pandas as pd
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.core.utils.cold_start_imputer import ColdStartImputer


def create_train_test_data():
    """Create training and test data with cold start scenario."""
    np.random.seed(42)
    
    # Training: 5 SKUs with 90 days history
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
    
    # Add lag features
    for lag in [1, 7, 14]:
        df_train[f"units_sold_lag_{lag}d"] = (
            df_train.groupby(["store_id", "sku_id"])["units_sold"].shift(lag)
        )
    
    # Test: Mix of established SKU and cold start SKU
    test_data = []
    
    # Established SKU (was in training)
    dates_old = pd.date_range("2024-04-01", periods=7, freq="D")
    for date in dates_old:
        test_data.append({
            "date": date,
            "store_id": "STORE_001",
            "sku_id": "SKU_001",
            "category": "Category_A",
            "brand": "Brand_X",
            "units_sold": np.random.poisson(52),
        })
    
    # Cold start SKU (NOT in training, only 3 days)
    dates_new = pd.date_range("2024-04-05", periods=3, freq="D")
    for date in dates_new:
        test_data.append({
            "date": date,
            "store_id": "STORE_001",
            "sku_id": "SKU_NEW_999",
            "category": "Category_A",  # Same category
            "brand": "Brand_X",
            "units_sold": np.random.poisson(48),
        })
    
    df_test = pd.DataFrame(test_data)
    df_test = df_test.sort_values(["store_id", "sku_id", "date"]).reset_index(drop=True)
    
    # Add lag features (will have NaN for cold start)
    for lag in [1, 7, 14]:
        df_test[f"units_sold_lag_{lag}d"] = (
            df_test.groupby(["store_id", "sku_id"])["units_sold"].shift(lag)
        )
    
    return df_train, df_test


def main():
    print("\n" + "="*70)
    print("COLD START DEMO: BEFORE vs AFTER FIX")
    print("="*70)
    
    # Create data
    df_train, df_test = create_train_test_data()
    
    print(f"\n📊 Data Summary:")
    print(f"   Training: {len(df_train)} rows, {df_train['sku_id'].nunique()} SKUs")
    print(f"   Test: {len(df_test)} rows, {df_test['sku_id'].nunique()} SKUs")
    print(f"      - SKU_001: Established (in training)")
    print(f"      - SKU_NEW_999: Cold start (NOT in training)")
    
    lag_cols = [c for c in df_test.columns if "lag_" in c]
    
    # BEFORE: Show NaN problem
    print("\n" + "="*70)
    print("❌ BEFORE FIX (Current Pipeline)")
    print("="*70)
    
    for sku in ["SKU_001", "SKU_NEW_999"]:
        sku_data = df_test[df_test["sku_id"] == sku]
        nan_count = sku_data[lag_cols].isna().sum().sum()
        total_cells = len(sku_data) * len(lag_cols)
        nan_pct = (nan_count / total_cells) * 100
        
        print(f"\n   {sku}:")
        print(f"      Rows: {len(sku_data)}")
        print(f"      NaN: {nan_count}/{total_cells} ({nan_pct:.1f}%)")
        
        if sku == "SKU_NEW_999":
            print(f"      ⚠️ Cold start: Most lag features are NaN")
            print(f"         - Model will use NaN (suboptimal)")
            print(f"         - Or fillna(0) (assumes zero sales)")
    
    # AFTER: Fit imputer and transform
    print("\n" + "="*70)
    print("✅ AFTER FIX (ColdStartImputer)")
    print("="*70)
    
    print("\n🔧 Step 1: Fit imputer on training data...")
    imputer = ColdStartImputer()
    imputer.fit(df_train, lag_features=lag_cols)
    print(f"   - Fitted {len(imputer.lag_features)} lag features")
    print(f"   - Computed hierarchical priors")
    
    print("\n🔧 Step 2: Transform test data...")
    df_test_imputed = imputer.transform(df_test)
    
    print("\n📊 Results After Imputation:")
    for sku in ["SKU_001", "SKU_NEW_999"]:
        sku_data = df_test_imputed[df_test_imputed["sku_id"] == sku]
        nan_count = sku_data[lag_cols].isna().sum().sum()
        total_cells = len(sku_data) * len(lag_cols)
        nan_pct = (nan_count / total_cells) * 100
        
        print(f"\n   {sku}:")
        print(f"      Rows: {len(sku_data)}")
        print(f"      NaN: {nan_count}/{total_cells} ({nan_pct:.1f}%)")
        
        if sku == "SKU_NEW_999":
            print(f"      ✅ Cold start handled!")
            print(f"         - Used hierarchical priors from Category_A")
            print(f"         - Added diagnostic features:")
            print(f"           • history_len_days = {sku_data['history_len_days'].iloc[0]}")
            print(f"           • is_cold_start_sku = {sku_data['is_cold_start_sku'].iloc[0]}")
            
            # Show imputed values
            print(f"         - Sample imputed values:")
            for col in lag_cols:
                val = sku_data[col].iloc[0]
                print(f"           • {col}: {val:.1f}")
    
    # Summary comparison
    print("\n" + "="*70)
    print("📈 IMPROVEMENT SUMMARY")
    print("="*70)
    
    # Before
    cold_start_before = df_test[df_test["sku_id"] == "SKU_NEW_999"]
    nan_before = cold_start_before[lag_cols].isna().sum().sum()
    total = len(cold_start_before) * len(lag_cols)
    
    # After
    cold_start_after = df_test_imputed[df_test_imputed["sku_id"] == "SKU_NEW_999"]
    nan_after = cold_start_after[lag_cols].isna().sum().sum()
    
    print(f"\n   Cold Start SKU (SKU_NEW_999):")
    print(f"      Before: {nan_before}/{total} NaN ({nan_before/total*100:.1f}%)")
    print(f"      After:  {nan_after}/{total} NaN ({nan_after/total*100:.1f}%)")
    print(f"      Improvement: {nan_before - nan_after} NaN values eliminated")
    
    if nan_after == 0:
        print(f"\n   ✅ All NaN values successfully imputed!")
    
    print("\n" + "="*70)
    print("CONCLUSION")
    print("="*70)
    print("""
✅ ColdStartImputer successfully handles cold start scenarios:
   1. Fits hierarchical priors on training data (leakage-safe)
   2. Uses fallback cascade: (store,sku) → (category) → global
   3. Adds diagnostic features for model to learn cold start patterns
   4. Eliminates NaN without assuming zero sales
   
📝 Integration steps:
   1. Add to feature engineering pipeline (after WS3)
   2. Fit on training data
   3. Save priors artifact
   4. Load priors for inference
    """)
    print("="*70 + "\n")


if __name__ == "__main__":
    main()
