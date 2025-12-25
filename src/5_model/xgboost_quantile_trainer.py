"""
XGBoost Quantile Regression Trainer for Datastorm 2025

This module provides quantile regression training capabilities using XGBoost,
optimized for high-performance training with large datasets.

Configuration: 12 CPU cores, 20GB RAM maximum.

Time Complexity: O(N log N) for training, O(N) for prediction
Space Complexity: O(N) for data storage, O(M) for model storage where M is number of trees
"""

from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any, Union
import time
import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.preprocessing import LabelEncoder
import gc
import psutil
import os
import json
from dataclasses import dataclass
from pydantic import BaseModel, Field
from concurrent.futures import ThreadPoolExecutor, as_completed

try:
    from ..utils.logger import PipelineLogger
    from ..utils.memory_optimizer import MemoryOptimizer
except ImportError:
    import logging
    class PipelineLogger:
        def __init__(self, name):
            self.logger = logging.getLogger(name)
            logging.basicConfig(level=logging.INFO)
        def info(self, msg): print(f"[INFO] {msg}")
        def warning(self, msg): print(f"[WARN] {msg}")
        def error(self, msg): print(f"[ERROR] {msg}")

    class MemoryOptimizer:
        pass


    # System configuration constants - OPTIMIZED FOR MAXIMUM SPEED
CPU_CORES = 12
MAX_MEMORY_GB = 20.0  # Increased from 8GB to 20GB for full utilization
CHUNK_SIZE_OPTIMAL = 200000  # Increased from 50k for better throughput


class QuantileTrainerConfig(BaseModel):
    """Configuration for XGBoost quantile regression training."""

    quantiles: List[float] = Field(default=[0.05, 0.25, 0.5, 0.75, 0.95])
    chunk_size: int = Field(default=CHUNK_SIZE_OPTIMAL, description="Optimized chunk size for 20GB RAM")
    max_memory_gb: float = Field(default=MAX_MEMORY_GB, description="Maximum memory usage in GB - 20GB")
    n_jobs: int = Field(default=CPU_CORES, description="Number of CPU cores to use")
    enable_parallel_training: bool = Field(default=True, description="Train quantiles in parallel")

    # ULTRA-FAST XGBoost parameters for MAXIMUM SPEED with 20GB RAM + 12 cores
    xgb_params: Dict[str, Any] = Field(default_factory=lambda: {
        'objective': 'reg:quantileerror',
        'tree_method': 'hist',  # Fastest for large datasets
        'max_depth': 8,  # Optimized depth for speed vs quality balance
        'learning_rate': 0.1,  # Faster learning for quicker convergence
        'subsample': 0.8,  # Good balance of speed and quality
        'colsample_bytree': 0.8,  # Feature sampling for speed
        'colsample_bylevel': 0.8,  # Level-wise sampling
        'min_child_weight': 10,  # Higher for speed
        'gamma': 0.1,  # Regularization for speed
        'reg_alpha': 0.1,  # L1 regularization
        'reg_lambda': 1.0,  # L2 regularization
        'max_bin': 256,  # Optimized binning for speed
        'grow_policy': 'depthwise',  # Fast growth policy
        'max_leaves': 127,  # Controlled leaves for speed
        'seed': 42,
        'nthread': CPU_CORES,  # Maximum parallelization
        'verbosity': 0,  # Silent for speed
        'eval_metric': 'mae',  # Fast evaluation metric
        'early_stopping_rounds': 30,  # Faster stopping for speed
        'maximize': False,  # Minimize loss
    })

    early_stopping_rounds: int = Field(default=30, description="Faster stopping for speed optimization")
    num_boost_round: int = Field(default=800, description="High capacity with early stopping")

    # Quantile-specific parameters - OPTIMIZED FOR MAXIMUM COVERAGE
    quantile_params: Dict[str, Dict[str, Any]] = Field(default_factory=lambda: {
        'extreme_low': {  # Q05 - SPEED OPTIMIZED
            'max_depth': 10,
            'learning_rate': 0.08,
            'num_boost_round': 400,
            'early_stopping_rounds': 40,
            'subsample': 0.8,
            'colsample_bytree': 0.8,
            'min_child_weight': 5,
            'gamma': 0.05
        },
        'low': {  # Q25 - SPEED OPTIMIZED
            'max_depth': 9,
            'learning_rate': 0.09,
            'num_boost_round': 350,
            'early_stopping_rounds': 35,
            'subsample': 0.8,
            'colsample_bytree': 0.8,
            'min_child_weight': 5,
            'gamma': 0.05
        },
        'median': {  # Q50 - SPEED OPTIMIZED
            'max_depth': 8,
            'learning_rate': 0.1,
            'num_boost_round': 300,
            'early_stopping_rounds': 30,
            'subsample': 0.8,
            'colsample_bytree': 0.8,
            'min_child_weight': 5,
            'gamma': 0.05
        },
        'high': {  # Q75 - SPEED OPTIMIZED
            'max_depth': 9,
            'learning_rate': 0.09,
            'num_boost_round': 350,
            'early_stopping_rounds': 35,
            'subsample': 0.8,
            'colsample_bytree': 0.8,
            'min_child_weight': 5,
            'gamma': 0.05
        },
        'extreme_high': {  # Q95 - SPEED OPTIMIZED
            'max_depth': 10,
            'learning_rate': 0.08,
            'num_boost_round': 400,
            'early_stopping_rounds': 40,
            'subsample': 0.8,
            'colsample_bytree': 0.8,
            'min_child_weight': 5,
            'gamma': 0.05
        }
    })


@dataclass
class TrainingResult:
    """Result container for training outcomes."""
    model: xgb.Booster
    quantile: float
    training_time_seconds: float
    best_iteration: int
    best_score: float
    validation_score: Optional[float] = None


class XGBoostQuantileTrainer:
    """
    High-performance XGBoost quantile regression trainer.

    Optimized for:
    - 12 CPU cores parallel processing
    - 20GB RAM utilization
    - Fast histogram-based tree building

    Time Complexity: O(Q * N log N) where Q is number of quantiles
    Space Complexity: O(N) for active memory usage
    """

    def __init__(self, config: QuantileTrainerConfig = None, logger: Optional[PipelineLogger] = None):
        self.config = config or QuantileTrainerConfig()
        self.logger = logger or PipelineLogger("XGBoostQuantileTrainer")
        self.memory_optimizer = MemoryOptimizer()
        self._encoders: Dict[str, LabelEncoder] = {}
        self._validate_config()

    def _validate_config(self) -> None:
        """Validate trainer configuration."""
        if not 0 < self.config.chunk_size <= 1000000:
            raise ValueError(f"chunk_size must be between 1 and 1,000,000, got {self.config.chunk_size}")

        if not self.config.quantiles:
            raise ValueError("At least one quantile must be specified")

        for q in self.config.quantiles:
            if not 0 < q < 1:
                raise ValueError(f"Quantile {q} must be between 0 and 1 (exclusive)")

    def train(self, X_train: pd.DataFrame, y_train: pd.Series,
              X_val: Optional[pd.DataFrame] = None, y_val: Optional[pd.Series] = None) -> Dict[float, TrainingResult]:
        """
        Train quantile regression models for all configured quantiles.

        Args:
            X_train: Training features
            y_train: Training target
            X_val: Optional validation features for early stopping
            y_val: Optional validation target for early stopping

        Returns:
            Dictionary mapping quantile to TrainingResult
        """
        self.logger.info(f"Starting XGBoost quantile training for {len(self.config.quantiles)} quantiles")
        self.logger.info(f"Configuration: {self.config.n_jobs} cores, {self.config.max_memory_gb}GB RAM")

        # Encode categorical features if needed
        X_train_encoded, self._encoders = self._encode_categorical_features(X_train)
        X_val_encoded = None
        if X_val is not None:
            X_val_encoded, _ = self._encode_categorical_features(X_val, self._encoders)

        # Pre-create DMatrix objects (memory efficient)
        self.logger.info("Creating DMatrix objects...")
        dtrain = xgb.DMatrix(X_train_encoded.values, label=y_train.values, 
                            feature_names=list(X_train_encoded.columns), nthread=self.config.n_jobs)
        dval = None
        if X_val_encoded is not None:
            dval = xgb.DMatrix(X_val_encoded.values, label=y_val.values,
                              feature_names=list(X_val_encoded.columns), nthread=self.config.n_jobs)

        total_start_time = time.time()
        results = {}

        if self.config.enable_parallel_training and len(self.config.quantiles) > 1:
            # PARALLEL TRAINING for maximum speed
            self.logger.info(f" Training {len(self.config.quantiles)} quantiles in PARALLEL for maximum speed")

            def train_single_quantile(quantile):
                """Train a single quantile model."""
                try:
                    if quantile == 0.05:
                        params_key = 'extreme_low'
                    elif quantile == 0.25:
                        params_key = 'low'
                    elif quantile == 0.5:
                        params_key = 'median'
                    elif quantile == 0.75:
                        params_key = 'high'
                    elif quantile == 0.95:
                        params_key = 'extreme_high'
                    else:
                        params_key = 'median'  # fallback

                    quantile_params = self.config.quantile_params[params_key]
                    self.logger.info(f"Training quantile {quantile} with {params_key} parameters")

                    result = self._train_quantile_with_dmatrix(dtrain, dval, y_val, quantile, quantile_params)
                    self.logger.info(f" Completed quantile {quantile} in {result.training_time_seconds:.1f}s")
                    return quantile, result
                except Exception as e:
                    self.logger.error(f" Failed to train quantile {quantile}: {e}")
                    return quantile, None

            # Use ThreadPoolExecutor for parallel quantile training (XGBoost handles CPU internally)
            from concurrent.futures import ThreadPoolExecutor, as_completed

            with ThreadPoolExecutor(max_workers=min(len(self.config.quantiles), 5)) as executor:  # Max 5 parallel quantiles
                future_to_quantile = {executor.submit(train_single_quantile, q): q for q in self.config.quantiles}

                for future in as_completed(future_to_quantile):
                    quantile, result = future.result()
                    if result is not None:
                        results[quantile] = result
                    else:
                        self.logger.error(f"Training failed for quantile {quantile}")

        else:
            # SEQUENTIAL TRAINING (fallback)
            self.logger.info("Training quantiles sequentially")
            for quantile in self.config.quantiles:
                self.logger.info(f"Training quantile {quantile}")

                if quantile == 0.05:
                    params_key = 'extreme_low'
                elif quantile == 0.25:
                    params_key = 'low'
                elif quantile == 0.5:
                    params_key = 'median'
                elif quantile == 0.75:
                    params_key = 'high'
                elif quantile == 0.95:
                    params_key = 'extreme_high'
                else:
                    params_key = 'median'  # fallback

                quantile_params = self.config.quantile_params[params_key]
                self.logger.info(f"Using {params_key} parameters: depth={quantile_params['max_depth']}, lr={quantile_params['learning_rate']}")

                result = self._train_quantile_with_dmatrix(dtrain, dval, y_val, quantile, quantile_params)
                results[quantile] = result
                self.logger.info(f"Completed quantile {quantile} in {result.training_time_seconds:.1f}s (iter={result.best_iteration})")

                gc.collect()

        total_time = time.time() - total_start_time
        self.logger.info(f" All quantiles trained in {total_time:.1f}s ({'PARALLEL' if self.config.enable_parallel_training else 'SEQUENTIAL'})")

        return results

    def _encode_categorical_features(self, df: pd.DataFrame, encoders: Optional[Dict[str, LabelEncoder]] = None) -> Tuple[pd.DataFrame, Dict[str, LabelEncoder]]:
        """Encode categorical features using LabelEncoder."""
        df_encoded = df.copy()
        if encoders is None:
            encoders = {}

        categorical_cols = df.select_dtypes(include=['category', 'object']).columns

        if len(categorical_cols) > 0:
            for col in categorical_cols:
                if col not in encoders:
                    encoder = LabelEncoder()
                    all_values = df[col].dropna().unique()
                    encoder.fit(all_values)
                    encoders[col] = encoder

                encoder = encoders[col]
                known_categories = set(encoder.classes_)
                df_encoded[col] = df[col].map(lambda x: encoder.transform([x])[0] if x in known_categories else -1)

            df_encoded = df_encoded.astype(np.float32)
            self.logger.info(f"Encoded {len(categorical_cols)} categorical columns")
        else:
            df_encoded = df_encoded.astype(np.float32)

        return df_encoded, encoders

    def _train_quantile_with_dmatrix(self, dtrain: xgb.DMatrix, dval: Optional[xgb.DMatrix],
                                      y_val: Optional[pd.Series], quantile: float,
                                      quantile_params: Dict[str, Any]) -> TrainingResult:
        """Train single quantile model using pre-created DMatrix."""
        start_time = time.time()

        params = self.config.xgb_params.copy()
        params['quantile_alpha'] = quantile

        # Override with quantile-specific parameters
        quantile_overrides = ['max_depth', 'learning_rate', 'subsample', 'colsample_bytree',
                             'min_child_weight', 'gamma', 'num_boost_round', 'early_stopping_rounds']
        for param in quantile_overrides:
            if param in quantile_params:
                params[param] = quantile_params[param]

        num_boost_round = quantile_params['num_boost_round']
        early_stopping_rounds = quantile_params['early_stopping_rounds']

        evals = [(dtrain, 'train')]
        if dval is not None:
            evals.append((dval, 'valid'))

        evals_result = {}
        model = xgb.train(
            params=params,
            dtrain=dtrain,
            num_boost_round=num_boost_round,
            evals=evals,
            early_stopping_rounds=early_stopping_rounds if dval is not None else None,
            evals_result=evals_result,
            verbose_eval=50
        )

        training_time = time.time() - start_time

        best_iteration = model.best_iteration if hasattr(model, 'best_iteration') and model.best_iteration else num_boost_round

        if 'valid' in evals_result and 'quantile' in evals_result['valid']:
            best_score = min(evals_result['valid']['quantile'])
        elif 'train' in evals_result and 'quantile' in evals_result['train']:
            best_score = min(evals_result['train']['quantile'])
        else:
            best_score = 0.0

        validation_score = None
        if dval is not None and y_val is not None:
            val_pred = model.predict(dval)
            validation_score = mean_absolute_error(y_val.values, val_pred)

        return TrainingResult(
            model=model,
            quantile=quantile,
            training_time_seconds=training_time,
            best_iteration=best_iteration,
            best_score=best_score,
            validation_score=validation_score
        )

    def predict(self, models: Dict[float, TrainingResult], X: pd.DataFrame) -> pd.DataFrame:
        """Generate predictions for all quantiles."""
        self.logger.info(f"Generating predictions for {len(models)} quantiles")

        X_encoded, _ = self._encode_categorical_features(X, self._encoders)
        dtest = xgb.DMatrix(X_encoded.values, feature_names=list(X_encoded.columns), nthread=self.config.n_jobs)

        predictions = {}
        for quantile, result in sorted(models.items()):
            pred = result.model.predict(dtest)
            predictions[f'q_{int(quantile*100):02d}'] = pred

        pred_df = pd.DataFrame(predictions, index=X.index)
        pred_df = self._enforce_quantile_ordering(pred_df)

        return pred_df

    def _enforce_quantile_ordering(self, predictions: pd.DataFrame) -> pd.DataFrame:
        """Enforce quantile ordering to prevent quantile crossings."""
        columns = sorted(predictions.columns)

        for i in range(1, len(columns)):
            prev_col = columns[i-1]
            curr_col = columns[i]
            predictions[curr_col] = predictions[[prev_col, curr_col]].max(axis=1)

        return predictions

    def save_models(self, models: Dict[float, TrainingResult], output_dir: Path) -> None:
        """Save trained quantile models to disk."""
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        for quantile, result in models.items():
            model_path = output_dir / f'xgboost_quantile_q_{int(quantile*100):02d}.json'
            result.model.save_model(str(model_path))
            self.logger.info(f"Saved model for quantile {quantile} to {model_path}")

        metadata = {
            'quantiles': list(models.keys()),
            'training_times': {str(q): r.training_time_seconds for q, r in models.items()},
            'best_iterations': {str(q): r.best_iteration for q, r in models.items()},
            'best_scores': {str(q): r.best_score for q, r in models.items()},
            'validation_scores': {str(q): r.validation_score for q, r in models.items() if r.validation_score},
            'config': {
                'n_jobs': self.config.n_jobs,
                'max_memory_gb': self.config.max_memory_gb,
                'xgb_params': self.config.xgb_params
            }
        }

        metadata_path = output_dir / 'training_metadata.json'
        with open(metadata_path, 'w') as f:
            json.dump(metadata, f, indent=2, default=str)

        self.logger.info(f"Saved training metadata to {metadata_path}")

    def load_models(self, model_dir: Path, quantiles: Optional[List[float]] = None) -> Dict[float, xgb.Booster]:
        """Load trained quantile models from disk."""
        model_dir = Path(model_dir)

        if quantiles is None:
            quantiles = self.config.quantiles

        models = {}
        for quantile in quantiles:
            model_path = model_dir / f'xgboost_quantile_q_{int(quantile*100):02d}.json'
            if model_path.exists():
                model = xgb.Booster()
                model.load_model(str(model_path))
                models[quantile] = model
                self.logger.info(f"Loaded model for quantile {quantile}")
            else:
                self.logger.warning(f"Model file not found: {model_path}")

        return models

    def evaluate_models(self, models: Dict[float, TrainingResult],
                       X_test: pd.DataFrame, y_test: pd.Series) -> Dict[str, float]:
        """Evaluate trained quantile models on test data."""
        self.logger.info("Evaluating quantile models on test data")

        predictions = self.predict(models, X_test)

        metrics = {}
        actuals = y_test.values

        for col in predictions.columns:
            pred = predictions[col].values
            quantile = float(col.split('_')[1]) / 100

            mae = mean_absolute_error(actuals, pred)
            mse = mean_squared_error(actuals, pred)
            rmse = np.sqrt(mse)

            metrics.update({
                f'{col}_mae': mae,
                f'{col}_rmse': rmse,
                f'{col}_mse': mse
            })

            coverage = np.mean(actuals <= pred)
            metrics[f'{col}_coverage'] = coverage

        metrics.update({
            'mean_mae': np.mean([v for k, v in metrics.items() if k.endswith('_mae')]),
            'mean_rmse': np.mean([v for k, v in metrics.items() if k.endswith('_rmse')]),
            'mean_coverage': np.mean([v for k, v in metrics.items() if k.endswith('_coverage')]),
            'coverage_90': np.mean([v for k, v in metrics.items() if k.endswith('_coverage') and ('q_05' in k or 'q_95' in k)])
        })

        quantile_cols = [col for col in predictions.columns if col.startswith('q_')]
        if quantile_cols:
            if 'q_50' in predictions.columns:
                median_predictions = predictions['q_50'].values
            else:
                median_predictions = predictions[quantile_cols].median(axis=1).values

            median_r2 = r2_score(actuals, median_predictions)

            y_true_safe = np.where(actuals == 0, 1e-10, actuals)
            abs_pct_errors = np.abs((actuals - median_predictions) / y_true_safe)
            median_mape = np.mean(np.clip(abs_pct_errors, 0, 1.0)) * 100

            metrics.update({
                'median_r2': median_r2,
                'median_mape': median_mape
            })

        return metrics

    def _print_evaluation_summary(self, results: Dict[float, TrainingResult]) -> None:
        """Print comprehensive evaluation summary for all trained quantiles."""
        print("=" * 80)
        print("XGBOOST QUANTILE REGRESSION TRAINING SUMMARY")
        print("=" * 80)

        print(f"{'Quantile':<10} {'Training Time (s)':<18} {'Best Iteration':<15} {'Best Score':<12} {'Val MAE':<10}")
        print("-" * 80)

        total_time = 0
        for quantile, result in sorted(results.items()):
            total_time += result.training_time_seconds
            val_mae_str = f"{result.validation_score:.4f}" if result.validation_score is not None else "N/A"
            print(f"{quantile:<10.2f} {result.training_time_seconds:<18.1f} {result.best_iteration:<15d} {result.best_score:<12.4f} {val_mae_str:<10}")

        print("-" * 80)
        print(f"{'Total Training Time:':<30} {total_time:.1f}s")
        print(f"{'Average Time per Quantile:':<30} {total_time/len(results):.1f}s")
        print(f"{'Memory Usage:':<30} {psutil.virtual_memory().percent:.1f}%")
        print("=" * 80)


def train_xgboost_pipeline(X_train: pd.DataFrame, y_train: pd.Series,
                           X_val: pd.DataFrame = None, y_val: pd.Series = None,
                           config: QuantileTrainerConfig = None) -> Tuple[XGBoostQuantileTrainer, Dict[float, TrainingResult]]:
    """
    Train XGBoost quantile regression pipeline.

    Args:
        X_train: Training features
        y_train: Training target
        X_val: Validation features
        y_val: Validation target
        config: Optional trainer configuration

    Returns:
        Tuple of (trainer instance, trained models dictionary)
    """
    trainer = XGBoostQuantileTrainer(config)
    models = trainer.train(X_train, y_train, X_val, y_val)
    return trainer, models
