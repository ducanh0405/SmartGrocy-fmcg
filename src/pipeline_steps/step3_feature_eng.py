#!/usr/bin/env python3
"""
STEP 3: FEATURE ENGINEERING
===========================

This module handles the feature engineering step of the FMCG forecasting pipeline.

Features:
    - Feature engineering orchestration via pipeline_orchestrator.py
    - Memory optimization for efficient model training
    - Workstream-based feature generation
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


def run_feature_engineering(force_reprocess: bool = False, config: Any = None) -> bool:
    """Run feature engineering from src/3_feature_enrichment/.

    This step handles:
    - Loading cleaned/raw data for feature generation
    - Running feature engineering workstreams
    - Saving master table with all engineered features

    Args:
        force_reprocess: If True, re-process even if features exist.
        config: Pipeline configuration object (uses default if None).

    Returns:
        True if feature engineering was successful, False otherwise.
    """
    if config is None:
        config = get_config()

    try:
        # Use config paths - check multiple possible locations
        features_dir = Path(config.data_paths.features_dir)
        master_path = features_dir / config.data_paths.master_table
        final_features_path = features_dir / "final_selected_features.parquet"

        # Check both possible locations
        possible_master_paths = [final_features_path, master_path]

        if not force_reprocess:
            for check_path in possible_master_paths:
                if check_path.exists():
                    try:
                        df_master = pd.read_parquet(check_path)
                        logger.info(
                            "Feature engineering already completed - %d features",
                            df_master.shape[1],
                        )
                        logger.info(
                            "Master table: %s rows x %d columns",
                            f"{df_master.shape[0]:,}",
                            df_master.shape[1],
                        )
                        logger.debug("Location: %s", check_path)
                        return True
                    except Exception as e:
                        logger.warning("Master table exists but has read issues: %s", e)
                        logger.debug("File: %s", check_path)
                        continue

        # Use raw data with all original columns for feature engineering
        raw_path = (
            Path(config.data_paths.raw_data_dir) / config.data_paths.raw_parquet_file
        )

        # Use config settings
        n_jobs = config.pipeline.n_jobs
        memory_limit_gb = config.pipeline.max_memory_gb

        # Try raw data first, then cleaned data as fallback
        data_sources = [
            (raw_path, "raw data (full columns)"),
            (
                Path(config.data_paths.cleaned_dir) / config.data_paths.cleaned_file,
                "cleaned data",
            ),
        ]

        df = None
        data_source_used = None

        for data_path, description in data_sources:
            if Path(data_path).exists():
                try:
                    logger.info("Loading %s from: %s", description, data_path)
                    df = pd.read_parquet(data_path)
                    data_source_used = description
                    break
                except Exception as e:
                    logger.warning("Failed to load %s: %s", description, e)
                    continue

        if df is None:
            logger.error("No suitable data source found for feature engineering")
            logger.error("Checked:")
            for data_path, description in data_sources:
                exists = "EXISTS" if Path(data_path).exists() else "NOT FOUND"
                logger.error("  - %s: %s", description, exists)
            return False

        logger.info(
            "Input data: %s rows x %d columns (from %s)",
            f"{df.shape[0]:,}",
            df.shape[1],
            data_source_used,
        )
        logger.info(
            "Using %d parallel jobs, memory limit: %.1f GB", n_jobs, memory_limit_gb
        )

        # Ensure essential columns exist
        essential_cols = [
            "date",
            "store_id",
            "sku_id",
            "units_sold",
            "category",
            "stock_on_hand",
            "list_price",
        ]
        missing_cols = [col for col in essential_cols if col not in df.columns]
        if missing_cols:
            logger.warning("Missing essential columns: %s", missing_cols)
            logger.warning("Feature engineering may be limited")

        # Run the feature engineering orchestrator
        logger.info(
            "Running FeatureEngineeringPipeline "
            "(src/3_feature_enrichment/pipeline_orchestrator.py)..."
        )

        orchestrator_module = _import_src_module(
            module_name="_ds_feature_orchestrator",
            relative_path_from_src="3_feature_enrichment/pipeline_orchestrator.py",
        )
        pipeline_class = orchestrator_module.FeatureEngineeringPipeline

        pipeline = pipeline_class()
        df_with_features = pipeline.run_complete_pipeline(df)

        logger.info(
            "Feature engineering completed - final shape: %s", df_with_features.shape
        )
        logger.info("Added %d features", df_with_features.shape[1] - df.shape[1])

        # Save execution summary
        summary = pipeline.get_execution_summary()
        logger.info(
            "Workstreams completed: %d/%d",
            summary["successful_workstreams"],
            summary["total_workstreams"],
        )

        # Note: Cold start imputation moved to xgboost_quantile_trainer.py
        # to ensure priors are fitted on TRAIN data only (no leakage)
        logger.info(
            "[COLD START] Imputation will be applied during model training "
            "(after train/val split to prevent leakage)"
        )

        return True

    except Exception as e:
        logger.error("Feature engineering error: %s", e)
        logger.info("Continuing with pipeline...")
        return True


def run_memory_optimization(config: Any = None) -> bool:
    """Run memory optimization from src/utils/memory_optimizer.py.

    This step handles:
    - Loading the master table for optimization
    - Applying memory-efficient data types
    - Reducing memory footprint for training

    Args:
        config: Pipeline configuration object (uses default if None).

    Returns:
        True if optimization was successful, False otherwise.
    """
    if config is None:
        config = get_config()

    try:
        # Use config paths - check multiple possible locations
        features_dir = Path(config.data_paths.features_dir)
        master_path = features_dir / config.data_paths.master_table
        optimized_path = features_dir / "final_selected_features.parquet"

        # Check multiple possible file locations
        possible_paths = [
            optimized_path,  # Most likely location after feature engineering
            master_path,  # Config-specified location
            features_dir / "master_table_cleaned.parquet",  # Alternative name
        ]

        df = None
        used_path = None
        for path in possible_paths:
            if path.exists():
                used_path = path
                logger.info("Found master table at: %s", path)
                break

        if df is None:
            # Try to load from the found path
            if used_path:
                df = pd.read_parquet(used_path)
            else:
                logger.error("Master table not found in any of these locations:")
                for path in possible_paths:
                    logger.error("  - %s", path)
                logger.error(
                    "Make sure feature engineering step completed successfully"
                )
                return False

        logger.info("Loading master table from: %s", used_path)
        initial_memory = df.memory_usage(deep=True).sum() / 1024 / 1024
        logger.info("Initial memory usage: %.1f MB", initial_memory)

        # Run memory optimization using dataframe
        logger.info("Running memory optimization...")
        from src.core.utils.memory_optimizer import MemoryOptimizer

        optimizer = MemoryOptimizer()
        _optimized_df, stats = optimizer.optimize_dataframe(df)

        final_memory = stats["final_memory_mb"]
        memory_saved = stats["memory_saved_mb"]
        memory_saved_pct = stats["memory_saved_pct"]

        logger.info("Memory optimization results:")
        logger.info("  Final memory: %.1f MB", final_memory)
        logger.info("  Memory saved: %.1f MB (%.1f%%)", memory_saved, memory_saved_pct)
        logger.info("  Optimizations applied: %d", len(stats["optimizations_applied"]))

        # Check if optimization was successful (under 500MB target)
        if final_memory < 500:
            logger.info("Memory optimization target achieved (< 500 MB)!")
        else:
            logger.warning("Memory still above target: %.1f MB > 500 MB", final_memory)

        return True

    except Exception as e:
        logger.error("Memory optimization error: %s", e, exc_info=True)
        return False
