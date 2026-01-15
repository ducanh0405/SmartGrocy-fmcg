"""
Unit Tests for ColdStartImputer

Tests fit/transform, hierarchical fallback, serialization, and diagnostics.
"""

import json
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.core.utils.cold_start_imputer import ColdStartImputer


@pytest.fixture
def sample_data():
    """Create sample data with cold start scenario."""
    np.random.seed(42)
    
    # Create base data
    data = {
        "store_id": ["S1"] * 20 + ["S2"] * 20,
        "sku_id": ["SKU1"] * 10 + ["SKU2"] * 10 + ["SKU1"] * 10 + ["SKU2"] * 10,
        "category": ["Food"] * 20 + ["Beverage"] * 20,
        "brand": ["BrandA"] * 20 + ["BrandB"] * 20,
        "date": pd.date_range("2024-01-01", periods=10).tolist() * 4,
        "sales": np.random.randint(10, 100, 40),
        "lag_sales_7d": np.random.uniform(10, 50, 40),
        "rolling_mean_7d": np.random.uniform(20, 60, 40),
        "ewm_sales_7d": np.random.uniform(15, 55, 40),
    }
    
    df = pd.DataFrame(data)
    
    # Introduce NaN for cold start simulation
    df.loc[0:4, "lag_sales_7d"] = np.nan
    df.loc[5:7, "rolling_mean_7d"] = np.nan
    df.loc[8:9, "ewm_sales_7d"] = np.nan
    
    return df


@pytest.fixture
def cold_start_data():
    """Create data with new SKU (cold start)."""
    data = {
        "store_id": ["S1"] * 5,
        "sku_id": ["NEW_SKU"] * 5,
        "category": ["Food"] * 5,
        "brand": ["BrandA"] * 5,
        "date": pd.date_range("2024-01-01", periods=5),
        "sales": [10, 20, 30, 40, 50],
        "lag_sales_7d": [np.nan] * 5,  # All NaN for new SKU
        "rolling_mean_7d": [np.nan] * 5,
        "ewm_sales_7d": [np.nan] * 5,
    }
    return pd.DataFrame(data)


@pytest.mark.unit
class TestColdStartImputer:
    """Test cases for ColdStartImputer class."""
    
    def test_init_default_levels(self):
        """Test default hierarchy levels."""
        imputer = ColdStartImputer()
        
        assert "store_sku" in imputer.levels
        assert "global" in imputer.levels
        assert imputer.agg_method == "median"
    
    def test_fit_identifies_features(self, sample_data):
        """Test fit correctly identifies lag/rolling features."""
        imputer = ColdStartImputer()
        imputer.fit(sample_data)
        
        assert imputer.fitted is True
        assert "lag_sales_7d" in imputer.cold_start_cols
        assert "rolling_mean_7d" in imputer.cold_start_cols
        assert "ewm_sales_7d" in imputer.cold_start_cols
    
    def test_transform_fills_nan(self, sample_data):
        """Test transform fills NaN values."""
        imputer = ColdStartImputer()
        imputer.fit(sample_data)
        
        nan_before = sample_data[imputer.cold_start_cols].isnull().sum().sum()
        result = imputer.transform(sample_data, add_diagnostics=False)
        nan_after = result[imputer.cold_start_cols].isnull().sum().sum()
        
        assert nan_before > 0
        assert nan_after == 0  # All NaN should be filled
    
    def test_hierarchical_fallback(self, sample_data, cold_start_data):
        """Test hierarchical fallback for new SKU."""
        imputer = ColdStartImputer()
        imputer.fit(sample_data)
        
        # Transform new SKU data
        result = imputer.transform(cold_start_data, add_diagnostics=False)
        
        # Should have no NaN after transform
        nan_after = result[imputer.cold_start_cols].isnull().sum().sum()
        assert nan_after == 0
    
    def test_diagnostic_features_added(self, sample_data):
        """Test diagnostic features are added."""
        imputer = ColdStartImputer(min_history_days=30)
        imputer.fit(sample_data)
        result = imputer.transform(sample_data, add_diagnostics=True)
        
        assert "history_len_days" in result.columns
        assert "is_cold_start_sku" in result.columns
        assert "days_since_first_sale" in result.columns
    
    def test_cold_start_flag(self, sample_data):
        """Test is_cold_start_sku flag is correctly set."""
        imputer = ColdStartImputer(min_history_days=30)
        imputer.fit(sample_data)
        result = imputer.transform(sample_data, add_diagnostics=True)
        
        # With 10 days of history and 30 day threshold, all should be cold start
        assert result["is_cold_start_sku"].sum() == len(result)
    
    def test_save_load_priors(self, sample_data):
        """Test priors can be saved and loaded."""
        imputer = ColdStartImputer()
        imputer.fit(sample_data)
        
        with tempfile.TemporaryDirectory() as tmpdir:
            priors_path = Path(tmpdir) / "priors.json"
            imputer.save_priors(priors_path)
            
            # Load in new imputer
            new_imputer = ColdStartImputer()
            new_imputer.load_priors(priors_path)
            
            assert new_imputer.fitted is True
            assert new_imputer.cold_start_cols == imputer.cold_start_cols
    
    def test_loaded_priors_work(self, sample_data, cold_start_data):
        """Test loaded priors can transform data correctly."""
        # Fit and save
        imputer = ColdStartImputer()
        imputer.fit(sample_data)
        
        with tempfile.TemporaryDirectory() as tmpdir:
            priors_path = Path(tmpdir) / "priors.json"
            imputer.save_priors(priors_path)
            
            # Load in new imputer
            new_imputer = ColdStartImputer()
            new_imputer.load_priors(priors_path)
            
            # Transform cold start data
            result = new_imputer.transform(cold_start_data, add_diagnostics=False)
            nan_after = result[new_imputer.cold_start_cols].isnull().sum().sum()
            
            assert nan_after == 0
    
    def test_unfitted_transform_raises(self, sample_data):
        """Test transform raises error if not fitted."""
        imputer = ColdStartImputer()
        
        with pytest.raises(ValueError, match="not fitted"):
            imputer.transform(sample_data)
    
    def test_fit_transform(self, sample_data):
        """Test fit_transform convenience method."""
        imputer = ColdStartImputer()
        result = imputer.fit_transform(sample_data, add_diagnostics=True)
        
        assert imputer.fitted is True
        assert "is_cold_start_sku" in result.columns
        nan_after = result[imputer.cold_start_cols].isnull().sum().sum()
        assert nan_after == 0
    
    def test_get_diagnostics(self, sample_data):
        """Test diagnostic info retrieval."""
        imputer = ColdStartImputer()
        
        # Before fit
        diag = imputer.get_diagnostics()
        assert diag["fitted"] is False
        
        # After fit
        imputer.fit(sample_data)
        diag = imputer.get_diagnostics()
        assert diag["fitted"] is True
        assert diag["n_features"] == 3
    
    def test_agg_method_mean(self, sample_data):
        """Test mean aggregation method."""
        imputer = ColdStartImputer(agg_method="mean")
        imputer.fit(sample_data)
        result = imputer.transform(sample_data, add_diagnostics=False)
        
        nan_after = result[imputer.cold_start_cols].isnull().sum().sum()
        assert nan_after == 0
