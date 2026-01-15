"""
Cold Start Imputer Tests
=========================

Unit tests for ColdStartImputer with cold start scenarios.
"""

import numpy as np
import pandas as pd
import pytest

# Import using relative path from conftest
from src.core.utils.cold_start_imputer import ColdStartImputer, ColdStartConfig


@pytest.fixture
def mock_train_data():
    """Create mock training data with established SKUs."""
    np.random.seed(42)
    
    data = []
    # Create 5 established SKUs with 90 days history
    for sku_idx in range(5):
        dates = pd.date_range("2024-01-01", periods=90, freq="D")
        for date in dates:
            data.append({
                "date": date,
                "store_id": "STORE_001",
                "sku_id": f"SKU_{sku_idx:03d}",
                "category": "Category_A" if sku_idx < 3 else "Category_B",
                "brand": "Brand_X" if sku_idx < 2 else "Brand_Y",
                "units_sold": np.random.poisson(50),
            })
    
    df = pd.DataFrame(data)
    
    # Add lag features (simulating WS3 output)
    df = df.sort_values(["store_id", "sku_id", "date"]).reset_index(drop=True)
    for lag in [1, 7, 14]:
        df[f"units_sold_lag_{lag}d"] = (
            df.groupby(["store_id", "sku_id"])["units_sold"].shift(lag)
        )
    
    return df


@pytest.fixture
def mock_test_data_with_cold_start():
    """Create test data with cold start SKUs."""
    np.random.seed(123)
    
    data = []
    
    # Established SKU (from training): 10 more days
    dates_old = pd.date_range("2024-04-01", periods=10, freq="D")
    for date in dates_old:
        data.append({
            "date": date,
            "store_id": "STORE_001",
            "sku_id": "SKU_001",  # Was in training
            "category": "Category_A",
            "brand": "Brand_X",
            "units_sold": np.random.poisson(50),
        })
    
    # Cold start SKU: only 3 days history
    dates_new = pd.date_range("2024-04-08", periods=3, freq="D")
    for date in dates_new:
        data.append({
            "date": date,
            "store_id": "STORE_001",
            "sku_id": "SKU_NEW_999",  # NOT in training
            "category": "Category_A",  # Same category as SKU_001
            "brand": "Brand_Z",  # New brand
            "units_sold": np.random.poisson(20),
        })
    
    df = pd.DataFrame(data)
    df = df.sort_values(["store_id", "sku_id", "date"]).reset_index(drop=True)
    
    # Add lag features (will have NaN for cold start)
    for lag in [1, 7, 14]:
        df[f"units_sold_lag_{lag}d"] = (
            df.groupby(["store_id", "sku_id"])["units_sold"].shift(lag)
        )
    
    return df


def test_cold_start_imputer_fit(mock_train_data):
    """Test that imputer fits without errors."""
    imputer = ColdStartImputer()
    imputer.fit(mock_train_data)
    
    assert imputer.is_fitted
    assert len(imputer.lag_features) == 3  # 3 lag features
    assert len(imputer.priors) == 3
    assert len(imputer.global_priors) == 3


def test_cold_start_imputer_transform_reduces_nan(mock_train_data, mock_test_data_with_cold_start):
    """Test that transform reduces NaN count."""
    # Fit on training data
    imputer = ColdStartImputer()
    imputer.fit(mock_train_data)
    
    # Check NaN before imputation
    test_data = mock_test_data_with_cold_start
    lag_cols = [c for c in test_data.columns if "lag_" in c]
    nan_before = test_data[lag_cols].isna().sum().sum()
    
    # Transform (impute)
    test_imputed = imputer.transform(test_data)
    nan_after = test_imputed[lag_cols].isna().sum().sum()
    
    print(f"\n   NaN before imputation: {nan_before}")
    print(f"   NaN after imputation: {nan_after}")
    
    # Should reduce NaN significantly
    assert nan_after < nan_before, "Imputation should reduce NaN count"
    # Ideally should eliminate all NaN (if priors available)
    assert nan_after == 0, "All NaN should be imputed"


def test_cold_start_imputer_preserves_non_nan(mock_train_data, mock_test_data_with_cold_start):
    """Test that imputation preserves non-NaN values."""
    imputer = ColdStartImputer()
    imputer.fit(mock_train_data)
    
    test_data = mock_test_data_with_cold_start
    
    # Find non-NaN values before
    lag_cols = [c for c in test_data.columns if "lag_" in c]
    non_nan_mask = ~test_data[lag_cols].isna()
    original_values = test_data[lag_cols].where(non_nan_mask)
    
    # Transform
    test_imputed = imputer.transform(test_data)
    
    # Check that non-NaN values are preserved
    for col in lag_cols:
        original_non_nan = original_values[col].dropna()
        imputed_non_nan = test_imputed.loc[original_non_nan.index, col]
        
        # Should be identical
        pd.testing.assert_series_equal(
            original_non_nan,
            imputed_non_nan,
            check_names=False,
            check_dtype=False,
        )


def test_cold_start_imputer_adds_diagnostic_features(mock_train_data, mock_test_data_with_cold_start):
    """Test that diagnostic features are added."""
    imputer = ColdStartImputer()
    imputer.fit(mock_train_data)
    
    test_imputed = imputer.transform(mock_test_data_with_cold_start)
    
    # Check diagnostic features exist
    assert "history_len_days" in test_imputed.columns
    assert "days_since_first_sale" in test_imputed.columns
    assert "is_cold_start_sku" in test_imputed.columns
    
    # Check cold start flag correctness
    cold_start_sku = test_imputed[test_imputed["sku_id"] == "SKU_NEW_999"]
    assert cold_start_sku["is_cold_start_sku"].iloc[0] == 1, "Cold start SKU should be flagged"
    
    established_sku = test_imputed[test_imputed["sku_id"] == "SKU_001"]
    assert established_sku["is_cold_start_sku"].iloc[0] == 0, "Established SKU should not be flagged"


def test_cold_start_imputer_hierarchical_fallback():
    """Test hierarchical fallback logic with mock priors."""
    config = ColdStartConfig(agg_method="median")
    imputer = ColdStartImputer(config)
    
    # Manually set priors for testing
    imputer.lag_features = ["units_sold_lag_7d"]
    imputer.priors = {
        "units_sold_lag_7d": {
            "store_STORE_001__sku_SKU_001": 50.0,
            "store_STORE_001__category_Category_A": 45.0,
            "category_Category_A": 40.0,
        }
    }
    imputer.global_priors = {"units_sold_lag_7d": 30.0}
    imputer.is_fitted = True
    
    # Test data with different scenarios
    test_data = pd.DataFrame({
        "date": pd.date_range("2024-04-01", periods=4),
        "store_id": ["STORE_001", "STORE_001", "STORE_001", "STORE_002"],
        "sku_id": ["SKU_001", "SKU_NEW", "SKU_NEW", "SKU_NEW"],
        "category": ["Category_A", "Category_A", "Category_B", "Category_A"],
        "units_sold_lag_7d": [np.nan, np.nan, np.nan, np.nan],
    })
    
    result = imputer.transform(test_data)
    
    # Row 0: Exact match (store, sku) → 50.0
    assert result.loc[0, "units_sold_lag_7d"] == 50.0
    
    # Row 1: Fallback to (store, category) → 45.0
    assert result.loc[1, "units_sold_lag_7d"] == 45.0
    
    # Row 2: Fallback to global (no matching category) → 30.0
    assert result.loc[2, "units_sold_lag_7d"] == 30.0
    
    # Row 3: Different store, fallback to category → 40.0
    assert result.loc[3, "units_sold_lag_7d"] == 40.0


def test_cold_start_imputer_save_load(mock_train_data, tmp_path):
    """Test save/load priors functionality."""
    # Fit and save
    imputer = ColdStartImputer()
    imputer.fit(mock_train_data)
    
    priors_file = tmp_path / "test_priors.json"
    imputer.save_priors(str(priors_file))
    
    assert priors_file.exists()
    
    # Load and verify
    imputer_loaded = ColdStartImputer.load_priors(str(priors_file))
    
    assert imputer_loaded.is_fitted
    assert imputer_loaded.lag_features == imputer.lag_features
    assert len(imputer_loaded.priors) == len(imputer.priors)
    assert imputer_loaded.global_priors == imputer.global_priors


if __name__ == "__main__":
    # Run tests with pytest
    pytest.main([__file__, "-v", "-s"])
