"""
Cold Start Reproduction Test - Simplified
==========================================

Demonstrates cold start problem with minimal dependencies.
Shows that lag/rolling features produce NaN for new SKUs.
"""

import pandas as pd
import numpy as np


def create_mock_data():
    """Create mock data with established SKU and cold-start SKU."""
    np.random.seed(42)
    
    # Established SKU: 90 days history
    dates_old = pd.date_range("2024-01-01", periods=90, freq="D")
    df_old = pd.DataFrame({
        "date": dates_old,
        "store_id": "STORE_001",
        "sku_id": "SKU_OLD",
        "units_sold": np.random.poisson(50, 90),
        "list_price": 100.0,
    })
    
    # Cold start SKU: only 3 days history
    dates_new = pd.date_range("2024-03-28", periods=3, freq="D")
    df_new = pd.DataFrame({
        "date": dates_new,
        "store_id": "STORE_001",
        "sku_id": "SKU_NEW_COLDSTART",
        "units_sold": np.random.poisson(20, 3),
        "list_price": 80.0,
    })
    
    # Combine
    df = pd.concat([df_old, df_new], ignore_index=True)
    df = df.sort_values(["store_id", "sku_id", "date"]).reset_index(drop=True)
    
    return df


def create_lag_features_original(df, lag_periods=[1, 3, 7, 14]):
    """
    Simulate WS3.py lag feature creation logic.
    
    Evidence: src/3_feature_enrichment/WS3.py:200
    Code: df[feature_name] = df.groupby(group_cols)[target_col].shift(lag)
    """
    df_features = df.copy()
    group_cols = ["store_id", "sku_id"]
    target_col = "units_sold"
    
    for lag in lag_periods:
        feature_name = f"{target_col}_lag_{lag}d"
        # THIS IS THE ROOT CAUSE: shift() creates NaN for cold start
        df_features[feature_name] = df_features.groupby(group_cols)[target_col].shift(lag)
    
    return df_features


def create_rolling_features_original(df, windows=[7, 14]):
    """
    Simulate WS3.py rolling feature creation logic.
    
    Evidence: src/3_feature_enrichment/WS3.py:223
    Rolling features also produce NaN for short histories.
    """
    df_features = df.copy()
    group_cols = ["store_id", "sku_id"]
    target_col = "units_sold"
    
    for window in windows:
        feature_name = f"{target_col}_rolling_mean_{window}d"
        # Rolling with shift(1) to prevent leakage, but creates NaN
        df_features[feature_name] = (
            df_features.groupby(group_cols)[target_col]
            .shift(1)
            .rolling(window=window, min_periods=max(3, window // 3))
            .mean()
        )
    
    return df_features


def test_cold_start_problem():
    """Test that demonstrates cold start NaN generation."""
    print("\n" + "="*70)
    print("COLD START REPRODUCTION TEST - BASELINE (BEFORE FIX)")
    print("="*70)
    
    # Create mock data
    df = create_mock_data()
    print(f"\n📊 Dataset:")
    print(f"   - Total rows: {len(df)}")
    print(f"   - SKU_OLD: {len(df[df['sku_id'] == 'SKU_OLD'])} days history")
    print(f"   - SKU_NEW_COLDSTART: {len(df[df['sku_id'] == 'SKU_NEW_COLDSTART'])} days history (COLD START)")
    
    # Create lag features (current approach)
    print("\n🔧 Creating lag features [1, 3, 7, 14] days...")
    df_lag = create_lag_features_original(df, lag_periods=[1, 3, 7, 14])
    
    # Create rolling features
    print("🔧 Creating rolling features [7, 14] days...")
    df_features = create_rolling_features_original(df_lag, windows=[7, 14])
    
    # Analyze NaN by SKU
    print("\n" + "="*70)
    print("❌ NaN ANALYSIS (PROBLEM EVIDENCE)")
    print("="*70)
    
    lag_cols = [c for c in df_features.columns if "lag_" in c or "rolling_" in c]
    
    for sku in ["SKU_OLD", "SKU_NEW_COLDSTART"]:
        sku_data = df_features[df_features["sku_id"] == sku]
        
        print(f"\n📦 {sku}:")
        print(f"   History length: {len(sku_data)} days")
        print(f"   Feature columns: {len(lag_cols)}")
        
        if lag_cols:
            nan_counts = sku_data[lag_cols].isna().sum()
            total_cells = len(sku_data) * len(lag_cols)
            total_nan = nan_counts.sum()
            nan_pct = (total_nan / total_cells) * 100
            
            print(f"   NaN values: {total_nan}/{total_cells} ({nan_pct:.1f}%)")
            
            if total_nan > 0:
                print(f"   Affected features:")
                for feat, count in nan_counts[nan_counts > 0].items():
                    pct = (count / len(sku_data)) * 100
                    print(f"      - {feat}: {count}/{len(sku_data)} rows ({pct:.0f}% NaN)")
    
    # Show root cause evidence
    print("\n" + "="*70)
    print("🔴 ROOT CAUSE EVIDENCE")
    print("="*70)
    print("""
FILE: src/3_feature_enrichment/WS3.py
LINE: 200
CODE: df[feature_name] = df.groupby(group_cols)[target_col].shift(lag)

PROBLEM:
  1. Cold start SKU has only 3 days history
  2. shift(7) → ALL 3 rows become NaN (100% missing)
  3. shift(14) → ALL 3 rows become NaN (100% missing)
  4. rolling(7, min_periods=3) → Still produces NaN due to short history

IMPACT:
  - Cold start SKUs have >80% NaN in lag/rolling features
  - Model training accepts NaN (only warning in line 327-329)
  - Inference uses fillna(0) as fallback (suboptimal)
  - No hierarchical priors to leverage similar SKUs/stores

CURRENT HANDLING:
  - src/5_model/xgboost_quantile_trainer.py:327-329
    Only logs warning: "X_train contains NaN values, will be handled by XGBoost"
  - src/modules/demand_forecasting/predictor.py:114
    pred_df = pred_df.replace([np.inf, -np.inf], np.nan).fillna(0)
    
WHY THIS IS BAD:
  - XGBoost treats NaN as missing, may learn wrong patterns
  - fillna(0) assumes zero sales history (unrealistic)
  - No domain knowledge: similar SKUs may have useful patterns
    """)
    
    print("="*70)
    print("✅ Reproduction complete.")
    print("📝 Next step: Implement ColdStartImputer with hierarchical priors.")
    print("="*70 + "\n")
    
    return df_features


if __name__ == "__main__":
    df_result = test_cold_start_problem()
