"""
LightGBM Quantile Regression Trainer for Datastorm 2025

This module provides quantile regression training capabilities using LightGBM,
optimized for memory-efficient training with large datasets through chunking.

Time Complexity: O(N log N) for training, O(N) for prediction
Space Complexity: O(N) for data storage, O(M) for model storage where M is number of trees
"""

from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any, Union, Final
import time
import numpy as np
import pandas as pd
import lightgbm as lgb
from sklearn.metrics import mean_absolute_error, mean_squared_error
import gc
import psutil
import os
from dataclasses import dataclass
from pydantic import BaseModel, Field

try:
    from ..utils.logger import PipelineLogger
    from ..utils.memory_optimizer import MemoryOptimizer
except ImportError:
    # Fallback for standalone usage
    import logging
    class PipelineLogger:
        def __init__(self, name):
            self.logger = logging.getLogger(name)
        def info(self, msg): self.logger.info(msg)
        def warning(self, msg): self.logger.warning(msg)
        def error(self, msg): self.logger.error(msg)

    class MemoryOptimizer:
        pass


class QuantileTrainerConfig(BaseModel):
    """Configuration for quantile regression training."""

    quantiles: List[float] = Field(default=[0.05, 0.25, 0.5, 0.75, 0.95])
    chunk_size: int = Field(default=100000, description="Chunk size for memory-efficient training")
    max_memory_gb: float = Field(default=20.0, description="Maximum memory usage in GB")

    # Optimized LightGBM parameters for 12 cores
    lgb_params: Dict[str, Any] = Field(default_factory=lambda: {
        'objective': 'quantile',
        'metric': 'quantile',
        'boosting_type': 'gbdt',
        'num_leaves': 127,  # Increased for better performance
        'max_depth': 8,  # Optimized depth
        'learning_rate': 0.15,  # Faster learning
        'feature_fraction': 0.9,
        'bagging_fraction': 0.9,  # Increased for stability
        'bagging_freq': 5,
        'verbose': -1,
        'seed': 42,
        'n_jobs': 12,  # Use all 12 cores
        'num_threads': 12  # Explicit thread count
    })

    early_stopping_rounds: int = Field(default=50)
    num_boost_round: int = Field(default=1000)

    # Quantile-specific parameters for better calibration
    quantile_params: Dict[str, Dict[str, Any]] = Field(default_factory=lambda: {
        'extreme': {  # Q05, Q95 - need more complexity for tail calibration
            'num_leaves': 255,
            'max_depth': 12,
            'learning_rate': 0.1,
            'num_boost_round': 1500,
            'early_stopping_rounds': 75
        },
        'middle': {  # Q25, Q75 - balanced parameters
            'num_leaves': 127,
            'max_depth': 8,
            'learning_rate': 0.15,
            'num_boost_round': 1000,
            'early_stopping_rounds': 50
        },
        'median': {  # Q50 - can be simpler
            'num_leaves': 63,
            'max_depth': 6,
            'learning_rate': 0.2,
            'num_boost_round': 800,
            'early_stopping_rounds': 40
        }
    })


@dataclass
class TrainingResult:
    """Result container for training outcomes."""
    model: lgb.Booster
    quantile: float
    training_time_seconds: float
    best_iteration: int
    best_score: float
    validation_score: Optional[float] = None


class LightGBMQuantileTrainer:
    """
    Memory-efficient LightGBM quantile regression trainer with chunking support.

    Supports training multiple quantiles simultaneously and handles large datasets
    through memory-optimized chunked training.

    Time Complexity: O(Q * N log N) where Q is number of quantiles
    Space Complexity: O(min(N, chunk_size)) for active memory usage
    """

    def __init__(self, config: QuantileTrainerConfig, logger: Optional[PipelineLogger] = None):
        self.config = config
        self.logger = logger or PipelineLogger("LightGBMQuantileTrainer")
        self.memory_optimizer = MemoryOptimizer()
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

        Time Complexity: O(Q * N log N) where Q is number of quantiles
        Space Complexity: O(min(N, chunk_size)) active memory
        """
        self.logger.info(f"Starting quantile training for {len(self.config.quantiles)} quantiles")

        # Encode categorical features if needed
        X_train_encoded, encoders = self._encode_categorical_features(X_train)
        X_val_encoded = None
        if X_val is not None:
            X_val_encoded, _ = self._encode_categorical_features(X_val, encoders)

        # Check if chunking is needed
        train_memory_mb = self._estimate_memory_usage(X_train_encoded)
        needs_chunking = train_memory_mb > self.config.max_memory_gb * 1024

        results = {}
        total_start_time = time.time()

        for quantile in self.config.quantiles:
            self.logger.info(f"Training quantile {quantile}")

            # Select quantile-specific parameters for better calibration
            if quantile in [0.05, 0.95]:
                params_key = 'extreme'
            elif quantile in [0.25, 0.75]:
                params_key = 'middle'
            else:  # 0.5
                params_key = 'median'

            quantile_params = self.config.quantile_params[params_key]
            self.logger.info(f"Using {params_key} parameters: leaves={quantile_params['num_leaves']}, depth={quantile_params['max_depth']}")

            if needs_chunking:
                result = self._train_with_chunking(X_train_encoded, y_train, X_val_encoded, y_val, quantile, quantile_params)
            else:
                result = self._train_standard(X_train_encoded, y_train, X_val_encoded, y_val, quantile, quantile_params)

            results[quantile] = result
            self.logger.info(f"Completed quantile {quantile} in {result.training_time_seconds:.1f}s")

            # Memory cleanup
            gc.collect()

        total_time = time.time() - total_start_time
        self.logger.info(f"All quantiles trained in {total_time:.1f}s")

        return results

    def _estimate_memory_usage(self, df: pd.DataFrame) -> float:
        """Estimate memory usage of DataFrame in MB."""
        return df.memory_usage(deep=True).sum() / (1024 * 1024)

    def _encode_categorical_features(self, df: pd.DataFrame, encoders: Optional[Dict[str, LabelEncoder]] = None) -> Tuple[pd.DataFrame, Dict[str, LabelEncoder]]:
        """
        Encode categorical features using LabelEncoder.

        Args:
            df: DataFrame to encode
            encoders: Existing encoders to reuse (for consistent encoding)

        Returns:
            Tuple of (encoded DataFrame, encoders dictionary)
        """
        df_encoded = df.copy()
        if encoders is None:
            encoders = {}

        # Find categorical columns
        categorical_cols = df.select_dtypes(include=['category', 'object']).columns

        if len(categorical_cols) > 0:
            from sklearn.preprocessing import LabelEncoder

            for col in categorical_cols:
                if col not in encoders:
                    # Create new encoder
                    encoder = LabelEncoder()
                    # Fit on all unique values
                    all_values = df[col].dropna().unique()
                    encoder.fit(all_values)
                    encoders[col] = encoder

                # Transform using existing encoder
                encoder = encoders[col]
                # Handle unknown categories by assigning them a new label
                known_categories = set(encoder.classes_)
                df_encoded[col] = df[col].map(lambda x: encoder.transform([x])[0] if x in known_categories else -1)

            # Convert to float32 for LightGBM
            df_encoded = df_encoded.astype(np.float32)

            self.logger.info(f"Encoded {len(categorical_cols)} categorical columns")
        else:
            # Ensure numeric types
            df_encoded = df_encoded.astype(np.float32)

        return df_encoded, encoders

    def _train_standard(self, X_train: pd.DataFrame, y_train: pd.Series,
                       X_val: Optional[pd.DataFrame], y_val: Optional[pd.Series],
                       quantile: float, quantile_params: Optional[Dict[str, Any]] = None) -> TrainingResult:
        """
        Train single quantile model using standard LightGBM training.

        Args:
            X_train: Training features
            y_train: Training target
            X_val: Validation features for early stopping
            y_val: Validation target for early stopping
            quantile: Quantile to train (0 < quantile < 1)

        Returns:
            TrainingResult with trained model and metrics

        Time Complexity: O(N log N)
        Space Complexity: O(N) for dataset creation
        """
        start_time = time.time()

        # Prepare LightGBM datasets
        train_data = lgb.Dataset(X_train.values, label=y_train.values)

        # Configure quantile-specific parameters
        params = self.config.lgb_params.copy()
        params['alpha'] = quantile

        # Override with quantile-specific parameters if provided
        if quantile_params:
            params.update({
                'num_leaves': quantile_params['num_leaves'],
                'max_depth': quantile_params['max_depth'],
                'learning_rate': quantile_params['learning_rate']
            })
            num_boost_round = quantile_params['num_boost_round']
            early_stopping_rounds = quantile_params['early_stopping_rounds']
        else:
            num_boost_round = self.config.num_boost_round
            early_stopping_rounds = self.config.early_stopping_rounds

        # Validation data for early stopping
        valid_sets = [train_data]
        valid_names = ['train']
        callbacks = []

        if X_val is not None and y_val is not None:
            val_data = lgb.Dataset(X_val.values, label=y_val.values, reference=train_data)
            valid_sets.append(val_data)
            valid_names.append('valid')

            # Early stopping callback
            callbacks.append(lgb.early_stopping(early_stopping_rounds))
            callbacks.append(lgb.log_evaluation(period=100))

        # Train model
        model = lgb.train(
            params=params,
            train_set=train_data,
            num_boost_round=num_boost_round,
            valid_sets=valid_sets,
            valid_names=valid_names,
            callbacks=callbacks
        )

        training_time = time.time() - start_time

        # Get best iteration and score
        best_iteration = model.best_iteration or self.config.num_boost_round
        best_score = model.best_score.get('valid', {}).get('quantile', model.best_score.get('train', {}).get('quantile', 0.0))

        # Validation score if available
        validation_score = None
        if X_val is not None and y_val is not None:
            val_pred = model.predict(X_val.values)
            validation_score = mean_absolute_error(y_val.values, val_pred)

        return TrainingResult(
            model=model,
            quantile=quantile,
            training_time_seconds=training_time,
            best_iteration=best_iteration,
            best_score=best_score,
            validation_score=validation_score
        )

    def _train_with_chunking(self, X_train: pd.DataFrame, y_train: pd.Series,
                           X_val: Optional[pd.DataFrame], y_val: Optional[pd.Series],
                           quantile: float, quantile_params: Optional[Dict[str, Any]] = None) -> TrainingResult:
        """
        Train quantile model using memory-efficient chunked training.

        Uses incremental learning to train one model on all data chunks sequentially,
        ensuring the final model sees all training data while maintaining memory efficiency.

        Args:
            X_train: Training features
            y_train: Training target
            X_val: Validation features for early stopping
            y_val: Validation target for early stopping
            quantile: Quantile to train

        Returns:
            TrainingResult with trained model and metrics

        Time Complexity: O(N log N) with reduced memory usage
        Space Complexity: O(chunk_size) active memory
        """
        start_time = time.time()
        self.logger.info(f"Using incremental chunked training for quantile {quantile}")

        # Configure parameters
        params = self.config.lgb_params.copy()
        params['alpha'] = quantile

        # Override with quantile-specific parameters if provided
        if quantile_params:
            params.update({
                'num_leaves': quantile_params['num_leaves'],
                'max_depth': quantile_params['max_depth'],
                'learning_rate': quantile_params['learning_rate']
            })
            chunk_boost_rounds = quantile_params['num_boost_round'] // 10  # Fewer rounds per chunk
            early_stopping_rounds = quantile_params['early_stopping_rounds']
        else:
            chunk_boost_rounds = self.config.num_boost_round // 10
            early_stopping_rounds = self.config.early_stopping_rounds

        # Split data into chunks
        n_samples = len(X_train)
        n_chunks = (n_samples + self.config.chunk_size - 1) // self.config.chunk_size

        # Track metrics across chunks
        total_iterations = 0
        best_overall_score = float('inf')
        final_model = None

        self.logger.info(f"Training on {n_chunks} chunks of ~{self.config.chunk_size} samples each")

        for chunk_idx in range(n_chunks):
            start_idx = chunk_idx * self.config.chunk_size
            end_idx = min(start_idx + self.config.chunk_size, n_samples)

            # Prepare chunk data
            X_chunk = X_train.iloc[start_idx:end_idx]
            y_chunk = y_train.iloc[start_idx:end_idx]
            chunk_data = lgb.Dataset(X_chunk.values, label=y_chunk.values)

            # Setup validation for this chunk
            valid_sets = [chunk_data]
            valid_names = [f'chunk_{chunk_idx + 1}']
            callbacks = []

            if X_val is not None and y_val is not None:
                val_data = lgb.Dataset(X_val.values, label=y_val.values, reference=chunk_data)
                valid_sets.append(val_data)
                valid_names.append('validation')
                callbacks.append(lgb.early_stopping(self.config.early_stopping_rounds))

            # Determine training rounds for this chunk
            # First chunk gets full training, subsequent chunks get fewer rounds
            if chunk_idx == 0:
                num_rounds = self.config.num_boost_round
            else:
                num_rounds = max(10, self.config.num_boost_round // n_chunks)

            # Train this chunk (continue from previous model if it exists)
            chunk_start_time = time.time()
            model = lgb.train(
                params=params,
                train_set=chunk_data,
                num_boost_round=num_rounds,
                valid_sets=valid_sets,
                valid_names=valid_names,
                callbacks=callbacks,
                init_model=final_model  # Continue training from previous model
            )
            chunk_time = time.time() - chunk_start_time

            # Update final model
            final_model = model

            # Track best score
            if X_val is not None and y_val is not None:
                current_score = model.best_score.get('validation', {}).get('quantile', float('inf'))
            else:
                current_score = model.best_score.get(f'chunk_{chunk_idx + 1}', {}).get('quantile', float('inf'))

            best_overall_score = min(best_overall_score, current_score)
            total_iterations += model.best_iteration or num_rounds

            self.logger.info(f"Chunk {chunk_idx + 1}/{n_chunks}: {len(X_chunk)} samples, "
                           f"{chunk_time:.1f}s, best_score={current_score:.4f}")

            # Memory cleanup
            del chunk_data
            if X_val is not None and y_val is not None:
                del val_data
            gc.collect()

        training_time = time.time() - start_time

        # Calculate validation score on full validation set if available
        validation_score = None
        if X_val is not None and y_val is not None and final_model is not None:
            val_pred = final_model.predict(X_val.values)
            validation_score = mean_absolute_error(y_val.values, val_pred)

        self.logger.info(f"Completed chunked training: {training_time:.1f}s total, "
                        f"{total_iterations} total iterations")

        return TrainingResult(
            model=final_model,
            quantile=quantile,
            training_time_seconds=training_time,
            best_iteration=total_iterations,
            best_score=best_overall_score,
            validation_score=validation_score
        )

    def _train_single_chunk(self, X_chunk: pd.DataFrame, y_chunk: pd.Series,
                          X_val: Optional[pd.DataFrame], y_val: Optional[pd.Series],
                          quantile: float, chunk_id: str) -> TrainingResult:
        """
        Train model on a single data chunk.

        Args:
            X_chunk: Chunk of training features
            y_chunk: Chunk of training target
            X_val: Validation features
            y_val: Validation target
            quantile: Quantile to train
            chunk_id: Identifier for this chunk

        Returns:
            TrainingResult for this chunk

        Time Complexity: O(chunk_size log chunk_size)
        Space Complexity: O(chunk_size)
        """
        chunk_start_time = time.time()

        # Prepare chunk dataset
        chunk_data = lgb.Dataset(X_chunk.values, label=y_chunk.values)

        # Configure parameters
        params = self.config.lgb_params.copy()
        params['alpha'] = quantile

        # Validation setup
        valid_sets = [chunk_data]
        valid_names = [f'chunk_{chunk_id}']
        callbacks = []

        if X_val is not None and y_val is not None:
            val_data = lgb.Dataset(X_val.values, label=y_val.values, reference=chunk_data)
            valid_sets.append(val_data)
            valid_names.append('valid')
            callbacks.append(lgb.early_stopping(self.config.early_stopping_rounds))

        # Train chunk model
        model = lgb.train(
            params=params,
            train_set=chunk_data,
            num_boost_round=self.config.num_boost_round // 2,  # Reduced for chunks
            valid_sets=valid_sets,
            valid_names=valid_names,
            callbacks=callbacks
        )

        training_time = time.time() - chunk_start_time

        # Get metrics
        best_iteration = model.best_iteration or (self.config.num_boost_round // 2)
        best_score = model.best_score.get('valid', {}).get('quantile',
                                                          model.best_score.get(f'chunk_{chunk_id}', {}).get('quantile', 0.0))

        validation_score = None
        if X_val is not None and y_val is not None:
            val_pred = model.predict(X_val.values)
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
        Generate predictions for all quantiles.

        Args:
            models: Dictionary of trained quantile models
            X: Features for prediction

        Returns:
            DataFrame with quantile predictions as columns

        Time Complexity: O(Q * M) where Q is quantiles, M is samples
        Space Complexity: O(Q * M)
        """
        self.logger.info(f"Generating predictions for {len(models)} quantiles")

        # Encode categorical features using the same logic as training
        X_encoded, _ = self._encode_categorical_features(X)

        predictions = {}
        for quantile, result in models.items():
            pred = result.model.predict(X_encoded.values)
            predictions[f'q_{int(quantile*100):02d}'] = pred

        return pd.DataFrame(predictions, index=X.index)

    def save_models(self, models: Dict[float, TrainingResult], output_dir: Path) -> None:
        """
        Save trained quantile models to disk.

        Args:
            models: Dictionary of trained models
            output_dir: Directory to save models

        Time Complexity: O(Q * M) where M is model size
        Space Complexity: O(Q * M) disk space
        """
        output_dir.mkdir(parents=True, exist_ok=True)

        for quantile, result in models.items():
            model_path = output_dir / f'lightgbm_quantile_q_{int(quantile*100):02d}.pkl'
            result.model.save_model(str(model_path))
            self.logger.info(f"Saved model for quantile {quantile} to {model_path}")

    def load_models(self, model_dir: Path, quantiles: Optional[List[float]] = None) -> Dict[float, lgb.Booster]:
        """
        Load trained quantile models from disk.

        Args:
            model_dir: Directory containing saved models
            quantiles: Specific quantiles to load (default: all available)

        Returns:
            Dictionary mapping quantile to loaded model

        Time Complexity: O(Q * M) loading time
        Space Complexity: O(Q * M) memory usage
        """
        if quantiles is None:
            quantiles = self.config.quantiles

        models = {}
        for quantile in quantiles:
            model_path = model_dir / f'lightgbm_quantile_q_{int(quantile*100):02d}.pkl'
            if model_path.exists():
                model = lgb.Booster(model_file=str(model_path))
                models[quantile] = model
                self.logger.info(f"Loaded model for quantile {quantile}")
            else:
                self.logger.warning(f"Model file not found: {model_path}")

        return models

    def _print_evaluation_summary(self, results: Dict[float, TrainingResult]) -> None:
        """
        Print comprehensive evaluation summary for all trained quantiles.

        Args:
            results: Dictionary of training results by quantile
        """
        self.logger.info("=" * 80)
        self.logger.info("LIGHTGBM QUANTILE REGRESSION TRAINING SUMMARY")
        self.logger.info("=" * 80)

        self.logger.info(f"{'Quantile':<10} {'Training Time (s)':<18} {'Best Iteration':<15} {'Best Score':<12} {'Val MAE':<10}")
        self.logger.info("-" * 80)

        total_time = 0
        for quantile, result in sorted(results.items()):
            total_time += result.training_time_seconds
            val_mae_str = f"{result.validation_score:.4f}" if result.validation_score is not None else "N/A"
            self.logger.info(f"{quantile:<10.2f} {result.training_time_seconds:<18.1f} {result.best_iteration:<15d} {result.best_score:<12.4f} {val_mae_str:<10}")

        self.logger.info("-" * 80)
        self.logger.info(f"{'Total Training Time:':<30} {total_time:.1f}s")
        self.logger.info(f"{'Average Time per Quantile:':<30} {total_time/len(results):.1f}s")
        self.logger.info(f"{'Memory Usage:':<30} {psutil.virtual_memory().percent:.1f}%")
        self.logger.info("=" * 80)

    def evaluate_models(self, models: Dict[float, TrainingResult],
                       X_test: pd.DataFrame, y_test: pd.Series) -> Dict[str, float]:
        """
        Evaluate trained quantile models on test data.

        Args:
            models: Dictionary of trained models
            X_test: Test features
            y_test: Test target

        Returns:
            Dictionary of evaluation metrics

        Time Complexity: O(Q * M) where Q is quantiles, M is test samples
        Space Complexity: O(Q * M)
        """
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

            # Coverage for quantile predictions
            # Coverage measures what proportion of actuals fall at or below the quantile prediction
            coverage = np.mean(actuals <= pred)
            metrics[f'{col}_coverage'] = coverage

        # Overall metrics
        metrics.update({
            'mean_mae': np.mean([v for k, v in metrics.items() if k.endswith('_mae')]),
            'mean_rmse': np.mean([v for k, v in metrics.items() if k.endswith('_rmse')]),
            'mean_coverage': np.mean([v for k, v in metrics.items() if k.endswith('_coverage')]),
            'coverage_90': np.mean([v for k, v in metrics.items() if k.endswith('_coverage') and ('q_05' in k or 'q_95' in k)])  # 90% interval coverage
        })

        # Calculate median forecast metrics (competition metrics)
        # Use median of quantile predictions as point forecast
        quantile_cols = [col for col in predictions.columns if col.startswith('q_')]
        if quantile_cols:
            median_predictions = predictions[quantile_cols].median(axis=1).values

            # Calculate median R² and MAPE
            from sklearn.metrics import r2_score, mean_absolute_percentage_error

            median_r2 = r2_score(actuals, median_predictions)
            # Safe MAPE calculation
            y_true_safe = np.where(actuals == 0, 1e-10, actuals)
            abs_pct_errors = np.abs((actuals - median_predictions) / y_true_safe)
            median_mape = np.mean(np.clip(abs_pct_errors, 0, 1.0)) * 100

            metrics.update({
                'median_r2': median_r2,
                'median_mape': median_mape
            })

        return metrics