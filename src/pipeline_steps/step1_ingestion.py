#!/usr/bin/env python3
"""
STEP 1: DATA INGESTION
======================

This module handles the data ingestion step of the FMCG forecasting pipeline.
It converts raw CSV data to optimized Parquet format.

Features:
    - CSV to Parquet conversion with chunked processing
    - Data type optimization for memory efficiency
    - Basic data exploration and validation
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


def _ensure_project_root_on_path() -> None:
    """Ensure project root is on sys.path for stable `from src...` imports."""
    project_root_str = str(PROJECT_ROOT)
    if project_root_str not in sys.path:
        sys.path.insert(0, project_root_str)


def _import_module_from_file(module_name: str, file_path: Path) -> ModuleType:
    """Import a python module directly from a file path (works with numeric dirs like `1_data_ingestion`)."""
    if not file_path.exists():
        raise FileNotFoundError(f"Module file not found: {file_path}")

    spec = importlib.util.spec_from_file_location(module_name, file_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not create import spec for {module_name} at {file_path}")

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _import_src_module(module_name: str, relative_path_from_src: str) -> ModuleType:
    """Import module from within src/ by relative file path."""
    _ensure_project_root_on_path()
    file_path = SRC_ROOT / relative_path_from_src
    return _import_module_from_file(module_name, file_path)


def run_data_ingestion(force_reprocess=False, config=None):
    """
    Load and prepare raw data using src/1_data_ingestion/ingest.py
    
    This step handles:
    - CSV to Parquet conversion for faster subsequent reads
    - Data type optimization to reduce memory footprint
    - Basic data exploration to validate the loaded data
    
    Args:
        force_reprocess: If True, re-process even if cached data exists
        config: Pipeline configuration object (uses default if None)
    
    Returns:
        bool: True if ingestion was successful, False otherwise
    """
    if config is None:
        config = get_config()

    try:
        ingest_module = _import_src_module(
            module_name="_ds_ingest_module",
            relative_path_from_src="1_data_ingestion/ingest.py",
        )
        convert_csv_to_parquet = getattr(ingest_module, "convert_csv_to_parquet")
        optimize_data_types = getattr(ingest_module, "optimize_data_types")

        # Use config paths
        csv_path = Path(config.data_paths.raw_data_dir) / config.data_paths.csv_transactions
        parquet_path = Path(config.data_paths.processed_dir) / config.data_paths.transactions_file
        raw_parquet_path = Path(config.data_paths.raw_data_dir) / config.data_paths.raw_parquet_file

        # Use config settings for ingest
        chunk_size = config.pipeline.chunk_size
        memory_limit_gb = config.pipeline.max_memory_gb

        # Check if parquet already exists (skip processing unless force)
        if parquet_path.exists() and not force_reprocess:
            print(f"Processed data already exists: {parquet_path}")
            try:
                df = pd.read_parquet(parquet_path)
                print(f"   Data shape: {df.shape[0]:,} rows × {df.shape[1]} columns")
                return True
            except Exception as e:
                print(f"Warning: Existing parquet file corrupted: {e}")
                print("   Will reprocess...")

        # Try CSV to Parquet conversion first (using ingest.py)
        if csv_path.exists():
            print(f"Found CSV file: {csv_path}")
            print("Converting CSV to Parquet using src/1_data_ingestion/ingest.py...")
            print(f"Using chunk size: {chunk_size:,} rows, memory limit: {memory_limit_gb:.1f} GB")
            convert_csv_to_parquet(csv_path, parquet_path, chunk_size=chunk_size, memory_limit_gb=memory_limit_gb)
            print("CSV to Parquet conversion completed")
            return True

        # If no CSV, try loading existing parquet
        elif raw_parquet_path.exists():
            print(f"Loading raw parquet data: {raw_parquet_path}")
            df = pd.read_parquet(raw_parquet_path)
            print(f"Loaded {df.shape[0]:,} rows × {df.shape[1]} columns")

            # Apply data type optimization from ingest.py
            print("Optimizing data types...")
            df_original_memory = df.memory_usage(deep=True).sum()
            df, opt_stats = optimize_data_types(df)
            df_optimized_memory = df.memory_usage(deep=True).sum()

            memory_savings = (df_original_memory - df_optimized_memory) / 1024 / 1024
            memory_savings_pct = (memory_savings / (df_original_memory / 1024 / 1024)) * 100

            print(f"Memory savings: {memory_savings:.2f} MB ({memory_savings_pct:.1f}%)")

            # Save optimized data
            Path(parquet_path).parent.mkdir(exist_ok=True)
            df.to_parquet(parquet_path, index=False, engine="pyarrow")
            print(f"Optimized data saved to: {parquet_path}")

        else:
            print("❌ No data sources found:")
            print(f"   CSV: {csv_path} - {'EXISTS' if csv_path.exists() else 'NOT FOUND'}")
            print(f"   Raw Parquet: {raw_parquet_path} - {'EXISTS' if raw_parquet_path.exists() else 'NOT FOUND'}")
            return False

        # Basic data exploration
        df = pd.read_parquet(parquet_path)
        print("\nBasic data exploration:")
        try:
            # Handle categorical date column
            if pd.api.types.is_categorical_dtype(df['date']):
                date_min = df['date'].cat.categories.min()
                date_max = df['date'].cat.categories.max()
            else:
                date_min = df['date'].min()
                date_max = df['date'].max()
            print(f"  - Date range: {date_min} to {date_max}")
        except:
            print("  - Date range: Unable to determine")
        print(f"  - Stores: {df['store_id'].nunique()}")
        print(f"  - SKUs: {df['sku_id'].nunique()}")
        print(f"  - Target range: {df['units_sold'].min()} - {df['units_sold'].max()}")

        return True

    except Exception as e:
        print(f"❌ Data ingestion error: {e}")
        import traceback
        traceback.print_exc()
        return False
