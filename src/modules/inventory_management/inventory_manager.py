"""
Inventory Manager Module
========================

Optimizes inventory levels and detects operational risks for FMCG products.

This module calculates optimal inventory metrics including reorder points,
safety stock levels, Economic Order Quantity (EOQ), and various risk assessments
to support data-driven inventory management decisions.

Example:
    >>> manager = InventoryManager(lead_time_days=7, holding_cost_pct=0.15)
    >>> metrics = manager.calculate_metrics(forecast=100, inventory=50, unit_cost=5.0)
    >>> print(f"Reorder point: {metrics.reorder_point}")
    >>> print(f"Risk level: {metrics.risk_level}")
"""

import logging
from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, List, Optional, Union

import numpy as np
import pandas as pd

from src.core.utils.logging_config import setup_logger

logger = setup_logger(__name__)


class RiskLevel(Enum):
    """Enumeration of inventory risk levels."""

    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


@dataclass
class InventoryMetrics:
    """Comprehensive inventory metrics for optimization and risk assessment."""

    # Core inventory metrics
    reorder_point: float
    safety_stock: float
    eoq: float
    inventory_turnover: float
    days_inventory_outstanding: float

    # Risk assessments (0-1 scale)
    stockout_risk: float
    overstock_risk: float
    spoilage_risk: float

    # Cost analysis
    total_inventory_cost: float
    holding_cost: float
    ordering_cost: float

    # Risk classification
    risk_level: RiskLevel

    # Additional metadata
    metadata: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        """Convert metrics to dictionary for serialization."""
        result = {
            "reorder_point": self.reorder_point,
            "safety_stock": self.safety_stock,
            "eoq": self.eoq,
            "inventory_turnover": self.inventory_turnover,
            "days_inventory_outstanding": self.days_inventory_outstanding,
            "stockout_risk": self.stockout_risk,
            "overstock_risk": self.overstock_risk,
            "spoilage_risk": self.spoilage_risk,
            "total_inventory_cost": self.total_inventory_cost,
            "holding_cost": self.holding_cost,
            "ordering_cost": self.ordering_cost,
            "risk_level": self.risk_level.value,
            "metadata": self.metadata,
        }
        return result


class InventoryManager:
    """
    Optimizes inventory levels and detects operational risks for FMCG products.

    This class calculates comprehensive inventory metrics including reorder points,
    safety stock, EOQ, and risk assessments to support data-driven inventory decisions.

    Attributes:
        lead_time_days: Average lead time for replenishment
        holding_cost_pct: Annual holding cost as percentage of unit cost
        shortage_cost_pct: Stockout cost penalty as percentage of unit cost
        service_level_target: Target service level (0-1)
        logger: Logger instance for tracking operations

    Time Complexity: O(1) for single calculations, O(n) for batch operations
    Space Complexity: O(1) additional space beyond input data
    """

    def __init__(
        self,
        lead_time_days: int = 7,
        holding_cost_pct: float = 0.15,
        shortage_cost_pct: float = 0.30,
        service_level_target: float = 0.95,
        ordering_cost_per_order: float = 50.0,
    ):
        """
        Initialize the inventory manager with operational parameters.

        Args:
            lead_time_days: Average replenishment lead time in days
            holding_cost_pct: Annual holding cost as % of unit cost (default 15%)
            shortage_cost_pct: Stockout penalty cost as % of unit cost (default 30%)
            service_level_target: Target service level (default 95%)
            ordering_cost_per_order: Fixed cost per order (default $50)
        """
        self.lead_time_days = lead_time_days
        self.holding_cost_pct = holding_cost_pct
        self.shortage_cost_pct = shortage_cost_pct
        self.service_level_target = service_level_target
        self.ordering_cost_per_order = ordering_cost_per_order
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")

    def calculate_metrics(
        self,
        demand_forecast: Union[float, pd.Series, np.ndarray],
        current_inventory: float,
        unit_cost: float,
        shelf_life_days: Optional[int] = None,
        historical_demand_std: Optional[float] = None,
        annual_demand: Optional[float] = None,
    ) -> InventoryMetrics:
        """
        Calculate comprehensive inventory metrics for a single product.

        Args:
            demand_forecast: Expected demand (daily, weekly, or as specified)
            current_inventory: Current inventory level
            unit_cost: Cost per unit
            shelf_life_days: Product shelf life in days (optional)
            historical_demand_std: Standard deviation of historical demand (optional)
            annual_demand: Annual demand volume (optional)

        Returns:
            InventoryMetrics object with all calculated metrics

        Example:
            >>> metrics = manager.calculate_metrics(
            ...     demand_forecast=100, current_inventory=50, unit_cost=5.0
            ... )
            >>> print(f"EOQ: {metrics.eoq:.0f}, Risk: {metrics.risk_level.value}")
        """
        # Convert demand_forecast to daily average if needed
        if isinstance(demand_forecast, (pd.Series, np.ndarray)):
            avg_daily_demand = np.mean(demand_forecast)
            demand_std = (
                np.std(demand_forecast)
                if len(demand_forecast) > 1
                else avg_daily_demand * 0.2
            )
        else:
            avg_daily_demand = float(demand_forecast)
            demand_std = historical_demand_std or avg_daily_demand * 0.2

        # Calculate annual demand for turnover metrics
        if annual_demand is None:
            annual_demand = avg_daily_demand * 365

        # Calculate average inventory for turnover
        avg_inventory = current_inventory  # Simplified assumption

        # Core inventory calculations
        reorder_point = self._calculate_reorder_point(avg_daily_demand, demand_std)
        safety_stock = self._calculate_safety_stock(avg_daily_demand, demand_std)
        eoq = self._calculate_eoq(annual_demand, unit_cost)

        # Performance metrics
        inventory_turnover = annual_demand / avg_inventory if avg_inventory > 0 else 0
        days_inventory_outstanding = (
            365 / inventory_turnover if inventory_turnover > 0 else 365
        )

        # Risk assessments
        stockout_risk = self._calculate_stockout_risk(
            current_inventory, reorder_point, avg_daily_demand
        )
        overstock_risk = self._calculate_overstock_risk(
            current_inventory, eoq, avg_daily_demand
        )
        spoilage_risk = self._estimate_spoilage_risk(
            current_inventory / avg_daily_demand if avg_daily_demand > 0 else 30,
            shelf_life_days or 30,
        )

        # Cost analysis
        holding_cost = self._calculate_holding_cost(avg_inventory, unit_cost)
        ordering_cost = self._calculate_ordering_cost(annual_demand, eoq)
        total_inventory_cost = holding_cost + ordering_cost

        # Overall risk classification
        risk_level = self._classify_risk_level(
            stockout_risk, overstock_risk, spoilage_risk
        )

        # Metadata
        metadata = {
            "calculation_timestamp": pd.Timestamp.now().isoformat(),
            "input_parameters": {
                "demand_forecast": float(avg_daily_demand),
                "current_inventory": current_inventory,
                "unit_cost": unit_cost,
                "lead_time_days": self.lead_time_days,
                "shelf_life_days": shelf_life_days,
                "historical_demand_std": historical_demand_std,
                "annual_demand": annual_demand,
            },
            "assumptions": {
                "service_level_target": self.service_level_target,
                "holding_cost_pct": self.holding_cost_pct,
                "ordering_cost_per_order": self.ordering_cost_per_order,
            },
        }

        metrics = InventoryMetrics(
            reorder_point=reorder_point,
            safety_stock=safety_stock,
            eoq=eoq,
            inventory_turnover=inventory_turnover,
            days_inventory_outstanding=days_inventory_outstanding,
            stockout_risk=stockout_risk,
            overstock_risk=overstock_risk,
            spoilage_risk=spoilage_risk,
            total_inventory_cost=total_inventory_cost,
            holding_cost=holding_cost,
            ordering_cost=ordering_cost,
            risk_level=risk_level,
            metadata=metadata,
        )

        self.logger.debug(
            f"Calculated inventory metrics for product: EOQ={eoq:.1f}, Risk={risk_level.value}"
        )
        return metrics

    def _calculate_reorder_point(
        self, avg_daily_demand: float, demand_std: float
    ) -> float:
        """Calculate reorder point using service level and lead time."""
        # Safety stock based on service level target
        z_score = self._get_z_score_for_service_level(self.service_level_target)
        safety_stock = z_score * demand_std * np.sqrt(self.lead_time_days)

        # Reorder point = Lead time demand + Safety stock
        lead_time_demand = avg_daily_demand * self.lead_time_days
        reorder_point = lead_time_demand + safety_stock

        return max(0, reorder_point)

    def _calculate_safety_stock(
        self, avg_daily_demand: float, demand_std: float
    ) -> float:
        """Calculate safety stock level."""
        z_score = self._get_z_score_for_service_level(self.service_level_target)
        safety_stock = z_score * demand_std * np.sqrt(self.lead_time_days)
        return max(0, safety_stock)

    def _calculate_eoq(self, annual_demand: float, unit_cost: float) -> float:
        """
        Calculate Economic Order Quantity using Wilson formula.

        EOQ = sqrt(2 * Annual Demand * Ordering Cost / Holding Cost)
        """
        if annual_demand <= 0 or unit_cost <= 0:
            return 0

        ordering_cost = self.ordering_cost_per_order
        holding_cost = unit_cost * self.holding_cost_pct

        if holding_cost <= 0:
            return annual_demand  # Order everything at once if no holding cost

        eoq = np.sqrt((2 * annual_demand * ordering_cost) / holding_cost)
        return max(1, eoq)  # Minimum EOQ of 1 unit

    def _calculate_stockout_risk(
        self, current_inventory: float, reorder_point: float, avg_daily_demand: float
    ) -> float:
        """Calculate stockout risk based on current inventory vs reorder point."""
        if avg_daily_demand <= 0:
            return 0.0

        days_of_inventory = current_inventory / avg_daily_demand

        if days_of_inventory <= 0:
            return 1.0  # Completely out of stock
        elif current_inventory <= reorder_point:
            # Risk increases as inventory approaches reorder point
            risk = 1.0 - (current_inventory / reorder_point)
            return min(1.0, max(0.0, risk))
        else:
            # Some risk if inventory is low relative to lead time
            lead_time_coverage = days_of_inventory / self.lead_time_days
            if lead_time_coverage < 1.5:
                return min(0.3, (1.5 - lead_time_coverage) / 1.5)
            else:
                return 0.0

    def _calculate_overstock_risk(
        self, current_inventory: float, eoq: float, avg_daily_demand: float
    ) -> float:
        """Calculate overstock risk based on inventory levels vs optimal."""
        if eoq <= 0 or avg_daily_demand <= 0:
            return 0.0

        # Risk if inventory is much higher than EOQ
        inventory_to_eoq_ratio = current_inventory / eoq

        if inventory_to_eoq_ratio > 3:
            return min(
                1.0, (inventory_to_eoq_ratio - 3) / 7
            )  # Scale risk up to 10x EOQ
        elif inventory_to_eoq_ratio > 2:
            return 0.3
        elif inventory_to_eoq_ratio > 1.5:
            return 0.1
        else:
            return 0.0

    def _estimate_spoilage_risk(self, days_stock: float, shelf_life_days: int) -> float:
        """Estimate spoilage risk based on inventory days vs shelf life."""
        if shelf_life_days <= 0:
            return 0.0

        # Risk increases as shelf life is approached
        shelf_life_utilization = days_stock / shelf_life_days

        if shelf_life_utilization >= 1.0:
            return 1.0  # Will definitely spoil
        elif shelf_life_utilization >= 0.8:
            return 0.8  # High risk of spoilage
        elif shelf_life_utilization >= 0.6:
            return 0.5  # Moderate risk
        elif shelf_life_utilization >= 0.4:
            return 0.2  # Low risk
        else:
            return 0.0  # Very low risk

    def _calculate_holding_cost(self, avg_inventory: float, unit_cost: float) -> float:
        """Calculate annual holding cost."""
        return avg_inventory * unit_cost * self.holding_cost_pct

    def _calculate_ordering_cost(self, annual_demand: float, eoq: float) -> float:
        """Calculate annual ordering cost."""
        if eoq <= 0:
            return 0
        orders_per_year = annual_demand / eoq
        return orders_per_year * self.ordering_cost_per_order

    def _classify_risk_level(
        self, stockout_risk: float, overstock_risk: float, spoilage_risk: float
    ) -> RiskLevel:
        """Classify overall risk level based on individual risk scores."""
        # Use maximum risk if any individual risk is critical
        max_individual_risk = max(stockout_risk, overstock_risk, spoilage_risk)

        if max_individual_risk >= 0.8:
            return RiskLevel.CRITICAL
        elif max_individual_risk >= 0.6:
            return RiskLevel.HIGH
        elif max_individual_risk >= 0.4:
            return RiskLevel.MEDIUM
        else:
            return RiskLevel.LOW

    def _get_z_score_for_service_level(self, service_level: float) -> float:
        """Get z-score for desired service level (simplified lookup table)."""
        # Common z-scores for service levels
        z_scores = {
            0.80: 0.84,  # 80% service level
            0.85: 1.04,  # 85% service level
            0.90: 1.28,  # 90% service level
            0.95: 1.65,  # 95% service level
            0.99: 2.33,  # 99% service level
        }

        # Find closest service level
        closest_level = min(z_scores.keys(), key=lambda x: abs(x - service_level))
        return z_scores[closest_level]

    def recommend_action(self, metrics: InventoryMetrics) -> List[Dict[str, Any]]:
        """
        Generate actionable recommendations based on inventory metrics.

        Args:
            metrics: InventoryMetrics object

        Returns:
            List of recommendation dictionaries with priority and description

        Example:
            >>> recommendations = manager.recommend_action(metrics)
            >>> for rec in recommendations:
            ...     print(f"{rec['priority']}: {rec['action']}")
        """
        recommendations = []

        # Stockout risk recommendations
        if metrics.stockout_risk > 0.7:
            recommendations.append(
                {
                    "priority": "CRITICAL",
                    "action": "Immediate reorder required - stockout risk critical",
                    "reason": f"Stockout risk: {metrics.stockout_risk:.1%}",
                    "suggested_quantity": metrics.eoq,
                    "timeframe": "Immediate",
                }
            )
        elif metrics.stockout_risk > 0.5:
            recommendations.append(
                {
                    "priority": "HIGH",
                    "action": "Urgent reorder recommended",
                    "reason": f"High stockout risk: {metrics.stockout_risk:.1%}",
                    "suggested_quantity": metrics.eoq * 0.8,  # Slightly less urgent
                    "timeframe": "Within 24 hours",
                }
            )
        elif metrics.stockout_risk > 0.3:
            recommendations.append(
                {
                    "priority": "MEDIUM",
                    "action": "Monitor inventory closely and plan reorder",
                    "reason": f"Moderate stockout risk: {metrics.stockout_risk:.1%}",
                    "suggested_quantity": metrics.eoq,
                    "timeframe": "Within 3-5 days",
                }
            )

        # Overstock risk recommendations
        if metrics.overstock_risk > 0.7:
            recommendations.append(
                {
                    "priority": "HIGH",
                    "action": "Reduce order quantity - significant overstock risk",
                    "reason": f"High overstock risk: {metrics.overstock_risk:.1%}",
                    "suggested_quantity": metrics.eoq * 0.6,
                    "timeframe": "Next order cycle",
                }
            )
        elif metrics.overstock_risk > 0.4:
            recommendations.append(
                {
                    "priority": "MEDIUM",
                    "action": "Consider promotional activities to reduce inventory",
                    "reason": f"Moderate overstock risk: {metrics.overstock_risk:.1%}",
                    "suggested_quantity": metrics.eoq * 0.8,
                    "timeframe": "Next 2-3 order cycles",
                }
            )

        # Spoilage risk recommendations
        if metrics.spoilage_risk > 0.7:
            recommendations.append(
                {
                    "priority": "CRITICAL",
                    "action": "Immediate action required - high spoilage risk",
                    "reason": f"Critical spoilage risk: {metrics.spoilage_risk:.1%}",
                    "suggested_action": "Discount/sell-off inventory immediately",
                    "timeframe": "Immediate",
                }
            )
        elif metrics.spoilage_risk > 0.5:
            recommendations.append(
                {
                    "priority": "HIGH",
                    "action": "Accelerate sales to prevent spoilage",
                    "reason": f"High spoilage risk: {metrics.spoilage_risk:.1%}",
                    "suggested_action": "Implement promotions or redistribute stock",
                    "timeframe": "Within 48 hours",
                }
            )

        # EOQ optimization recommendations
        current_inventory = metrics.metadata.get("input_parameters", {}).get(
            "current_inventory", metrics.eoq
        )
        if current_inventory > metrics.eoq * 1.5:
            recommendations.append(
                {
                    "priority": "MEDIUM",
                    "action": "Consider breaking down large inventory positions",
                    "reason": f"Current inventory ({current_inventory:.0f}) exceeds EOQ ({metrics.eoq:.0f}) by 50%",
                    "suggested_action": "Optimize order quantities to match EOQ",
                    "timeframe": "Next order cycle",
                }
            )

        # Cost optimization recommendations
        if metrics.days_inventory_outstanding > 60:
            recommendations.append(
                {
                    "priority": "MEDIUM",
                    "action": "Review inventory turnover - DIO too high",
                    "reason": f"Days inventory outstanding: {metrics.days_inventory_outstanding:.1f} (target: <45)",
                    "suggested_action": "Implement inventory optimization program",
                    "timeframe": "Ongoing",
                }
            )

        # Default recommendation if no issues
        if not recommendations:
            recommendations.append(
                {
                    "priority": "LOW",
                    "action": "Inventory levels optimal - continue monitoring",
                    "reason": "All metrics within acceptable ranges",
                    "suggested_action": "Maintain current ordering patterns",
                    "timeframe": "Ongoing monitoring",
                }
            )

        # Sort by priority
        priority_order = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}
        recommendations.sort(key=lambda x: priority_order.get(x["priority"], 99))

        return recommendations

    def batch_calculate_metrics(
        self,
        forecast_data: pd.DataFrame,
        inventory_data: pd.DataFrame,
        cost_data: Optional[pd.DataFrame] = None,
        groupby_cols: List[str] = None,
    ) -> pd.DataFrame:
        """
        Calculate inventory metrics for multiple products/stores in batch.

        Args:
            forecast_data: DataFrame with demand forecasts
            inventory_data: DataFrame with current inventory levels
            cost_data: Optional DataFrame with unit costs
            groupby_cols: Columns to group by (default: ['store_id', 'sku_id'])

        Returns:
            DataFrame with inventory metrics for each group
        """
        if groupby_cols is None:
            groupby_cols = ["store_id", "sku_id"]

        results = []

        # Merge data sources
        merged_data = forecast_data.copy()

        if inventory_data is not None:
            merge_cols = [col for col in groupby_cols if col in inventory_data.columns]
            if merge_cols:
                merged_data = merged_data.merge(
                    inventory_data, on=merge_cols, how="left"
                )

        if cost_data is not None:
            merge_cols = [col for col in groupby_cols if col in cost_data.columns]
            if merge_cols:
                merged_data = merged_data.merge(cost_data, on=merge_cols, how="left")

        # Calculate metrics for each group
        for group_keys, group_data in merged_data.groupby(groupby_cols):
            try:
                # Extract required values
                forecast = self._extract_forecast_value(group_data)
                inventory = self._extract_inventory_value(group_data)
                unit_cost = self._extract_unit_cost(group_data)

                # Provide defaults for missing data
                if forecast is None:
                    continue
                if inventory is None:
                    inventory = forecast * 7  # Default to 1 week of inventory
                if unit_cost is None:
                    unit_cost = 5.0  # Default unit cost

                # Calculate metrics
                metrics = self.calculate_metrics(
                    demand_forecast=forecast,
                    current_inventory=inventory,
                    unit_cost=unit_cost,
                    shelf_life_days=group_data.get("shelf_life_days", 30),
                    annual_demand=group_data.get("annual_demand"),
                )

                # Create result row
                result_row = dict(zip(groupby_cols, group_keys, strict=False))
                result_row.update(metrics.to_dict())
                results.append(result_row)

            except Exception as e:
                self.logger.warning(
                    f"Failed to calculate metrics for group {group_keys}: {e}"
                )
                # Add error result
                result_row = dict(zip(groupby_cols, group_keys, strict=False))
                result_row.update({"error": str(e), "risk_level": "ERROR"})
                results.append(result_row)

        return pd.DataFrame(results)

    def _extract_forecast_value(self, data: pd.DataFrame) -> Optional[float]:
        """Extract forecast value from DataFrame."""
        forecast_cols = [
            "demand_forecast",
            "forecast",
            "prediction",
            "y_pred",
            "avg_daily_demand",
        ]
        for col in forecast_cols:
            if col in data.columns:
                return data[col].mean()
        return None

    def _extract_inventory_value(self, data: pd.DataFrame) -> Optional[float]:
        """Extract inventory value from DataFrame."""
        inventory_cols = [
            "current_inventory",
            "inventory",
            "stock_level",
            "current_stock",
        ]
        for col in inventory_cols:
            if col in data.columns:
                return data[col].iloc[0] if len(data) > 0 else None
        return None

    def _extract_unit_cost(self, data: pd.DataFrame) -> Optional[float]:
        """Extract unit cost from DataFrame."""
        cost_cols = ["unit_cost", "cost", "price", "unit_price"]
        for col in cost_cols:
            if col in data.columns:
                return data[col].iloc[0] if len(data) > 0 else None
        return None
