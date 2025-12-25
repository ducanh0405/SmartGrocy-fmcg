#!/usr/bin/env python3
"""
LightGBM Hyperparameter Optimization using Optuna
==================================================

Automated Bayesian optimization for LightGBM quantile regression models.
Optimizes hyperparameters to maximize R² score on validation set.

Features:
- Bayesian optimization with Optuna
- Parallel trials execution
- Checkpointing and resume capability
- Comprehensive visualization
- Production-ready logging

Usage:
    python scripts/optimize_lightgbm.py --n-trials 100 --n-jobs 4
    python scripts/optimize_lightgbm.py --resume --n-trials 50
"""

import sys
import os
import argparse
import json
import time
import logging
from pathlib import Path
from typing import Dict, Any, Tuple
import warnings
warnings.filterwarnings('ignore')

import numpy as np
import pandas as pd
import lightgbm as lgb
from sklearn.metrics import r2_score, mean_absolute_error
from sklearn.model_selection import train_test_split
import optuna
from optuna.samplers import TPESampler
from optuna.pruners import MedianPruner
import joblib
from tqdm import tqdm

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

try:
    from src.feature_enrichment.core import PipelineLogger
except ImportError:
    # Fallback logger
    class PipelineLogger:
        def __init__(self, name):
            self.name = name
        def info(self, msg): print(f"INFO [{self.name}]: {msg}")
        def warning(self, msg): print(f"WARNING [{self.name}]: {msg}")
        def error(self, msg): print(f"ERROR [{self.name}]: {msg}")


class LightGBMOptimizer:
    """LightGBM hyperparameter optimizer using Optuna."""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = PipelineLogger("LightGBMOptimizer")

        # Create directories
        self.models_dir = Path("models/lightgbm_quantile")
        self.reports_dir = Path("reports")
        self.plots_dir = self.reports_dir / "optimization_plots"
        self.optuna_db_path = Path("models/optuna_study.db")

        for dir_path in [self.models_dir, self.reports_dir, self.plots_dir]:
            dir_path.mkdir(parents=True, exist_ok=True)

        # Load and prepare data
        self.X_train, self.X_val, self.y_train, self.y_val = self._prepare_data()

        self.logger.info(f"Training data: {self.X_train.shape}, Validation data: {self.X_val.shape}")

    def _prepare_data(self) -> Tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
        """Prepare train/validation split for optimization."""
        self.logger.info("Preparing data for optimization...")

        # Load train data
        splits_dir = Path("data/splits")
        X_train_path = splits_dir / "X_train.parquet"
        y_train_path = splits_dir / "y_train.parquet"

        if not X_train_path.exists() or not y_train_path.exists():
            raise FileNotFoundError(f"Training data not found in {splits_dir}")

        X_train = pd.read_parquet(X_train_path)
        y_train = pd.read_parquet(y_train_path).iloc[:, 0]

        # Create validation split from training data (80/20)
        X_train_split, X_val_split, y_train_split, y_val_split = train_test_split(
            X_train, y_train,
            test_size=0.2,
            random_state=42,
            shuffle=False  # Preserve temporal order
        )

        # Encode categorical features
        X_train_split, X_val_split = self._encode_categorical_features(X_train_split, X_val_split)

        self.logger.info(f"Train split: {X_train_split.shape}, Validation split: {X_val_split.shape}")
        return X_train_split, X_val_split, y_train_split, y_val_split

    def _encode_categorical_features(self, X_train: pd.DataFrame, X_val: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """Encode categorical features for LightGBM."""
        from sklearn.preprocessing import LabelEncoder

        X_train_encoded = X_train.copy()
        X_val_encoded = X_val.copy()

        categorical_cols = X_train.select_dtypes(include=['category', 'object']).columns

        if len(categorical_cols) > 0:
            self.logger.info(f"Encoding {len(categorical_cols)} categorical columns")

            for col in categorical_cols:
                encoder = LabelEncoder()
                # Fit on combined data to handle all categories
                combined_data = pd.concat([X_train[col], X_val[col]], ignore_index=True)
                encoder.fit(combined_data)

                X_train_encoded[col] = encoder.transform(X_train[col])
                X_val_encoded[col] = encoder.transform(X_val[col])

        # Convert to float32 for LightGBM
        X_train_encoded = X_train_encoded.astype(np.float32)
        X_val_encoded = X_val_encoded.astype(np.float32)

        return X_train_encoded, X_val_encoded

    def _objective(self, trial: optuna.Trial) -> float:
        """Optuna objective function."""
        # Define search space
        params = {
            'objective': 'regression',
            'metric': 'rmse',
            'boosting_type': 'gbdt',
            'verbosity': -1,
            'seed': 42,
            'num_leaves': trial.suggest_int('num_leaves', 20, 50),
            'max_depth': trial.suggest_int('max_depth', 5, 10),
            'learning_rate': trial.suggest_float('learning_rate', 0.01, 0.1, log=True),
            'n_estimators': trial.suggest_int('n_estimators', 100, 500),
            'min_child_samples': trial.suggest_int('min_child_samples', 10, 50),
            'subsample': trial.suggest_float('subsample', 0.6, 1.0),
            'colsample_bytree': trial.suggest_float('colsample_bytree', 0.6, 1.0),
            'reg_alpha': trial.suggest_float('reg_alpha', 0.0, 1.0),
            'reg_lambda': trial.suggest_float('reg_lambda', 0.0, 1.0),
        }

        try:
            # Create datasets
            train_data = lgb.Dataset(self.X_train, label=self.y_train)
            val_data = lgb.Dataset(self.X_val, label=self.y_val, reference=train_data)

            # Train model
            model = lgb.train(
                params,
                train_data,
                valid_sets=[train_data, val_data],
                callbacks=[
                    lgb.early_stopping(20, verbose=False),
                    lgb.log_evaluation(0)
                ]
            )

            # Evaluate on validation set
            val_pred = model.predict(self.X_val)
            r2 = r2_score(self.y_val, val_pred)

            # Report intermediate results
            trial.set_user_attr('r2_score', r2)
            trial.set_user_attr('best_iteration', model.best_iteration)

            return r2

        except Exception as e:
            self.logger.warning(f"Trial {trial.number} failed: {e}")
            return float('-inf')

    def optimize(self) -> Dict[str, Any]:
        """Run hyperparameter optimization."""
        self.logger.info("Starting LightGBM hyperparameter optimization...")
        self.logger.info(f"Search space: {len(self.config['search_space'])} parameters")
        self.logger.info(f"Trials: {self.config['n_trials']}, Jobs: {self.config['n_jobs']}")

        # Create study
        study_name = "lightgbm_optimization"

        if self.config.get('resume', False) and self.optuna_db_path.exists():
            self.logger.info("Resuming previous study...")
            study = optuna.load_study(
                study_name=study_name,
                storage=f"sqlite:///{self.optuna_db_path}",
                sampler=TPESampler(seed=42),
                pruner=MedianPruner()
            )
        else:
            study = optuna.create_study(
                study_name=study_name,
                storage=f"sqlite:///{self.optuna_db_path}",
                sampler=TPESampler(seed=42),
                pruner=MedianPruner(),
                direction="maximize",
                load_if_exists=True
            )

        # Run optimization with progress bar
        with tqdm(total=self.config['n_trials'], desc="Optimization Progress") as pbar:
            def update_progress(study, trial):
                pbar.update(1)
                if trial.value is not None:
                    pbar.set_postfix({'best_r2': f"{study.best_value:.4f}"})

            study.optimize(
                self._objective,
                n_trials=self.config['n_trials'],
                n_jobs=self.config['n_jobs'],  # Uses 12 cores
                callbacks=[update_progress],
                catch=(Exception,),
                gc_after_trial=True  # Memory optimization
            )

        # Get best parameters and results
        best_params = study.best_params
        best_r2 = study.best_value
        best_trial = study.best_trial

        self.logger.info(f"Optimization completed!")
        self.logger.info(f"Best R²: {best_r2:.4f}")
        self.logger.info(f"Best trial: {best_trial.number}")
        self.logger.info(f"Total trials: {len(study.trials)}")

        # Save best parameters
        best_params_path = self.models_dir / "best_params.json"
        with open(best_params_path, 'w') as f:
            json.dump({
                'best_params': best_params,
                'best_r2': best_r2,
                'best_trial': best_trial.number,
                'total_trials': len(study.trials),
                'optimization_timestamp': time.time(),
                'study_name': study_name
            }, f, indent=2)

        self.logger.info(f"Best parameters saved to {best_params_path}")

        # Generate optimization report
        report = self._generate_report(study)
        return report

    def _generate_report(self, study: optuna.Study) -> Dict[str, Any]:
        """Generate comprehensive optimization report."""
        self.logger.info("Generating optimization report...")

        # Get top 10 trials
        top_trials = sorted(study.trials, key=lambda t: t.value if t.value is not None else float('-inf'), reverse=True)[:10]

        # Calculate statistics
        completed_trials = [t for t in study.trials if t.value is not None]
        r2_scores = [t.value for t in completed_trials]

        report = {
            'timestamp': time.time(),
            'study_name': study.study_name,
            'best_params': study.best_params,
            'best_value': study.best_value,
            'best_trial': study.best_trial.number,
            'total_trials': len(study.trials),
            'completed_trials': len(completed_trials),
            'failed_trials': len(study.trials) - len(completed_trials),
            'r2_statistics': {
                'mean': float(np.mean(r2_scores)),
                'std': float(np.std(r2_scores)),
                'min': float(np.min(r2_scores)),
                'max': float(np.max(r2_scores)),
                'median': float(np.median(r2_scores))
            },
            'top_10_trials': [
                {
                    'trial_number': trial.number,
                    'r2_score': trial.value,
                    'parameters': trial.params
                }
                for trial in top_trials if trial.value is not None
            ],
            'optimization_duration_seconds': None,  # Will be set by caller
            'config': self.config
        }

        # Save report
        report_path = self.reports_dir / "optimization_report.json"
        with open(report_path, 'w') as f:
            json.dump(report, f, indent=2, default=str)

        self.logger.info(f"Optimization report saved to {report_path}")

        # Generate visualizations
        self._generate_visualizations(study)

        return report

    def _generate_visualizations(self, study: optuna.Study):
        """Generate optimization visualizations."""
        self.logger.info("Generating optimization visualizations...")

        try:
            import matplotlib.pyplot as plt
            import seaborn as sns
            sns.set_style("whitegrid")

            # Plot 1: Optimization History
            plt.figure(figsize=(12, 6))
            optuna.visualization.matplotlib.plot_optimization_history(study)
            plt.title("LightGBM Optimization History")
            plt.tight_layout()
            plt.savefig(self.plots_dir / "optimization_history.png", dpi=300, bbox_inches='tight')
            plt.close()

            # Plot 2: Parameter Importance
            plt.figure(figsize=(12, 8))
            optuna.visualization.matplotlib.plot_param_importances(study)
            plt.title("Parameter Importance")
            plt.tight_layout()
            plt.savefig(self.plots_dir / "parameter_importance.png", dpi=300, bbox_inches='tight')
            plt.close()

            # Plot 3: Parallel Coordinate Plot
            plt.figure(figsize=(15, 8))
            optuna.visualization.matplotlib.plot_parallel_coordinate(study)
            plt.title("Parallel Coordinate Plot")
            plt.tight_layout()
            plt.savefig(self.plots_dir / "parallel_coordinate.png", dpi=300, bbox_inches='tight')
            plt.close()

            # Plot 4: Slice Plot
            plt.figure(figsize=(15, 10))
            optuna.visualization.matplotlib.plot_slice(study)
            plt.title("Slice Plot")
            plt.tight_layout()
            plt.savefig(self.plots_dir / "slice_plot.png", dpi=300, bbox_inches='tight')
            plt.close()

            self.logger.info(f"Visualizations saved to {self.plots_dir}")

        except ImportError:
            self.logger.warning("matplotlib/seaborn not available, skipping visualizations")
        except Exception as e:
            self.logger.error(f"Error generating visualizations: {e}")


def main():
    """Main execution function."""
    parser = argparse.ArgumentParser(description="LightGBM Hyperparameter Optimization")
    parser.add_argument('--n-trials', type=int, default=100,
                       help='Number of optimization trials')
    parser.add_argument('--n-jobs', type=int, default=1,
                       help='Number of parallel jobs')
    parser.add_argument('--resume', action='store_true',
                       help='Resume from previous study')
    parser.add_argument('--study-name', type=str, default='lightgbm_optimization',
                       help='Optuna study name')

    args = parser.parse_args()

    # Configuration
    config = {
        'n_trials': args.n_trials,
        'n_jobs': args.n_jobs,
        'resume': args.resume,
        'study_name': args.study_name,
        'search_space': {
            'num_leaves': [20, 50],
            'max_depth': [5, 10],
            'learning_rate': [0.01, 0.1],
            'n_estimators': [100, 500],
            'min_child_samples': [10, 50],
            'subsample': [0.6, 1.0],
            'colsample_bytree': [0.6, 1.0],
            'reg_alpha': [0.0, 1.0],
            'reg_lambda': [0.0, 1.0]
        }
    }

    # Initialize optimizer
    optimizer = LightGBMOptimizer(config)

    # Run optimization
    start_time = time.time()
    report = optimizer.optimize()
    duration = time.time() - start_time

    # Update report with duration
    report['optimization_duration_seconds'] = duration
    report_path = Path("reports/optimization_report.json")
    with open(report_path, 'w') as f:
        json.dump(report, f, indent=2, default=str)

    # Print final results
    print("\n" + "="*80)
    print("OPTIMIZATION COMPLETED")
    print("="*80)
    print(f"Best R² Score: {report['best_value']:.4f}")
    print(f"Total Trials: {report['total_trials']}")
    print(f"Duration: {duration:.1f} seconds")
    print(f"Study saved: models/optuna_study.db")
    print(f"Best params: models/lightgbm_quantile/best_params.json")
    print(f"Report: reports/optimization_report.json")
    print(f"Plots: reports/optimization_plots/")
    print("="*80)


if __name__ == "__main__":
    main()