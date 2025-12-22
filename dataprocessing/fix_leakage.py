#!/usr/bin/env python3
"""
Fix Data Leakage: Remove target column from features
"""

import polars as pl
import os

def fix_data_leakage():
    """Remove target column from final selected features"""

    input_path = "data/3_features/final_selected_features.parquet"
    output_path = "data/3_features/final_selected_features_clean.parquet"

    print("🔧 FIXING DATA LEAKAGE")
    print("=" * 50)

    # Load data
    if not os.path.exists(input_path):
        print(f"❌ Input file not found: {input_path}")
        return False

    df = pl.read_parquet(input_path)
    print(f"✅ Loaded {df.shape[0]:,} rows × {df.shape[1]} columns")

    # Check if target column exists
    target_col = 'units_sold'
    if target_col not in df.columns:
        print(f"ℹ️ Target column '{target_col}' not found in features")
        return True

    # Separate target from features
    target_series = df[target_col]
    feature_cols = [col for col in df.columns if col != target_col]
    df_features = df.select(feature_cols)

    print(f"🔒 Separated target '{target_col}' from {len(feature_cols)} features")

    # Verify no leakage
    leakage_check = target_col in df_features.columns
    if leakage_check:
        print("❌ CRITICAL: Target still in features after separation!")
        return False

    # Save clean features
    df_features.write_parquet(output_path)
    print(f"💾 Saved clean features to {output_path}")
    print(f"   Shape: {df_features.shape[0]:,} × {df_features.shape[1]}")

    # Also save target separately for baseline modeling
    target_df = pl.DataFrame({target_col: target_series})
    target_path = "data/3_features/target_series.parquet"
    target_df.write_parquet(target_path)
    print(f"💾 Saved target to {target_path}")

    # Verify the fix
    df_clean = pl.read_parquet(output_path)
    target_clean = pl.read_parquet(target_path)

    assert target_col not in df_clean.columns, "Target still in features!"
    assert target_clean.shape[0] == df_clean.shape[0], "Row count mismatch!"
    assert target_clean.shape[1] == 1, "Target should have 1 column!"

    print("✅ Leakage fix verified!")
    print(f"   Features: {df_clean.shape[1]} columns")
    print(f"   Target: {target_clean.shape[1]} column")
    print(f"   Rows: {df_clean.shape[0]}")

    return True

if __name__ == "__main__":
    success = fix_data_leakage()
    if success:
        print("\n🎉 Data leakage fixed successfully!")
    else:
        print("\n❌ Failed to fix data leakage!")
