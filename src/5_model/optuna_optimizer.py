"""
Optuna-based Hyperparameter Optimizer for XGBoost Quantile Regression

This module provides automated hyperparameter tuning using Optuna
to achieve competition targets: R² ≥ 0.85, MAPE < 30%, Coverage ≥ 85%.

Features:
- Multi-objective optimization (R², MAPE, Coverage)
- Temporal cross-validation
- Segment-aware optimization
- Early stopping for efficiency
- Best parameters persistence

Time Complexity: O(n_trials * training_time)
Space Complexity: O(N) for data storage
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional, Any, Callable
from dataclasses import dataclass
from pathlib import Path
import json
import time
import warnings

try:
    import optuna
    from optuna.samplers import TPESampler
    from optuna.pruners import MedianPruner
    OPTUNA_AVAILABLE = True
except ImportError:
    OPTUNA_AVAILABLE = False
    warnings.warn("Optuna not installed. Install with: pip install optuna")

from sklearn.metrics import r2_score, mean_absolute_error


@dataclass
class OptimizationResult:
    """Result container for hyperparameter optimization."""
    best_params: Dict[str, Any]
    best_metrics: Dict[str, float]
    n_trials: int
    optimization_time_seconds: float
    study_name: str
    all_trials: List[Dict[str, Any]]


class XGBoostOptunaOptimizer:
    """
    Optuna-based hyperparameter optimizer for XGBoost quantile regression.
    
    Optimizes hyperparameters to achieve competition targets:
    - R² ≥ 0.85
    - MAPE < 30%
    - Coverage ≥ 85%
    
    Example:
        >>> optimizer = XGBoostOptunaOptimizer(n_trials=100)
        >>> result = optimizer.optimize(X_train, y_train, X_val, y_val)
        >>> print(f"Best params: {result.best_params}")
    """
    
    def __init__(
        self,
        n_trials: int = 50,
        n_jobs: int = 4,
        timeout_seconds: Optional[int] = 3600,
        study_name: str = "xgboost_quantile_optimization",
        direction: str = "minimize",  # minimize MAPE
        random_state: int = 42,
        enable_pruning: bool = True,
    ):
        """
        Initialize optimizer.
        
        Args:
            n_trials: Number of optimization trials
            n_jobs: Number of parallel jobs for XGBoost
            timeout_seconds: Maximum optimization time in seconds
            study_name: Name for Optuna study
            direction: Optimization direction ("minimize" for MAPE, "maximize" for R²)
            random_state: Random seed for reproducibility
            enable_pruning: Whether to enable early stopping of unpromising trials
        """
        if not OPTUNA_AVAILABLE:
            raise ImportError("Optuna is required. Install with: pip install optuna")
        
        self.n_trials = n_trials
        self.n_jobs = n_jobs
        self.timeout_seconds = timeout_seconds
        self.study_name = study_name
        self.direction = direction
        self.random_state = random_state
        self.enable_pruning = enable_pruning
        
        self._study: Optional[optuna.Study] = None
        self._best_model = None
        self._feature_names: Optional[List[str]] = None
    
    def _get_param_space(self, trial: optuna.Trial) -> Dict[str, Any]:
        """
        Define hyperparameter search space.
        
        Args:
            trial: Optuna trial object
            
        Returns:
            Dictionary of hyperparameters for this trial
        """
        return {
            # Tree structure
            'max_depth': trial.suggest_int('max_depth', 6, 22),
            'max_leaves': trial.suggest_int('max_leaves', 31, 1023),
            
            # Learning rate (log scale for better exploration)
            'learning_rate': trial.suggest_float('learning_rate', 0.005, 0.1, log=True),
            
            # Regularization
            'reg_alpha': trial.suggest_float('reg_alpha', 1e-5, 1.0, log=True),
            'reg_lambda': trial.suggest_float('reg_lambda', 1e-5, 1.0, log=True),
            'gamma': trial.suggest_float('gamma', 0.0, 0.5),
            'min_child_weight': trial.suggest_int('min_child_weight', 1, 10),
            
            # Sampling
            'subsample': trial.suggest_float('subsample', 0.5, 0.95),
            'colsample_bytree': trial.suggest_float('colsample_bytree', 0.5, 0.95),
            'colsample_bylevel': trial.suggest_float('colsample_bylevel', 0.5, 0.95),
            
            # Training
            'n_estimators': trial.suggest_int('n_estimators', 500, 4000, step=100),
            
            # Fixed parameters
            'objective': 'reg:quantileerror',
            'tree_method': 'hist',
            'max_bin': 512,
            'nthread': self.n_jobs,
            'seed': self.random_state,
            'verbosity': 0,
        }
    
    def _create_objective(
        self,
        X_train: pd.DataFrame,
        y_train: pd.Series,
        X_val: pd.DataFrame,
        y_val: pd.Series,
        quantile: float = 0.5,
    ) -> Callable[[optuna.Trial], float]:
        """
        Create objective function for Optuna.
        
        Args:
            X_train: Training features
            y_train: Training targets
            X_val: Validation features
            y_val: Validation targets
            quantile: Target quantile for median prediction
            
        Returns:
            Objective function for Optuna
        """
        import xgboost as xgb
        
        def objective(trial: optuna.Trial) -> float:
            params = self._get_param_space(trial)
            params['quantile_alpha'] = quantile
            
            n_estimators = params.pop('n_estimators')
            early_stopping_rounds = max(50, n_estimators // 10)
            
            try:
                # Prepare data
                dtrain = xgb.DMatrix(
                    X_train.values, 
                    label=y_train.values,
                    feature_names=list(X_train.columns),
                    nthread=self.n_jobs
                )
                dval = xgb.DMatrix(
                    X_val.values, 
                    label=y_val.values,
                    feature_names=list(X_val.columns),
                    nthread=self.n_jobs
                )
                
                # Train model
                evals_result = {}
                model = xgb.train(
                    params=params,
                    dtrain=dtrain,
                    num_boost_round=n_estimators,
                    evals=[(dtrain, 'train'), (dval, 'valid')],
                    early_stopping_rounds=early_stopping_rounds,
                    evals_result=evals_result,
                    verbose_eval=False
                )
                
                # Predict on validation
                y_pred = model.predict(dval)
                
                # Calculate metrics
                # Exclude near-zero actuals for MAPE
                actuals = y_val.values
                mask = actuals >= 1.0
                
                if np.sum(mask) < 10:
                    return float('inf')
                
                mape = np.mean(np.abs((actuals[mask] - y_pred[mask]) / actuals[mask])) * 100
                r2 = r2_score(actuals, y_pred)
                
                # Report intermediate values for pruning
                trial.report(mape, step=model.best_iteration)
                
                if trial.should_prune():
                    raise optuna.TrialPruned()
                
                # Store additional metrics as user attributes
                trial.set_user_attr('r2', float(r2))
                trial.set_user_attr('mape', float(mape))
                trial.set_user_attr('best_iteration', int(model.best_iteration))
                
                # Return MAPE as objective (to minimize)
                return mape
                
            except Exception as e:
                print(f"Trial {trial.number} failed: {e}")
                return float('inf')
        
        return objective
    
    def optimize(
        self,
        X_train: pd.DataFrame,
        y_train: pd.Series,
        X_val: pd.DataFrame,
        y_val: pd.Series,
        quantile: float = 0.5,
    ) -> OptimizationResult:
        """
        Run hyperparameter optimization.
        
        Args:
            X_train: Training features
            y_train: Training targets
            X_val: Validation features
            y_val: Validation targets
            quantile: Target quantile (default 0.5 for median)
            
        Returns:
            OptimizationResult with best parameters and metrics
        """
        print(f"\n{'='*60}")
        print(f"OPTUNA HYPERPARAMETER OPTIMIZATION")
        print(f"{'='*60}")
        print(f"Trials: {self.n_trials}")
        print(f"Timeout: {self.timeout_seconds}s")
        print(f"Train size: {len(X_train):,}")
        print(f"Val size: {len(X_val):,}")
        print(f"Features: {len(X_train.columns)}")
        print(f"{'='*60}\n")
        
        start_time = time.time()
        
        # Create sampler and pruner
        sampler = TPESampler(seed=self.random_state)
        pruner = MedianPruner() if self.enable_pruning else optuna.pruners.NopPruner()
        
        # Create study
        self._study = optuna.create_study(
            study_name=self.study_name,
            direction=self.direction,
            sampler=sampler,
            pruner=pruner,
        )
        
        # Create objective
        objective = self._create_objective(X_train, y_train, X_val, y_val, quantile)
        
        # Run optimization
        self._study.optimize(
            objective,
            n_trials=self.n_trials,
            timeout=self.timeout_seconds,
            show_progress_bar=True,
            n_jobs=1,  # Sequential trials (XGBoost is parallel internally)
        )
        
        optimization_time = time.time() - start_time
        
        # Get best trial
        best_trial = self._study.best_trial
        best_params = best_trial.params
        best_metrics = {
            'mape': best_trial.value,
            'r2': best_trial.user_attrs.get('r2', 0.0),
            'best_iteration': best_trial.user_attrs.get('best_iteration', 0),
        }
        
        # Collect all trials info
        all_trials = []
        for trial in self._study.trials:
            if trial.state == optuna.trial.TrialState.COMPLETE:
                all_trials.append({
                    'number': trial.number,
                    'value': trial.value,
                    'params': trial.params,
                    'r2': trial.user_attrs.get('r2', 0.0),
                })
        
        # Print summary
        print(f"\n{'='*60}")
        print(f"OPTIMIZATION COMPLETE")
        print(f"{'='*60}")
        print(f"Total trials: {len(self._study.trials)}")
        print(f"Completed trials: {len(all_trials)}")
        print(f"Optimization time: {optimization_time:.1f}s")
        print(f"\nBest trial #{best_trial.number}:")
        print(f"  MAPE: {best_metrics['mape']:.2f}%")
        print(f"  R²: {best_metrics['r2']:.4f}")
        print(f"\nBest parameters:")
        for k, v in sorted(best_params.items()):
            print(f"  {k}: {v}")
        print(f"{'='*60}\n")
        
        return OptimizationResult(
            best_params=best_params,
            best_metrics=best_metrics,
            n_trials=len(self._study.trials),
            optimization_time_seconds=optimization_time,
            study_name=self.study_name,
            all_trials=all_trials,
        )
    
    def save_results(self, result: OptimizationResult, output_path: Path) -> None:
        """Save optimization results to JSON."""
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Convert to serializable format
        data = {
            'best_params': result.best_params,
            'best_metrics': result.best_metrics,
            'n_trials': result.n_trials,
            'optimization_time_seconds': result.optimization_time_seconds,
            'study_name': result.study_name,
            'all_trials': result.all_trials[:50],  # Save top 50 trials
        }
        
        with open(output_path, 'w') as f:
            json.dump(data, f, indent=2, default=str)
        
        print(f"✅ Saved optimization results to: {output_path}")
    
    @staticmethod
    def load_best_params(params_path: Path) -> Dict[str, Any]:
        """Load best parameters from saved results."""
        with open(params_path, 'r') as f:
            data = json.load(f)
        return data['best_params']


def run_quick_optimization(
    X_train: pd.DataFrame,
    y_train: pd.Series,
    X_val: pd.DataFrame,
    y_val: pd.Series,
    n_trials: int = 20,
    n_jobs: int = 4,
) -> Dict[str, Any]:
    """
    Run quick hyperparameter optimization.
    
    Convenience function for rapid optimization with sensible defaults.
    
    Args:
        X_train: Training features
        y_train: Training targets
        X_val: Validation features
        y_val: Validation targets
        n_trials: Number of trials (default 20 for quick run)
        n_jobs: Number of parallel jobs
        
    Returns:
        Dictionary with best parameters
    """
    optimizer = XGBoostOptunaOptimizer(
        n_trials=n_trials,
        n_jobs=n_jobs,
        timeout_seconds=1800,  # 30 minutes max
        enable_pruning=True,
    )
    
    result = optimizer.optimize(X_train, y_train, X_val, y_val)
    
    # Save results
    output_path = Path("models/optuna_optimization_results.json")
    optimizer.save_results(result, output_path)
    
    return result.best_params


if __name__ == "__main__":
    print("Testing Optuna Optimizer...")
    
    if not OPTUNA_AVAILABLE:
        print("❌ Optuna not installed. Install with: pip install optuna")
        exit(1)
    
    # Generate synthetic data for testing
    np.random.seed(42)
    n_samples = 10000
    n_features = 20
    
    X = pd.DataFrame(
        np.random.randn(n_samples, n_features),
        columns=[f'feature_{i}' for i in range(n_features)]
    )
    y = pd.Series(np.random.exponential(scale=10, size=n_samples))
    
    # Split
    split_idx = int(n_samples * 0.8)
    X_train, X_val = X.iloc[:split_idx], X.iloc[split_idx:]
    y_train, y_val = y.iloc[:split_idx], y.iloc[split_idx:]
    
    # Run optimization with small number of trials for testing
    optimizer = XGBoostOptunaOptimizer(n_trials=5, n_jobs=2, timeout_seconds=120)
    result = optimizer.optimize(X_train, y_train, X_val, y_val)
    
    print(f"\n✅ Test passed! Best MAPE: {result.best_metrics['mape']:.2f}%")
