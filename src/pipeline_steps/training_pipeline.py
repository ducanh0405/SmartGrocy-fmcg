#!/usr/bin/env python3
"""
Training Pipeline Orchestrator
==============================

End-to-end training pipeline that orchestrates:
1. Data Ingestion (src/1_data_ingestion)
2. Data Processing (src/2_data_processing)
3. Feature Engineering (src/3_feature_enrichment)
4. Model Training (src/5_model)

Uses existing classes from src/ modules rather than reimplementing logic.
"""

import gc
import logging
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Optional

# Import configuration and schema
from src.core.config import get_config
from src.core.config.schema import DataSchema, get_schema

logger = logging.getLogger(__name__)


@dataclass
class TrainingResult:
    """Result container for training pipeline."""

    success: bool
    models: Dict[float, Any]  # quantile -> model
    metrics: Dict[str, float]
    predictions_path: Optional[Path] = None
    models_path: Optional[Path] = None
    elapsed_time: float = 0.0
    error_message: Optional[str] = None


class TrainingPipeline:
    """
    End-to-end training pipeline orchestrator.

    Uses existing classes from src/ modules:
    - DataCleaner from src/1_data_ingestion/ingest.py
    - FMCGDataCleaner from src/2_data_processing/clean_pipeline.py
    - FeatureEngineeringPipeline from src/3_feature_enrichment/pipeline_orchestrator.py
    - XGBoostQuantileTrainer from src/5_model/xgboost_quantile_trainer.py
    """

    def __init__(self, config=None, schema: DataSchema = None):
        """
        Initialize training pipeline.

        Args:
            config: Pipeline configuration (loads default if None)
            schema: Data schema mapping (loads from config if None)
        """
        self.config = config or get_config()
        self.schema = schema or get_schema(self.config)

        # Lazy-load modules to avoid import errors
        self._ingester = None
        self._cleaner = None
        self._feature_pipeline = None
        self._trainer = None

    @property
    def ingester(self):
        """Lazy-load data ingestion module."""
        if self._ingester is None:
            from archive.training_steps.step1_ingestion import run_data_ingestion

            self._ingester = run_data_ingestion
        return self._ingester

    @property
    def cleaner(self):
        """Lazy-load data cleaning module."""
        if self._cleaner is None:
            from archive.training_steps.step2_processing import run_data_processing

            self._cleaner = run_data_processing
        return self._cleaner

    @property
    def feature_pipeline(self):
        """Lazy-load feature engineering module."""
        if self._feature_pipeline is None:
            from archive.training_steps.step3_feature_eng import (
                run_feature_engineering,
                run_memory_optimization,
            )

            self._feature_pipeline = (run_feature_engineering, run_memory_optimization)
        return self._feature_pipeline

    @property
    def trainer(self):
        """Lazy-load model trainer."""
        if self._trainer is None:
            from archive.training_steps.step4_training import run_model_training

            self._trainer = run_model_training
        return self._trainer

    def run(
        self,
        force_reprocess: bool = False,
        skip_training: bool = False,
        sample_mode: bool = False,
        skip_neo4j: bool = True,
        skip_business_optimization: bool = True,
    ) -> TrainingResult:
        """
        Run the complete training pipeline.

        Args:
            force_reprocess: If True, reprocess all steps from scratch
            skip_training: If True, run data pipeline only (no model training)
            sample_mode: If True, use sample data for faster training
            skip_neo4j: If True, skip Neo4j loading step
            skip_business_optimization: If True, skip business optimization

        Returns:
            TrainingResult with models, metrics, and paths
        """
        start_time = time.time()

        logger.info("=" * 70)
        logger.info("TRAINING PIPELINE - ORCHESTRATOR MODE")
        logger.info("=" * 70)
        logger.info("   Schema: %s as target column", self.schema.target_column)
        logger.info("   Config: %s environment", self.config.pipeline.environment)
        logger.info("-" * 70)

        try:
            # Step 1: Data Ingestion
            logger.info("STEP 1: DATA INGESTION")
            success = self.ingester(force_reprocess, self.config)
            if not success:
                return TrainingResult(
                    success=False,
                    models={},
                    metrics={},
                    error_message="Data ingestion failed",
                )
            gc.collect()

            # Step 2: Data Processing
            logger.info("STEP 2: DATA PROCESSING")
            success = self.cleaner(force_reprocess, self.config)
            if not success:
                return TrainingResult(
                    success=False,
                    models={},
                    metrics={},
                    error_message="Data processing failed",
                )
            gc.collect()

            # Step 3: Feature Engineering
            logger.info("STEP 3: FEATURE ENGINEERING")
            run_fe, run_mem_opt = self.feature_pipeline
            success = run_fe(force_reprocess, self.config)
            if not success:
                return TrainingResult(
                    success=False,
                    models={},
                    metrics={},
                    error_message="Feature engineering failed",
                )

            # Step 3.5: Memory Optimization
            logger.info("STEP 3.5: MEMORY OPTIMIZATION")
            success = run_mem_opt(self.config)
            gc.collect()

            # Step 4: Model Training (optional)
            if not skip_training:
                logger.info("STEP 4: MODEL TRAINING")
                success = self.trainer(self.config, sample_training=sample_mode)
                if not success:
                    return TrainingResult(
                        success=False,
                        models={},
                        metrics={},
                        error_message="Model training failed",
                    )
            else:
                logger.info("Skipping model training (--skip-training flag)")

            elapsed = time.time() - start_time

            # Load metrics if training was done
            metrics = {}
            models_path = Path("models/xgboost_quantile")
            predictions_path = Path("data/4_predictions/quantile_predictions.parquet")

            if not skip_training:
                eval_path = Path("data/4_predictions/evaluation_metrics.json")
                if eval_path.exists():
                    import json

                    with open(eval_path) as f:
                        eval_data = json.load(f)
                        metrics = eval_data.get("metrics", {})

            logger.info("=" * 70)
            logger.info("TRAINING PIPELINE COMPLETED SUCCESSFULLY!")
            logger.info("   Total time: %.1f seconds", elapsed)
            logger.info("=" * 70)

            return TrainingResult(
                success=True,
                models={},  # Models are saved to disk
                metrics=metrics,
                predictions_path=predictions_path
                if predictions_path.exists()
                else None,
                models_path=models_path if models_path.exists() else None,
                elapsed_time=elapsed,
            )

        except Exception as e:
            elapsed = time.time() - start_time
            logger.error("Pipeline failed: %s", e, exc_info=True)

            return TrainingResult(
                success=False,
                models={},
                metrics={},
                elapsed_time=elapsed,
                error_message=str(e),
            )

    def run_quick(self) -> TrainingResult:
        """
        Run quick training with sample data and skipping optional steps.
        Useful for testing and development.
        """
        return self.run(
            force_reprocess=False,
            skip_training=False,
            sample_mode=True,
            skip_neo4j=True,
            skip_business_optimization=True,
        )

    def run_full(self, force: bool = False) -> TrainingResult:
        """
        Run full training pipeline with all steps enabled.
        Recommended for production training runs.
        """
        return self.run(
            force_reprocess=force,
            skip_training=False,
            sample_mode=False,
            skip_neo4j=False,
            skip_business_optimization=False,
        )


def run_training_pipeline(
    config=None, force: bool = False, sample: bool = False, skip_training: bool = False
) -> TrainingResult:
    """
    Convenience function to run training pipeline.

    Args:
        config: Pipeline configuration
        force: Force reprocessing all steps
        sample: Use sample data for training
        skip_training: Skip model training step

    Returns:
        TrainingResult
    """
    pipeline = TrainingPipeline(config)
    return pipeline.run(
        force_reprocess=force, sample_mode=sample, skip_training=skip_training
    )
