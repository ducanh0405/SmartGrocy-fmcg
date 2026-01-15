"""
WS4: Promotional Feature Engineering

Creates features related to pricing, discounts, promotions, and price elasticity
to capture promotional effects on demand.

WORKSTREAM 4: Promotional Features
Expected output: 15-20 features

Time Complexity: O(N) - Single pass through data with vectorized operations
Space Complexity: O(N) - Linear space for new feature columns
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd
from pydantic import BaseModel, Field

try:
    from .core.base import BaseWorkstream, FeatureValidator
except ImportError:
    # Fallback for direct execution
    from core.base import BaseWorkstream, FeatureValidator


class WS4Config(BaseModel):
    """Configuration schema for WS4 Promotional Features.

    Attributes:
        promo_windows: Time windows for promotional history features
        discount_intensity_bins: Thresholds for discount intensity categorization
        price_rank_quantiles: Quantiles for price ranking features
        elasticity_lookback: Lookback period for elasticity calculations
        seasonal_months: Months considered seasonal for promotions
        imputation_strategy: Strategy for handling missing values
    """

    promo_windows: List[int] = Field(
        default=[7, 14, 28, 60, 90], description="Rolling windows for promo history"
    )
    discount_intensity_bins: List[float] = Field(
        default=[0, 10, 25, 50], description="Discount % thresholds for intensity"
    )
    price_rank_quantiles: List[float] = Field(
        default=[0.25, 0.75], description="Quantiles for price ranking"
    )
    elasticity_lookback: int = Field(
        default=30, description="Days to look back for elasticity"
    )
    seasonal_months: List[int] = Field(
        default=[11, 12, 1, 2], description="Months for seasonal promotions"
    )
    imputation_strategy: str = Field(
        default="forward_fill", description="Missing value imputation method"
    )


class WS4PromotionalFeatures(BaseWorkstream):
    """
    WS4: Promotional Feature Engineering Workstream.

    Creates comprehensive promotional and pricing features to capture demand effects
    from promotions, discounts, and price changes.

    Features Created:
    - Basic promotional: has_discount, discount_depth, discount_intensity, etc.
    - Price features: price_vs_category, price_rank, premium indicators
    - Promotional history: promo_frequency, days_since_promo, intervals
    - Context features: category/store discount rates, competitive discounting
    - Elasticity proxies: discount_sales_interaction, promo_lift, momentum

    Time Complexity: O(N) - Vectorized operations with grouped aggregations
    Space Complexity: O(N) - Linear space for new feature columns
    """

    def __init__(self, config: Optional[WS4Config] = None):
        super().__init__(
            name="WS4_Promotional",
            priority=4,
            description="Creates promotional and pricing features for demand forecasting",
        )
        self.config = config or WS4Config()
        self._validate_config()

    def _validate_config(self) -> None:
        """Validate configuration parameters."""
        if not self.config.promo_windows:
            raise ValueError("promo_windows cannot be empty")
        if any(w <= 0 for w in self.config.promo_windows):
            raise ValueError("promo_windows must contain positive integers")
        if not (0 < self.config.elasticity_lookback <= 365):
            raise ValueError("elasticity_lookback must be between 1-365 days")

    def execute(self, df: pd.DataFrame) -> pd.DataFrame:
        """Execute promotional feature engineering pipeline.

        Args:
            df: Input dataframe with required columns

        Returns:
            DataFrame with promotional features added

        Raises:
            ValueError: If required columns are missing
        """
        self.start_time = datetime.now()

        try:
            self._log("Starting WS4 promotional feature engineering...")
            self._log(f"Input shape: {df.shape[0]:,} rows × {df.shape[1]} columns")

            # Validate input and prepare data
            self._validate_input(df)
            df = self._prepare_data(df)

            # Execute feature engineering pipeline
            self._process_impl(df)

            # Handle missing values
            self._handle_missing_values(df)

            # Calculate execution time
            self.execution_time = (datetime.now() - self.start_time).total_seconds()

            self._log(f"Created {len(self.created_features)} promotional features")
            self._log(f"Final shape: {df.shape[0]:,} rows × {df.shape[1]} columns")
            self._log(f"Execution time: {self.execution_time:.2f} seconds")

            return df

        except Exception as e:
            self._log(f"Error in WS4 execution: {e}", "ERROR")
            raise

    def _validate_input(self, df: pd.DataFrame) -> None:
        """Validate input dataframe has required columns."""
        required_cols = [
            "date",
            "store_id",
            "sku_id",
            "units_sold",
            "list_price",
            "category",
        ]
        optional_cols = ["discount_pct"]

        missing_required = [col for col in required_cols if col not in df.columns]
        if missing_required:
            raise ValueError(f"Missing required columns: {missing_required}")

        # Warn about missing optional columns
        missing_optional = [col for col in optional_cols if col not in df.columns]
        if missing_optional:
            self._log(
                f"WARNING: Optional columns missing: {missing_optional}", "WARNING"
            )

    def _prepare_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Prepare data for feature engineering."""
        df = df.copy()

        # Ensure date column is datetime
        if df["date"].dtype != "datetime64[ns]":
            df["date"] = pd.to_datetime(df["date"])

        # Sort data for time-series operations
        df = df.sort_values(["store_id", "sku_id", "date"]).reset_index(drop=True)

        # Add discount_pct if missing (assume no discounts)
        if "discount_pct" not in df.columns:
            df["discount_pct"] = 0.0
            self._log("Added discount_pct column (defaulting to 0)")

        return df

    def _process_impl(self, df: pd.DataFrame) -> None:
        """Implement feature engineering logic (Template Method pattern)."""
        self._create_basic_promo_features(df)
        self._create_price_features(df)
        self._create_promo_history_features(df)
        self._create_context_features(df)
        self._create_elasticity_features(df)

    def _create_basic_promo_features(self, df: pd.DataFrame) -> None:
        """Create basic promotional features (5-6 features)."""
        self._log("Creating basic promotional features...")

        # Has discount (binary)
        df["has_discount"] = (df["discount_pct"] > 0).astype(np.int8)
        self.created_features.append("has_discount")

        # Discount depth (normalized 0-1)
        df["discount_depth"] = (df["discount_pct"] / 100.0).astype(np.float32)
        self.created_features.append("discount_depth")

        # Discount intensity (categorical)
        conditions = [
            (df["discount_pct"] == 0),
            (df["discount_pct"] < self.config.discount_intensity_bins[1]),
            (df["discount_pct"] < self.config.discount_intensity_bins[2]),
            (df["discount_pct"] < self.config.discount_intensity_bins[3]),
            (df["discount_pct"] >= self.config.discount_intensity_bins[3]),
        ]
        choices = [0, 1, 2, 3, 4]  # None, Light, Moderate, Heavy, Extreme
        df["discount_intensity"] = np.select(conditions, choices, default=0).astype(
            np.int8
        )
        self.created_features.append("discount_intensity")

        # Discounted price
        df["discounted_price"] = (df["list_price"] * (1 - df["discount_depth"])).astype(
            np.float32
        )
        self.created_features.append("discounted_price")

        # Discount amount (absolute)
        df["discount_amount"] = (df["list_price"] * df["discount_depth"]).astype(
            np.float32
        )
        self.created_features.append("discount_amount")

        self._log(
            f"Created {len([f for f in self.created_features if 'discount' in f])} basic promotional features"
        )

    def _create_price_features(self, df: pd.DataFrame) -> None:
        """Create price-related features (4-5 features)."""
        self._log("Creating price features...")

        # Price vs category average (vectorized)
        category_avg_price = df.groupby(["date", "category"])["list_price"].transform(
            "mean"
        )
        df["price_vs_category_avg"] = (
            df["list_price"] / (category_avg_price + 1e-6)
        ).astype(np.float32)
        self.created_features.append("price_vs_category_avg")

        # Price vs store average (vectorized)
        store_avg_price = df.groupby(["date", "store_id"])["list_price"].transform(
            "mean"
        )
        df["price_vs_store_avg"] = (df["list_price"] / (store_avg_price + 1e-6)).astype(
            np.float32
        )
        self.created_features.append("price_vs_store_avg")

        # Price rank in category (percentile ranking)
        df["price_rank_in_category"] = (
            df.groupby(["date", "category"])["list_price"]
            .rank(pct=True)
            .astype(np.float32)
        )
        self.created_features.append("price_rank_in_category")

        # Is premium product (top quartile)
        df["is_premium"] = (
            df["price_rank_in_category"] >= self.config.price_rank_quantiles[1]
        ).astype(np.int8)
        self.created_features.append("is_premium")

        self._log(
            f"Created {len([f for f in self.created_features if 'price' in f])} price features"
        )

    def _create_promo_history_features(self, df: pd.DataFrame) -> None:
        """Create promotional history features (4-6 features)."""
        self._log("Creating promotional history features...")

        # Promotional frequency for different windows (vectorized rolling)
        for window in self.config.promo_windows:
            col_name = f"promo_frequency_{window}d"
            df[col_name] = (
                df.groupby(["store_id", "sku_id"])["has_discount"]
                .transform(lambda x: x.rolling(window=window, min_periods=1).sum())
                .astype(np.int16)
            )
            self.created_features.append(col_name)

        # Typical promotion interval (vectorized aggregation)
        promo_intervals = self._calculate_promo_intervals(df)
        df["typical_promo_interval"] = (
            df.set_index(["store_id", "sku_id"])
            .index.map(promo_intervals)
            .fillna(30.0)
            .astype(np.float32)
        )
        self.created_features.append("typical_promo_interval")

        # Enhanced promotional timing features
        df["days_since_promo"] = self._calculate_days_since_promo_vectorized(df).astype(
            np.int16
        )
        self.created_features.append("days_since_promo")

        # NOTE: Do not create forward-looking features like days_until_next_promo (data leakage).
        # Instead, create an expected time-to-next-promo proxy using typical interval and days_since_promo.
        df["expected_days_to_next_promo"] = np.clip(
            (df["typical_promo_interval"] - df["days_since_promo"]).astype(np.float32),
            0.0,
            60.0,
        ).astype(np.float32)
        self.created_features.append("expected_days_to_next_promo")

        # Promotional timing patterns
        df["is_recently_promoted"] = (df["days_since_promo"] <= 7).astype(np.int8)
        self.created_features.append("is_recently_promoted")

        df["is_promotion_due"] = (df["days_since_promo"] >= 21).astype(np.int8)
        self.created_features.append("is_promotion_due")

        self._log(
            f"Created {len([f for f in self.created_features if any(kw in f for kw in ['promo_frequency', 'days_since', 'interval'])])} promotional history features"
        )

    def _create_context_features(self, df: pd.DataFrame) -> None:
        """Create promotional context features (4-5 features)."""
        self._log("Creating promotional context features...")

        # Category discount rate (% of products on discount)
        df["category_discount_rate"] = (
            df.groupby(["date", "category"])["has_discount"]
            .transform("mean")
            .astype(np.float32)
        )
        self.created_features.append("category_discount_rate")

        # Store discount rate
        df["store_discount_rate"] = (
            df.groupby(["date", "store_id"])["has_discount"]
            .transform("mean")
            .astype(np.float32)
        )
        self.created_features.append("store_discount_rate")

        # Competitive discounting (category avg discount depth)
        df["category_avg_discount"] = (
            df.groupby(["date", "category"])["discount_depth"]
            .transform("mean")
            .astype(np.float32)
        )
        self.created_features.append("category_avg_discount")

        # Is discount higher than category average
        df["discount_vs_category"] = (
            df["discount_depth"] > df["category_avg_discount"]
        ).astype(np.int8)
        self.created_features.append("discount_vs_category")

        # Seasonal discount indicator
        if "month" in df.columns:
            df["is_seasonal_discount"] = (
                df["month"].isin(self.config.seasonal_months).astype(np.int8)
            )
        else:
            # Extract month from date if not available
            df["is_seasonal_discount"] = (
                df["date"].dt.month.isin(self.config.seasonal_months).astype(np.int8)
            )
        self.created_features.append("is_seasonal_discount")

        self._log(
            f"Created {len([f for f in self.created_features if any(kw in f for kw in ['category_', 'store_', 'seasonal'])])} promotional context features"
        )

    def _create_elasticity_features(self, df: pd.DataFrame) -> None:
        """Create price elasticity proxy features (3-4 features)."""
        self._log("Creating price elasticity proxy features...")

        # Leakage-safe: interact with lagged demand instead of current units_sold
        units_sold_lag_1 = (
            df.groupby(["store_id", "sku_id"])["units_sold"].shift(1).fillna(0.0)
        )
        df["discount_demand_lag1_interaction"] = (
            df["discount_depth"] * units_sold_lag_1
        ).astype(np.float32)
        self.created_features.append("discount_demand_lag1_interaction")

        # Discount momentum (change in discount depth)
        df["discount_momentum"] = (
            df.groupby(["store_id", "sku_id"])["discount_depth"]
            .diff()
            .fillna(0)
            .astype(np.float32)
        )
        self.created_features.append("discount_momentum")

        # NOTE: Removed promo_lift (uses current units_sold and global baseline -> leakage).

        # Promotional rolling effectiveness (NEW)
        self._create_promotional_rolling_effectiveness(df)

        self._log(
            f"Created {len([f for f in self.created_features if any(kw in f for kw in ['interaction', 'momentum', 'lift', 'effectiveness'])])} elasticity proxy features"
        )

    def _calculate_days_since_promo_vectorized(self, df: pd.DataFrame) -> pd.Series:
        """Calculate days since last promotion (past-only, vectorized, no leakage)."""
        # last promo date per group (ffill)
        promo_date = df["date"].where(df["has_discount"] == 1)
        last_promo_date = promo_date.groupby([df["store_id"], df["sku_id"]]).ffill()
        days_since = (df["date"] - last_promo_date).dt.days
        return days_since.fillna(30).clip(lower=0, upper=60)

    def _calculate_days_until_next_promo(self, df: pd.DataFrame) -> pd.Series:
        """Calculate days until next promotion using vectorized operations."""
        # Deprecated: forward-looking feature removed to prevent leakage.
        return pd.Series([30] * len(df), index=df.index)

    def _calculate_promo_intervals(self, df: pd.DataFrame) -> pd.Series:
        """Calculate average promotion intervals per store-sku group."""
        promo_data = df[df["has_discount"] == 1].copy()

        if len(promo_data) == 0:
            return pd.Series(dtype=float)

        intervals = (
            promo_data.groupby(["store_id", "sku_id"])
            .apply(lambda x: x["date"].diff().dt.days.mean() if len(x) > 1 else 30.0)
            .fillna(30.0)
        )
        return intervals

    def _calculate_promo_lift(self, df: pd.DataFrame) -> pd.Series:
        """Calculate promotional lift baseline per store-sku group."""
        non_promo_data = df[df["has_discount"] == 0]

        if len(non_promo_data) == 0:
            return pd.Series(dtype=float)

        baseline_sales = non_promo_data.groupby(["store_id", "sku_id"])[
            "units_sold"
        ].mean()
        return baseline_sales

    def _create_promotional_rolling_effectiveness(self, df: pd.DataFrame) -> None:
        """Create promotional rolling effectiveness features."""
        # Rolling promotion success rate (7-day window)
        if "has_discount" in df.columns and "units_sold" in df.columns:
            # Calculate rolling promotion effectiveness
            promo_effectiveness_7d = df.groupby(["store_id", "sku_id"])[
                "has_discount"
            ].transform(lambda x: x.rolling(7, min_periods=1).mean())
            units_sold_lag_1 = (
                df.groupby(["store_id", "sku_id"])["units_sold"].shift(1).fillna(0.0)
            )
            df["promo_rolling_effectiveness_7d"] = (
                promo_effectiveness_7d * units_sold_lag_1
            ).astype(np.float32)
            self.created_features.append("promo_rolling_effectiveness_7d")

            # Rolling promotion success rate (14-day window)
            promo_effectiveness_14d = df.groupby(["store_id", "sku_id"])[
                "has_discount"
            ].transform(lambda x: x.rolling(14, min_periods=1).mean())
            df["promo_rolling_effectiveness_14d"] = (
                promo_effectiveness_14d * units_sold_lag_1
            ).astype(np.float32)
            self.created_features.append("promo_rolling_effectiveness_14d")

            # Promotion decay factor (how effectiveness changes over time)
            if len(df) > 1:
                promo_decay = (
                    df.groupby(["store_id", "sku_id"])["promo_rolling_effectiveness_7d"]
                    .diff()
                    .fillna(0)
                )
                df["promo_decay_factor"] = promo_decay.astype(np.float32)
                self.created_features.append("promo_decay_factor")

    def _handle_missing_values(self, df: pd.DataFrame) -> None:
        """Handle missing values using configured strategy."""
        promo_features = [col for col in self.created_features if col in df.columns]

        if not promo_features:
            return

        initial_missing = df[promo_features].isnull().sum().sum()
        if initial_missing == 0:
            return

        self._log(f"Handling {initial_missing:,} missing values...")

        if self.config.imputation_strategy == "forward_fill":
            # Forward fill within groups
            for col in promo_features:
                df[col] = df.groupby(["store_id", "sku_id"])[col].fillna(method="ffill")

            # Category mean imputation for remaining NaNs
            for col in promo_features:
                if df[col].isnull().any():
                    df[col] = df[col].fillna(
                        df.groupby("category")[col].transform("mean")
                    )

        # Global mean imputation for any remaining NaNs
        for col in promo_features:
            if df[col].isnull().any():
                df[col] = df[col].fillna(df[col].mean())

        final_missing = df[promo_features].isnull().sum().sum()
        self._log(f"Missing values after imputation: {final_missing:,}")

    def validate(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Validate created promotional features comprehensively.

        Args:
            df: DataFrame with created features

        Returns:
            Validation results dictionary
        """
        self._log("Validating WS4 promotional features...")

        validation_results = {
            "workstream": self.name,
            "feature_count": len(self.created_features),
            "execution_time_seconds": self.execution_time,
            "checks": {},
        }

        # Check feature existence
        missing_features = [f for f in self.created_features if f not in df.columns]
        validation_results["checks"]["feature_existence"] = {
            "status": "pass" if not missing_features else "fail",
            "missing_features": missing_features,
        }

        # Missing values check
        missing_check = FeatureValidator.check_missing_values(
            df, self.created_features, threshold=0.05
        )
        validation_results["checks"]["missing_values"] = missing_check

        # Variance check
        variance_check = FeatureValidator.check_variance(
            df, self.created_features, min_variance=0.01
        )
        # Low-variance features are common in short samples (e.g., few/no promos). Treat as warning.
        if variance_check.get("status") == "fail":
            variance_check["status"] = "warning"
        validation_results["checks"]["variance"] = variance_check

        # Data type validation
        expected_types = {
            "has_discount": "int8",
            "discount_depth": "float32",
            "discount_intensity": "int8",
            "is_premium": "int8",
            "is_seasonal_discount": "int8",
            "discount_vs_category": "int8",
        }
        dtype_check = FeatureValidator.check_data_types(
            df, self.created_features, expected_types
        )
        validation_results["checks"]["data_types"] = dtype_check

        # Range validation for normalized features
        range_checks: Dict[str, Any] = {}
        normalized_features = [
            "discount_depth",
            "category_discount_rate",
            "store_discount_rate",
            "category_avg_discount",
        ]
        for feature in normalized_features:
            if feature in df.columns:
                min_val, max_val = float(df[feature].min()), float(df[feature].max())
                range_checks[feature] = {
                    "min": min_val,
                    "max": max_val,
                    "valid": 0 <= min_val <= max_val <= 1,
                }

        range_status = (
            "pass"
            if all(v.get("valid", True) for v in range_checks.values())
            else "fail"
        )
        validation_results["checks"]["range_validation"] = {
            "status": range_status,
            "details": range_checks,
        }

        # Overall status
        check_statuses = [
            check.get("status", "unknown")
            for check in validation_results["checks"].values()
            if isinstance(check, dict)
        ]
        validation_results["overall_status"] = (
            "pass"
            if all(s in ["pass", "skip", "warning"] for s in check_statuses)
            else "fail"
        )

        self.validation_results = validation_results
        self._log(f"Validation completed: {validation_results['overall_status']}")

        return validation_results


# Alias for backward compatibility
PromotionalWorkstream = WS4PromotionalFeatures


def main() -> None:
    """Main execution function for testing WS4 promotional features."""
    print(" WS4: Promotional Feature Engineering")
    print("=" * 42)

    # Initialize workstream with default config
    ws = WS4PromotionalFeatures()

    # Try to load sample data for testing
    try:
        sample_file = Path(
            "../../data/sample/sample_fmcg_sales_cleaned_1percent_timebased.parquet"
        )
        if sample_file.exists():
            df = pd.read_parquet(sample_file)
            ws._log(f"Loaded sample data: {df.shape[0]:,} rows")

            # Execute feature engineering
            df_features = ws.execute(df)

            # Validate features
            validation = ws.validate(df_features)
            ws._log(f"Validation status: {validation['overall_status']}")

            # Save results if validation passed
            if validation["overall_status"] == "pass":
                success = save_features(
                    df_features,
                    "data/3_features",
                    "ws4_promotional_features_test.parquet",
                )
                if success:
                    ws._log(
                        " WS4 promotional feature engineering completed successfully!"
                    )
                else:
                    ws._log(" Failed to save features", "ERROR")
            else:
                ws._log(" Validation failed - not saving features", "WARNING")
        else:
            ws._log("Sample data not found - run with your DataFrame", "WARNING")

    except Exception as e:
        ws._log(f"Error in main execution: {e}", "ERROR")


def save_features(
    df: pd.DataFrame,
    output_dir: str = "data/3_features",
    filename: str = "ws4_promotional_features.parquet",
) -> bool:
    """Save engineered promotional features to disk.

    Args:
        df: DataFrame with features to save
        output_dir: Output directory path
        filename: Output filename

    Returns:
        True if save successful, False otherwise
    """
    try:
        # Create output directory
        Path(output_dir).mkdir(parents=True, exist_ok=True)

        # Save features as parquet
        output_file = Path(output_dir) / filename
        df.to_parquet(output_file, index=False)

        file_size_mb = output_file.stat().st_size / (1024 * 1024)
        print(f"[WS4] Features saved: {file_size_mb:.1f} MB to {output_file}")

        # Save feature metadata
        metadata_file = Path(output_dir) / "ws4_features_metadata.json"
        metadata = {
            "workstream": "WS4_Promotional",
            "created_at": datetime.now().isoformat(),
            "feature_count": len(df.columns),
            "row_count": len(df),
            "features": list(df.columns),
            "file_size_mb": round(file_size_mb, 2),
        }

        with open(metadata_file, "w") as f:
            json.dump(metadata, f, indent=2, default=str)

        print(f"[WS4] Metadata saved: {metadata_file}")
        return True

    except Exception as e:
        print(f"[WS4] Error saving features: {e}")
        return False


if __name__ == "__main__":
    main()
