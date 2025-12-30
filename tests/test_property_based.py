"""
Property-Based Tests for DataStorm Pipeline
============================================

Uses Hypothesis library to automatically generate edge cases
and ensure pipeline robustness against unexpected inputs.

Run with: pytest tests/test_property_based.py -v
"""

import pytest
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

try:
    from hypothesis import given, strategies as st, settings, assume
    from hypothesis.extra.pandas import column, data_frames, range_indexes, series

    HYPOTHESIS_AVAILABLE = True
except ImportError:
    HYPOTHESIS_AVAILABLE = False
    pytest.skip("Hypothesis not installed", allow_module_level=True)


# ============================================================================
# Data Generation Strategies
# ============================================================================


@st.composite
def fmcg_dataframes(draw, min_rows=10, max_rows=100):
    """Generate random FMCG-like DataFrames."""
    n_rows = draw(st.integers(min_value=min_rows, max_value=max_rows))

    # Generate dates
    start_date = datetime(2022, 1, 1)
    dates = [start_date + timedelta(days=i % 365) for i in range(n_rows)]

    # Generate store IDs
    store_ids = [f"S{draw(st.integers(1, 50)):03d}" for _ in range(n_rows)]

    # Generate SKU IDs
    sku_ids = [f"SKU{draw(st.integers(1, 200)):05d}" for _ in range(n_rows)]

    # Generate sales (non-negative integers, mostly small)
    units_sold = draw(
        st.lists(
            st.integers(min_value=0, max_value=500), min_size=n_rows, max_size=n_rows
        )
    )

    # Generate prices
    list_price = draw(
        st.lists(
            st.floats(min_value=1.0, max_value=100.0, allow_nan=False),
            min_size=n_rows,
            max_size=n_rows,
        )
    )

    return pd.DataFrame(
        {
            "date": dates,
            "store_id": store_ids,
            "sku_id": sku_ids,
            "units_sold": units_sold,
            "list_price": list_price,
            "category": ["Food"] * n_rows,
        }
    )


# ============================================================================
# Property Tests for Data Pipeline
# ============================================================================


class TestDataPipelineProperties:
    """Property-based tests for data pipeline invariants."""

    @given(units=st.lists(st.integers(min_value=0, max_value=1000), min_size=5))
    @settings(max_examples=50)
    def test_lag_features_never_leak_future(self, units):
        """Lag features should never contain future information."""
        df = pd.DataFrame({"units_sold": units})
        df["lag_1"] = df["units_sold"].shift(1)
        df["lag_7"] = df["units_sold"].shift(7)

        # First N rows should be NaN for lag_N
        assert pd.isna(df["lag_1"].iloc[0])
        if len(df) >= 7:
            for i in range(7):
                assert pd.isna(df["lag_7"].iloc[i])

    @given(
        values=st.lists(
            st.floats(min_value=-100, max_value=100, allow_nan=False), min_size=10
        )
    )
    @settings(max_examples=50)
    def test_rolling_mean_bounded_by_extremes(self, values):
        """Rolling mean should be bounded by min and max of window."""
        df = pd.DataFrame({"value": values})
        df["roll_mean_3"] = df["value"].rolling(3).mean()

        # Check bounds for each valid rolling mean
        for i in range(2, len(df)):
            window_vals = values[i - 2 : i + 1]
            mean_val = df["roll_mean_3"].iloc[i]
            if not pd.isna(mean_val):
                assert min(window_vals) <= mean_val <= max(window_vals)

    @given(st.data())
    @settings(max_examples=30)
    def test_schema_validation_never_crashes(self, data):
        """Schema validation should gracefully handle edge cases."""
        from src.core.data_schemas import validate_raw_data, PANDERA_AVAILABLE

        if not PANDERA_AVAILABLE:
            pytest.skip("Pandera not available")

        # Generate potentially problematic DataFrame
        n_rows = data.draw(st.integers(1, 20))
        df = pd.DataFrame(
            {
                "date": [datetime.now() + timedelta(days=i) for i in range(n_rows)],
                "store_id": [f"S{i}" for i in range(n_rows)],
                "sku_id": [f"SKU{i}" for i in range(n_rows)],
                "units_sold": data.draw(
                    st.lists(
                        st.integers(min_value=-10, max_value=1000),
                        min_size=n_rows,
                        max_size=n_rows,
                    )
                ),
                "list_price": data.draw(
                    st.lists(
                        st.floats(allow_nan=True, allow_infinity=True),
                        min_size=n_rows,
                        max_size=n_rows,
                    )
                ),
            }
        )

        # Should not raise unhandled exception
        try:
            validate_raw_data(df, raise_on_error=False)
        except Exception as e:
            pytest.fail(f"Schema validation crashed: {e}")


# ============================================================================
# Property Tests for Model Predictions
# ============================================================================


class TestModelProperties:
    """Property-based tests for model prediction invariants."""

    @given(
        predictions=st.lists(
            st.floats(min_value=-100, max_value=100, allow_nan=False), min_size=10
        )
    )
    @settings(max_examples=50)
    def test_clipped_predictions_always_in_bounds(self, predictions):
        """Clipped predictions should always be within specified bounds."""
        pred_array = np.array(predictions)
        min_pred, max_pred = 0.0, 500.0

        clipped = np.clip(pred_array, min_pred, max_pred)

        assert np.all(clipped >= min_pred)
        assert np.all(clipped <= max_pred)

    @given(
        y_true=st.lists(
            st.floats(min_value=0.1, max_value=100, allow_nan=False), min_size=5
        ),
        y_pred=st.lists(
            st.floats(min_value=0.1, max_value=100, allow_nan=False), min_size=5
        ),
    )
    @settings(max_examples=50)
    def test_mape_always_non_negative(self, y_true, y_pred):
        """MAPE should always be non-negative."""
        assume(len(y_true) == len(y_pred))
        assume(all(y != 0 for y in y_true))

        y_true_arr = np.array(y_true)
        y_pred_arr = np.array(y_pred)

        mape = np.mean(np.abs((y_true_arr - y_pred_arr) / y_true_arr)) * 100

        assert mape >= 0


# ============================================================================
# Property Tests for Feature Engineering
# ============================================================================


class TestFeatureEngineeringProperties:
    """Property-based tests for feature engineering invariants."""

    @given(
        values=st.lists(
            st.floats(min_value=0, max_value=1000, allow_nan=False), min_size=5
        )
    )
    @settings(max_examples=50)
    def test_percentage_change_bounded(self, values):
        """Percentage change should be bounded for non-zero values."""
        df = pd.DataFrame({"value": values})
        df["pct_change"] = df["value"].pct_change()

        # First row is always NaN
        assert pd.isna(df["pct_change"].iloc[0])

        # Non-zero previous values should produce finite pct_change
        for i in range(1, len(df)):
            if values[i - 1] != 0 and not pd.isna(df["pct_change"].iloc[i]):
                assert np.isfinite(df["pct_change"].iloc[i])


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
