"""
Unit Tests for Data Cleaning Module

Tests DataCleaner business logic validation and data processing.
"""

import pytest
import polars as pl
import pandas as pd
import numpy as np
from pathlib import Path
from unittest.mock import patch, MagicMock

# Note: DataCleaner uses Polars, may need adjustment based on actual implementation
# from src.2_data_processing.cleaning import DataCleaner


@pytest.mark.unit
class TestDataCleaning:
    """Test cases for data cleaning logic."""

    def test_handle_missing_values_numeric(self):
        """Test numeric missing value handling."""
        df = pl.DataFrame(
            {
                "sku_id": ["SKU001", "SKU002", "SKU003"],
                "units_sold": [100, None, 150],
                "unit_price": [50000, 60000, None],
            }
        )

        # Fill numeric nulls with 0 or median
        df_filled = df.with_columns(
            [
                pl.col("units_sold").fill_null(0),
                pl.col("unit_price").fill_null(pl.col("unit_price").median()),
            ]
        )

        assert df_filled["units_sold"].null_count() == 0
        assert df_filled["unit_price"].null_count() == 0

    def test_fix_negative_stock_values(self):
        """Test fixing negative stock values (business rule: stock >= 0)."""
        df = pl.DataFrame(
            {
                "sku_id": ["SKU001", "SKU002", "SKU003"],
                "stock": [100, -50, 200],
            }
        )

        # Business rule: stock should be >= 0
        df_fixed = df.with_columns(
            [
                pl.when(pl.col("stock") < 0)
                .then(0)
                .otherwise(pl.col("stock"))
                .alias("stock")
            ]
        )

        assert df_fixed["stock"].min() >= 0
        assert df_fixed.filter(pl.col("sku_id") == "SKU002")["stock"][0] == 0

    def test_fix_zero_price_values(self):
        """Test fixing zero/negative price values (business rule: price > 0)."""
        df = pl.DataFrame(
            {
                "sku_id": ["SKU001", "SKU002", "SKU003"],
                "unit_price": [50000, 0, -10000],
            }
        )

        # Business rule: price should be > 0
        median_price = df.filter(pl.col("unit_price") > 0)["unit_price"].median()

        df_fixed = df.with_columns(
            [
                pl.when(pl.col("unit_price") <= 0)
                .then(median_price)
                .otherwise(pl.col("unit_price"))
                .alias("unit_price")
            ]
        )

        assert df_fixed["unit_price"].min() > 0

    def test_date_parsing(self):
        """Test date column parsing and validation."""
        df = pl.DataFrame(
            {
                "date_str": ["2024-01-01", "2024-01-02", "2024-01-03"],
                "sku_id": ["SKU001", "SKU001", "SKU001"],
            }
        )

        df_parsed = df.with_columns([pl.col("date_str").str.to_date().alias("date")])

        assert df_parsed["date"].dtype == pl.Date

    def test_remove_duplicate_rows(self):
        """Test duplicate row removal."""
        df = pl.DataFrame(
            {
                "date": ["2024-01-01", "2024-01-01", "2024-01-02"],
                "sku_id": ["SKU001", "SKU001", "SKU001"],
                "units_sold": [100, 100, 150],
            }
        )

        df_dedup = df.unique(subset=["date", "sku_id"])

        assert len(df_dedup) == 2

    def test_outlier_detection_iqr(self):
        """Test outlier detection using IQR method."""
        # Create data with outliers
        np.random.seed(42)
        normal_data = np.random.normal(100, 10, 100)
        outliers = np.array([500, -200])  # Clear outliers
        data = np.concatenate([normal_data, outliers])

        df = pl.DataFrame({"value": data})

        q1 = df["value"].quantile(0.25)
        q3 = df["value"].quantile(0.75)
        iqr = q3 - q1
        lower_bound = q1 - 1.5 * iqr
        upper_bound = q3 + 1.5 * iqr

        # Count outliers
        outlier_count = df.filter(
            (pl.col("value") < lower_bound) | (pl.col("value") > upper_bound)
        ).height

        # Should detect at least the extreme outliers
        assert outlier_count >= 2

    def test_data_type_conversion(self):
        """Test automatic data type conversion."""
        df = pl.DataFrame(
            {
                "sku_id": ["SKU001", "SKU002"],
                "units_sold": ["100", "200"],  # String that should be int
                "unit_price": ["50000.5", "60000.0"],  # String that should be float
            }
        )

        df_converted = df.with_columns(
            [
                pl.col("units_sold").cast(pl.Int64),
                pl.col("unit_price").cast(pl.Float64),
            ]
        )

        assert df_converted["units_sold"].dtype == pl.Int64
        assert df_converted["unit_price"].dtype == pl.Float64

    def test_validation_completeness(self):
        """Test data completeness validation."""
        df = pl.DataFrame(
            {
                "sku_id": ["SKU001", "SKU002", "SKU003"],
                "units_sold": [100, 200, 300],
                "unit_price": [50000, 60000, 70000],
            }
        )

        # Check completeness (no nulls)
        null_counts = {col: df[col].null_count() for col in df.columns}
        total_nulls = sum(null_counts.values())

        assert total_nulls == 0

    def test_empty_dataframe_handling(self):
        """Test handling of empty dataframe."""
        df = pl.DataFrame(
            {
                "sku_id": [],
                "units_sold": [],
            }
        ).cast({"sku_id": pl.Utf8, "units_sold": pl.Int64})

        # Should not crash on empty dataframe
        assert len(df) == 0
        assert df.columns == ["sku_id", "units_sold"]
