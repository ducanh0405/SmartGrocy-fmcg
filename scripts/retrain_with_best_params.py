#!/usr/bin/env python3
"""
Retrain LightGBM Models with Optimized Parameters
================================================

Load best parameters from optimization and retrain all quantile models.
Compare performance before and after optimization.

Features:
- Load optimized parameters
- Retrain all 5 quantile models
- Compare metrics with baseline models
- Generate comparison report
- Validate on test set
"""

import sys
import os
import json
import time
from pathlib import Path
from typing import Dict, Any, Tuple
import warnings
warnings.filterwarnings('ignore')

import numpy as np
import pandas as pd
import lightgbm as lgb
from sklearn.metrics import r2_score, mean_absolute_error, mean_absolute_percentage_error
from sklearn.model_selection import cross_val_score

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

try:
    from src.feature_enrichment.core import PipelineLogger
except ImportError:
    class PipelineLogger:
        def __init__(self, name):
            self.name = name
        def info(self, msg): print(f"INFO [{self.name}]: {msg}")
        def warning(self, msg): print(f"WARNING [{self.name}]: {msg}")
        def error(self, msg): print(f"ERROR [{self.name}]: {msg}")


class ModelRetrainer:
    """Retrain LightGBM models with optimized parameters."""

    def __init__(self):
        self.logger = PipelineLogger("ModelRetrainer")
        self.models_dir = Path("models/lightgbm_quantile")
        self.reports_dir = Path("reports")
        self.data_dir = Path("data")

        # Load best parameters
        self.best_params = self._load_best_params()
        self.logger.info("Loaded optimized parameters")

        # Load data
        self.X_train, self.X_test, self.y_train, self.y_test = self._load_data()
        self.logger.info(f"Loaded training data: {self.X_train.shape}")

    def _load_best_params(self) -> Dict[str, Any]:
        """Load best parameters from optimization."""
        params_file = self.models_dir / "best_params.json"
        if not params_file.exists():
            raise FileNotFoundError(f"Best parameters file not found: {params_file}")

        with open(params_file, 'r') as f:
            data = json.load(f)

        return data['best_params']

    def _load_data(self) -> Tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
        """Load train/test data."""
        splits_dir = self.data_dir / "splits"

        X_train = pd.read_parquet(splits_dir / "X_train.parquet")
        X_test = pd.read_parquet(splits_dir / "X_test.parquet")
        y_train = pd.read_parquet(splits_dir / "y_train.parquet").iloc[:, 0]
        y_test = pd.read_parquet(splits_dir / "y_test.parquet").iloc[:, 0]

        # Encode categorical features
        X_train, X_test = self._encode_categorical_features(X_train, X_test)

        return X_train, X_test, y_train, y_test

    def _encode_categorical_features(self, X_train: pd.DataFrame, X_test: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """Encode categorical features."""
        from sklearn.preprocessing import LabelEncoder

        X_train_encoded = X_train.copy()
        X_test_encoded = X_test.copy()

        categorical_cols = X_train.select_dtypes(include=['category', 'object']).columns

        for col in categorical_cols:
            encoder = LabelEncoder()
            combined_data = pd.concat([X_train[col], X_test[col]], ignore_index=True)
            encoder.fit(combined_data)

            X_train_encoded[col] = encoder.transform(X_train[col])
            X_test_encoded[col] = encoder.transform(X_test[col])

        # Convert to float32
        X_train_encoded = X_train_encoded.astype(np.float32)
        X_test_encoded = X_test_encoded.astype(np.float32)

        return X_train_encoded, X_test_encoded

    def retrain_models(self) -> Dict[str, Any]:
        """Retrain all quantile models with optimized parameters."""
        self.logger.info("Retraining quantile models with optimized parameters...")

        quantiles = [0.05, 0.25, 0.5, 0.75, 0.95]
        models = {}
        training_results = {}

        # Base parameters (same for all quantiles)
        base_params = self.best_params.copy()
        base_params.update({
            'objective': 'quantile',
            'metric': 'quantile',
            'boosting_type': 'gbdt',
            'verbosity': -1,
            'seed': 42
        })

        for quantile in quantiles:
            self.logger.info(f"Training quantile {quantile}...")

            # Set quantile-specific parameter
            params = base_params.copy()
            params['alpha'] = quantile

            # Create datasets
            train_data = lgb.Dataset(self.X_train, label=self.y_train)
            test_data = lgb.Dataset(self.X_test, label=self.y_test, reference=train_data)

            # Train model
            start_time = time.time()
            model = lgb.train(
                params,
                train_data,
                valid_sets=[train_data, test_data],
                callbacks=[
                    lgb.early_stopping(50, verbose=False),
                    lgb.log_evaluation(0)
                ]
            )
            training_time = time.time() - start_time

            # Save model
            model_filename = f"model_q_{int(quantile*100):02d}_optimized.pkl"
            model_path = self.models_dir / model_filename
            model.save_model(str(model_path))

            # Evaluate model
            train_pred = model.predict(self.X_train)
            test_pred = model.predict(self.X_test)

            metrics = {
                'train_r2': r2_score(self.y_train, train_pred),
                'test_r2': r2_score(self.y_test, test_pred),
                'train_mae': mean_absolute_error(self.y_train, train_pred),
                'test_mae': mean_absolute_error(self.y_test, test_pred),
                'train_mape': mean_absolute_percentage_error(self.y_train, train_pred),
                'test_mape': mean_absolute_percentage_error(self.y_test, test_pred),
                'best_iteration': model.best_iteration,
                'training_time': training_time
            }

            models[quantile] = model
            training_results[quantile] = metrics

            self.logger.info(f"Q{int(quantile*100):02d} - Test R²: {metrics['test_r2']:.4f}")
        return models, training_results

    def compare_with_baseline(self, optimized_results: Dict[str, Any]) -> Dict[str, Any]:
        """Compare optimized models with baseline models."""
        self.logger.info("Comparing with baseline models...")

        # Load baseline evaluation metrics
        baseline_file = Path("data/4_predictions/evaluation_metrics.json")
        if not baseline_file.exists():
            self.logger.warning("Baseline metrics not found, skipping comparison")
            return {}

        with open(baseline_file, 'r') as f:
            baseline_data = json.load(f)

        baseline_metrics = baseline_data['metrics']

        comparison = {}
        quantiles = [0.05, 0.25, 0.5, 0.75, 0.95]

        for quantile in quantiles:
            q_key = f"q_{int(quantile*100):02d}"

            baseline_r2 = baseline_metrics.get(f"{q_key}_r2", 0)
            optimized_r2 = optimized_results[quantile]['test_r2']

            r2_improvement = optimized_r2 - baseline_r2

            comparison[quantile] = {
                'baseline_r2': baseline_r2,
                'optimized_r2': optimized_r2,
                'r2_improvement': r2_improvement,
                'improvement_pct': (r2_improvement / baseline_r2 * 100) if baseline_r2 > 0 else 0
            }

        # Overall improvement
        baseline_median_r2 = baseline_metrics.get('median_r2', 0)
        optimized_median_r2 = optimized_results[0.5]['test_r2']
        overall_improvement = optimized_median_r2 - baseline_median_r2

        comparison['overall'] = {
            'baseline_median_r2': baseline_median_r2,
            'optimized_median_r2': optimized_median_r2,
            'overall_improvement': overall_improvement,
            'success': overall_improvement >= 0.03  # Target improvement
        }

        return comparison

    def generate_comparison_report(self, optimized_results: Dict[str, Any], comparison: Dict[str, Any]) -> Dict[str, Any]:
        """Generate comprehensive comparison report."""
        self.logger.info("Generating comparison report...")

        report = {
            'timestamp': time.time(),
            'optimization_applied': True,
            'best_params': self.best_params,
            'optimized_results': optimized_results,
            'comparison': comparison,
            'target_achievement': comparison.get('overall', {}).get('success', False),
            'summary': {
                'baseline_median_r2': comparison.get('overall', {}).get('baseline_median_r2', 0),
                'optimized_median_r2': comparison.get('overall', {}).get('optimized_median_r2', 0),
                'improvement': comparison.get('overall', {}).get('overall_improvement', 0),
                'target_met': comparison.get('overall', {}).get('success', False)
            }
        }

        # Save report
        report_path = self.reports_dir / "optimization_comparison_report.json"
        with open(report_path, 'w') as f:
            json.dump(report, f, indent=2, default=str)

        self.logger.info(f"Comparison report saved to {report_path}")

        return report


def main():
    """Main execution function."""
    print("LightGBM Model Retraining with Optimized Parameters")
    print("=" * 60)

    try:
        # Initialize retrainer
        retrainer = ModelRetrainer()

        # Retrain models
        models, optimized_results = retrainer.retrain_models()

        # Compare with baseline
        comparison = retrainer.compare_with_baseline(optimized_results)

        # Generate report
        report = retrainer.generate_comparison_report(optimized_results, comparison)

        # Print results
        print("\n" + "=" * 60)
        print("RETRAINING COMPLETED")
        print("=" * 60)

        print("BEFORE/AFTER COMPARISON:")
        if comparison:
            baseline_r2 = comparison['overall']['baseline_median_r2']
            optimized_r2 = comparison['overall']['optimized_median_r2']
            improvement = comparison['overall']['overall_improvement']

            print(f"Baseline R²: {baseline_r2:.4f}")
            print(f"Optimized R²: {optimized_r2:.4f}")
            print(f"Improvement: {improvement:.4f}")
            if improvement >= 0.03:
                print("✅ TARGET ACHIEVED: R² improved by ≥0.03")
            else:
                print("❌ TARGET NOT MET: R² improvement < 0.03")

        print(f"\nOptimized models saved to: models/lightgbm_quantile/")
        print(f"Comparison report: reports/optimization_comparison_report.json")

        print("\nINDIVIDUAL QUANTILE RESULTS:")
        for quantile, metrics in optimized_results.items():
            print(f"Q{int(quantile*100):02d} - Test R²: {metrics['test_r2']:.4f}")
        print("=" * 60)

    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()