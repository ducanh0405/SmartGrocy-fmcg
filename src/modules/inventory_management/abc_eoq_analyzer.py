"""
ABC Analysis Module

Classifies products based on revenue contribution (Pareto principle).
"""

import logging
from typing import Dict, List, Optional

import numpy as np
import pandas as pd


class ABCAnalyzer:
    """
    ABC Analysis for inventory classification.

    Classification:
    - Class A: Top 20% of SKUs contributing 80% of revenue (High value, tight control)
    - Class B: Next 30% of SKUs contributing 15% of revenue (Medium value, moderate control)
    - Class C: Bottom 50% of SKUs contributing 5% of revenue (Low value, loose control)
    """

    def __init__(self, logger: Optional[logging.Logger] = None):
        """
        Initialize ABC analyzer.

        Args:
            logger: Optional logger instance
        """
        self.logger = logger or logging.getLogger(__name__)

    def analyze(
        self,
        sales_data: pd.DataFrame,
        value_column: str = "gross_sales",
        sku_column: str = "sku_id",
    ) -> pd.DataFrame:
        """
        Perform ABC analysis on sales data.

        Args:
            sales_data: Sales data with SKU and value columns
            value_column: Column name for value (revenue/sales)
            sku_column: Column name for SKU identifier

        Returns:
            DataFrame with ABC classification
        """
        self.logger.info("Performing ABC Analysis...")

        # Aggregate value by SKU
        sku_value = (
            sales_data.groupby(sku_column)[value_column]
            .sum()
            .sort_values(ascending=False)
        )

        # Calculate cumulative percentage
        total_value = sku_value.sum()
        cumulative_value = sku_value.cumsum()
        cumulative_pct = (cumulative_value / total_value) * 100

        # Classify
        classifications = []
        for sku, cum_pct in cumulative_pct.items():
            if cum_pct <= 80:
                abc_class = "A"
                priority = 1
                control_level = "Tight"
                review_frequency = "Daily"
                service_level = 99
            elif cum_pct <= 95:
                abc_class = "B"
                priority = 2
                control_level = "Moderate"
                review_frequency = "Weekly"
                service_level = 95
            else:
                abc_class = "C"
                priority = 3
                control_level = "Loose"
                review_frequency = "Monthly"
                service_level = 90

            classifications.append(
                {
                    sku_column: sku,
                    "total_value": sku_value[sku],
                    "value_pct": (sku_value[sku] / total_value) * 100,
                    "cumulative_pct": cum_pct,
                    "abc_class": abc_class,
                    "priority": priority,
                    "control_level": control_level,
                    "review_frequency": review_frequency,
                    "target_service_level": service_level,
                }
            )

        result_df = pd.DataFrame(classifications)

        # Summary statistics
        summary = self._generate_summary(result_df, total_value)

        self.logger.info("[OK] ABC Analysis complete:")
        self.logger.info(
            f"  Class A: {summary['class_a']['count']} SKUs ({summary['class_a']['value_pct']:.1f}% of value)"
        )
        self.logger.info(
            f"  Class B: {summary['class_b']['count']} SKUs ({summary['class_b']['value_pct']:.1f}% of value)"
        )
        self.logger.info(
            f"  Class C: {summary['class_c']['count']} SKUs ({summary['class_c']['value_pct']:.1f}% of value)"
        )

        return result_df, summary

    def _generate_summary(self, result_df: pd.DataFrame, total_value: float) -> Dict:
        """Generate summary statistics for ABC analysis."""
        summary = {}

        for abc_class in ["A", "B", "C"]:
            class_data = result_df[result_df["abc_class"] == abc_class]
            summary[f"class_{abc_class.lower()}"] = {
                "count": len(class_data),
                "total_value": class_data["total_value"].sum(),
                "value_pct": (class_data["total_value"].sum() / total_value) * 100,
                "avg_value_per_sku": class_data["total_value"].mean(),
            }

        return summary

    def get_recommendations(self, abc_classification: pd.DataFrame) -> List[Dict]:
        """
        Generate management recommendations based on ABC classification.

        Args:
            abc_classification: DataFrame from analyze()

        Returns:
            List of actionable recommendations
        """
        recommendations = []

        # Class A recommendations
        class_a_skus = abc_classification[abc_classification["abc_class"] == "A"]
        if not class_a_skus.empty:
            recommendations.append(
                {
                    "class": "A",
                    "sku_count": len(class_a_skus),
                    "actions": [
                        "Monitor inventory levels DAILY",
                        "Never allow stockouts (99% service level)",
                        "Allocate premium shelf space",
                        "Implement automated reorder triggers",
                        "Negotiate better supplier terms (volume discounts)",
                        "Consider VMI (Vendor Managed Inventory)",
                    ],
                    "kpis": {
                        "stockout_tolerance": "0%",
                        "inventory_turns_target": "12-15 times/year",
                        "order_frequency": "Weekly or more",
                    },
                }
            )

        # Class B recommendations
        class_b_skus = abc_classification[abc_classification["abc_class"] == "B"]
        if not class_b_skus.empty:
            recommendations.append(
                {
                    "class": "B",
                    "sku_count": len(class_b_skus),
                    "actions": [
                        "Review inventory WEEKLY",
                        "Maintain 95% service level",
                        "Standard shelf placement",
                        "Use economic order quantity (EOQ)",
                        "Balance inventory costs vs service",
                    ],
                    "kpis": {
                        "stockout_tolerance": "5%",
                        "inventory_turns_target": "8-12 times/year",
                        "order_frequency": "Bi-weekly",
                    },
                }
            )

        # Class C recommendations
        class_c_skus = abc_classification[abc_classification["abc_class"] == "C"]
        if not class_c_skus.empty:
            recommendations.append(
                {
                    "class": "C",
                    "sku_count": len(class_c_skus),
                    "actions": [
                        "Review inventory MONTHLY",
                        "Accept occasional stockouts (90% service level)",
                        "Minimize inventory investment",
                        "Consider discontinuing slow movers",
                        "Order in larger batches less frequently",
                        "Evaluate SKU rationalization",
                    ],
                    "kpis": {
                        "stockout_tolerance": "10%",
                        "inventory_turns_target": "4-8 times/year",
                        "order_frequency": "Monthly or quarterly",
                    },
                }
            )

        return recommendations


class EOQOptimizer:
    """
    Economic Order Quantity (EOQ) Optimizer.

    Calculates optimal order quantity to minimize total inventory costs.
    """

    def __init__(
        self,
        default_ordering_cost: float = 50000,  # VND per order
        default_holding_cost_pct: float = 0.25,  # 25% of unit cost per year
        logger: Optional[logging.Logger] = None,
    ):
        """
        Initialize EOQ optimizer.

        Args:
            default_ordering_cost: Fixed cost per order (VND)
            default_holding_cost_pct: Annual holding cost as % of unit cost
            logger: Optional logger instance
        """
        self.default_ordering_cost = default_ordering_cost
        self.default_holding_cost_pct = default_holding_cost_pct
        self.logger = logger or logging.getLogger(__name__)

    def calculate_eoq(
        self,
        annual_demand: float,
        unit_cost: float,
        ordering_cost: Optional[float] = None,
        holding_cost_pct: Optional[float] = None,
    ) -> Dict:
        """
        Calculate Economic Order Quantity.

        Formula: EOQ = sqrt((2 * D * S) / H)

        Where:
        - D = Annual demand (units)
        - S = Ordering cost per order (VND)
        - H = Holding cost per unit per year (VND)

        Args:
            annual_demand: Annual demand in units
            unit_cost: Cost per unit (VND)
            ordering_cost: Optional ordering cost (uses default if None)
            holding_cost_pct: Optional holding cost % (uses default if None)

        Returns:
            Dictionary with EOQ results
        """
        S = ordering_cost or self.default_ordering_cost
        h_pct = holding_cost_pct or self.default_holding_cost_pct
        H = unit_cost * h_pct  # Holding cost per unit per year

        # Calculate EOQ
        eoq = np.sqrt((2 * annual_demand * S) / H)

        # Calculate derived metrics
        order_frequency = annual_demand / eoq  # Orders per year
        total_ordering_cost = order_frequency * S
        avg_inventory = eoq / 2
        total_holding_cost = avg_inventory * H
        total_cost = total_ordering_cost + total_holding_cost

        # Reorder point (assuming lead time = 7 days)
        daily_demand = annual_demand / 365
        lead_time_days = 7
        reorder_point = daily_demand * lead_time_days

        return {
            "eoq": int(np.ceil(eoq)),
            "order_frequency_per_year": round(order_frequency, 1),
            "orders_per_month": round(order_frequency / 12, 1),
            "avg_inventory_level": int(avg_inventory),
            "total_annual_cost": round(total_cost, 0),
            "ordering_cost_annual": round(total_ordering_cost, 0),
            "holding_cost_annual": round(total_holding_cost, 0),
            "reorder_point": int(np.ceil(reorder_point)),
            "cost_breakdown": {
                "ordering_pct": (total_ordering_cost / total_cost) * 100,
                "holding_pct": (total_holding_cost / total_cost) * 100,
            },
        }

    def optimize_batch(
        self,
        inventory_data: pd.DataFrame,
        demand_column: str = "annual_demand",
        cost_column: str = "unit_cost",
        sku_column: str = "sku_id",
    ) -> pd.DataFrame:
        """
        Calculate EOQ for multiple SKUs.

        Args:
            inventory_data: DataFrame with demand and cost data
            demand_column: Column name for annual demand
            cost_column: Column name for unit cost
            sku_column: Column name for SKU identifier

        Returns:
            DataFrame with EOQ calculations
        """
        self.logger.info(f"Calculating EOQ for {len(inventory_data)} SKUs...")

        results = []
        for _, row in inventory_data.iterrows():
            sku = row[sku_column]
            annual_demand = row[demand_column]
            unit_cost = row[cost_column]

            if annual_demand > 0 and unit_cost > 0:
                eoq_result = self.calculate_eoq(annual_demand, unit_cost)
                eoq_result[sku_column] = sku
                results.append(eoq_result)

        result_df = pd.DataFrame(results)

        self.logger.info(f"[OK] EOQ calculated for {len(result_df)} SKUs")
        self.logger.info(
            f"  Total annual inventory cost: {result_df['total_annual_cost'].sum():,.0f} VND"
        )

        return result_df
