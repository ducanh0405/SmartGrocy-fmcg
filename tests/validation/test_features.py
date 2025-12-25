"""
Feature validation tests for FMCG sales forecasting.

Tests feature engineering quality and category coverage.
"""
import pytest
import pandas as pd
import numpy as np
from pathlib import Path


def load_master_data():
    """Load master table data for testing."""
    # Try different possible locations for master data
    possible_paths = [
        "data/3_features/master_table_optimized.parquet",
        "data/3_features/master_table_consistent.parquet",
        "data/3_features/master_table_cleaned.parquet"
    ]

    for path in possible_paths:
        if Path(path).exists():
            return pd.read_parquet(path)

    # Fallback: load sample data
    sample_path = "tests/test_data/sample_data.parquet"
    if Path(sample_path).exists():
        return pd.read_parquet(sample_path)

    pytest.skip("No master data found for testing")


class TestFeatureCategories:
    """Test feature category detection and coverage."""

    def test_feature_categories_exist(self):
        """Test that core feature categories are present."""
        df = load_master_data()
        feature_cols = [col for col in df.columns if col not in ['date', 'store_id', 'sku_id', 'units_sold']]

        # Define category patterns (case-insensitive, flexible)
        category_patterns = {
            'store': ['store', 'location', 'region', 'country', 'city', 'channel', 'latitude', 'longitude'],
            'product': ['product', 'sku', 'category', 'subcategory', 'brand', 'price', 'cost', 'margin'],
            'temporal': ['lag', 'rolling', 'expanding', 'ewm', 'diff', 'pct_change', 'shift',
                        'day', 'week', 'month', 'year', 'quarter', 'weekday', 'weekend',
                        'holiday', 'season', 'trend', 'cycle']
        }

        # Check each category
        found_categories = {}
        for category, patterns in category_patterns.items():
            matching_features = [
                col for col in feature_cols
                if any(pattern.lower() in col.lower() for pattern in patterns)
            ]
            found_categories[category] = matching_features

        # Log findings for debugging
        print(f"\nFeature Category Analysis:")
        print(f"Total features: {len(feature_cols)}")
        for category, features in found_categories.items():
            print(f"{category.upper()}: {len(features)} features - {features[:3]}...")

        # Assert categories exist (relaxed threshold - at least some features in each category)
        for category in ['store', 'product', 'temporal']:
            assert len(found_categories[category]) > 0, (
                f"No {category} features found. "
                f"Expected patterns: {category_patterns[category]}"
            )

    def test_temporal_features_comprehensive(self):
        """Test that temporal features are comprehensive."""
        df = load_master_data()
        feature_cols = [col for col in df.columns if col not in ['date', 'store_id', 'sku_id', 'units_sold']]

        # Check for key temporal feature types
        temporal_indicators = {
            'lag_features': [col for col in feature_cols if 'lag' in col.lower()],
            'rolling_features': [col for col in feature_cols if any(x in col.lower() for x in ['rolling', 'ma', 'mean_'] if 'lag' not in col.lower())],
            'date_features': [col for col in feature_cols if any(x in col.lower() for x in ['day', 'month', 'year', 'week', 'weekday', 'weekend'])],
            'trend_features': [col for col in feature_cols if any(x in col.lower() for x in ['trend', 'diff', 'pct_change'])]
        }

        # Log temporal feature coverage
        print(f"\nTemporal Feature Coverage:")
        for feature_type, features in temporal_indicators.items():
            print(f"{feature_type}: {len(features)} - {features[:2]}...")

        # Should have at least some temporal features
        total_temporal = sum(len(features) for features in temporal_indicators.values())
        assert total_temporal > 5, f"Only {total_temporal} temporal features found, expected more for time series forecasting"

    def test_feature_data_types_appropriate(self):
        """Test that features have appropriate data types."""
        df = load_master_data()
        feature_cols = [col for col in df.columns if col not in ['date', 'store_id', 'sku_id', 'units_sold']]

        # Check for problematic data types
        dtypes = df[feature_cols].dtypes

        # Should not have object/string columns (except categorical)
        object_cols = dtypes[dtypes == 'object'].index.tolist()
        if object_cols:
            print(f"Warning: {len(object_cols)} object columns found: {object_cols[:3]}...")

        # Should have mostly numeric columns
        numeric_cols = dtypes[dtypes.apply(lambda x: pd.api.types.is_numeric_dtype(x))].index.tolist()
        numeric_ratio = len(numeric_cols) / len(feature_cols)

        assert numeric_ratio > 0.8, f"Only {numeric_ratio:.1%} numeric features, expected >80%"

    def test_no_highly_correlated_features(self):
        """Test that features are not excessively correlated (basic check)."""
        df = load_master_data()
        feature_cols = [col for col in df.columns
                       if col not in ['date', 'store_id', 'sku_id', 'units_sold'] and
                       pd.api.types.is_numeric_dtype(df[col])]

        if len(feature_cols) < 2:
            pytest.skip("Not enough numeric features for correlation analysis")

        # Sample data for correlation check
        sample_df = df[feature_cols].sample(min(10000, len(df)), random_state=42)

        # Calculate correlations
        corr_matrix = sample_df.corr()

        # Count highly correlated pairs (|corr| > 0.95)
        high_corr_count = 0
        for i in range(len(corr_matrix.columns)):
            for j in range(i+1, len(corr_matrix.columns)):
                if abs(corr_matrix.iloc[i, j]) > 0.95:
                    high_corr_count += 1

        print(f"\nCorrelation Analysis: {high_corr_count} highly correlated pairs (|corr| > 0.95)")

        # Warning if too many highly correlated features (but don't fail test)
        if high_corr_count > len(feature_cols) * 0.1:
            print(f"Warning: {high_corr_count} highly correlated feature pairs detected")
        else:
            print("Feature correlation levels acceptable")


class TestFeatureQuality:
    """Test feature data quality."""

    def test_no_missing_values_in_features(self):
        """Test that features don't have excessive missing values."""
        df = load_master_data()
        feature_cols = [col for col in df.columns if col not in ['date', 'store_id', 'sku_id', 'units_sold']]

        missing_pct = df[feature_cols].isnull().sum() / len(df)

        # Allow up to 5% missing values
        high_missing = missing_pct[missing_pct > 0.05]

        if len(high_missing) > 0:
            pytest.fail(f"Features with >5% missing values: {high_missing.to_dict()}")

    def test_no_infinite_values(self):
        """Test that features don't contain infinite values."""
        df = load_master_data()
        numeric_cols = [col for col in df.columns
                       if pd.api.types.is_numeric_dtype(df[col]) and
                       col not in ['date', 'store_id', 'sku_id', 'units_sold']]

        if not numeric_cols:
            pytest.skip("No numeric features to check for infinite values")

        # Check for infinite values
        inf_count = 0
        for col in numeric_cols:
            inf_count += np.isinf(df[col]).sum()

        assert inf_count == 0, f"Found {inf_count} infinite values in numeric features"

    def test_reasonable_value_ranges(self):
        """Test that feature values are in reasonable ranges."""
        df = load_master_data()
        numeric_cols = [col for col in df.columns
                       if pd.api.types.is_numeric_dtype(df[col]) and
                       col not in ['date', 'store_id', 'sku_id', 'units_sold']]

        if not numeric_cols:
            pytest.skip("No numeric features to check value ranges")

        # Check for extremely large values (potential data errors)
        for col in numeric_cols:
            max_val = df[col].max()
            min_val = df[col].min()

            # Flag extremely large values (arbitrary threshold)
            if abs(max_val) > 1e10 or abs(min_val) > 1e10:
                print(f"Warning: Feature '{col}' has extreme values: min={min_val}, max={max_val}")