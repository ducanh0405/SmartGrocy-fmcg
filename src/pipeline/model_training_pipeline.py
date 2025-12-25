"""
Model Training Pipeline Component
================================

Production-ready model training with XGBoost quantile regression.
Optimized for high-performance training with comprehensive validation.
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, Any, Optional, List
import logging
from datetime import datetime
import json

from ..core.config import FMCGConfig
import sys
from pathlib import Path
current_dir = Path(__file__).parent.parent
model_dir = current_dir / "5_model"
if str(model_dir) not in sys.path:
    sys.path.insert(0, str(model_dir))
from xgboost_quantile_trainer import XGBoostQuantileTrainer


logger = logging.getLogger(__name__)


class ModelTrainingPipeline:
    """
    Production model training pipeline.

    Features:
    - XGBoost quantile regression optimized for coverage
    - Comprehensive model validation
    - Production-ready model serialization
    - Performance monitoring and reporting
    """

    def __init__(self, config: FMCGConfig):
        self.config = config
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")

    def execute(self) -> Dict[str, Any]:
        """
        Execute model training pipeline.

        Returns:
            Dictionary with training results and metadata
        """
        self.logger.info(" Starting model training pipeline")

        start_time = datetime.now()
        results = {
            'success': False,
            'models_trained': 0,
            'r2_score': 0.0,
            'coverage_pct': 0.0,
            'execution_time': 0.0,
            'model_files': {},
            'validation_results': {}
        }

        try:
            # Load feature data
            X_train, X_test, y_train, y_test = self._load_training_data()

            # Train models
            trainer = XGBoostQuantileTrainer(self.config)
            training_results = trainer.train(X_train, X_test, y_train, y_test)

            # Generate predictions and evaluate
            evaluation_results = trainer.evaluate_models(X_test, y_test)

            # Save models
            model_files = self._save_models(trainer)

            # Compile results
            results.update({
                'success': True,
                'models_trained': len(training_results),
                'r2_score': evaluation_results.get('median_r2', 0.0),
                'coverage_pct': evaluation_results.get('coverage_90', 0.0) * 100,
                'model_files': model_files,
                'validation_results': evaluation_results
            })

            execution_time = (datetime.now() - start_time).total_seconds()
            results['execution_time'] = execution_time

            self.logger.info(" Model training completed successfully")
            self.logger.info(".4f")
            self.logger.info(".1f")
            self.logger.info(".2f")
        except Exception as e:
            self.logger.error(f" Model training failed: {e}")
            results['error'] = str(e)
            raise

        return results

    def _load_training_data(self):
        """Load and prepare training data."""
        self.logger.info(" Loading training data")

        # Load feature data
        feature_file = Path(self.config.data_paths.features_dir) / self.config.data_paths.master_table

        if not feature_file.exists():
            raise FileNotFoundError(f"Feature data file not found: {feature_file}")

        df = pd.read_parquet(feature_file)

        # Prepare features and target
        target_col = 'units_sold'
        if target_col not in df.columns:
            raise ValueError(f"Target column '{target_col}' not found in data")

        # Select features (exclude target and identifiers)
        exclude_cols = ['date', 'store_id', 'sku_id', target_col]
        feature_cols = [col for col in df.columns if col not in exclude_cols]

        X = df[feature_cols]
        y = df[target_col]

        # Split temporal data
        split_idx = int(len(df) * (1 - self.config.model.test_size))
        X_train = X.iloc[:split_idx]
        X_test = X.iloc[split_idx:]
        y_train = y.iloc[:split_idx]
        y_test = y.iloc[split_idx:]

        self.logger.info(f" Training data prepared:")
        self.logger.info(f"   Train: {len(X_train):,} samples, {len(feature_cols)} features")
        self.logger.info(f"   Test: {len(X_test):,} samples, {len(feature_cols)} features")

        return X_train, X_test, y_train, y_test

    def _save_models(self, trainer: XGBoostQuantileTrainer) -> Dict[str, str]:
        """Save trained models to disk."""
        self.logger.info(" Saving trained models")

        models_dir = Path(self.config.models_dir) / 'xgboost_quantile'
        models_dir.mkdir(parents=True, exist_ok=True)

        model_files = {}

        # Save individual quantile models
        if hasattr(trainer, 'models') and trainer.models:
            for quantile, model in trainer.models.items():
                model_file = models_dir / f'xgboost_quantile_q_{quantile}.json'
                model.save_model(str(model_file))
                model_files[f'q_{quantile}_model'] = str(model_file)
                self.logger.info(f"   Saved Q{quantile} model: {model_file}")

        # Save training metadata
        metadata_file = models_dir / 'training_metadata.json'
        metadata = {
            'training_timestamp': datetime.now().isoformat(),
            'quantiles': list(trainer.models.keys()) if hasattr(trainer, 'models') else [],
            'config': {
                'n_estimators': trainer.config.xgb_params.get('n_estimators', 1000),
                'max_depth': trainer.config.xgb_params.get('max_depth', 10),
                'learning_rate': trainer.config.xgb_params.get('learning_rate', 0.05)
            }
        }

        with open(metadata_file, 'w') as f:
            json.dump(metadata, f, indent=2)

        model_files['metadata'] = str(metadata_file)

        self.logger.info(f" Models saved to: {models_dir}")
        return model_files