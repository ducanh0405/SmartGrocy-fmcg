"""
Contextual Outlier Detector

Seasonal-aware outlier detection that preserves business patterns
like Tết peaks while removing genuine data errors.
"""

import logging
from typing import Optional, Tuple

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


class ContextualOutlierDetector:
    """
    Detect outliers with seasonal context awareness.
    
    Key principle: An outlier on Tết is DIFFERENT from an outlier on a normal day.
    Only flag values as outliers if they are extreme EVEN considering seasonality.
    """

    def __init__(
        self,
        seasonal_window: int = 7,  # Compare to ±7 days last year
        extreme_multiplier: float = 3.0,  # Must be 3x seasonal baseline
        logger: Optional[logging.Logger] = None,
    ):
        """
        Initialize contextual outlier detector.

        Args:
            seasonal_window: Days around same date last year to compare
            extreme_multiplier: Threshold multiplier vs seasonal baseline
            logger: Optional logger
        """
        self.seasonal_window = seasonal_window
        self.extreme_multiplier = extreme_multiplier
        self.logger = logger or logging.getLogger(__name__)

    def detect_and_handle(
        self,
        df: pd.DataFrame,
        target_col: str = "units_sold",
        date_col: str = "date",
        group_cols: Optional[list] = None,
    ) -> pd.DataFrame:
        """
        Detect and winsorize contextual outliers.

        Args:
            df: Input DataFrame
            target_col: Column to check for outliers
            date_col: Date column
            group_cols: Grouping columns (e.g., ['store_id', 'sku_id'])

        Returns:
            DataFrame with outliers winsorized
        """
        self.logger.info(f"Running contextual outlier detection on {target_col}...")

        if target_col not in df.columns:
            self.logger.warning(f"Column {target_col} not found, skipping")
            return df

        df = df.copy()
        group_cols = group_cols or ["store_id", "sku_id"]

        # Ensure date is datetime
        if not pd.api.types.is_datetime64_any_dtype(df[date_col]):
            df[date_col] = pd.to_datetime(df[date_col])

        # Add helper columns
        df["year"] = df[date_col].dt.year
        df["day_of_year"] = df[date_col].dt.dayofyear
        df["month"] = df[date_col].dt.month
        df["day"] = df[date_col].dt.day

        # Calculate seasonal baseline (last year same period)
        df = self._calculate_seasonal_baseline(df, target_col, group_cols)

        # Calculate IQR bounds (traditional)
        q1, q3, iqr = self._calculate_iqr(df[target_col])
        traditional_upper = q3 + 1.5 * iqr

        # Contextual outlier detection
        outlier_mask = self._identify_contextual_outliers(
            df, target_col, traditional_upper
        )

        outliers_found = outlier_mask.sum()

        if outliers_found > 0:
            # Winsorize (not delete!)
            winsorize_value = traditional_upper
            df.loc[outlier_mask, target_col] = winsorize_value

            self.logger.info(
                f"✅ Winsorized {outliers_found} contextual outliers "
                f"(preserved seasonal patterns like Tết)"
            )

            # Show examples of what was preserved
            high_seasonal_preserved = (
                (df[target_col] > traditional_upper * 0.5) &
                (df["seasonal_baseline"] > df[target_col].median()) &
                (~outlier_mask)
            ).sum()

            if high_seasonal_preserved > 0:
                self.logger.info(
                    f"  📊 Preserved {high_seasonal_preserved} high seasonal values "
                    f"(e.g., Tết, holidays)"
                )

        # Cleanup helper columns
        df = df.drop(columns=["year", "day_of_year", "month", "day", "seasonal_baseline"])

        return df

    def _calculate_seasonal_baseline(
        self, df: pd.DataFrame, target_col: str, group_cols: list
    ) -> pd.DataFrame:
        """
        Calculate baseline from same period last year.

        For each row, compute the median of the same ±window days last year.
        """
        # Shift by approximately 1 year (365 days)
        df["seasonal_baseline"] = np.nan

        for group_values, group_df in df.groupby(group_cols):
            group_idx = group_df.index

            for idx in group_idx:
                current_doy = df.loc[idx, "day_of_year"]
                current_year = df.loc[idx, "year"]

                # Get same period last year
                last_year_mask = (
                    (df["year"] == current_year - 1) &
                    (df["day_of_year"] >= current_doy - self.seasonal_window) &
                    (df["day_of_year"] <= current_doy + self.seasonal_window)
                )

                # Apply group filter
                for col, val in zip(group_cols, group_values if isinstance(group_values, tuple) else [group_values], strict=False):
                    last_year_mask &= df[col] == val

                last_year_values = df.loc[last_year_mask, target_col]

                if len(last_year_values) > 0:
                    df.loc[idx, "seasonal_baseline"] = last_year_values.median()

        # Fill missing baselines with group median
        df["seasonal_baseline"] = df.groupby(group_cols)["seasonal_baseline"].transform(
            lambda x: x.fillna(x.median())
        )

        # Fill remaining with global median
        df["seasonal_baseline"] = df["seasonal_baseline"].fillna(df[target_col].median())

        return df

    def _calculate_iqr(self, series: pd.Series) -> Tuple[float, float, float]:
        """Calculate Q1, Q3, IQR."""
        q1 = series.quantile(0.25)
        q3 = series.quantile(0.75)
        iqr = q3 - q1
        return q1, q3, iqr

    def _identify_contextual_outliers(
        self, df: pd.DataFrame, target_col: str, iqr_upper: float
    ) -> pd.Series:
        """
        Identify outliers using BOTH seasonal context AND IQR.

        An outlier must satisfy BOTH:
        1. Exceeds IQR threshold (traditional)
        2. Exceeds seasonal baseline by extreme_multiplier

        This preserves Tết spikes (high but normal for that season).
        """
        # Condition 1: Exceeds traditional IQR
        exceeds_iqr = df[target_col] > iqr_upper

        # Condition 2: Exceeds seasonal expectation by extreme amount
        exceeds_seasonal = (
            df[target_col] > df["seasonal_baseline"] * self.extreme_multiplier
        )

        # BOTH must be true to flag as outlier
        # If only IQR is high but seasonal baseline is also high → Keep it (Tết)
        outlier_mask = exceeds_iqr & exceeds_seasonal

        return outlier_mask


def interpolate_inventory(
    df: pd.DataFrame,
    inventory_cols: Optional[list] = None,
    group_cols: Optional[list] = None,
) -> pd.DataFrame:
    """
    Interpolate missing inventory values using time-based linear interpolation.

    Args:
        df: Input DataFrame
        inventory_cols: Columns to interpolate (default: stock-related cols)
        group_cols: Grouping columns (default: ['store_id', 'sku_id'])

    Returns:
        DataFrame with interpolated inventory
    """
    df = df.copy()

    inventory_cols = inventory_cols or [
        "stock_on_hand",
        "quantity",
        "inventory_level",
        "current_stock",
    ]
    group_cols = group_cols or ["store_id", "sku_id"]

    # Filter to existing columns
    inventory_cols = [col for col in inventory_cols if col in df.columns]

    if not inventory_cols:
        logger.warning("No inventory columns found for interpolation")
        return df

    for col in inventory_cols:
        before_nulls = df[col].isna().sum()

        # Group-wise time interpolation
        df[col] = df.groupby(group_cols)[col].apply(
            lambda x: x.interpolate(method="linear", limit_direction="both")
        )

        after_nulls = df[col].isna().sum()
        filled = before_nulls - after_nulls

        if filled > 0:
            logger.info(f"✅ Interpolated {filled} missing values in {col}")

    return df


def smart_zero_fill_sales(
    df: pd.DataFrame,
    sales_cols: Optional[list] = None,
    price_col: str = "list_price",
) -> pd.DataFrame:
    """
    Fill missing sales with 0 ONLY when store was operational.

    Logic: If price exists → Store was open → Missing sales = likely 0 sales
           If price is also missing → Store was closed → Keep NaN

    Args:
        df: Input DataFrame
        sales_cols: Sales columns to fill
        price_col: Reference column to check if store was open

    Returns:
        DataFrame with intelligently filled sales
    """
    df = df.copy()

    sales_cols = sales_cols or ["units_sold", "gross_sales", "net_sales"]
    sales_cols = [col for col in sales_cols if col in df.columns]

    if price_col not in df.columns:
        logger.warning(f"Price column {price_col} not found, skipping smart fill")
        return df

    # Mask: Store was operational (price exists)
    operational_mask = df[price_col].notna()

    for col in sales_cols:
        # Fill 0 only where store was open but no sales recorded
        fill_mask = operational_mask & df[col].isna()
        filled_count = fill_mask.sum()

        if filled_count > 0:
            df.loc[fill_mask, col] = 0
            logger.info(
                f"✅ Smart zero-filled {filled_count} values in {col} "
                f"(store was open)"
            )

    return df
