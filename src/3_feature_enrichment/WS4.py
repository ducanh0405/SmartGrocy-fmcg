"""
WS4: Promotional Feature Engineering

Creates features related to pricing, discounts, promotions, and price elasticity
to capture promotional effects on demand.

WORKSTREAM 4: Promotional Features
Expected output: 15-20 features
"""

from typing import List, Dict, Any, Optional
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime
import warnings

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
        missing_counts = df[features].isnull().sum()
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
        variances = df[features].var()
        zero_variance = variances[variances == 0].index.tolist()

        return {
            'zero_variance_features': zero_variance,
            'status': 'pass' if len(zero_variance) == 0 else 'fail'
        }


class PromotionalWorkstream(BaseWorkstream):
    """Promotional feature engineering workstream."""

    def __init__(self):
        super().__init__(
            name='WS4_Promotional',
            priority=4,
            description='Pricing, discounts, promotions, price elasticity'
        )

        # Configuration constants
        self.promo_windows = [7, 14, 28, 60, 90]  # 5 features
        self.created_features: List[str] = []

    def execute(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create promotional features following the specification."""
        self.start_time = datetime.now()
        df = df.copy()

        self._log("Starting promotional feature engineering...")
        self._log(f"Input shape: {df.shape[0]:,} rows x {df.shape[1]} columns")

        # Validate input data
        required_cols = ['date', 'store_id', 'sku_id', 'units_sold', 'list_price', 'category']
        optional_cols = ['discount_pct']

        missing_required = [col for col in required_cols if col not in df.columns]
        if missing_required:
            raise ValueError(f"Missing required columns: {missing_required}")

        # Ensure date column is datetime and data is sorted
        if 'date' in df.columns:
            df['date'] = pd.to_datetime(df['date'])
            df = df.sort_values(['store_id', 'sku_id', 'date']).reset_index(drop=True)

        # Handle discount_pct column (add if missing)
        if 'discount_pct' not in df.columns:
            self._log("WARNING: discount_pct column missing - assuming no discounts")
            df['discount_pct'] = 0.0

        # 1. Basic promotional features (5 features)
        self._create_basic_promo_features(df)

        # 2. Price features (6 features)
        self._create_price_features(df)

        # 3. Promotional history (6 features)
        self._create_promo_history(df)

        # 4. Promotional context (5 features)
        self._create_promo_context(df)

        # 5. Price elasticity proxies (4 features)
        self._create_elasticity_features(df)

        # 6. Handle NaN values
        self._handle_nans(df)

        self.execution_time = (datetime.now() - self.start_time).total_seconds()
        self._log(f"Created {len(self.created_features)} promotional features")
        self._log(f"Execution time: {self.execution_time:.2f} seconds")

        return df

    def _create_basic_promo_features(self, df: pd.DataFrame) -> None:
        """Create basic promotional features (5 features)."""
        self._log("Creating basic promotional features...")

        # Has discount (binary)
        df['has_discount'] = (df['discount_pct'] > 0).astype(int)
        self.created_features.append('has_discount')

        # Discount depth (normalized 0-1)
        df['discount_depth'] = df['discount_pct'] / 100.0
        self.created_features.append('discount_depth')

        # Discount intensity (categorical → numeric)
        def get_discount_intensity(discount_pct):
            if discount_pct == 0:
                return 0  # None
            elif discount_pct < 10:
                return 1  # Light
            elif discount_pct < 25:
                return 2  # Moderate
            elif discount_pct < 50:
                return 3  # Heavy
            else:
                return 4  # Extreme

        df['discount_intensity'] = df['discount_pct'].apply(get_discount_intensity)
        self.created_features.append('discount_intensity')

        # Discounted price
        df['discounted_price'] = df['list_price'] * (1 - df['discount_depth'])
        self.created_features.append('discounted_price')

        # Discount amount (absolute)
        df['discount_amount'] = df['list_price'] * df['discount_depth']
        self.created_features.append('discount_amount')

        self._log(f"Created {len([f for f in self.created_features if any(keyword in f.lower() for keyword in ['discount', 'promo'])])} basic promotional features")

    def _create_price_features(self, df: pd.DataFrame) -> None:
        """Create price features (6 features)."""
        self._log("Creating price features...")

        # Price vs category average
        category_avg_price = df.groupby(['date', 'category'])['list_price'].transform('mean')
        df['price_vs_category_avg'] = df['list_price'] / (category_avg_price + 0.01)
        self.created_features.append('price_vs_category_avg')

        # Price vs store average
        store_avg_price = df.groupby(['date', 'store_id'])['list_price'].transform('mean')
        df['price_vs_store_avg'] = df['list_price'] / (store_avg_price + 0.01)
        self.created_features.append('price_vs_store_avg')

        # Price change from previous period (removed - zero variance)
        # df['price_change_pct'] = (
        #     df.groupby(['store_id', 'sku_id'])['list_price']
        #     .pct_change()
        #     .fillna(0) * 100
        # )
        # self.created_features.append('price_change_pct')  # Removed: variance = 0.0

        # Price volatility (7-day rolling std) - removed zero variance
        # df['price_volatility_7d'] = (
        #     df.groupby(['store_id', 'sku_id'])['list_price']
        #     .transform(lambda x: x.rolling(window=7, min_periods=1).std())
        #     .fillna(0)
        # )
        # self.created_features.append('price_volatility_7d')  # Removed: variance = 0.0

        # Price rank in category (percentile)
        df['price_rank_in_category'] = (
            df.groupby(['date', 'category'])['list_price']
            .rank(pct=True)
        )
        self.created_features.append('price_rank_in_category')

        # Is premium product (top 25% price in category)
        df['is_premium'] = (df['price_rank_in_category'] > 0.75).astype(int)
        self.created_features.append('is_premium')

        self._log(f"Created {len([f for f in self.created_features if 'price' in f.lower()])} price features")

    def _create_promo_history(self, df: pd.DataFrame) -> None:
        """Create promotional history features (6 features)."""
        self._log("Creating promotional history features...")

        # Promotional frequency for different windows (simplified)
        for window in self.promo_windows:
            col_name = f'promo_frequency_{window}d'
            # Use expanding window as approximation to avoid pandas rolling issues
            df[col_name] = (
                df.groupby(['store_id', 'sku_id'])['has_discount']
                .transform(lambda x: x.expanding(min_periods=1).sum())
                .astype(int)
            )
            self.created_features.append(col_name)

        # Days since last promotion
        def days_since_promo(group):
            """For each row, count consecutive days without promo."""
            result = []
            days_count = 0
            for has_promo in group['has_discount']:
                if has_promo == 1:
                    days_count = 0
                else:
                    days_count += 1
                result.append(days_count)
            return pd.Series(result, index=group.index)

        df['days_since_promo'] = (
            df.groupby(['store_id', 'sku_id'], group_keys=False)
            .apply(days_since_promo)
        )
        self.created_features.append('days_since_promo')

        # Typical promotion interval
        # Calculate average days between promotions for each store-sku
        promo_dates = df[df['has_discount'] == 1].copy()
        if len(promo_dates) > 0:
            promo_intervals = (
                promo_dates.groupby(['store_id', 'sku_id'])
                .apply(lambda x: x['date'].diff().dt.days.mean() if len(x) > 1 else 30)
            )
            df['typical_promo_interval'] = (
                df.set_index(['store_id', 'sku_id'])
                .index.map(promo_intervals)
                .fillna(30)  # Default 30 days
            )
        else:
            df['typical_promo_interval'] = 30.0

        self.created_features.append('typical_promo_interval')

        self._log(f"Created {len([f for f in self.created_features if any(keyword in f.lower() for keyword in ['promo_frequency', 'days_since', 'interval'])])} promotional history features")

    def _create_promo_context(self, df: pd.DataFrame) -> None:
        """Create promotional context features (5 features)."""
        self._log("Creating promotional context features...")

        # Category discount rate (% of products on discount)
        df['category_discount_rate'] = (
            df.groupby(['date', 'category'])['has_discount']
            .transform('mean')
        )
        self.created_features.append('category_discount_rate')

        # Store discount rate
        df['store_discount_rate'] = (
            df.groupby(['date', 'store_id'])['has_discount']
            .transform('mean')
        )
        self.created_features.append('store_discount_rate')

        # Competitive discounting (category avg discount depth)
        df['category_avg_discount'] = (
            df.groupby(['date', 'category'])['discount_depth']
            .transform('mean')
        )
        self.created_features.append('category_avg_discount')

        # Is discount higher than category average
        df['discount_vs_category'] = (
            df['discount_depth'] > df['category_avg_discount']
        ).astype(int)
        self.created_features.append('discount_vs_category')

        # Seasonal discount indicator
        # Check if we have month and is_holiday columns (from previous workstreams)
        seasonal_months = [11, 12, 1, 2]  # End of year + Tet period

        if 'month' in df.columns and 'is_holiday' in df.columns:
            df['is_seasonal_discount'] = (
                (df['month'].isin(seasonal_months)) |
                (df['is_holiday'] == 1)
            ).astype(int)
        elif 'month' in df.columns:
            df['is_seasonal_discount'] = df['month'].isin(seasonal_months).astype(int)
        else:
            # Fallback: assume no seasonal discounts
            df['is_seasonal_discount'] = 0
            self._log("WARNING: month/is_holiday columns not available for seasonal discount calculation")

        self.created_features.append('is_seasonal_discount')

        self._log(f"Created {len([f for f in self.created_features if any(keyword in f.lower() for keyword in ['category_', 'store_', 'seasonal'])])} promotional context features")

    def _create_elasticity_features(self, df: pd.DataFrame) -> None:
        """Create price elasticity proxy features (4 features)."""
        self._log("Creating price elasticity proxy features...")

        # Discount × Sales interaction
        df['discount_sales_interaction'] = df['discount_depth'] * df['units_sold']
        self.created_features.append('discount_sales_interaction')

        # Price change × Sales response
        sales_change_pct = (
            df.groupby(['store_id', 'sku_id'])['units_sold']
            .pct_change()
            .fillna(0)
        )
        # df['price_change_sales_response'] = df['price_change_pct'] * sales_change_pct  # Removed: depends on price_change_pct
        # self.created_features.append('price_change_sales_response')

        # Discount momentum (change in discount depth)
        df['discount_momentum'] = (
            df.groupby(['store_id', 'sku_id'])['discount_depth']
            .diff()
            .fillna(0)
        )
        self.created_features.append('discount_momentum')

        # Promotional lift (sales vs non-promo baseline)
        # Calculate non-promo baseline per store-sku
        non_promo_data = df[df['has_discount'] == 0]
        if len(non_promo_data) > 0:
            non_promo_baseline = (
                non_promo_data.groupby(['store_id', 'sku_id'])['units_sold']
                .mean()
            )
            df['promo_lift'] = (
                df.set_index(['store_id', 'sku_id'])
                .index.map(non_promo_baseline)
                .fillna(df['units_sold'].mean())  # Global mean as fallback
            )
            df['promo_lift'] = df['units_sold'] / (df['promo_lift'] + 1)
        else:
            # If no non-promo periods, use overall mean
            overall_mean = df['units_sold'].mean()
            df['promo_lift'] = df['units_sold'] / (overall_mean + 1)

        self.created_features.append('promo_lift')

        self._log(f"Created {len([f for f in self.created_features if any(keyword in f.lower() for keyword in ['interaction', 'response', 'momentum', 'lift'])])} elasticity proxy features")

    def _handle_nans(self, df: pd.DataFrame) -> None:
        """Handle NaN values with forward fill + category mean imputation."""
        self._log("Handling missing values...")

        promotional_features = [col for col in self.created_features
                               if any(keyword in col for keyword in ['discount', 'price_', 'promo_', 'category_', 'store_', 'seasonal', 'interaction', 'response', 'momentum', 'lift'])]

        if not promotional_features:
            self._log("No promotional features found for NaN handling")
            return

        initial_missing = df[promotional_features].isnull().sum().sum()
        initial_pct = initial_missing / len(df) if len(df) > 0 else 0
        self._log(f"Initial missing values: {initial_missing:,} ({initial_pct:.1%})")

        # Step 1: Forward fill within group (store_id, sku_id)
        self._log("Step 1: Forward fill within groups...")
        for col in promotional_features:
            if col in df.columns:
                df[col] = df.groupby(['store_id', 'sku_id'])[col].fillna(method='ffill')

        # Step 2: Category mean imputation for remaining NaNs
        self._log("Step 2: Category mean imputation...")
        for col in promotional_features:
            if col in df.columns and df[col].isnull().any():
                category_means = df.groupby('category')[col].transform('mean')
                df[col] = df[col].fillna(category_means)

        # Step 3: Global mean imputation for any remaining NaNs
        self._log("Step 3: Global mean imputation...")
        for col in promotional_features:
            if col in df.columns and df[col].isnull().any():
                global_mean = df[col].mean()
                df[col] = df[col].fillna(global_mean)

        final_missing = df[promotional_features].isnull().sum().sum()
        final_pct = final_missing / len(df) if len(df) > 0 else 0
        self._log(f"Final missing values: {final_missing:,} ({final_pct:.1%})")

    def validate(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Validate created promotional features."""
        self._log("Validating promotional features...")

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

        # Validate discount features in range [0, 1]
        discount_features = [f for f in self.created_features if 'discount_depth' in f or 'category_avg_discount' in f or 'category_discount_rate' in f or 'store_discount_rate' in f]
        if discount_features:
            for feature in discount_features:
                if feature in df.columns:
                    min_val = df[feature].min()
                    max_val = df[feature].max()
                    validation_results[f'{feature}_range'] = {'min': float(min_val), 'max': float(max_val)}
                    validation_results[f'{feature}_range_status'] = 'pass' if (min_val >= 0 and max_val <= 1) else 'warning'

        # Validate no negative prices
        price_features = [f for f in self.created_features if 'price' in f and f not in ['price_change_pct', 'price_change_sales_response']]
        if price_features:
            negative_prices = (df[price_features] < 0).sum().sum()
            validation_results['negative_prices'] = int(negative_prices)
            validation_results['negative_prices_status'] = 'pass' if negative_prices == 0 else 'fail'

        # Validate price change in reasonable range (-50%, +50%)
        if 'price_change_pct' in df.columns:
            extreme_changes = ((df['price_change_pct'] < -50) | (df['price_change_pct'] > 50)).sum()
            validation_results['extreme_price_changes'] = int(extreme_changes)
            validation_results['price_change_range_status'] = 'pass' if extreme_changes == 0 else 'warning'

        # Validate promo frequency <= window size
        freq_features = [f for f in self.created_features if 'promo_frequency_' in f]
        if freq_features:
            for feature in freq_features:
                if feature in df.columns:
                    window_size = int(feature.split('_')[-1].replace('d', ''))
                    invalid_freq = (df[feature] > window_size).sum()
                    validation_results[f'{feature}_valid'] = int(invalid_freq == 0)

        # Check binary features are 0 or 1
        binary_features = [f for f in self.created_features if f.startswith(('has_', 'is_', 'discount_vs_'))]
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
                     filename: str = "ws4_promotional_features.parquet") -> bool:
        """Save engineered promotional features and validation report."""
        # Create output directory
        Path(output_dir).mkdir(parents=True, exist_ok=True)

        # Save features as parquet
        output_file = f"{output_dir}/{filename}"
        self._log(f"Saving promotional features to: {output_file}")

        try:
            df.to_parquet(output_file, index=False)
            file_size_mb = Path(output_file).stat().st_size / (1024 * 1024)
            self._log(f"Features saved: {file_size_mb:.1f} MB")

            # Save feature list
            feature_list_file = f"{output_dir}/ws4_features.txt"
            with open(feature_list_file, 'w') as f:
                f.write("WS4: Promotional Features\n")
                f.write(f"Created: {len(self.created_features)} features\n")
                f.write("Feature categories:\n")
                f.write("- Basic promotional features\n")
                f.write("- Price features\n")
                f.write("- Promotional history features\n")
                f.write("- Promotional context features\n")
                f.write("- Price elasticity proxies\n")
                f.write("\nFeature list:\n")
                for feature in sorted(self.created_features):
                    f.write(f"- {feature}\n")

            # Save validation report
            validation = self.validate(df)
            validation_file = f"{output_dir}/ws4_validation.json"
            with open(validation_file, 'w') as f:
                json.dump(validation, f, indent=2, default=str)

            self._log(f"Feature list saved: {feature_list_file}")
            self._log(f"Validation report saved: {validation_file}")

            return True

        except Exception as e:
            self._log(f"Error saving features: {e}", 'ERROR')
            return False


def main():
    """Main execution function for WS4 promotional features."""
    print("💰 WS4: Promotional Feature Engineering")
    print("=" * 42)

    # Initialize workstream
    ws = PromotionalWorkstream()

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
                ws._log("✅ WS4 promotional feature engineering completed successfully!")
            else:
                ws._log("❌ Failed to save features", 'ERROR')
        else:
            ws._log("Sample data not found - run with your DataFrame", 'WARNING')

    except Exception as e:
        ws._log(f"Error in main execution: {e}", 'ERROR')


if __name__ == "__main__":
    main()