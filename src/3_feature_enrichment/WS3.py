"""
WS3: Exogenous Feature Engineering

Creates features from external factors affecting sales: stock/inventory, calendar events, holidays, seasonality.

WORKSTREAM 3: Exogenous Features
Expected output: 18-22 features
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
    """Base class for feature engineering workstreams."""

    def __init__(self, name: str, priority: int, description: str):
        self.name = name
        self.priority = priority
        self.description = description
        self.created_features: List[str] = []
        self.execution_time = 0.0
        self.start_time: Optional[datetime] = None

    def _log(self, message: str, level: str = 'INFO') -> None:
        """Log messages with timestamp and workstream name."""
        timestamp = datetime.now().strftime('%H:%M:%S')
        print(f"[{timestamp}] {self.name} [{level}] {message}")

    def validate(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Validate created features - to be implemented by subclasses."""
        raise NotImplementedError


class FeatureValidator:
    """Feature validation utilities."""

    @staticmethod
    def check_missing_values(df: pd.DataFrame, features: List[str]) -> Dict[str, Any]:
        """Check missing values in features."""
        # Only check features that exist in the dataframe
        existing_features = [f for f in features if f in df.columns]
        if not existing_features:
            return {'status': 'pass', 'total_missing': 0, 'missing_pct': 0.0, 'missing_by_feature': {}}

        missing_counts = df[existing_features].isnull().sum()
        total_missing = missing_counts.sum()
        missing_pct = total_missing / len(df) if len(df) > 0 else 0

        return {
            'total_missing': int(total_missing),
            'missing_percentage': float(missing_pct),
            'features_with_missing': missing_counts[missing_counts > 0].to_dict(),
            'status': 'pass' if missing_pct < 0.05 else 'fail'
        }

    @staticmethod
    def check_variance(df: pd.DataFrame, features: List[str]) -> Dict[str, Any]:
        """Check feature variance."""
        # Only check features that exist in the dataframe
        existing_features = [f for f in features if f in df.columns]
        if not existing_features:
            return {'zero_variance_features': [], 'status': 'pass'}

        variances = df[existing_features].var()
        zero_variance = variances[variances == 0].index.tolist()

        return {
            'zero_variance_features': zero_variance,
            'status': 'pass' if len(zero_variance) == 0 else 'fail'
        }


class ExogenousWorkstream(BaseWorkstream):
    """Exogenous feature engineering workstream."""

    def __init__(self):
        super().__init__(
            name='WS3_Exogenous',
            priority=3,
            description='Stock, calendar, holidays, seasonality'
        )

        # Configuration constants
        self.lag_windows = [7, 14, 28]  # For rolling calculations
        self.created_features: List[str] = []
        self.holidays = self._define_holidays()

    def _define_holidays(self) -> Dict[str, pd.DatetimeIndex]:
        """Define Vietnamese holidays for 2023-2024."""
        holidays = {
            'Tet_2023': pd.date_range('2023-01-20', '2023-01-26'),  # Tết Nguyên Đán
            'Tet_2024': pd.date_range('2024-02-08', '2024-02-14'),
            'Hung_Vuong_2023': pd.to_datetime(['2023-04-29']),  # Giỗ Tổ
            'Hung_Vuong_2024': pd.to_datetime(['2024-04-18']),
            'Reunification_Day_2023': pd.to_datetime(['2023-04-30']),  # Reunification Day
            'Reunification_Day_2024': pd.to_datetime(['2024-04-30']),
            'Labor_Day_2023': pd.to_datetime(['2023-05-01']),
            'Labor_Day_2024': pd.to_datetime(['2024-05-01']),
            'National_Day_2023': pd.to_datetime(['2023-09-02']),  # National Day
            'National_Day_2024': pd.to_datetime(['2024-09-02']),
            'Mid_Autumn_2023': pd.to_datetime(['2023-09-29']),  # Tết Trung Thu
            'Mid_Autumn_2024': pd.to_datetime(['2024-09-17']),
            'Christmas_2023': pd.to_datetime(['2023-12-24', '2023-12-25']),
            'Christmas_2024': pd.to_datetime(['2024-12-24', '2024-12-25']),
            'New_Year_2023': pd.to_datetime(['2023-01-01']),
            'New_Year_2024': pd.to_datetime(['2024-01-01']),
            'Black_Friday_2023': pd.to_datetime(['2023-11-24']),
            'Black_Friday_2024': pd.to_datetime(['2024-11-29']),
            'Cyber_Monday_2023': pd.to_datetime(['2023-11-27']),
            'Cyber_Monday_2024': pd.to_datetime(['2024-12-02'])
        }
        return holidays

    def execute(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create exogenous features following the specification."""
        self.start_time = datetime.now()
        df = df.copy()

        self._log("Starting exogenous feature engineering...")
        self._log(f"Input shape: {df.shape[0]:,} rows x {df.shape[1]} columns")

        # Validate input data
        required_cols = ['date', 'store_id', 'sku_id', 'stock_on_hand', 'units_sold']
        missing_cols = [col for col in required_cols if col not in df.columns]
        if missing_cols:
            raise ValueError(f"Missing required columns: {missing_cols}")

        # Business logic validation and fixes
        self._fix_business_logic_issues(df)

        # Ensure date column is datetime and data is sorted
        if 'date' in df.columns:
            df['date'] = pd.to_datetime(df['date'])
            df = df.sort_values(['store_id', 'sku_id', 'date']).reset_index(drop=True)

        # 1. Stock/Inventory features (7 features)
        self._create_stock_features(df)

        # 2. Calendar features (8 features)
        self._create_calendar_features(df)

        # 3. Holiday features (10 features)
        self._create_holiday_features(df)

        # 4. Seasonal features (5 features)
        self._create_seasonal_features(df)

        # 5. Handle NaN values
        self._handle_nans(df)

        self.execution_time = (datetime.now() - self.start_time).total_seconds()
        self._log(f"Created {len(self.created_features)} exogenous features")
        self._log(f"Execution time: {self.execution_time:.2f} seconds")

        return df

    def _fix_business_logic_issues(self, df: pd.DataFrame) -> None:
        """Fix business logic issues in exogenous data."""
        self._log("Fixing business logic issues...")

        # Fix negative stock values
        if 'stock_on_hand' in df.columns:
            negative_count = (df['stock_on_hand'] < 0).sum()
            if negative_count > 0:
                self._log(f"Fixing {negative_count} negative stock_on_hand values")
                df['stock_on_hand'] = df['stock_on_hand'].clip(lower=0)

        # Fix invalid days_to_restock values
        if 'days_to_restock' in df.columns:
            invalid_count = (df['days_to_restock'] < 0).sum()
            if invalid_count > 0:
                self._log(f"Fixing {invalid_count} negative days_to_restock values")
                df['days_to_restock'] = df['days_to_restock'].clip(lower=0)

        # Fix invalid temperature values (reasonable range: -50 to 60 Celsius)
        if 'temperature' in df.columns:
            invalid_count = ((df['temperature'] < -50) | (df['temperature'] > 60)).sum()
            if invalid_count > 0:
                self._log(f"Fixing {invalid_count} invalid temperature values")
                df['temperature'] = df['temperature'].clip(-50, 60)

        # Fix invalid rain values (must be >= 0)
        if 'rain_mm' in df.columns:
            invalid_count = (df['rain_mm'] < 0).sum()
            if invalid_count > 0:
                self._log(f"Fixing {invalid_count} negative rain_mm values")
                df['rain_mm'] = df['rain_mm'].clip(lower=0)

    def _create_stock_features(self, df: pd.DataFrame) -> None:
        """Create stock/inventory features (7 features)."""
        self._log("Creating stock/inventory features...")

        # Stock-to-sales ratio (days of supply)
        # First create 7-day rolling mean of units_sold for calculation
        units_sold_7d_mean = df.groupby(['store_id', 'sku_id'])['units_sold'].shift(1).rolling(window=7, min_periods=1).mean()
        df['stock_to_sales_ratio'] = df['stock_on_hand'] / (units_sold_7d_mean + 1)
        self.created_features.append('stock_to_sales_ratio')

        # Days of supply (same calculation)
        df['days_of_supply'] = df['stock_on_hand'] / (units_sold_7d_mean + 1)
        self.created_features.append('days_of_supply')

        # Stockout risk (boolean)
        df['stockout_risk'] = (df['days_of_supply'] < 3).astype(int)
        self.created_features.append('stockout_risk')

        # Overstock indicator
        df['overstock_indicator'] = (df['days_of_supply'] > 30).astype(int)
        self.created_features.append('overstock_indicator')

        # Stock change rate (with infinity protection)
        df['stock_change_rate'] = (
            df.groupby(['store_id', 'sku_id'])['stock_on_hand']
            .pct_change()
            .replace([np.inf, -np.inf], np.nan)  # Replace infinity with NaN
            .fillna(0)  # Fill NaN with 0
        )
        self.created_features.append('stock_change_rate')

        # Stock velocity (how fast stock moves)
        df['stock_velocity'] = df['units_sold'] / (df['stock_on_hand'] + 1)
        self.created_features.append('stock_velocity')

        # Restock frequency removed - zero variance (all values = 0)
        # df['restock_frequency_28d'] = 0  # Removed: variance = 0.0

        self._log(f"Created stock features: {len([f for f in self.created_features if 'stock' in f.lower() or 'restock' in f])} features")

    def _create_calendar_features(self, df: pd.DataFrame) -> None:
        """Create calendar features (8 features)."""
        self._log("Creating calendar features...")

        # Extract date components
        df['year'] = df['date'].dt.year
        self.created_features.append('year')

        df['month'] = df['date'].dt.month
        self.created_features.append('month')

        df['day'] = df['date'].dt.day
        self.created_features.append('day')

        df['day_of_week'] = df['date'].dt.dayofweek  # 0=Monday, 6=Sunday
        self.created_features.append('day_of_week')

        df['day_of_year'] = df['date'].dt.dayofyear
        self.created_features.append('day_of_year')

        df['week_of_year'] = df['date'].dt.isocalendar().week
        self.created_features.append('week_of_year')

        df['quarter'] = df['date'].dt.quarter
        self.created_features.append('quarter')

        # Binary indicators
        df['is_weekend'] = (df['day_of_week'] >= 5).astype(int)  # Sat, Sun
        self.created_features.append('is_weekend')

        df['is_month_start'] = (df['day'] <= 5).astype(int)  # First 5 days
        self.created_features.append('is_month_start')

        df['is_month_end'] = (df['day'] >= 25).astype(int)  # Last week
        self.created_features.append('is_month_end')

        df['is_quarter_start'] = df['month'].isin([1, 4, 7, 10]).astype(int)
        self.created_features.append('is_quarter_start')

        df['is_quarter_end'] = df['month'].isin([3, 6, 9, 12]).astype(int)
        self.created_features.append('is_quarter_end')

        # Payday indicators (common in Vietnam: 15th and end of month)
        df['is_payday'] = df['day'].isin([15, 28, 29, 30, 31]).astype(int)
        self.created_features.append('is_payday')

        # Days to next payday
        def days_to_payday(day):
            if day < 15:
                return 15 - day
            elif day < 28:
                return 28 - day  # Assuming 28-day month minimum
            else:
                return (30 - day) + 15  # Next month's 15th

        df['days_to_payday'] = df['day'].apply(days_to_payday)
        self.created_features.append('days_to_payday')

        # Week of month (1-5)
        df['week_of_month'] = ((df['day'] - 1) // 7) + 1
        self.created_features.append('week_of_month')

        self._log(f"Created calendar features: {len([f for f in self.created_features if any(keyword in f.lower() for keyword in ['year', 'month', 'day', 'week', 'quarter', 'payday'])])} features")

    def _create_holiday_features(self, df: pd.DataFrame) -> None:
        """Create holiday features (10 features)."""
        self._log("Creating holiday features...")

        # Flatten all holidays
        all_holidays = []
        for holiday_dates in self.holidays.values():
            if isinstance(holiday_dates, pd.DatetimeIndex):
                all_holidays.extend(holiday_dates.tolist())
            else:
                all_holidays.extend(holiday_dates)

        # Is holiday
        df['is_holiday'] = df['date'].isin(all_holidays).astype(int)
        self.created_features.append('is_holiday')

        # Is holiday eve (1 day before)
        holiday_eves = [h - pd.Timedelta(days=1) for h in all_holidays]
        df['is_holiday_eve'] = df['date'].isin(holiday_eves).astype(int)
        self.created_features.append('is_holiday_eve')

        # Days to next holiday
        def days_to_next_holiday(date):
            future_holidays = [h for h in all_holidays if h > date]
            if future_holidays:
                return (min(future_holidays) - date).days
            return 999  # No upcoming holiday

        df['days_to_holiday'] = df['date'].apply(days_to_next_holiday)
        self.created_features.append('days_to_holiday')

        # Days since last holiday
        def days_since_last_holiday(date):
            past_holidays = [h for h in all_holidays if h < date]
            if past_holidays:
                return (date - max(past_holidays)).days
            return 999

        df['days_since_holiday'] = df['date'].apply(days_since_last_holiday)
        self.created_features.append('days_since_holiday')

        # Holiday type encoding
        def get_holiday_type(date):
            for name, dates in self.holidays.items():
                if isinstance(dates, pd.DatetimeIndex):
                    if date in dates:
                        return name.replace('_2023', '').replace('_2024', '')
                elif pd.to_datetime(date) in dates:
                    return name.replace('_2023', '').replace('_2024', '')
            return 'None'

        df['holiday_type'] = df['date'].apply(get_holiday_type)

        # One-hot encode holiday types
        holiday_type_dummies = pd.get_dummies(df['holiday_type'], prefix='holiday')
        # Remove 'holiday_None' column as it's redundant
        if 'holiday_None' in holiday_type_dummies.columns:
            holiday_type_dummies = holiday_type_dummies.drop(columns=['holiday_None'])

        df = pd.concat([df, holiday_type_dummies], axis=1)
        # Add the dummy columns to created features
        for col in holiday_type_dummies.columns:
            self.created_features.append(col)

        # Is Tet period (biggest shopping season)
        tet_dates = []
        for holiday_name, dates in self.holidays.items():
            if 'Tet' in holiday_name:
                if isinstance(dates, pd.DatetimeIndex):
                    tet_dates.extend(dates.tolist())
                else:
                    tet_dates.extend(dates)

        df['is_tet_period'] = df['date'].isin(tet_dates).astype(int)
        self.created_features.append('is_tet_period')

        # Is shopping season (Black Friday, Christmas)
        shopping_season_dates = []
        for holiday_name, dates in self.holidays.items():
            if any(season in holiday_name for season in ['Black_Friday', 'Christmas', 'Cyber_Monday']):
                if isinstance(dates, pd.DatetimeIndex):
                    shopping_season_dates.extend(dates.tolist())
                else:
                    shopping_season_dates.extend(dates)

        df['is_shopping_season'] = df['date'].isin(shopping_season_dates).astype(int)
        self.created_features.append('is_shopping_season')

        self._log(f"Created holiday features: {len([f for f in self.created_features if 'holiday' in f.lower() or 'tet' in f.lower() or 'shopping' in f.lower()])} features")

    def _create_seasonal_features(self, df: pd.DataFrame) -> None:
        """Create seasonal features (5 features)."""
        self._log("Creating seasonal features...")

        # Season (based on Vietnam climate)
        def get_season(month):
            if month in [2, 3, 4]:  # Spring
                return 'Spring'
            elif month in [5, 6, 7, 8]:  # Summer
                return 'Summer'
            elif month in [9, 10]:  # Fall
                return 'Fall'
            else:  # 11, 12, 1 - Winter
                return 'Winter'

        df['season'] = df['month'].apply(get_season)

        # One-hot encode seasons
        season_dummies = pd.get_dummies(df['season'], prefix='season')
        df = pd.concat([df, season_dummies], axis=1, ignore_index=False)

        # Add season features to created features
        for col in season_dummies.columns:
            self.created_features.append(col)

        # Rainy season in Vietnam (May-October)
        df['is_rainy_season'] = df['month'].isin([5, 6, 7, 8, 9, 10]).astype(int)
        self.created_features.append('is_rainy_season')

        # Dry season (November-April)
        df['is_dry_season'] = df['month'].isin([11, 12, 1, 2, 3, 4]).astype(int)
        self.created_features.append('is_dry_season')

        # Hot season (April-August)
        df['is_hot_season'] = df['month'].isin([4, 5, 6, 7, 8]).astype(int)
        self.created_features.append('is_hot_season')

        # School year periods (School year: Sept-May, Summer break: June-August)
        df['is_school_period'] = (~df['month'].isin([6, 7, 8])).astype(int)
        self.created_features.append('is_school_period')

        df['is_summer_break'] = df['month'].isin([6, 7, 8]).astype(int)
        self.created_features.append('is_summer_break')

        self._log(f"Created seasonal features: {len([f for f in self.created_features if 'season' in f.lower() or 'school' in f.lower()])} features")

    def _handle_nans(self, df: pd.DataFrame) -> None:
        """Handle NaN values with forward fill + category mean imputation."""
        self._log("Handling missing values...")

        exogenous_features = [col for col in self.created_features
                             if any(keyword in col for keyword in ['stock_', 'days_', 'restock', 'is_', 'holiday_', 'season_', 'year', 'month', 'day', 'week', 'quarter'])
                             and col in df.columns]

        if not exogenous_features:
            self._log("No exogenous features found for NaN handling")
            return

        initial_missing = df[exogenous_features].isnull().sum().sum()
        initial_pct = initial_missing / len(df) if len(df) > 0 else 0
        self._log(f"Initial missing values: {initial_missing:,} ({initial_pct:.1%})")

        # Step 1: Forward fill within group (store_id, sku_id)
        self._log("Step 1: Forward fill within groups...")
        for col in exogenous_features:
            if col in df.columns:
                df[col] = df.groupby(['store_id', 'sku_id'])[col].fillna(method='ffill')

        # Step 2: Category mean imputation for remaining NaNs
        self._log("Step 2: Category mean imputation...")
        for col in exogenous_features:
            if col in df.columns and df[col].isnull().any():
                category_means = df.groupby('category')[col].transform('mean')
                df[col] = df[col].fillna(category_means)

        # Step 3: Global mean imputation for any remaining NaNs
        self._log("Step 3: Global mean imputation...")
        for col in exogenous_features:
            if col in df.columns and df[col].isnull().any():
                global_mean = df[col].mean()
                df[col] = df[col].fillna(global_mean)

        final_missing = df[exogenous_features].isnull().sum().sum()
        final_pct = final_missing / len(df) if len(df) > 0 else 0
        self._log(f"Final missing values: {final_missing:,} ({final_pct:.1%})")

    def validate(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Validate created exogenous features."""
        self._log("Validating exogenous features...")

        validation_results = {
            'feature_count': len(self.created_features),
            'execution_time_seconds': self.execution_time
        }

        # Check missing values
        missing_check = FeatureValidator.check_missing_values(df, self.created_features)
        validation_results['missing_values'] = missing_check

        # Check variance
        variance_check = FeatureValidator.check_variance(df, self.created_features)
        validation_results['variance'] = variance_check

        # Validate stock features (no negative values)
        stock_features = [f for f in self.created_features if 'stock_' in f and f != 'stockout_risk']
        if stock_features:
            negative_counts = (df[stock_features] < 0).sum().sum()
            validation_results['negative_stock_values'] = int(negative_counts)
            validation_results['stock_validation_status'] = 'pass' if negative_counts == 0 else 'warning'

        # Validate days_to_holiday (>= 0)
        if 'days_to_holiday' in df.columns:
            negative_days = (df['days_to_holiday'] < 0).sum()
            validation_results['negative_days_to_holiday'] = int(negative_days)
            validation_results['days_to_holiday_status'] = 'pass' if negative_days == 0 else 'fail'

        # Validate calendar features (valid ranges)
        if 'month' in df.columns:
            invalid_months = ((df['month'] < 1) | (df['month'] > 12)).sum()
            validation_results['invalid_months'] = int(invalid_months)
            validation_results['month_range_status'] = 'pass' if invalid_months == 0 else 'fail'

        if 'day' in df.columns:
            invalid_days = ((df['day'] < 1) | (df['day'] > 31)).sum()
            validation_results['invalid_days'] = int(invalid_days)
            validation_results['day_range_status'] = 'pass' if invalid_days == 0 else 'fail'

        # Check binary indicators are 0 or 1
        binary_features = [f for f in self.created_features if f.startswith('is_') or f == 'stockout_risk' or f == 'overstock_indicator']
        if binary_features:
            invalid_binary = 0
            for col in binary_features:
                if col in df.columns:
                    invalid_binary += ((df[col] != 0) & (df[col] != 1)).sum()
            validation_results['invalid_binary_values'] = int(invalid_binary)
            validation_results['binary_validation_status'] = 'pass' if invalid_binary == 0 else 'fail'

        # Overall validation status
        checks = [
            missing_check['status'] == 'pass',
            variance_check['status'] == 'pass'
        ]
        validation_results['overall_status'] = 'pass' if all(checks) else 'warning'

        self._log(f"Validation completed: {validation_results['overall_status']}")
        return validation_results

    def save_features(self, df: pd.DataFrame, output_dir: str = "data/3_features",
                     filename: str = "ws3_exogenous_features.parquet") -> bool:
        """Save engineered exogenous features and validation report."""
        # Create output directory
        Path(output_dir).mkdir(parents=True, exist_ok=True)

        # Save features as parquet
        output_file = f"{output_dir}/{filename}"
        self._log(f"Saving exogenous features to: {output_file}")

        try:
            df.to_parquet(output_file, index=False)
            file_size_mb = Path(output_file).stat().st_size / (1024 * 1024)
            self._log(f"Features saved: {file_size_mb:.1f} MB")

            # Save feature list
            feature_list_file = f"{output_dir}/ws3_features.txt"
            with open(feature_list_file, 'w') as f:
                f.write("WS3: Exogenous Features\n")
                f.write(f"Created: {len(self.created_features)} features\n")
                f.write("Feature categories:\n")
                f.write("- Stock/Inventory features\n")
                f.write("- Calendar features\n")
                f.write("- Holiday features\n")
                f.write("- Seasonal features\n")
                f.write("\nFeature list:\n")
                for feature in sorted(self.created_features):
                    f.write(f"- {feature}\n")

            # Save validation report
            validation = self.validate(df)
            validation_file = f"{output_dir}/ws3_validation.json"
            with open(validation_file, 'w') as f:
                json.dump(validation, f, indent=2, default=str)

            # Save holiday calendar
            holiday_calendar_file = f"{output_dir}/vietnam_holidays_2023_2024.json"
            holiday_dict = {}
            for holiday_name, dates in self.holidays.items():
                if isinstance(dates, pd.DatetimeIndex):
                    holiday_dict[holiday_name] = [str(d.date()) for d in dates]
                else:
                    holiday_dict[holiday_name] = [str(d.date()) if hasattr(d, 'date') else str(d) for d in dates]

            with open(holiday_calendar_file, 'w') as f:
                json.dump(holiday_dict, f, indent=2)

            self._log(f"Feature list saved: {feature_list_file}")
            self._log(f"Validation report saved: {validation_file}")
            self._log(f"Holiday calendar saved: {holiday_calendar_file}")

            return True

        except Exception as e:
            self._log(f"Error saving features: {e}", 'ERROR')
            return False


def main():
    """Main execution function for WS3 exogenous features."""
    print("📅 WS3: Exogenous Feature Engineering")
    print("=" * 42)

    # Initialize workstream
    ws = ExogenousWorkstream()

    # Load sample data (for testing)
    try:
        sample_file = "../../data/sample/sample_fmcg_sales_cleaned_1percent_timebased.parquet"
        if Path(sample_file).exists():
            df = pd.read_parquet(sample_file)
            ws._log(f"Loaded sample data: {df.shape[0]:,} rows")

            # Execute feature engineering
            df_features = ws.execute(df)

            # Validate features
            validation = ws.validate(df_features)
            ws._log(f"Validation status: {validation['overall_status']}")

            # Save results
            success = ws.save_features(df_features)
            if success:
                ws._log("✅ WS3 exogenous feature engineering completed successfully!")
            else:
                ws._log("❌ Failed to save features", 'ERROR')
        else:
            ws._log("Sample data not found - run with your DataFrame", 'WARNING')

    except Exception as e:
        ws._log(f"Error in main execution: {e}", 'ERROR')


if __name__ == "__main__":
    main()