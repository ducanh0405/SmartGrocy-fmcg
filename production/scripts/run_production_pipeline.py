#!/usr/bin/env python3
"""
FMCG Sales Forecasting - Production Pipeline Runner
=====================================================

Production-ready pipeline execution with comprehensive error handling,
monitoring, and logging.

Usage:
    python run_production_pipeline.py --config production/config/production.yaml
    python run_production_pipeline.py --mode validate-only
    python run_production_pipeline.py --mode train-only

Author: Data Science Team
Version: 1.0.0
"""

import sys
import os
import time
import json
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional
import traceback

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

try:
    import yaml
    from src.config import FMCGConfig
    from src.feature_enrichment.core import PipelineLogger
    from src.model.data_cleaner import DataCleaner
    from src.model.lightgbm_quantile_trainer import LightGBMQuantileTrainer, QuantileTrainerConfig
    from src.data_validation.comprehensive_data_evaluation import DataQualityEvaluator
except ImportError as e:
    print(f"ERROR: Failed to import required modules: {e}")
    print("Please ensure all dependencies are installed and src/ is in PYTHONPATH")
    sys.exit(1)


class ProductionPipeline:
    """Production-ready FMCG sales forecasting pipeline."""

    def __init__(self, config_path: str):
        self.config_path = Path(config_path)
        self.config = self._load_config()
        self.logger = self._setup_logging()
        self.metrics = {}

        self.logger.info("Production Pipeline initialized")
        self.logger.info(f"Config: {config_path}")
        self.logger.info(f"Environment: {self.config.get('environment', 'unknown')}")

    def _load_config(self) -> Dict[str, Any]:
        """Load production configuration."""
        try:
            with open(self.config_path, 'r') as f:
                config = yaml.safe_load(f)
            return config
        except Exception as e:
            print(f"ERROR: Failed to load config {self.config_path}: {e}")
            sys.exit(1)

    def _setup_logging(self) -> logging.Logger:
        """Setup production logging."""
        log_config = self.config.get('monitoring', {})
        log_file = log_config.get('log_file', 'production/logs/pipeline.log')

        # Create log directory
        Path(log_file).parent.mkdir(parents=True, exist_ok=True)

        # Setup logging
        logger = logging.getLogger('FMCGPipeline')
        logger.setLevel(getattr(logging, log_config.get('log_level', 'INFO')))

        # Remove existing handlers
        for handler in logger.handlers[:]:
            logger.removeHandler(handler)

        # File handler
        file_handler = logging.FileHandler(log_file)
        file_handler.setFormatter(logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        ))
        logger.addHandler(file_handler)

        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(logging.Formatter(
            '%(levelname)s: %(message)s'
        ))
        logger.addHandler(console_handler)

        return logger

    def run_full_pipeline(self) -> bool:
        """Run complete production pipeline."""
        start_time = time.time()
        self.logger.info("=" * 80)
        self.logger.info("STARTING FMCG SALES FORECASTING PRODUCTION PIPELINE")
        self.logger.info("=" * 80)

        try:
            # Phase 1: Data Validation
            self.logger.info("PHASE 1: Data Validation")
            if not self._run_data_validation():
                self.logger.error("Data validation failed")
                return False

            # Phase 2: Data Cleaning
            self.logger.info("PHASE 2: Data Cleaning")
            if not self._run_data_cleaning():
                self.logger.error("Data cleaning failed")
                return False

            # Phase 3: Train/Test Split
            self.logger.info("PHASE 3: Train/Test Split")
            if not self._run_train_test_split():
                self.logger.error("Train/test split failed")
                return False

            # Phase 4: Model Training
            self.logger.info("PHASE 4: Model Training")
            if not self._run_model_training():
                self.logger.error("Model training failed")
                return False

            # Phase 5: Final Validation
            self.logger.info("PHASE 5: Final Validation")
            if not self._run_final_validation():
                self.logger.error("Final validation failed")
                return False

            # Success
            elapsed = time.time() - start_time
            self.logger.info("=" * 80)
            self.logger.info("PIPELINE COMPLETED SUCCESSFULLY")
            self.logger.info(".2f")
            self.logger.info("=" * 80)

            self._save_metrics()
            return True

        except Exception as e:
            elapsed = time.time() - start_time
            self.logger.error(f"Pipeline failed after {elapsed:.2f}s: {e}")
            self.logger.error(traceback.format_exc())
            self._save_metrics()
            return False

    def _run_data_validation(self) -> bool:
        """Run comprehensive data validation."""
        try:
            evaluator = DataQualityEvaluator()
            results = evaluator.run_all_tests()

            score = results.get('overall_score', 0)
            self.metrics['validation_score'] = score

            if score >= self.config.get('quality', {}).get('min_data_quality_score', 85):
                self.logger.info(".1f")
                return True
            else:
                self.logger.error(".1f")
                return False

        except Exception as e:
            self.logger.error(f"Data validation error: {e}")
            return False

    def _run_data_cleaning(self) -> bool:
        """Run data cleaning pipeline."""
        try:
            from src.model.data_cleaner import DataCleaner

            input_path = Path(self.config['data_paths']['features_dir']) / self.config['data_paths']['master_table']
            output_path = Path(self.config['data_paths']['features_dir']) / "master_table_cleaned_production.parquet"
            report_path = Path("production/logs/data_cleaning_report.json")

            cleaner = DataCleaner()
            df_cleaned = cleaner.clean_data_for_training(input_path, output_path, report_path)

            self.metrics['cleaned_rows'] = len(df_cleaned)
            self.metrics['cleaned_cols'] = df_cleaned.shape[1]

            self.logger.info(f"Data cleaned: {len(df_cleaned)} rows, {df_cleaned.shape[1]} columns")
            return True

        except Exception as e:
            self.logger.error(f"Data cleaning error: {e}")
            return False

    def _run_train_test_split(self) -> bool:
        """Run train/test split."""
        try:
            from create_temporal_split import create_temporal_split

            input_path = Path("data/3_features/master_table_cleaned_production.parquet")
            output_dir = Path(self.config['data_paths']['splits_dir'])

            X_train, y_train, X_test, y_test = create_temporal_split(
                input_path=input_path,
                output_dir=output_dir,
                train_ratio=0.8,
                target_column='units_sold',
                exclude_columns=['date', 'store_id', 'sku_id', 'units_sold']
            )

            self.metrics['train_samples'] = len(X_train)
            self.metrics['test_samples'] = len(X_test)

            self.logger.info(f"Split created: {len(X_train)} train, {len(X_test)} test samples")
            return True

        except Exception as e:
            self.logger.error(f"Train/test split error: {e}")
            return False

    def _run_model_training(self) -> bool:
        """Run model training."""
        try:
            # Load training data
            splits_dir = Path(self.config['data_paths']['splits_dir'])
            X_train = pd.read_parquet(splits_dir / 'X_train.parquet')
            y_train = pd.read_parquet(splits_dir / 'y_train.parquet').iloc[:, 0]
            X_test = pd.read_parquet(splits_dir / 'X_test.parquet')
            y_test = pd.read_parquet(splits_dir / 'y_test.parquet').iloc[:, 0]

            # Create trainer config
            trainer_config = QuantileTrainerConfig()
            trainer_config.quantiles = self.config['model']['quantiles']
            trainer_config.lgb_params.update(self.config['model']['lgb_params'])
            trainer_config.num_boost_round = 200
            trainer_config.early_stopping_rounds = 50

            # Encode categorical features
            from sklearn.preprocessing import LabelEncoder
            encoders = {}
            cat_cols = X_train.select_dtypes(include=['category', 'object']).columns

            for col in cat_cols:
                encoder = LabelEncoder()
                combined_data = pd.concat([X_train[col], X_test[col]], ignore_index=True)
                encoder.fit(combined_data)
                X_train[col] = encoder.transform(X_train[col])
                X_test[col] = encoder.transform(X_test[col])
                encoders[col] = encoder

            X_train = X_train.astype(np.float32)
            X_test = X_test.astype(np.float32)

            # Train models
            trainer = LightGBMQuantileTrainer(trainer_config, PipelineLogger("ProductionTraining"))
            training_results = trainer.train(X_train, y_train, X_test, y_test)

            # Save models
            models_dir = Path("production/models")
            models_dir.mkdir(exist_ok=True)
            trainer.save_models(training_results, models_dir)

            # Generate predictions
            predictions = trainer.predict(training_results, X_test)

            # Save predictions
            pred_dir = Path(self.config['data_paths']['predictions_dir'])
            pred_dir.mkdir(exist_ok=True)
            pred_path = pred_dir / "production_predictions.parquet"
            predictions.to_parquet(pred_path, index=False)

            # Calculate metrics
            eval_metrics = trainer.evaluate_models(training_results, X_test, y_test)

            self.metrics.update({
                'models_trained': len(training_results),
                'r2_score': eval_metrics.get('median_r2', 0),
                'mape': eval_metrics.get('median_mape', 0),
                'coverage_90': eval_metrics.get('coverage_90', 0)
            })

            self.logger.info("Model training completed")
            self.logger.info(".4f")
            self.logger.info(".2f")
            self.logger.info(".1f")

            return True

        except Exception as e:
            self.logger.error(f"Model training error: {e}")
            return False

    def _run_final_validation(self) -> bool:
        """Run final validation."""
        try:
            # Run validation again on final results
            evaluator = DataQualityEvaluator()
            results = evaluator.run_all_tests()

            final_score = results.get('overall_score', 0)
            self.metrics['final_validation_score'] = final_score

            if final_score >= self.config.get('quality', {}).get('min_data_quality_score', 85):
                self.logger.info(".1f")
                return True
            else:
                self.logger.warning(".1f")
                return False

        except Exception as e:
            self.logger.error(f"Final validation error: {e}")
            return False

    def _save_metrics(self):
        """Save pipeline metrics."""
        try:
            metrics_file = self.config.get('monitoring', {}).get('metrics_file', 'production/logs/metrics.json')
            Path(metrics_file).parent.mkdir(parents=True, exist_ok=True)

            metrics_data = {
                'timestamp': datetime.now().isoformat(),
                'config_version': self.config.get('version', 'unknown'),
                'pipeline_metrics': self.metrics
            }

            with open(metrics_file, 'w') as f:
                json.dump(metrics_data, f, indent=2, default=str)

            self.logger.info(f"Metrics saved to {metrics_file}")

        except Exception as e:
            self.logger.error(f"Failed to save metrics: {e}")


def main():
    """Main execution function."""
    import argparse

    parser = argparse.ArgumentParser(description="FMCG Sales Forecasting Production Pipeline")
    parser.add_argument('--config', default='production/config/production.yaml',
                       help='Path to production config file')
    parser.add_argument('--mode', choices=['full', 'validate-only', 'train-only'],
                       default='full', help='Pipeline execution mode')

    args = parser.parse_args()

    # Initialize pipeline
    pipeline = ProductionPipeline(args.config)

    # Execute based on mode
    if args.mode == 'full':
        success = pipeline.run_full_pipeline()
    elif args.mode == 'validate-only':
        success = pipeline._run_data_validation()
    elif args.mode == 'train-only':
        # Assume validation and cleaning already done
        success = pipeline._run_model_training()
    else:
        pipeline.logger.error(f"Unknown mode: {args.mode}")
        success = False

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()