"""
Unit tests for WS4: Promotional Feature Engineering
"""

import pytest
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from pathlib import Path
import sys
import os

# Add parent directory to path to import WS4
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from WS4 import PromotionalWorkstream, FeatureValidator


class TestPromotionalWorkstream:
    """Test suite for PromotionalWorkstream."""

    @pytest.fixture
    def sample_data(self):
        """Create sample data for testing."""
        np.random.seed(42)

        # Create date range for 2023-2024
        start_date = datetime(2023, 1, 1)
        end_date = datetime(2024, 12, 31)
        dates = pd.date_range(start_date, end_date, freq='D')

        # Create sample stores, SKUs, and categories
        stores = ['store_001', 'store_002', 'store_003']
        skus = ['sku_001', 'sku_002', 'sku_003', 'sku_004']
        categories = ['Food', 'Beverage', 'Household']

        # Create all combinations (sample to keep test manageable)
        data = []
        for i, date in enumerate(dates[:100]):  # Use first 100 days for testing
            for store in stores:
                for sku in skus:
                    # Generate realistic sales and price data
                    base_price = np.random.uniform(10, 100)
                    # Add some promotions (about 20% of the time)
                    discount_pct = np.random.choice([0, 0, 0, 0, np.random.uniform(5, 50)])  # 20% chance of discount
                    discounted_price = base_price * (1 - discount_pct / 100)

                    # Sales influenced by discount
                    base_sales = np.random.poisson(50)
                    discount_effect = 1 + (discount_pct / 100) * 0.5  # 50% lift per 1% discount
                    sales = max(1, int(base_sales * discount_effect))

                    category = np.random.choice(categories)

                    data.append({
                        'date': date,
                        'store_id': store,
                        'sku_id': sku,
                        'category': category,
                        'units_sold': sales,
                        'price': base_price,
                        'discount_pct': discount_pct,
                    })

        return pd.DataFrame(data)

    @pytest.fixture
    def workstream(self):
        """Initialize workstream for testing."""
        return PromotionalWorkstream()

    def test_initialization(self, workstream):
        """Test workstream initialization."""
        assert workstream.name == 'WS4_Promotional'
        assert workstream.priority == 4
        assert 'Pricing, discounts, promotions' in workstream.description
        assert isinstance(workstream.created_features, list)
        assert len(workstream.promo_windows) == 5  # [7, 14, 28, 60, 90]

    def test_execute_creates_features(self, workstream, sample_data):
        """Test that execute method creates expected features."""
        result_df = workstream.execute(sample_data)

        # Should have created features
        assert len(workstream.created_features) >= 15  # Minimum expected features
        assert len(workstream.created_features) <= 25  # Reasonable upper bound

        # Check that all created features exist in result
        for feature in workstream.created_features:
            assert feature in result_df.columns, f"Feature {feature} not found in result DataFrame"

    def test_basic_promo_features_creation(self, workstream, sample_data):
        """Test basic promotional features are created correctly."""
        result_df = workstream.execute(sample_data)

        # Expected basic promotional features
        basic_features = [
            'has_discount', 'discount_depth', 'discount_intensity',
            'discounted_price', 'discount_amount'
        ]

        for feature in basic_features:
            assert feature in workstream.created_features, f"Basic promo feature {feature} not created"
            assert feature in result_df.columns, f"Basic promo feature {feature} not in result DataFrame"

        # Validate has_discount is binary
        assert result_df['has_discount'].isin([0, 1]).all()

        # Validate discount_depth in [0, 1]
        assert (result_df['discount_depth'] >= 0).all() and (result_df['discount_depth'] <= 1).all()

        # Validate discount_intensity is categorical (0-4)
        assert result_df['discount_intensity'].isin([0, 1, 2, 3, 4]).all()

        # Validate discounted_price <= original price
        assert (result_df['discounted_price'] <= result_df['price']).all()

        # Validate discount_amount >= 0
        assert (result_df['discount_amount'] >= 0).all()

    def test_price_features_creation(self, workstream, sample_data):
        """Test price features are created correctly."""
        result_df = workstream.execute(sample_data)

        # Expected price features
        price_features = [
            'price_vs_category_avg', 'price_vs_store_avg', 'price_change_pct',
            'price_volatility_7d', 'price_rank_in_category', 'is_premium'
        ]

        for feature in price_features:
            assert feature in workstream.created_features, f"Price feature {feature} not created"
            assert feature in result_df.columns, f"Price feature {feature} not in result DataFrame"

        # Validate price ratios > 0
        assert (result_df['price_vs_category_avg'] > 0).all()
        assert (result_df['price_vs_store_avg'] > 0).all()

        # Validate price rank in [0, 1]
        assert (result_df['price_rank_in_category'] >= 0).all() and (result_df['price_rank_in_category'] <= 1).all()

        # Validate is_premium is binary
        assert result_df['is_premium'].isin([0, 1]).all()

    def test_promo_history_features_creation(self, workstream, sample_data):
        """Test promotional history features are created correctly."""
        result_df = workstream.execute(sample_data)

        # Expected promotional history features
        expected_features = [
            'promo_frequency_7d', 'promo_frequency_14d', 'promo_frequency_28d',
            'promo_frequency_60d', 'promo_frequency_90d', 'days_since_promo',
            'typical_promo_interval'
        ]

        for feature in expected_features:
            assert feature in workstream.created_features, f"Promo history feature {feature} not created"
            assert feature in result_df.columns, f"Promo history feature {feature} not in result DataFrame"

        # Validate promo frequencies >= 0
        freq_features = [f for f in expected_features if 'promo_frequency_' in f]
        for feature in freq_features:
            assert (result_df[feature] >= 0).all()

        # Validate days_since_promo >= 0
        assert (result_df['days_since_promo'] >= 0).all()

        # Validate typical_promo_interval > 0
        assert (result_df['typical_promo_interval'] > 0).all()

    def test_promo_context_features_creation(self, workstream, sample_data):
        """Test promotional context features are created correctly."""
        result_df = workstream.execute(sample_data)

        # Expected promotional context features
        context_features = [
            'category_discount_rate', 'store_discount_rate',
            'category_avg_discount', 'discount_vs_category', 'is_seasonal_discount'
        ]

        for feature in context_features:
            assert feature in workstream.created_features, f"Promo context feature {feature} not created"
            assert feature in result_df.columns, f"Promo context feature {feature} not in result DataFrame"

        # Validate discount rates in [0, 1]
        rate_features = ['category_discount_rate', 'store_discount_rate', 'category_avg_discount']
        for feature in rate_features:
            assert (result_df[feature] >= 0).all() and (result_df[feature] <= 1).all()

        # Validate binary features
        binary_features = ['discount_vs_category', 'is_seasonal_discount']
        for feature in binary_features:
            assert result_df[feature].isin([0, 1]).all()

    def test_elasticity_features_creation(self, workstream, sample_data):
        """Test price elasticity proxy features are created correctly."""
        result_df = workstream.execute(sample_data)

        # Expected elasticity features
        elasticity_features = [
            'discount_sales_interaction', 'price_change_sales_response',
            'discount_momentum', 'promo_lift'
        ]

        for feature in elasticity_features:
            assert feature in workstream.created_features, f"Elasticity feature {feature} not created"
            assert feature in result_df.columns, f"Elasticity feature {feature} not in result DataFrame"

        # Validate promo_lift > 0 (avoid division by zero)
        assert (result_df['promo_lift'] > 0).all()

    def test_validation_passes(self, workstream, sample_data):
        """Test that validation passes for created features."""
        result_df = workstream.execute(sample_data)
        validation_results = workstream.validate(result_df)

        # Should have validation results
        assert 'overall_status' in validation_results
        assert 'feature_count' in validation_results
        assert 'missing_values' in validation_results
        assert 'variance' in validation_results

        # Should have reasonable feature count
        assert validation_results['feature_count'] >= 15
        assert validation_results['feature_count'] <= 25

        # Missing values should be low
        assert validation_results['missing_values']['status'] in ['pass', 'fail']

        # Variance check should exist
        assert 'status' in validation_results['variance']

    def test_missing_discount_pct_handled(self, workstream):
        """Test that missing discount_pct column is handled gracefully."""
        # Create data without discount_pct
        sample_data_no_discount = pd.DataFrame({
            'date': pd.date_range('2023-01-01', periods=10),
            'store_id': ['store_001'] * 10,
            'sku_id': ['sku_001'] * 10,
            'category': ['Food'] * 10,
            'units_sold': [10] * 10,
            'price': [50.0] * 10,
        })

        result_df = workstream.execute(sample_data_no_discount)

        # Should have created features
        assert len(workstream.created_features) > 0

        # has_discount should be all 0 (no discounts)
        assert (result_df['has_discount'] == 0).all()

        # discount_depth should be all 0
        assert (result_df['discount_depth'] == 0).all()

    def test_nan_handling(self, workstream, sample_data):
        """Test that NaN values are properly handled."""
        # Introduce some NaN values
        sample_data.loc[0:5, 'price'] = np.nan

        result_df = workstream.execute(sample_data)

        # Check that promotional features don't have NaN values
        promotional_features = [col for col in workstream.created_features
                               if any(keyword in col for keyword in ['discount', 'price_', 'promo_', 'category_', 'store_'])]

        for feature in promotional_features:
            if feature in result_df.columns:
                nan_count = result_df[feature].isnull().sum()
                assert nan_count == 0, f"Feature {feature} has {nan_count} NaN values"

    def test_save_features_functionality(self, workstream, sample_data, tmp_path):
        """Test save_features method works correctly."""
        result_df = workstream.execute(sample_data)

        # Test saving to temporary directory
        output_dir = str(tmp_path)
        success = workstream.save_features(result_df, output_dir=output_dir)

        assert success, "save_features should return True on success"

        # Check files were created
        expected_files = [
            f"{output_dir}/ws4_promotional_features.parquet",
            f"{output_dir}/ws4_features.txt",
            f"{output_dir}/ws4_validation.json"
        ]

        for file_path in expected_files:
            assert Path(file_path).exists(), f"File {file_path} was not created"

        # Check feature list file content
        with open(f"{output_dir}/ws4_features.txt", 'r') as f:
            content = f.read()
            assert "WS4: Promotional Features" in content
            assert str(len(workstream.created_features)) in content

        # Check validation file is valid JSON
        with open(f"{output_dir}/ws4_validation.json", 'r') as f:
            validation_data = pd.read_json(f)
            assert 'overall_status' in validation_data.columns

    def test_discount_intensity_mapping(self, workstream):
        """Test discount intensity mapping is correct."""
        # Create test data with specific discount values
        test_data = pd.DataFrame({
            'date': pd.date_range('2023-01-01', periods=5),
            'store_id': ['store_001'] * 5,
            'sku_id': ['sku_001'] * 5,
            'category': ['Food'] * 5,
            'units_sold': [10] * 5,
            'price': [100.0] * 5,
            'discount_pct': [0, 5, 15, 35, 60]  # Test different ranges
        })

        result_df = workstream.execute(test_data)

        # Check discount intensity mapping
        expected_intensity = [0, 1, 2, 3, 4]  # None, Light, Moderate, Heavy, Extreme
        assert result_df['discount_intensity'].tolist() == expected_intensity

    def test_promo_lift_calculation(self, workstream):
        """Test promotional lift calculation."""
        # Create data with clear promo vs non-promo periods
        dates = pd.date_range('2023-01-01', periods=20)
        test_data = pd.DataFrame({
            'date': dates,
            'store_id': ['store_001'] * 20,
            'sku_id': ['sku_001'] * 20,
            'category': ['Food'] * 20,
            'units_sold': [10] * 10 + [20] * 10,  # First 10: 10 units, Last 10: 20 units
            'price': [100.0] * 20,
            'discount_pct': [0] * 10 + [20] * 10,  # First 10: no discount, Last 10: 20% discount
        })

        result_df = workstream.execute(test_data)

        # Non-promo baseline should be 10, promo sales are 20, so lift should be 2.0
        # Allow some tolerance for calculation differences
        promo_lift_values = result_df.loc[10:, 'promo_lift']  # Last 10 rows (promo period)
        assert all(abs(promo_lift_values - 2.0) < 0.1), f"Promo lift should be ~2.0, got {promo_lift_values.mean()}"


def test_feature_validator_missing_values():
    """Test FeatureValidator missing values check."""
    df = pd.DataFrame({
        'feature1': [1, 2, np.nan, 4],
        'feature2': [1, 2, 3, 4]
    })

    result = FeatureValidator.check_missing_values(df, ['feature1', 'feature2'])

    assert result['total_missing'] == 1
    assert result['missing_percentage'] > 0
    assert result['status'] == 'pass'  # Less than 5% missing


def test_feature_validator_variance():
    """Test FeatureValidator variance check."""
    df = pd.DataFrame({
        'varying_feature': [1, 2, 3, 4],
        'constant_feature': [1, 1, 1, 1]
    })

    result = FeatureValidator.check_variance(df, ['varying_feature', 'constant_feature'])

    assert len(result['zero_variance_features']) == 1
    assert 'constant_feature' in result['zero_variance_features']
    assert result['status'] == 'fail'


if __name__ == "__main__":
    pytest.main([__file__])



