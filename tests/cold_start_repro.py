"""
Cold Start Reproduction Test
=============================

Demonstrates cold start problem: new SKU/store with short history produces NaN features.

Evidence:
- src/3_feature_enrichment/WS3.py:200 - groupby().shift(lag) creates NaN
- src/5_model/xgboost_quantile_trainer.py:327 - only warns about NaN
- No hierarchical imputation for missing lag/rolling features
"""

import pandas as pd
import numpy as np
from pathlib import Path
import sys

# Add src to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Import dynamically to handle numeric folder names
import importlib.util
ws3_path = project_root / "src" / "3_feature_enrichment" / "WS3.py"
spec = importlib.util.spec_from_file_location("WS3", ws3_path)
WS3 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(WS3)

AdvancedTimeSeriesEngineer = WS3.AdvancedTimeSeriesEngineer
TimeSeriesConfig = WS3.TimeSeriesConfig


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
        "stock_on_hand": np.random.randint(100, 500, 90),
    })
    
    # Cold start SKU: only 3 days history
    dates_new = pd.date_range("2024-03-28", periods=3, freq="D")
    df_new = pd.DataFrame({
        "date": dates_new,
        "store_id": "STORE_001",
        "sku_id": "SKU_NEW_COLDSTART",
        "units_sold": np.random.poisson(20, 3),
        "list_price": 80.0,
        "stock_on_hand": np.random.randint(50, 200, 3),
    })
    
    # Combine
    df = pd.concat([df_old, df_new], ignore_index=True)
    df = df.sort_values(["store_id", "sku_id", "date"]).reset_index(drop=True)
    
    return df


def test_cold_start_nan_generation():
    """Test that lag features produce NaN for cold start SKU."""
    print("\n" + "="*60)
    print("COLD START REPRODUCTION TEST")
    print("="*60)
    
    # Create mock data
    df = create_mock_data()
    print(f"\n📊 Dataset shape: {df.shape}")
    print(f"   - SKU_OLD: {len(df[df['sku_id'] == 'SKU_OLD'])} days")
    print(f"   - SKU_NEW_COLDSTART: {len(df[df['sku_id'] == 'SKU_NEW_COLDSTART'])} days")
    
    # Configure WS3 feature engineer
    config = TimeSeriesConfig(
        target_column="units_sold",
        groupby_cols=["store_id", "sku_id"],
        lag_periods=[1, 3, 7, 14],  # Lag features that will create NaN
        rolling_windows=[7, 14],
        ewm_spans=[3, 7],
    )
    
    engineer = AdvancedTimeSeriesEngineer(config)
    
    # Generate features
    print("\n🔧 Generating lag/rolling features...")
    df_features = engineer.transform(df)
    
    # Check NaN for each SKU
    print("\n❌ NaN Analysis by SKU:")
    for sku in ["SKU_OLD", "SKU_NEW_COLDSTART"]:
        sku_data = df_features[df_features["sku_id"] == sku]
        lag_cols = [c for c in sku_data.columns if "lag_" in c or "rolling_" in c or "ewm_" in c]
        
        if lag_cols:
            nan_counts = sku_data[lag_cols].isna().sum()
            total_possible = len(sku_data) * len(lag_cols)
            total_nan = nan_counts.sum()
            nan_pct = (total_nan / total_possible) * 100
            
            print(f"\n   {sku}:")
            print(f"      Rows: {len(sku_data)}")
            print(f"      Lag/rolling features: {len(lag_cols)}")
            print(f"      Total NaN values: {total_nan}/{total_possible} ({nan_pct:.1f}%)")
            
            # Show worst features
            worst_features = nan_counts.nlargest(5)
            print(f"      Worst features:")
            for feat, count in worst_features.items():
                pct = (count / len(sku_data)) * 100
                print(f"         - {feat}: {count}/{len(sku_data)} ({pct:.1f}%)")
    
    # ROOT CAUSE EVIDENCE
    print("\n" + "="*60)
    print("🔴 ROOT CAUSE EVIDENCE:")
    print("="*60)
    print("File: src/3_feature_enrichment/WS3.py")
    print("Line: 200")
    print("Code: df[feature_name] = df.groupby(group_cols)[target_col].shift(lag)")
    print("\nProblem:")
    print("  - shift(7) on 3-day history → 3 NaN values (100% missing)")
    print("  - shift(14) on 3-day history → 3 NaN values (100% missing)")
    print("  - Rolling windows need min_periods but still produce NaN")
    print("\nImpact:")
    print("  - Cold start SKUs have >50% NaN features")
    print("  - Model training accepts NaN with warning only")
    print("  - Inference may fail or use fillna(0) which is suboptimal")
    
    return df_features


if __name__ == "__main__":
    df_result = test_cold_start_nan_generation()
    print("\n✅ Reproduction complete. See NaN statistics above.")
    print("📝 Next: Implement ColdStartImputer with hierarchical priors.\n")
