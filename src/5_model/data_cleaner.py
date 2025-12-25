"""
Data Cleaning Module for Datastorm 2025

Handles data quality issues before model training:
- Infinite value replacement
- Constant feature removal
- Missing value imputation

Time Complexity: O(N) for most operations
Space Complexity: O(N) for data storage
"""

from pathlib import Path
from typing import Dict, List, Any, Tuple, Optional
import pandas as pd
import numpy as np
from dataclasses import dataclass
from datetime import datetime

# Logger will be injected
from ..utils.memory_optimizer import MemoryOptimizer


@dataclass
class DataCleaningReport:
    """Report structure for data cleaning operations."""
    original_shape: Tuple[int, int]
    final_shape: Tuple[int, int]
    infinite_values_fixed: Dict[str, int]
    constant_features_removed: List[str]
    missing_values_imputed: Dict[str, Dict[str, Any]]
    memory_usage_mb: float
    processing_time_seconds: float
    timestamp: datetime


class DataCleaner:
    """
    Data cleaning pipeline for model training preparation.

    Handles common data quality issues that can affect model performance:
    - Infinite values (replaced with NaN then imputed)
    - Constant features (zero variance, removed)
    - Missing values (median for numerical, mode for categorical)

    Time Complexity: O(N) for cleaning operations
    Space Complexity: O(N) for data storage
    """

    def __init__(self, logger = None):
        self.logger = logger or PipelineLogger("DataCleaner")
        self.memory_optimizer = MemoryOptimizer()

    def clean_data_for_training(
        self,
        input_path: Path,
        output_path: Path,
        report_path: Path
    ) -> pd.DataFrame:
        """
        Clean data for model training and save results.

        Args:
            input_path: Path to input parquet file
            output_path: Path to save cleaned data
            report_path: Path to save cleaning report

        Returns:
            Cleaned DataFrame ready for training

        Time Complexity: O(N) for data operations
        Space Complexity: O(N) for data storage
        """
        start_time = datetime.now()
        self.logger.info(f"Starting data cleaning from {input_path}")

        # Load data
        self.logger.info("Loading master table...")
        df = pd.read_parquet(input_path)
        original_shape = df.shape
        self.logger.info(f"Loaded data: {original_shape[0]:,} rows × {original_shape[1]} columns")

        # Check memory usage
        memory_mb = df.memory_usage(deep=True).sum() / (1024 * 1024)
        self.logger.info(f"Memory usage: {memory_mb:.1f} MB")

        # Step 1: Fix infinite values
        df, infinite_report = self._fix_infinite_values(df)

        # Step 2: Remove constant features
        df, constant_features = self._remove_constant_features(df)

        # Step 3: Impute missing values
        df, imputation_report = self._impute_missing_values(df)

        # Validate final data
        self._validate_cleaned_data(df)

        # Save cleaned data
        output_path.parent.mkdir(parents=True, exist_ok=True)
        df.to_parquet(output_path, index=False)
        self.logger.info(f"Cleaned data saved to {output_path}")

        # Create and save report
        report = DataCleaningReport(
            original_shape=original_shape,
            final_shape=df.shape,
            infinite_values_fixed=infinite_report,
            constant_features_removed=constant_features,
            missing_values_imputed=imputation_report,
            memory_usage_mb=memory_mb,
            processing_time_seconds=(datetime.now() - start_time).total_seconds(),
            timestamp=datetime.now()
        )

        self._save_cleaning_report(report, report_path)
        self.logger.info(f"Cleaning report saved to {report_path}")

        # Final summary
        self._print_cleaning_summary(report)

        return df

    def _fix_infinite_values(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, int]]:
        """
        Replace infinite values with NaN for imputation.

        Focuses on stock_change_rate column as identified in PROJECT_STATUS.md

        Args:
            df: Input DataFrame

        Returns:
            Tuple of (cleaned_df, infinite_report)
        """
        self.logger.info("Checking for infinite values...")

        infinite_report = {}
        df_clean = df.copy()

        # Check each numerical column for infinite values
        numerical_cols = df.select_dtypes(include=[np.number]).columns

        for col in numerical_cols:
            infinite_count = np.isinf(df[col]).sum()
            if infinite_count > 0:
                self.logger.warning(f"Found {infinite_count} infinite values in {col}")
                # Replace inf/-inf with NaN
                df_clean[col] = df_clean[col].replace([np.inf, -np.inf], np.nan)
                infinite_report[col] = infinite_count

        if not infinite_report:
            self.logger.info("No infinite values found")

        return df_clean, infinite_report

    def _remove_constant_features(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, List[str]]:
        """
        Remove features with zero variance (constant features).

        Args:
            df: Input DataFrame

        Returns:
            Tuple of (filtered_df, removed_features)
        """
        self.logger.info("Checking for constant features...")

        removed_features = []
        df_filtered = df.copy()

        # Get feature columns (exclude ID and target columns)
        exclude_cols = ['date', 'store_id', 'sku_id', 'units_sold']
        feature_cols = [col for col in df.columns if col not in exclude_cols]

        for col in feature_cols:
            # Check if column has zero variance
            if df[col].nunique() <= 1:
                self.logger.info(f"Removing constant feature: {col} (value: {df[col].iloc[0]})")
                df_filtered = df_filtered.drop(columns=[col])
                removed_features.append(col)

        self.logger.info(f"Removed {len(removed_features)} constant features")
        return df_filtered, removed_features

    def _impute_missing_values(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Dict[str, Any]]]:
        """
        Impute missing values using median for numerical, mode for categorical.

        Args:
            df: Input DataFrame

        Returns:
            Tuple of (imputed_df, imputation_report)
        """
        self.logger.info("Imputing missing values...")

        imputation_report = {}
        df_imputed = df.copy()

        # Get feature columns (exclude ID columns)
        exclude_cols = ['date', 'store_id', 'sku_id']
        feature_cols = [col for col in df.columns if col not in exclude_cols]

        total_missing_before = df[feature_cols].isnull().sum().sum()
        self.logger.info(f"Total missing values before imputation: {total_missing_before}")

        for col in feature_cols:
            missing_count = df[col].isnull().sum()
            if missing_count > 0:
                if pd.api.types.is_numeric_dtype(df[col]):
                    # Numerical: use median
                    median_val = df[col].median()
                    df_imputed[col] = df_imputed[col].fillna(median_val)
                    imputation_report[col] = {
                        'method': 'median',
                        'value': median_val,
                        'missing_count': missing_count
                    }
                    self.logger.info(f"Imputed {missing_count} missing values in {col} with median: {median_val}")
                else:
                    # Categorical: use mode
                    mode_val = df[col].mode().iloc[0] if not df[col].mode().empty else 'unknown'
                    df_imputed[col] = df_imputed[col].fillna(mode_val)
                    imputation_report[col] = {
                        'method': 'mode',
                        'value': mode_val,
                        'missing_count': missing_count
                    }
                    self.logger.info(f"Imputed {missing_count} missing values in {col} with mode: {mode_val}")

        total_missing_after = df_imputed[feature_cols].isnull().sum().sum()
        self.logger.info(f"Total missing values after imputation: {total_missing_after}")

        if total_missing_after > 0:
            self.logger.warning(f"Still have {total_missing_after} missing values after imputation")

        return df_imputed, imputation_report

    def _validate_cleaned_data(self, df: pd.DataFrame) -> None:
        """
        Validate that cleaned data meets quality requirements.

        Args:
            df: Cleaned DataFrame to validate
        """
        self.logger.info("Validating cleaned data...")

        # Check for remaining infinite values
        numerical_cols = df.select_dtypes(include=[np.number]).columns
        infinite_counts = {col: np.isinf(df[col]).sum() for col in numerical_cols}
        total_infinite = sum(infinite_counts.values())
        if total_infinite > 0:
            raise ValueError(f"Still have {total_infinite} infinite values after cleaning")

        # Check for remaining missing values
        missing_counts = df.isnull().sum()
        total_missing = missing_counts.sum()
        if total_missing > 0:
            self.logger.warning(f"Still have {total_missing} missing values after cleaning")

        # Check for constant features
        exclude_cols = ['date', 'store_id', 'sku_id', 'units_sold']
        feature_cols = [col for col in df.columns if col not in exclude_cols]
        constant_features = [col for col in feature_cols if df[col].nunique() <= 1]
        if constant_features:
            raise ValueError(f"Still have constant features after cleaning: {constant_features}")

        # Check target column exists
        if 'units_sold' not in df.columns:
            raise ValueError("Target column 'units_sold' not found")

        self.logger.info("Data validation passed")

    def _save_cleaning_report(self, report: DataCleaningReport, report_path: Path) -> None:
        """
        Save cleaning report as JSON.

        Args:
            report: DataCleaningReport to save
            report_path: Path to save report
        """
        import json

        report_dict = {
            'timestamp': report.timestamp.isoformat(),
            'original_shape': report.original_shape,
            'final_shape': report.final_shape,
            'rows_removed': report.original_shape[0] - report.final_shape[0],
            'columns_removed': report.original_shape[1] - report.final_shape[1],
            'infinite_values_fixed': report.infinite_values_fixed,
            'constant_features_removed': report.constant_features_removed,
            'missing_values_imputed': report.missing_values_imputed,
            'memory_usage_mb': report.memory_usage_mb,
            'processing_time_seconds': report.processing_time_seconds
        }

        report_path.parent.mkdir(parents=True, exist_ok=True)
        with open(report_path, 'w') as f:
            json.dump(report_dict, f, indent=2, default=str)

    def _print_cleaning_summary(self, report: DataCleaningReport) -> None:
        """
        Print comprehensive cleaning summary.

        Args:
            report: DataCleaningReport to summarize
        """
        self.logger.info("=" * 80)
        self.logger.info("DATA CLEANING SUMMARY")
        self.logger.info("=" * 80)

        self.logger.info(f"Original Shape: {report.original_shape[0]:,} rows × {report.original_shape[1]} columns")
        self.logger.info(f"Final Shape: {report.final_shape[0]:,} rows × {report.final_shape[1]} columns")
        self.logger.info(f"Rows Removed: {report.original_shape[0] - report.final_shape[0]:,}")
        self.logger.info(f"Columns Removed: {report.original_shape[1] - report.final_shape[1]}")
        self.logger.info(f"Processing Time: {report.processing_time_seconds:.1f} seconds")
        self.logger.info(f"Memory Usage: {report.memory_usage_mb:.1f} MB")

        if report.infinite_values_fixed:
            self.logger.info(f"\nInfinite Values Fixed:")
            for col, count in report.infinite_values_fixed.items():
                self.logger.info(f"  {col}: {count} values")

        if report.constant_features_removed:
            self.logger.info(f"\nConstant Features Removed ({len(report.constant_features_removed)}):")
            for feature in report.constant_features_removed:
                self.logger.info(f"  {feature}")

        if report.missing_values_imputed:
            total_imputed = sum(info['missing_count'] for info in report.missing_values_imputed.values())
            self.logger.info(f"\nMissing Values Imputed: {total_imputed}")
            for col, info in report.missing_values_imputed.items():
                self.logger.info(f"  {col}: {info['missing_count']} values ({info['method']}: {info['value']})")

        self.logger.info("=" * 80)