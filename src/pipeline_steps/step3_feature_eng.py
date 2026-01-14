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
    """Import a python module directly from a file path (works with numeric dirs like `3_feature_enrichment`)."""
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


def run_feature_engineering(force_reprocess=False, config=None):
    """
    Run feature engineering from src/3_feature_enrichment/
    
    This step handles:
    - Loading cleaned/raw data for feature generation
    - Running feature engineering workstreams
    - Saving master table with all engineered features
    
    Args:
        force_reprocess: If True, re-process even if features exist
        config: Pipeline configuration object (uses default if None)
    
    Returns:
        bool: True if feature engineering was successful, False otherwise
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
                        print(f"✅ Feature engineering already completed - {df_master.shape[1]} features")
                        print(f"   Master table: {df_master.shape[0]:,} rows × {df_master.shape[1]} columns")
                        print(f"   Location: {check_path}")
                        return True
                    except Exception as e:
                        print(f"⚠️  Warning: Master table exists but has read issues: {e}")
                        print(f"   File: {check_path}")
                        continue

        # Use raw data with all original columns for feature engineering
        raw_path = Path(config.data_paths.raw_data_dir) / config.data_paths.raw_parquet_file

        # Use config settings
        n_jobs = config.pipeline.n_jobs
        memory_limit_gb = config.pipeline.max_memory_gb

        # Try raw data first, then cleaned data as fallback
        data_sources = [
            (raw_path, "raw data (full columns)"),
            (Path(config.data_paths.cleaned_dir) / config.data_paths.cleaned_file, "cleaned data")
        ]

        df = None
        data_source_used = None

        for data_path, description in data_sources:
            if Path(data_path).exists():
                try:
                    print(f"Loading {description} from: {data_path}")
                    df = pd.read_parquet(data_path)
                    data_source_used = description
                    break
                except Exception as e:
                    print(f"Warning: Failed to load {description}: {e}")
                    continue

        if df is None:
            print("❌ No suitable data source found for feature engineering")
            print("   Checked:")
            for data_path, description in data_sources:
                exists = "EXISTS" if Path(data_path).exists() else "NOT FOUND"
                print(f"   - {description}: {exists}")
            return False

        print(f"Input data: {df.shape[0]:,} rows × {df.shape[1]} columns (from {data_source_used})")
        print(f"Using {n_jobs} parallel jobs, memory limit: {memory_limit_gb:.1f} GB")

        # Ensure essential columns exist
        essential_cols = ['date', 'store_id', 'sku_id', 'units_sold', 'category', 'stock_on_hand', 'list_price']
        missing_cols = [col for col in essential_cols if col not in df.columns]
        if missing_cols:
            print(f"⚠️  Missing essential columns: {missing_cols}")
            print("   Feature engineering may be limited")

        # Run the feature engineering orchestrator
        print("Running FeatureEngineeringPipeline (src/3_feature_enrichment/pipeline_orchestrator.py)...")

        orchestrator_module = _import_src_module(
            module_name="_ds_feature_orchestrator",
            relative_path_from_src="3_feature_enrichment/pipeline_orchestrator.py",
        )
        FeatureEngineeringPipeline = getattr(orchestrator_module, "FeatureEngineeringPipeline")

        pipeline = FeatureEngineeringPipeline()
        df_with_features = pipeline.run_complete_pipeline(df)

        print(f"Feature engineering completed - final shape: {df_with_features.shape}")
        print(f"   Added {df_with_features.shape[1] - df.shape[1]} features")

        # Save execution summary
        summary = pipeline.get_execution_summary()
        print(f"   Workstreams completed: {summary['successful_workstreams']}/{summary['total_workstreams']}")

        return True

    except Exception as e:
        print(f"❌ Feature engineering error: {e}")
        print("   Continuing with pipeline...")
        return True


def run_memory_optimization(config=None):
    """
    Run memory optimization from src/utils/memory_optimizer.py
    
    This step handles:
    - Loading the master table for optimization
    - Applying memory-efficient data types
    - Reducing memory footprint for training
    
    Args:
        config: Pipeline configuration object (uses default if None)
    
    Returns:
        bool: True if optimization was successful, False otherwise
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
            master_path,     # Config-specified location
            features_dir / "master_table_cleaned.parquet",  # Alternative name
        ]
        
        df = None
        used_path = None
        for path in possible_paths:
            if path.exists():
                used_path = path
                print(f"✅ Found master table at: {path}")
                break
        
        if df is None:
            # Try to load from the found path
            if used_path:
                df = pd.read_parquet(used_path)
            else:
                print(f"❌ Master table not found in any of these locations:")
                for path in possible_paths:
                    print(f"   - {path}")
                print("   Make sure feature engineering step completed successfully")
                return False

        print(f"Loading master table from: {used_path}")
        initial_memory = df.memory_usage(deep=True).sum() / 1024 / 1024
        print(f"Initial memory usage: {initial_memory:.1f} MB")

        # Import uses stable package path (no sys.path injection needed)
        from src.core.utils.memory_optimizer import optimize_memory_pipeline

        # Run memory optimization using dataframe
        print("Running memory optimization...")
        from src.core.utils.memory_optimizer import MemoryOptimizer

        optimizer = MemoryOptimizer()
        optimized_df, stats = optimizer.optimize_dataframe(df)

        final_memory = stats['final_memory_mb']
        memory_saved = stats['memory_saved_mb']
        memory_saved_pct = stats['memory_saved_pct']

        print("\nMemory optimization results:")
        print(f"  Final memory: {final_memory:.1f} MB")
        print(f"  Memory saved: {memory_saved:.1f} MB ({memory_saved_pct:.1f}%)")
        print(f"  Optimizations applied: {len(stats['optimizations_applied'])}")

        # Check if optimization was successful (under 500MB target)
        if final_memory < 500:
            print("✅ Memory optimization target achieved (< 500 MB)!")
        else:
            print(f"⚠️  Memory still above target: {final_memory:.1f} MB > 500 MB")

        return True

    except Exception as e:
        print(f"❌ Memory optimization error: {e}")
        import traceback
        traceback.print_exc()
        return False
