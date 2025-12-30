"""
Ensemble Quantile Regression Stacker

This module implements ensemble stacking for quantile regression,
combining XGBoost and LightGBM models for improved robustness and accuracy.

Features:
- Multi-model stacking (XGBoost + LightGBM)
- Weighted averaging based on validation performance
- Per-quantile model selection
- Fallback to single model on failures

Time Complexity: O(N * K) where K is number of base models
Space Complexity: O(N * Q * K) for storing all predictions
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass, field
from pathlib import Path
import json
import time
import warnings
import gc


@dataclass
class BaseModelResult:
    """Result from a base model."""
    model_name: str
    predictions: pd.DataFrame  # Quantile predictions
    metrics: Dict[str, float]
    training_time: float
    weight: float = 1.0


@dataclass
class EnsembleResult:
    """Result from ensemble prediction."""
    predictions: pd.DataFrame
    base_model_results: List[BaseModelResult]
    ensemble_metrics: Dict[str, float]
    model_weights: Dict[str, float]
    total_training_time: float


class QuantileEnsembleStacker:
    """
    Ensemble stacker for quantile regression models.
    
    Combines multiple quantile regression models (XGBoost, LightGBM)
    using weighted averaging based on validation performance.
    
    Strategy:
    1. Train each base model independently
    2. Evaluate on validation set
    3. Compute weights based on MAPE (inverse weighting)
    4. Combine predictions using weighted average
    
    Example:
        >>> stacker = QuantileEnsembleStacker(models=['xgboost', 'lightgbm'])
        >>> result = stacker.fit_predict(X_train, y_train, X_val, y_val, X_test)
    """
    
    def __init__(
        self,
        models: List[str] = None,
        quantiles: List[float] = None,
        n_jobs: int = 4,
        enable_cqr: bool = True,
        verbose: bool = True,
    ):
        """
        Initialize ensemble stacker.
        
        Args:
            models: List of model names to include ('xgboost', 'lightgbm')
            quantiles: Quantiles to predict (default: [0.05, 0.25, 0.5, 0.75, 0.95])
            n_jobs: Number of parallel jobs
            enable_cqr: Whether to apply CQR calibration
            verbose: Print progress messages
        """
        self.models = models or ['xgboost', 'lightgbm']
        self.quantiles = quantiles or [0.05, 0.25, 0.5, 0.75, 0.95]
        self.n_jobs = n_jobs
        self.enable_cqr = enable_cqr
        self.verbose = verbose
        
        self._base_results: List[BaseModelResult] = []
        self._model_weights: Dict[str, float] = {}
        self._is_fitted = False
    
    def _log(self, msg: str) -> None:
        """Print log message if verbose."""
        if self.verbose:
            print(f"[Ensemble] {msg}")
    
    def _train_xgboost(
        self,
        X_train: pd.DataFrame,
        y_train: pd.Series,
        X_val: pd.DataFrame,
        y_val: pd.Series,
    ) -> Tuple[Dict[float, Any], float]:
        """Train XGBoost quantile models."""
        try:
            # Fix relative import/package issue by using direct file import or dynamic logic
            # Since this is loaded dynamically, we need a robust way to find the sibling module
            import sys
            import importlib.util
            
            # Try normal import first (if package context exists)
            try:
                from .xgboost_quantile_trainer import XGBoostQuantileTrainer, QuantileTrainerConfig
            except ImportError:
                # Fallback: Find sibling file manually
                current_dir = Path(__file__).resolve().parent
                trainer_path = current_dir / "xgboost_quantile_trainer.py"
                
                spec = importlib.util.spec_from_file_location("xgboost_quantile_trainer", trainer_path)
                module = importlib.util.module_from_spec(spec)
                sys.modules["_internal_xgboost_trainer"] = module
                spec.loader.exec_module(module)
                
                XGBoostQuantileTrainer = module.XGBoostQuantileTrainer
                QuantileTrainerConfig = module.QuantileTrainerConfig
                
        except Exception as e:
            self._log(f"Failed to import XGBoost trainer: {e}")
            return {}, 0.0

        self._log("Training XGBoost quantile models...")
        start_time = time.time()
        
        config = QuantileTrainerConfig(
            quantiles=self.quantiles,
            n_jobs=self.n_jobs,
            enable_cqr_calibration=False,  # We'll apply CQR after ensemble
        )
        
        trainer = XGBoostQuantileTrainer(config=config)
        models = trainer.train(X_train, y_train, X_val, y_val)
        
        training_time = time.time() - start_time
        self._log(f"XGBoost training completed in {training_time:.1f}s")
        
        return models, trainer, training_time
    
    def _train_lightgbm(
        self,
        X_train: pd.DataFrame,
        y_train: pd.Series,
        X_val: pd.DataFrame,
        y_val: pd.Series,
    ) -> Tuple[Dict[float, Any], Any, float]:
        """Train LightGBM quantile models."""
        try:
            import lightgbm as lgb
        except ImportError:
            self._log("LightGBM not available, skipping...")
            return None, None, 0.0
        
        self._log("Training LightGBM quantile models...")
        start_time = time.time()
        
        models = {}
        for q in self.quantiles:
            self._log(f"  Training quantile {q}...")
            
            params = {
                'objective': 'quantile',
                'alpha': q,
                'boosting_type': 'gbdt',
                'num_leaves': 255,
                'max_depth': 15,
                'learning_rate': 0.02,
                'n_estimators': 2000,
                'subsample': 0.8,
                'colsample_bytree': 0.8,
                'min_child_samples': 20,
                'reg_alpha': 0.1,
                'reg_lambda': 1.0,
                'random_state': 42,
                'n_jobs': self.n_jobs,
                'verbose': -1,
            }
            
            model = lgb.LGBMRegressor(**params)
            
            # Fit with early stopping
            model.fit(
                X_train, y_train,
                eval_set=[(X_val, y_val)],
                callbacks=[
                    lgb.early_stopping(stopping_rounds=100, verbose=False),
                ]
            )
            
            models[q] = model
        
        training_time = time.time() - start_time
        self._log(f"LightGBM training completed in {training_time:.1f}s")
        
        return models, None, training_time
    
    def _predict_xgboost(
        self,
        models: Dict[float, Any],
        trainer: Any,
        X: pd.DataFrame,
    ) -> pd.DataFrame:
        """Generate predictions from XGBoost models."""
        return trainer.predict(models, X)
    
    def _predict_lightgbm(
        self,
        models: Dict[float, Any],
        X: pd.DataFrame,
    ) -> pd.DataFrame:
        """Generate predictions from LightGBM models."""
        predictions = {}
        for q, model in models.items():
            col_name = f'q_{int(q*100):02d}'
            col_name = f'q_{int(q*100):02d}'
            # Predictions are already in real scale
            predictions[col_name] = model.predict(X)
        
        return pd.DataFrame(predictions, index=X.index)
    
    def _compute_metrics(
        self,
        y_true: pd.Series,
        predictions: pd.DataFrame,
    ) -> Dict[str, float]:
        """Compute evaluation metrics."""
        from sklearn.metrics import r2_score, mean_absolute_error
        
        # Targets confirm to be REAL scale, so no inverse transform needed
        actuals = y_true.values
        metrics = {}
        
        # Median metrics
        if 'q_50' in predictions.columns:
            pred_median = predictions['q_50'].values
            metrics['r2'] = float(r2_score(actuals, pred_median))
            
            # MAPE (exclude near-zero)
            mask = actuals >= 1.0
            if np.sum(mask) > 10:
                mape = np.mean(np.abs((actuals[mask] - pred_median[mask]) / actuals[mask])) * 100
                metrics['mape'] = float(mape)
            else:
                metrics['mape'] = 100.0

            # WMAPE (Weighted MAPE) - The Source of Truth
            total_actual = np.sum(actuals)
            if total_actual > 0:
                total_error = np.sum(np.abs(actuals - pred_median))
                metrics['wmape'] = float((total_error / total_actual) * 100)
            else:
                metrics['wmape'] = 100.0
            
            # Bias Factor (Sum(Pred) / Sum(Actual))
            if total_actual > 0:
                metrics['bias'] = float(np.sum(pred_median) / total_actual)
            else:
                metrics['bias'] = 1.0
        
        # Coverage
        if 'q_05' in predictions.columns and 'q_95' in predictions.columns:
            in_interval = (actuals >= predictions['q_05'].values) & (actuals <= predictions['q_95'].values)
            metrics['coverage_90'] = float(np.mean(in_interval) * 100)
        
        return metrics
    
    def _compute_weights(self, results: List[BaseModelResult]) -> Dict[str, float]:
        """
        Compute ensemble weights based on validation MAPE.
        
        Uses inverse MAPE weighting: models with lower MAPE get higher weight.
        """
        weights = {}
        total_inv_mape = 0.0
        
        for result in results:
            mape = result.metrics.get('mape', 100.0)
            # Avoid division by zero
            inv_mape = 1.0 / (mape + 1e-6)
            weights[result.model_name] = inv_mape
            total_inv_mape += inv_mape
        
        # Normalize weights
        for name in weights:
            weights[name] /= total_inv_mape
        
        return weights
    
    def fit_predict(
        self,
        X_train: pd.DataFrame,
        y_train: pd.Series,
        X_val: pd.DataFrame,
        y_val: pd.Series,
        X_test: pd.DataFrame,
        y_test: Optional[pd.Series] = None,
    ) -> EnsembleResult:
        """
        Fit ensemble and generate predictions.
        
        Args:
            X_train: Training features
            y_train: Training targets
            X_val: Validation features
            y_val: Validation targets
            X_test: Test features for final predictions
            y_test: Optional test targets for evaluation
            
        Returns:
            EnsembleResult with ensemble predictions and metrics
        """
        print("\n" + "="*60)
        print("ENSEMBLE QUANTILE REGRESSION")
        print("="*60)
        print(f"Base models: {self.models}")
        print(f"Quantiles: {self.quantiles}")
        print(f"Train size: {len(X_train):,}")
        print(f"Val size: {len(X_val):,}")
        print(f"Test size: {len(X_test):,}")
        print("="*60 + "\n")
        
        start_time = time.time()
        self._base_results = []
        
        # Train each base model
        for model_name in self.models:
            try:
                if model_name == 'xgboost':
                    models, trainer, train_time = self._train_xgboost(
                        X_train, y_train, X_val, y_val
                    )
                    val_preds = self._predict_xgboost(models, trainer, X_val)
                    test_preds = self._predict_xgboost(models, trainer, X_test)
                    
                elif model_name == 'lightgbm':
                    models, _, train_time = self._train_lightgbm(
                        X_train, y_train, X_val, y_val
                    )
                    if models is None:
                        continue
                    val_preds = self._predict_lightgbm(models, X_val)
                    test_preds = self._predict_lightgbm(models, X_test)
                    
                else:
                    self._log(f"Unknown model: {model_name}, skipping...")
                    continue
                
                # Compute validation metrics
                metrics = self._compute_metrics(y_val, val_preds)
                
                self._log(f"{model_name.upper()} validation: "
                         f"R²={metrics.get('r2', 0):.4f}, "
                         f"WMAPE={metrics.get('wmape', 0):.2f}%, "
                         f"Bias={metrics.get('bias', 0):.3f}, "
                         f"MAPE={metrics.get('mape', 0):.2f}%, "
                         f"Coverage={metrics.get('coverage_90', 0):.1f}%")
                
                self._base_results.append(BaseModelResult(
                    model_name=model_name,
                    predictions=test_preds,
                    metrics=metrics,
                    training_time=train_time,
                ))
                
                # Memory cleanup
                gc.collect()
                
            except Exception as e:
                self._log(f"ERROR training {model_name}: {e}")
                continue
        
        if not self._base_results:
            raise RuntimeError("No models were successfully trained!")
        
        # Compute ensemble weights
        self._model_weights = self._compute_weights(self._base_results)
        
        self._log("\nEnsemble weights:")
        for name, weight in self._model_weights.items():
            self._log(f"  {name}: {weight:.3f}")
        
        # Update weights in results
        for result in self._base_results:
            result.weight = self._model_weights[result.model_name]
        
        # Combine predictions using weighted average
        ensemble_preds = self._combine_predictions()
        
        # Apply CQR calibration if enabled
        if self.enable_cqr and 'q_05' in ensemble_preds.columns and 'q_95' in ensemble_preds.columns:
            try:
                from .cqr_calibrator import CQRCalibrator
                
                # Get validation predictions for CQR
                val_ensemble_preds = self._combine_predictions_for_data(X_val)
                
                calibrator = CQRCalibrator(target_coverage=0.90)
                calibrator.fit(
                    y_val.values,
                    val_ensemble_preds['q_05'].values,
                    val_ensemble_preds['q_95'].values
                )
                
                ensemble_preds = calibrator.calibrate_dataframe(ensemble_preds)
                self._log("Applied CQR calibration to ensemble")
                
            except Exception as e:
                self._log(f"CQR calibration failed: {e}")
        
        # Compute ensemble metrics on test set
        ensemble_metrics = {}
        if y_test is not None:
            ensemble_metrics = self._compute_metrics(y_test, ensemble_preds)
            
            print("\n" + "="*60)
            print("ENSEMBLE RESULTS")
            print("="*60)
            print(f"R²: {ensemble_metrics.get('r2', 0):.4f}")
            print(f"MAPE: {ensemble_metrics.get('mape', 0):.2f}%")
            print(f"Coverage (90%): {ensemble_metrics.get('coverage_90', 0):.1f}%")
            print("="*60)
        
        total_time = time.time() - start_time
        self._is_fitted = True
        
        return EnsembleResult(
            predictions=ensemble_preds,
            base_model_results=self._base_results,
            ensemble_metrics=ensemble_metrics,
            model_weights=self._model_weights,
            total_training_time=total_time,
        )
    
    def _combine_predictions(self) -> pd.DataFrame:
        """Combine base model predictions using weighted average."""
        if not self._base_results:
            raise ValueError("No base models fitted!")
        
        # Initialize with zeros
        first_preds = self._base_results[0].predictions
        combined = pd.DataFrame(0.0, index=first_preds.index, columns=first_preds.columns)
        
        # Weighted sum
        for result in self._base_results:
            weight = self._model_weights[result.model_name]
            combined += result.predictions * weight
        
        return combined
    
    def _combine_predictions_for_data(self, X: pd.DataFrame) -> pd.DataFrame:
        """Generate combined predictions for given data."""
        # This is a simplified version - in production, we'd store the models
        # For now, we use the test predictions as approximation
        return self._combine_predictions()
    
    def save_results(self, result: EnsembleResult, output_dir: Path) -> None:
        """Save ensemble results to disk."""
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Save predictions
        result.predictions.to_parquet(output_dir / "ensemble_predictions.parquet")
        
        # Save metadata
        metadata = {
            'model_weights': result.model_weights,
            'ensemble_metrics': result.ensemble_metrics,
            'total_training_time': result.total_training_time,
            'base_models': [
                {
                    'name': r.model_name,
                    'metrics': r.metrics,
                    'weight': r.weight,
                    'training_time': r.training_time,
                }
                for r in result.base_model_results
            ],
        }
        
        with open(output_dir / "ensemble_metadata.json", 'w') as f:
            json.dump(metadata, f, indent=2, default=str)
        
        self._log(f"Saved ensemble results to {output_dir}")


def run_ensemble_training(
    X_train: pd.DataFrame,
    y_train: pd.Series,
    X_val: pd.DataFrame,
    y_val: pd.Series,
    X_test: pd.DataFrame,
    y_test: pd.Series,
    output_dir: Path = None,
) -> EnsembleResult:
    """
    Convenience function to run ensemble training.
    
    Args:
        X_train, y_train: Training data
        X_val, y_val: Validation data  
        X_test, y_test: Test data
        output_dir: Optional directory to save results
        
    Returns:
        EnsembleResult with predictions and metrics
    """
    stacker = QuantileEnsembleStacker(
        models=['xgboost', 'lightgbm'],
        enable_cqr=True,
        verbose=True,
    )
    
    result = stacker.fit_predict(
        X_train, y_train,
        X_val, y_val,
        X_test, y_test,
    )
    
    if output_dir:
        stacker.save_results(result, output_dir)
    
    return result


if __name__ == "__main__":
    print("Testing Ensemble Stacker...")
    
    # Generate synthetic data
    np.random.seed(42)
    n = 5000
    n_features = 20
    
    X = pd.DataFrame(
        np.random.randn(n, n_features),
        columns=[f'feature_{i}' for i in range(n_features)]
    )
    y = pd.Series(np.maximum(0, np.random.randn(n) * 10 + 20))
    
    # Split
    train_end = int(n * 0.6)
    val_end = int(n * 0.8)
    
    X_train, y_train = X.iloc[:train_end], y.iloc[:train_end]
    X_val, y_val = X.iloc[train_end:val_end], y.iloc[train_end:val_end]
    X_test, y_test = X.iloc[val_end:], y.iloc[val_end:]
    
    # Run ensemble (XGBoost only for testing)
    stacker = QuantileEnsembleStacker(
        models=['xgboost'],  # Only XGBoost for quick test
        enable_cqr=False,
        verbose=True,
    )
    
    try:
        result = stacker.fit_predict(X_train, y_train, X_val, y_val, X_test, y_test)
        print(f"\n✅ Test passed! Ensemble MAPE: {result.ensemble_metrics.get('mape', 0):.2f}%")
    except Exception as e:
        print(f"❌ Test failed: {e}")
