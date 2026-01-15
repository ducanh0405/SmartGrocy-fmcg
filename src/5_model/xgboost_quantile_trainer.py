"""
XGBoost Quantile Regression Trainer for Datastorm 2025

This module provides quantile regression training capabilities using XGBoost,
optimized for high-performance training with large datasets.

Configuration: 6 CPU cores (i5-14600K P-cores), 20GB RAM maximum.

Time Complexity: O(N log N) for training, O(N) for prediction
Space Complexity: O(N) for data storage, O(M) for model storage where M is number of trees
"""

import gc
import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
import psutil
import xgboost as xgb
from pydantic import BaseModel, Field
from sklearn.isotonic import IsotonicRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.preprocessing import LabelEncoder

try:
    from ..utils.logger import PipelineLogger
    from ..utils.memory_optimizer import MemoryOptimizer
except ImportError:
    import logging

    class PipelineLogger:
        def __init__(self, name):
            self.logger = logging.getLogger(name)
            logging.basicConfig(level=logging.INFO)

        def info(self, msg):
            print(f"[INFO] {msg}")

        def warning(self, msg):
            print(f"[WARN] {msg}")

        def error(self, msg):
            print(f"[ERROR] {msg}")

    class MemoryOptimizer:
        pass

    # System configuration constants - USER REQUESTED: 6 cores (i5-14600K P-cores)
CPU_CORES = 6  # User requested 6 cores - matches i5-14600K P-cores
MAX_MEMORY_GB = 20.0  # 20GB RAM
CHUNK_SIZE_OPTIMAL = 900000  # INCREASED to 900k for FULL DATA training (was 500k)


class QuantileTrainerConfig(BaseModel):
    """Configuration for XGBoost quantile regression training."""

    quantiles: List[float] = Field(
        default=[0.05, 0.25, 0.5, 0.75, 0.95]
    )  # 90% coverage for competition
    chunk_size: int = Field(
        default=CHUNK_SIZE_OPTIMAL, description="Optimized chunk size for 20GB RAM"
    )
    max_memory_gb: float = Field(
        default=MAX_MEMORY_GB, description="Maximum memory usage in GB - 20GB"
    )
    n_jobs: int = Field(default=CPU_CORES, description="Number of CPU cores to use")
    enable_parallel_training: bool = Field(
        default=True, description="Train quantiles in parallel"
    )
    enable_calibration: bool = Field(
        default=True, description="Enable post-hoc interval calibration"
    )
    calibration_factor: float = Field(
        default=1.8,
        description="Scaling factor for interval calibration (Reduced from 3.0 for better MAPE)",
    )
    min_interval_ratio: float = Field(
        default=0.25,
        description="Minimum interval width as ratio of median (e.g. 0.25 = +/- 25%)",
    )
    enable_target_transform: bool = Field(
        default=True,
        description="Apply log1p transformation to target for MAPE improvement",
    )

    # CQR (Conformalized Quantile Regression) settings - NEW for guaranteed coverage
    enable_cqr_calibration: bool = Field(
        default=True,
        description="Use CQR for guaranteed coverage (replaces simple calibration)",
    )
    cqr_target_coverage: float = Field(
        default=0.90, description="Target coverage for CQR (0.90 = 90%)"
    )
    cqr_calibration_size: float = Field(
        default=0.15, description="Fraction of validation data for CQR calibration"
    )

    # MAXIMUM ACCURACY XGBoost parameters for i5 14600K with 28GB RAM
    # OPTIMIZED FOR COMPETITION TARGETS: R²≥0.85, MAPE<30%, Coverage≥85%
    xgb_params: Dict[str, Any] = Field(
        default_factory=lambda: {
            "objective": "reg:quantileerror",
            "tree_method": "hist",  # Fastest for large datasets
            "max_depth": 18,  # High depth for complex patterns
            "learning_rate": 0.01,  # Reduced for better convergence
            "subsample": 0.85,
            "colsample_bytree": 0.85,
            "colsample_bylevel": 0.85,
            "min_child_weight": 2,
            "gamma": 0.01,
            "reg_alpha": 0.02,
            "reg_lambda": 0.3,
            "max_bin": 768,
            "grow_policy": "depthwise",
            "max_leaves": 1023,
            "seed": 42,
            "nthread": CPU_CORES,
            "verbosity": 0,
            "eval_metric": "mae",
            "early_stopping_rounds": 200,
            "maximize": False,
        }
    )

    early_stopping_rounds: int = Field(
        default=250, description="INCREASED patience for better convergence"
    )
    num_boost_round: int = Field(
        default=1000,
        description="OPTIMIZED for balance between accuracy and speed (was 4000)",
    )

    # Quantile-specific parameters - OPTIMIZED FOR COMPETITION TARGETS
    # R²≥0.85, MAPE<30%, Coverage≥85%
    quantile_params: Dict[str, Dict[str, Any]] = Field(
        default_factory=lambda: {
            "extreme_low": {  # Q05 - WIDEN lower bound for better coverage
                "max_depth": 20,
                "learning_rate": 0.008,  # Slower learning for stability
                "num_boost_round": 1000,
                "early_stopping_rounds": 300,
                "subsample": 0.9,  # Higher subsample for robust boundaries
                "colsample_bytree": 0.9,
                "min_child_weight": 1,
                "gamma": 0.0,
                "reg_alpha": 0.0001,  # Minimal regularization
                "reg_lambda": 0.01,
            },
            "low": {  # Q25
                "max_depth": 18,
                "learning_rate": 0.01,
                "num_boost_round": 1000,
                "early_stopping_rounds": 200,
                "subsample": 0.85,
                "colsample_bytree": 0.85,
                "min_child_weight": 2,
                "gamma": 0.01,
                "reg_alpha": 0.01,
                "reg_lambda": 0.2,
            },
            "median": {  # Q50 - MOST IMPORTANT for R² and MAPE
                "max_depth": 22,  # Maximum depth for accuracy
                "learning_rate": 0.005,  # Very slow learning rate for precision
                "num_boost_round": 1000,  # Sufficient for convergence
                "early_stopping_rounds": 400,  # High patience
                "subsample": 0.80,  # Prevent overfitting
                "colsample_bytree": 0.80,
                "min_child_weight": 3,  # Slightly higher to ignore noise
                "gamma": 0.02,
                "reg_alpha": 0.05,
                "reg_lambda": 0.5,
            },
            "high": {  # Q75
                "max_depth": 18,
                "learning_rate": 0.01,
                "num_boost_round": 1000,
                "early_stopping_rounds": 200,
                "subsample": 0.85,
                "colsample_bytree": 0.85,
                "min_child_weight": 2,
                "gamma": 0.01,
                "reg_alpha": 0.01,
                "reg_lambda": 0.2,
            },
            "extreme_high": {  # Q95 - WIDEN upper bound for better coverage
                "max_depth": 20,
                "learning_rate": 0.008,
                "num_boost_round": 1000,
                "early_stopping_rounds": 300,
                "subsample": 0.9,
                "colsample_bytree": 0.9,
                "min_child_weight": 1,
                "gamma": 0.0,
                "reg_alpha": 0.0001,
                "reg_lambda": 0.01,
            },
        }
    )


@dataclass
class TrainingResult:
    """Result container for training outcomes."""

    model: xgb.Booster
    quantile: float
    training_time_seconds: float
    best_iteration: int
    best_score: float
    validation_score: Optional[float] = None
    feature_names: Optional[List[str]] = (
        None  # Store feature names for consistent prediction
    )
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

    def __init__(
        self,
        config: QuantileTrainerConfig = None,
        logger: Optional[PipelineLogger] = None,
    ):
        self.config = config or QuantileTrainerConfig()
        self.logger = logger or PipelineLogger("XGBoostQuantileTrainer")
        self.memory_optimizer = MemoryOptimizer()
        self._encoders: Dict[str, LabelEncoder] = {}
        self._target_transformed: bool = False  # Track if target was transformed
        self._validate_config()

    def _transform_target(self, y: pd.Series) -> pd.Series:
        """
        Apply log1p transformation to target variable.

        This reduces MAPE sensitivity to near-zero values by compressing
        the scale of the target distribution.

        Args:
            y: Original target values

        Returns:
            Transformed target values (log1p applied)
        """
        if not self.config.enable_target_transform:
            return y

        self._target_transformed = True
        # Ensure non-negative values for log transform
        y_safe = np.maximum(y, 0)
        y_transformed = np.log1p(y_safe)  # noqa: N806
        self.logger.info(
            f"Applied log1p transformation: range [{y.min():.2f}, {y.max():.2f}] -> [{y_transformed.min():.2f}, {y_transformed.max():.2f}]"
        )
        return pd.Series(y_transformed, index=y.index)

    def _inverse_transform_predictions(self, predictions: pd.DataFrame) -> pd.DataFrame:
        """
        Apply inverse transformation (expm1) to predictions.

        Args:
            predictions: Predictions in transformed space

        Returns:
            Predictions in original scale
        """
        if not self._target_transformed:
            return predictions

        # Apply expm1 to reverse log1p
        predictions_original = predictions.apply(lambda x: np.expm1(x))
        # Ensure non-negative predictions (sales can't be negative)
        predictions_original = predictions_original.clip(lower=0)

        # MAPE optimization: Clip very small predictions to minimum threshold
        # This prevents division by near-zero causing MAPE explosion
        min_prediction_threshold = 0.5  # Minimum predicted sales
        for col in predictions_original.columns:
            # Only apply to q_50 (median) for MAPE improvement
            if "q_50" in col:
                predictions_original[col] = predictions_original[col].clip(
                    lower=min_prediction_threshold
                )

        self.logger.info(
            "Applied inverse transformation (expm1) with prediction clipping"
        )
        return predictions_original

    def _validate_training_inputs(
        self,
        X_train: pd.DataFrame,
        y_train: pd.Series,
        X_val: Optional[pd.DataFrame] = None,
        y_val: Optional[pd.Series] = None,
    ) -> None:
        """Validate training inputs comprehensively."""
        if X_train.empty or y_train.empty:
            raise ValueError("Training data cannot be empty")

        if len(X_train) != len(y_train):
            raise ValueError(
                f"X_train ({len(X_train)}) and y_train ({len(y_train)}) must have same length"
            )

        if X_val is not None and y_val is not None:
            if len(X_val) != len(y_val):
                raise ValueError(
                    f"X_val ({len(X_val)}) and y_val ({len(y_val)}) must have same length"
                )

        # Check for NaN/Inf values
        if X_train.isna().any().any():
            # Count NaN values per column for diagnostic purposes
            nan_counts = X_train.isna().sum()
            nan_cols = nan_counts[nan_counts > 0].to_dict()
            total_nan = nan_counts.sum()
            raise ValueError(
                f"X_train contains {total_nan} NaN values across {len(nan_cols)} columns. "
                "NaN should be eliminated by ColdStartImputer during feature engineering. "
                "Please ensure: (1) Feature engineering step completed successfully, "
                "(2) ColdStartImputer was applied after WS3 lag/rolling features, "
                f"(3) Priors artifact exists. Columns with NaN: {list(nan_cols.keys())[:5]}..."
            )

        if y_train.isna().any():
            raise ValueError("y_train contains NaN values, cannot proceed")

        # Memory check
        estimated_memory_gb = (
            X_train.memory_usage(deep=True).sum() / (1024**3)
        ) * 2  # Rough estimate
        if estimated_memory_gb > self.config.max_memory_gb:
            self.logger.warning(
                f"Estimated memory usage ({estimated_memory_gb:.2f}GB) exceeds limit "
                f"({self.config.max_memory_gb}GB). Consider using chunked training."
            )

    def _get_current_memory_usage(self) -> float:
        """Get current memory usage in GB."""
        try:
            process = psutil.Process()
            memory_gb = process.memory_info().rss / (1024**3)
            return memory_gb
        except Exception:
            return 0.0

    def _log_memory_usage(self, operation: str = "") -> None:
        """Log current memory usage."""
        try:
            current_memory = self._get_current_memory_usage()
            memory_delta = current_memory - getattr(self, "_initial_memory", 0)
            self.logger.info(
                f"Memory usage {operation}: {current_memory:.2f}GB "
                f"(Δ{memory_delta:+.2f}GB)"
            )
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
            raise ValueError(
                f"chunk_size must be between 1 and 1,000,000, got {self.config.chunk_size}"
            )

        if not self.config.quantiles:
            raise ValueError("At least one quantile must be specified")

        for q in self.config.quantiles:
            if not 0 < q < 1:
                raise ValueError(f"Quantile {q} must be between 0 and 1 (exclusive)")

    def train(
        self,
        X_train: pd.DataFrame,
        y_train: pd.Series,
        X_val: Optional[pd.DataFrame] = None,
        y_val: Optional[pd.Series] = None,
    ) -> Dict[float, TrainingResult]:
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
            self.logger.info(
                f"Starting XGBoost quantile training for {len(self.config.quantiles)} quantiles"
            )
            self.logger.info(
                f"Configuration: {self.config.n_jobs} cores, {self.config.max_memory_gb}GB RAM"
            )

            # Memory monitoring
            self._initial_memory = self._get_current_memory_usage()
            self.logger.info(f"Initial memory usage: {self._initial_memory:.2f}GB")

            # Input validation
            self._validate_training_inputs(X_train, y_train, X_val, y_val)

            # ===== COLD START IMPUTATION (LEAKAGE-SAFE) =====
            # Fit imputer on TRAIN data only, apply to both train and val
            self.logger.info("=" * 60)
            self.logger.info("[COLD START] Applying leakage-safe imputation...")
            self.logger.info("=" * 60)
            
            from src.core.utils.cold_start_imputer import ColdStartImputer
            from pathlib import Path
            
            # Identify lag/rolling features
            lag_features = [
                col for col in X_train.columns
                if "_lag_" in col or "_rolling_" in col or "_ma_" in col or "_ewm_" in col
            ]
            
            if lag_features:
                self.logger.info(f"[COLD START] Found {len(lag_features)} lag/rolling features")
                
                # Log NaN before
                nan_before_train = X_train[lag_features].isna().sum().sum()
                total_train = X_train[lag_features].size
                nan_pct_before = (nan_before_train / total_train * 100) if total_train > 0 else 0
                self.logger.info(
                    f"[COLD START] Train NaN BEFORE: {nan_before_train}/{total_train} ({nan_pct_before:.1f}%)"
                )
                
                # Fit imputer on TRAIN data only (leakage-safe)
                imputer = ColdStartImputer()
                self.logger.info(f"[COLD START] Fitting imputer on {len(X_train)} TRAIN rows ONLY...")
                imputer.fit(X_train, lag_features=lag_features)
                
                # Transform train
                X_train = imputer.transform(X_train)
                nan_after_train = X_train[lag_features].isna().sum().sum()
                nan_pct_after = (nan_after_train / total_train * 100) if total_train > 0 else 0
                self.logger.info(
                    f"[COLD START] Train NaN AFTER:  {nan_after_train}/{total_train} ({nan_pct_after:.1f}%)"
                )
                
                # Transform val if provided
                if X_val is not None:
                    nan_before_val = X_val[lag_features].isna().sum().sum()
                    X_val = imputer.transform(X_val)
                    nan_after_val = X_val[lag_features].isna().sum().sum()
                    self.logger.info(
                        f"[COLD START] Val NaN: {nan_before_val} → {nan_after_val}"
                    )
                
                # Save priors for inference
                try:
                    # Try to get priors path from config
                    from src.core.config import get_config
                    config = get_config()
                    if hasattr(config, 'cold_start') and hasattr(config.cold_start, 'priors_path'):
                        priors_path = config.cold_start.priors_path
                    else:
                        # Fallback
                        priors_path = Path(config.data_paths.models_dir) / "cold_start_priors.json"
                    
                    Path(priors_path).parent.mkdir(parents=True, exist_ok=True)
        imputer.save_priors(str(priors_path), train_rows=len(X_train))
                    
                    # Store priors path for later reference
                    self._cold_start_priors_path = str(priors_path)
                except Exception as e:
                    self.logger.warning(f"[COLD START] Failed to save priors: {e}")
                    self._cold_start_priors_path = None
                
                self.logger.info(
                    f"[COLD START] ✅ Eliminated {nan_before_train - nan_after_train} NaN "
                    f"({nan_pct_before:.1f}% → {nan_pct_after:.1f}%)"
                )
            else:
                self.logger.warning("[COLD START] No lag/rolling features found")
            
            self.logger.info("=" * 60)
            # ===== END COLD START IMPUTATION =====

            # Apply target transformation for MAPE improvement
            y_train_transformed = self._transform_target(y_train)
            y_val_transformed = (
                self._transform_target(y_val) if y_val is not None else None
            )

            # Continue with training logic
            return self._execute_training(
                X_train, y_train_transformed, X_val, y_val_transformed
            )

        except Exception as e:
            self.logger.error(f"Training initialization failed: {e}")
            raise RuntimeError(f"Failed to initialize training: {e}") from e

    def _execute_training(
        self,
        X_train: pd.DataFrame,
        y_train: pd.Series,
        X_val: Optional[pd.DataFrame] = None,
        y_val: Optional[pd.Series] = None,
    ) -> Dict[float, TrainingResult]:
        """Execute the actual training logic with error handling."""
        try:
            # Check if chunking is needed for memory efficiency
            dataset_size = len(X_train)
            if dataset_size > self.config.chunk_size:
                self.logger.info(
                    f"Large dataset detected ({dataset_size:,} rows). Using chunked training."
                )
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
                raise RuntimeError(
                    f"Training failed due to memory constraints: {e}"
                ) from e

        except Exception as e:
            self.logger.error(f"Training execution failed: {e}")
            raise RuntimeError(f"Training execution failed: {e}") from e

    def _train_chunked(
        self,
        X_train: pd.DataFrame,
        y_train: pd.Series,
        X_val: Optional[pd.DataFrame] = None,
        y_val: Optional[pd.Series] = None,
    ) -> Dict[float, TrainingResult]:
        """Train with chunked processing for memory efficiency."""
        self.logger.info(
            f"Training with chunked processing (chunk size: {self.config.chunk_size:,})"
        )

        # Split data into chunks
        n_chunks = int(np.ceil(len(X_train) / self.config.chunk_size))
        self.logger.info(f"Dataset split into {n_chunks} chunks")

        # CRITICAL: Disable parallel training for chunked mode to prevent memory crashes
        original_parallel_setting = self.config.enable_parallel_training
        self.config.enable_parallel_training = False
        self.logger.info("Disabled parallel training for chunked mode (memory safety)")

        results = {}
        chunk_results = []

        for i in range(n_chunks):
            start_idx = i * self.config.chunk_size
            end_idx = min((i + 1) * self.config.chunk_size, len(X_train))

            self.logger.info(
                f"Processing chunk {i + 1}/{n_chunks} (rows {start_idx:,}-{end_idx:,})"
            )

            # Get chunk data
            X_chunk = X_train.iloc[start_idx:end_idx].copy()
            y_chunk = y_train.iloc[start_idx:end_idx].copy()

            # Train on chunk (get results)
            try:
                chunk_result = self._train_standard(X_chunk, y_chunk, X_val, y_val)
                chunk_results.append(chunk_result)
            except Exception as e:
                self.logger.error(f"Chunk {i + 1} training failed: {e}")
                continue
            finally:
                # CRITICAL: Aggressive memory cleanup after each chunk
                del X_chunk, y_chunk
                gc.collect()
                gc.collect()  # Double collection for Windows
                self._force_memory_cleanup()

                # Log memory status
                self._log_memory_usage(f"after chunk {i + 1}/{n_chunks}")

        # Restore original parallel setting
        self.config.enable_parallel_training = original_parallel_setting

        # Average results across chunks (simple ensemble)
        for quantile in self.config.quantiles:
            quantile_results = [
                chunk[quantile] for chunk in chunk_results if quantile in chunk
            ]

            if quantile_results:
                # Use the best performing chunk result for this quantile
                best_result = max(
                    quantile_results, key=lambda x: x.validation_score or 0
                )
                results[quantile] = best_result

        self.logger.info(
            f"Chunked training completed. Results: {len(results)} quantiles"
        )
        return results

    def _train_standard(
        self,
        X_train: pd.DataFrame,
        y_train: pd.Series,
        X_val: Optional[pd.DataFrame] = None,
        y_val: Optional[pd.Series] = None,
    ) -> Dict[float, TrainingResult]:
        # Encode categorical features if needed
        X_train_encoded, self._encoders = self._encode_categorical_features(X_train)
        X_val_encoded = None
        if X_val is not None:
            X_val_encoded, _ = self._encode_categorical_features(X_val, self._encoders)

        # Pre-create DMatrix objects (memory efficient)
        self.logger.info("Creating DMatrix objects...")
        self._log_memory_usage("before DMatrix creation")

        dtrain = xgb.DMatrix(
            X_train_encoded.values,
            label=y_train.values,
            feature_names=list(X_train_encoded.columns),  # noqa: N806
            nthread=self.config.n_jobs,
        )

        # Delete encoded data to free memory
        del X_train_encoded
        self._force_memory_cleanup()

        dval = None
        if X_val_encoded is not None:
            dval = xgb.DMatrix(
                X_val_encoded.values,
                label=y_val.values,
                feature_names=list(X_val_encoded.columns),
                nthread=self.config.n_jobs,
            )
            del X_val_encoded
            self._force_memory_cleanup()

        self._log_memory_usage("after DMatrix creation")

        total_start_time = time.time()
        results = {}

        self._log_memory_usage("before training start")

        if self.config.enable_parallel_training and len(self.config.quantiles) > 1:
            # PARALLEL TRAINING for maximum speed
            # Dynamic resource allocation to respect total CPU budget
            n_quantiles = len(self.config.quantiles)
            total_cores_budget = max(1, self.config.n_jobs)

            # Simple heuristic: Divide cores among quantiles
            # If we have 6 cores and 5 quantiles -> 5 workers, 1 thread each (Total 5)
            # If we have 20 cores and 5 quantiles -> 5 workers, 4 threads each (Total 20)

            n_workers = min(n_quantiles, total_cores_budget)
            n_threads_per_model = max(1, total_cores_budget // n_workers)

            self.logger.info(
                f"Parallel Strategy: {n_workers} concurrent quantiles x {n_threads_per_model} threads/model = {n_workers * n_threads_per_model} total cores (Budget: {total_cores_budget})"
            )

            def train_single_quantile(quantile):
                """Train a single quantile model."""
                try:
                    if quantile == 0.05:
                        params_key = "extreme_low"
                    elif quantile == 0.25:
                        params_key = "low"
                    elif quantile == 0.5:
                        params_key = "median"
                    elif quantile == 0.75:
                        params_key = "high"
                    elif quantile == 0.95:
                        params_key = "extreme_high"
                    else:
                        params_key = "median"  # fallback

                    if quantile == 0.5:
                        # Q50 Override Logic (OPTIMIZED FOR R²)
                        quantile_params = self.config.quantile_params["median"].copy()
                        quantile_params.update(
                            {
                                "max_depth": 15,
                                "n_estimators": 1500,
                                "learning_rate": 0.02,
                                "min_child_weight": 3,
                                "subsample": 0.9,
                                "colsample_bytree": 0.9,
                            }
                        )
                        self.logger.info(
                            "Injecting optimized Q50 parameters: depth=15, lr=0.02"
                        )
                    elif quantile == 0.05:
                        # Q05 Override (Coverage Optimized)
                        quantile_params = self.config.quantile_params[
                            "extreme_low"
                        ].copy()
                        quantile_params.update(
                            {
                                "min_child_weight": 1,
                                "gamma": 0.0,
                                "max_depth": 12,
                                "learning_rate": 0.03,
                            }
                        )
                        self.logger.info(
                            "Injecting optimized Q05 parameters (Coverage): depth=12, gamma=0"
                        )
                    elif quantile == 0.95:
                        # Q95 Override (Coverage Optimized)
                        quantile_params = self.config.quantile_params[
                            "extreme_high"
                        ].copy()
                        quantile_params.update(
                            {
                                "min_child_weight": 1,
                                "gamma": 0.0,
                                "max_depth": 12,
                                "learning_rate": 0.03,
                            }
                        )
                        self.logger.info(
                            "Injecting optimized Q95 parameters (Coverage): depth=12, gamma=0"
                        )
                    else:
                        quantile_params = self.config.quantile_params[params_key]
                    self.logger.info(
                        f"Training quantile {quantile} with {params_key} parameters (nthread={n_threads_per_model})"
                    )

                    # Pass thread limit explicitly
                    result = self._train_quantile_with_dmatrix(
                        dtrain,
                        dval,
                        y_val,
                        quantile,
                        quantile_params,
                        nthread=n_threads_per_model,
                    )
                    self.logger.info(
                        f" Completed quantile {quantile} in {result.training_time_seconds:.1f}s"
                    )
                    return quantile, result
                except Exception as e:
                    self.logger.error(f" Failed to train quantile {quantile}: {e}")
                    return quantile, None

            # Use ThreadPoolExecutor for parallel quantile training (XGBoost handles CPU internally)
            from concurrent.futures import ThreadPoolExecutor, as_completed

            with ThreadPoolExecutor(
                max_workers=n_workers
            ) as executor:  # Use calculated worker limit
                future_to_quantile = {
                    executor.submit(train_single_quantile, q): q
                    for q in self.config.quantiles
                }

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
                    params_key = "extreme_low"
                elif quantile == 0.25:
                    params_key = "low"
                elif quantile == 0.5:
                    params_key = "median"
                elif quantile == 0.75:
                    params_key = "high"
                elif quantile == 0.95:
                    params_key = "extreme_high"
                else:
                    params_key = "median"  # fallback

                if quantile == 0.5:
                    # Q50 Override Logic (OPTIMIZED FOR R²)
                    quantile_params = self.config.quantile_params["median"].copy()
                    quantile_params.update(
                        {
                            "max_depth": 15,
                            "n_estimators": 1500,
                            "learning_rate": 0.02,
                            "min_child_weight": 3,
                            "subsample": 0.9,
                            "colsample_bytree": 0.9,
                        }
                    )
                    self.logger.info(
                        "Injecting optimized Q50 parameters: depth=15, lr=0.02"
                    )
                elif quantile == 0.05:
                    # Q05 Override (Coverage Optimized)
                    quantile_params = self.config.quantile_params["extreme_low"].copy()
                    quantile_params.update(
                        {
                            "min_child_weight": 1,
                            "gamma": 0.0,
                            "max_depth": 12,
                            "learning_rate": 0.03,
                        }
                    )
                    self.logger.info(
                        "Injecting optimized Q05 parameters (Coverage): depth=12, gamma=0"
                    )
                elif quantile == 0.95:
                    # Q95 Override (Coverage Optimized)
                    quantile_params = self.config.quantile_params["extreme_high"].copy()
                    quantile_params.update(
                        {
                            "min_child_weight": 1,
                            "gamma": 0.0,
                            "max_depth": 12,
                            "learning_rate": 0.03,
                        }
                    )
                    self.logger.info(
                        "Injecting optimized Q95 parameters (Coverage): depth=12, gamma=0"
                    )
                else:
                    quantile_params = self.config.quantile_params[params_key]
                self.logger.info(
                    f"Using {params_key} parameters: depth={quantile_params['max_depth']}, lr={quantile_params['learning_rate']}"
                )

                result = self._train_quantile_with_dmatrix(
                    dtrain, dval, y_val, quantile, quantile_params
                )
                results[quantile] = result
                self.logger.info(
                    f"Completed quantile {quantile} in {result.training_time_seconds:.1f}s (iter={result.best_iteration})"
                )

                gc.collect()

        total_time = time.time() - total_start_time
        self.logger.info(
            f" All quantiles trained in {total_time:.1f}s ({'PARALLEL' if self.config.enable_parallel_training else 'SEQUENTIAL'})"
        )

        # Final memory cleanup and monitoring
        self._force_memory_cleanup()
        self._log_memory_usage("after training completion")

        return results

    def _encode_categorical_features(
        self, df: pd.DataFrame, encoders: Optional[Dict[str, LabelEncoder]] = None
    ) -> Tuple[pd.DataFrame, Dict[str, LabelEncoder]]:
        """Encode categorical features using LabelEncoder."""
        df_encoded = df.copy()
        if encoders is None:
            encoders = {}

        categorical_cols = df.select_dtypes(include=["category", "object"]).columns

        if len(categorical_cols) > 0:
            for col in categorical_cols:
                if col not in encoders:
                    encoder = LabelEncoder()
                    all_values = df[col].dropna().unique()
                    encoder.fit(all_values)
                    encoders[col] = encoder

                encoder = encoders[col]
                known_categories = set(encoder.classes_)
                df_encoded[col] = df[col].map(
                    lambda x: encoder.transform([x])[0] if x in known_categories else -1
                )

            df_encoded = df_encoded.astype(np.float32)
            self.logger.info(f"Encoded {len(categorical_cols)} categorical columns")
        else:
            df_encoded = df_encoded.astype(np.float32)
        return df_encoded, encoders

    def _train_quantile_with_dmatrix(
        self,
        dtrain: xgb.DMatrix,
        dval: Optional[xgb.DMatrix],
        y_val: Optional[pd.Series],
        quantile: float,
        quantile_params: Dict[str, Any],
        nthread: Optional[int] = None,
    ) -> TrainingResult:
        """Train single quantile model using pre-created DMatrix."""
        start_time = time.time()

        params = self.config.xgb_params.copy()
        params["quantile_alpha"] = quantile

        # Enforce thread limit if provided
        if nthread is not None:
            params["nthread"] = nthread
            params["n_jobs"] = nthread

        # Override with quantile-specific parameters
        quantile_overrides = [
            "max_depth",
            "learning_rate",
            "subsample",
            "colsample_bytree",
            "min_child_weight",
            "gamma",
            "num_boost_round",
            "early_stopping_rounds",
        ]
        for param in quantile_overrides:
            if param in quantile_params:
                params[param] = quantile_params[param]

        num_boost_round = quantile_params["num_boost_round"]
        early_stopping_rounds = quantile_params["early_stopping_rounds"]

        evals = [(dtrain, "train")]
        if dval is not None:
            evals.append((dval, "valid"))

        evals_result = {}
        model = xgb.train(
            params=params,
            dtrain=dtrain,
            num_boost_round=num_boost_round,
            evals=evals,
            early_stopping_rounds=early_stopping_rounds if dval is not None else None,
            evals_result=evals_result,
            verbose_eval=50,
        )

        training_time = time.time() - start_time

        best_iteration = (
            model.best_iteration
            if hasattr(model, "best_iteration") and model.best_iteration
            else num_boost_round
        )

        if "valid" in evals_result and "quantile" in evals_result["valid"]:
            best_score = min(evals_result["valid"]["quantile"])
        elif "train" in evals_result and "quantile" in evals_result["train"]:
            best_score = min(evals_result["train"]["quantile"])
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
            validation_score=validation_score,
            feature_names=list(dtrain.feature_names)
            if hasattr(dtrain, "feature_names")
            else None,
        )

    def predict(
        self, models: Dict[float, TrainingResult], X: pd.DataFrame
    ) -> pd.DataFrame:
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

            # Ensure consistent feature ordering by sorting alphabetically
            # This handles the case where categorical encoding order differs between train/test
            X_encoded = X_encoded.reindex(sorted(X_encoded.columns), axis=1)
            feature_names = list(X_encoded.columns)
            self.logger.info(
                f"Using {len(feature_names)} features in alphabetical order for prediction"
            )

            dtest = xgb.DMatrix(
                X_encoded.values,
                feature_names=feature_names,
                nthread=self.config.n_jobs,
            )

            # Clean up encoded data to free memory
            del X_encoded
            self._force_memory_cleanup()

            predictions = {}
            failed_quantiles = []

            for quantile, result in sorted(models.items()):
                try:
                    pred = result.model.predict(dtest)
                    predictions[f"q_{int(quantile * 100):02d}"] = pred
                except Exception as e:
                    self.logger.error(f"Prediction failed for quantile {quantile}: {e}")
                    failed_quantiles.append(quantile)
                    continue

            if failed_quantiles:
                self.logger.warning(
                    f"Predictions failed for quantiles: {failed_quantiles}"
                )

            if not predictions:
                raise RuntimeError("All predictions failed")

            # Create predictions DataFrame
            pred_df = pd.DataFrame(predictions, index=X.index)

            # Enforce quantile ordering
            try:
                pred_df = self._enforce_quantile_ordering(pred_df)
            except Exception as e:
                self.logger.warning(
                    f"Quantile ordering enforcement failed: {e}, continuing without ordering"
                )

            # Apply inverse transformation to convert from log space to original scale
            pred_df = self._inverse_transform_predictions(pred_df)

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
            prev_col = columns[i - 1]
            curr_col = columns[i]

            # Use isotonic regression to enforce q_{i} >= q_{i-1}
            iso_reg = IsotonicRegression(out_of_bounds="clip")
            y_iso = iso_reg.fit_transform(predictions.index, predictions[curr_col])

            # Ensure minimum constraint with previous quantile
            predictions[curr_col] = np.maximum(predictions[prev_col], y_iso)

        return predictions

    def save_models(
        self, models: Dict[float, TrainingResult], output_dir: Path
    ) -> None:
        """Save trained quantile models to disk."""
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        for quantile, result in models.items():
            model_path = (
                output_dir / f"xgboost_quantile_q_{int(quantile * 100):02d}.json"
            )
            result.model.save_model(str(model_path))
            self.logger.info(f"Saved model for quantile {quantile} to {model_path}")

        metadata = {
            "quantiles": list(models.keys()),
            "training_times": {
                str(q): r.training_time_seconds for q, r in models.items()
            },
            "best_iterations": {str(q): r.best_iteration for q, r in models.items()},
            "best_scores": {str(q): r.best_score for q, r in models.items()},
            "validation_scores": {
                str(q): r.validation_score
                for q, r in models.items()
                if r.validation_score
            },
            "config": {
                "n_jobs": self.config.n_jobs,
                "max_memory_gb": self.config.max_memory_gb,
                "xgb_params": self.config.xgb_params,
            },
        }

        metadata_path = output_dir / "training_metadata.json"
        with open(metadata_path, "w") as f:
            json.dump(metadata, f, indent=2, default=str)

        self.logger.info(f"Saved training metadata to {metadata_path}")

    def load_models(
        self, model_dir: Path, quantiles: Optional[List[float]] = None
    ) -> Dict[float, TrainingResult]:
        """Load trained quantile models from disk."""
        model_dir = Path(model_dir)

        if quantiles is None:
            quantiles = self.config.quantiles

        # Load metadata if available
        metadata = {}
        metadata_path = model_dir / "training_metadata.json"
        if metadata_path.exists():
            try:
                with open(metadata_path, "r") as f:
                    metadata = json.load(f)
            except Exception as e:
                self.logger.warning(f"Failed to load training metadata: {e}")

        models = {}
        for quantile in quantiles:
            model_path = (
                model_dir / f"xgboost_quantile_q_{int(quantile * 100):02d}.json"
            )
            if model_path.exists():
                model = xgb.Booster()
                model.load_model(str(model_path))

                # Reconstruct TrainingResult
                q_str = str(quantile)
                training_time = metadata.get("training_times", {}).get(q_str, 0.0)
                best_iteration = metadata.get("best_iterations", {}).get(q_str, 0)
                best_score = metadata.get("best_scores", {}).get(q_str, 0.0)
                val_score = metadata.get("validation_scores", {}).get(q_str, None)

                models[quantile] = TrainingResult(
                    model=model,
                    quantile=quantile,
                    training_time_seconds=training_time,
                    best_iteration=best_iteration,
                    best_score=best_score,
                    validation_score=val_score,
                )
                self.logger.info(f"Loaded model for quantile {quantile}")
            else:
                self.logger.warning(f"Model file not found: {model_path}")
        return models

    def evaluate_models(
        self,
        models: Dict[float, TrainingResult],
        X_test: pd.DataFrame,
        y_test: pd.Series,
        X_cal: pd.DataFrame = None,
        y_cal: pd.Series = None,
        predictions: pd.DataFrame = None,
    ) -> Dict[str, float]:
        """
        Evaluate trained models and calculate metrics.

        Args:
            models: Trained quantile models
            X_test: Test features for evaluation
            y_test: Test targets for evaluation
            X_cal: Optional calibration features for CQR
            y_cal: Optional calibration targets for CQR
            predictions: Optional pre-computed predictions (e.g. rounded) to use instead of generating new ones

        Returns:
            Dictionary of evaluation metrics
        """
        self.logger.info("Evaluating models and calculating metrics...")

        # Use provided predictions if available, otherwise generate new ones with calibration logic
        if predictions is None:
            predictions = self.predict(models, X_test)

            # Apply CQR calibration if enabled (preferred over simple calibration)
            if (
                self.config.enable_cqr_calibration
                and "q_05" in predictions.columns
                and "q_95" in predictions.columns
            ):
                self.logger.info(
                    f"Applying CQR calibration (target coverage={self.config.cqr_target_coverage * 100:.0f}%)..."
                )
                try:
                    from .cqr_calibrator import CQRCalibrator

                    # If no separate calibration data, split from test data
                    if y_cal is None:
                        cal_size = int(len(y_test) * self.config.cqr_calibration_size)
                        y_cal_data = y_test.iloc[:cal_size].values
                        pred_cal = predictions.iloc[:cal_size]
                        pred_test = predictions.iloc[cal_size:]
                        y_test_eval = y_test.iloc[cal_size:]
                    else:
                        # Use provided calibration data
                        pred_cal = self.predict(models, X_cal)
                        y_cal_data = y_cal.values
                        pred_test = predictions
                        y_test_eval = y_test

                    # Fit CQR calibrator
                    cqr = CQRCalibrator(target_coverage=self.config.cqr_target_coverage)
                    cqr.fit(
                        y_cal_data, pred_cal["q_05"].values, pred_cal["q_95"].values
                    )

                    # Apply calibration to test predictions
                    predictions = cqr.calibrate_dataframe(
                        pred_test, lower_col="q_05", upper_col="q_95"
                    )
                    y_test = y_test_eval

                    self.logger.info("CQR calibration applied successfully")
                except ImportError:
                    self.logger.warning(
                        "CQR module not found, falling back to simple calibration"
                    )
                    if self.config.enable_calibration:
                        predictions = self._calibrate_predictions(predictions)
                except Exception as e:
                    self.logger.warning(
                        f"CQR calibration failed: {e}, falling back to simple calibration"
                    )
                    if self.config.enable_calibration:
                        predictions = self._calibrate_predictions(predictions)
            elif self.config.enable_calibration:
                self.logger.info(
                    f"Applying post-hoc calibration (factor={self.config.calibration_factor})..."
                )
                predictions = self._calibrate_predictions(predictions)
        else:
            self.logger.info("Using provided pre-computed predictions for evaluation")

        metrics = {}
        actuals = y_test.values

        # Ensure actuals match predictions length (handle potential CQR splitting or pre-split data)
        if len(actuals) != len(predictions):
            self.logger.warning(
                f"Length mismatch: Actuals {len(actuals)} vs Predictions {len(predictions)}. Truncating/Aligning to minimum common length."
            )
            min_len = min(len(actuals), len(predictions))
            actuals = actuals[-min_len:]
            predictions = predictions.iloc[-min_len:]

        # 1. Per-quantile metrics
        for col in predictions.columns:
            pred = predictions[col].values
            try:
                quantile = float(col.replace("q_", "")) / 100
            except ValueError:
                continue  # Skip columns that aren't quantile predictions

            metrics[f"{col}_mae"] = float(mean_absolute_error(actuals, pred))
            metrics[f"{col}_rmse"] = float(np.sqrt(mean_squared_error(actuals, pred)))
            metrics[f"{col}_mse"] = float(mean_squared_error(actuals, pred))

            # CORRECT quantile coverage calculation with strict inequalities
            if quantile <= 0.5:
                # For lower quantiles (e.g., 0.05), we want 95% of actuals > pred
                coverage = np.mean(actuals > pred)
            else:
                # For upper quantiles (e.g., 0.95), we want 95% of actuals < pred
                coverage = np.mean(actuals < pred)

            metrics[f"{col}_coverage"] = float(coverage)

        # 2. Interval coverage (90%)
        if "q_05" in predictions.columns and "q_95" in predictions.columns:
            in_interval = (actuals >= predictions["q_05"]) & (
                actuals <= predictions["q_95"]
            )
            metrics["coverage_90"] = float(np.mean(in_interval) * 100)
        else:
            # Fallback
            metrics["coverage_90"] = 0.0

        # 3. Mean metrics
        metrics["mean_mae"] = float(
            np.mean([v for k, v in metrics.items() if "mae" in k])
        )
        metrics["mean_rmse"] = float(
            np.mean([v for k, v in metrics.items() if "rmse" in k])
        )
        metrics["mean_coverage"] = float(
            np.mean([v for k, v in metrics.items() if "_coverage" in k])
        )

        # 4. Median metrics (R2, MAPE)
        # 4. Median metrics (R2, MAPE)
        if "q_50" in predictions.columns:
            pred_median = predictions["q_50"].values
            metrics["median_r2"] = float(r2_score(actuals, pred_median))

            # Bias (Mean Error): Average(Actual - Pred)
            # Positive Bias = Under-forecasting, Negative Bias = Over-forecasting
            bias = np.mean(actuals - pred_median)
            metrics["median_bias"] = float(bias)

            # Bias Pct
            mean_actual = np.mean(actuals)
            if mean_actual != 0:
                metrics["median_bias_pct"] = float((bias / mean_actual) * 100)
            else:
                metrics["median_bias_pct"] = 0.0

            # ROBUST MAPE calculation with minimum threshold
            # Exclude near-zero actuals that cause MAPE explosion
            min_actual_threshold = 1.0  # Minimum actual value to include in MAPE
            mask = actuals >= min_actual_threshold

            # Accuracy @ Thresholds
            # % of predictions within X% of actual
            # abs(Actual - Pred) / Actual <= Threshold
            if np.any(mask):
                abs_pct_error = np.abs((actuals[mask] - pred_median[mask]) / actuals[mask])

                # Accuracy @ 10%
                acc_10 = np.mean(abs_pct_error <= 0.10) * 100
                metrics["median_acc_10"] = float(acc_10)

                # Accuracy @ 20%
                acc_20 = np.mean(abs_pct_error <= 0.20) * 100
                metrics["median_acc_20"] = float(acc_20)

            if np.any(mask):
                # Standard MAPE on filtered data
                mape = (
                    np.mean(np.abs((actuals[mask] - pred_median[mask]) / actuals[mask]))
                    * 100
                )
                metrics["median_mape"] = float(mape)

                # Also compute SMAPE (Symmetric MAPE) - more robust
                smape = (
                    np.mean(
                        2
                        * np.abs(actuals[mask] - pred_median[mask])
                        / (np.abs(actuals[mask]) + np.abs(pred_median[mask]) + 1e-8)
                    )
                    * 100
                )
                metrics["median_smape"] = float(smape)

                # Log filtering stats
                pct_filtered = (1 - np.mean(mask)) * 100
                self.logger.info(
                    f"MAPE calculation: excluded {pct_filtered:.1f}% near-zero samples (threshold={min_actual_threshold})"
                )
            else:
                metrics["median_mape"] = 0.0
                metrics["median_smape"] = 0.0
                metrics["median_acc_10"] = 0.0
                metrics["median_acc_20"] = 0.0
        else:
            metrics["median_r2"] = 0.0
            metrics["median_mape"] = 0.0
            metrics["median_bias"] = 0.0
            metrics["median_acc_10"] = 0.0
            metrics["median_acc_20"] = 0.0

        return metrics

    def _calibrate_predictions(self, predictions: pd.DataFrame) -> pd.DataFrame:
        """Apply post-hoc calibration to widen intervals."""
        if "q_50" not in predictions.columns:
            return predictions

        calibrated = predictions.copy()
        median = calibrated["q_50"]
        factor = self.config.calibration_factor
        min_ratio = self.config.min_interval_ratio

        # Scale intervals symmetrically around median
        for col in calibrated.columns:
            if col == "q_50":
                continue

            q_val = float(col.replace("q_", "")) / 100

            # Calculate current width from median
            width = np.abs(median - calibrated[col])

            # Target width: max of (scaled original width) OR (minimum proportional width)
            # Use abs(median) for ratio to handle potential negative predictions (though sales >= 0)
            target_width = np.maximum(width * factor, np.abs(median) * min_ratio)

            if q_val < 0.5:
                # Lower bound
                calibrated[col] = median - target_width
            else:
                # Upper bound
                calibrated[col] = median + target_width

        return calibrated

    def analyze_shap_importance(
        self,
        models: Dict[float, TrainingResult],
        X_data: pd.DataFrame,
        max_evals: int = 100,
    ) -> Dict[float, pd.DataFrame]:
        """
        Analyze SHAP importance for trained quantile models.

        Args:
            models: Dictionary of trained quantile models
            X_data: Feature data for SHAP analysis
            max_evals: Maximum evaluations for SHAP (unused, kept for API compatibility)

        Returns:
            Dictionary mapping quantile to SHAP importance DataFrame
        """
        try:
            import shap
            # import json removed to avoid shadowing/unbound local error
        except ImportError:
            self.logger.warning("SHAP not available. Install with: pip install shap")
            return {}

        shap_results = {}

        # Sample data for SHAP (avoid memory issues)
        n_samples = min(1000, len(X_data))
        sample_indices = np.random.RandomState(42).choice(
            len(X_data), n_samples, replace=False
        )
        X_sample = X_data.iloc[sample_indices].copy()

        # Encode categorical features using existing encoders
        X_sample_encoded, _ = self._encode_categorical_features(
            X_sample, self._encoders
        )

        self.logger.info(
            f"Starting SHAP analysis on {n_samples} samples for {len(models)} quantiles"
        )

        for quantile, result in models.items():
            try:
                self.logger.info(f"Computing SHAP for quantile {quantile}")

                # Create SHAP explainer for XGBoost - TreeExplainer is fastest
                explainer = shap.TreeExplainer(result.model)

                # Compute SHAP values using shap_values method (compatible with all shap versions)
                shap_values = explainer.shap_values(X_sample_encoded)

                # Extract importance scores (mean absolute SHAP value)
                if isinstance(shap_values, list):
                    # Multi-output case
                    importance_scores = np.abs(shap_values[0]).mean(axis=0)
                else:
                    # Single output
                    importance_scores = np.abs(shap_values).mean(axis=0)

                # Create importance DataFrame
                try:
                    shap_importance_df = pd.DataFrame(
                        {
                            "feature": X_sample_encoded.columns,  # Use X_sample_encoded.columns here
                            "shap_importance": importance_scores,  # Use importance_scores here
                        }
                    ).sort_values(by="shap_importance", ascending=False)

                    shap_results[quantile] = shap_importance_df
                    self.logger.info(f"SHAP analysis completed for quantile {quantile}")

                    # Save SHAP values (optional)
                    # Use unique name for json variable to avoid UnboundLocalError
                    shap_importance_df.to_json()
                    # (Code to save would go here if needed, but logging is sufficient for now)

                except Exception as e:
                    self.logger.warning(
                        f"Failed to process SHAP values for quantile {quantile}: {e}"
                    )
            except Exception as e:
                self.logger.error(f"SHAP analysis failed for quantile {quantile}: {e}")
                continue

        # Log top features across quantiles
        if shap_results:
            try:
                self._log_shap_summary(shap_results)
            except Exception as e:
                self.logger.error(f"SHAP summary logging failed: {e}")

        return shap_results

    def _log_shap_summary(self, shap_results: Dict[float, pd.DataFrame]) -> None:
        """Log summary of SHAP importance across quantiles."""
        self.logger.info("\n" + "=" * 60)
        self.logger.info("SHAP FEATURE IMPORTANCE SUMMARY")
        self.logger.info("=" * 60)

        # Get average importance across quantiles
        all_features = set()
        for df in shap_results.values():
            all_features.update(df["feature"].tolist())

        avg_importance = {}
        for feature in all_features:
            scores = []
            for quantile_df in shap_results.values():
                if feature in quantile_df["feature"].values:
                    score = quantile_df[quantile_df["feature"] == feature][
                        "shap_importance"
                    ].iloc[0]
                    scores.append(score)
            if scores:
                avg_importance[feature] = np.mean(scores)

        # Sort and display top 10 features
        top_features = sorted(avg_importance.items(), key=lambda x: x[1], reverse=True)[
            :10
        ]

        self.logger.info(f"{'Feature':<30} {'Avg SHAP Importance':<20}")
        self.logger.info("-" * 50)
        for feature, importance in top_features:
            self.logger.info(f"{feature:<30} {importance:<20.6f}")

        self.logger.info("=" * 60)

    def _print_evaluation_summary(self, results: Dict[float, TrainingResult]) -> None:
        """Print comprehensive evaluation summary for all trained quantiles."""
        print("=" * 80)
        print("XGBOOST QUANTILE REGRESSION TRAINING SUMMARY")
        print("=" * 80)

        print(
            f"{'Quantile':<10} {'Training Time (s)':<18} {'Best Iteration':<15} {'Best Score':<12} {'Val MAE':<10}"
        )
        print("-" * 80)

        total_time = 0
        for quantile, result in sorted(results.items()):
            total_time += result.training_time_seconds
            val_mae_str = (
                f"{result.validation_score:.4f}"
                if result.validation_score is not None
                else "N/A"
            )
            print(
                f"{quantile:<10.2f} {result.training_time_seconds:<18.1f} {result.best_iteration:<15d} {result.best_score:<12.4f} {val_mae_str:<10}"
            )

        print("-" * 80)
        print(f"{'Total Training Time:':<30} {total_time:.1f}s")
        print(f"{'Average Time per Quantile:':<30} {total_time / len(results):.1f}s")
        print(f"{'Memory Usage:':<30} {psutil.virtual_memory().percent:.1f}%")
        print("=" * 80)


def train_xgboost_pipeline(
    X_train: pd.DataFrame,
    y_train: pd.Series,
    X_val: pd.DataFrame = None,
    y_val: pd.Series = None,
    config: QuantileTrainerConfig = None,
) -> Tuple[XGBoostQuantileTrainer, Dict[float, TrainingResult]]:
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
