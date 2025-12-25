"""
Data Ingestion Pipeline Component
=================================

Handles data loading, validation, and preprocessing for FMCG forecasting.
Optimized for large datasets with memory-efficient processing.
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, Any, Optional
import logging
from datetime import datetime

from ..core.config import FMCGConfig


logger = logging.getLogger(__name__)


class DataIngestionPipeline:
    """
    Production-ready data ingestion pipeline.

    Features:
    - Memory-efficient data loading
    - Automatic data validation
    - Type optimization
    - Duplicate handling
    """

    def __init__(self, config: FMCGConfig):
        self.config = config
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")

    def execute(self) -> Dict[str, Any]:
        """
        Execute data ingestion pipeline.

        Returns:
            Dictionary with ingestion results and metadata
        """
        self.logger.info(" Starting data ingestion pipeline")

        start_time = datetime.now()
        results = {
            'success': False,
            'rows_processed': 0,
            'columns_loaded': 0,
            'data_file': None,
            'execution_time': 0.0,
            'quality_checks': {}
        }

        try:
            # Load raw data
            df = self._load_raw_data()

            # Validate data
            validation_results = self._validate_data(df)
            results['quality_checks'].update(validation_results)

            # Optimize data types
            df = self._optimize_data_types(df)

            # Save processed data
            output_file = self._save_processed_data(df)
            results['data_file'] = str(output_file)

            results['rows_processed'] = len(df)
            results['columns_loaded'] = len(df.columns)
            results['success'] = True

            execution_time = (datetime.now() - start_time).total_seconds()
            results['execution_time'] = execution_time

            self.logger.info(" Data ingestion completed successfully")
            self.logger.info(f"   Processed {results['rows_processed']:,} rows × {results['columns_loaded']} columns")
            self.logger.info(".2f")
        except Exception as e:
            self.logger.error(f" Data ingestion failed: {e}")
            results['error'] = str(e)
            raise

        return results

    def _load_raw_data(self) -> pd.DataFrame:
        """Load raw data with memory optimization."""
        self.logger.info(" Loading raw data")

        file_path = Path(self.config.data_paths.raw_parquet_file)

        if not file_path.exists():
            raise FileNotFoundError(f"Raw data file not found: {file_path}")

        # Load with memory optimization
        df = pd.read_parquet(file_path)

        self.logger.info(f" Loaded {len(df):,} rows × {len(df.columns)} columns")
        self.logger.info(".1f")
        return df

    def _validate_data(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Validate data quality and structure."""
        self.logger.info(" Validating data quality")

        validation_results = {}

        # Check for required columns
        required_cols = ['date', 'store_id', 'sku_id', 'units_sold']
        missing_cols = [col for col in required_cols if col not in df.columns]
        if missing_cols:
            raise ValueError(f"Missing required columns: {missing_cols}")

        validation_results['required_columns'] = len(missing_cols) == 0

        # Check data types
        expected_types = {
            'date': ['datetime64[ns]', 'object'],
            'store_id': ['object', 'string'],
            'sku_id': ['object', 'string'],
            'units_sold': ['int64', 'float64', 'int32', 'float32']
        }

        type_validation = {}
        for col, expected in expected_types.items():
            actual_type = str(df[col].dtype)
            type_validation[col] = actual_type in expected

        validation_results['data_types'] = type_validation

        # Check for missing values
        missing_pct = (df.isnull().sum() / len(df) * 100).round(2)
        validation_results['missing_values_pct'] = missing_pct.to_dict()

        # Check for duplicates
        duplicate_rows = df.duplicated().sum()
        validation_results['duplicate_rows'] = int(duplicate_rows)

        # Summary
        total_issues = sum(1 for v in type_validation.values() if not v)
        total_issues += sum(1 for pct in missing_pct.values if pct > 5)

        validation_results['overall_quality'] = 'good' if total_issues == 0 else 'needs_attention'

        self.logger.info(f" Validation completed - Quality: {validation_results['overall_quality']}")

        return validation_results

    def _optimize_data_types(self, df: pd.DataFrame) -> pd.DataFrame:
        """Optimize data types for memory efficiency."""
        self.logger.info(" Optimizing data types for memory efficiency")

        original_memory = df.memory_usage(deep=True).sum() / 1024 / 1024  # MB

        # Copy to avoid modifying original
        df_opt = df.copy()

        # Convert date column
        if 'date' in df_opt.columns:
            df_opt['date'] = pd.to_datetime(df_opt['date'])

        # Optimize numeric columns
        for col in df_opt.select_dtypes(include=['int64', 'float64']).columns:
            if df_opt[col].dtype == 'int64':
                # Check if can be int32
                if df_opt[col].min() >= -2147483648 and df_opt[col].max() <= 2147483647:
                    df_opt[col] = df_opt[col].astype('int32')
            elif df_opt[col].dtype == 'float64':
                # Check if can be float32
                if df_opt[col].min() >= -3.4028235e+38 and df_opt[col].max() <= 3.4028235e+38:
                    df_opt[col] = df_opt[col].astype('float32')

        # Convert categorical columns
        categorical_cols = ['store_id', 'sku_id']
        for col in categorical_cols:
            if col in df_opt.columns:
                df_opt[col] = df_opt[col].astype('category')

        optimized_memory = df_opt.memory_usage(deep=True).sum() / 1024 / 1024  # MB
        savings = original_memory - optimized_memory
        savings_pct = (savings / original_memory * 100) if original_memory > 0 else 0

        self.logger.info(".1f")
        self.logger.info(".1f")
        return df_opt

    def _save_processed_data(self, df: pd.DataFrame) -> Path:
        """Save processed data to disk."""
        self.logger.info(" Saving processed data")

        output_dir = Path(self.config.data_paths.processed_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        output_file = output_dir / self.config.data_paths.transactions_file

        # Save as parquet with compression
        df.to_parquet(output_file, compression='snappy', index=False)

        self.logger.info(f" Data saved to: {output_file}")
        return output_file