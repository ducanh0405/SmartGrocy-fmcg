"""
Pricing Optimizer

Generates pricing recommendations based on demand forecasts and inventory levels.
Includes margin protection and competitor price constraints.

Key Features:
- Price Elasticity of Demand (PED) based optimization
- Margin protection to prevent negative margins
- Competitor price cap (max 20% above competitor)
- Category-specific elasticity support
"""

import json
import logging
from pathlib import Path
from typing import Dict, Optional, Tuple

import numpy as np
import pandas as pd


class PricingOptimizer:
    """
    Optimize pricing strategy based on demand and inventory.

    Generates pricing recommendations to maximize revenue while
    considering inventory positions, demand forecasts, margin constraints,
    and competitor pricing.
    
    Price Elasticity of Demand (PED):
    - PED = % Change in Quantity Demanded / % Change in Price
    - |PED| > 1: Elastic (luxury goods, many substitutes)
    - |PED| < 1: Inelastic (necessities, few substitutes)
    - Default: -1.5 (10% price drop → 15% demand increase)
    """

    # Category-specific price elasticities (FMCG typical values)
    CATEGORY_ELASTICITY = {
        "beverages": -1.8,      # Elastic - many substitutes
        "snacks": -1.6,         # Elastic
        "dairy": -1.2,          # Moderate
        "fresh_produce": -0.8,  # Inelastic - necessities
        "staples": -0.5,        # Inelastic - rice, flour, etc.
        "household": -1.3,      # Moderate
        "personal_care": -1.4,  # Moderate
        "default": -1.5,        # Default elasticity
    }

    def __init__(
        self,
        output_dir: str = "data/5_business",
        logger: Optional[logging.Logger] = None,
        min_margin_pct: float = 5.0,
        default_cost_ratio: float = 0.65,
        max_premium_over_competitor_pct: float = 20.0,
    ):
        """
        Initialize pricing optimizer.

        Args:
            output_dir: Directory to save pricing recommendations
            logger: Optional logger instance
            min_margin_pct: Minimum profit margin percentage (default 5%)
            default_cost_ratio: Default cost as ratio of price (default 65%)
            max_premium_over_competitor_pct: Max price above competitor (default 20%)
        """
        self.output_dir = Path(output_dir)
        self.logger = logger or self._setup_logger()

        # Pricing parameters
        self.price_elasticity = -1.5  # Default price elasticity
        self.max_discount_pct = 20.0
        self.max_premium_pct = 10.0
        
        # NEW: Margin protection parameters
        self.min_margin_pct = min_margin_pct
        self.default_cost_ratio = default_cost_ratio
        
        # NEW: Competitor price parameters
        self.max_premium_over_competitor_pct = max_premium_over_competitor_pct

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

    def _check_margin_constraint(
        self,
        recommended_price: float,
        unit_cost: float,
        min_margin_pct: Optional[float] = None,
    ) -> Tuple[float, bool]:
        """
        Check and adjust price to ensure minimum margin is maintained.
        
        Prevents negative margin (loss) situations when applying discounts.
        
        Args:
            recommended_price: The proposed price
            unit_cost: Cost per unit
            min_margin_pct: Minimum margin percentage (default: self.min_margin_pct)
            
        Returns:
            Tuple of (adjusted_price, was_constrained)
        """
        min_margin = min_margin_pct if min_margin_pct is not None else self.min_margin_pct
        min_acceptable_price = unit_cost * (1 + min_margin / 100)
        
        if recommended_price < min_acceptable_price:
            return min_acceptable_price, True
        return recommended_price, False

    def _check_competitor_constraint(
        self,
        recommended_price: float,
        competitor_price: Optional[float],
        max_premium_pct: Optional[float] = None,
    ) -> Tuple[float, bool]:
        """
        Ensure price does not exceed competitor by more than allowed percentage.
        
        Args:
            recommended_price: The proposed price
            competitor_price: Competitor's price (None if unknown)
            max_premium_pct: Max percentage above competitor (default: 20%)
            
        Returns:
            Tuple of (adjusted_price, was_constrained)
        """
        if competitor_price is None or competitor_price <= 0:
            return recommended_price, False
        
        max_premium = max_premium_pct if max_premium_pct is not None else self.max_premium_over_competitor_pct
        max_allowed_price = competitor_price * (1 + max_premium / 100)
        
        if recommended_price > max_allowed_price:
            return max_allowed_price, True
        return recommended_price, False

    def _get_category_elasticity(self, category: Optional[str] = None) -> float:
        """
        Get price elasticity for a specific category.
        
        Args:
            category: Product category name
            
        Returns:
            Price elasticity value (negative)
        """
        if category is None:
            return self.CATEGORY_ELASTICITY["default"]
        
        category_lower = category.lower().replace(" ", "_")
        return self.CATEGORY_ELASTICITY.get(category_lower, self.CATEGORY_ELASTICITY["default"])

    def optimize(
        self,
        forecasts_data: Dict,
        inventory_data: Dict,
        current_prices_df: Optional[pd.DataFrame] = None,
        cost_data_df: Optional[pd.DataFrame] = None,
        competitor_prices_df: Optional[pd.DataFrame] = None,
    ) -> Dict:
        """
        Optimize pricing based on demand forecasts and inventory.

        Args:
            forecasts_data: Demand forecasts from forecasting module
            inventory_data: Inventory recommendations from inventory module
            current_prices_df: Current prices (columns: store_id, sku_id, list_price)
            cost_data_df: Unit costs (columns: sku_id, unit_cost, category)
            competitor_prices_df: Competitor prices (columns: sku_id, competitor_price)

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

        # Build lookup dicts for cost and competitor prices
        cost_lookup = {}
        category_lookup = {}
        if cost_data_df is not None:
            for _, row in cost_data_df.iterrows():
                cost_lookup[row["sku_id"]] = row.get("unit_cost", 0)
                category_lookup[row["sku_id"]] = row.get("category", None)
        
        competitor_lookup = {}
        if competitor_prices_df is not None:
            for _, row in competitor_prices_df.iterrows():
                competitor_lookup[row["sku_id"]] = row.get("competitor_price", None)

        pricing_strategies = []
        summary_stats = {
            "total_price_changes": 0,
            "clearance_count": 0,
            "premium_count": 0,
            "competitive_count": 0,
            "margin_protected_count": 0,      # NEW
            "competitor_capped_count": 0,      # NEW
            "average_price_change_pct": 0.0,
            "average_margin_pct": 0.0,         # NEW
            "expected_revenue_impact": 0.0,
        }

        price_changes = []
        margins = []

        for pred in predictions:
            try:
                store_id = pred.get("store_id")
                sku_id = pred.get("sku_id")
                expected_demand = pred.get("expected_demand", pred.get("q_50", 0))

                # Get inventory recommendation
                inv_rec = inventory_recs.get((store_id, sku_id), {})

                # Get current price
                current_price = 10.0  # Default
                if current_prices_df is not None:
                    mask = (current_prices_df["store_id"] == store_id) & (
                        current_prices_df["sku_id"] == sku_id
                    )
                    if mask.any():
                        current_price = current_prices_df.loc[mask, "list_price"].iloc[0]

                # Get unit cost (with fallback to default ratio)
                unit_cost = cost_lookup.get(sku_id, current_price * self.default_cost_ratio)
                
                # Get competitor price
                competitor_price = competitor_lookup.get(sku_id, None)
                
                # Get category for elasticity
                category = category_lookup.get(sku_id, None)

                # Determine pricing strategy with constraints
                strategy, recommended_price, reason, constraints = self._determine_strategy(
                    current_price=current_price,
                    expected_demand=expected_demand,
                    inventory_rec=inv_rec,
                    unit_cost=unit_cost,
                    competitor_price=competitor_price,
                    category=category,
                )

                # Calculate price change
                price_change_pct = (
                    (recommended_price - current_price) / current_price
                ) * 100 if current_price > 0 else 0

                # Calculate margin
                margin_pct = ((recommended_price - unit_cost) / recommended_price) * 100 if recommended_price > 0 else 0
                margins.append(margin_pct)

                # Estimate impact using category-specific elasticity
                elasticity = self._get_category_elasticity(category)
                demand_impact = elasticity * price_change_pct
                revenue_impact = (
                    recommended_price * (expected_demand * (1 + demand_impact / 100))
                ) - (current_price * expected_demand)

                pricing_strategy = {
                    "store_id": store_id,
                    "sku_id": sku_id,
                    "current_price": round(current_price, 2),
                    "recommended_price": round(recommended_price, 2),
                    "unit_cost": round(unit_cost, 2),
                    "margin_pct": round(margin_pct, 2),
                    "price_change_pct": round(price_change_pct, 2),
                    "strategy": strategy,
                    "reason": reason,
                    "constraints_applied": constraints,
                    "competitor_price": round(competitor_price, 2) if competitor_price else None,
                    "expected_impact": {
                        "demand_increase_pct": round(demand_impact, 2),
                        "revenue_change": round(revenue_impact, 2),
                        "elasticity_used": elasticity,
                    },
                    "confidence": self._calculate_confidence(expected_demand, inv_rec),
                }

                pricing_strategies.append(pricing_strategy)

                # Update summary
                if abs(price_change_pct) > 0.5:
                    summary_stats["total_price_changes"] += 1
                    price_changes.append(price_change_pct)
                    summary_stats["expected_revenue_impact"] += revenue_impact

                if "margin_protected" in constraints:
                    summary_stats["margin_protected_count"] += 1
                if "competitor_capped" in constraints:
                    summary_stats["competitor_capped_count"] += 1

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

        # Calculate averages
        if price_changes:
            summary_stats["average_price_change_pct"] = round(np.mean(price_changes), 2)
        if margins:
            summary_stats["average_margin_pct"] = round(np.mean(margins), 2)

        # Build output
        output = {
            "generated_date": pd.Timestamp.now().strftime("%Y-%m-%d"),
            "pricing_strategies": pricing_strategies,
            "summary": summary_stats,
            "config": {
                "min_margin_pct": self.min_margin_pct,
                "default_cost_ratio": self.default_cost_ratio,
                "max_premium_over_competitor_pct": self.max_premium_over_competitor_pct,
                "max_discount_pct": self.max_discount_pct,
                "max_premium_pct": self.max_premium_pct,
            },
        }

        self.logger.info("=" * 60)
        self.logger.info("DYNAMIC PRICING COMPLETE")
        self.logger.info(f"Total price changes: {summary_stats['total_price_changes']}")
        self.logger.info(f"Margin protected: {summary_stats['margin_protected_count']}")
        self.logger.info(f"Competitor capped: {summary_stats['competitor_capped_count']}")
        self.logger.info(
            f"Avg price change: {summary_stats['average_price_change_pct']:.1f}%"
        )
        self.logger.info(
            f"Avg margin: {summary_stats['average_margin_pct']:.1f}%"
        )
        self.logger.info(
            f"Expected revenue impact: ${summary_stats['expected_revenue_impact']:.2f}"
        )
        self.logger.info("=" * 60)

        return output

    def _determine_strategy(
        self,
        current_price: float,
        expected_demand: float,
        inventory_rec: Dict,
        unit_cost: Optional[float] = None,
        competitor_price: Optional[float] = None,
        category: Optional[str] = None,
    ) -> Tuple[str, float, str, list]:
        """
        Determine optimal pricing strategy with margin and competitor constraints.

        Args:
            current_price: Current selling price
            expected_demand: Forecasted demand
            inventory_rec: Inventory recommendation dict
            unit_cost: Unit cost for margin calculation
            competitor_price: Competitor's price
            category: Product category for elasticity

        Returns:
            Tuple of (strategy, recommended_price, reason, constraints_applied)
        """
        constraints_applied = []
        
        current_stock = inventory_rec.get("current_stock", expected_demand * 5)
        reorder_point = inventory_rec.get("reorder_point", expected_demand * 7)
        stockout_risk = inventory_rec.get("stockout_risk", "LOW")
        overstock_risk = inventory_rec.get("overstock_risk", "LOW")

        # Default unit cost if not provided
        if unit_cost is None:
            unit_cost = current_price * self.default_cost_ratio

        # CLEARANCE: High inventory + Low demand
        if current_stock > reorder_point * 1.5 and overstock_risk in [
            "HIGH",
            "CRITICAL",
        ]:
            discount_pct = min(self.max_discount_pct, 15.0)
            recommended_price = current_price * (1 - discount_pct / 100)
            reason = f"High inventory ({current_stock:.0f}) + Overstock risk"
            strategy = "CLEARANCE"

        # PREMIUM: Low inventory + High demand
        elif current_stock < reorder_point and stockout_risk in ["HIGH", "CRITICAL"]:
            premium_pct = min(self.max_premium_pct, 5.0)
            recommended_price = current_price * (1 + premium_pct / 100)
            reason = f"Low inventory ({current_stock:.0f}) + High demand"
            strategy = "PREMIUM"

        # COMPETITIVE: Balanced scenario
        elif expected_demand > 0:
            inventory_days = (
                current_stock / expected_demand if expected_demand > 0 else 0
            )

            if inventory_days > 14:
                recommended_price = current_price * 0.97
                reason = "Optimize inventory turnover"
                strategy = "COMPETITIVE"
            elif inventory_days < 7:
                recommended_price = current_price * 1.02
                reason = "Optimize margins"
                strategy = "COMPETITIVE"
            else:
                recommended_price = current_price
                reason = "Balanced inventory and demand"
                strategy = "MAINTAIN"
        else:
            recommended_price = current_price
            reason = "Insufficient data"
            strategy = "MAINTAIN"

        # CONSTRAINT 1: Margin Protection
        recommended_price, margin_constrained = self._check_margin_constraint(
            recommended_price, unit_cost
        )
        if margin_constrained:
            constraints_applied.append("margin_protected")
            reason += f" [Margin Protected: min {self.min_margin_pct}%]"

        # CONSTRAINT 2: Competitor Price Cap
        recommended_price, competitor_constrained = self._check_competitor_constraint(
            recommended_price, competitor_price
        )
        if competitor_constrained:
            constraints_applied.append("competitor_capped")
            reason += f" [Competitor Capped: max {self.max_premium_over_competitor_pct}% above]"

        return strategy, recommended_price, reason, constraints_applied

    def _estimate_demand_impact(self, price_change_pct: float, category: Optional[str] = None) -> float:
        """
        Estimate demand change from price change using elasticity.
        
        Formula: Demand change % = Price elasticity × Price change %
        
        Args:
            price_change_pct: Percentage change in price
            category: Product category for specific elasticity
            
        Returns:
            Expected percentage change in demand
        """
        elasticity = self._get_category_elasticity(category)
        return elasticity * price_change_pct

    def _calculate_confidence(
        self, expected_demand: float, inventory_rec: Dict
    ) -> float:
        """Calculate confidence score for pricing recommendation."""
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
