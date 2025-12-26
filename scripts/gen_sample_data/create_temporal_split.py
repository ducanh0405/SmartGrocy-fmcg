#!/usr/bin/env python3
"""
Create proper temporal train/test split for FMCG data.
Ensures no data leakage in time series forecasting.
"""

import pandas as pd
import numpy as np
import json
from pathlib import Path

def create_temporal_split():
    """Create proper temporal train/test split."""

    # Load master table with date (optimized version)
    df = pd.read_parquet('data/3_features/final_selected_features.parquet')
    print(f"Loaded master table: {df.shape[0]:,} rows × {df.shape[1]} columns")

    # Convert date to datetime if not already
    df['date'] = pd.to_datetime(df['date'])

    # Sort by date, then by store_id, sku_id for consistent ordering
    df = df.sort_values(['date', 'store_id', 'sku_id']).reset_index(drop=True)
    print("Data sorted by date, store_id, sku_id")

    print("\nAfter proper sorting:")
    print("First few rows:")
    print(df[['date', 'store_id', 'sku_id']].head(10))
    print("\nLast few rows:")
    print(df[['date', 'store_id', 'sku_id']].tail(10))

    # Create proper temporal train/test split
    print("\nCreating proper temporal train/test split...")

    # Calculate split point (80% train, 20% test)
    total_samples = len(df)
    train_size = int(total_samples * 0.8)

    # Find the date that corresponds to 80% of data
    train_end_date = df.iloc[train_size]['date']
    print(f"80% split corresponds to date: {train_end_date}")

    # Adjust split to end of day for that date (to avoid splitting within same day)
    train_mask = df['date'] <= train_end_date
    train_df = df[train_mask].copy()
    test_df = df[~train_mask].copy()

    print("\nTemporal split results:")
    print(f"Train set: {len(train_df):,} samples ({len(train_df)/total_samples:.1%})")
    print(f"Test set: {len(test_df):,} samples ({len(test_df)/total_samples:.1%})")
    print(f"Train date range: {train_df['date'].min()} to {train_df['date'].max()}")
    print(f"Test date range: {test_df['date'].min()} to {test_df['date'].max()}")

    # Verify no overlap
    train_dates = set(train_df['date'].unique())
    test_dates = set(test_df['date'].unique())
    overlap = train_dates & test_dates
    print(f"Date overlap: {len(overlap)} days")

    if len(overlap) > 0:
        print("WARNING: Date overlap detected!")
        print("Overlapping dates:", sorted(list(overlap))[:5], "...")

    # Save the time-based train/test split
    print("\nPreparing features for ML...")

    # Remove identifier columns, keep only features and target
    identifier_cols = ['date', 'store_id', 'sku_id', 'category_name']
    feature_cols = [col for col in df.columns if col not in identifier_cols + ['units_sold']]

    train_features = train_df[feature_cols]
    train_target = train_df['units_sold']
    test_features = test_df[feature_cols]
    test_target = test_df['units_sold']

    print(f"Features for ML: {len(feature_cols)} columns")
    print(f"Train features shape: {train_features.shape}")
    print(f"Test features shape: {test_features.shape}")

    # Combine features and target for saving
    train_final = pd.concat([train_features, train_target], axis=1)
    test_final = pd.concat([test_features, test_target], axis=1)

    # Save the time-based train/test split
    train_final.to_parquet('data/3_features/train_data_temporal.parquet', index=False)
    test_final.to_parquet('data/3_features/test_data_temporal.parquet', index=False)

    print("\n✅ Saved temporal train/test split:")
    print(f"   Train: data/3_features/train_data_temporal.parquet ({len(train_final):,} rows)")
    print(f"   Test: data/3_features/test_data_temporal.parquet ({len(test_final):,} rows)")

    # Save metadata
    metadata = {
        'total_samples': total_samples,
        'train_samples': len(train_final),
        'test_samples': len(test_final),
        'feature_count': len(feature_cols),
        'feature_columns': feature_cols,
        'train_date_range': {
            'start': str(train_df['date'].min()),
            'end': str(train_df['date'].max())
        },
        'test_date_range': {
            'start': str(test_df['date'].min()),
            'end': str(test_df['date'].max())
        },
        'temporal_order_preserved': len(overlap) == 0,
        'split_method': 'temporal_80_20_end_of_date',
        'created_at': pd.Timestamp.now().isoformat()
    }

    with open('data/3_features/temporal_split_metadata.json', 'w') as f:
        json.dump(metadata, f, indent=2, default=str)

    print("✅ Metadata saved to: data/3_features/temporal_split_metadata.json")

    # Verification
    print("\n🔍 VERIFICATION:")
    print(f"   Temporal ordering: {'✅ PRESERVED' if len(overlap) == 0 else '❌ BROKEN'}")
    print(f"   Train end < Test start: {train_df['date'].max() < test_df['date'].min()}")
    print(f"   No same-day split: {'✅ CONFIRMED' if len(overlap) == 0 else '❌ FAILED'}")

    return train_final, test_final, metadata

if __name__ == "__main__":
    create_temporal_split()
