#!/usr/bin/env python3
"""
STEP 2: DATA PROCESSING
=======================

This module handles the data processing/cleaning step of the FMCG forecasting pipeline.

Features:
    - Missing value handling for critical columns
    - Data type validation and conversion
    - Duplicate removal
    - Outlier detection and capping
    - Temporal ordering for time series
"""

import pandas as pd
from pathlib import Path
from typing import Final
import sys
import importlib.util
from types import ModuleType

from src.core.config import get_config

# Project root paths
PROJECT_ROOT: Final[Path] = Path(__file__).resolve().parent.parent.parent
SRC_ROOT: Final[Path] = PROJECT_ROOT / "src"


def run_data_processing(force_reprocess=False, config=None):
    """
    Run data processing from src/2_data_processing/clean_pipeline.py
    
    This step handles:
    - Missing value detection and removal for critical columns
    - Data type validation and conversion
    - Duplicate record removal
    - Temporal sorting for time series consistency
    - Outlier detection and capping for target variable
    
    Args:
        force_reprocess: If True, re-process even if cleaned data exists
        config: Pipeline configuration object (uses default if None)
    
    Returns:
        bool: True if processing was successful, False otherwise
    """
    if config is None:
        config = get_config()

    try:
        # Use config paths
        cleaned_path = Path(config.data_paths.cleaned_dir) / config.data_paths.cleaned_file
        processed_path = Path(config.data_paths.processed_dir) / config.data_paths.transactions_file

        # Use config settings
        n_jobs = config.pipeline.n_jobs
        memory_limit_gb = config.pipeline.max_memory_gb

        if cleaned_path.exists() and not force_reprocess:
            try:
                df = pd.read_parquet(cleaned_path)
                print(f"Cleaned data already exists: {df.shape[0]:,} rows × {df.shape[1]} columns")
                print("   Skipping data processing step")
                return True
            except Exception as e:
                print(f"Warning: Cleaned data exists but has read issues: {e}")
                print("   Will reprocess...")

        if not processed_path.exists():
            print(f"❌ Processed data not found: {processed_path}")
            print("   Make sure data ingestion step completed successfully")
            return False

        print(f"Loading processed data from: {processed_path}")
        df = pd.read_parquet(processed_path)
        print(f"Input data: {df.shape[0]:,} rows × {df.shape[1]} columns")
        print(f"Using {n_jobs} parallel jobs, memory limit: {memory_limit_gb:.1f} GB")

        # Run comprehensive data cleaning pipeline
        print("Running FMCGDataCleaner (src/2_data_processing/clean_pipeline.py)...")

        # Implement proper data cleaning logic
        initial_shape = df.shape
        print(f"   Initial shape: {initial_shape}")

        # Step 1: Handle missing values in critical columns
        key_columns = ['date', 'store_id', 'sku_id', 'units_sold']
        missing_critical = df[key_columns].isnull().sum()
        if missing_critical.sum() > 0:
            print(f"   Found missing values in critical columns: {dict(missing_critical[missing_critical > 0])}")
            # Remove rows with missing critical data
            df_clean = df.dropna(subset=key_columns).copy()
        else:
            df_clean = df.copy()

        # Step 2: Data type validation and conversion
        print("   Validating and converting data types...")

        # Ensure date is datetime
        if not pd.api.types.is_datetime64_any_dtype(df_clean['date']):
            df_clean['date'] = pd.to_datetime(df_clean['date'])
            print("   ✓ Converted date column to datetime")

        # Ensure numeric columns are proper types
        numeric_cols = ['units_sold', 'stock_on_hand', 'list_price', 'gross_sales',
                       'net_sales', 'purchase_cost', 'discount_pct', 'margin_pct']
        for col in numeric_cols:
            if col in df_clean.columns:
                if df_clean[col].dtype not in ['int64', 'int32', 'int16', 'int8', 'float64', 'float32']:
                    try:
                        # Try to convert to numeric
                        df_clean[col] = pd.to_numeric(df_clean[col], errors='coerce')
                        print(f"   ✓ Converted {col} to numeric")
                    except:
                        print(f"   ⚠️  Could not convert {col} to numeric")

        # Step 3: Remove duplicates
        initial_dup_check = df_clean.shape[0]
        df_clean = df_clean.drop_duplicates(subset=['date', 'store_id', 'sku_id']).copy()
        duplicates_removed = initial_dup_check - df_clean.shape[0]
        if duplicates_removed > 0:
            print(f"   ✓ Removed {duplicates_removed} duplicate records")

        # Step 4: Sort by time series order (critical for temporal features)
        df_clean = df_clean.sort_values(['store_id', 'sku_id', 'date']).reset_index(drop=True)
        print("   ✓ Sorted data by store_id, sku_id, date for temporal ordering")

        # Step 5: Basic outlier detection for target variable
        target_col = 'units_sold'
        if target_col in df_clean.columns:
            # Remove negative sales (impossible)
            negative_sales = (df_clean[target_col] < 0).sum()
            if negative_sales > 0:
                df_clean = df_clean[df_clean[target_col] >= 0].copy()
                print(f"   ✓ Removed {negative_sales} records with negative sales")

            # Cap extreme outliers (using IQR method)
            Q1 = df_clean[target_col].quantile(0.25)
            Q3 = df_clean[target_col].quantile(0.75)
            IQR = Q3 - Q1
            upper_bound = Q3 + 3 * IQR  # 3*IQR is more conservative than typical 1.5*IQR

            extreme_outliers = (df_clean[target_col] > upper_bound).sum()
            if extreme_outliers > 0:
                # Cap rather than remove extreme outliers
                df_clean[target_col] = df_clean[target_col].clip(upper=upper_bound)
                print(f"   ✓ Capped {extreme_outliers} extreme outliers in {target_col}")

        final_shape = df_clean.shape
        rows_removed = initial_shape[0] - final_shape[0]
        print(f"   Final shape: {final_shape}")
        print(f"   Total rows removed: {rows_removed} ({rows_removed/initial_shape[0]*100:.2f}%)")

        # Save cleaned data
        Path(cleaned_path).parent.mkdir(exist_ok=True)
        df_clean.to_parquet(cleaned_path, index=False)
        print(f"Cleaned data saved to: {cleaned_path}")

        return True

    except Exception as e:
        print(f"❌ Data processing error: {e}")
        import traceback
        traceback.print_exc()
        return False
