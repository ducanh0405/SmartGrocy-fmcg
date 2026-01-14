"""
Temporal Validation Utilities for Time Series Data Leakage Prevention

This module provides comprehensive validation to ensure temporal features
don't leak future information in time series forecasting tasks.
"""

import warnings
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

warnings.filterwarnings("ignore")


class TemporalValidator:
    """
    Validates temporal ordering and prevents data leakage in time series features.

    Key validations:
    1. Features derived from target should use only past data
    2. Rolling/expanding windows should be properly shifted
    3. No future information should be used to predict past
    """

    def __init__(self):
        self.target_column = "units_sold"
        self.time_columns = ["date"]
        self.group_columns = ["store_id", "sku_id"]

    def validate_temporal_ordering(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Validate that dataframe is properly ordered for time series analysis.

        Args:
            df: DataFrame to validate

        Returns:
            Validation results dictionary
        """
        results = {
            "is_sorted": False,
            "sort_columns": None,
            "duplicates": 0,
            "temporal_gaps": 0,
            "issues": [],
        }

        # Check if dataframe is sorted by time series groups
        sort_cols = self.group_columns + self.time_columns
        if all(col in df.columns for col in sort_cols):
            expected_order = df.sort_values(sort_cols).reset_index(drop=True)
            is_sorted = df.equals(expected_order)
            results["is_sorted"] = is_sorted
            results["sort_columns"] = sort_cols

            if not is_sorted:
                results["issues"].append("DataFrame not sorted by time series groups")

        # Check for duplicates in time series keys
        if all(col in df.columns for col in self.group_columns + self.time_columns):
            key_cols = self.group_columns + self.time_columns
            duplicates = df.duplicated(subset=key_cols).sum()
            results["duplicates"] = duplicates
            if duplicates > 0:
                results["issues"].append(
                    f"Found {duplicates} duplicate time series entries"
                )

        # Check for temporal gaps (basic)
        if "date" in df.columns and all(
            col in df.columns for col in self.group_columns
        ):
            # For each group, check if dates are consecutive
            gaps_found = 0
            for _, group_data in df.groupby(self.group_columns):
                if len(group_data) > 1:
                    dates = group_data["date"].sort_values()
                    date_diffs = dates.diff().dt.days
                    # Check for gaps larger than 1 day
                    gaps = (date_diffs > 1).sum()
                    gaps_found += gaps

            results["temporal_gaps"] = gaps_found
            if gaps_found > 0:
                results["issues"].append(
                    f"Found {gaps_found} temporal gaps in time series"
                )

        return results

    def detect_data_leakage(
        self, df: pd.DataFrame, feature_columns: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Detect potential data leakage in features derived from target variable.

        Args:
            df: DataFrame with features
            feature_columns: Specific columns to check (if None, auto-detect target-derived)

        Returns:
            Leakage detection results
        """
        results = {
            "leaked_features": [],
            "high_correlation_features": [],
            "validation_passed": True,
            "details": [],
        }

        if self.target_column not in df.columns:
            results["validation_passed"] = False
            results["details"].append(f"Target column '{self.target_column}' not found")
            return results

        # Auto-detect target-derived features if not specified
        if feature_columns is None:
            feature_columns = [
                col
                for col in df.columns
                if col.startswith(f"{self.target_column}_")
                and col != self.target_column
            ]

        target_data = df[self.target_column]

        for feature in feature_columns:
            if feature not in df.columns:
                continue

            feature_data = df[feature]

            try:
                # Calculate correlation with current target
                corr = feature_data.corr(target_data)

                # Check for suspiciously high correlation (potential leakage)
                if abs(corr) > 0.95:
                    results["high_correlation_features"].append(
                        {
                            "feature": feature,
                            "correlation": corr,
                            "severity": "CRITICAL" if abs(corr) > 0.99 else "HIGH",
                        }
                    )

                # Advanced leakage detection: check if feature perfectly predicts target
                # (should not happen with proper temporal shifting)
                if abs(corr) > 0.999:
                    results["leaked_features"].append(feature)
                    results["validation_passed"] = False

                # Check for exact matches (perfect leakage)
                exact_matches = (feature_data == target_data).sum()
                match_percentage = exact_matches / len(df) * 100

                if match_percentage > 50:  # More than 50% exact matches
                    results["leaked_features"].append(feature)
                    results["validation_passed"] = False
                    results["details"].append(
                        f"Feature '{feature}' has {match_percentage:.1f}% exact matches with target"
                    )

            except Exception as e:
                results["details"].append(f"Could not validate {feature}: {e}")
                continue

        # Summary
        if results["leaked_features"]:
            results["details"].append(
                f"CRITICAL: {len(results['leaked_features'])} features show data leakage"
            )
            results["validation_passed"] = False

        if results["high_correlation_features"]:
            results["details"].append(
                f"WARNING: {len(results['high_correlation_features'])} features show high correlation"
            )

        return results

    def validate_feature_shifting(
        self, df: pd.DataFrame, feature_patterns: List[str] = None
    ) -> Dict[str, Any]:
        """
        Validate that rolling/expanding features are properly shifted.

        Args:
            df: DataFrame with features
            feature_patterns: Patterns to identify features that should be shifted

        Returns:
            Shifting validation results
        """
        if feature_patterns is None:
            feature_patterns = ["rolling", "expanding", "ewm", "lag"]

        results = {
            "improperly_shifted_features": [],
            "validation_passed": True,
            "details": [],
        }

        for pattern in feature_patterns:
            pattern_features = [col for col in df.columns if pattern in col.lower()]

            for feature in pattern_features:
                if feature not in df.columns:
                    continue

                # For rolling/expanding features, check if they correlate too highly with target
                # (indicating they might include current period data)
                if self.target_column in df.columns:
                    try:
                        corr = df[feature].corr(df[self.target_column])
                        if (
                            abs(corr) > 0.90
                        ):  # Very high correlation suggests improper shifting
                            results["improperly_shifted_features"].append(
                                {
                                    "feature": feature,
                                    "correlation": corr,
                                    "pattern": pattern,
                                }
                            )
                    except Exception:
                        continue

        if results["improperly_shifted_features"]:
            results["validation_passed"] = False
            results["details"].append(
                f"Found {len(results['improperly_shifted_features'])} potentially improperly shifted features"
            )

        return results

    def run_comprehensive_validation(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Run comprehensive temporal validation suite.

        Args:
            df: DataFrame to validate

        Returns:
            Complete validation report
        """
        report = {
            "temporal_ordering": self.validate_temporal_ordering(df),
            "data_leakage": self.detect_data_leakage(df),
            "feature_shifting": self.validate_feature_shifting(df),
            "overall_status": "PASSED",
            "critical_issues": [],
            "warnings": [],
            "recommendations": [],
        }

        # Determine overall status
        if not report["data_leakage"]["validation_passed"]:
            report["overall_status"] = "FAILED"
            report["critical_issues"].extend(report["data_leakage"]["details"])

        if report["feature_shifting"]["improperly_shifted_features"]:
            report["overall_status"] = "FAILED"
            report["critical_issues"].append(
                "Features may not be properly temporally shifted"
            )

        if not report["temporal_ordering"]["is_sorted"]:
            report["warnings"].append(
                "Data not properly sorted for time series analysis"
            )

        if report["temporal_ordering"]["duplicates"] > 0:
            report["warnings"].append(
                f"Found {report['temporal_ordering']['duplicates']} duplicate entries"
            )

        # Generate recommendations
        if report["overall_status"] == "FAILED":
            report["recommendations"].append(
                "CRITICAL: Fix data leakage issues before model training"
            )
            report["recommendations"].append(
                "Ensure all rolling/expanding features use shift(1) before window operations"
            )

        if report["warnings"]:
            report["recommendations"].append(
                "Address temporal ordering issues for better feature engineering"
            )

        return report

    def create_leakage_report(
        self,
        validation_report: Dict[str, Any],
        output_path: str = "temporal_validation_report.json",
    ) -> None:
        """
        Create a detailed report of temporal validation results.

        Args:
            validation_report: Results from comprehensive validation
            output_path: Path to save the report
        """
        import json
        from datetime import datetime

        report = {
            "timestamp": datetime.now().isoformat(),
            "validation_report": validation_report,
            "summary": {
                "status": validation_report["overall_status"],
                "critical_issues": len(validation_report["critical_issues"]),
                "warnings": len(validation_report["warnings"]),
                "recommendations": validation_report["recommendations"],
            },
        }

        # Save report
        output_path = Path(output_path)
        with open(output_path, "w") as f:
            json.dump(report, f, indent=2, default=str)

        print(f"✅ Temporal validation report saved to: {output_path}")


def validate_and_report(
    df: pd.DataFrame, output_path: str = "temporal_validation_report.json"
) -> bool:
    """
    Convenience function to validate temporal features and generate report.

    Args:
        df: DataFrame to validate
        output_path: Path to save validation report

    Returns:
        True if validation passed, False otherwise
    """
    validator = TemporalValidator()
    report = validator.run_comprehensive_validation(df)
    validator.create_leakage_report(report, output_path)

    # Print summary
    status = report["overall_status"]
    print(f"\n🔍 TEMPORAL VALIDATION RESULTS: {status}")

    if report["critical_issues"]:
        print("❌ Critical Issues:")
        for issue in report["critical_issues"]:
            print(f"   - {issue}")

    if report["warnings"]:
        print("⚠️  Warnings:")
        for warning in report["warnings"]:
            print(f"   - {warning}")

    if report["recommendations"]:
        print("💡 Recommendations:")
        for rec in report["recommendations"]:
            print(f"   - {rec}")

    return status == "PASSED"
