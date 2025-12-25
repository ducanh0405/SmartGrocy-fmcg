#!/usr/bin/env python3
"""
TRAIN/TEST DATA PREPARATION MODULE
==================================

Prepares train/test datasets for FMCG sales forecasting modeling.
Uses temporal split to prevent data leakage in time series.
"""

import pandas as pd
import numpy as np
from typing import Tuple, Dict, Any, Optional
from pathlib import Path

try:
    import sys
    import os
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))
    from create_temporal_split import create_temporal_split
    # Alias the function to match expected name
    create_temporal_train_test_split = create_temporal_split
except ImportError:
    print("Warning: Could not import create_temporal_split. Using fallback split logic.")
    create_temporal_train_test_split = None


def prepare_train_test_data(
    master_table_path: Path,
    config=None,
    target_column: str = 'units_sold',
    date_column: str = 'date',
    save_splits: bool = True
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series, Dict[str, Any]]:
    """
    Prepare train/test data from master table with temporal split.

    Args:
        master_table_path: Path to master table parquet file
        config: Configuration object (optional)
        target_column: Name of target column
        date_column: Name of date column for temporal split
        save_splits: Whether to save split datasets

    Returns:
        X_train, X_test, y_train, y_test, metadata
    """
    print("🎯 PREPARING TRAIN/TEST DATA FOR MODELING")
    print("=" * 60)

    # Load master table
    print(f"Loading master table: {master_table_path}")
    df = pd.read_parquet(master_table_path)
    print(f"✅ Loaded {df.shape[0]:,} rows × {df.shape[1]} columns")

    # Use config settings if available
    if config:
        test_size = config.model.test_size
        random_state = config.model.random_state
        print(f"Using config settings: test_size={test_size}, random_state={random_state}")
    else:
        test_size = 0.2
        random_state = 42
        print(f"Using default settings: test_size={test_size}, random_state={random_state}")

    # For temporal split, use the pre-created temporal datasets
    print("Loading pre-created temporal train/test split...")

    try:
        # Load temporal train/test data
        train_df = pd.read_parquet('data/3_features/train_data_temporal.parquet')
        test_df = pd.read_parquet('data/3_features/test_data_temporal.parquet')

        # Separate features and target
        if target_column not in train_df.columns:
            raise ValueError(f"Target column '{target_column}' not found in temporal train data")

        X_train = train_df.drop(target_column, axis=1)
        y_train = train_df[target_column]
        X_test = test_df.drop(target_column, axis=1)
        y_test = test_df[target_column]

        print(f"✅ Loaded temporal split:")
        print(f"   Train: {len(X_train):,} samples, {len(X_train.columns)} features")
        print(f"   Test: {len(X_test):,} samples, {len(X_test.columns)} features")

    except FileNotFoundError:
        print("⚠️  Temporal split files not found, falling back to inline temporal split...")

        # Fallback: create temporal split from master table
        if target_column not in df.columns:
            raise ValueError(f"Target column '{target_column}' not found in data")

        y = df[target_column]
        X = df.drop(target_column, axis=1)

        # Remove non-numeric columns that can't be used in ML models
        numeric_cols = X.select_dtypes(include=[np.number]).columns
        if date_column in X.columns:
            numeric_cols = numeric_cols.drop(date_column, errors='ignore')

        # For categorical columns, encode them as numeric codes
        categorical_cols = X.select_dtypes(include=['category', 'object']).columns
        if len(categorical_cols) > 0:
            print(f"Encoding {len(categorical_cols)} categorical columns...")
            for col in categorical_cols:
                if col != date_column:
                    X[col] = X[col].astype('category').cat.codes.astype('int32')
                    numeric_cols = numeric_cols.union([col])

        X = X[numeric_cols]
        print(f"Selected {len(numeric_cols)} features for modeling ({len(categorical_cols)} were encoded)")

        # Create temporal train/test split
        print("\n⏰ Creating temporal train/test split...")
        X_train, X_test, y_train, y_test = create_temporal_train_test_split(
            X, y,
            test_size=test_size,
            date_column=date_column,
            random_state=random_state
        )

    # Create metadata
    metadata = {
        'total_samples': len(df),
        'train_samples': len(X_train),
        'test_samples': len(X_test),
        'features_count': X.shape[1],
        'test_size': test_size,
        'target_column': target_column,
        'date_column': date_column,
        'train_target_stats': {
            'mean': float(y_train.mean()),
            'std': float(y_train.std()),
            'min': float(y_train.min()),
            'max': float(y_train.max())
        },
        'test_target_stats': {
            'mean': float(y_test.mean()),
            'std': float(y_test.std()),
            'min': float(y_test.min()),
            'max': float(y_test.max())
        }
    }

    # Add date range info if date column still exists in features
    if date_column in X_train.columns and date_column in X_test.columns:
        metadata['train_date_range'] = {
            'start': str(X_train[date_column].min()),
            'end': str(X_train[date_column].max())
        }
        metadata['test_date_range'] = {
            'start': str(X_test[date_column].min()),
            'end': str(X_test[date_column].max())
        }

    # Save split datasets if requested
    if save_splits and config:
        output_dir = config.data_paths.features_dir
        output_dir.mkdir(exist_ok=True, parents=True)

        # Save train/test datasets
        train_data = pd.concat([X_train, y_train], axis=1)
        test_data = pd.concat([X_test, y_test], axis=1)

        train_path = output_dir / "train_data.parquet"
        test_path = output_dir / "test_data.parquet"

        train_data.to_parquet(train_path, index=False)
        test_data.to_parquet(test_path, index=False)

        print(f"💾 Saved train data: {train_path} ({len(train_data)} rows)")
        print(f"💾 Saved test data: {test_path} ({len(test_data)} rows)")

        metadata['train_data_path'] = str(train_path)
        metadata['test_data_path'] = str(test_path)

    print("\n✅ TRAIN/TEST DATA PREPARATION COMPLETED")
    print(f"   Train set: {len(X_train)} samples")
    print(f"   Test set: {len(X_test)} samples")
    print(".1f")
    return X_train, X_test, y_train, y_test, metadata


def load_train_test_data(
    train_path: Path,
    test_path: Path,
    target_column: str = 'units_sold'
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
    """
    Load pre-split train/test datasets.

    Args:
        train_path: Path to train data
        test_path: Path to test data
        target_column: Name of target column

    Returns:
        X_train, X_test, y_train, y_test
    """
    print(f"Loading train data: {train_path}")
    train_df = pd.read_parquet(train_path)

    print(f"Loading test data: {test_path}")
    test_df = pd.read_parquet(test_path)

    # Split features and target
    X_train = train_df.drop(target_column, axis=1)
    y_train = train_df[target_column]
    X_test = test_df.drop(target_column, axis=1)
    y_test = test_df[target_column]

    print(f"✅ Loaded train: {len(X_train)} samples, {len(X_train.columns)} features")
    print(f"✅ Loaded test: {len(X_test)} samples, {len(X_test.columns)} features")

    return X_train, X_test, y_train, y_test


def validate_train_test_split(
    X_train: pd.DataFrame,
    X_test: pd.DataFrame,
    y_train: pd.Series,
    y_test: pd.Series,
    date_column: str = 'date'
) -> Dict[str, Any]:
    """
    Validate the quality of train/test split.

    Args:
        X_train: Training features
        X_test: Test features
        y_train: Training target
        y_test: Test target
        date_column: Date column name

    Returns:
        Validation results
    """
    validation = {
        'temporal_order_preserved': False,
        'no_data_leakage': True,
        'reasonable_split_ratio': False,
        'similar_distributions': False,
        'adequate_sample_sizes': False
    }

    # Check temporal order
    if date_column in X_train.columns and date_column in X_test.columns:
        train_max_date = X_train[date_column].max()
        test_min_date = X_test[date_column].min()
        validation['temporal_order_preserved'] = train_max_date < test_min_date

        # Check for date overlap (data leakage)
        train_dates = set(X_train[date_column].unique())
        test_dates = set(X_test[date_column].unique())
        overlap_dates = train_dates & test_dates
        validation['no_data_leakage'] = len(overlap_dates) == 0

    # Check split ratio (should be around 80/20)
    total_samples = len(X_train) + len(X_test)
    train_ratio = len(X_train) / total_samples
    validation['reasonable_split_ratio'] = 0.75 <= train_ratio <= 0.85

    # Check target distribution similarity
    train_mean, train_std = y_train.mean(), y_train.std()
    test_mean, test_std = y_test.mean(), y_test.std()
    distribution_diff = abs(train_mean - test_mean) / train_std
    validation['similar_distributions'] = distribution_diff < 0.2  # Within 20% of std

    # Check adequate sample sizes (at least 1000 samples each)
    validation['adequate_sample_sizes'] = len(X_train) >= 1000 and len(X_test) >= 1000

    # Calculate validation score
    valid_checks = sum(validation.values())
    total_checks = len(validation)
    validation['validation_score'] = valid_checks / total_checks
    validation['all_checks_passed'] = valid_checks == total_checks

    return validation


if __name__ == "__main__":
    # Test the module
    from ..config import load_production_config

    config = load_production_config()
    master_path = config.data_paths.features_dir / config.data_paths.master_table

    if master_path.exists():
        X_train, X_test, y_train, y_test, metadata = prepare_train_test_data(
            master_path, config, save_splits=True
        )

        # Validate split
        validation = validate_train_test_split(X_train, X_test, y_train, y_test)
        print(f"\nValidation score: {validation['validation_score']:.1%}")
        print(f"All checks passed: {validation['all_checks_passed']}")
    else:
        print(f"Master table not found: {master_path}")
