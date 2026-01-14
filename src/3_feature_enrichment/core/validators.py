"""Data validation utilities for feature engineering pipeline."""

from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd


class DataValidator:
    """Comprehensive data validation utilities."""

    @staticmethod
    def validate_dataframe(df: pd.DataFrame) -> Dict[str, Any]:
        """Validate dataframe integrity.

        Args:
            df: Input dataframe

        Returns:
            Validation report dictionary
        """
        return {
            "shape": df.shape,
            "memory_mb": float(df.memory_usage(deep=True).sum() / 1024**2),
            "duplicates": df.duplicated().sum(),
            "missing_values": df.isnull().sum().sum(),
            "dtypes": df.dtypes.to_dict(),
            "status": "valid",
        }

    @staticmethod
    def check_key_columns(
        df: pd.DataFrame, required_columns: List[str]
    ) -> Dict[str, Any]:
        """Check if required columns exist.

        Args:
            df: Input dataframe
            required_columns: List of required column names

        Returns:
            Validation result dictionary
        """
        missing = [col for col in required_columns if col not in df.columns]

        return {
            "status": "pass" if len(missing) == 0 else "fail",
            "required": required_columns,
            "missing": missing,
            "present": [col for col in required_columns if col in df.columns],
        }

    @staticmethod
    def check_data_quality(df: pd.DataFrame, threshold: float = 0.9) -> Dict[str, Any]:
        """Check overall data quality.

        Args:
            df: Input dataframe
            threshold: Minimum acceptable data quality (0-1)

        Returns:
            Data quality report
        """
        total_cells = df.shape[0] * df.shape[1]
        missing_cells = df.isnull().sum().sum()
        quality_score = (
            (total_cells - missing_cells) / total_cells if total_cells > 0 else 0
        )

        return {
            "total_cells": total_cells,
            "missing_cells": missing_cells,
            "quality_score": float(quality_score),
            "meets_threshold": quality_score >= threshold,
            "threshold": threshold,
        }

    @staticmethod
    def check_numeric_columns(df: pd.DataFrame, columns: List[str]) -> Dict[str, Any]:
        """Check if columns are numeric.

        Args:
            df: Input dataframe
            columns: Column names to check

        Returns:
            Validation result
        """
        violations = {}
        for col in columns:
            if col in df.columns:
                if not pd.api.types.is_numeric_dtype(df[col]):
                    violations[col] = str(df[col].dtype)

        return {
            "status": "pass" if len(violations) == 0 else "fail",
            "violations": violations,
            "columns_checked": columns,
        }

    @staticmethod
    def check_categorical_columns(
        df: pd.DataFrame, columns: List[str]
    ) -> Dict[str, Any]:
        """Check categorical columns.

        Args:
            df: Input dataframe
            columns: Column names to check

        Returns:
            Categorical column report
        """
        report = {}
        for col in columns:
            if col in df.columns:
                report[col] = {
                    "unique_values": df[col].nunique(),
                    "most_common": df[col].value_counts().head(3).to_dict(),
                    "null_count": df[col].isnull().sum(),
                }

        return {"status": "pass", "categorical_analysis": report}

    @staticmethod
    def check_column_ranges(
        df: pd.DataFrame, ranges: Dict[str, Tuple[float, float]]
    ) -> Dict[str, Any]:
        """Check if numeric columns are within expected ranges.

        Args:
            df: Input dataframe
            ranges: Dictionary of column: (min, max)

        Returns:
            Range validation report
        """
        violations = {}

        for col, (min_val, max_val) in ranges.items():
            if col in df.columns:
                out_of_range = ((df[col] < min_val) | (df[col] > max_val)).sum()

                if out_of_range > 0:
                    violations[col] = {
                        "expected_range": (min_val, max_val),
                        "actual_min": float(df[col].min()),
                        "actual_max": float(df[col].max()),
                        "out_of_range_count": int(out_of_range),
                    }

        return {
            "status": "pass" if len(violations) == 0 else "fail",
            "violations": violations,
        }

    @staticmethod
    def check_no_duplicates(
        df: pd.DataFrame, subset: List[str] = None
    ) -> Dict[str, Any]:
        """Check for duplicate rows.

        Args:
            df: Input dataframe
            subset: Columns to consider for duplicate detection

        Returns:
            Duplicate check report
        """
        if subset:
            dup_count = df.duplicated(subset=subset).sum()
        else:
            dup_count = df.duplicated().sum()

        return {
            "status": "pass" if dup_count == 0 else "warning",
            "duplicate_count": int(dup_count),
            "duplicate_percentage": float(
                (dup_count / len(df) * 100) if len(df) > 0 else 0
            ),
            "subset": subset,
        }

    @staticmethod
    def compare_dataframes(df1: pd.DataFrame, df2: pd.DataFrame) -> Dict[str, Any]:
        """Compare two dataframes.

        Args:
            df1: First dataframe
            df2: Second dataframe

        Returns:
            Comparison report
        """
        return {
            "df1_shape": df1.shape,
            "df2_shape": df2.shape,
            "rows_added": df2.shape[0] - df1.shape[0],
            "columns_added": df2.shape[1] - df1.shape[1],
            "new_columns": list(set(df2.columns) - set(df1.columns)),
            "removed_columns": list(set(df1.columns) - set(df2.columns)),
        }

    @staticmethod
    def generate_summary(df: pd.DataFrame, name: str = "") -> str:
        """Generate data summary string.

        Args:
            df: Input dataframe
            name: Optional dataframe name

        Returns:
            Summary string
        """
        lines = []
        if name:
            lines.append(f"\n{'=' * 60}")
            lines.append(f"Data Summary: {name}")
            lines.append(f"{'=' * 60}")

        lines.append(f"Shape: {df.shape[0]:,} rows × {df.shape[1]} columns")
        lines.append(f"Memory: {df.memory_usage(deep=True).sum() / 1024**2:.1f} MB")
        lines.append(f"Duplicates: {df.duplicated().sum():,}")
        lines.append(f"Missing values: {df.isnull().sum().sum():,}")
        lines.append("\nData types:")

        dtype_counts = df.dtypes.value_counts()
        for dtype, count in dtype_counts.items():
            lines.append(f"  {dtype}: {count}")

        lines.append(
            f"\nNumeric columns: {df.select_dtypes(include=[np.number]).shape[1]}"
        )
        lines.append(
            f"Categorical columns: {df.select_dtypes(include=['object', 'category']).shape[1]}"
        )

        return "\n".join(lines)


class FeatureValidator:
    """Feature validation utilities for feature engineering."""

    @staticmethod
    def validate_feature_creation(
        df: pd.DataFrame, created_features: List[str]
    ) -> Dict[str, Any]:
        """Validate newly created features.

        Args:
            df: DataFrame with new features
            created_features: List of newly created feature names

        Returns:
            Validation report
        """
        validation_results = {
            "total_features": len(created_features),
            "valid_features": 0,
            "invalid_features": 0,
            "issues": [],
            "summary": {},
        }

        for feature in created_features:
            if feature not in df.columns:
                validation_results["issues"].append(
                    f"Feature '{feature}' not found in dataframe"
                )
                validation_results["invalid_features"] += 1
                continue

            # Check for NaN values
            nan_count = df[feature].isnull().sum()
            nan_pct = nan_count / len(df) * 100

            # Check for constant values
            unique_values = df[feature].nunique()
            is_constant = unique_values == 1

            # Check for infinite values
            infinite_count = np.isinf(df[feature]).sum()

            feature_valid = True
            issues = []

            if nan_pct > 50:
                issues.append(f"High NaN percentage: {nan_pct:.1f}%")
                feature_valid = False

            if is_constant:
                issues.append("Constant feature (no variation)")
                feature_valid = False

            if infinite_count > 0:
                issues.append(f"Contains {infinite_count} infinite values")
                feature_valid = False

            if feature_valid:
                validation_results["valid_features"] += 1
            else:
                validation_results["invalid_features"] += 1
                validation_results["issues"].extend(
                    [f"{feature}: {issue}" for issue in issues]
                )

        validation_results["summary"] = {
            "valid_percentage": (
                validation_results["valid_features"]
                / validation_results["total_features"]
                * 100
            )
            if validation_results["total_features"] > 0
            else 0,
            "status": "pass" if validation_results["invalid_features"] == 0 else "fail",
        }

        return validation_results

    @staticmethod
    def check_feature_correlations(
        df: pd.DataFrame, features: List[str], threshold: float = 0.95
    ) -> Dict[str, Any]:
        """Check for highly correlated features.

        Args:
            df: DataFrame with features
            features: List of feature names to check
            threshold: Correlation threshold

        Returns:
            Correlation analysis report
        """
        # Get only numeric features
        numeric_features = [
            f
            for f in features
            if f in df.columns and pd.api.types.is_numeric_dtype(df[f])
        ]

        if len(numeric_features) < 2:
            return {"status": "skip", "reason": "Need at least 2 numeric features"}

        # Calculate correlation matrix
        corr_matrix = df[numeric_features].corr()

        # Find highly correlated pairs
        high_corr_pairs = []
        for i in range(len(numeric_features)):
            for j in range(i + 1, len(numeric_features)):
                corr = abs(corr_matrix.iloc[i, j])
                if corr >= threshold:
                    high_corr_pairs.append(
                        {
                            "feature1": numeric_features[i],
                            "feature2": numeric_features[j],
                            "correlation": float(corr),
                        }
                    )

        return {
            "status": "pass" if len(high_corr_pairs) == 0 else "warning",
            "high_correlation_pairs": high_corr_pairs,
            "threshold": threshold,
            "features_analyzed": len(numeric_features),
        }

    @staticmethod
    def validate_business_logic(
        df: pd.DataFrame, feature_name: str, validation_rules: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Validate features against business logic rules.

        Args:
            df: DataFrame with features
            feature_name: Name of feature to validate
            validation_rules: Dictionary of validation rules

        Returns:
            Validation report
        """
        if feature_name not in df.columns:
            return {"status": "fail", "error": f"Feature '{feature_name}' not found"}

        results = {"feature": feature_name, "checks": {}, "status": "pass"}

        # Check min/max bounds
        if "min_value" in validation_rules:
            violations = (df[feature_name] < validation_rules["min_value"]).sum()
            results["checks"]["min_bound"] = {
                "expected": f">= {validation_rules['min_value']}",
                "violations": int(violations),
                "status": "pass" if violations == 0 else "fail",
            }

        if "max_value" in validation_rules:
            violations = (df[feature_name] > validation_rules["max_value"]).sum()
            results["checks"]["max_bound"] = {
                "expected": f"<= {validation_rules['max_value']}",
                "violations": int(violations),
                "status": "pass" if violations == 0 else "fail",
            }

        # Check for expected patterns (e.g., lag features should be correlated with target)
        if "correlation_with" in validation_rules:
            target_col = validation_rules["correlation_with"]
            if target_col in df.columns:
                corr = df[feature_name].corr(df[target_col])
                min_corr = validation_rules.get("min_correlation", 0.1)
                results["checks"]["correlation"] = {
                    "correlation": float(corr),
                    "min_expected": min_corr,
                    "status": "pass" if abs(corr) >= min_corr else "warning",
                }

        # Update overall status
        failed_checks = [
            check
            for check in results["checks"].values()
            if check.get("status") == "fail"
        ]
        if failed_checks:
            results["status"] = "fail"

        return results
