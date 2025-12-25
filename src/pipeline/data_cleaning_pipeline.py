"""
Data Cleaning Pipeline Component
==============================

Handles data cleaning, normalization, and outlier treatment for FMCG forecasting.
Production-ready pipeline following enterprise quality standards.
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, Any, Optional, Tuple
import logging
from datetime import datetime

from ..core.config import FMCGConfig


logger = logging.getLogger(__name__)


class DataCleaningPipeline:
    """
    Production-ready data cleaning pipeline.

    Features:
    - Comprehensive data cleaning and validation
    - Automatic outlier detection and treatment
    - Data normalization and standardization
    - Quality assurance and reporting
    - Memory-efficient processing
    """

    def __init__(self, config: FMCGConfig):
        self.config = config
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")

    def execute(self, input_path: Optional[str] = None) -> Dict[str, Any]:
        """
        Execute data cleaning pipeline.

        Args:
            input_path: Optional path to input data file

        Returns:
            Dictionary with cleaning results and metadata
        """
        self.logger.info("🚀 Starting data cleaning pipeline")

        start_time = datetime.now()
        results = {
            'success': False,
            'input_rows': 0,
            'output_rows': 0,
            'columns_processed': 0,
            'quality_score': 0.0,
            'cleaning_operations': [],
            'warnings': [],
            'errors': [],
            'execution_time_seconds': 0.0
        }

        try:
            # Determine input path
            if input_path is None:
                input_path = self.config.data_paths.processed_dir / "cleaned_data.parquet"
            else:
                input_path = Path(input_path)

            if not input_path.exists():
                raise FileNotFoundError(f"Input data file not found: {input_path}")

            # Step 1: Load data
            self.logger.info(f"📂 Loading data from: {input_path}")
            df = self._load_data(input_path)
            results['input_rows'] = len(df)
            results['columns_processed'] = len(df.columns)

            # Step 2: Initial profiling
            self.logger.info("📊 Performing initial data profiling")
            profile_results = self._profile_data(df)
            results['cleaning_operations'].append('data_profiling')

            # Step 3: Data type cleaning
            self.logger.info("🧹 Cleaning data types and formats")
            df = self._clean_data_types(df)
            results['cleaning_operations'].append('data_type_cleaning')

            # Step 4: Handle missing values
            self.logger.info("🔧 Handling missing values")
            df = self._handle_missing_values(df)
            results['cleaning_operations'].append('missing_value_handling')

            # Step 5: Outlier detection and treatment
            self.logger.info("🎯 Detecting and treating outliers")
            df, outlier_stats = self._handle_outliers(df)
            results['cleaning_operations'].append('outlier_treatment')
            results.update(outlier_stats)

            # Step 6: Data normalization
            self.logger.info("📏 Normalizing data distributions")
            df = self._normalize_data(df)
            results['cleaning_operations'].append('data_normalization')

            # Step 7: Final validation
            self.logger.info("✅ Performing final data validation")
            validation_results = self._validate_cleaned_data(df)
            results.update(validation_results)

            # Step 8: Save cleaned data
            output_path = self.config.data_paths.processed_dir / "final_cleaned_data.parquet"
            self._save_cleaned_data(df, output_path)
            results['output_path'] = str(output_path)

            results['output_rows'] = len(df)
            results['success'] = True

            self.logger.info("✅ Data cleaning pipeline completed successfully")
            self.logger.info(f"   Input: {results['input_rows']:,} rows")
            self.logger.info(f"   Output: {results['output_rows']:,} rows")
            self.logger.info(f"   Quality Score: {results['quality_score']:.1%}")

        except Exception as e:
            self.logger.error(f"❌ Data cleaning pipeline failed: {e}")
            results['errors'].append(str(e))
            results['success'] = False

        finally:
            execution_time = (datetime.now() - start_time).total_seconds()
            results['execution_time_seconds'] = execution_time
            self.logger.info(".2f")
        return results

    def _load_data(self, input_path: Path) -> pd.DataFrame:
        """Load data with memory optimization."""
        if input_path.suffix == '.parquet':
            df = pd.read_parquet(input_path)
        elif input_path.suffix == '.csv':
            df = pd.read_csv(input_path)
        else:
            raise ValueError(f"Unsupported file format: {input_path.suffix}")

        self.logger.info(f"   Loaded {len(df):,} rows × {len(df.columns)} columns")
        return df

    def _profile_data(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Profile data to understand quality issues."""
        profile = {
            'total_rows': len(df),
            'total_columns': len(df.columns),
            'missing_values': df.isnull().sum().sum(),
            'duplicate_rows': df.duplicated().sum(),
            'data_types': df.dtypes.value_counts().to_dict()
        }

        # Check for problematic columns
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        if len(numeric_cols) > 0:
            profile['numeric_stats'] = {
                'zero_variance_cols': (df[numeric_cols].var() == 0).sum(),
                'infinite_values': np.isinf(df[numeric_cols]).sum().sum()
            }

        self.logger.info(f"   Profile: {profile['missing_values']} missing, {profile['duplicate_rows']} duplicates")
        return profile

    def _clean_data_types(self, df: pd.DataFrame) -> pd.DataFrame:
        """Clean and standardize data types."""
        # Convert date columns
        date_cols = [col for col in df.columns if 'date' in col.lower()]
        for col in date_cols:
            if df[col].dtype == 'object':
                try:
                    df[col] = pd.to_datetime(df[col], errors='coerce')
                    self.logger.info(f"   Converted {col} to datetime")
                except Exception as e:
                    self.logger.warning(f"   Could not convert {col} to datetime: {e}")

        # Clean numeric columns
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        for col in numeric_cols:
            # Remove infinite values
            inf_count = np.isinf(df[col]).sum()
            if inf_count > 0:
                df[col] = df[col].replace([np.inf, -np.inf], np.nan)
                self.logger.info(f"   Replaced {inf_count} infinite values in {col}")

        return df

    def _handle_missing_values(self, df: pd.DataFrame) -> pd.DataFrame:
        """Handle missing values using appropriate strategies."""
        missing_stats = df.isnull().sum()

        for col, missing_count in missing_stats.items():
            if missing_count == 0:
                continue

            missing_pct = missing_count / len(df)

            if missing_pct > 0.5:
                # Drop columns with >50% missing
                df = df.drop(columns=[col])
                self.logger.info(f"   Dropped column {col} ({missing_pct:.1%} missing)")
            elif df[col].dtype in ['int64', 'float64']:
                # Numeric: fill with median
                median_val = df[col].median()
                df[col] = df[col].fillna(median_val)
                self.logger.info(f"   Filled {missing_count} missing values in {col} with median: {median_val}")
            else:
                # Categorical: fill with mode
                mode_val = df[col].mode().iloc[0] if not df[col].mode().empty else 'Unknown'
                df[col] = df[col].fillna(mode_val)
                self.logger.info(f"   Filled {missing_count} missing values in {col} with mode: {mode_val}")

        return df

    def _handle_outliers(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        """Detect and treat outliers."""
        outlier_stats = {
            'outliers_detected': 0,
            'outliers_treated': 0,
            'columns_processed': 0
        }

        numeric_cols = df.select_dtypes(include=[np.number]).columns

        for col in numeric_cols:
            # Simple IQR-based outlier detection
            Q1 = df[col].quantile(0.25)
            Q3 = df[col].quantile(0.75)
            IQR = Q3 - Q1

            lower_bound = Q1 - 1.5 * IQR
            upper_bound = Q3 + 1.5 * IQR

            outliers = ((df[col] < lower_bound) | (df[col] > upper_bound))
            outlier_count = outliers.sum()

            if outlier_count > 0:
                outlier_stats['outliers_detected'] += outlier_count
                outlier_stats['columns_processed'] += 1

                # Cap outliers at bounds
                df[col] = np.clip(df[col], lower_bound, upper_bound)
                outlier_stats['outliers_treated'] += outlier_count

                self.logger.info(f"   Capped {outlier_count} outliers in {col}")

        return df, outlier_stats

    def _normalize_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Normalize data distributions."""
        numeric_cols = df.select_dtypes(include=[np.number]).columns

        for col in numeric_cols:
            # Check for highly skewed distributions
            if len(df[col]) > 100:  # Only for sufficient data
                skewness = df[col].skew()
                if abs(skewness) > 1.0:  # Highly skewed
                    # Apply log transformation for positive values
                    if (df[col] > 0).all():
                        df[col] = np.log1p(df[col])
                        self.logger.info(f"   Log-transformed skewed column {col} (skewness: {skewness:.2f})")
                    else:
                        # For mixed sign data, use robust scaling
                        median_val = df[col].median()
                        mad_val = (df[col] - median_val).abs().median()
                        if mad_val > 0:
                            df[col] = (df[col] - median_val) / mad_val
                            self.logger.info(f"   Robust-scaled column {col} (skewness: {skewness:.2f})")

        return df

    def _validate_cleaned_data(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Validate cleaned data quality."""
        validation = {
            'quality_score': 0.0,
            'validation_checks': []
        }

        checks_passed = 0
        total_checks = 0

        # Check 1: No missing values
        total_checks += 1
        missing_total = df.isnull().sum().sum()
        if missing_total == 0:
            checks_passed += 1
            validation['validation_checks'].append('no_missing_values')
        else:
            validation['validation_checks'].append(f'missing_values: {missing_total}')

        # Check 2: No infinite values in numeric columns
        total_checks += 1
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        if len(numeric_cols) > 0:
            inf_total = np.isinf(df[numeric_cols]).sum().sum()
            if inf_total == 0:
                checks_passed += 1
                validation['validation_checks'].append('no_infinite_values')
            else:
                validation['validation_checks'].append(f'infinite_values: {inf_total}')

        # Check 3: Reasonable data ranges
        total_checks += 1
        range_issues = 0
        for col in numeric_cols:
            if df[col].max() - df[col].min() == 0:
                range_issues += 1

        if range_issues == 0:
            checks_passed += 1
            validation['validation_checks'].append('reasonable_ranges')
        else:
            validation['validation_checks'].append(f'constant_columns: {range_issues}')

        # Calculate quality score
        validation['quality_score'] = checks_passed / total_checks if total_checks > 0 else 0.0

        self.logger.info(".1%")
        return validation

    def _save_cleaned_data(self, df: pd.DataFrame, output_path: Path) -> None:
        """Save cleaned data to parquet format."""
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Optimize data types before saving
        df_optimized = df.copy()

        # Downcast numeric types
        for col in df_optimized.select_dtypes(include=['int64']).columns:
            df_optimized[col] = pd.to_numeric(df_optimized[col], downcast='integer')

        for col in df_optimized.select_dtypes(include=['float64']).columns:
            df_optimized[col] = pd.to_numeric(df_optimized[col], downcast='float')

        # Convert categorical columns
        for col in df_optimized.select_dtypes(include=['object']).columns:
            if df_optimized[col].nunique() / len(df_optimized) < 0.5:  # Less than 50% unique
                df_optimized[col] = df_optimized[col].astype('category')

        df_optimized.to_parquet(output_path, index=False)
        self.logger.info(f"   Saved cleaned data to: {output_path}")
        self.logger.info(f"   Final shape: {len(df_optimized):,} rows × {len(df_optimized.columns)} columns")