"""
Unit tests for WS2: Aggregated Feature Engineering

Tests the AggregatedWorkstream class for creating store, category, SKU, and cross-level aggregations.
"""

import unittest
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import sys
import os

# Add parent directory to path to import workstream
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from WS2 import AggregatedWorkstream


def create_sample_data() -> pd.DataFrame:
    """Create sample FMCG sales data for testing."""
    np.random.seed(42)

    # Create date range (30 days)
    dates = pd.date_range('2024-01-01', periods=30, freq='D')

    # Create sample data
    data = []
    stores = ['STORE_001', 'STORE_002', 'STORE_003']
    skus = ['SKU_001', 'SKU_002', 'SKU_003', 'SKU_004', 'SKU_005']
    categories = ['Beverages', 'Snacks', 'Dairy']

    for date in dates:
        for store in stores:
            for sku in skus:
                category = np.random.choice(categories)
                units_sold = np.random.poisson(50)  # Mean sales of 50 units
                price = np.random.uniform(1.0, 10.0)  # Price between $1-10
                stock_qty = np.random.randint(100, 1000)  # Stock between 100-1000

                data.append({
                    'date': date,
                    'store_id': store,
                    'sku_id': sku,
                    'category': category,
                    'units_sold': units_sold,
                    'price': price,
                    'stock_qty': stock_qty
                })

    return pd.DataFrame(data)


class TestAggregatedWorkstream(unittest.TestCase):
    """Test cases for AggregatedWorkstream."""

    def setUp(self):
        """Set up test fixtures."""
        self.ws = AggregatedWorkstream()
        self.sample_df = create_sample_data()

    def test_workstream_initialization(self):
        """Test workstream initializes correctly."""
        self.assertEqual(self.ws.name, 'WS2_Aggregated')
        self.assertEqual(self.ws.priority, 2)
        self.assertIn('Store, category, SKU aggregations', self.ws.description)
        self.assertEqual(len(self.ws.created_features), 0)

    def test_execute_creates_features(self):
        """Test execute method creates expected number of features."""
        result_df = self.ws.execute(self.sample_df)

        # Should create 30-40 features (with rolling aggregations)
        self.assertGreaterEqual(len(self.ws.created_features), 30)
        self.assertLessEqual(len(self.ws.created_features), 40)

        # All created features should exist in result dataframe
        for feature in self.ws.created_features:
            self.assertIn(feature, result_df.columns)

    def test_execute_preserves_data_integrity(self):
        """Test execute preserves original data."""
        original_shape = self.sample_df.shape
        original_columns = set(self.sample_df.columns)

        result_df = self.ws.execute(self.sample_df)

        # Should preserve number of rows
        self.assertEqual(result_df.shape[0], original_shape[0])

        # Should include all original columns
        self.assertTrue(original_columns.issubset(set(result_df.columns)))

    def test_store_features_created(self):
        """Test store-level features are created correctly."""
        result_df = self.ws.execute(self.sample_df)

        # Check for expected store features
        store_features = [f for f in self.ws.created_features if f.startswith('store_')]
        self.assertGreater(len(store_features), 0)

        # Check specific features exist
        expected_store_features = ['store_product_count']
        if 'price' in self.sample_df.columns:
            expected_store_features.append('store_avg_price')
        if 'stock_qty' in self.sample_df.columns:
            expected_store_features.append('store_total_stock')

        for feature in expected_store_features:
            self.assertIn(feature, self.ws.created_features)

    def test_category_features_created(self):
        """Test category-level features are created correctly."""
        result_df = self.ws.execute(self.sample_df)

        # Check for expected category features
        category_features = [f for f in self.ws.created_features if f.startswith('category_')]
        self.assertGreater(len(category_features), 0)

        # Check specific features exist
        expected_category_features = ['category_growth_rate_7d']
        if 'price' in self.sample_df.columns:
            expected_category_features.extend(['category_price_max', 'category_price_min'])

        for feature in expected_category_features:
            self.assertIn(feature, self.ws.created_features)

    def test_sku_features_created(self):
        """Test SKU-level features are created correctly."""
        result_df = self.ws.execute(self.sample_df)

        # Check for expected SKU features
        sku_features = [f for f in self.ws.created_features if f.startswith('sku_')]
        self.assertGreater(len(sku_features), 0)

        # Check specific features exist
        expected_sku_features = [
            'sku_total_sales_all_stores',
            'sku_avg_sales_per_store',
            'sku_store_penetration',
            'sku_category_market_share'
        ]

        if 'price' in self.sample_df.columns:
            expected_sku_features.append('sku_price_percentile')

        for feature in expected_sku_features:
            self.assertIn(feature, self.ws.created_features)

    def test_rank_features_created(self):
        """Test ranking features are created correctly."""
        result_df = self.ws.execute(self.sample_df)

        # Check for expected rank features
        rank_features = [f for f in self.ws.created_features if 'rank' in f]
        self.assertGreater(len(rank_features), 0)

        # Check specific rank features exist
        expected_rank_features = [
            'sku_rank_in_store',
            'sku_rank_in_category',
            'store_rank_by_sales'
        ]

        if 'price' in self.sample_df.columns:
            expected_rank_features.append('price_rank_in_category')

        for feature in expected_rank_features:
            self.assertIn(feature, self.ws.created_features)

    def test_cross_level_features_created(self):
        """Test cross-level features are created correctly."""
        result_df = self.ws.execute(self.sample_df)

        # Check for expected cross-level features
        cross_features = [f for f in self.ws.created_features
                         if 'share' in f or 'vs_' in f]
        self.assertGreater(len(cross_features), 0)

        # Check specific cross-level features exist
        expected_cross_features = [
            'sku_store_sales_share',
            'store_category_sales_share',
            'sku_vs_store_avg',
            'sku_vs_category_avg'
        ]

        for feature in expected_cross_features:
            self.assertIn(feature, self.ws.created_features)

    def test_validation_passes(self):
        """Test validation returns expected structure."""
        result_df = self.ws.execute(self.sample_df)
        validation = self.ws.validate(result_df)

        # Check validation structure
        required_keys = ['feature_count', 'execution_time_seconds', 'missing_values',
                        'variance', 'overall_status']
        for key in required_keys:
            self.assertIn(key, validation)

        # Check feature count matches
        self.assertEqual(validation['feature_count'], len(self.ws.created_features))

        # Check missing values status
        self.assertIn(validation['missing_values']['status'], ['pass', 'fail'])

    def test_rank_features_valid_range(self):
        """Test ranking features are in valid range (>= 1)."""
        result_df = self.ws.execute(self.sample_df)

        rank_features = [f for f in self.ws.created_features if 'rank' in f]

        for rank_col in rank_features:
            if rank_col in result_df.columns:
                min_rank = result_df[rank_col].min()
                self.assertGreaterEqual(min_rank, 1, f"Rank feature {rank_col} has invalid minimum value")

    def test_share_features_valid_range(self):
        """Test share features are in valid range [0, 1]."""
        result_df = self.ws.execute(self.sample_df)

        share_features = [f for f in self.ws.created_features
                         if 'share' in f or 'percentile' in f]

        for share_col in share_features:
            if share_col in result_df.columns:
                min_share = result_df[share_col].min()
                max_share = result_df[share_col].max()
                self.assertGreaterEqual(min_share, 0, f"Share feature {share_col} has invalid minimum value")
                self.assertLessEqual(max_share, 1, f"Share feature {share_col} has invalid maximum value")

    def test_execution_time_recorded(self):
        """Test execution time is properly recorded."""
        result_df = self.ws.execute(self.sample_df)

        self.assertGreater(self.ws.execution_time, 0)
        self.assertIsInstance(self.ws.execution_time, float)

    def test_missing_required_columns_raises_error(self):
        """Test that missing required columns raise ValueError."""
        incomplete_df = self.sample_df.drop('store_id', axis=1)

        with self.assertRaises(ValueError):
            self.ws.execute(incomplete_df)


if __name__ == '__main__':
    unittest.main()
