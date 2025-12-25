#!/usr/bin/env python3
"""
Production Pipeline Tests
=========================

Comprehensive testing suite for production deployment validation.
"""

import sys
import pytest
import pandas as pd
import numpy as np
from pathlib import Path
from unittest.mock import Mock, patch

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

from src.data_validation.comprehensive_data_evaluation import DataQualityEvaluator


class TestProductionPipeline:
    """Test suite for production pipeline components."""

    @pytest.fixture
    def sample_data(self):
        """Create sample FMCG sales data for testing."""
        np.random.seed(42)
        n_samples = 1000

        data = {
            'date': pd.date_range('2023-01-01', periods=n_samples, freq='D'),
            'store_id': np.random.randint(1, 11, n_samples),
            'sku_id': np.random.randint(1000, 1100, n_samples),
            'category': np.random.choice(['Beverages', 'Snacks', 'Dairy'], n_samples),
            'units_sold': np.random.poisson(50, n_samples) + 1,  # Positive sales
            'price': np.random.uniform(1.0, 10.0, n_samples),
            'cost': np.random.uniform(0.5, 8.0, n_samples),
        }

        # Add some engineered features
        data['lag_7'] = data['units_sold'].shift(7).fillna(data['units_sold'].mean())
        data['rolling_mean_7'] = data['units_sold'].rolling(7).mean().fillna(data['units_sold'].mean())
        data['price_vs_cost_ratio'] = data['price'] / data['cost']

        return pd.DataFrame(data)

    def test_data_quality_evaluator_initialization(self):
        """Test DataQualityEvaluator initializes correctly."""
        evaluator = DataQualityEvaluator()

        assert hasattr(evaluator, 'test_results')
        assert hasattr(evaluator, 'passed_tests')
        assert hasattr(evaluator, 'failed_tests')
        assert hasattr(evaluator, 'overall_score')

    def test_comprehensive_validation_on_sample_data(self, sample_data, tmp_path):
        """Test comprehensive validation on sample data."""
        # Save sample data
        data_file = tmp_path / "test_data.parquet"
        sample_data.to_parquet(data_file)

        # Create evaluator with test data path
        evaluator = DataQualityEvaluator()
        evaluator.data_paths = [str(data_file)]

        # Run validation
        results = evaluator.run_all_tests()

        # Basic checks
        assert 'overall_score' in results
        assert 'passed_tests' in results
        assert 'total_tests' in results
        assert results['overall_score'] >= 0
        assert results['total_tests'] > 0

    def test_smoke_tests_pass(self, sample_data, tmp_path):
        """Test that basic smoke tests pass on valid data."""
        data_file = tmp_path / "test_data.parquet"
        sample_data.to_parquet(data_file)

        evaluator = DataQualityEvaluator()
        evaluator.data_paths = [str(data_file)]

        # Run smoke tests
        evaluator._run_smoke_tests()

        # Check some key tests
        assert evaluator.test_results.get('load_performance', {}).get('status') == 'pass'
        assert evaluator.test_results.get('reasonable_dimensions', {}).get('status') == 'pass'

    def test_data_quality_tests(self, sample_data, tmp_path):
        """Test data quality validation functions."""
        data_file = tmp_path / "test_data.parquet"
        sample_data.to_parquet(data_file)

        evaluator = DataQualityEvaluator()
        evaluator.data_paths = [str(data_file)]
        evaluator._load_data()

        # Test data completeness
        evaluator._test_completeness()
        assert 'data_completeness' in evaluator.test_results

        # Test target distribution
        evaluator._test_target_distribution()
        assert 'target_distribution' in evaluator.test_results

    @patch('lightgbm.Booster')
    def test_model_validation_mocking(self, mock_booster):
        """Test model validation with mocked LightGBM."""
        mock_booster.return_value.num_trees.return_value = 100

        evaluator = DataQualityEvaluator()

        # This would normally fail without models, but we're testing the framework
        evaluator._test_model_save_load()

        # Check that test was recorded
        assert 'model_save_load' in evaluator.test_results

    def test_business_logic_validation(self, sample_data, tmp_path):
        """Test business logic validation functions."""
        data_file = tmp_path / "test_data.parquet"
        sample_data.to_parquet(data_file)

        evaluator = DataQualityEvaluator()
        evaluator.data_paths = [str(data_file)]
        evaluator._load_data()

        # Test business constraints
        evaluator._test_business_constraints()
        assert 'business_constraints' in evaluator.test_results

        # Test business relationships
        evaluator._test_business_relationships()
        assert 'business_relationships' in evaluator.test_results

    def test_feature_validation(self, sample_data, tmp_path):
        """Test feature engineering validation."""
        data_file = tmp_path / "test_data.parquet"
        sample_data.to_parquet(data_file)

        evaluator = DataQualityEvaluator()
        evaluator.data_paths = [str(data_file)]
        evaluator._load_data()

        # Test feature calculations
        evaluator._test_feature_calculations()
        assert 'feature_calculations' in evaluator.test_results

        # Test temporal features
        evaluator._test_temporal_features()
        assert 'temporal_features' in evaluator.test_results

    def test_error_handling(self):
        """Test error handling in validation functions."""
        evaluator = DataQualityEvaluator()

        # Test with no data loaded (should handle gracefully)
        evaluator._test_completeness()

        # Should record failure gracefully
        assert 'data_completeness' in evaluator.test_results
        assert evaluator.test_results['data_completeness']['status'] == 'fail'

    def test_validation_scoring(self, sample_data, tmp_path):
        """Test that validation produces reasonable scores."""
        data_file = tmp_path / "test_data.parquet"
        sample_data.to_parquet(data_file)

        evaluator = DataQualityEvaluator()
        evaluator.data_paths = [str(data_file)]

        results = evaluator.run_all_tests()

        # Score should be between 0 and 100
        assert 0 <= results['overall_score'] <= 100

        # Should have reasonable number of tests
        assert results['total_tests'] >= 10

        # Passed tests should be <= total tests
        assert results['passed_tests'] <= results['total_tests']

    def test_configuration_validation(self):
        """Test configuration loading and validation."""
        evaluator = DataQualityEvaluator()

        # Should have default data paths
        assert len(evaluator.data_paths) > 0

        # Should initialize counters correctly
        assert evaluator.total_tests == 0
        assert evaluator.passed_tests == 0
        assert evaluator.failed_tests == 0


def test_production_config_loading():
    """Test production configuration loading."""
    config_path = Path("production/config/production.yaml")

    if config_path.exists():
        import yaml
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)

        # Check required config sections
        assert 'environment' in config
        assert 'pipeline' in config
        assert 'model' in config
        assert 'data_paths' in config
    else:
        pytest.skip("Production config not found")


def test_production_scripts_exist():
    """Test that production scripts exist."""
    scripts = [
        "production/scripts/run_production_pipeline.py",
        "production/scripts/deploy_production.py"
    ]

    for script in scripts:
        assert Path(script).exists(), f"Script {script} not found"


def test_production_directory_structure():
    """Test production directory structure."""
    required_dirs = [
        "production/config",
        "production/scripts",
        "production/models",
        "production/logs",
        "production/docs",
        "production/tests"
    ]

    for dir_path in required_dirs:
        assert Path(dir_path).exists(), f"Directory {dir_path} not found"


if __name__ == "__main__":
    # Run basic tests
    test = TestProductionPipeline()

    # Create sample data
    sample_data = test.sample_data()
    print(f"Created sample data: {sample_data.shape}")

    # Test basic functionality
    test.test_data_quality_evaluator_initialization()
    print("✓ Initialization test passed")

    print("All basic tests completed successfully!")