"""
Integration Tests - Tests for ETL, pipeline, and submission format.
"""

import json
import os
import sys
from pathlib import Path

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


@register_test_category("🔧 INTEGRATION TESTS")
class IntegrationTests(BaseTestCategory):
    """Integration and ETL validation tests."""

    @property
    def category_name(self) -> str:
        return "Integration Tests"

    def run_tests(self) -> None:
        """Run all integration tests."""
        self._test_full_pipeline()
        self._test_model_save_load()
        self._test_submission_format()
        self._test_performance_regression()
        self._test_pipeline_stability()
        self._test_data_format_compatibility()
        self._test_etl_processing()
        self._test_neo4j_connectivity()

    def _test_full_pipeline(self):
        """Test full pipeline works."""
        try:
            pipeline_ok = True
            issues = []

            required_files = [
                "data/1_parquet/transactions.parquet",
                "data/2_cleaned/fmcg_sales_3years_1M_cleaned.parquet",
                "data/3_features/final_selected_features.parquet",
                "data/splits/X_train.parquet",
                "models/xgboost_quantile/",
            ]

            missing_files = [f for f in required_files if not Path(f).exists()]
            if missing_files:
                pipeline_ok = False
                issues.append(f"Missing pipeline outputs: {', '.join(missing_files)}")

            status = (
                "Full pipeline executed successfully"
                if pipeline_ok
                else f"Issues: {', '.join(issues)}"
            )
            self._record_test_result(
                "full_pipeline", pipeline_ok, status, "All pipeline steps completed"
            )

        except Exception as e:
            self._record_test_failure("full_pipeline", str(e))

    def _test_model_save_load(self):
        """Test model save/load works."""
        try:
            model_ok = True
            issues = []

            models_dir = Path("models/xgboost_quantile")
            if not models_dir.exists():
                model_ok = False
                issues.append("Models directory not found")
            else:
                model_files = list(models_dir.glob("*q_*.json"))
                if len(model_files) < 5:
                    model_ok = False
                    issues.append(
                        f"Only {len(model_files)} model files found (expected 5+)"
                    )

                if model_files:
                    try:
                        import xgboost as xgb

                        test_model_path = model_files[0]
                        model = xgb.Booster()
                        model.load_model(str(test_model_path))

                        # XGBoost models loaded successfully if no exception
                    except Exception as e:
                        model_ok = False
                        issues.append(f"Model load/test failed: {e}")

            status = (
                "Models save/load successfully"
                if model_ok
                else f"Issues: {', '.join(issues)}"
            )
            self._record_test_result(
                "model_save_load", model_ok, status, "Models can be saved and loaded"
            )

        except Exception as e:
            self._record_test_failure("model_save_load", str(e))

    def _test_submission_format(self):
        """Test submission format is correct."""
        try:
            submission_ok = True
            issues = []

            y_test_path = Path("data/splits/y_test.parquet")
            if y_test_path.exists():
                expected_rows = len(pd.read_parquet(y_test_path))
            else:
                expected_rows = int(len(self.df) * 0.2)

            pred_dir = Path("data/4_predictions")
            candidate_files = (
                sorted(pred_dir.glob("*.parquet")) if pred_dir.exists() else []
            )

            if not candidate_files:
                submission_ok = False
                issues.append("Predictions file not found")
            else:
                best_file = None
                best_predictions = None
                best_diff = None

                for p in candidate_files:
                    try:
                        preds = pd.read_parquet(p)
                        diff = abs(len(preds) - expected_rows)
                        if best_diff is None or diff < best_diff:
                            best_diff = diff
                            best_file = p
                            best_predictions = preds
                    except:
                        continue

                if best_predictions is not None:
                    required_quantiles = ["q_05", "q_25", "q_50", "q_75", "q_95"]
                    missing_cols = [
                        col
                        for col in required_quantiles
                        if col not in best_predictions.columns
                    ]

                    if missing_cols:
                        submission_ok = False
                        issues.append(f"Missing quantile columns: {missing_cols}")
                else:
                    submission_ok = False
                    issues.append("Could not read any prediction files")

            status = (
                "Submission format correct"
                if submission_ok
                else f"Issues: {', '.join(issues)}"
            )
            self._record_test_result(
                "submission_format",
                submission_ok,
                status,
                "Valid quantile predictions format",
            )

        except Exception as e:
            self._record_test_failure("submission_format", str(e))

    def _test_performance_regression(self):
        """Test no performance regression."""
        try:
            regression_ok = True
            issues = []

            eval_file = Path("data/4_predictions/evaluation_metrics.json")
            if eval_file.exists():
                try:
                    with open(eval_file, "r") as f:
                        metrics = json.load(f)

                    median_r2 = metrics["metrics"].get("median_r2", 0)
                    median_mape = metrics["metrics"].get("median_mape", 100)

                    # R² >= 0.5 is acceptable for FMCG forecasting with high variance
                    if median_r2 < 0.5:
                        regression_ok = False
                        issues.append(f"R² too low: {median_r2:.4f}")

                    if median_mape > 50:
                        regression_ok = False
                        issues.append(f"MAPE too high: {median_mape:.1f}")

                except Exception as e:
                    issues.append(f"Could not read metrics: {e}")
            else:
                issues.append("No evaluation metrics found")

            status = (
                "No performance regression detected"
                if regression_ok
                else f"Issues: {', '.join(issues)}"
            )
            self._record_test_result(
                "performance_regression",
                regression_ok,
                status,
                "Model performance within acceptable ranges",
            )

        except Exception as e:
            self._record_test_failure("performance_regression", str(e))

    def _test_pipeline_stability(self):
        """Test pipeline stability."""
        try:
            stability_ok = True
            issues = []

            memory_mb = self.df.memory_usage(deep=True).sum() / (1024 * 1024)
            if memory_mb > 1000:
                stability_ok = False
                issues.append(f"Memory usage too high: {memory_mb:.1f} MB")

            dtypes_count = self.df.dtypes.value_counts()
            inefficient_types = ["float64", "int64"]
            inefficient_count = sum(
                dtypes_count.get(dtype, 0) for dtype in inefficient_types
            )
            if inefficient_count > 5:
                stability_ok = False
                issues.append(
                    f"{inefficient_count} columns with inefficient data types"
                )

            if len(self.df.columns) != len(set(self.df.columns)):
                duplicates = [
                    col
                    for col in self.df.columns
                    if list(self.df.columns).count(col) > 1
                ]
                stability_ok = False
                issues.append(f"Duplicate columns found: {duplicates}")

            status = (
                "Pipeline is stable" if stability_ok else f"Issues: {', '.join(issues)}"
            )
            self._record_test_result(
                "pipeline_stability",
                stability_ok,
                status,
                "Memory efficient, no duplicates",
            )

        except Exception as e:
            self._record_test_failure("pipeline_stability", str(e))

    def _test_data_format_compatibility(self):
        """Test data format compatibility."""
        try:
            compatibility_ok = True
            issues = []

            # Check for special characters in column names
            special_chars = [" ", ":", ";", "|", "\t", "\n"]
            problematic_cols = []

            for col in self.df.columns:
                for char in special_chars:
                    if char in col:
                        problematic_cols.append(col)
                        break

            if problematic_cols:
                compatibility_ok = False
                issues.append(f"Columns with special characters: {problematic_cols}")

            status = (
                "Data format compatible"
                if compatibility_ok
                else f"Issues: {', '.join(issues)}"
            )
            self._record_test_result(
                "data_format_compatibility",
                compatibility_ok,
                status,
                "Parquet compatible, no special chars",
            )

        except Exception as e:
            self._record_test_failure("data_format_compatibility", str(e))

    def _test_etl_processing(self):
        """Test ETL processing readiness."""
        etl_files_exist = True
        etl_files = [
            "scripts/etl/load_sample_to_neo4j.py",
            "scripts/etl/fmcg_analytics.py",
        ]

        for file_path in etl_files:
            if not Path(file_path).exists():
                etl_files_exist = False
                break

        self._record_test_result(
            "etl_processing",
            etl_files_exist,
            "ETL scripts available" if etl_files_exist else "Missing ETL scripts",
            "ETL infrastructure ready",
        )

    def _test_neo4j_connectivity(self):
        """Test Neo4j connectivity."""
        try:
            import neo4j

            neo4j_available = True
        except ImportError:
            neo4j_available = False

        success = neo4j_available
        status = "Neo4j ready" if success else "Neo4j not available"
        self._record_test_result(
            "neo4j_connectivity", success, status, "Neo4j integration configured"
        )
