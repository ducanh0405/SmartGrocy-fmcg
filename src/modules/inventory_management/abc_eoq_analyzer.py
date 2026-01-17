"""
ABC Analysis & EOQ Optimizer Module

Classifies products based on revenue contribution (Pareto principle).
Implements Dynamic Service Levels and Capacity-Aware Ordering.

Key Features:
- ABC Classification with dynamic Z-scores
- Safety Stock calculation using forecast uncertainty
- Warehouse capacity constraint checking
"""

import logging
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from scipy import stats


class ABCAnalyzer:
    """
    ABC Analysis for inventory classification with Dynamic Service Levels.

    Classification (Pareto Principle):
    - Class A: Top 80% revenue → 98% service level (Z=2.05), never stockout
    - Class B: Next 15% revenue → 95% service level (Z=1.65), balanced
    - Class C: Bottom 5% revenue → 85% service level (Z=1.04), minimize cost
    """

    # Dynamic Service Level Configuration
    SERVICE_LEVEL_CONFIG = {
        "A": {
            "service_level": 0.98,
            "z_score": 2.05,
            "priority": 1,
            "control_level": "Tight",
            "review_frequency": "Daily",
            "stockout_tolerance": 0.02,
        },
        "B": {
            "service_level": 0.95,
            "z_score": 1.65,
            "priority": 2,
            "control_level": "Moderate",
            "review_frequency": "Weekly",
            "stockout_tolerance": 0.05,
        },
        "C": {
            "service_level": 0.85,
            "z_score": 1.04,
            "priority": 3,
            "control_level": "Loose",
            "review_frequency": "Monthly",
            "stockout_tolerance": 0.15,
        },
    }

    def __init__(self, logger: Optional[logging.Logger] = None):
        """
        Initialize ABC analyzer.

        Args:
            logger: Optional logger instance
        """
        self.logger = logger or logging.getLogger(__name__)

    def classify_abc(
        self,
        df: pd.DataFrame,
        value_column: str = "total_revenue",
        sku_column: str = "sku_id",
    ) -> pd.DataFrame:
        """
        Classify SKUs into ABC categories based on cumulative revenue.

        Args:
            df: DataFrame with SKU data
            value_column: Column containing revenue/value
            sku_column: Column containing SKU identifier

        Returns:
            DataFrame with 'abc_class' and related columns added
        """
        df = df.copy()

        # Calculate cumulative revenue percentage
        if value_column not in df.columns:
            self.logger.warning(f"Column '{value_column}' not found, using equal weights")
            df["_value"] = 1
            value_column = "_value"

        # Sort by value descending
        df = df.sort_values(value_column, ascending=False).reset_index(drop=True)

        total_value = df[value_column].sum()
        df["value_pct"] = (df[value_column] / total_value) * 100
        df["cumulative_pct"] = df["value_pct"].cumsum()

        # Classify based on cumulative percentage
        def classify(cum_pct):
            if cum_pct <= 80:
                return "A"
            elif cum_pct <= 95:
                return "B"
            return "C"

        df["abc_class"] = df["cumulative_pct"].apply(classify)

        # Add service level configuration
        def get_config_value(x, config_col=None):
            return self.SERVICE_LEVEL_CONFIG[x][config_col]
        
        for col in ["service_level", "z_score", "priority", "control_level"]:
            df[col] = df["abc_class"].apply(lambda x, c=col: get_config_value(x, c))

        self.logger.info(
            f"ABC Classification: A={len(df[df['abc_class']=='A'])}, "
            f"B={len(df[df['abc_class']=='B'])}, "
            f"C={len(df[df['abc_class']=='C'])}"
        )

        return df

    def get_target_service_level(self, abc_class: str) -> Tuple[float, float]:
        """
        Get target service level and Z-score for an ABC class.

        Args:
            abc_class: 'A', 'B', or 'C'

        Returns:
            Tuple of (service_level, z_score)
        """
        config = self.SERVICE_LEVEL_CONFIG.get(abc_class.upper(), self.SERVICE_LEVEL_CONFIG["C"])
        return config["service_level"], config["z_score"]

    def analyze(
        self,
        sales_data: pd.DataFrame,
        value_column: str = "gross_sales",
        sku_column: str = "sku_id",
    ) -> Tuple[pd.DataFrame, Dict]:
        """
        Perform comprehensive ABC analysis on sales data.

        Args:
            sales_data: Sales data with SKU and value columns
            value_column: Column name for value (revenue/sales)
            sku_column: Column name for SKU identifier

        Returns:
            Tuple of (classification_df, summary_dict)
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
            elif cum_pct <= 95:
                abc_class = "B"
            else:
                abc_class = "C"

            config = self.SERVICE_LEVEL_CONFIG[abc_class]

            classifications.append(
                {
                    sku_column: sku,
                    "total_value": sku_value[sku],
                    "value_pct": (sku_value[sku] / total_value) * 100,
                    "cumulative_pct": cum_pct,
                    "abc_class": abc_class,
                    "priority": config["priority"],
                    "control_level": config["control_level"],
                    "review_frequency": config["review_frequency"],
                    "target_service_level": config["service_level"] * 100,
                    "z_score": config["z_score"],
                }
            )

        result_df = pd.DataFrame(classifications)

        # Summary statistics
        summary = self._generate_summary(result_df, total_value)

        self.logger.info("[OK] ABC Analysis complete:")
        self.logger.info(
            f"  Class A: {summary['class_a']['count']} SKUs "
            f"({summary['class_a']['value_pct']:.1f}% value, SL=98%)"
        )
        self.logger.info(
            f"  Class B: {summary['class_b']['count']} SKUs "
            f"({summary['class_b']['value_pct']:.1f}% value, SL=95%)"
        )
        self.logger.info(
            f"  Class C: {summary['class_c']['count']} SKUs "
            f"({summary['class_c']['value_pct']:.1f}% value, SL=85%)"
        )

        return result_df, summary

    def _generate_summary(self, result_df: pd.DataFrame, total_value: float) -> Dict:
        """Generate summary statistics for ABC analysis."""
        summary = {}

        for abc_class in ["A", "B", "C"]:
            class_data = result_df[result_df["abc_class"] == abc_class]
            config = self.SERVICE_LEVEL_CONFIG[abc_class]
            summary[f"class_{abc_class.lower()}"] = {
                "count": len(class_data),
                "total_value": class_data["total_value"].sum(),
                "value_pct": (class_data["total_value"].sum() / total_value) * 100,
                "avg_value_per_sku": class_data["total_value"].mean() if len(class_data) > 0 else 0,
                "service_level": config["service_level"],
                "z_score": config["z_score"],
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

        for abc_class, config in self.SERVICE_LEVEL_CONFIG.items():
            class_skus = abc_classification[abc_classification["abc_class"] == abc_class]
            if class_skus.empty:
                continue

            if abc_class == "A":
                actions = [
                    "Monitor inventory levels DAILY",
                    f"Maintain {config['service_level']*100:.0f}% service level (Z={config['z_score']})",
                    "NEVER allow stockouts - high revenue impact",
                    "Allocate premium shelf space",
                    "Implement automated reorder triggers",
                    "Negotiate supplier priority delivery",
                ]
            elif abc_class == "B":
                actions = [
                    "Review inventory WEEKLY",
                    f"Maintain {config['service_level']*100:.0f}% service level (Z={config['z_score']})",
                    "Balance inventory costs vs service",
                    "Use standard EOQ ordering",
                ]
            else:  # Class C
                actions = [
                    "Review inventory MONTHLY",
                    f"Accept {config['stockout_tolerance']*100:.0f}% stockout rate to minimize holding cost",
                    "Order LAST when capacity is constrained",
                    "Consider discontinuing slow movers",
                    "Larger batches, less frequent orders",
                ]

            recommendations.append({
                "class": abc_class,
                "sku_count": len(class_skus),
                "service_level": config["service_level"],
                "z_score": config["z_score"],
                "actions": actions,
            })

        return recommendations


class EOQOptimizer:
    """
    Economic Order Quantity (EOQ) Optimizer with Dynamic Safety Stock.

    Features:
    - Dynamic Z-score based on ABC classification
    - Safety stock using forecast uncertainty
    - Capacity constraint checking
    """

    def __init__(
        self,
        default_ordering_cost: float = 50000,  # VND per order
        default_holding_cost_pct: float = 0.25,  # 25% of unit cost per year
        default_lead_time_days: int = 7,
        max_warehouse_capacity: Optional[int] = None,
        logger: Optional[logging.Logger] = None,
    ):
        """
        Initialize EOQ optimizer.

        Args:
            default_ordering_cost: Fixed cost per order (VND)
            default_holding_cost_pct: Annual holding cost as % of unit cost
            default_lead_time_days: Default lead time in days
            max_warehouse_capacity: Max warehouse capacity in units
            logger: Optional logger instance
        """
        self.default_ordering_cost = default_ordering_cost
        self.default_holding_cost_pct = default_holding_cost_pct
        self.default_lead_time_days = default_lead_time_days
        self.max_warehouse_capacity = max_warehouse_capacity or 10000  # Default 10K units
        self.logger = logger or logging.getLogger(__name__)

    def calculate_dynamic_safety_stock(
        self,
        forecast_std: float,
        lead_time_days: int,
        z_score: float,
    ) -> int:
        """
        Calculate safety stock using dynamic Z-score and forecast uncertainty.

        Formula: SafetyStock = Z × σ_demand × √(lead_time)

        Args:
            forecast_std: Standard deviation of demand forecast
            lead_time_days: Lead time in days
            z_score: Z-score from ABC classification service level

        Returns:
            Safety stock in units
        """
        if forecast_std <= 0 or lead_time_days <= 0:
            return 0

        safety_stock = z_score * forecast_std * np.sqrt(lead_time_days)
        return int(np.ceil(safety_stock))

    def calculate_z_score_from_service_level(self, service_level: float) -> float:
        """
        Calculate Z-score from target service level using inverse normal CDF.

        Args:
            service_level: Target service level (0.85 to 0.99)

        Returns:
            Z-score value
        """
        # Clamp to valid range
        sl = max(0.5, min(0.999, service_level))
        return stats.norm.ppf(sl)

    def calculate_eoq(
        self,
        annual_demand: float,
        unit_cost: float,
        ordering_cost: Optional[float] = None,
        holding_cost_pct: Optional[float] = None,
        forecast_std: Optional[float] = None,
        lead_time_days: Optional[int] = None,
        abc_class: str = "B",
        service_level: Optional[float] = None,
    ) -> Dict[str, Any]:
        """
        Calculate Economic Order Quantity with dynamic safety stock.

        Formula: EOQ = sqrt((2 * D * S) / H)

        Args:
            annual_demand: Annual demand in units
            unit_cost: Cost per unit (VND)
            ordering_cost: Optional ordering cost (uses default)
            holding_cost_pct: Optional holding cost % (uses default)
            forecast_std: Std dev of demand for safety stock
            lead_time_days: Lead time in days
            abc_class: ABC classification for service level
            service_level: Override service level (0.0-1.0)

        Returns:
            Dictionary with EOQ results including safety stock
        """
        S = ordering_cost or self.default_ordering_cost
        h_pct = holding_cost_pct or self.default_holding_cost_pct
        H = unit_cost * h_pct  # Holding cost per unit per year
        lead_time = lead_time_days or self.default_lead_time_days

        # Calculate EOQ
        if annual_demand <= 0 or H <= 0:
            return {"eoq": 0, "error": "Invalid demand or cost"}

        eoq = np.sqrt((2 * annual_demand * S) / H)

        # Get Z-score based on ABC class or service level
        if service_level is not None:
            z_score = self.calculate_z_score_from_service_level(service_level)
        else:
            z_scores = {"A": 2.05, "B": 1.65, "C": 1.04}
            z_score = z_scores.get(abc_class.upper(), 1.65)

        # Calculate safety stock
        if forecast_std is not None and forecast_std > 0:
            safety_stock = self.calculate_dynamic_safety_stock(
                forecast_std, lead_time, z_score
            )
        else:
            # Fallback: use 20% of daily demand as std estimate
            daily_demand = annual_demand / 365
            estimated_std = daily_demand * 0.2
            safety_stock = self.calculate_dynamic_safety_stock(
                estimated_std, lead_time, z_score
            )

        # Calculate derived metrics
        order_frequency = annual_demand / eoq  # Orders per year
        total_ordering_cost = order_frequency * S
        avg_inventory = eoq / 2 + safety_stock
        total_holding_cost = avg_inventory * H
        total_cost = total_ordering_cost + total_holding_cost

        # Reorder point
        daily_demand = annual_demand / 365
        reorder_point = (daily_demand * lead_time) + safety_stock

        return {
            "eoq": int(np.ceil(eoq)),
            "safety_stock": safety_stock,
            "reorder_point": int(np.ceil(reorder_point)),
            "z_score": round(z_score, 2),
            "abc_class": abc_class.upper(),
            "order_frequency_per_year": round(order_frequency, 1),
            "orders_per_month": round(order_frequency / 12, 1),
            "avg_inventory_level": int(avg_inventory),
            "total_annual_cost": round(total_cost, 0),
            "ordering_cost_annual": round(total_ordering_cost, 0),
            "holding_cost_annual": round(total_holding_cost, 0),
            "cost_breakdown": {
                "ordering_pct": round((total_ordering_cost / total_cost) * 100, 1) if total_cost > 0 else 0,
                "holding_pct": round((total_holding_cost / total_cost) * 100, 1) if total_cost > 0 else 0,
            },
        }

    def apply_capacity_constraints(
        self,
        orders_df: pd.DataFrame,
        current_stock: Dict[str, int],
        max_capacity: Optional[int] = None,
    ) -> pd.DataFrame:
        """
        Apply warehouse capacity constraints to order quantities.

        Priority: Class A > Class B > Class C
        Reduces Class C first, then B if needed.

        Args:
            orders_df: DataFrame with order quantities
            current_stock: Dict of {sku_id: current_stock}
            max_capacity: Max warehouse capacity

        Returns:
            Adjusted orders DataFrame
        """
        max_cap = max_capacity or self.max_warehouse_capacity
        orders = orders_df.copy()

        # Add current stock
        if "sku_id" in orders.columns:
            orders["current_stock"] = orders["sku_id"].map(current_stock).fillna(0)
        else:
            orders["current_stock"] = 0

        # Calculate projected inventory
        orders["projected_inventory"] = orders["current_stock"] + orders.get("eoq", 0)

        total_projected = orders["projected_inventory"].sum()

        if total_projected <= max_cap:
            self.logger.info(
                f"Capacity OK: {total_projected:,.0f}/{max_cap:,.0f} units"
            )
            orders["capacity_constrained"] = False
            orders["adjusted_order_qty"] = orders["eoq"]
            return orders

        self.logger.warning(
            f"Capacity EXCEEDED: {total_projected:,.0f}/{max_cap:,.0f} units"
        )

        # Need to reduce orders
        excess = total_projected - max_cap
        orders["adjusted_order_qty"] = orders["eoq"]
        orders["capacity_constrained"] = False

        # Sort by priority (C first, then B, then A)
        if "abc_class" in orders.columns:
            priority_order = {"C": 1, "B": 2, "A": 3}
            orders["_priority"] = orders["abc_class"].map(priority_order).fillna(1)
            orders = orders.sort_values("_priority")

            # Reduce orders starting from Class C
            for idx in orders.index:
                if excess <= 0:
                    break

                current_order = orders.loc[idx, "adjusted_order_qty"]
                if current_order <= 0:
                    continue

                # Reduce this order
                reduction = min(current_order, excess)
                orders.loc[idx, "adjusted_order_qty"] = current_order - reduction
                orders.loc[idx, "capacity_constrained"] = True
                excess -= reduction

                abc_class = orders.loc[idx, "abc_class"]
                sku = orders.loc[idx, "sku_id"] if "sku_id" in orders.columns else idx
                self.logger.info(
                    f"  Reduced {sku} (Class {abc_class}): -{reduction} units"
                )

            orders = orders.drop(columns=["_priority"])

        # Recalculate final metrics
        orders["final_projected_inventory"] = (
            orders["current_stock"] + orders["adjusted_order_qty"]
        )

        self.logger.info(
            f"After constraints: {orders['final_projected_inventory'].sum():,.0f}/{max_cap:,.0f} units"
        )

        return orders

    def optimize_batch(
        self,
        inventory_data: pd.DataFrame,
        demand_column: str = "annual_demand",
        cost_column: str = "unit_cost",
        sku_column: str = "sku_id",
        forecast_std_column: Optional[str] = None,
        abc_class_column: Optional[str] = None,
    ) -> pd.DataFrame:
        """
        Calculate EOQ for multiple SKUs with dynamic safety stock.

        Args:
            inventory_data: DataFrame with demand and cost data
            demand_column: Column name for annual demand
            cost_column: Column name for unit cost
            sku_column: Column name for SKU identifier
            forecast_std_column: Column for forecast std dev
            abc_class_column: Column for ABC classification

        Returns:
            DataFrame with EOQ calculations
        """
        self.logger.info(f"Calculating EOQ for {len(inventory_data)} SKUs...")

        results = []
        for _, row in inventory_data.iterrows():
            sku = row[sku_column]
            annual_demand = row.get(demand_column, 0)
            unit_cost = row.get(cost_column, 0)

            if annual_demand <= 0 or unit_cost <= 0:
                continue

            # Get optional columns
            forecast_std = row.get(forecast_std_column) if forecast_std_column else None
            abc_class = row.get(abc_class_column, "B") if abc_class_column else "B"

            eoq_result = self.calculate_eoq(
                annual_demand=annual_demand,
                unit_cost=unit_cost,
                forecast_std=forecast_std,
                abc_class=abc_class,
            )
            eoq_result[sku_column] = sku
            results.append(eoq_result)

        result_df = pd.DataFrame(results)

        self.logger.info(f"[OK] EOQ calculated for {len(result_df)} SKUs")
        self.logger.info(
            f"  Total annual inventory cost: {result_df['total_annual_cost'].sum():,.0f} VND"
        )
        self.logger.info(
            f"  Total safety stock: {result_df['safety_stock'].sum():,.0f} units"
        )

        return result_df

