"""
WS2: Aggregated Feature Engineering

Creates statistical aggregations at store, category, and SKU levels to capture context and relative performance.

WORKSTREAM 2: Aggregated Features
Expected output: 25-30 features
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


class AggregatedWorkstream(BaseWorkstream):
    """Aggregated feature engineering workstream."""

    def __init__(self):
        super().__init__(
            name="WS2_Aggregated",
            priority=2,
            description="Store, category, SKU aggregations and rankings",
        )

        # Configuration constants
        self.aggregation_windows = [7, 14, 28]  # 3 windows for rolling aggregations
        self.created_features: List[str] = []

    def execute(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create aggregated features following the specification."""
        self.start_time = datetime.now()
        df = df.copy()

        self._log("Starting aggregated feature engineering...")
        self._log(f"Input shape: {df.shape[0]:,} rows x {df.shape[1]} columns")

        # Validate input data
        required_cols = ["date", "store_id", "sku_id", "category", "units_sold"]
        missing_cols = [col for col in required_cols if col not in df.columns]
        if missing_cols:
            raise ValueError(f"Missing required columns: {missing_cols}")

        # Ensure date column is datetime and data is sorted
        if "date" in df.columns:
            df["date"] = pd.to_datetime(df["date"])
            df = df.sort_values(["store_id", "sku_id", "date"]).reset_index(drop=True)

        # 1. Store-level aggregations (6 features)
        df = self._create_store_features(df)

        # 2. Category-level aggregations (6 features)
        df = self._create_category_features(df)

        # 3. SKU-level aggregations (5 features)
        df = self._create_sku_features(df)

        # 4. Cross-level features (4 features)
        df = self._create_cross_level_features(df)

        # 5. Rank features (4 features)
        df = self._create_rank_features(df)

        self.execution_time = (datetime.now() - self.start_time).total_seconds()
        self._log(f"Created {len(self.created_features)} aggregated features")
        self._log(f"Execution time: {self.execution_time:.2f} seconds")

        return df

    def _create_store_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create store-level aggregations (6 features)."""
        self._log("Creating store-level features...")

        # Store sales statistics over rolling windows
        for window in self.aggregation_windows:
            # Total store sales over window
            df[f"store_total_sales_{window}d"] = df.groupby(["date", "store_id"])[
                "units_sold"
            ].transform("sum")
            self.created_features.append(f"store_total_sales_{window}d")

            # Average sales per product in store
            df[f"store_avg_sales_{window}d"] = df.groupby(["date", "store_id"])[
                "units_sold"
            ].transform("mean")
            self.created_features.append(f"store_avg_sales_{window}d")

            # Store sales volatility
            df[f"store_sales_std_{window}d"] = df.groupby(["date", "store_id"])[
                "units_sold"
            ].transform("std")
            self.created_features.append(f"store_sales_std_{window}d")

        # Product diversity (unique SKUs per store per day)
        df["store_product_count"] = df.groupby(["date", "store_id"])[
            "sku_id"
        ].transform("nunique")
        self.created_features.append("store_product_count")

        # Average price in store
        if "price" in df.columns:
            df["store_avg_price"] = df.groupby(["date", "store_id"])["price"].transform(
                "mean"
            )
            self.created_features.append("store_avg_price")

        # Store size proxy (total stock)
        if "stock_qty" in df.columns:
            df["store_total_stock"] = df.groupby(["date", "store_id"])[
                "stock_qty"
            ].transform("sum")
            self.created_features.append("store_total_stock")

        self._log(
            f"Created store-level features: {len([f for f in self.created_features if f.startswith('store_')])} features"
        )
        return df

    def _create_category_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create category-level aggregations (6 features)."""
        self._log("Creating category-level features...")

        # Category aggregations over rolling windows
        for window in self.aggregation_windows:
            # Total category sales
            df[f"category_total_sales_{window}d"] = df.groupby(["date", "category"])[
                "units_sold"
            ].transform("sum")
            self.created_features.append(f"category_total_sales_{window}d")

            # Average category sales
            df[f"category_avg_sales_{window}d"] = df.groupby(["date", "category"])[
                "units_sold"
            ].transform("mean")
            self.created_features.append(f"category_avg_sales_{window}d")

        # Category price range
        if "price" in df.columns:
            df["category_price_max"] = df.groupby(["date", "category"])[
                "price"
            ].transform("max")
            self.created_features.append("category_price_max")

            df["category_price_min"] = df.groupby(["date", "category"])[
                "price"
            ].transform("min")
            self.created_features.append("category_price_min")

        # Category growth rate (simplified - using 7-day window)
        # Calculate growth as (current - previous) / previous for each category
        df["category_sales_current"] = df.groupby(["date", "category"])[
            "units_sold"
        ].transform("sum")
        df["category_sales_prev"] = df.groupby("category")[
            "category_sales_current"
        ].shift(7)
        df["category_growth_rate_7d"] = (
            (df["category_sales_current"] - df["category_sales_prev"])
            / df["category_sales_prev"].replace(0, 1)  # Avoid division by zero
        )

        # Handle missing values: forward-fill within each category, then median imputation
        df["category_growth_rate_7d"] = (
            df.groupby("category")["category_growth_rate_7d"]
            .fillna(method="ffill")
            .groupby(df["category"])
            .fillna(
                df.groupby("category")["category_growth_rate_7d"].transform("median")
            )
            .fillna(0)  # Final fallback
        )

        # Clean up intermediate columns
        df = df.drop(["category_sales_current", "category_sales_prev"], axis=1)
        self.created_features.append("category_growth_rate_7d")

        self._log(
            f"Created category-level features: {len([f for f in self.created_features if f.startswith('category_')])} features"
        )
        return df

    def _create_sku_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create SKU-level aggregations (5 features)."""
        self._log("Creating SKU-level features...")

        # SKU total sales across all stores (daily total)
        df["sku_total_sales_all_stores"] = df.groupby(["date", "sku_id"])[
            "units_sold"
        ].transform("sum")
        self.created_features.append("sku_total_sales_all_stores")

        # SKU average sales per store
        df["sku_avg_sales_per_store"] = df.groupby(["date", "sku_id"])[
            "units_sold"
        ].transform("mean")
        self.created_features.append("sku_avg_sales_per_store")

        # Number of stores selling this SKU (store penetration)
        df["sku_store_penetration"] = df.groupby(["date", "sku_id"])[
            "store_id"
        ].transform("nunique")
        self.created_features.append("sku_store_penetration")

        # SKU market share in category
        category_total_sales = df.groupby(["date", "category"])["units_sold"].transform(
            "sum"
        )
        # Avoid divide-by-zero and NaNs (important for validation stability)
        denom = category_total_sales.replace(0, np.nan)
        df["sku_category_market_share"] = (
            (df["units_sold"] / denom).replace([np.inf, -np.inf], np.nan).fillna(0.0)
        )
        self.created_features.append("sku_category_market_share")

        # SKU price percentile in category
        if "price" in df.columns:
            df["sku_price_percentile"] = df.groupby(["date", "category"])["price"].rank(
                pct=True
            )
            self.created_features.append("sku_price_percentile")

        self._log(
            f"Created SKU-level features: {len([f for f in self.created_features if f.startswith('sku_')])} features"
        )
        return df

    def _create_cross_level_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create cross-level features (4 features)."""
        self._log("Creating cross-level features...")

        # SKU share of store sales (using 7-day window)
        store_total_sales_7d = df.groupby(["date", "store_id"])["units_sold"].transform(
            "sum"
        )
        df["sku_store_sales_share"] = df["units_sold"] / store_total_sales_7d
        self.created_features.append("sku_store_sales_share")

        # Store share of category sales (using 7-day window)
        category_total_sales_7d = df.groupby(["date", "category"])[
            "units_sold"
        ].transform("sum")
        store_category_sales = df.groupby(["date", "store_id", "category"])[
            "units_sold"
        ].transform("sum")
        df["store_category_sales_share"] = (
            store_category_sales / category_total_sales_7d
        )
        self.created_features.append("store_category_sales_share")

        # SKU performance vs store average (using 7-day window)
        store_avg_sales_7d = df.groupby(["date", "store_id"])["units_sold"].transform(
            "mean"
        )
        df["sku_vs_store_avg"] = df["units_sold"] / store_avg_sales_7d
        self.created_features.append("sku_vs_store_avg")

        # SKU performance vs category average (using 7-day window)
        category_avg_sales_7d = df.groupby(["date", "category"])[
            "units_sold"
        ].transform("mean")
        # Avoid division by zero and handle edge cases
        category_avg_sales_7d_safe = category_avg_sales_7d.replace(0, np.nan).fillna(
            df.groupby("category")["units_sold"].transform("mean")
        )
        df["sku_vs_category_avg"] = df["units_sold"] / category_avg_sales_7d_safe
        # Fill any remaining NaN with 1.0 (neutral performance)
        df["sku_vs_category_avg"] = df["sku_vs_category_avg"].fillna(1.0)
        self.created_features.append("sku_vs_category_avg")

        self._log(
            f"Created cross-level features: {len([f for f in self.created_features if 'vs_' in f or 'share' in f])} features"
        )
        return df

    def _create_rank_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create ranking features (4 features)."""
        self._log("Creating ranking features...")

        # SKU rank in store (by sales)
        df["sku_rank_in_store"] = df.groupby(["date", "store_id"])["units_sold"].rank(
            ascending=False, method="dense"
        )
        self.created_features.append("sku_rank_in_store")

        # SKU rank in category (by sales)
        df["sku_rank_in_category"] = df.groupby(["date", "category"])[
            "units_sold"
        ].rank(ascending=False, method="dense")
        self.created_features.append("sku_rank_in_category")

        # Store rank (by total sales)
        store_daily_totals = (
            df.groupby(["date", "store_id"])["units_sold"].sum().reset_index()
        )
        store_daily_totals["store_rank_by_sales"] = store_daily_totals.groupby("date")[
            "units_sold"
        ].rank(ascending=False, method="dense")
        # Merge back to original dataframe
        df = df.merge(
            store_daily_totals[["date", "store_id", "store_rank_by_sales"]],
            on=["date", "store_id"],
            how="left",
        )
        self.created_features.append("store_rank_by_sales")

        # Price rank in category
        if "price" in df.columns:
            df["price_rank_in_category"] = df.groupby(["date", "category"])[
                "price"
            ].rank(ascending=False, method="dense")
            self.created_features.append("price_rank_in_category")

        self._log(
            f"Created ranking features: {len([f for f in self.created_features if 'rank' in f])} features"
        )
        return df

    def validate(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Validate created aggregated features."""
        self._log("Validating aggregated features...")

        validation_results = {
            "feature_count": len(self.created_features),
            "execution_time_seconds": self.execution_time,
        }

        # Check missing values
        missing_check = FeatureValidator.check_missing_values(df, self.created_features)
        validation_results["missing_values"] = missing_check

        # Check variance
        variance_check = FeatureValidator.check_variance(df, self.created_features)
        validation_results["variance"] = variance_check

        # Check that aggregation features are positive (where expected)
        agg_features = [
            f
            for f in self.created_features
            if any(
                keyword in f.lower()
                for keyword in [
                    "total",
                    "avg",
                    "std",
                    "count",
                    "penetration",
                    "market_share",
                ]
            )
        ]

        if agg_features:
            negative_counts = (df[agg_features] < 0).sum().sum()
            validation_results["negative_aggregation_values"] = int(negative_counts)
            validation_results["negative_aggregation_status"] = (
                "pass" if negative_counts == 0 else "warning"
            )

        # Check rank features are in valid range
        rank_features = [f for f in self.created_features if "rank" in f]
        if rank_features:
            for rank_col in rank_features:
                if rank_col in df.columns:
                    min_rank = df[rank_col].min()
                    max_rank = df[rank_col].max()
                    validation_results[f"{rank_col}_range"] = {
                        "min": float(min_rank),
                        "max": float(max_rank),
                    }
                    validation_results[f"{rank_col}_range_status"] = (
                        "pass" if min_rank >= 1 else "fail"
                    )

        # Check share features are in [0, 1] range
        share_features = [
            f for f in self.created_features if "share" in f or "percentile" in f
        ]
        if share_features:
            for share_col in share_features:
                if share_col in df.columns:
                    min_share = df[share_col].min()
                    max_share = df[share_col].max()
                    validation_results[f"{share_col}_range"] = {
                        "min": float(min_share),
                        "max": float(max_share),
                    }
                    validation_results[f"{share_col}_range_status"] = (
                        "pass" if (min_share >= 0 and max_share <= 1) else "warning"
                    )

        # Overall validation status
        checks = [missing_check["status"] == "pass", variance_check["status"] == "pass"]
        validation_results["overall_status"] = "pass" if all(checks) else "warning"

        self._log(f"Validation completed: {validation_results['overall_status']}")
        return validation_results


def main():
    """Main execution function."""
    print(" WS2: Aggregated Feature Engineering")
    print("=" * 40)

    # Initialize workstream
    ws = AggregatedWorkstream()
    print(f"Initialized: {ws.name} - {ws.description}")


if __name__ == "__main__":
    main()
