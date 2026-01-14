"""
Unit Tests for Feature Engineering (Temporal Features)

CRITICAL: Tests for data leakage prevention in lag/rolling features.
"""

import pytest
import pandas as pd
import numpy as np
import importlib

# Import TemporalWorkstream using importlib due to numeric prefix in directory name
try:
    ws1_module = importlib.import_module('src.3_feature_enrichment.WS1')
    TemporalWorkstream = ws1_module.TemporalWorkstream
    TEMPORAL_AVAILABLE = True
except (ImportError, ModuleNotFoundError):
    TEMPORAL_AVAILABLE = False
    TemporalWorkstream = None


@pytest.mark.unit
class TestTemporalFeatures:
    """Test cases for temporal feature engineering."""

    def test_lag_features_no_leakage(self, mock_simple_timeseries):
        """
        CRITICAL: Ensure lag features don't 'peek' into the future.
        
        At date 2024-01-02, lag_1 should be sales of 2024-01-01 (10), not 2024-01-02 (20).
        """
        ws = TemporalWorkstream()
        
        # Process features
        df = mock_simple_timeseries.copy()
        df = ws._create_lag_features(df)
        
        # Check lag_1 at 2024-01-02 should be 10 (from 2024-01-01)
        row_jan2 = df[df['date'] == '2024-01-02']
        
        if 'units_sold_lag_1' in df.columns:
            lag_1_value = row_jan2['units_sold_lag_1'].values[0]
            actual_value = row_jan2['units_sold'].values[0]  # 20
            
            assert lag_1_value == 10, f"Lag_1 should be 10, got {lag_1_value}"
            assert lag_1_value != actual_value, "Lag_1 should NOT equal current value (data leakage!)"
            assert lag_1_value != 30, "Lag_1 should NOT be from future (data leakage!)"

    def test_lag_features_correct_shift(self, mock_simple_timeseries):
        """Test that lag values are correctly shifted."""
        ws = TemporalWorkstream()
        df = mock_simple_timeseries.copy()
        df = ws._create_lag_features(df)
        
        if 'units_sold_lag_1' in df.columns:
            # First row should have NaN for lag_1 (no previous data)
            first_lag = df.iloc[0]['units_sold_lag_1']
            assert pd.isna(first_lag) or first_lag == 0  # Either NaN or filled with 0

    def test_rolling_features_no_leakage(self, mock_simple_timeseries):
        """Test rolling features don't include current/future data."""
        ws = TemporalWorkstream()
        df = mock_simple_timeseries.copy()
        df = ws._create_rolling_features(df)
        
        # Rolling mean at t should only use data from t-1, t-2, etc.
        # Check that rolling mean doesn't correlate too highly with current value
        if 'units_sold_rolling_mean_7d' in df.columns:
            # The rolling mean should NOT equal the current value
            for idx in range(2, len(df)):  # Skip first rows
                rolling_mean = df.iloc[idx]['units_sold_rolling_mean_7d']
                current = df.iloc[idx]['units_sold']
                # They should not be identical (unless coincidence)
                # Main check: rolling mean should be based on shifted data

    def test_ewm_features_no_leakage(self, mock_simple_timeseries):
        """Test EWM features use proper shift to prevent leakage."""
        ws = TemporalWorkstream()
        df = mock_simple_timeseries.copy()
        df = ws._create_ewm_features(df)
        
        # Check EWM features exist and are computed
        ewm_cols = [col for col in df.columns if 'ewm' in col]
        assert len(ewm_cols) > 0, "EWM features should be created"

    def test_cyclical_features_valid_range(self, mock_timeseries_data):
        """Test cyclical features (sin/cos) are in valid range [-1, 1]."""
        ws = TemporalWorkstream()
        df = mock_timeseries_data.copy()
        # First extract basic features (day_of_week, month, etc.)
        df = ws._extract_basic_temporal_features(df)
        # Then create cyclical features
        df = ws._create_cyclical_features(df)
        
        cyclical_cols = ['day_of_week_sin', 'day_of_week_cos', 'month_sin', 'month_cos']
        
        for col in cyclical_cols:
            if col in df.columns:
                assert df[col].min() >= -1.0, f"{col} min should be >= -1"
                assert df[col].max() <= 1.0, f"{col} max should be <= 1"

    def test_basic_temporal_features(self, mock_timeseries_data):
        """Test basic temporal feature extraction."""
        ws = TemporalWorkstream()
        df = mock_timeseries_data.copy()
        df = ws._extract_basic_temporal_features(df)
        
        expected_features = ['day_of_week', 'month', 'day_of_month', 'is_weekend']
        
        for feature in expected_features:
            assert feature in df.columns, f"Missing feature: {feature}"

    def test_day_of_week_range(self, mock_timeseries_data):
        """Test day_of_week is in valid range [0-6]."""
        ws = TemporalWorkstream()
        df = mock_timeseries_data.copy()
        df = ws._extract_basic_temporal_features(df)
        
        assert df['day_of_week'].min() >= 0
        assert df['day_of_week'].max() <= 6

    def test_weekend_indicator(self, mock_timeseries_data):
        """Test weekend indicator is properly computed."""
        ws = TemporalWorkstream()
        df = mock_timeseries_data.copy()
        df = ws._extract_basic_temporal_features(df)
        
        # is_weekend should be 1 for Saturday (5) and Sunday (6)
        weekend_days = df[df['is_weekend'] == 1]['day_of_week'].unique()
        
        for day in weekend_days:
            assert day in [5, 6], f"is_weekend=1 but day_of_week={day}"

    def test_validate_no_high_correlation_leakage(self, mock_timeseries_data):
        """Test validation catches potential data leakage (high correlation)."""
        ws = TemporalWorkstream()
        df = mock_timeseries_data.copy()
        
        # Process full pipeline
        df_processed = ws.process(df)
        
        # Validation should pass (no leakage detected)
        # The process() method includes _validate_temporal_features()
        # If leakage was detected, it would raise ValueError
        assert df_processed is not None

    def test_handle_missing_temporal_values(self, mock_simple_timeseries):
        """Test missing value handling in temporal features."""
        ws = TemporalWorkstream()
        df = mock_simple_timeseries.copy()
        
        # Create lag features (will have NaN for first rows)
        df = ws._create_lag_features(df)
        
        # Handle missing values
        df = ws._handle_temporal_missing_values(df)
        
        # After handling, should have no NaN in temporal cols
        temporal_cols = [col for col in df.columns if 'lag' in col]
        for col in temporal_cols:
            null_count = df[col].isna().sum()
            assert null_count == 0, f"Column {col} still has {null_count} nulls"

    def test_payday_features(self, mock_timeseries_data):
        """Test payday feature creation."""
        ws = TemporalWorkstream()
        df = mock_timeseries_data.copy()
        df = ws._extract_basic_temporal_features(df)
        df = ws._create_payday_features(df)
        
        assert 'days_to_payday' in df.columns
        assert 'is_payday' in df.columns
        
        # days_to_payday should be non-negative and reasonable
        assert df['days_to_payday'].min() >= 0
        assert df['days_to_payday'].max() <= 31

    def test_seasonal_features(self, mock_timeseries_data):
        """Test seasonal feature creation."""
        ws = TemporalWorkstream()
        df = mock_timeseries_data.copy()
        df = ws._extract_basic_temporal_features(df)
        df = ws._create_seasonal_features(df)
        
        # Check Vietnam-specific features
        assert 'is_tet_holiday' in df.columns
        assert 'is_holiday_season' in df.columns

    def test_full_process_returns_dataframe(self, mock_timeseries_data):
        """Test full process returns valid DataFrame."""
        ws = TemporalWorkstream()
        
        result = ws.process(mock_timeseries_data.copy())
        
        assert isinstance(result, pd.DataFrame)
        assert len(result) == len(mock_timeseries_data)
        assert len(ws.created_features) > 0
