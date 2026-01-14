"""
Robust correlation analysis with proper data cleaning.

Handles NaN values, infinite values, zero-variance features,
and ensures valid correlation matrices for feature selection.
"""

import warnings
from typing import Any, Dict, List

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")


class CorrelationAnalyzer:
    """
    Robust correlation analysis that handles data quality issues.

    Ensures correlation matrices are valid for statistical analysis and feature selection.
    """

    def __init__(self, logger=None):
        """
        Initialize correlation analyzer.

        Args:
            logger: Optional logger instance for logging operations
        """
        self.logger = logger
        self.last_correlation_matrix = None
        self.preprocessing_stats = {}

    def calculate_robust_correlation(
        self,
        df: pd.DataFrame,
        method: str = "pearson",
        handle_missing: bool = True,
        handle_infinite: bool = True,
        remove_zero_variance: bool = True,
    ) -> pd.DataFrame:
        """
        Calculate correlation matrix with robust data cleaning.

        Args:
            df: DataFrame with features to correlate
            method: Correlation method ('pearson', 'spearman', 'kendall')
            handle_missing: Whether to handle missing values
            handle_infinite: Whether to handle infinite values
            remove_zero_variance: Whether to remove zero-variance features

        Returns:
            Clean correlation matrix
        """
        if self.logger:
            self.logger.info("\n ROBUST CORRELATION ANALYSIS")
            self.logger.info("=" * 80)
        else:
            print("\n ROBUST CORRELATION ANALYSIS")
            print("=" * 80)

        # Reset preprocessing stats
        self.preprocessing_stats = {
            "original_shape": df.shape,
            "infinite_values_replaced": 0,
            "nan_values_imputed": 0,
            "zero_variance_features_removed": 0,
            "high_nan_features_removed": 0,
        }

        # 1. Select only numeric columns
        numeric_df = df.select_dtypes(include=[np.number]).copy()
        if self.logger:
            self.logger.info(f"Numeric features: {numeric_df.shape}")
        else:
            print(f"Numeric features: {numeric_df.shape}")

        # 2. Handle infinite values
        if handle_infinite:
            inf_mask = np.isinf(numeric_df)
            inf_count = inf_mask.sum().sum()
            if inf_count > 0:
                if self.logger:
                    self.logger.warning(f"  Replacing {inf_count} infinite values")
                else:
                    print(f"  Replacing {inf_count} infinite values")

                numeric_df = numeric_df.replace([np.inf, -np.inf], np.nan)
                self.preprocessing_stats["infinite_values_replaced"] = inf_count

        # 3. Remove columns with too many NaN (>10%)
        if handle_missing:
            nan_threshold = 0.1
            nan_pct = numeric_df.isna().sum() / len(numeric_df)
            high_nan_cols = nan_pct[nan_pct > nan_threshold].index.tolist()

            if high_nan_cols:
                if self.logger:
                    self.logger.warning(
                        f"  Dropping {len(high_nan_cols)} columns with >{nan_threshold * 100}% NaN"
                    )
                    self.logger.warning(f"   Columns: {high_nan_cols}")
                else:
                    print(
                        f"  Dropping {len(high_nan_cols)} columns with >{nan_threshold * 100}% NaN"
                    )
                    print(f"   Columns: {high_nan_cols}")

                numeric_df = numeric_df.drop(columns=high_nan_cols)
                self.preprocessing_stats["high_nan_features_removed"] = len(
                    high_nan_cols
                )

        # 4. Impute remaining NaN with median
        if handle_missing:
            remaining_nan = numeric_df.isna().sum().sum()
            if remaining_nan > 0:
                if self.logger:
                    self.logger.warning(
                        f"  Imputing {remaining_nan} remaining NaN values"
                    )
                else:
                    print(f"  Imputing {remaining_nan} remaining NaN values")

                numeric_df = numeric_df.fillna(numeric_df.median())
                self.preprocessing_stats["nan_values_imputed"] = remaining_nan

        # 5. Remove zero-variance columns
        if remove_zero_variance:
            variances = numeric_df.var()
            zero_var_cols = variances[variances == 0].index.tolist()

            if zero_var_cols:
                if self.logger:
                    self.logger.warning(
                        f"  Removing {len(zero_var_cols)} zero-variance columns"
                    )
                    self.logger.warning(f"   Columns: {zero_var_cols}")
                else:
                    print(f"  Removing {len(zero_var_cols)} zero-variance columns")
                    print(f"   Columns: {zero_var_cols}")

                numeric_df = numeric_df.drop(columns=zero_var_cols)
                self.preprocessing_stats["zero_variance_features_removed"] = len(
                    zero_var_cols
                )

        # Update preprocessing stats
        self.preprocessing_stats["final_shape"] = numeric_df.shape

        # 6. Calculate correlation
        if self.logger:
            self.logger.info(
                f"\n Calculating {method} correlation for {numeric_df.shape} features..."
            )
        else:
            print(
                f"\n Calculating {method} correlation for {numeric_df.shape} features..."
            )

        try:
            corr_matrix = numeric_df.corr(method=method)
            self.last_correlation_matrix = corr_matrix
        except Exception as e:
            if self.logger:
                self.logger.error(f" Error calculating correlation: {e}")
            else:
                print(f" Error calculating correlation: {e}")

            # Return identity matrix as fallback
            corr_matrix = pd.DataFrame(
                np.eye(len(numeric_df.columns)),
                index=numeric_df.columns,
                columns=numeric_df.columns,
            )

        # 7. Validate correlation matrix
        validation_results = self._validate_correlation_matrix(corr_matrix)

        if validation_results["is_valid"]:
            if self.logger:
                self.logger.info("\n Correlation matrix is VALID")
            else:
                print("\n Correlation matrix is VALID")
        else:
            if self.logger:
                self.logger.warning(
                    "\n Correlation matrix has issues - check data quality"
                )
                for issue in validation_results["issues"]:
                    self.logger.warning(f"   - {issue}")
            else:
                print("\n Correlation matrix has issues - check data quality")
                for issue in validation_results["issues"]:
                    print(f"   - {issue}")

        return corr_matrix

    def _validate_correlation_matrix(self, corr_matrix: pd.DataFrame) -> Dict[str, Any]:
        """
        Validate correlation matrix properties.

        Args:
            corr_matrix: Correlation matrix to validate

        Returns:
            Validation results dictionary
        """
        validation_results = {"is_valid": True, "issues": []}

        # Check for NaN
        nan_count = corr_matrix.isna().sum().sum()
        if nan_count > 0:
            validation_results["issues"].append(f"Contains {nan_count} NaN values")
            validation_results["is_valid"] = False

        # Check symmetry
        is_symmetric = np.allclose(corr_matrix.values, corr_matrix.values.T, rtol=1e-10)
        if not is_symmetric:
            validation_results["issues"].append("Matrix is not symmetric")
            validation_results["is_valid"] = False

        # Check diagonal
        diagonal_values = np.diag(corr_matrix.values)
        diagonal_correct = np.allclose(diagonal_values, 1.0, rtol=1e-10)
        if not diagonal_correct:
            validation_results["issues"].append(
                f"Diagonal values incorrect: {diagonal_values}"
            )
            validation_results["is_valid"] = False

        # Check range
        values_in_range = ((corr_matrix >= -1) & (corr_matrix <= 1)).all().all()
        if not values_in_range:
            validation_results["issues"].append("Values outside [-1, 1] range")
            validation_results["is_valid"] = False

        return validation_results

    def get_highly_correlated_pairs(
        self, corr_matrix: pd.DataFrame, threshold: float = 0.85
    ) -> List[Dict[str, Any]]:
        """
        Find highly correlated feature pairs.

        Args:
            corr_matrix: Correlation matrix
            threshold: Correlation threshold for "highly correlated"

        Returns:
            List of dictionaries with correlated pairs
        """
        correlated_pairs = []

        # Get upper triangle (avoid duplicates)
        corr_values = corr_matrix.where(
            np.triu(np.ones_like(corr_matrix), k=1).astype(bool)
        )

        # Find correlations above threshold
        high_corr_mask = np.abs(corr_values) > threshold
        high_corr_pairs = corr_values[high_corr_mask].stack()

        for (feature1, feature2), corr_value in high_corr_pairs.items():
            correlated_pairs.append(
                {
                    "feature1": feature1,
                    "feature2": feature2,
                    "correlation": float(corr_value),
                    "abs_correlation": float(abs(corr_value)),
                }
            )

        # Sort by absolute correlation (highest first)
        correlated_pairs.sort(key=lambda x: x["abs_correlation"], reverse=True)

        return correlated_pairs

    def get_preprocessing_stats(self) -> Dict[str, Any]:
        """
        Get preprocessing statistics from last correlation calculation.

        Returns:
            Dictionary with preprocessing statistics
        """
        return self.preprocessing_stats.copy()

    def get_correlation_summary(self, corr_matrix: pd.DataFrame) -> Dict[str, Any]:
        """
        Get summary statistics of correlation matrix.

        Args:
            corr_matrix: Correlation matrix

        Returns:
            Summary statistics dictionary
        """
        summary = {
            "shape": corr_matrix.shape,
            "nan_count": int(corr_matrix.isna().sum().sum()),
            "mean_correlation": float(
                corr_matrix.values[np.triu_indices_from(corr_matrix.values, k=1)].mean()
            ),
            "median_correlation": float(
                np.median(
                    corr_matrix.values[np.triu_indices_from(corr_matrix.values, k=1)]
                )
            ),
            "max_correlation": float(
                corr_matrix.values[np.triu_indices_from(corr_matrix.values, k=1)].max()
            ),
            "min_correlation": float(
                corr_matrix.values[np.triu_indices_from(corr_matrix.values, k=1)].min()
            ),
            "highly_correlated_pairs": len(
                self.get_highly_correlated_pairs(corr_matrix, 0.85)
            ),
        }

        return summary
