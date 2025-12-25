"""
Unit tests for WS5: Interaction Feature Engineering

Tests the InteractionWorkstream class for creating interaction features (feature crosses)
to capture non-linear relationships and domain-specific patterns.
"""

import unittest
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import sys
import os

# Add parent directory to path to import workstream
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from WS5 import InteractionWorkstream


def create_sample_data() -> pd.DataFrame:
    """Create sample FMCG sales data with all required features for testing."""
    np.random.seed(42)

    # Create date range (60 days for meaningful lags and rolling stats)
    dates = pd.date_range('2024-01-01', periods=60, freq='D')

    # Create sample data
    data = []
    stores = ['STORE_001', 'STORE_002', 'STORE_003']
    skus = ['SKU_001', 'SKU_002', 'SKU_003', 'SKU_004', 'SKU_005']
    categories = ['Beverages', 'Snacks', 'Dairy']

    for date in dates:
        for store in stores:
            for sku in skus:
                category = np.random.choice(categories)
                # Generate time series with some trends
                base_sales = 50 + 10 * np.sin(date.dayofyear / 365 * 2 * np.pi)  # Seasonal pattern
                units_sold = max(0, np.random.poisson(base_sales))

                # Price with some variation
                base_price = 5.0
                price = base_price + np.random.normal(0, 0.5)

                # Stock levels
                stock_qty = np.random.randint(100, 1000)

                # Promotional features
                has_discount = np.random.choice([0, 1], p=[0.7, 0.3])
                discount_depth = np.random.uniform(0, 0.5) if has_discount else 0

                # Temporal features
                day_of_week = date.dayofweek  # 0=Monday, 6=Sunday
                is_weekend = 1 if day_of_week >= 5 else 0
                is_holiday = 1 if date.day == 25 and date.month == 12 else 0  # Christmas
                is_payday = 1 if date.day in [1, 15] else 0

                # Additional features for interactions
                stock_to_sales_ratio = stock_qty / (units_sold + 1)
                stockout_risk = 1 if stock_qty < 50 else 0
                overstock_indicator = 1 if stock_qty > 800 else 0

                # Rolling statistics (simplified for testing)
                rolling_7d_mean = units_sold * 0.8 + np.random.normal(0, 5)
                rolling_28d_mean = units_sold * 0.9 + np.random.normal(0, 3)

                # Lag features
                lag_1d = max(0, units_sold + np.random.normal(0, 5))
                lag_7d = max(0, units_sold + np.random.normal(0, 8))

                data.append({
                    'date': date,
                    'store_id': store,
                    'sku_id': sku,
                    'category': category,
                    'units_sold': units_sold,
                    'price': price,
                    'stock_qty': stock_qty,
                    'has_discount': has_discount,
                    'discount_depth': discount_depth,
                    'day_of_week': day_of_week,
                    'is_weekend': is_weekend,
                    'is_holiday': is_holiday,
                    'is_payday': is_payday,
                    'stock_to_sales_ratio': stock_to_sales_ratio,
                    'stockout_risk': stockout_risk,
                    'overstock_indicator': overstock_indicator,
                    'units_sold_rolling_7d_mean': rolling_7d_mean,
                    'units_sold_rolling_28d_mean': rolling_28d_mean,
                    'units_sold_lag_1d': lag_1d,
                    'units_sold_lag_7d': lag_7d,
                    'units_sold_trend_7d': np.random.normal(0, 2),
                    'price_change_pct': np.random.normal(0, 0.05),
                    # Additional features that might exist
                    'store_total_stock': np.random.randint(5000, 20000),
                    'sku_total_sales_all_stores': np.random.randint(1000, 10000),
                    'category_discount_rate': np.random.uniform(0, 0.3),
                    'price_rank_in_category': np.random.randint(1, 10),
                    'sku_rank_in_store': np.random.randint(1, 20),
                    'promo_frequency_28d': np.random.uniform(0, 1),
                    'store_total_sales_7d': np.random.randint(1000, 5000),
                    'category_total_sales_7d': np.random.randint(5000, 20000),
                    'discounted_price': price * (1 - discount_depth)
                })

    df = pd.DataFrame(data)
    return df


class TestInteractionWorkstream(unittest.TestCase):
    """Test cases for InteractionWorkstream."""

    def setUp(self):
        """Set up test fixtures."""
        self.workstream = InteractionWorkstream()
        self.sample_df = create_sample_data()

    def test_initialization(self):
        """Test workstream initialization."""
        self.assertEqual(self.workstream.name, 'WS5_Interaction')
        self.assertEqual(self.workstream.priority, 5)
        self.assertIn('non-linear patterns', self.workstream.description)
        self.assertIsInstance(self.workstream.selected_features, list)

    def test_execute_creates_features(self):
        """Test that execute creates interaction features."""
        result_df = self.workstream.execute(self.sample_df)

        # Should have created some features
        self.assertGreater(len(self.workstream.selected_features), 0)
        self.assertLessEqual(len(self.workstream.selected_features), 15)

        # Check that selected features exist in result
        for feature in self.workstream.selected_features:
            self.assertIn(feature, result_df.columns)

    def test_temporal_promo_interactions(self):
        """Test temporal × promotional interactions."""
        df = self.sample_df.copy()

        # Test individual methods
        self.workstream._create_temporal_promo_interactions(df)

        expected_features = [
            'discount_dow_interaction',
            'weekend_discount',
            'holiday_discount_interaction',
            'payday_price_interaction'
        ]

        created_count = sum(1 for feat in expected_features if feat in df.columns)
        self.assertGreater(created_count, 0, "At least some temporal-promo features should be created")

    def test_price_demand_interactions(self):
        """Test price × demand interactions."""
        df = self.sample_df.copy()

        self.workstream._create_price_demand_interactions(df)

        expected_features = [
            'price_lag_interaction',
            'discount_demand_interaction',
            'price_trend_interaction'
        ]

        created_count = sum(1 for feat in expected_features if feat in df.columns)
        self.assertGreater(created_count, 0, "At least some price-demand features should be created")

    def test_stock_sales_interactions(self):
        """Test stock × sales interactions."""
        df = self.sample_df.copy()

        self.workstream._create_stock_sales_interactions(df)

        expected_features = [
            'stock_lag_interaction',
            'stockout_demand_interaction',
            'overstock_discount_interaction'
        ]

        created_count = sum(1 for feat in expected_features if feat in df.columns)
        self.assertGreater(created_count, 0, "At least some stock-sales features should be created")

    def test_polynomial_features(self):
        """Test polynomial features creation."""
        df = self.sample_df.copy()

        self.workstream._create_polynomial_features(df)

        expected_features = [
            'price_squared',
            'lag_1d_squared',
            'discount_depth_squared'
        ]

        created_count = sum(1 for feat in expected_features if feat in df.columns)
        self.assertGreater(created_count, 0, "At least some polynomial features should be created")

    def test_ratio_features(self):
        """Test ratio features creation."""
        df = self.sample_df.copy()

        self.workstream._create_ratio_features(df)

        expected_features = [
            'sales_momentum_ratio',
            'price_discount_ratio',
            'store_category_performance'
        ]

        created_count = sum(1 for feat in expected_features if feat in df.columns)
        self.assertGreater(created_count, 0, "At least some ratio features should be created")

    def test_feature_selection(self):
        """Test feature selection works correctly."""
        df = self.sample_df.copy()

        # Create some features first
        self.workstream._create_temporal_promo_interactions(df)
        self.workstream._create_price_demand_interactions(df)
        self.workstream._create_polynomial_features(df)

        initial_features = len(self.workstream.created_features)

        # Apply selection
        self.workstream._select_interactions(df)

        # Should reduce to 15 or fewer features
        self.assertLessEqual(len(self.workstream.selected_features), 15)

        # Selected features should exist in dataframe
        for feature in self.workstream.selected_features:
            self.assertIn(feature, df.columns)

    def test_validation(self):
        """Test validation functionality."""
        # Create some features first
        result_df = self.workstream.execute(self.sample_df)

        validation_result = self.workstream.validate(result_df)

        # Check validation structure
        self.assertIn('workstream', validation_result)
        self.assertIn('created_features', validation_result)
        self.assertIn('features_in_range', validation_result)
        self.assertIn('feature_names', validation_result)
        self.assertIn('status', validation_result)

        # Should have reasonable number of features
        self.assertGreaterEqual(validation_result['created_features'], 0)
        self.assertLessEqual(validation_result['created_features'], 15)

    def test_no_infinite_values(self):
        """Test that no infinite values are created."""
        result_df = self.workstream.execute(self.sample_df)

        for feature in self.workstream.selected_features:
            if feature in result_df.columns:
                inf_count = result_df[feature].isin([np.inf, -np.inf]).sum()
                self.assertEqual(inf_count, 0, f"Feature {feature} contains infinite values")

    def test_no_missing_values_after_fillna(self):
        """Test that features don't have missing values after processing."""
        result_df = self.workstream.execute(self.sample_df)

        for feature in self.workstream.selected_features:
            if feature in result_df.columns:
                missing_count = result_df[feature].isnull().sum()
                self.assertEqual(missing_count, 0, f"Feature {feature} contains missing values")

    def test_execution_time_tracking(self):
        """Test that execution time is properly tracked."""
        self.workstream.execute(self.sample_df)

        self.assertGreater(self.workstream.execution_time, 0)
        self.assertIsInstance(self.workstream.execution_time, float)


if __name__ == '__main__':
    unittest.main()



