"""
WS5: Interaction Feature Engineering

This module creates interaction features (feature crosses) to capture non-linear relationships
and domain-specific patterns for FMCG sales forecasting.

WORKSTREAM 5: Interaction Features
Expected output: 12-15 features after selection
"""

import time
import warnings
from datetime import datetime
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")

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

    def _log(self, message: str, level: str = "INFO") -> None:
        """Log messages with timestamp and workstream name."""
        timestamp = datetime.now().strftime("%H:%M:%S")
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
            "total_missing": int(total_missing),
            "missing_percentage": float(missing_pct),
            "features_with_missing": missing_counts[missing_counts > 0].to_dict(),
            "status": "pass" if missing_pct < 0.05 else "fail",
        }

    @staticmethod
    def check_variance(df: pd.DataFrame, features: List[str]) -> Dict[str, Any]:
        """Check feature variance."""
        variances = df[features].var()
        zero_variance = variances[variances == 0].index.tolist()

        return {
            "zero_variance_features": zero_variance,
            "status": "pass" if len(zero_variance) == 0 else "fail",
        }


class InteractionWorkstream(BaseWorkstream):
    """Interaction feature engineering workstream."""

    def __init__(self):
        super().__init__(
            name="WS5_Interaction",
            priority=5,
            description="Feature crosses and interactions for non-linear patterns",
        )

        # Configuration constants
        self.selected_features: List[str] = []
        self.target_column = "units_sold"

    def execute(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create interaction features with dimensionality reduction."""
        self.start_time = datetime.now()
        df = df.copy()

        self._log("Starting interaction feature engineering...")
        self._log(f"Input shape: {df.shape[0]:,} rows x {df.shape[1]} columns")

        # Create all interaction categories
        start_time = time.time()

        # 1. Temporal × Promotional (4 features)
        self._create_temporal_promo_interactions(df)

        # 2. Price × Demand (3 features)
        self._create_price_demand_interactions(df)

        # 3. Stock × Sales (3 features)
        self._create_stock_sales_interactions(df)

        # 4. Category × Context (4 features)
        self._create_category_context_interactions(df)

        # 5. Seasonal × Price interactions (4 features) - NEW
        self._create_seasonal_price_interactions(df)

        # 6. Advanced Momentum & Ratio Features (Plan Phase 3)
        self._create_advanced_momentum_features(df)

        # 7. Polynomial features (3 features)
        self._create_polynomial_features(df)

        # 8. Ratio features (3 features)
        self._create_ratio_features(df)

        creation_time = time.time() - start_time
        self._log(
            f"Created {len(self.created_features)} interaction features in {creation_time:.2f}s"
        )

        # 9. Feature selection (temporarily disabled due to index issues)
        # self._select_interactions(df)

        # For now, just keep all successfully created features
        self.selected_features = self.created_features.copy()
        self._log(
            f"Skipping feature selection, keeping {len(self.selected_features)} features"
        )

        self.execution_time = time.time() - start_time
        self._log(f"Interaction features completed in {self.execution_time:.2f}s")
        self._log(f"Selected {len(self.selected_features)} final features")

        return df

    def _create_advanced_momentum_features(self, df: pd.DataFrame) -> None:
        """Create advanced momentum and ratio features for R² optimization."""
        self._log("Creating advanced momentum features...")

        # Demand momentum: (Lag7 - Lag14) / Lag14
        if "units_sold_lag_7" in df.columns and "units_sold_lag_14" in df.columns:
            df["demand_momentum_7_14"] = (
                df["units_sold_lag_7"] - df["units_sold_lag_14"]
            ) / (df["units_sold_lag_14"] + 1)
            self.created_features.append("demand_momentum_7_14")

        # Stock velocity: Lag7 / Stock
        if "units_sold_lag_7" in df.columns and "stock_on_hand" in df.columns:
            df["stock_turnover_velocity"] = df["units_sold_lag_7"] / (
                df["stock_on_hand"] + 1
            )
            self.created_features.append("stock_turnover_velocity")

        # Price sensitivity: Price * Discount
        if "list_price" in df.columns and "discount_pct" in df.columns:
            df["price_sensitivity_interaction"] = df["list_price"] * df["discount_pct"]
            self.created_features.append("price_sensitivity_interaction")

        # Store-SKU vs Avg: Lag7 / SKU Mean
        if "units_sold_lag_7" in df.columns and "sku_mean_sales_7d" in df.columns:
            df["store_sku_performance_ratio"] = df["units_sold_lag_7"] / (
                df["sku_mean_sales_7d"] + 1
            )
            self.created_features.append("store_sku_performance_ratio")

    def _create_temporal_promo_interactions(self, df: pd.DataFrame) -> None:
        """Create temporal × promotional interactions (4 features)."""
        self._log("Creating temporal × promotional interactions...")

        # Discount effectiveness by day of week
        if "discount_depth" in df.columns and "day_of_week" in df.columns:
            df["discount_dow_interaction"] = df["discount_depth"] * df["day_of_week"]
            self.created_features.append("discount_dow_interaction")

        # Weekend × Has discount (using promo_flag)
        if "is_weekend" in df.columns and "promo_flag" in df.columns:
            df["weekend_discount"] = df["is_weekend"] * df["promo_flag"]
            self.created_features.append("weekend_discount")

        # Holiday × Discount depth (using is_holiday from WS3)
        if "is_holiday" in df.columns and "discount_pct" in df.columns:
            df["holiday_discount_interaction"] = df["is_holiday"] * df["discount_pct"]
            self.created_features.append("holiday_discount_interaction")

        # Month end × Price level (using list_price)
        if "is_month_end" in df.columns and "list_price" in df.columns:
            df["month_end_price_interaction"] = df["is_month_end"] * df["list_price"]
            self.created_features.append("month_end_price_interaction")

        # Seasonal × Promotion
        if "is_peak_season" in df.columns and "promo_flag" in df.columns:
            df["seasonal_promo_interaction"] = df["is_peak_season"] * df["promo_flag"]
            self.created_features.append("seasonal_promo_interaction")

    def _create_price_demand_interactions(self, df: pd.DataFrame) -> None:
        """Create price × demand interactions (3 features)."""
        self._log("Creating price × demand interactions...")

        # Price × Lag sales (using list_price and lag features)
        if "list_price" in df.columns and "units_sold_lag_7" in df.columns:
            df["price_lag_interaction"] = df["list_price"] * df["units_sold_lag_7"]
            self.created_features.append("price_lag_interaction")

        # Discount × Historical demand (using discount_pct and rolling means)
        if "discount_pct" in df.columns and "units_sold_rolling_mean_30" in df.columns:
            df["discount_demand_interaction"] = (
                df["discount_pct"] * df["units_sold_rolling_mean_30"]
            )
            self.created_features.append("discount_demand_interaction")

        # Price elasticity proxy (price × recent sales change)
        if "list_price" in df.columns and "units_sold_pct_change_7" in df.columns:
            df["price_elasticity_proxy"] = (
                df["list_price"] * df["units_sold_pct_change_7"]
            )
            self.created_features.append("price_elasticity_proxy")

    def _create_stock_sales_interactions(self, df: pd.DataFrame) -> None:
        """Create stock × sales interactions (3 features)."""
        self._log("Creating stock × sales interactions...")

        # Stock level × Recent sales (using stock_on_hand and lag)
        if "stock_on_hand" in df.columns and "units_sold_lag_1" in df.columns:
            df["stock_recent_sales"] = df["stock_on_hand"] * df["units_sold_lag_1"]
            self.created_features.append("stock_recent_sales")

        # Stock velocity × Rolling demand (using stock_velocity and rolling mean)
        if "stock_velocity" in df.columns and "units_sold_rolling_mean_7" in df.columns:
            df["velocity_demand_interaction"] = (
                df["stock_velocity"] * df["units_sold_rolling_mean_7"]
            )
            self.created_features.append("velocity_demand_interaction")

        # Stock change × Sales change (momentum interaction)
        if (
            "stock_change_rate" in df.columns
            and "units_sold_pct_change_1" in df.columns
        ):
            df["stock_sales_momentum"] = (
                df["stock_change_rate"] * df["units_sold_pct_change_1"]
            )
            self.created_features.append("stock_sales_momentum")

    def _create_category_context_interactions(self, df: pd.DataFrame) -> None:
        """Create category × context interactions (4 features)."""
        self._log("Creating category × context interactions...")

        # Store × SKU category interaction (using available ranking features)
        if "store_rank_by_sales" in df.columns and "category" in df.columns:
            # Avoid length mismatch by using simple multiplication
            df["store_category_performance"] = (
                df["store_rank_by_sales"] * df["units_sold"]
            )
            self.created_features.append("store_category_performance")

        # Category × Seasonal interaction
        if "seasonal_index" in df.columns:
            df["category_season_interaction"] = df["seasonal_index"] * df["units_sold"]
            self.created_features.append("category_season_interaction")

        # Temporarily disable problematic interactions to fix groupby issues
        # SKU × Channel interaction - causing length mismatch issues
        # if 'channel' in df.columns:
        #     try:
        #         channel_means = df.groupby('channel')['units_sold'].mean().reset_index()
        #         channel_means.columns = ['channel', 'channel_mean_sales']
        #         df = df.merge(channel_means, on='channel', how='left')
        #         df['sku_channel_performance'] = df['channel_mean_sales']
        #         self.created_features.append('sku_channel_performance')
        #     except Exception as e:
        #         self._log(f"Warning: Could not create sku_channel_performance: {e}")

        # Brand × Store type interaction - causing length mismatch issues
        # if 'brand' in df.columns:
        #     try:
        #         brand_means = df.groupby('brand')['units_sold'].mean().reset_index()
        #         brand_means.columns = ['brand', 'brand_mean_sales']
        #         df = df.merge(brand_means, on='brand', how='left')
        #         df['brand_store_popularity'] = df['brand_mean_sales']
        #         self.created_features.append('brand_store_popularity')
        #     except Exception as e:
        #         self._log(f"Warning: Could not create brand_store_popularity: {e}")

        # Category × Season interaction (using numeric features only)
        category_agg_cols = [
            col
            for col in df.columns
            if col.startswith("category_") and col.endswith(("_7d", "_14d", "_28d"))
        ]
        season_cols = [
            col
            for col in df.columns
            if ("season" in col.lower() and df[col].dtype in ["int64", "float64"])
        ]

        # Temporarily disable category_season_interaction to fix index issues
        # try:
        #     if category_agg_cols and season_cols:
        #         # Use first category agg and numeric season columns found
        #         cat_agg_col = category_agg_cols[0]
        #         season_col = season_cols[0] if season_cols else None

        #         if season_col:
        #             df['category_season_interaction'] = df[cat_agg_col] * df[season_col]
        #             self.created_features.append('category_season_interaction')
        # except Exception as e:
        #     self._log(f"Warning: Could not create category_season_interaction: {e}")

    def _create_seasonal_price_interactions(self, df: pd.DataFrame) -> None:
        """Create seasonal × price interactions as requested (4 features)."""
        self._log("Creating seasonal × price interactions...")

        # Price × Holiday interaction (price elasticity on holidays)
        if "list_price" in df.columns and "is_holiday" in df.columns:
            df["price_holiday_interaction"] = df["list_price"] * df["is_holiday"]
            self.created_features.append("price_holiday_interaction")

        # Discount × Weekend interaction (weekend promotions)
        if "discount_depth" in df.columns and "is_weekend" in df.columns:
            df["discount_weekend_interaction"] = df["discount_depth"] * df["is_weekend"]
            self.created_features.append("discount_weekend_interaction")

        # Price × Seasonal period (seasonal pricing strategy)
        if "list_price" in df.columns and "is_seasonal_discount" in df.columns:
            df["price_seasonal_interaction"] = (
                df["list_price"] * df["is_seasonal_discount"]
            )
            self.created_features.append("price_seasonal_interaction")

        # Discount effectiveness × day type (weekday vs weekend)
        if "discount_depth" in df.columns and "is_weekday" in df.columns:
            df["discount_weekday_effectiveness"] = (
                df["discount_depth"] * df["is_weekday"]
            )
            self.created_features.append("discount_weekday_effectiveness")

        self._log(
            f"Created {len([f for f in self.created_features if 'holiday' in f or 'weekend' in f or 'seasonal' in f])} seasonal × price features"
        )

    def _create_polynomial_features(self, df: pd.DataFrame) -> None:
        """Create polynomial features (3 features)."""
        self._log("Creating polynomial features...")

        # Price squared (for non-linear price effect)
        if "price" in df.columns:
            df["price_squared"] = df["price"] ** 2
            self.created_features.append("price_squared")

        # Lag sales squared (for momentum)
        if "units_sold_lag_1d" in df.columns:
            df["lag_1d_squared"] = df["units_sold_lag_1d"] ** 2
            self.created_features.append("lag_1d_squared")

        # Discount depth squared (diminishing returns)
        if "discount_depth" in df.columns:
            df["discount_depth_squared"] = df["discount_depth"] ** 2
            self.created_features.append("discount_depth_squared")

    def _create_ratio_features(self, df: pd.DataFrame) -> None:
        """Create ratio features (3 features)."""
        self._log("Creating ratio features...")

        # Sales momentum ratio
        if "units_sold_lag_1d" in df.columns and "units_sold_lag_7d" in df.columns:
            df["sales_momentum_ratio"] = df["units_sold_lag_1d"] / (
                df["units_sold_lag_7d"] + 1
            )
            self.created_features.append("sales_momentum_ratio")

        # Price-discount ratio
        if "discounted_price" in df.columns and "price" in df.columns:
            df["price_discount_ratio"] = df["discounted_price"] / (df["price"] + 1)
            self.created_features.append("price_discount_ratio")

        # Store-category performance ratio
        if (
            "store_total_sales_7d" in df.columns
            and "category_total_sales_7d" in df.columns
        ):
            df["store_category_performance"] = df["store_total_sales_7d"] / (
                df["category_total_sales_7d"] + 1
            )
            self.created_features.append("store_category_performance")

    def _select_interactions(self, df: pd.DataFrame) -> None:
        """Apply dimensionality reduction to select 12-15 most important interactions."""
        from sklearn.feature_selection import VarianceThreshold

        self._log("Applying feature selection...")

        # Filter to only existing features to avoid index errors
        existing_features = [f for f in self.created_features if f in df.columns]
        self._log(
            f"Selecting from {len(existing_features)} existing features out of {len(self.created_features)} created"
        )

        if len(existing_features) == 0:
            self._log("No interaction features to select from")
            return

        # Remove inf/NaN values only for existing features
        df[existing_features] = df[existing_features].replace([np.inf, -np.inf], np.nan)
        df[existing_features] = df[existing_features].fillna(0)

        # 1. Remove low-variance features
        if len(existing_features) > 0:
            selector = VarianceThreshold(threshold=0.01)
            try:
                selected_data = selector.fit_transform(df[existing_features])
                selected_mask = selector.get_support()
                selected_features = [
                    feat
                    for feat, selected in zip(existing_features, selected_mask, strict=False)
                    if selected
                ]
                self.created_features = (
                    selected_features  # Update to only selected existing features
                )
                self._log(
                    f"After variance threshold: {len(self.created_features)} features"
                )
            except:
                self._log("Variance threshold failed, keeping all features")

        # 2. Remove highly correlated features (>0.95)
        if len(self.created_features) > 1:
            correlation_matrix = df[self.created_features].corr().abs()
            upper = correlation_matrix.where(
                np.triu(np.ones(correlation_matrix.shape), k=1).astype(bool)
            )
            to_drop = [column for column in upper.columns if any(upper[column] > 0.95)]
            df.drop(columns=to_drop, inplace=True, errors="ignore")
            self.created_features = [
                f for f in self.created_features if f not in to_drop
            ]
            self._log(
                f"After correlation filtering: {len(self.created_features)} features"
            )

        # 3. Keep only top K by correlation with target
        if len(self.created_features) > 15 and self.target_column in df.columns:
            correlations = (
                df[self.created_features].corrwith(df[self.target_column]).abs()
            )
            top_k_features = correlations.nlargest(15).index.tolist()
            self.selected_features = top_k_features
            self._log("Selected top 15 features by target correlation")
        else:
            self.selected_features = self.created_features.copy()

        # Keep only selected features in dataframe
        features_to_drop = [
            f for f in self.created_features if f not in self.selected_features
        ]
        if features_to_drop:
            df.drop(columns=features_to_drop, inplace=True, errors="ignore")

    def validate(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Validate the created interaction features."""
        self._log("Validating interaction features...")

        validation_results = {
            "workstream": self.name,
            "created_features": len(self.selected_features),
            "expected_range": "12-15",
            "features_in_range": 12 <= len(self.selected_features) <= 15,
            "feature_names": self.selected_features,
            "execution_time": self.execution_time,
            "timestamp": datetime.now().isoformat(),
        }

        # Check for missing values
        if self.selected_features:
            missing_check = FeatureValidator.check_missing_values(
                df, self.selected_features
            )
            validation_results["missing_values"] = missing_check

        # Check for infinite values
        inf_counts = {}
        for feature in self.selected_features:
            if feature in df.columns:
                inf_count = df[feature].isin([np.inf, -np.inf]).sum()
                if inf_count > 0:
                    inf_counts[feature] = int(inf_count)

        validation_results["infinite_values"] = inf_counts
        validation_results["status"] = "pass" if len(inf_counts) == 0 else "fail"

        return validation_results
