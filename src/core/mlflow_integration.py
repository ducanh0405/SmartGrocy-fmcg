"""
MLflow Integration for Model Governance
========================================

Provides experiment tracking, model registry, and artifact management
for the FMCG Sales Forecasting pipeline.

Usage:
    from src.core.mlflow_integration import MLflowTracker

    tracker = MLflowTracker(experiment_name="fmcg_forecasting")
    with tracker.start_run(run_name="xgboost_v1"):
        tracker.log_params({"n_estimators": 100, "max_depth": 6})
        tracker.log_metrics({"mape": 0.05, "rmse": 15.2})
        tracker.log_model(model, "xgboost_model")
"""

import os
from pathlib import Path
from typing import Any, Dict, Optional, Union
from datetime import datetime

try:
    import mlflow
    from mlflow.models.signature import infer_signature

    MLFLOW_AVAILABLE = True
except ImportError:
    MLFLOW_AVAILABLE = False


class MLflowTracker:
    """
    MLflow integration wrapper for experiment tracking and model registry.

    Provides a simplified interface for logging experiments, models, and artifacts.
    """

    def __init__(
        self,
        experiment_name: str = "datastorm_fmcg",
        tracking_uri: Optional[str] = None,
        artifact_location: Optional[str] = None,
    ):
        """
        Initialize MLflow tracker.

        Args:
            experiment_name: Name of the MLflow experiment
            tracking_uri: MLflow tracking server URI (default: local ./mlruns)
            artifact_location: Location for storing artifacts
        """
        self.experiment_name = experiment_name
        self.tracking_uri = tracking_uri or os.getenv(
            "MLFLOW_TRACKING_URI", "file:./mlruns"
        )
        self.artifact_location = artifact_location
        self.run = None
        self.run_id = None

        if MLFLOW_AVAILABLE:
            self._setup_mlflow()
        else:
            print("⚠️ MLflow not installed. Install with: pip install mlflow")

    def _setup_mlflow(self) -> None:
        """Configure MLflow tracking."""
        mlflow.set_tracking_uri(self.tracking_uri)

        # Create or get experiment
        experiment = mlflow.get_experiment_by_name(self.experiment_name)
        if experiment is None:
            self.experiment_id = mlflow.create_experiment(
                self.experiment_name, artifact_location=self.artifact_location
            )
        else:
            self.experiment_id = experiment.experiment_id

        mlflow.set_experiment(self.experiment_name)

    def start_run(
        self,
        run_name: Optional[str] = None,
        tags: Optional[Dict[str, str]] = None,
        nested: bool = False,
    ) -> "MLflowTracker":
        """
        Start a new MLflow run.

        Args:
            run_name: Name for this run
            tags: Optional tags for the run
            nested: Whether this is a nested run

        Returns:
            Self for context manager usage
        """
        if not MLFLOW_AVAILABLE:
            return self

        if run_name is None:
            run_name = f"run_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        self.run = mlflow.start_run(run_name=run_name, nested=nested)
        self.run_id = self.run.info.run_id

        # Set default tags
        default_tags = {
            "project": "datastorm",
            "pipeline_version": "1.1.0",
        }
        if tags:
            default_tags.update(tags)

        mlflow.set_tags(default_tags)

        return self

    def __enter__(self) -> "MLflowTracker":
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.end_run()

    def end_run(self) -> None:
        """End the current MLflow run."""
        if MLFLOW_AVAILABLE and self.run:
            mlflow.end_run()
            self.run = None

    def log_params(self, params: Dict[str, Any]) -> None:
        """Log parameters to the current run."""
        if not MLFLOW_AVAILABLE:
            return

        for key, value in params.items():
            # MLflow params must be strings
            mlflow.log_param(key, str(value))

    def log_metrics(
        self, metrics: Dict[str, float], step: Optional[int] = None
    ) -> None:
        """Log metrics to the current run."""
        if not MLFLOW_AVAILABLE:
            return

        for key, value in metrics.items():
            if isinstance(value, (int, float)) and not (
                value != value
            ):  # Check for NaN
                mlflow.log_metric(key, float(value), step=step)

    def log_model(
        self,
        model: Any,
        artifact_path: str = "model",
        signature: Optional[Any] = None,
        input_example: Optional[Any] = None,
        registered_model_name: Optional[str] = None,
    ) -> Optional[str]:
        """
        Log a trained model to MLflow.

        Args:
            model: Trained model object
            artifact_path: Path within the run to store the model
            signature: Model signature for input/output validation
            input_example: Example input for the model
            registered_model_name: Name to register in Model Registry

        Returns:
            Model URI if successful
        """
        if not MLFLOW_AVAILABLE:
            return None

        # Determine model flavor based on type
        model_type = type(model).__name__.lower()

        try:
            if "xgb" in model_type or "xgboost" in model_type:
                import mlflow.xgboost

                model_info = mlflow.xgboost.log_model(
                    model,
                    artifact_path,
                    signature=signature,
                    input_example=input_example,
                    registered_model_name=registered_model_name,
                )
            elif "lgb" in model_type or "lightgbm" in model_type:
                import mlflow.lightgbm

                model_info = mlflow.lightgbm.log_model(
                    model,
                    artifact_path,
                    signature=signature,
                    input_example=input_example,
                    registered_model_name=registered_model_name,
                )
            elif "catboost" in model_type:
                import mlflow.catboost

                model_info = mlflow.catboost.log_model(
                    model,
                    artifact_path,
                    signature=signature,
                    input_example=input_example,
                    registered_model_name=registered_model_name,
                )
            elif "randomforest" in model_type or "sklearn" in str(
                type(model).__module__
            ):
                import mlflow.sklearn

                model_info = mlflow.sklearn.log_model(
                    model,
                    artifact_path,
                    signature=signature,
                    input_example=input_example,
                    registered_model_name=registered_model_name,
                )
            else:
                # Generic pickle-based logging
                import mlflow.pyfunc

                mlflow.pyfunc.log_model(
                    artifact_path,
                    python_model=model,
                    signature=signature,
                    input_example=input_example,
                    registered_model_name=registered_model_name,
                )
                model_info = None

            return model_info.model_uri if model_info else None

        except Exception as e:
            print(f"⚠️ Failed to log model to MLflow: {e}")
            return None

    def log_artifact(
        self, local_path: Union[str, Path], artifact_path: Optional[str] = None
    ) -> None:
        """Log a local file or directory as an artifact."""
        if not MLFLOW_AVAILABLE:
            return

        mlflow.log_artifact(str(local_path), artifact_path)

    def log_figure(self, figure: Any, artifact_file: str) -> None:
        """Log a matplotlib or plotly figure."""
        if not MLFLOW_AVAILABLE:
            return

        mlflow.log_figure(figure, artifact_file)

    def log_dict(self, dictionary: Dict[str, Any], artifact_file: str) -> None:
        """Log a dictionary as a JSON artifact."""
        if not MLFLOW_AVAILABLE:
            return

        mlflow.log_dict(dictionary, artifact_file)

    def set_tag(self, key: str, value: str) -> None:
        """Set a tag on the current run."""
        if MLFLOW_AVAILABLE:
            mlflow.set_tag(key, value)

    @staticmethod
    def infer_signature(X_sample, y_sample=None):
        """Infer model signature from sample data."""
        if not MLFLOW_AVAILABLE:
            return None
        return infer_signature(X_sample, y_sample)


def get_tracker(experiment_name: str = "datastorm_fmcg") -> MLflowTracker:
    """Get a configured MLflow tracker instance."""
    return MLflowTracker(experiment_name=experiment_name)


# Convenience exports
__all__ = [
    "MLflowTracker",
    "get_tracker",
    "MLFLOW_AVAILABLE",
]
