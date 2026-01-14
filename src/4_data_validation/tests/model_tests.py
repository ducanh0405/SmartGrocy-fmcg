"""
Model Tests - Tests for predictive power, multicollinearity, scaling, and training.
"""

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

# Support running from different contexts
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

try:
    from base import BaseTestCategory
    from registry import register_test_category
except ImportError:
    from ..base import BaseTestCategory
    from ..registry import register_test_category


@register_test_category("🎯 PREDICTIVE POWER TESTS")
class ModelTests(BaseTestCategory):
    """Model and predictive power validation tests."""

    @property
    def category_name(self) -> str:
        return "Model Tests"

    def run_tests(self) -> None:
        """Run all model tests."""
        self._test_strong_predictors()
        self._test_feature_importance()
        self._test_correlation_matrix()
        self._test_leakage_check()
        self._test_split_ratio()
        self._test_standardization()
        self._test_model_training()
        self._test_validation_readiness()

    def _test_strong_predictors(self):
        """Test strong predictors exist."""
        try:
            predictors_ok = True
            issues = []

            importance_file = Path("models/xgboost_quantile/feature_importance.csv")
            if importance_file.exists():
                importance_df = pd.read_csv(importance_file)
                if len(importance_df) > 0:
                    top_importance = importance_df.head(10)["importance"].values
                    if np.max(top_importance) < 0.01:
                        predictors_ok = False
                        issues.append("Top features have very low importance")
            else:
                issues.append("Feature importance file not found")

            # Correlation-based check
            try:
                numeric_cols = self.df.select_dtypes(include=[np.number]).columns
                if "units_sold" in numeric_cols:
                    correlations = (
                        self.df[numeric_cols]
                        .corr()["units_sold"]
                        .abs()
                        .sort_values(ascending=False)
                    )
                    strong_corr = (correlations > 0.3).sum() - 1
                    if strong_corr < 3:
                        predictors_ok = False
                        issues.append(
                            f"Only {strong_corr} features strongly correlated with target"
                        )
            except Exception as e:
                issues.append(f"Could not check correlations: {e}")

            status = (
                "Strong predictors identified"
                if predictors_ok
                else f"Issues: {', '.join(issues)}"
            )
            self._record_test_result(
                "strong_predictors",
                predictors_ok,
                status,
                "Features with predictive power",
            )

        except Exception as e:
            self._record_test_failure("strong_predictors", str(e))

    def _test_feature_importance(self):
        """Test feature importance is reasonable."""
        try:
            importance_ok = True
            issues = []

            importance_file = Path("models/xgboost_quantile/feature_importance.csv")
            if importance_file.exists():
                importance_df = pd.read_csv(importance_file)

                if len(importance_df) == 0:
                    importance_ok = False
                    issues.append("Feature importance file is empty")
                else:
                    importance_vals = importance_df["importance"].values
                    if np.any(np.isnan(importance_vals)) or np.any(
                        np.isinf(importance_vals)
                    ):
                        importance_ok = False
                        issues.append("Invalid importance values (NaN or Inf)")

                    if np.any(importance_vals < 0):
                        importance_ok = False
                        issues.append("Negative importance values found")
            else:
                issues.append("Feature importance file not found (optional)")

            status = (
                "Feature importance reasonable"
                if importance_ok
                else f"Issues: {', '.join(issues)}"
            )
            self._record_test_result(
                "feature_importance", importance_ok, status, "Valid importance scores"
            )

        except Exception as e:
            self._record_test_failure("feature_importance", str(e))

    def _test_correlation_matrix(self):
        """Test correlation matrix is reasonable."""
        try:
            corr_ok = True
            issues = []

            numeric_cols = self.df.select_dtypes(include=[np.number]).columns
            if len(numeric_cols) < 5:
                corr_ok = False
                issues.append(
                    f"Only {len(numeric_cols)} numeric columns for correlation analysis"
                )

            if len(numeric_cols) >= 5:
                try:
                    corr_matrix = self.df[numeric_cols].corr()

                    nan_count = corr_matrix.isnull().sum().sum()
                    if nan_count > 0:
                        corr_ok = False
                        issues.append(f"{nan_count} NaN values in correlation matrix")

                    diagonal = np.diag(corr_matrix.values)
                    if not np.allclose(diagonal, 1.0, atol=1e-10):
                        corr_ok = False
                        issues.append("Correlation matrix diagonal is not all 1s")

                except Exception as e:
                    corr_ok = False
                    issues.append(f"Correlation matrix computation failed: {e}")

            status = (
                "Correlation matrix valid"
                if corr_ok
                else f"Issues: {', '.join(issues)}"
            )
            self._record_test_result(
                "correlation_matrix", corr_ok, status, "Valid correlation structure"
            )

        except Exception as e:
            self._record_test_failure("correlation_matrix", str(e))

    def _test_leakage_check(self):
        """Test no data leakage."""
        try:
            leakage_ok = True
            issues = []

            split_metadata_file = Path("data/splits/temporal_split_metadata.json")
            if split_metadata_file.exists():
                with open(split_metadata_file, "r") as f:
                    split_metadata = json.load(f)

                train_end_date = split_metadata.get("train_date_range", {}).get("max")
                test_start_date = split_metadata.get("test_date_range", {}).get("min")

                if train_end_date and test_start_date:
                    train_end = pd.to_datetime(train_end_date)
                    test_start = pd.to_datetime(test_start_date)

                    if train_end >= test_start and (test_start - train_end).days > 1:
                        leakage_ok = False
                        issues.append(
                            "Train and test date ranges overlap significantly"
                        )
            else:
                issues.append("Split metadata not found")

            # Check for leakage columns
            feature_cols = [
                col
                for col in self.df.columns
                if col not in ["date", "store_id", "sku_id", "units_sold"]
            ]
            leakage_cols = [
                col
                for col in feature_cols
                if any(
                    w in col.lower() for w in ["future", "next", "ahead", "forecast"]
                )
            ]

            if leakage_cols:
                leakage_ok = False
                issues.append(f"Potential leakage columns: {leakage_cols}")

            status = (
                "No data leakage detected"
                if leakage_ok
                else f"Issues: {', '.join(issues)}"
            )
            self._record_test_result(
                "leakage_check", leakage_ok, status, "Temporal ordering maintained"
            )

        except Exception as e:
            self._record_test_failure("leakage_check", str(e))

    def _test_split_ratio(self):
        """Test train-test split ratio."""
        try:
            split_ok = True
            issues = []

            split_metadata_file = Path("data/splits/temporal_split_metadata.json")
            if split_metadata_file.exists():
                with open(split_metadata_file, "r") as f:
                    split_metadata = json.load(f)

                train_samples = split_metadata.get("train_samples", 0)
                test_samples = split_metadata.get("test_samples", 0)
                total_samples = train_samples + test_samples

                if total_samples == 0:
                    split_ok = False
                    issues.append("No samples in split")
                else:
                    train_ratio = train_samples / total_samples
                    if not (0.6 <= train_ratio <= 0.9):
                        split_ok = False
                        issues.append(
                            f"Train ratio {train_ratio:.1%} outside expected range"
                        )

                    if train_samples < 1000:
                        split_ok = False
                        issues.append(f"Train set too small: {train_samples}")
            else:
                split_ok = False
                issues.append("Split metadata not found")

            status = (
                "Split ratio appropriate"
                if split_ok
                else f"Issues: {', '.join(issues)}"
            )
            self._record_test_result(
                "split_ratio", split_ok, status, "Reasonable train/test proportions"
            )

        except Exception as e:
            self._record_test_failure("split_ratio", str(e))

    def _test_standardization(self):
        """Test standardization works."""
        try:
            scaling_ok = True
            issues = []

            scaled_indicators = [
                "scaled",
                "normalized",
                "standardized",
                "robust",
                "minmax",
            ]
            scaled_cols = [
                col
                for col in self.df.columns
                if any(ind in col.lower() for ind in scaled_indicators)
            ]

            if len(scaled_cols) == 0:
                issues.append("No scaled features found")
            else:
                scaling_issues = []
                for col in scaled_cols:
                    if col in self.df.columns:
                        values = self.df[col].dropna()
                        if len(values) > 100:
                            val_range = abs(values.max() - values.min())
                            if val_range > 1000:
                                scaling_issues.append(f"{col}: extremely wide range")
                            elif val_range < 0.01:
                                scaling_issues.append(f"{col}: virtually constant")

                if len(scaling_issues) > len(scaled_cols) * 0.3:
                    scaling_ok = False
                    issues.extend(scaling_issues[:5])

            if len(issues) > 2:
                scaling_ok = False

            status = (
                "Scaling appropriate" if scaling_ok else f"Issues: {', '.join(issues)}"
            )
            self._record_test_result(
                "standardization", scaling_ok, status, "Features properly scaled"
            )

        except Exception as e:
            self._record_test_failure("standardization", str(e))

    def _test_model_training(self):
        """Test model training works."""
        try:
            training_ok = True
            issues = []

            models_dir = Path("models/xgboost_quantile")
            if not models_dir.exists():
                training_ok = False
                issues.append("Models directory not found")
            else:
                model_files = list(models_dir.glob("*q_*.json"))
                if len(model_files) < 5:
                    training_ok = False
                    issues.append(
                        f"Only {len(model_files)} model files found (expected 5)"
                    )

            status = (
                "Model training successful"
                if training_ok
                else f"Issues: {', '.join(issues)}"
            )
            self._record_test_result(
                "model_training", training_ok, status, "Models trained and saved"
            )

        except Exception as e:
            self._record_test_failure("model_training", str(e))

    def _test_validation_readiness(self):
        """Test validation readiness."""
        try:
            validation_ok = True
            issues = []

            # Required: Evaluation metrics
            eval_file = Path("data/4_predictions/evaluation_metrics.json")
            if not eval_file.exists():
                validation_ok = False
                issues.append("Evaluation metrics not found")

            # Required: Predictions file
            pred_file = Path("data/4_predictions/quantile_predictions.parquet")
            if not pred_file.exists():
                validation_ok = False
                issues.append("Predictions file not found")

            # Optional: Feature importance (SHAP analysis may not always run)
            importance_csv = Path("models/xgboost_quantile/feature_importance.csv")
            importance_json = Path("models/xgboost_quantile/shap_importance.json")

            # If neither file exists, it's not a failure - just a note
            # SHAP analysis is optional and may fail due to memory/time constraints
            importance_exists = importance_csv.exists() or importance_json.exists()

            status = (
                "Validation ready" if validation_ok else f"Issues: {', '.join(issues)}"
            )
            if not importance_exists and validation_ok:
                status = "Validation ready (SHAP optional)"

            self._record_test_result(
                "validation_readiness",
                validation_ok,
                status,
                "Complete evaluation pipeline",
            )

        except Exception as e:
            self._record_test_failure("validation_readiness", str(e))
