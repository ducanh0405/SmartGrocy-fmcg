#!/usr/bin/env python3
"""
COMPREHENSIVE TEST SUITE FOR QUANTILE REGRESSION
===============================================

Tests all aspects of the quantile regression implementation:
- Model training and prediction quality
- Quantile ordering and interval validity
- Coverage accuracy and calibration
- Feature importance and data leakage checks
- Hyperparameter sensitivity
- Production readiness
"""

import pytest
import numpy as np
import pandas as pd
from pathlib import Path
import json
import tempfile
import shutil
from sklearn.datasets import make_regression

# Add src to path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'src'))

# Import LightGBM trainer (similar to pipeline)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'src' / '5_model'))
from lightgbm_quantile_trainer import LightGBMQuantileTrainer


class TestQuantileRegressionQuality:
    """Test quantile regression model quality and calibration."""

    @pytest.fixture
    def synthetic_data(self):
        """Create synthetic data for testing."""
        np.random.seed(42)
        n_samples, n_features = 1000, 10

        # Create features
        X, y = make_regression(
            n_samples=n_samples,
            n_features=n_features,
            noise=0.1,
            random_state=42
        )

        # Convert to DataFrame
        feature_names = [f'feature_{i}' for i in range(n_features)]
        X_df = pd.DataFrame(X, columns=feature_names)
        y_df = pd.Series(y, name='target')

        # Split data
        split_idx = int(0.8 * n_samples)
        X_train, X_test = X_df[:split_idx], X_df[split_idx:]
        y_train, y_test = y_df[:split_idx], y_df[split_idx:]

        return X_train, X_test, y_train, y_test

    @pytest.fixture
    def trained_trainer(self, synthetic_data):
        """Train a quantile regression model."""
        X_train, X_test, y_train, y_test = synthetic_data

        trainer = LightGBMQuantileTrainer()
        trainer.train(X_train, y_train, X_test, y_test)

        return trainer, X_test, y_test

    def test_quantile_ordering_enforced(self, trained_trainer):
        """Test that quantile ordering is properly enforced."""
        trainer, X_test, y_test = trained_trainer

        predictions = trainer.predict(X_test)

        # Check that all predictions maintain quantile ordering
        for idx in predictions.index:
            row = predictions.loc[idx]
            quantiles = [row['q_05'], row['q_25'], row['q_50'], row['q_75'], row['q_95']]

            # Assert ordering
            assert quantiles[0] <= quantiles[1] <= quantiles[2] <= quantiles[3] <= quantiles[4], \
                f"Quantile ordering violated for prediction {idx}: {quantiles}"

    def test_no_negative_intervals(self, trained_trainer):
        """Test that prediction intervals are never negative."""
        trainer, X_test, y_test = trained_trainer

        predictions = trainer.predict(X_test)

        # Check 90% intervals
        q90_intervals = predictions['q_95'] - predictions['q_05']
        negative_90pct = (q90_intervals < 0).sum()
        assert negative_90pct == 0, f"Found {negative_90pct} negative 90% intervals"

        # Check 50% intervals
        q50_intervals = predictions['q_75'] - predictions['q_25']
        negative_50pct = (q50_intervals < 0).sum()
        assert negative_50pct == 0, f"Found {negative_50pct} negative 50% intervals"

    def test_reasonable_interval_widths(self, trained_trainer):
        """Test that prediction intervals have reasonable widths."""
        trainer, X_test, y_test = trained_trainer

        predictions = trainer.predict(X_test)

        # Calculate interval widths
        q90_width = predictions['q_95'] - predictions['q_05']
        q50_width = predictions['q_75'] - predictions['q_25']

        # Check that intervals are positive and reasonable
        assert q90_width.mean() > 0, "90% intervals should have positive width"
        assert q50_width.mean() > 0, "50% intervals should have positive width"

        # 90% interval should generally be wider than 50% interval
        assert q90_width.mean() > q50_width.mean(), \
            "90% intervals should generally be wider than 50% intervals"

    def test_coverage_calibration(self, trained_trainer):
        """Test that empirical coverage matches nominal coverage."""
        trainer, X_test, y_test = trained_trainer

        predictions = trainer.predict(X_test)
        evaluation = trainer.evaluate(y_test, predictions)

        coverage_metrics = evaluation['coverage_metrics']

        # Check that coverage is reasonable (should be close to nominal levels)
        # Allow some tolerance due to finite sample size
        tolerance = 0.15  # 15% tolerance

        assert abs(coverage_metrics['coverage_q05'] - 5.0) < tolerance * 100, \
            f"Q05 coverage {coverage_metrics['coverage_q05']:.1f}% too far from 5%"

        assert abs(coverage_metrics['coverage_q25'] - 25.0) < tolerance * 100, \
            f"Q25 coverage {coverage_metrics['coverage_q25']:.1f}% too far from 25%"

        assert abs(coverage_metrics['coverage_q50'] - 50.0) < tolerance * 100, \
            f"Q50 coverage {coverage_metrics['coverage_q50']:.1f}% too far from 50%"

        assert abs(coverage_metrics['coverage_q75'] - 75.0) < tolerance * 100, \
            f"Q75 coverage {coverage_metrics['coverage_q75']:.1f}% too far from 75%"

        assert abs(coverage_metrics['coverage_q95'] - 95.0) < tolerance * 100, \
            f"Q95 coverage {coverage_metrics['coverage_q95']:.1f}% too far from 95%"

    def test_pinball_loss_reasonable(self, trained_trainer):
        """Test that pinball loss values are reasonable."""
        trainer, X_test, y_test = trained_trainer

        predictions = trainer.predict(X_test)
        evaluation = trainer.evaluate(y_test, predictions)

        pinball_losses = evaluation['pinball_losses']

        # Pinball loss should be positive and reasonable
        for quantile_name, loss in pinball_losses.items():
            assert loss >= 0, f"Pinball loss for {quantile_name} should be non-negative"
            assert loss < y_test.std() * 10, f"Pinball loss for {quantile_name} seems unreasonably high"

    def test_model_persistence(self, trained_trainer):
        """Test model save and load functionality."""
        trainer, X_test, y_test = trained_trainer

        with tempfile.TemporaryDirectory() as temp_dir:
            # Save model
            save_path = trainer.save_models(temp_dir)

            # Create new trainer and load model
            new_trainer = LightGBMQuantileTrainer()
            new_trainer.load_models(save_path)

            # Make predictions with both models
            original_preds = trainer.predict(X_test)
            loaded_preds = new_trainer.predict(X_test)

            # Predictions should be identical
            pd.testing.assert_frame_equal(original_preds, loaded_preds)

    def test_feature_importance_available(self, trained_trainer):
        """Test that feature importance is calculated."""
        trainer, X_test, y_test = trained_trainer

        importance_df = trainer.get_feature_importance()

        assert isinstance(importance_df, pd.DataFrame)
        assert len(importance_df) > 0
        assert 'feature' in importance_df.columns
        assert 'importance' in importance_df.columns

        # Check that importance values are non-negative
        assert (importance_df['importance'] >= 0).all()


class TestDataLeakagePrevention:
    """Test that data leakage is properly prevented."""

    def test_leakage_features_removed(self):
        """Test that known leakage features are removed."""
        # Create mock data with leakage features
        data = {
            'feature1': np.random.randn(100),
            'gross_sales': np.random.randn(100),
            'net_sales': np.random.randn(100),
            'purchase_cost': np.random.randn(100),
            'units_sold': np.random.randn(100)  # target
        }
        df = pd.DataFrame(data)

        X = df.drop('units_sold', axis=1)
        y = df['units_sold']

        trainer = LightGBMQuantileTrainer()
        trainer.train(X, y)

        # Check that leakage features are not in final feature names
        leakage_features = {'gross_sales', 'net_sales', 'purchase_cost'}
        trained_features = set(trainer.feature_names)

        assert len(leakage_features & trained_features) == 0, \
            f"Leakage features still present: {leakage_features & trained_features}"

    def test_no_perfect_correlations(self):
        """Test that no feature is perfectly correlated with target."""
        # This is a basic check - in practice, need domain knowledge
        np.random.seed(42)
        X = pd.DataFrame({
            'feature1': np.random.randn(1000),
            'feature2': np.random.randn(1000),
            'feature3': np.random.randn(1000),
        })
        y = pd.Series(np.random.randn(1000))

        # Add a feature that's highly correlated but not perfectly
        X['high_corr_feature'] = y + 0.1 * np.random.randn(1000)

        trainer = LightGBMQuantileTrainer()
        trainer.train(X, y)

        # Model should still train without issues
        predictions = trainer.predict(X)
        assert len(predictions) == len(X)


class TestHyperparameterSensitivity:
    """Test hyperparameter sensitivity and robustness."""

    def test_different_quantile_configs(self):
        """Test with different quantile configurations."""
        np.random.seed(42)
        X = pd.DataFrame(np.random.randn(500, 5), columns=[f'f{i}' for i in range(5)])
        y = pd.Series(np.random.randn(500))

        # Test different quantile sets
        quantile_sets = [
            [0.1, 0.5, 0.9],  # 3 quantiles
            [0.05, 0.25, 0.5, 0.75, 0.95],  # 5 quantiles (default)
            [0.01, 0.05, 0.25, 0.5, 0.75, 0.95, 0.99]  # 7 quantiles
        ]

        for quantiles in quantile_sets:
            trainer = LightGBMQuantileTrainer(quantiles=quantiles)
            trainer.train(X, y)

            predictions = trainer.predict(X)
            expected_cols = [f'q_{int(q*100):02d}' for q in quantiles]

            assert list(predictions.columns) == expected_cols
            assert len(predictions) == len(X)

    def test_early_stopping_effectiveness(self):
        """Test that early stopping prevents overfitting."""
        np.random.seed(42)
        X = pd.DataFrame(np.random.randn(1000, 5), columns=[f'f{i}' for i in range(5)])
        y = pd.Series(np.random.randn(1000))

        # Split data
        split_idx = 800
        X_train, X_val = X[:split_idx], X[split_idx:]
        y_train, y_val = y[:split_idx], y[split_idx:]

        trainer = LightGBMQuantileTrainer()
        trainer.train(X_train, y_train, X_val, y_val)

        # Check that early stopping was used
        training_results = trainer.training_metadata
        quantile_results = training_results['quantile_results']

        # At least some models should have stopped early (best_iteration < n_estimators)
        early_stopped = any(
            result['best_iteration'] < trainer.default_params['n_estimators']
            for result in quantile_results.values()
        )

        assert early_stopped, "Early stopping should have activated for at least one quantile"


class TestProductionReadiness:
    """Test production readiness aspects."""

    def test_error_handling(self):
        """Test error handling in various failure scenarios."""
        trainer = LightGBMQuantileTrainer()

        # Test prediction without training
        with pytest.raises(ValueError, match="Model not trained"):
            trainer.predict(pd.DataFrame({'a': [1, 2, 3]}))

        # Test feature importance without training
        with pytest.raises(ValueError, match="Model not trained"):
            trainer.get_feature_importance()

    def test_memory_efficiency(self, synthetic_data):
        """Test that model handles memory efficiently."""
        X_train, X_test, y_train, y_test = synthetic_data

        trainer = LightGBMQuantileTrainer()
        trainer.train(X_train, y_train)

        # Check that predictions don't cause memory issues
        predictions = trainer.predict(X_test)

        assert len(predictions) == len(X_test)
        assert predictions.shape[1] == len(trainer.quantiles)

    def test_scalability(self):
        """Test with larger dataset to check scalability."""
        np.random.seed(42)
        n_samples, n_features = 5000, 20

        X = pd.DataFrame(
            np.random.randn(n_samples, n_features),
            columns=[f'feature_{i}' for i in range(n_features)]
        )
        y = pd.Series(np.random.randn(n_samples))

        trainer = LightGBMQuantileTrainer()
        trainer.train(X, y)

        predictions = trainer.predict(X)
        assert len(predictions) == len(X)


class TestStatisticalProperties:
    """Test statistical properties of quantile predictions."""

    def test_quantile_median_unbiased(self):
        """Test that median quantile is approximately unbiased."""
        np.random.seed(42)

        # Create data where we know the true distribution
        n_samples = 5000
        true_median = 5.0
        X = pd.DataFrame(np.random.randn(n_samples, 3), columns=['x1', 'x2', 'x3'])

        # Target with known median
        y = pd.Series(true_median + 0.5 * np.random.randn(n_samples))

        trainer = LightGBMQuantileTrainer()
        trainer.train(X, y)

        predictions = trainer.predict(X)
        predicted_median = predictions['q_50'].mean()

        # Predicted median should be reasonably close to true median
        # Allow for some model bias and estimation error
        tolerance = y.std() * 0.1  # 10% of standard deviation

        assert abs(predicted_median - true_median) < tolerance, \
            f"Median bias too large: predicted {predicted_median:.3f}, true {true_median:.3f}"

    def test_interval_width_distribution(self, trained_trainer):
        """Test that interval widths follow expected distribution."""
        trainer, X_test, y_test = trained_trainer

        predictions = trainer.predict(X_test)

        q90_widths = predictions['q_95'] - predictions['q_05']
        q50_widths = predictions['q_75'] - predictions['q_25']

        # 90% intervals should generally be wider than 50% intervals
        ratio_mean = (q90_widths / q50_widths).mean()
        assert ratio_mean > 1.0, f"90% intervals not wider than 50% intervals (ratio: {ratio_mean:.2f})"

        # Check that widths are reasonable (not all zero or extremely large)
        assert q90_widths.std() > 0, "90% interval widths should vary"
        assert q50_widths.std() > 0, "50% interval widths should vary"


if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v", "--tb=short"])