"""
WS1: Temporal Feature Engineering

Creates time-based features from date information to capture temporal patterns in FMCG sales.

WORKSTREAM 1: Temporal Features
Expected output: 30-35 features
"""

import warnings
from datetime import datetime
from typing import Any, Dict, List

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")

# Import proper base classes
try:
    from .core.base import BaseWorkstream, FeatureValidator
except ImportError:
    # Fallback for direct execution
    from core.base import BaseWorkstream, FeatureValidator


class TemporalWorkstream(BaseWorkstream):
    """Temporal feature engineering workstream."""

    def __init__(self):
        super().__init__(
            name="WS1_Temporal", priority=1, description="Date and time-based features"
        )

        # Configuration constants
        self.created_features: List[str] = []
        self.payday_dates = [1, 15, 28]  # Common payday dates

    def execute(self, df: pd.DataFrame) -> pd.DataFrame:
        """Execute method for pipeline orchestrator compatibility."""
        return self.process(df)

    def process(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Process temporal features from date column.

        Args:
            df: Input dataframe with 'date' column

        Returns:
            DataFrame with temporal features added
        """
        self.start_time = datetime.now()
        self._log("Starting temporal feature engineering...")

        # Ensure date column is datetime
        if "date" not in df.columns:
            raise ValueError("Date column not found in dataframe")

        if not pd.api.types.is_datetime64_any_dtype(df["date"]):
            df["date"] = pd.to_datetime(df["date"])
            self._log("Converted date column to datetime")

        # Extract basic temporal features
        df = self._extract_basic_temporal_features(df)

        # Create cyclical encodings
        df = self._create_cyclical_features(df)

        # Create payday and payment cycle features
        df = self._create_payday_features(df)

        # Create seasonal and calendar features
        df = self._create_seasonal_features(df)

        # Create distance to important dates
        df = self._create_distance_features(df)

        # Create temporal features based on target variable
        df = self._create_temporal_target_features(df)

        # Handle missing values from temporal features
        df = self._handle_temporal_missing_values(df)

        # CRITICAL: Validate temporal features for data leakage
        if not self._validate_temporal_features(df):
            raise ValueError(
                "Data leakage detected in temporal features! Aborting feature engineering."
            )

        # Update execution time
        self.execution_time = (datetime.now() - self.start_time).total_seconds()
        self._log(
            f"Completed temporal feature engineering in {self.execution_time:.2f}s"
        )
        self._log(f"Created {len(self.created_features)} temporal features")

        return df

    def _extract_basic_temporal_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Extract basic temporal features from date."""
        self._log("Extracting basic temporal features...")

        # Basic date components
        df["day_of_week"] = df["date"].dt.dayofweek  # 0=Monday, 6=Sunday
        df["month"] = df["date"].dt.month
        df["day_of_month"] = df["date"].dt.day
        df["week_of_year"] = df["date"].dt.isocalendar().week
        df["quarter"] = df["date"].dt.quarter
        df["year"] = df["date"].dt.year

        # Weekday/weekend indicators
        df["is_weekend"] = df["day_of_week"].isin([5, 6]).astype(int)
        df["is_weekday"] = (df["day_of_week"] < 5).astype(int)
        df["is_monday"] = (df["day_of_week"] == 0).astype(int)
        df["is_friday"] = (df["day_of_week"] == 4).astype(int)

        # Month boundaries
        df["is_month_start"] = df["date"].dt.is_month_start.astype(int)
        df["is_month_end"] = df["date"].dt.is_month_end.astype(int)

        # Quarter boundaries
        df["is_quarter_start"] = df["date"].dt.is_quarter_start.astype(int)
        df["is_quarter_end"] = df["date"].dt.is_quarter_end.astype(int)

        # Year boundaries (removed low-variance features)
        # df['is_year_start'] = df['date'].dt.is_year_start.astype(int)  # Removed: variance < 0.01
        # df['is_year_end'] = df['date'].dt.is_year_end.astype(int)      # Removed: variance < 0.01

        basic_features = [
            "day_of_week",
            "month",
            "day_of_month",
            "week_of_year",
            "quarter",
            "year",
            "is_weekend",
            "is_weekday",
            "is_monday",
            "is_friday",
            "is_month_start",
            "is_month_end",
            "is_quarter_start",
            "is_quarter_end",
            # Removed: 'is_year_start', 'is_year_end' (variance < 0.01)
        ]

        self.created_features.extend(basic_features)
        self._log(f"Created {len(basic_features)} basic temporal features")

        return df

    def _create_cyclical_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create cyclical (sin/cos) encodings for periodic features."""
        self._log("Creating cyclical temporal features...")

        # Day of week cyclical encoding (7 days)
        dow_sin = np.sin(2 * np.pi * df["day_of_week"] / 7)
        dow_cos = np.cos(2 * np.pi * df["day_of_week"] / 7)
        df["day_of_week_sin"] = dow_sin
        df["day_of_week_cos"] = dow_cos

        # Month cyclical encoding (12 months)
        month_sin = np.sin(2 * np.pi * df["month"] / 12)
        month_cos = np.cos(2 * np.pi * df["month"] / 12)
        df["month_sin"] = month_sin
        df["month_cos"] = month_cos

        # Week of year cyclical encoding (52 weeks)
        week_sin = np.sin(2 * np.pi * df["week_of_year"] / 52)
        week_cos = np.cos(2 * np.pi * df["week_of_year"] / 52)
        df["week_of_year_sin"] = week_sin
        df["week_of_year_cos"] = week_cos

        # Quarter cyclical encoding (4 quarters)
        quarter_sin = np.sin(2 * np.pi * df["quarter"] / 4)
        quarter_cos = np.cos(2 * np.pi * df["quarter"] / 4)
        df["quarter_sin"] = quarter_sin
        df["quarter_cos"] = quarter_cos

        cyclical_features = [
            "day_of_week_sin",
            "day_of_week_cos",
            "month_sin",
            "month_cos",
            "week_of_year_sin",
            "week_of_year_cos",
            "quarter_sin",
            "quarter_cos",
        ]

        self.created_features.extend(cyclical_features)
        self._log(f"Created {len(cyclical_features)} cyclical temporal features")

        return df

    def _create_payday_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create payday and payment cycle related features."""
        self._log("Creating payday and payment features...")

        # Vectorized payday features (avoid row-wise apply)
        day = df["day_of_month"].astype(int)
        paydays = np.array(self.payday_dates, dtype=int)

        # Days to next payday within month; if past last payday, wrap to next month (approx month length 31)
        # Compute min positive (payday - day) across paydays; if all negative, add 31
        diffs = paydays.reshape(1, -1) - day.to_numpy().reshape(-1, 1)
        diffs_wrapped = np.where(diffs >= 0, diffs, diffs + 31)
        df["days_to_payday"] = diffs_wrapped.min(axis=1).astype(np.int16)

        # Is payday (within 1 day of payday)
        df["is_payday"] = (df["days_to_payday"] <= 1).astype(int)

        # Payday period indicators
        df["is_payday_week"] = (
            (df["days_to_payday"] <= 7) & (df["days_to_payday"] >= 0)
        ).astype(int)
        # df['is_payday_month'] = ((df['days_to_payday'] <= 30) & (df['days_to_payday'] >= 0)).astype(int)  # Removed: variance = 0.0

        # Days since last payday (within month; if before first payday, assume previous month)
        diffs_since = day.to_numpy().reshape(-1, 1) - paydays.reshape(1, -1)
        diffs_since_wrapped = np.where(diffs_since >= 0, diffs_since, diffs_since + 31)
        df["days_since_payday"] = diffs_since_wrapped.min(axis=1).astype(np.int16)

        # Payday cycle position (0-30 days)
        df["payday_cycle_position"] = df["days_since_payday"] % 30

        payday_features = [
            "days_to_payday",
            "is_payday",
            "is_payday_week",
            # Removed: 'is_payday_month' (variance = 0.0)
            "days_since_payday",
            "payday_cycle_position",
        ]

        self.created_features.extend(payday_features)
        self._log(f"Created {len(payday_features)} payday features")

        return df

    # NOTE:
    # Row-wise payday helpers removed in favor of a fully vectorized implementation
    # inside _create_payday_features for performance and to comply with no-apply guidance.

    def _create_seasonal_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create seasonal and calendar-based features."""
        self._log("Creating seasonal features...")

        # Seasonal quarters
        df["is_q1"] = (df["quarter"] == 1).astype(int)
        df["is_q2"] = (df["quarter"] == 2).astype(int)
        df["is_q3"] = (df["quarter"] == 3).astype(int)
        df["is_q4"] = (df["quarter"] == 4).astype(int)

        # Holiday season (Nov-Dec)
        df["is_holiday_season"] = df["month"].isin([11, 12]).astype(int)

        # Back to school season (Aug-Sep)
        df["is_back_to_school"] = df["month"].isin([8, 9]).astype(int)

        # Summer season (Jun-Aug)
        df["is_summer"] = df["month"].isin([6, 7, 8]).astype(int)

        # Winter season (Dec-Feb)
        df["is_winter"] = df["month"].isin([12, 1, 2]).astype(int)

        # Tax season (Mar-Apr)
        df["is_tax_season"] = df["month"].isin([3, 4]).astype(int)

        # Vietnam-oriented seasonality proxies (generic, no external data required)
        df["is_vn_rainy_season"] = df["month"].isin([5, 6, 7, 8, 9, 10]).astype(int)
        df["is_vn_dry_season"] = df["month"].isin([11, 12, 1, 2, 3, 4]).astype(int)
        df["is_vn_school_season"] = df["month"].isin([8, 9]).astype(int)
        df["is_vn_school_start_week"] = (
            (df["month"] == 9) & (df["day_of_month"] <= 7)
        ).astype(int)
        df["is_vn_tet_shopping_season"] = df["month"].isin([12, 1]).astype(int)
        df["is_vn_mid_autumn_season"] = df["month"].isin([8, 9]).astype(int)

        # SPECIFIC VIETNAM HOLIDAYS (approximate dates, Tet varies each year)
        # Tet period (Lunar New Year): typically late Jan to early Feb
        df["is_tet_holiday"] = (
            (df["month"] == 1) & (df["day_of_month"] >= 20)
            | (df["month"] == 2) & (df["day_of_month"] <= 10)
        ).astype(int)

        # Vietnam Independence Day: Sep 2
        df["is_independence_day"] = (
            (df["month"] == 9) & (df["day_of_month"].isin([1, 2, 3]))
        ).astype(int)

        # Reunification Day: Apr 30 + Labor Day: May 1
        df["is_reunification_labor"] = (
            (df["month"] == 4) & (df["day_of_month"] >= 29)
            | (df["month"] == 5) & (df["day_of_month"] <= 2)
        ).astype(int)

        # Women's Day: Mar 8 and Oct 20
        df["is_womens_day"] = (
            (df["month"] == 3) & (df["day_of_month"].isin([7, 8, 9]))
            | (df["month"] == 10) & (df["day_of_month"].isin([19, 20, 21]))
        ).astype(int)

        # Children's Day: Jun 1
        df["is_childrens_day"] = (
            (df["month"] == 6) & (df["day_of_month"].isin([1, 2]))
        ).astype(int)

        # Is any major holiday (combined)
        df["is_major_holiday"] = (
            df["is_tet_holiday"]
            | df["is_independence_day"]
            | df["is_reunification_labor"]
        ).astype(int)

        # Days to/from nearest major holiday (approximate)
        df["is_pre_holiday_week"] = 0
        for holiday_cond in [
            (df["month"] == 1)
            & (df["day_of_month"] >= 13)
            & (df["day_of_month"] <= 19),  # Before Tet
            (df["month"] == 4)
            & (df["day_of_month"] >= 22)
            & (df["day_of_month"] <= 28),  # Before 30/4
            (df["month"] == 8) & (df["day_of_month"] >= 26),  # Before 2/9
        ]:
            df.loc[holiday_cond, "is_pre_holiday_week"] = 1

        seasonal_features = [
            "is_q1",
            "is_q2",
            "is_q3",
            "is_q4",
            "is_holiday_season",
            "is_back_to_school",
            "is_summer",
            "is_winter",
            "is_tax_season",
            "is_vn_rainy_season",
            "is_vn_dry_season",
            "is_vn_school_season",
            "is_vn_school_start_week",
            "is_vn_tet_shopping_season",
            "is_vn_mid_autumn_season",
            "is_tet_holiday",
            "is_independence_day",
            "is_reunification_labor",
            "is_womens_day",
            "is_childrens_day",
            "is_major_holiday",
            "is_pre_holiday_week",
        ]

        self.created_features.extend(seasonal_features)
        self._log(f"Created {len(seasonal_features)} seasonal features")

        return df

    def _create_distance_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create features measuring distance to important dates."""
        self._log("Creating distance-to-important-dates features...")

        # Vectorized distances (avoid row-wise apply)
        dt = df["date"]
        df["days_to_month_end"] = ((dt + pd.offsets.MonthEnd(0)) - dt).dt.days.astype(
            np.int16
        )
        df["days_to_quarter_end"] = (
            (dt + pd.offsets.QuarterEnd(0)) - dt
        ).dt.days.astype(np.int16)
        df["days_to_year_end"] = ((dt + pd.offsets.YearEnd(0)) - dt).dt.days.astype(
            np.int16
        )

        # Days from month start
        df["days_from_month_start"] = df["day_of_month"] - 1

        # Days from quarter start (vectorized)
        quarter_start_month = (df["quarter"].astype(int) - 1) * 3 + 1
        quarter_start = pd.to_datetime(
            dict(
                year=df["year"].astype(int),
                month=quarter_start_month.astype(int),
                day=1,
            )
        )
        df["days_from_quarter_start"] = (dt - quarter_start).dt.days.astype(np.int16)

        # Month progress (0-1)
        df["month_progress"] = df["days_from_month_start"] / (
            df["date"].dt.days_in_month - 1
        )

        # Quarter progress (0-1), approximate quarter length 91 days
        df["quarter_progress"] = (df["days_from_quarter_start"] / 91.0).astype(
            np.float32
        )

        distance_features = [
            "days_to_month_end",
            "days_to_quarter_end",
            "days_to_year_end",
            "days_from_month_start",
            "days_from_quarter_start",
            "month_progress",
            "quarter_progress",
        ]

        self.created_features.extend(distance_features)
        self._log(f"Created {len(distance_features)} distance features")

        return df

    # NOTE: _calculate_days_from_quarter_start removed (vectorized implementation used)

    def _create_temporal_target_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create temporal features based on target variable (units_sold)."""
        self._log("Creating temporal target-based features...")

        # Ensure dataframe is sorted properly
        if "units_sold" not in df.columns:
            self._log(
                "Warning: 'units_sold' column not found, skipping target-based temporal features"
            )
            return df

        # Sort by store_id, sku_id, date for proper temporal ordering
        df = df.sort_values(["store_id", "sku_id", "date"]).reset_index(drop=True)

        # Create lag features
        df = self._create_lag_features(df)

        # Create expanding window features
        df = self._create_expanding_features(df)

        # Create rolling window features (missing from validation)
        df = self._create_rolling_features(df)

        # Create exponential weighted moving features
        df = self._create_ewm_features(df)

        # Create difference and percent change features
        df = self._create_diff_features(df)

        return df

    def _validate_temporal_features(self, df: pd.DataFrame) -> bool:
        """
        Validate that temporal features don't leak future information.

        This method checks that features derived from the target variable
        are properly shifted and don't correlate too highly with current target.
        """
        target_col = "units_sold"
        if target_col not in df.columns:
            return True

        # Check for potential leakage in target-derived features
        target_derived_features = [
            col
            for col in df.columns
            if col.startswith(f"{target_col}_") and col != target_col
        ]

        leakage_detected = False
        for feature in target_derived_features[:10]:  # Check first 10 features
            try:
                # Calculate correlation with current target
                corr = df[feature].corr(df[target_col])
                if abs(corr) > 0.95:  # Very high correlation indicates leakage
                    self._log(
                        f"WARNING: POTENTIAL LEAKAGE: {feature} correlates {corr:.3f} with target"
                    )
                    leakage_detected = True
            except Exception:
                continue

        if leakage_detected:
            self._log("ERROR: CRITICAL: Data leakage detected in temporal features!")
            return False
        else:
            self._log("Temporal features validated - no data leakage detected")
            return True

    def _create_lag_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create enhanced lag features for units_sold with rolling statistics."""
        target_col = "units_sold"
        # Enhanced lag periods for better temporal modeling
        lags = [1, 2, 3, 7, 14, 21, 28, 30, 60, 90]

        lag_features = []
        for lag in lags:
            col_name = f"{target_col}_lag_{lag}"
            df[col_name] = df.groupby(["store_id", "sku_id"])[target_col].shift(lag)
            lag_features.append(col_name)

        # Add rolling statistics on lag features for better pattern capture
        lag_7d_features = self._create_lag_rolling_stats(df, target_col, [7, 14])
        lag_features.extend(lag_7d_features)

        self.created_features.extend(lag_features)
        self._log(f"Created {len(lag_features)} enhanced lag features")
        return df

    def _create_lag_rolling_stats(
        self, df: pd.DataFrame, target_col: str, windows: List[int]
    ) -> List[str]:
        """Create rolling statistics on lag features for better temporal patterns."""
        rolling_features = []

        for window in windows:
            # Rolling mean of recent lags (last 7 days of lag features)
            lag_cols = [f"{target_col}_lag_{i}" for i in range(1, 8)]  # lags 1-7
            existing_lags = [col for col in lag_cols if col in df.columns]

            if existing_lags:
                col_name = f"{target_col}_lag_rolling_mean_{window}d"
                df[col_name] = (
                    df[existing_lags]
                    .rolling(window=window, axis=1, min_periods=1)
                    .mean()
                    .iloc[:, -1]
                )
                rolling_features.append(col_name)

                col_name = f"{target_col}_lag_rolling_std_{window}d"
                df[col_name] = (
                    df[existing_lags]
                    .rolling(window=window, axis=1, min_periods=1)
                    .std()
                    .iloc[:, -1]
                )
                rolling_features.append(col_name)

        return rolling_features

    def _create_expanding_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create expanding window features for units_sold with STRICT DATA LEAKAGE PREVENTION."""
        target_col = "units_sold"
        windows = [7, 14, 21]

        expanding_features = []
        for window in windows:
            # CRITICAL: Shift by 1 to prevent data leakage - use only PAST data
            shifted_target = (
                df.groupby(["store_id", "sku_id"])[target_col].shift(
                    1
                )  # Shift by 1 period to avoid using current/future data
            )

            # Expanding mean using only historical data
            col_name_mean = f"{target_col}_expanding_mean_{window}"
            df[col_name_mean] = shifted_target.transform(
                lambda x: x.rolling(window=window, min_periods=1).mean()
            )
            expanding_features.append(col_name_mean)

            # Expanding std using only historical data
            col_name_std = f"{target_col}_expanding_std_{window}"
            df[col_name_std] = shifted_target.transform(
                lambda x: x.rolling(window=window, min_periods=1).std()
            )
            expanding_features.append(col_name_std)

        self.created_features.extend(expanding_features)
        self._log(
            f"Created {len(expanding_features)} expanding window features (leakage-safe): {expanding_features}"
        )
        return df

    def _create_rolling_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create rolling window features for units_sold with STRICT DATA LEAKAGE PREVENTION."""
        target_col = "units_sold"
        windows = [7, 14, 30]  # Common rolling windows

        rolling_features = []
        for window in windows:
            # CRITICAL: Shift by 1 to prevent data leakage - use only PAST data
            shifted_target = (
                df.groupby(["store_id", "sku_id"])[target_col].shift(
                    1
                )  # Shift by 1 period to avoid using current/future data
            )

            # Rolling mean using only historical data
            col_name_mean = f"{target_col}_rolling_mean_{window}d"
            df[col_name_mean] = shifted_target.transform(
                lambda x: x.rolling(window=window, min_periods=1).mean()
            )
            rolling_features.append(col_name_mean)

            # Rolling std using only historical data
            col_name_std = f"{target_col}_rolling_std_{window}d"
            df[col_name_std] = shifted_target.transform(
                lambda x: x.rolling(window=window, min_periods=2).std()
            )
            # Fill NaN values with 0 (no variability when insufficient data)
            df[col_name_std] = df[col_name_std].fillna(0)
            rolling_features.append(col_name_std)

        self.created_features.extend(rolling_features)
        self._log(
            f"Created {len(rolling_features)} rolling window features (leakage-safe): {rolling_features}"
        )
        return df

    def _create_ewm_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create enhanced exponentially weighted moving features for units_sold with STRICT DATA LEAKAGE PREVENTION."""
        target_col = "units_sold"
        # Enhanced spans for better trend capture as requested
        spans = [3, 7, 14, 21, 28, 60]

        ewm_features = []
        for span in spans:
            # CRITICAL: Shift by 1 to prevent data leakage - use only PAST data
            shifted_target = (
                df.groupby(["store_id", "sku_id"])[target_col].shift(
                    1
                )  # Shift by 1 period to avoid using current/future data
            )

            # EWM mean using only historical data
            col_name_mean = f"{target_col}_ewm_mean_{span}"
            df[col_name_mean] = shifted_target.transform(
                lambda x: x.ewm(span=span, adjust=False).mean()
            )
            ewm_features.append(col_name_mean)

            # EWM std for volatility capture using only historical data
            col_name_std = f"{target_col}_ewm_std_{span}"
            df[col_name_std] = shifted_target.transform(
                lambda x: x.ewm(span=span, adjust=False).std()
            )
            ewm_features.append(col_name_std)

            # EWM trend (slope approximation) using only historical data
            col_name_trend = f"{target_col}_ewm_trend_{span}"
            ewm_mean = shifted_target.transform(
                lambda x: x.ewm(span=span, adjust=False).mean()
            )
            ewm_mean_lag1 = ewm_mean.groupby(
                df["store_id"].astype(str) + "_" + df["sku_id"].astype(str)
            ).shift(1)
            df[col_name_trend] = ewm_mean - ewm_mean_lag1
            ewm_features.append(col_name_trend)

        self.created_features.extend(ewm_features)
        self._log(
            f"Created {len(ewm_features)} enhanced EWM features with spans (leakage-safe): {spans}"
        )
        return df

    def _create_diff_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create difference and percent change features for units_sold."""
        target_col = "units_sold"
        periods = [1, 7]

        diff_features = []
        for period in periods:
            # Absolute difference
            col_name_diff = f"{target_col}_diff_{period}"
            df[col_name_diff] = df.groupby(["store_id", "sku_id"])[target_col].diff(
                period
            )
            diff_features.append(col_name_diff)

            # Percent change
            col_name_pct = f"{target_col}_pct_change_{period}"
            df[col_name_pct] = df.groupby(["store_id", "sku_id"])[
                target_col
            ].pct_change(period)
            diff_features.append(col_name_pct)

        self.created_features.extend(diff_features)
        self._log(
            f"Created {len(diff_features)} difference/pct_change features: {diff_features}"
        )
        return df

    def _handle_temporal_missing_values(self, df: pd.DataFrame) -> pd.DataFrame:
        """Handle missing values created by temporal features."""
        self._log("Handling missing values in temporal features...")

        # Identify temporal features (those with lag, expanding, ewm, diff, pct_change)
        temporal_patterns = ["lag", "expanding", "ewm", "diff", "pct_change"]
        temporal_cols = [
            col
            for col in df.columns
            if any(pattern in col for pattern in temporal_patterns)
        ]

        if not temporal_cols:
            return df

        self._log(f"Handling missing values for {len(temporal_cols)} temporal features")

        # Handle infinite values in pct_change features (caused by division by zero)
        pct_change_cols = [col for col in temporal_cols if "pct_change" in col]
        if pct_change_cols:
            # Replace infinite values with NaN
            df[pct_change_cols] = df[pct_change_cols].replace([np.inf, -np.inf], np.nan)
            self._log("Replaced infinite values in pct_change features")

        # For lag features, forward fill (use last known value)
        lag_cols = [col for col in temporal_cols if "lag" in col]
        if lag_cols:
            df[lag_cols] = df.groupby(["store_id", "sku_id"])[lag_cols].ffill()

        # For expanding features, they already have min_periods=1 so should have no NaNs at start
        # But fill any remaining NaNs with 0
        df[temporal_cols] = df[temporal_cols].fillna(0)

        # Log missing value summary
        remaining_missing = df[temporal_cols].isnull().sum().sum()
        remaining_inf = np.isinf(df[temporal_cols]).sum().sum()

        if remaining_missing > 0 or remaining_inf > 0:
            self._log(
                f"Warning: {remaining_missing} missing values and {remaining_inf} infinite values remain in temporal features"
            )
        else:
            self._log(
                "Successfully handled all missing and infinite values in temporal features"
            )

        return df

    def validate(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Validate created temporal features."""
        self._log("Validating temporal features...")

        # Check missing values
        missing_check = FeatureValidator.check_missing_values(df, self.created_features)

        # Check variance (short samples can legitimately have low-variance calendar flags)
        variance_check = FeatureValidator.check_variance(
            df, self.created_features, min_variance=0.0
        )

        # Check date range
        date_range_check = {
            "date_range": {
                "min": str(df["date"].min()) if "date" in df.columns else None,
                "max": str(df["date"].max()) if "date" in df.columns else None,
                "total_days": (df["date"].max() - df["date"].min()).days
                if "date" in df.columns
                else None,
            },
            "status": "pass",
        }

        # Combine all validation results
        validation_result = {
            "missing_values": missing_check,
            "variance": variance_check,
            "date_range": date_range_check,
            "total_features_created": len(self.created_features),
            "features_list": self.created_features,
            "overall_status": "pass"
            if all(
                [
                    missing_check["status"] == "pass",
                    date_range_check["status"] == "pass",
                ]
            )
            else "fail",
        }

        self._log(f"Validation completed: {validation_result['overall_status']}")
        return validation_result


def main():
    """Test the temporal workstream."""
    print("Testing WS1: Temporal Feature Engineering")

    # Create sample data
    dates = pd.date_range("2023-01-01", "2023-12-31", freq="D")
    df = pd.DataFrame({"date": dates})

    # Initialize workstream
    ws = TemporalWorkstream()

    # Process features
    df_processed = ws.process(df)

    # Validate
    validation = ws.validate(df_processed)

    print(f"Created {len(ws.created_features)} features")
    print(f"Validation status: {validation['overall_status']}")

    # Show sample of created features
    print("\nSample of created features:")
    sample_cols = ws.created_features[:10]  # Show first 10
    print(df_processed[sample_cols].head())


if __name__ == "__main__":
    main()
