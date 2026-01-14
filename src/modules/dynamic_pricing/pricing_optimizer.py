"""
Pricing Optimizer

Generates pricing recommendations based on demand forecasts and inventory levels.
"""

import json
import logging
from pathlib import Path
from typing import Dict, Optional

import numpy as np
import pandas as pd


class PricingOptimizer:
    """
    Optimize pricing strategy based on demand and inventory.

    Generates pricing recommendations to maximize revenue while
    considering inventory positions and demand forecasts.
    """

    def __init__(
        self,
        output_dir: str = "data/5_business",
        logger: Optional[logging.Logger] = None,
    ):
        """
        Initialize pricing optimizer.

        Args:
            output_dir: Directory to save pricing recommendations
            logger: Optional logger instance
        """
        self.output_dir = Path(output_dir)
        self.logger = logger or self._setup_logger()

        # Pricing parameters
        self.price_elasticity = -1.5  # Default price elasticity
        self.max_discount_pct = 20.0
        self.max_premium_pct = 10.0

    def _setup_logger(self) -> logging.Logger:
        """Setup default logger."""
        logger = logging.getLogger("PricingOptimizer")
        logger.setLevel(logging.INFO)

        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)

        return logger

    def optimize(
        self,
        forecasts_data: Dict,
        inventory_data: Dict,
        current_prices_df: Optional[pd.DataFrame] = None,
    ) -> Dict:
        """
        Optimize pricing based on demand forecasts and inventory.

        Args:
            forecasts_data: Demand forecasts from forecasting module
            inventory_data: Inventory recommendations from inventory module
            current_prices_df: Current prices (optional)

        Returns:
            Dictionary with pricing recommendations
        """
        self.logger.info("=" * 60)
        self.logger.info("DYNAMIC PRICING OPTIMIZATION - Starting")
        self.logger.info("=" * 60)

        predictions = forecasts_data.get("predictions", [])
        inventory_recs = {
            (rec["store_id"], rec["sku_id"]): rec
            for rec in inventory_data.get("recommendations", [])
        }

        pricing_strategies = []
        summary_stats = {
            "total_price_changes": 0,
            "clearance_count": 0,
            "premium_count": 0,
            "competitive_count": 0,
            "average_price_change_pct": 0.0,
            "expected_revenue_impact": 0.0,
        }

        price_changes = []

        for pred in predictions:
            try:
                store_id = pred.get("store_id")
                sku_id = pred.get("sku_id")
                expected_demand = pred.get("expected_demand", pred.get("q_50", 0))

                # Get inventory recommendation
                inv_rec = inventory_recs.get((store_id, sku_id), {})

                # Get current price (use placeholder if not available)
                if current_prices_df is not None:
                    mask = (current_prices_df["store_id"] == store_id) & (
                        current_prices_df["sku_id"] == sku_id
                    )
                    if mask.any():
                        current_price = current_prices_df.loc[mask, "list_price"].iloc[
                            0
                        ]
                    else:
                        current_price = 10.0  # Default price
                else:
                    current_price = 10.0

                # Determine pricing strategy
                strategy, recommended_price, reason = self._determine_strategy(
                    current_price=current_price,
                    expected_demand=expected_demand,
                    inventory_rec=inv_rec,
                )

                # Calculate price change
                price_change_pct = (
                    (recommended_price - current_price) / current_price
                ) * 100

                # Estimate impact
                demand_impact = self._estimate_demand_impact(price_change_pct)
                revenue_impact = (
                    recommended_price * (expected_demand * (1 + demand_impact / 100))
                ) - (current_price * expected_demand)

                pricing_strategy = {
                    "store_id": store_id,
                    "sku_id": sku_id,
                    "current_price": round(current_price, 2),
                    "recommended_price": round(recommended_price, 2),
                    "price_change_pct": round(price_change_pct, 2),
                    "strategy": strategy,
                    "reason": reason,
                    "expected_impact": {
                        "demand_increase_pct": round(demand_impact, 2),
                        "revenue_change": round(revenue_impact, 2),
                    },
                    "confidence": self._calculate_confidence(expected_demand, inv_rec),
                }

                pricing_strategies.append(pricing_strategy)

                # Update summary
                if abs(price_change_pct) > 0.5:
                    summary_stats["total_price_changes"] += 1
                    price_changes.append(price_change_pct)
                    summary_stats["expected_revenue_impact"] += revenue_impact

                if strategy == "CLEARANCE":
                    summary_stats["clearance_count"] += 1
                elif strategy == "PREMIUM":
                    summary_stats["premium_count"] += 1
                elif strategy == "COMPETITIVE":
                    summary_stats["competitive_count"] += 1

            except Exception as e:
                self.logger.error(
                    f"Failed to optimize pricing for {store_id}/{sku_id}: {e}"
                )
                continue

        # Calculate average price change
        if price_changes:
            summary_stats["average_price_change_pct"] = round(np.mean(price_changes), 2)

        # Build output
        output = {
            "generated_date": pd.Timestamp.now().strftime("%Y-%m-%d"),
            "pricing_strategies": pricing_strategies,
            "summary": summary_stats,
        }

        self.logger.info("=" * 60)
        self.logger.info("DYNAMIC PRICING COMPLETE")
        self.logger.info(f"Total price changes: {summary_stats['total_price_changes']}")
        self.logger.info(
            f"Avg price change: {summary_stats['average_price_change_pct']:.1f}%"
        )
        self.logger.info(
            f"Expected revenue impact: ${summary_stats['expected_revenue_impact']:.2f}"
        )
        self.logger.info("=" * 60)

        return output

    def _determine_strategy(
        self, current_price: float, expected_demand: float, inventory_rec: Dict
    ) -> tuple:
        """
        Determine optimal pricing strategy.

        Returns:
            (strategy, recommended_price, reason)
        """
        current_stock = inventory_rec.get("current_stock", expected_demand * 5)
        reorder_point = inventory_rec.get("reorder_point", expected_demand * 7)
        stockout_risk = inventory_rec.get("stockout_risk", "LOW")
        overstock_risk = inventory_rec.get("overstock_risk", "LOW")

        # CLEARANCE: High inventory + Low demand
        if current_stock > reorder_point * 1.5 and overstock_risk in [
            "HIGH",
            "CRITICAL",
        ]:
            discount_pct = min(self.max_discount_pct, 15.0)
            recommended_price = current_price * (1 - discount_pct / 100)
            return (
                "CLEARANCE",
                recommended_price,
                f"High inventory ({current_stock:.0f}) + Overstock risk",
            )

        # PREMIUM: Low inventory + High demand
        elif current_stock < reorder_point and stockout_risk in ["HIGH", "CRITICAL"]:
            premium_pct = min(self.max_premium_pct, 5.0)
            recommended_price = current_price * (1 + premium_pct / 100)
            return (
                "PREMIUM",
                recommended_price,
                f"Low inventory ({current_stock:.0f}) + High demand",
            )

        # COMPETITIVE: Balanced scenario
        elif expected_demand > 0:
            # Small adjustment based on inventory-to-demand ratio
            inventory_days = (
                current_stock / expected_demand if expected_demand > 0 else 0
            )

            if inventory_days > 14:
                # Slightly reduce price to move inventory
                recommended_price = current_price * 0.97
                return "COMPETITIVE", recommended_price, "Optimize inventory turnover"
            elif inventory_days < 7:
                # Slightly increase price due to scarcity
                recommended_price = current_price * 1.02
                return "COMPETITIVE", recommended_price, "Optimize margins"
            else:
                return "MAINTAIN", current_price, "Balanced inventory and demand"

        return "MAINTAIN", current_price, "Insufficient data"

    def _estimate_demand_impact(self, price_change_pct: float) -> float:
        """Estimate demand change from price change using elasticity."""
        # Demand change % = Price elasticity × Price change %
        return self.price_elasticity * price_change_pct

    def _calculate_confidence(
        self, expected_demand: float, inventory_rec: Dict
    ) -> float:
        """Calculate confidence score for pricing recommendation."""
        # Simple heuristic: higher confidence with more data
        if expected_demand > 50 and inventory_rec:
            return 0.85
        elif expected_demand > 20:
            return 0.70
        else:
            return 0.60

    def save_recommendations(self, recommendations: Dict, output_path: str) -> None:
        """
        Save pricing recommendations to JSON file.

        Args:
            recommendations: Recommendations dictionary
            output_path: Path to save JSON file
        """
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        with open(output_file, "w") as f:
            json.dump(recommendations, f, indent=2)

        self.logger.info(f"[OK] Saved pricing recommendations to {output_file}")
