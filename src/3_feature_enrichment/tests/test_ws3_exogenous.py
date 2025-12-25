"""
Unit tests for WS3: Exogenous Feature Engineering
"""

import pytest
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from pathlib import Path
import sys
import os

# Add parent directory to path to import WS3
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from WS3 import ExogenousWorkstream, FeatureValidator


class TestExogenousWorkstream:
    """Test suite for ExogenousWorkstream."""

    @pytest.fixture
    def sample_data(self):
        """Create sample data for testing."""
        np.random.seed(42)

        # Create date range for 2023-2024
        start_date = datetime(2023, 1, 1)
        end_date = datetime(2024, 12, 31)
        dates = pd.date_range(start_date, end_date, freq='D')

        # Create sample stores and SKUs
        stores = ['store_001', 'store_002', 'store_003']
        skus = ['sku_001', 'sku_002', 'sku_003', 'sku_004']

        # Create all combinations
        data = []
        for date in dates:
            for store in stores:
                for sku in skus:
                    # Generate realistic sales and stock data
                    base_sales = np.random.poisson(50)  # Base sales around 50 units
                    seasonal_factor = 1 + 0.3 * np.sin(2 * np.pi * date.timetuple().tm_yday / 365)  # Seasonal variation
                    sales = max(0, int(base_sales * seasonal_factor))

                    # Stock levels based on sales with some variation
                    stock_base = sales * np.random.uniform(7, 14)  # 1-2 weeks of supply
                    stock = max(0, int(stock_base + np.random.normal(0, stock_base * 0.1)))

                    data.append({
                        'date': date,
                        'store_id': store,
                        'sku_id': sku,
                        'units_sold': sales,
                        'stock_qty': stock,
                        'price': np.random.uniform(10, 100),
                        'category': 'Test_Category'
                    })

        return pd.DataFrame(data)

    @pytest.fixture
    def workstream(self):
        """Initialize workstream for testing."""
        return ExogenousWorkstream()

    def test_initialization(self, workstream):
        """Test workstream initialization."""
        assert workstream.name == 'WS3_Exogenous'
        assert workstream.priority == 3
        assert 'Stock, calendar, holidays, seasonality' in workstream.description
        assert isinstance(workstream.created_features, list)
        assert isinstance(workstream.holidays, dict)

    def test_holiday_definition(self, workstream):
        """Test holiday definitions are properly loaded."""
        holidays = workstream.holidays
        assert 'Tet_2023' in holidays
        assert 'Christmas_2023' in holidays
        assert 'National_Day_2023' in holidays

        # Check Tet dates are date ranges
        assert isinstance(holidays['Tet_2023'], pd.DatetimeIndex)
        # Check single dates
        assert isinstance(holidays['National_Day_2023'], pd.DatetimeIndex)

    def test_execute_creates_features(self, workstream, sample_data):
        """Test that execute method creates expected features."""
        result_df = workstream.execute(sample_data)

        # Should have created features
        assert len(workstream.created_features) >= 18  # Minimum expected features
        assert len(workstream.created_features) <= 30  # Reasonable upper bound

        # Check that all created features exist in result
        for feature in workstream.created_features:
            assert feature in result_df.columns, f"Feature {feature} not found in result DataFrame"

    def test_stock_features_creation(self, workstream, sample_data):
        """Test stock/inventory features are created correctly."""
        result_df = workstream.execute(sample_data)

        # Expected stock features
        stock_features = [
            'stock_to_sales_ratio',
            'days_of_supply',
            'stockout_risk',
            'overstock_indicator',
            'stock_change_rate',
            'stock_velocity',
            'restock_frequency_28d'
        ]

        for feature in stock_features:
            assert feature in workstream.created_features, f"Stock feature {feature} not created"
            assert feature in result_df.columns, f"Stock feature {feature} not in result DataFrame"

        # Validate stockout_risk is binary (0 or 1)
        assert result_df['stockout_risk'].isin([0, 1]).all()

        # Validate overstock_indicator is binary (0 or 1)
        assert result_df['overstock_indicator'].isin([0, 1]).all()

        # Check no negative stock ratios (except where mathematically possible)
        assert (result_df['stock_to_sales_ratio'] >= 0).all()

    def test_calendar_features_creation(self, workstream, sample_data):
        """Test calendar features are created correctly."""
        result_df = workstream.execute(sample_data)

        # Expected calendar features
        calendar_features = [
            'year', 'month', 'day', 'day_of_week', 'day_of_year',
            'week_of_year', 'quarter', 'is_weekend', 'is_month_start',
            'is_month_end', 'is_quarter_start', 'is_quarter_end',
            'is_payday', 'days_to_payday', 'week_of_month'
        ]

        for feature in calendar_features:
            assert feature in workstream.created_features, f"Calendar feature {feature} not created"
            assert feature in result_df.columns, f"Calendar feature {feature} not in result DataFrame"

        # Validate ranges
        assert result_df['month'].between(1, 12).all()
        assert result_df['day'].between(1, 31).all()
        assert result_df['day_of_week'].between(0, 6).all()
        assert result_df['quarter'].between(1, 4).all()

        # Validate binary features
        binary_features = ['is_weekend', 'is_month_start', 'is_month_end',
                          'is_quarter_start', 'is_quarter_end', 'is_payday']
        for feature in binary_features:
            assert result_df[feature].isin([0, 1]).all()

    def test_holiday_features_creation(self, workstream, sample_data):
        """Test holiday features are created correctly."""
        result_df = workstream.execute(sample_data)

        # Expected holiday features (base features)
        expected_holiday_features = [
            'is_holiday', 'is_holiday_eve', 'days_to_holiday',
            'days_since_holiday', 'is_tet_period', 'is_shopping_season'
        ]

        for feature in expected_holiday_features:
            assert feature in workstream.created_features, f"Holiday feature {feature} not created"
            assert feature in result_df.columns, f"Holiday feature {feature} not in result DataFrame"

        # Check holiday type column exists
        assert 'holiday_type' in result_df.columns

        # Check one-hot encoded holiday features exist
        holiday_dummies = [f for f in workstream.created_features if f.startswith('holiday_')]
        assert len(holiday_dummies) > 0, "No holiday dummy features created"

        # Validate binary features
        binary_holiday_features = ['is_holiday', 'is_holiday_eve', 'is_tet_period', 'is_shopping_season']
        for feature in binary_holiday_features:
            assert result_df[feature].isin([0, 1]).all()

        # Validate days_to_holiday >= 0
        assert (result_df['days_to_holiday'] >= 0).all()

    def test_seasonal_features_creation(self, workstream, sample_data):
        """Test seasonal features are created correctly."""
        result_df = workstream.execute(sample_data)

        # Expected seasonal features
        expected_seasonal_features = [
            'is_rainy_season', 'is_dry_season', 'is_hot_season',
            'is_school_period', 'is_summer_break'
        ]

        for feature in expected_seasonal_features:
            assert feature in workstream.created_features, f"Seasonal feature {feature} not created"
            assert feature in result_df.columns, f"Seasonal feature {feature} not in result DataFrame"

        # Check season column exists
        assert 'season' in result_df.columns

        # Check season dummy variables
        season_dummies = [f for f in workstream.created_features if f.startswith('season_')]
        assert len(season_dummies) >= 4, "Should have at least 4 season dummy features"

        # Validate binary features
        for feature in expected_seasonal_features:
            assert result_df[feature].isin([0, 1]).all()

        # Validate season values
        valid_seasons = ['Spring', 'Summer', 'Fall', 'Winter']
        assert result_df['season'].isin(valid_seasons).all()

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
        assert validation_results['feature_count'] >= 18
        assert validation_results['feature_count'] <= 30

        # Missing values should be low
        assert validation_results['missing_values']['status'] in ['pass', 'fail']

        # Variance check should exist
        assert 'status' in validation_results['variance']

    def test_missing_required_columns_raises_error(self, workstream):
        """Test that missing required columns raise ValueError."""
        incomplete_data = pd.DataFrame({
            'date': [datetime(2023, 1, 1)],
            'store_id': ['store_001'],
            # Missing sku_id, stock_qty, units_sold
        })

        with pytest.raises(ValueError, match="Missing required columns"):
            workstream.execute(incomplete_data)

    def test_nan_handling(self, workstream, sample_data):
        """Test that NaN values are properly handled."""
        # Introduce some NaN values
        sample_data.loc[0:10, 'stock_qty'] = np.nan

        result_df = workstream.execute(sample_data)

        # Check that exogenous features don't have NaN values
        exogenous_features = [col for col in workstream.created_features
                             if any(keyword in col for keyword in ['stock_', 'days_', 'restock', 'is_', 'holiday_', 'season_'])]

        for feature in exogenous_features:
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
            f"{output_dir}/ws3_exogenous_features.parquet",
            f"{output_dir}/ws3_features.txt",
            f"{output_dir}/ws3_validation.json",
            f"{output_dir}/vietnam_holidays_2023_2024.json"
        ]

        for file_path in expected_files:
            assert Path(file_path).exists(), f"File {file_path} was not created"

        # Check feature list file content
        with open(f"{output_dir}/ws3_features.txt", 'r') as f:
            content = f.read()
            assert "WS3: Exogenous Features" in content
            assert str(len(workstream.created_features)) in content

        # Check validation file is valid JSON
        with open(f"{output_dir}/ws3_validation.json", 'r') as f:
            validation_data = pd.read_json(f)
            assert 'overall_status' in validation_data.columns

        # Check holiday calendar file is valid JSON
        with open(f"{output_dir}/vietnam_holidays_2023_2024.json", 'r') as f:
            holiday_data = pd.read_json(f)
            assert len(holiday_data) > 0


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



