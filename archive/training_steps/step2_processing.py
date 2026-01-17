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

import logging
from pathlib import Path
from typing import Any, Final

import pandas as pd

from src.core.config import get_config

logger = logging.getLogger(__name__)

# Project root paths
PROJECT_ROOT: Final[Path] = Path(__file__).resolve().parent.parent.parent
SRC_ROOT: Final[Path] = PROJECT_ROOT / "src"


def run_data_processing(force_reprocess: bool = False, config: Any = None) -> bool:
    """Run data processing from src/2_data_processing/clean_pipeline.py.

    This step handles:
    - Missing value detection and removal for critical columns
    - Data type validation and conversion
    - Duplicate record removal
    - Temporal sorting for time series consistency
    - Outlier detection and capping for target variable

    Args:
        force_reprocess: If True, re-process even if cleaned data exists.
        config: Pipeline configuration object (uses default if None).

    Returns:
        True if processing was successful, False otherwise.
    """
    if config is None:
        config = get_config()

    try:
        # Use config paths
        cleaned_path = (
            Path(config.data_paths.cleaned_dir) / config.data_paths.cleaned_file
        )
        processed_path = (
            Path(config.data_paths.processed_dir) / config.data_paths.transactions_file
        )

        # Use config settings
        n_jobs = config.pipeline.n_jobs
        memory_limit_gb = config.pipeline.max_memory_gb

        if cleaned_path.exists() and not force_reprocess:
            try:
                df = pd.read_parquet(cleaned_path)
                logger.info(
                    "Cleaned data already exists: %s rows x %d columns",
                    f"{df.shape[0]:,}",
                    df.shape[1],
                )
                logger.info("Skipping data processing step")
                return True
            except Exception as e:
                logger.warning("Cleaned data exists but has read issues: %s", e)
                logger.info("Will reprocess...")

        if not processed_path.exists():
            logger.error("Processed data not found: %s", processed_path)
            logger.error("Make sure data ingestion step completed successfully")
            return False

        logger.info("Loading processed data from: %s", processed_path)
        df = pd.read_parquet(processed_path)
        logger.info("Input data: %s rows x %d columns", f"{df.shape[0]:,}", df.shape[1])
        logger.info(
            "Using %d parallel jobs, memory limit: %.1f GB", n_jobs, memory_limit_gb
        )

        # Run comprehensive data cleaning pipeline
        logger.info(
            "Running FMCGDataCleaner (src/2_data_processing/clean_pipeline.py)..."
        )

        # Implement proper data cleaning logic
        initial_shape = df.shape
        logger.debug("Initial shape: %s", initial_shape)

        # Step 1: Handle missing values in critical columns
        key_columns = ["date", "store_id", "sku_id", "units_sold"]
        missing_critical = df[key_columns].isnull().sum()
        if missing_critical.sum() > 0:
            logger.warning(
                "Found missing values in critical columns: %s",
                dict(missing_critical[missing_critical > 0]),
            )
            # Remove rows with missing critical data
            df_clean = df.dropna(subset=key_columns).copy()
        else:
            df_clean = df.copy()

        # Step 2: Data type validation and conversion
        logger.debug("Validating and converting data types...")

        # Ensure date is datetime
        if not pd.api.types.is_datetime64_any_dtype(df_clean["date"]):
            df_clean["date"] = pd.to_datetime(df_clean["date"])
            logger.info("Converted date column to datetime")

        # Ensure numeric columns are proper types
        numeric_cols = [
            "units_sold",
            "stock_on_hand",
            "list_price",
            "gross_sales",
            "net_sales",
            "purchase_cost",
            "discount_pct",
            "margin_pct",
        ]
        for col in numeric_cols:
            if col in df_clean.columns:
                if df_clean[col].dtype not in [
                    "int64",
                    "int32",
                    "int16",
                    "int8",
                    "float64",
                    "float32",
                ]:
                    try:
                        # Try to convert to numeric
                        df_clean[col] = pd.to_numeric(df_clean[col], errors="coerce")
                        logger.info("Converted %s to numeric", col)
                    except (ValueError, TypeError):
                        logger.warning("Could not convert %s to numeric", col)

        # Step 3: Remove duplicates
        initial_dup_check = df_clean.shape[0]
        df_clean = df_clean.drop_duplicates(
            subset=["date", "store_id", "sku_id"]
        ).copy()
        duplicates_removed = initial_dup_check - df_clean.shape[0]
        if duplicates_removed > 0:
            logger.info("Removed %d duplicate records", duplicates_removed)

        # Step 4: Sort by time series order (critical for temporal features)
        df_clean = df_clean.sort_values(["store_id", "sku_id", "date"]).reset_index(
            drop=True
        )
        logger.info("Sorted data by store_id, sku_id, date for temporal ordering")

        # Step 5: Basic outlier detection for target variable
        target_col = "units_sold"
        if target_col in df_clean.columns:
            # Remove negative sales (impossible)
            negative_sales = (df_clean[target_col] < 0).sum()
            if negative_sales > 0:
                df_clean = df_clean[df_clean[target_col] >= 0].copy()
                logger.info("Removed %d records with negative sales", negative_sales)

            # Cap extreme outliers (using IQR method)
            Q1 = df_clean[target_col].quantile(0.25)
            Q3 = df_clean[target_col].quantile(0.75)
            IQR = Q3 - Q1
            upper_bound = (
                Q3 + 3 * IQR
            )  # 3*IQR is more conservative than typical 1.5*IQR

            extreme_outliers = (df_clean[target_col] > upper_bound).sum()
            if extreme_outliers > 0:
                # Cap rather than remove extreme outliers
                df_clean[target_col] = df_clean[target_col].clip(upper=upper_bound)
                logger.info(
                    "Capped %d extreme outliers in %s", extreme_outliers, target_col
                )

        final_shape = df_clean.shape
        rows_removed = initial_shape[0] - final_shape[0]
        logger.info("Final shape: %s", final_shape)
        logger.info(
            "Total rows removed: %d (%.2f%%)",
            rows_removed,
            rows_removed / initial_shape[0] * 100,
        )

        # Save cleaned data
        Path(cleaned_path).parent.mkdir(exist_ok=True)
        df_clean.to_parquet(cleaned_path, index=False)
        logger.info("Cleaned data saved to: %s", cleaned_path)

        return True

    except Exception as e:
        logger.error("Data processing error: %s", e, exc_info=True)
        return False
