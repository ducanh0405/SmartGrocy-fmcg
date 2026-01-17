"""
Data Aggregator for LLM Insights

Collects data from Forecast, Inventory, and Pricing modules
to create a comprehensive business context.
"""

import logging
from typing import Any, Dict

import pandas as pd

logger = logging.getLogger(__name__)


class InsightDataAggregator:
    """
    Aggregates data from 3 sources: Forecast, Inventory, Pricing
    to create "The Big Picture" for executive decision-making.
    """

    def aggregate_daily_stats(
        self,
        forecast_df: pd.DataFrame,
        inventory_df: pd.DataFrame,
        pricing_df: pd.DataFrame,
    ) -> Dict[str, Any]:
        """
        Aggregate statistics from all modules.

        Args:
            forecast_df: Demand forecasting results
            inventory_df: Inventory status with EOQ/reorder points
            pricing_df: Dynamic pricing recommendations

        Returns:
            Structured context dictionary
        """
        logger.info("Aggregating data from Forecast, Inventory, Pricing...")

        # 1. FINANCIAL PERSPECTIVE (Revenue & Pricing)
        total_revenue_proj = 0.0
        avg_discount = 0.0

        if not forecast_df.empty and not pricing_df.empty:
            # Join forecast with pricing
            merged = forecast_df.merge(
                pricing_df, on="sku_id", how="inner", suffixes=("_forecast", "_pricing")
            )

            if "mean_demand" in merged.columns or "forecast" in merged.columns:
                demand_col = "mean_demand" if "mean_demand" in merged.columns else "forecast"
                price_col = "new_price" if "new_price" in merged.columns else "price"

                if demand_col in merged.columns and price_col in merged.columns:
                    total_revenue_proj = (merged[demand_col] * merged[price_col]).sum()

            # Calculate average discount
            if "new_price" in pricing_df.columns and "old_price" in pricing_df.columns:
                price_change = (
                    1 - pricing_df["new_price"] / pricing_df["old_price"].replace(0, 1)
                )
                avg_discount = price_change.mean() * 100
            elif "discount_pct" in pricing_df.columns:
                avg_discount = pricing_df["discount_pct"].mean()

        # 2. OPERATIONAL PERSPECTIVE (Inventory Health)
        spoilage_risk_items = pd.DataFrame()
        stockout_risk_items = pd.DataFrame()
        spoilage_value = 0.0

        if not inventory_df.empty:
            # Spoilage risk (expiring items)
            if "days_until_expiry" in inventory_df.columns:
                spoilage_risk_items = inventory_df[
                    inventory_df["days_until_expiry"] <= 3
                ]

                if "quantity" in spoilage_risk_items.columns and "cost" in spoilage_risk_items.columns:
                    spoilage_value = (
                        spoilage_risk_items["quantity"] * spoilage_risk_items["cost"]
                    ).sum()

            # Stockout risk (low inventory)
            if "quantity" in inventory_df.columns and "reorder_point" in inventory_df.columns:
                stockout_risk_items = inventory_df[
                    inventory_df["quantity"] < inventory_df["reorder_point"]
                ]
            elif "current_stock" in inventory_df.columns and "safety_stock" in inventory_df.columns:
                # Fallback to safety stock comparison
                stockout_risk_items = inventory_df[
                    inventory_df["current_stock"] < inventory_df["safety_stock"]
                ]

        # 3. MARKET PERSPECTIVE (Forecast Trends)
        top_demand_skus = []
        if not forecast_df.empty:
            demand_col = "mean_demand" if "mean_demand" in forecast_df.columns else "forecast"
            if demand_col in forecast_df.columns and "sku_id" in forecast_df.columns:
                top_demand_skus = (
                    forecast_df.nlargest(5, demand_col)["sku_id"].tolist()
                )

        # Package "The Truth"
        context = {
            "date": pd.Timestamp.now().strftime("%Y-%m-%d"),
            "financial": {
                "projected_revenue": round(total_revenue_proj, 2),
                "avg_discount_rate": round(avg_discount, 2),
                "spoilage_risk_value": round(spoilage_value, 2),
            },
            "operational": {
                "total_skus": len(inventory_df) if not inventory_df.empty else 0,
                "stockout_risk_count": len(stockout_risk_items),
                "critical_skus": (
                    stockout_risk_items["sku_id"].head(5).tolist()
                    if "sku_id" in stockout_risk_items.columns
                    else []
                ),
            },
            "market": {"top_trending_items": top_demand_skus},
        }

        logger.info(
            f"Aggregation complete: {context['operational']['total_skus']} SKUs, "
            f"{context['operational']['stockout_risk_count']} at risk"
        )

        return context
