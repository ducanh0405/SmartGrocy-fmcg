#!/usr/bin/env python3
"""
Create 1% stratified sample for model evaluation.
"""

import pandas as pd
import numpy as np

def create_stratified_sample():
    """Create 1% stratified sample from master table."""

    # Load master table
    df = pd.read_parquet('data/3_features/final_selected_features.parquet')
    print(f'Loaded master table: {df.shape[0]:,} rows × {df.shape[1]} columns')

    # Create 1% sample (stratified by store and sku for better representation)
    sample_size = int(len(df) * 0.01)
    print(f'Creating 1% sample: {sample_size} rows')

    # Stratified sampling by store_id to maintain distribution
    store_counts = df['store_id'].value_counts()
    store_sample_sizes = (store_counts / len(df) * sample_size).round().astype(int)

    sample_dfs = []
    for store_id, n_samples in store_sample_sizes.items():
        if n_samples > 0:
            store_data = df[df['store_id'] == store_id]
            # Further stratify by sku within each store
            sku_counts = store_data['sku_id'].value_counts()
            sku_sample_sizes = (sku_counts / len(store_data) * n_samples).round().astype(int)

            store_sample = pd.DataFrame()
            for sku_id, sku_n in sku_sample_sizes.items():
                if sku_n > 0:
                    sku_data = store_data[store_data['sku_id'] == sku_id]
                    sku_sample_chunk = sku_data.sample(min(sku_n, len(sku_data)), random_state=42)
                    store_sample = pd.concat([store_sample, sku_sample_chunk])

            sample_dfs.append(store_sample)

    sample_df = pd.concat(sample_dfs).reset_index(drop=True)

    print(f'Sample created: {sample_df.shape[0]} rows × {sample_df.shape[1]} columns')
    store_dist = sample_df['store_id'].value_counts().sort_index()
    print('Store distribution:', store_dist.to_dict())
    print(f'SKU count: {sample_df["sku_id"].nunique()} unique SKUs')

    # Save sample
    sample_df.to_parquet('data/3_features/sample_1_percent.parquet', index=False)
    sample_df.to_csv('data/3_features/sample_1_percent.csv', index=False)

    print('\n✅ Sample saved to:')
    print('   data/3_features/sample_1_percent.parquet')
    print('   data/3_features/sample_1_percent.csv')

    return sample_df

if __name__ == "__main__":
    create_stratified_sample()
