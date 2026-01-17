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

import importlib.util
import logging
import sys
from pathlib import Path
from types import ModuleType
from typing import Any, Final

import pandas as pd

from src.core.config import get_config

logger = logging.getLogger(__name__)

# Project root paths
PROJECT_ROOT: Final[Path] = Path(__file__).resolve().parent.parent.parent
SRC_ROOT: Final[Path] = PROJECT_ROOT / "src"


def _ensure_project_root_on_path() -> None:
    """Ensure project root is on sys.path for stable `from src...` imports."""
    project_root_str = str(PROJECT_ROOT)
    if project_root_str not in sys.path:
        sys.path.insert(0, project_root_str)


def _import_module_from_file(module_name: str, file_path: Path) -> ModuleType:
    """Import a python module directly from a file path."""
    if not file_path.exists():
        raise FileNotFoundError(f"Module file not found: {file_path}")

    spec = importlib.util.spec_from_file_location(module_name, file_path)
    if spec is None or spec.loader is None:
        raise ImportError(
            f"Could not create import spec for {module_name} at {file_path}"
        )

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _import_src_module(module_name: str, relative_path_from_src: str) -> ModuleType:
    """Import module from within src/ by relative file path."""
    _ensure_project_root_on_path()
    file_path = SRC_ROOT / relative_path_from_src
    return _import_module_from_file(module_name, file_path)


def run_data_ingestion(force_reprocess: bool = False, config: Any = None) -> bool:
    """Load and prepare raw data using src/1_data_ingestion/ingest.py.

    This step handles:
    - CSV to Parquet conversion for faster subsequent reads
    - Data type optimization to reduce memory footprint
    - Basic data exploration to validate the loaded data

    Args:
        force_reprocess: If True, re-process even if cached data exists.
        config: Pipeline configuration object (uses default if None).

    Returns:
        True if ingestion was successful, False otherwise.
    """
    if config is None:
        config = get_config()

    try:
        ingest_module = _import_src_module(
            module_name="_ds_ingest_module",
            relative_path_from_src="1_data_ingestion/ingest.py",
        )
        convert_csv_to_parquet = ingest_module.convert_csv_to_parquet
        optimize_data_types = ingest_module.optimize_data_types

        # Use config paths
        csv_path = (
            Path(config.data_paths.raw_data_dir) / config.data_paths.csv_transactions
        )
        parquet_path = (
            Path(config.data_paths.processed_dir) / config.data_paths.transactions_file
        )
        raw_parquet_path = (
            Path(config.data_paths.raw_data_dir) / config.data_paths.raw_parquet_file
        )

        # Use config settings for ingest
        chunk_size = config.pipeline.chunk_size
        memory_limit_gb = config.pipeline.max_memory_gb

        # Check if parquet already exists (skip processing unless force)
        if parquet_path.exists() and not force_reprocess:
            logger.info("Processed data already exists: %s", parquet_path)
            try:
                df = pd.read_parquet(parquet_path)
                logger.info(
                    "Data shape: %s rows x %d columns", f"{df.shape[0]:,}", df.shape[1]
                )
                return True
            except Exception as e:
                logger.warning("Existing parquet file corrupted: %s", e)
                logger.info("Will reprocess...")

        # Try CSV to Parquet conversion first (using ingest.py)
        if csv_path.exists():
            logger.info("Found CSV file: %s", csv_path)
            logger.info(
                "Converting CSV to Parquet using src/1_data_ingestion/ingest.py..."
            )
            logger.info(
                "Using chunk size: %s rows, memory limit: %.1f GB",
                f"{chunk_size:,}",
                memory_limit_gb,
            )
            convert_csv_to_parquet(
                csv_path,
                parquet_path,
                chunk_size=chunk_size,
                memory_limit_gb=memory_limit_gb,
            )
            logger.info("CSV to Parquet conversion completed")
            return True

        # If no CSV, try loading existing parquet
        elif raw_parquet_path.exists():
            logger.info("Loading raw parquet data: %s", raw_parquet_path)
            df = pd.read_parquet(raw_parquet_path)
            logger.info("Loaded %s rows x %d columns", f"{df.shape[0]:,}", df.shape[1])

            # Apply data type optimization from ingest.py
            logger.info("Optimizing data types...")
            df_original_memory = df.memory_usage(deep=True).sum()
            df, _opt_stats = optimize_data_types(df)
            df_optimized_memory = df.memory_usage(deep=True).sum()

            memory_savings = (df_original_memory - df_optimized_memory) / 1024 / 1024
            memory_savings_pct = (
                memory_savings / (df_original_memory / 1024 / 1024)
            ) * 100

            logger.info(
                "Memory savings: %.2f MB (%.1f%%)", memory_savings, memory_savings_pct
            )

            # Save optimized data
            Path(parquet_path).parent.mkdir(exist_ok=True)
            df.to_parquet(parquet_path, index=False, engine="pyarrow")
            logger.info("Optimized data saved to: %s", parquet_path)

        else:
            logger.error("No data sources found:")
            logger.error(
                "CSV: %s - %s",
                csv_path,
                "EXISTS" if csv_path.exists() else "NOT FOUND",
            )
            logger.error(
                "Raw Parquet: %s - %s",
                raw_parquet_path,
                "EXISTS" if raw_parquet_path.exists() else "NOT FOUND",
            )
            return False

        # Basic data exploration
        df = pd.read_parquet(parquet_path)
        logger.info("Basic data exploration:")
        try:
            # Handle categorical date column
            if pd.api.types.is_categorical_dtype(df["date"]):
                date_min = df["date"].cat.categories.min()
                date_max = df["date"].cat.categories.max()
            else:
                date_min = df["date"].min()
                date_max = df["date"].max()
            logger.info("Date range: %s to %s", date_min, date_max)
        except (KeyError, TypeError, AttributeError):
            logger.warning("Date range: Unable to determine")
        logger.info("Stores: %d", df["store_id"].nunique())
        logger.info("SKUs: %d", df["sku_id"].nunique())
        logger.info(
            "Target range: %s - %s", df["units_sold"].min(), df["units_sold"].max()
        )

        return True

    except Exception as e:
        logger.error("Data ingestion error: %s", e, exc_info=True)
        return False
