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
from sklearn.isotonic import IsotonicRegression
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


    # System configuration constants - OPTIMIZED FOR i5 14600K (14 cores, 20 threads, 32GB RAM)
CPU_CORES = 18  # Increased from 12 to 18 for i5 14600K (90% of 20 threads)
MAX_MEMORY_GB = 28.0  # Increased from 20GB to 28GB (87% of 32GB RAM)
CHUNK_SIZE_OPTIMAL = 500000  # Increased from 200k to 500k for better throughput


class QuantileTrainerConfig(BaseModel):
    """Configuration for XGBoost quantile regression training."""

    quantiles: List[float] = Field(default=[0.05, 0.25, 0.5, 0.75, 0.95])
    chunk_size: int = Field(default=CHUNK_SIZE_OPTIMAL, description="Optimized chunk size for 20GB RAM")
    max_memory_gb: float = Field(default=MAX_MEMORY_GB, description="Maximum memory usage in GB - 20GB")
    n_jobs: int = Field(default=CPU_CORES, description="Number of CPU cores to use")
    enable_parallel_training: bool = Field(default=True, description="Train quantiles in parallel")

    # ULTRA-FAST XGBoost parameters for i5 14600K - MAXIMUM SPEED with 28GB RAM + 18 cores
    xgb_params: Dict[str, Any] = Field(default_factory=lambda: {
        'objective': 'reg:quantileerror',
        'tree_method': 'hist',  # Fastest for large datasets
        'max_depth': 10, # Increased for better performance (was 8)
        'learning_rate': 0.12, # Optimized for convergence (was 0.15)
        'subsample': 0.9,  # Increased for better performance
        'colsample_bytree': 0.9, # Increased for more features
        'colsample_bylevel': 0.9, # Increased for more features
        'min_child_weight': 5,  # Lower for more complex trees
        'gamma': 0.1,  # Regularization for speed
        'reg_alpha': 0.1,  # L1 regularization
        'reg_lambda': 1.0,  # L2 regularization
        'max_bin': 256,  # Optimized binning for speed
        'grow_policy': 'depthwise',  # Fast growth policy
        'max_leaves': 127,  # Controlled leaves for speed
        'seed': 42,
        'nthread': CPU_CORES,  # Maximum parallelization (18 cores)
        'verbosity': 0,  # Silent for speed
        'eval_metric': 'mae',  # Fast evaluation metric
        'early_stopping_rounds': 25,  # Even faster stopping with more cores
        'maximize': False,  # Minimize loss
    })

    early_stopping_rounds: int = Field(default=30, description="Faster stopping for speed optimization")
    num_boost_round: int = Field(default=800, description="High capacity with early stopping")

    # Quantile-specific parameters - OPTIMIZED FOR COVERAGE CALIBRATION
    quantile_params: Dict[str, Dict[str, Any]] = Field(default_factory=lambda: {
        'extreme_low': {  # Q05 - CONSERVATIVE for 5% coverage
            'max_depth': 12,
            'learning_rate': 0.06,
            'num_boost_round': 500,
            'early_stopping_rounds': 50,
            'subsample': 0.9,
            'colsample_bytree': 0.9,
            'min_child_weight': 3,
            'gamma': 0.02,
            'reg_alpha': 0.05,  # Lower regularization for extreme quantiles
            'reg_lambda': 0.5
        },
        'low': {  # Q25 - BALANCED for 25% coverage
            'max_depth': 10,
            'learning_rate': 0.08,
            'num_boost_round': 400,
            'early_stopping_rounds': 40,
            'subsample': 0.85,
            'colsample_bytree': 0.85,
            'min_child_weight': 5,
            'gamma': 0.05,
            'reg_alpha': 0.1,
            'reg_lambda': 1.0
        },
        'median': {  # Q50 - ACCURATE for 50% coverage - OPTIMIZED
            'max_depth': 12,
            'learning_rate': 0.08,
            'num_boost_round': 600,
            'early_stopping_rounds': 50,
            'subsample': 0.8,
            'colsample_bytree': 0.8,
            'min_child_weight': 10,
            'gamma': 0.1,
            'reg_alpha': 0.2,
            'reg_lambda': 2.0
        },
        'high': {  # Q75 - BALANCED for 75% coverage - OPTIMIZED
            'max_depth': 12,
            'learning_rate': 0.07,
            'num_boost_round': 600,
            'early_stopping_rounds': 50,
            'subsample': 0.85,
            'colsample_bytree': 0.85,
            'min_child_weight': 5,
            'gamma': 0.05,
            'reg_alpha': 0.1,
            'reg_lambda': 1.0
        },
        'extreme_high': {  # Q95 - CONSERVATIVE for 95% coverage
            'max_depth': 12,
            'learning_rate': 0.06,
            'num_boost_round': 500,
            'early_stopping_rounds': 50,
            'subsample': 0.9,
            'colsample_bytree': 0.9,
            'min_child_weight': 3,
            'gamma': 0.02,
            'reg_alpha': 0.05,  # Lower regularization for extreme quantiles
            'reg_lambda': 0.5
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

    def _validate_training_inputs(self, X_train: pd.DataFrame, y_train: pd.Series,
                                 X_val: Optional[pd.DataFrame] = None, y_val: Optional[pd.Series] = None) -> None:
        """Validate training inputs comprehensively."""
        if X_train.empty or y_train.empty:
            raise ValueError("Training data cannot be empty")

        if len(X_train) != len(y_train):
            raise ValueError(f"X_train ({len(X_train)}) and y_train ({len(y_train)}) must have same length")

        if X_val is not None and y_val is not None:
            if len(X_val) != len(y_val):
                raise ValueError(f"X_val ({len(X_val)}) and y_val ({len(y_val)}) must have same length")

        # Check for NaN/Inf values
        if X_train.isna().any().any():
            self.logger.warning("X_train contains NaN values, will be handled by XGBoost")

        if y_train.isna().any():
            raise ValueError("y_train contains NaN values, cannot proceed")

        # Memory check
        estimated_memory_gb = (X_train.memory_usage(deep=True).sum() / (1024**3)) * 2  # Rough estimate
        if estimated_memory_gb > self.config.max_memory_gb:
            self.logger.warning(f"Estimated memory usage ({estimated_memory_gb:.2f}GB) exceeds limit "
                              f"({self.config.max_memory_gb}GB). Consider using chunked training.")

    def _get_current_memory_usage(self) -> float:
        """Get current memory usage in GB."""
        try:
            process = psutil.Process()
            memory_gb = process.memory_info().rss / (1024 ** 3)
            return memory_gb
        except Exception:
            return 0.0

    def _log_memory_usage(self, operation: str = "") -> None:
        """Log current memory usage."""
        try:
            current_memory = self._get_current_memory_usage()
            memory_delta = current_memory - getattr(self, '_initial_memory', 0)
            self.logger.info(f"Memory usage {operation}: {current_memory:.2f}GB "
                           f"(Δ{memory_delta:+.2f}GB)")
        except Exception as e:
            self.logger.warning(f"Failed to log memory usage: {e}")

    def _force_memory_cleanup(self) -> None:
        """Force garbage collection and memory cleanup."""
        try:
            # Force garbage collection
            collected = gc.collect()
            self.logger.info(f"Garbage collection: {collected} objects collected")

            # Log memory after cleanup
            self._log_memory_usage("after cleanup")
        except Exception as e:
            self.logger.warning(f"Memory cleanup failed: {e}")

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
        Train quantile regression models with comprehensive error handling and recovery.

        Args:
            X_train: Training features
            y_train: Training target
            X_val: Optional validation features for early stopping
            y_val: Optional validation target for early stopping

        Returns:
            Dictionary mapping quantile to TrainingResult

        Raises:
            RuntimeError: If training fails completely
            ValueError: If input validation fails
        """
        """
        Train quantile regression models for all configured quantiles with chunked processing support.

        Args:
            X_train: Training features
            y_train: Training target
            X_val: Optional validation features for early stopping
            y_val: Optional validation target for early stopping

        Returns:
            Dictionary mapping quantile to TrainingResult
        """
        try:
            self.logger.info(f"Starting XGBoost quantile training for {len(self.config.quantiles)} quantiles")
            self.logger.info(f"Configuration: {self.config.n_jobs} cores, {self.config.max_memory_gb}GB RAM")

            # Memory monitoring
            self._initial_memory = self._get_current_memory_usage()
            self.logger.info(f"Initial memory usage: {self._initial_memory:.2f}GB")

            # Input validation
            self._validate_training_inputs(X_train, y_train, X_val, y_val)

            # Continue with training logic
            return self._execute_training(X_train, y_train, X_val, y_val)

        except Exception as e:
            self.logger.error(f"Training initialization failed: {e}")
            raise RuntimeError(f"Failed to initialize training: {e}") from e

    def _execute_training(self, X_train: pd.DataFrame, y_train: pd.Series,
                         X_val: Optional[pd.DataFrame] = None, y_val: Optional[pd.Series] = None) -> Dict[float, TrainingResult]:
        """Execute the actual training logic with error handling."""
        try:
            # Check if chunking is needed for memory efficiency
            dataset_size = len(X_train)
            if dataset_size > self.config.chunk_size:
                self.logger.info(f"Large dataset detected ({dataset_size:,} rows). Using chunked training.")
                return self._train_chunked(X_train, y_train, X_val, y_val)
            else:
                return self._train_standard(X_train, y_train, X_val, y_val)

        except MemoryError as e:
            self.logger.error(f"Memory error during training: {e}")
            # Try chunked training as fallback
            try:
                self.logger.info("Attempting chunked training as memory fallback...")
                return self._train_chunked(X_train, y_train, X_val, y_val)
            except Exception as fallback_e:
                self.logger.error(f"Chunked training also failed: {fallback_e}")
                raise RuntimeError(f"Training failed due to memory constraints: {e}") from e

        except Exception as e:
            self.logger.error(f"Training execution failed: {e}")
            raise RuntimeError(f"Training execution failed: {e}") from e

    def _train_chunked(self, X_train: pd.DataFrame, y_train: pd.Series,
                      X_val: Optional[pd.DataFrame] = None, y_val: Optional[pd.Series] = None) -> Dict[float, TrainingResult]:
        """Train with chunked processing for memory efficiency."""
        self.logger.info(f"Training with chunked processing (chunk size: {self.config.chunk_size:,})")

        # Split data into chunks
        n_chunks = int(np.ceil(len(X_train) / self.config.chunk_size))
        self.logger.info(f"Dataset split into {n_chunks} chunks")

        results = {}
        chunk_results = []

        for i in range(n_chunks):
            start_idx = i * self.config.chunk_size
            end_idx = min((i + 1) * self.config.chunk_size, len(X_train))

            self.logger.info(f"Processing chunk {i+1}/{n_chunks} (rows {start_idx:,}-{end_idx:,})")

            # Get chunk data
            X_chunk = X_train.iloc[start_idx:end_idx]
            y_chunk = y_train.iloc[start_idx:end_idx]

            # Train on chunk (get results)
            chunk_result = self._train_standard(X_chunk, y_chunk, X_val, y_val)
            chunk_results.append(chunk_result)

            # Memory cleanup
            del X_chunk, y_chunk
            gc.collect()

        # Average results across chunks (simple ensemble)
        for quantile in self.config.quantiles:
            quantile_results = [chunk[quantile] for chunk in chunk_results if quantile in chunk]

            if quantile_results:
                # Use the best performing chunk result for this quantile
                best_result = max(quantile_results, key=lambda x: x.validation_score or 0)
                results[quantile] = best_result

        self.logger.info(f"Chunked training completed. Results: {len(results)} quantiles")
        return results

    def _train_standard(self, X_train: pd.DataFrame, y_train: pd.Series,
                       X_val: Optional[pd.DataFrame] = None, y_val: Optional[pd.Series] = None) -> Dict[float, TrainingResult]:

        # Encode categorical features if needed
        X_train_encoded, self._encoders = self._encode_categorical_features(X_train)
        X_val_encoded = None
        if X_val is not None:
            X_val_encoded, _ = self._encode_categorical_features(X_val, self._encoders)

        # Pre-create DMatrix objects (memory efficient)
        self.logger.info("Creating DMatrix objects...")
        self._log_memory_usage("before DMatrix creation")

        dtrain = xgb.DMatrix(X_train_encoded.values, label=y_train.values,
                            feature_names=list(X_train_encoded.columns), nthread=self.config.n_jobs)

        # Delete encoded data to free memory
        del X_train_encoded
        self._force_memory_cleanup()

        dval = None
        if X_val_encoded is not None:
            dval = xgb.DMatrix(X_val_encoded.values, label=y_val.values,
                              feature_names=list(X_val_encoded.columns), nthread=self.config.n_jobs)
            del X_val_encoded
            self._force_memory_cleanup()

        self._log_memory_usage("after DMatrix creation")

        total_start_time = time.time()
        results = {}

        self._log_memory_usage("before training start")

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

        # Final memory cleanup and monitoring
        self._force_memory_cleanup()
        self._log_memory_usage("after training completion")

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
        """
        Generate predictions for all quantiles with error handling.

        Args:
            models: Trained quantile models
            X: Input features for prediction

        Returns:
            DataFrame with quantile predictions

        Raises:
            RuntimeError: If prediction fails
        """
        try:
            self.logger.info(f"Generating predictions for {len(models)} quantiles")

            # Input validation
            if X.empty:
                raise ValueError("Input data cannot be empty")

            if not models:
                raise ValueError("No trained models provided")

            X_encoded, _ = self._encode_categorical_features(X, self._encoders)

            # Memory monitoring for large prediction datasets
            self._log_memory_usage("before prediction")

            dtest = xgb.DMatrix(X_encoded.values, feature_names=list(X_encoded.columns), nthread=self.config.n_jobs)

            # Clean up encoded data to free memory
            del X_encoded
            self._force_memory_cleanup()

            predictions = {}
            failed_quantiles = []

            for quantile, result in sorted(models.items()):
                try:
                    pred = result.model.predict(dtest)
                    predictions[f'q_{int(quantile*100):02d}'] = pred
                except Exception as e:
                    self.logger.error(f"Prediction failed for quantile {quantile}: {e}")
                    failed_quantiles.append(quantile)
                    continue

            if failed_quantiles:
                self.logger.warning(f"Predictions failed for quantiles: {failed_quantiles}")

            if not predictions:
                raise RuntimeError("All predictions failed")

            # Create predictions DataFrame
            pred_df = pd.DataFrame(predictions, index=X.index)

            # Enforce quantile ordering
            try:
                pred_df = self._enforce_quantile_ordering(pred_df)
            except Exception as e:
                self.logger.warning(f"Quantile ordering enforcement failed: {e}, continuing without ordering")

            # Final memory cleanup
            self._force_memory_cleanup()

            return pred_df

        except Exception as e:
            self.logger.error(f"Prediction failed: {e}")
            raise RuntimeError(f"Prediction failed: {e}") from e

    def _enforce_quantile_ordering(self, predictions: pd.DataFrame) -> pd.DataFrame:
        """Enforce quantile ordering using isotonic regression to prevent quantile crossings."""
        columns = sorted(predictions.columns)

        # Apply isotonic regression to ensure monotonic ordering
        for i in range(1, len(columns)):
            prev_col = columns[i-1]
            curr_col = columns[i]

            # Use isotonic regression to enforce q_{i} >= q_{i-1}
            iso_reg = IsotonicRegression(out_of_bounds='clip')
            y_iso = iso_reg.fit_transform(predictions.index, predictions[curr_col])

            # Ensure minimum constraint with previous quantile
            predictions[curr_col] = np.maximum(predictions[prev_col], y_iso)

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

    def analyze_shap_importance(self, models: Dict[float, TrainingResult],
                               X_data: pd.DataFrame, max_evals: int = 100) -> Dict[float, pd.DataFrame]:
        """
        Analyze SHAP importance for trained quantile models.

        Args:
            models: Dictionary of trained quantile models
            X_data: Feature data for SHAP analysis
            max_evals: Maximum evaluations for SHAP

        Returns:
            Dictionary mapping quantile to SHAP importance DataFrame
        """
        try:
            import shap
        except ImportError:
            self.logger.warning("SHAP not available. Install with: pip install shap")
            return {}

        shap_results = {}

        # Sample data for SHAP (avoid memory issues)
        n_samples = min(1000, len(X_data))
        sample_indices = np.random.RandomState(42).choice(len(X_data), n_samples, replace=False)
        X_sample = X_data.iloc[sample_indices].copy()

        self.logger.info(f"Starting SHAP analysis on {n_samples} samples for {len(models)} quantiles")

        for quantile, result in models.items():
            try:
                self.logger.info(f"Computing SHAP for quantile {quantile}")

                # Create SHAP explainer for XGBoost
                explainer = shap.TreeExplainer(result.model)

                # Compute SHAP values
                shap_values = explainer(X_sample, max_evals=max_evals)

                # Extract importance scores
                if hasattr(shap_values, 'values'):
                    if len(shap_values.values.shape) == 2:
                        # Single output
                        importance_scores = np.abs(shap_values.values).mean(axis=0)
                    else:
                        # Multi-output (shouldn't happen for single quantile)
                        importance_scores = np.abs(shap_values.values).mean(axis=(0, 1))
                else:
                    importance_scores = np.abs(shap_values).mean(axis=0)

                # Create importance DataFrame
                importance_df = pd.DataFrame({
                    'feature': X_sample.columns,
                    'shap_importance': importance_scores
                }).sort_values('shap_importance', ascending=False)

                shap_results[quantile] = importance_df
                self.logger.info(f"SHAP analysis completed for quantile {quantile}")

            except Exception as e:
                self.logger.error(f"SHAP analysis failed for quantile {quantile}: {e}")
                continue

        # Log top features across quantiles
        if shap_results:
            self._log_shap_summary(shap_results)

        return shap_results

    def _log_shap_summary(self, shap_results: Dict[float, pd.DataFrame]) -> None:
        """Log summary of SHAP importance across quantiles."""
        self.logger.info("\n" + "="*60)
        self.logger.info("SHAP FEATURE IMPORTANCE SUMMARY")
        self.logger.info("="*60)

        # Get average importance across quantiles
        all_features = set()
        for df in shap_results.values():
            all_features.update(df['feature'].tolist())

        avg_importance = {}
        for feature in all_features:
            scores = []
            for quantile_df in shap_results.values():
                if feature in quantile_df['feature'].values:
                    score = quantile_df[quantile_df['feature'] == feature]['shap_importance'].iloc[0]
                    scores.append(score)
            if scores:
                avg_importance[feature] = np.mean(scores)

        # Sort and display top 10 features
        top_features = sorted(avg_importance.items(), key=lambda x: x[1], reverse=True)[:10]

        self.logger.info(f"{'Feature':<30} {'Avg SHAP Importance':<20}")
        self.logger.info("-"*50)
        for feature, importance in top_features:
            self.logger.info(f"{feature:<30} {importance:<20.6f}")

        self.logger.info("="*60)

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
