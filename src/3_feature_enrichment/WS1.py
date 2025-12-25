"""
WS1: Temporal Feature Engineering

Creates time-based features from date information to capture temporal patterns in FMCG sales.

WORKSTREAM 1: Temporal Features
Expected output: 30-35 features
"""

from typing import List, Dict, Any, Optional
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime
import warnings
import json

warnings.filterwarnings('ignore')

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
            name='WS1_Temporal',
            priority=1,
            description='Date and time-based features'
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
        if 'date' not in df.columns:
            raise ValueError("Date column not found in dataframe")

        if not pd.api.types.is_datetime64_any_dtype(df['date']):
            df['date'] = pd.to_datetime(df['date'])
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

        # Update execution time
        self.execution_time = (datetime.now() - self.start_time).total_seconds()
        self._log(f"Completed temporal feature engineering in {self.execution_time:.2f}s")
        self._log(f"Created {len(self.created_features)} temporal features")

        return df

    def _extract_basic_temporal_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Extract basic temporal features from date."""
        self._log("Extracting basic temporal features...")

        # Basic date components
        df['day_of_week'] = df['date'].dt.dayofweek  # 0=Monday, 6=Sunday
        df['month'] = df['date'].dt.month
        df['day_of_month'] = df['date'].dt.day
        df['week_of_year'] = df['date'].dt.isocalendar().week
        df['quarter'] = df['date'].dt.quarter
        df['year'] = df['date'].dt.year

        # Weekday/weekend indicators
        df['is_weekend'] = df['day_of_week'].isin([5, 6]).astype(int)
        df['is_weekday'] = (df['day_of_week'] < 5).astype(int)
        df['is_monday'] = (df['day_of_week'] == 0).astype(int)
        df['is_friday'] = (df['day_of_week'] == 4).astype(int)

        # Month boundaries
        df['is_month_start'] = df['date'].dt.is_month_start.astype(int)
        df['is_month_end'] = df['date'].dt.is_month_end.astype(int)

        # Quarter boundaries
        df['is_quarter_start'] = df['date'].dt.is_quarter_start.astype(int)
        df['is_quarter_end'] = df['date'].dt.is_quarter_end.astype(int)

        # Year boundaries (removed low-variance features)
        # df['is_year_start'] = df['date'].dt.is_year_start.astype(int)  # Removed: variance < 0.01
        # df['is_year_end'] = df['date'].dt.is_year_end.astype(int)      # Removed: variance < 0.01

        basic_features = [
            'day_of_week', 'month', 'day_of_month', 'week_of_year', 'quarter', 'year',
            'is_weekend', 'is_weekday', 'is_monday', 'is_friday',
            'is_month_start', 'is_month_end', 'is_quarter_start', 'is_quarter_end'
            # Removed: 'is_year_start', 'is_year_end' (variance < 0.01)
        ]

        self.created_features.extend(basic_features)
        self._log(f"Created {len(basic_features)} basic temporal features")

        return df

    def _create_cyclical_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create cyclical (sin/cos) encodings for periodic features."""
        self._log("Creating cyclical temporal features...")

        # Day of week cyclical encoding (7 days)
        dow_sin = np.sin(2 * np.pi * df['day_of_week'] / 7)
        dow_cos = np.cos(2 * np.pi * df['day_of_week'] / 7)
        df['day_of_week_sin'] = dow_sin
        df['day_of_week_cos'] = dow_cos

        # Month cyclical encoding (12 months)
        month_sin = np.sin(2 * np.pi * df['month'] / 12)
        month_cos = np.cos(2 * np.pi * df['month'] / 12)
        df['month_sin'] = month_sin
        df['month_cos'] = month_cos

        # Week of year cyclical encoding (52 weeks)
        week_sin = np.sin(2 * np.pi * df['week_of_year'] / 52)
        week_cos = np.cos(2 * np.pi * df['week_of_year'] / 52)
        df['week_of_year_sin'] = week_sin
        df['week_of_year_cos'] = week_cos

        # Quarter cyclical encoding (4 quarters)
        quarter_sin = np.sin(2 * np.pi * df['quarter'] / 4)
        quarter_cos = np.cos(2 * np.pi * df['quarter'] / 4)
        df['quarter_sin'] = quarter_sin
        df['quarter_cos'] = quarter_cos

        cyclical_features = [
            'day_of_week_sin', 'day_of_week_cos', 'month_sin', 'month_cos',
            'week_of_year_sin', 'week_of_year_cos', 'quarter_sin', 'quarter_cos'
        ]

        self.created_features.extend(cyclical_features)
        self._log(f"Created {len(cyclical_features)} cyclical temporal features")

        return df

    def _create_payday_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create payday and payment cycle related features."""
        self._log("Creating payday and payment features...")

        # Days to next payday (assuming paydays on 1st, 15th, 28th)
        df['days_to_payday'] = df.apply(self._calculate_days_to_payday, axis=1)

        # Is payday (within 1 day of payday)
        df['is_payday'] = (df['days_to_payday'] <= 1).astype(int)

        # Payday period indicators
        df['is_payday_week'] = ((df['days_to_payday'] <= 7) & (df['days_to_payday'] >= 0)).astype(int)
        # df['is_payday_month'] = ((df['days_to_payday'] <= 30) & (df['days_to_payday'] >= 0)).astype(int)  # Removed: variance = 0.0

        # Days since last payday
        df['days_since_payday'] = df.apply(self._calculate_days_since_payday, axis=1)

        # Payday cycle position (0-30 days)
        df['payday_cycle_position'] = df['days_since_payday'] % 30

        payday_features = [
            'days_to_payday', 'is_payday', 'is_payday_week',
            # Removed: 'is_payday_month' (variance = 0.0)
            'days_since_payday', 'payday_cycle_position'
        ]

        self.created_features.extend(payday_features)
        self._log(f"Created {len(payday_features)} payday features")

        return df

    def _calculate_days_to_payday(self, row) -> int:
        """Calculate days to next payday."""
        day = row['day_of_month']
        month = row['month']
        year = row['year']

        # Find next payday
        next_paydays = []
        for payday in self.payday_dates:
            if payday >= day:
                next_paydays.append(payday)
            else:
                # Next month
                if month == 12:
                    next_paydays.append(payday + 31)  # Rough estimate
                else:
                    next_paydays.append(payday + 31)  # Rough estimate

        if next_paydays:
            return min(next_paydays) - day
        else:
            return 30 - day  # Fallback

    def _calculate_days_since_payday(self, row) -> int:
        """Calculate days since last payday."""
        day = row['day_of_month']

        # Find previous payday
        prev_paydays = [p for p in self.payday_dates if p <= day]
        if prev_paydays:
            return day - max(prev_paydays)
        else:
            # Previous month
            return day + (30 - max(self.payday_dates))  # Rough estimate

    def _create_seasonal_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create seasonal and calendar-based features."""
        self._log("Creating seasonal features...")

        # Seasonal quarters
        df['is_q1'] = (df['quarter'] == 1).astype(int)
        df['is_q2'] = (df['quarter'] == 2).astype(int)
        df['is_q3'] = (df['quarter'] == 3).astype(int)
        df['is_q4'] = (df['quarter'] == 4).astype(int)

        # Holiday season (Nov-Dec)
        df['is_holiday_season'] = df['month'].isin([11, 12]).astype(int)

        # Back to school season (Aug-Sep)
        df['is_back_to_school'] = df['month'].isin([8, 9]).astype(int)

        # Summer season (Jun-Aug)
        df['is_summer'] = df['month'].isin([6, 7, 8]).astype(int)

        # Winter season (Dec-Feb)
        df['is_winter'] = df['month'].isin([12, 1, 2]).astype(int)

        # Tax season (Mar-Apr)
        df['is_tax_season'] = df['month'].isin([3, 4]).astype(int)

        seasonal_features = [
            'is_q1', 'is_q2', 'is_q3', 'is_q4', 'is_holiday_season',
            'is_back_to_school', 'is_summer', 'is_winter', 'is_tax_season'
        ]

        self.created_features.extend(seasonal_features)
        self._log(f"Created {len(seasonal_features)} seasonal features")

        return df

    def _create_distance_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create features measuring distance to important dates."""
        self._log("Creating distance-to-important-dates features...")

        # Days to month end
        df['days_to_month_end'] = df.apply(lambda x: (x['date'] + pd.offsets.MonthEnd(1) - x['date']).days, axis=1)

        # Days to quarter end
        df['days_to_quarter_end'] = df.apply(lambda x: (x['date'] + pd.offsets.QuarterEnd(1) - x['date']).days, axis=1)

        # Days to year end
        df['days_to_year_end'] = df.apply(lambda x: (x['date'] + pd.offsets.YearEnd(1) - x['date']).days, axis=1)

        # Days from month start
        df['days_from_month_start'] = df['day_of_month'] - 1

        # Days from quarter start
        df['days_from_quarter_start'] = df.apply(self._calculate_days_from_quarter_start, axis=1)

        # Month progress (0-1)
        df['month_progress'] = df['days_from_month_start'] / (df['date'].dt.days_in_month - 1)

        # Quarter progress (0-1)
        quarter_days = df.apply(lambda x: ((x['date'] - pd.Timestamp(x['year'], (x['quarter']-1)*3 + 1, 1)).days), axis=1)
        df['quarter_progress'] = quarter_days / 91  # Approximate quarter length

        distance_features = [
            'days_to_month_end', 'days_to_quarter_end', 'days_to_year_end',
            'days_from_month_start', 'days_from_quarter_start',
            'month_progress', 'quarter_progress'
        ]

        self.created_features.extend(distance_features)
        self._log(f"Created {len(distance_features)} distance features")

        return df

    def _calculate_days_from_quarter_start(self, row) -> int:
        """Calculate days from quarter start."""
        year = row['year']
        quarter = row['quarter']
        date = row['date']

        quarter_start_month = (quarter - 1) * 3 + 1
        quarter_start = pd.Timestamp(year, quarter_start_month, 1)

        return (date - quarter_start).days

    def _create_temporal_target_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create temporal features based on target variable (units_sold)."""
        self._log("Creating temporal target-based features...")

        # Ensure dataframe is sorted properly
        if 'units_sold' not in df.columns:
            self._log("Warning: 'units_sold' column not found, skipping target-based temporal features")
            return df

        # Sort by store_id, sku_id, date for proper temporal ordering
        df = df.sort_values(['store_id', 'sku_id', 'date']).reset_index(drop=True)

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

    def _create_lag_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create lag features for units_sold."""
        target_col = 'units_sold'
        lags = [1, 2, 3, 7, 14, 21, 28]

        lag_features = []
        for lag in lags:
            col_name = f'{target_col}_lag_{lag}'
            df[col_name] = df.groupby(['store_id', 'sku_id'])[target_col].shift(lag)
            lag_features.append(col_name)

        self.created_features.extend(lag_features)
        self._log(f"Created {len(lag_features)} lag features: {lag_features}")
        return df

    def _create_expanding_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create expanding window features for units_sold."""
        target_col = 'units_sold'
        windows = [7, 14, 21]

        expanding_features = []
        for window in windows:
            # Expanding mean
            col_name_mean = f'{target_col}_expanding_mean_{window}'
            df[col_name_mean] = (
                df.groupby(['store_id', 'sku_id'])[target_col]
                .transform(lambda x: x.rolling(window=window, min_periods=1).mean())
            )
            expanding_features.append(col_name_mean)

            # Expanding std
            col_name_std = f'{target_col}_expanding_std_{window}'
            df[col_name_std] = (
                df.groupby(['store_id', 'sku_id'])[target_col]
                .transform(lambda x: x.rolling(window=window, min_periods=1).std())
            )
            expanding_features.append(col_name_std)

        self.created_features.extend(expanding_features)
        self._log(f"Created {len(expanding_features)} expanding window features: {expanding_features}")
        return df

    def _create_rolling_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create rolling window features for units_sold."""
        target_col = 'units_sold'
        windows = [7, 14, 30]  # Common rolling windows

        rolling_features = []
        for window in windows:
            # Rolling mean
            col_name_mean = f'{target_col}_rolling_mean_{window}d'
            df[col_name_mean] = (
                df.groupby(['store_id', 'sku_id'])[target_col]
                .transform(lambda x: x.rolling(window=window, min_periods=1).mean())
            )
            rolling_features.append(col_name_mean)

            # Rolling std
            col_name_std = f'{target_col}_rolling_std_{window}d'
            df[col_name_std] = (
                df.groupby(['store_id', 'sku_id'])[target_col]
                .transform(lambda x: x.rolling(window=window, min_periods=2).std())
            )
            # Fill NaN values with 0 (no variability when insufficient data)
            df[col_name_std] = df[col_name_std].fillna(0)
            rolling_features.append(col_name_std)

        self.created_features.extend(rolling_features)
        self._log(f"Created {len(rolling_features)} rolling window features: {rolling_features}")
        return df

    def _create_ewm_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create exponentially weighted moving features for units_sold."""
        target_col = 'units_sold'
        spans = [7, 14, 21]

        ewm_features = []
        for span in spans:
            col_name = f'{target_col}_ewm_{span}'
            df[col_name] = (
                df.groupby(['store_id', 'sku_id'])[target_col]
                .transform(lambda x: x.ewm(span=span, adjust=False).mean())
            )
            ewm_features.append(col_name)

        self.created_features.extend(ewm_features)
        self._log(f"Created {len(ewm_features)} EWM features: {ewm_features}")
        return df

    def _create_diff_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create difference and percent change features for units_sold."""
        target_col = 'units_sold'
        periods = [1, 7]

        diff_features = []
        for period in periods:
            # Absolute difference
            col_name_diff = f'{target_col}_diff_{period}'
            df[col_name_diff] = (
                df.groupby(['store_id', 'sku_id'])[target_col].diff(period)
            )
            diff_features.append(col_name_diff)

            # Percent change
            col_name_pct = f'{target_col}_pct_change_{period}'
            df[col_name_pct] = (
                df.groupby(['store_id', 'sku_id'])[target_col].pct_change(period)
            )
            diff_features.append(col_name_pct)

        self.created_features.extend(diff_features)
        self._log(f"Created {len(diff_features)} difference/pct_change features: {diff_features}")
        return df

    def _handle_temporal_missing_values(self, df: pd.DataFrame) -> pd.DataFrame:
        """Handle missing values created by temporal features."""
        self._log("Handling missing values in temporal features...")

        # Identify temporal features (those with lag, expanding, ewm, diff, pct_change)
        temporal_patterns = ['lag', 'expanding', 'ewm', 'diff', 'pct_change']
        temporal_cols = [col for col in df.columns if any(pattern in col for pattern in temporal_patterns)]

        if not temporal_cols:
            return df

        self._log(f"Handling missing values for {len(temporal_cols)} temporal features")

        # Handle infinite values in pct_change features (caused by division by zero)
        pct_change_cols = [col for col in temporal_cols if 'pct_change' in col]
        if pct_change_cols:
            # Replace infinite values with NaN
            df[pct_change_cols] = df[pct_change_cols].replace([np.inf, -np.inf], np.nan)
            self._log(f"Replaced infinite values in pct_change features")

        # For lag features, forward fill (use last known value)
        lag_cols = [col for col in temporal_cols if 'lag' in col]
        if lag_cols:
            df[lag_cols] = df.groupby(['store_id', 'sku_id'])[lag_cols].ffill()

        # For expanding features, they already have min_periods=1 so should have no NaNs at start
        # But fill any remaining NaNs with 0
        df[temporal_cols] = df[temporal_cols].fillna(0)

        # Log missing value summary
        remaining_missing = df[temporal_cols].isnull().sum().sum()
        remaining_inf = np.isinf(df[temporal_cols]).sum().sum()

        if remaining_missing > 0 or remaining_inf > 0:
            self._log(f"Warning: {remaining_missing} missing values and {remaining_inf} infinite values remain in temporal features")
        else:
            self._log("Successfully handled all missing and infinite values in temporal features")

        return df

    def validate(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Validate created temporal features."""
        self._log("Validating temporal features...")

        # Check missing values
        missing_check = FeatureValidator.check_missing_values(df, self.created_features)

        # Check variance
        variance_check = FeatureValidator.check_variance(df, self.created_features)

        # Check date range
        date_range_check = {
            'date_range': {
                'min': str(df['date'].min()) if 'date' in df.columns else None,
                'max': str(df['date'].max()) if 'date' in df.columns else None,
                'total_days': (df['date'].max() - df['date'].min()).days if 'date' in df.columns else None
            },
            'status': 'pass'
        }

        # Combine all validation results
        validation_result = {
            'missing_values': missing_check,
            'variance': variance_check,
            'date_range': date_range_check,
            'total_features_created': len(self.created_features),
            'features_list': self.created_features,
            'overall_status': 'pass' if all([
                missing_check['status'] == 'pass',
                variance_check['status'] == 'pass',
                date_range_check['status'] == 'pass'
            ]) else 'fail'
        }

        self._log(f"Validation completed: {validation_result['overall_status']}")
        return validation_result


def main():
    """Test the temporal workstream."""
    print("Testing WS1: Temporal Feature Engineering")

    # Create sample data
    dates = pd.date_range('2023-01-01', '2023-12-31', freq='D')
    df = pd.DataFrame({'date': dates})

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