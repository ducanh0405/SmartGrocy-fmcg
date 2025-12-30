"""
Demand Optimizer Module
=======================

Optimizes raw machine learning forecasts based on business constraints and
operational realities for FMCG demand forecasting.

This module transforms statistical predictions into actionable business
recommendations by applying inventory constraints, capacity limits, and
risk assessments.

Example:
    >>> optimizer = DemandOptimizer(max_inventory_days=7, min_order_quantity=10)
    >>> result = optimizer.optimize(forecasts, historical_demand, inventory, constraints)
    >>> print(f"Order quantity: {result['order_quantity']}")
    >>> print(f"Risk score: {result['risk_score']}")
"""

import numpy as np
import pandas as pd
from typing import Dict, Any, Optional, List, Union
from dataclasses import dataclass
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


@dataclass
class OptimizationConstraints:
    """Business constraints for demand optimization."""
    max_inventory_days: int = 7
    min_order_quantity: int = 10
    safety_stock_multiplier: float = 1.5
    max_capacity: Optional[float] = None
    lead_time_days: int = 7
    service_level_target: float = 0.95  # 95% service level


@dataclass
class OptimizationResult:
    """Results from demand optimization process."""
    optimized_demand: float
    order_quantity: float
    confidence_level: float
    risk_score: float
    status: str  # 'APPROVED' or 'REVIEW_NEEDED'
    recommendations: List[str]
    metadata: Dict[str, Any]


class DemandOptimizer:
    """
    Optimizes raw forecasts based on business constraints and operational realities.

    This class transforms statistical predictions into actionable business recommendations
    by applying inventory constraints, capacity limits, and risk assessments.

    Attributes:
        constraints: Business constraints for optimization
        logger: Logger instance for tracking operations

    Time Complexity: O(n) for n forecast periods
    Space Complexity: O(1) additional space beyond input data
    """

    def __init__(self,
                 max_inventory_days: int = 7,
                 min_order_quantity: int = 10,
                 safety_stock_multiplier: float = 1.5,
                 max_capacity: Optional[float] = None):
        """
        Initialize the demand optimizer with business constraints.

        Args:
            max_inventory_days: Maximum days of inventory to hold
            min_order_quantity: Minimum order quantity threshold
            safety_stock_multiplier: Multiplier for safety stock calculation
            max_capacity: Maximum capacity constraint per store/SKU
        """
        self.constraints = OptimizationConstraints(
            max_inventory_days=max_inventory_days,
            min_order_quantity=min_order_quantity,
            safety_stock_multiplier=safety_stock_multiplier,
            max_capacity=max_capacity
        )
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")

    def optimize(self,
                 forecasts: Union[pd.DataFrame, Dict[str, Any]],
                 historical_demand: Optional[pd.DataFrame] = None,
                 current_inventory: Optional[Union[pd.DataFrame, Dict[str, float]]] = None,
                 constraints: Optional[OptimizationConstraints] = None) -> OptimizationResult:
        """
        Optimize forecasts based on business constraints and operational data.

        Args:
            forecasts: Raw forecast data (DataFrame or dict with predictions)
            historical_demand: Historical demand data for context
            current_inventory: Current inventory levels
            constraints: Override default constraints

        Returns:
            OptimizationResult with optimized demand and recommendations

        Example:
            >>> forecasts = pd.DataFrame({'prediction': [100, 110, 95]})
            >>> result = optimizer.optimize(forecasts)
            >>> print(result.order_quantity)
        """
        if constraints:
            self.constraints = constraints

        # Extract forecast values
        forecast_values = self._extract_forecast_values(forecasts)
        avg_forecast = np.mean(forecast_values)

        # Calculate confidence and risk
        confidence = self._calculate_confidence(forecasts)
        risk_score = self._calculate_risk(forecast_values, current_inventory, historical_demand)

        # Calculate optimal order quantity
        order_quantity = self._calculate_order_quantity(
            avg_forecast, current_inventory, self.constraints
        )

        # Apply capacity constraints
        if self.constraints.max_capacity:
            order_quantity = min(order_quantity, self.constraints.max_capacity)

        # Ensure minimum order quantity
        order_quantity = max(order_quantity, self.constraints.min_order_quantity)

        # Determine status and recommendations
        status, recommendations = self._determine_status_and_recommendations(
            confidence, risk_score, order_quantity, self.constraints
        )

        # Create metadata
        metadata = {
            'forecast_periods': len(forecast_values),
            'avg_forecast': float(avg_forecast),
            'forecast_std': float(np.std(forecast_values)),
            'applied_constraints': {
                'max_inventory_days': self.constraints.max_inventory_days,
                'min_order_quantity': self.constraints.min_order_quantity,
                'safety_stock_multiplier': self.constraints.safety_stock_multiplier,
                'max_capacity': self.constraints.max_capacity
            }
        }

        result = OptimizationResult(
            optimized_demand=float(avg_forecast),
            order_quantity=float(order_quantity),
            confidence_level=float(confidence),
            risk_score=float(risk_score),
            status=status,
            recommendations=recommendations,
            metadata=metadata
        )

        self.logger.info(f"Optimization complete: {status} - Order: {order_quantity:.1f}, Risk: {risk_score:.3f}")
        return result

    def _extract_forecast_values(self, forecasts: Union[pd.DataFrame, Dict[str, Any]]) -> np.ndarray:
        """Extract forecast values from various input formats."""
        if isinstance(forecasts, pd.DataFrame):
            # Look for common forecast column names
            forecast_cols = ['prediction', 'forecast', 'y_pred', 'demand_forecast']
            for col in forecast_cols:
                if col in forecasts.columns:
                    return forecasts[col].values
            # If no specific column found, use first numeric column
            numeric_cols = forecasts.select_dtypes(include=[np.number]).columns
            if len(numeric_cols) > 0:
                return forecasts[numeric_cols[0]].values
        elif isinstance(forecasts, dict):
            # Look for forecast values in dict
            for key in ['predictions', 'forecasts', 'values']:
                if key in forecasts:
                    values = forecasts[key]
                    if isinstance(values, list):
                        return np.array(values)
                    return np.array([values]) if np.isscalar(values) else np.array(values)

        # Default to single value if nothing else works
        return np.array([100.0])  # Default fallback

    def _calculate_confidence(self, forecasts: Union[pd.DataFrame, Dict[str, Any]]) -> float:
        """
        Calculate forecast confidence based on prediction intervals or variance.

        Returns:
            Confidence score between 0 and 1
        """
        forecast_values = self._extract_forecast_values(forecasts)

        if len(forecast_values) <= 1:
            return 0.5  # Default moderate confidence

        # Calculate coefficient of variation as proxy for confidence
        mean_val = np.mean(forecast_values)
        std_val = np.std(forecast_values)

        if mean_val == 0:
            return 0.5

        cv = std_val / mean_val  # Coefficient of variation

        # Convert CV to confidence score (lower CV = higher confidence)
        # CV < 0.1: very high confidence (0.9)
        # CV 0.1-0.3: high confidence (0.7-0.9)
        # CV > 0.3: low confidence (0.3-0.7)
        if cv < 0.1:
            confidence = 0.9
        elif cv < 0.3:
            confidence = 0.8 - (cv - 0.1) * 3.33  # Linear interpolation
        else:
            confidence = max(0.3, 0.7 - (cv - 0.3) * 2.0)

        # Check for prediction intervals if available
        if isinstance(forecasts, pd.DataFrame):
            interval_cols = ['y_lower', 'y_upper', 'lower_bound', 'upper_bound']
            for lower_col in interval_cols[:2]:  # lower bounds
                for upper_col in interval_cols[2:]:  # upper bounds
                    if lower_col in forecasts.columns and upper_col in forecasts.columns:
                        lower = forecasts[lower_col].mean()
                        upper = forecasts[upper_col].mean()
                        mean_val = forecasts[forecast_values].mean() if hasattr(forecasts, forecast_values) else mean_val

                        if mean_val > 0 and lower < upper:
                            interval_width = (upper - lower) / mean_val
                            # Narrower intervals = higher confidence
                            interval_confidence = max(0.3, 1.0 - interval_width)
                            confidence = min(confidence, interval_confidence)
                        break

        return min(1.0, max(0.0, confidence))

    def _calculate_risk(self,
                        forecast_values: np.ndarray,
                        current_inventory: Optional[Union[pd.DataFrame, Dict[str, float]]],
                        historical_demand: Optional[pd.DataFrame]) -> float:
        """
        Calculate demand-supply risk score.

        Returns:
            Risk score between 0 (low risk) and 1 (high risk)
        """
        base_risk = 0.3  # Base moderate risk

        # Factor 1: Forecast variability
        if len(forecast_values) > 1:
            cv = np.std(forecast_values) / np.mean(forecast_values)
            variability_risk = min(1.0, cv * 2.0)  # Scale CV to 0-1 range
            base_risk += variability_risk * 0.3

        # Factor 2: Inventory coverage
        inventory_days = 30  # Default assumption
        if current_inventory is not None:
            if isinstance(current_inventory, dict) and 'current_stock' in current_inventory:
                current_stock = current_inventory['current_stock']
                avg_demand = np.mean(forecast_values)
                if avg_demand > 0:
                    inventory_days = current_stock / avg_demand

            inventory_risk = 0.0
            if inventory_days < 7:
                inventory_risk = (7 - inventory_days) / 7 * 0.4  # High risk if < 7 days
            elif inventory_days > 30:
                inventory_risk = min(0.2, (inventory_days - 30) / 30 * 0.2)  # Some risk for overstock
            base_risk += inventory_risk

        # Factor 3: Historical volatility
        if historical_demand is not None and len(historical_demand) > 1:
            if isinstance(historical_demand, pd.DataFrame):
                demand_cols = ['units_sold', 'quantity', 'demand']
                for col in demand_cols:
                    if col in historical_demand.columns:
                        hist_values = historical_demand[col].values
                        hist_cv = np.std(hist_values) / np.mean(hist_values) if np.mean(hist_values) > 0 else 0
                        hist_risk = min(0.3, hist_cv)
                        base_risk += hist_risk
                        break

        return min(1.0, max(0.0, base_risk))

    def _calculate_order_quantity(self,
                                 avg_demand: float,
                                 current_inventory: Optional[Union[pd.DataFrame, Dict[str, float]]],
                                 constraints: OptimizationConstraints) -> float:
        """
        Calculate optimal order quantity based on demand and inventory.

        Uses a combination of EOQ principles and safety stock calculations.
        """
        # Base order quantity on forecasted demand
        base_order = avg_demand * constraints.max_inventory_days

        # Adjust for current inventory if available
        if current_inventory is not None:
            current_stock = 0
            if isinstance(current_inventory, dict) and 'current_stock' in current_inventory:
                current_stock = current_inventory['current_stock']
            elif isinstance(current_inventory, pd.DataFrame) and len(current_inventory) > 0:
                # Try to find inventory column
                inv_cols = ['current_stock', 'inventory', 'stock_level']
                for col in inv_cols:
                    if col in current_inventory.columns:
                        current_stock = current_inventory[col].iloc[0]
                        break

            # Calculate net requirement
            safety_stock = avg_demand * constraints.safety_stock_multiplier * np.sqrt(constraints.lead_time_days)
            reorder_point = (avg_demand * constraints.lead_time_days) + safety_stock

            if current_stock < reorder_point:
                base_order = max(base_order, reorder_point - current_stock + (avg_demand * constraints.lead_time_days))

        return max(constraints.min_order_quantity, base_order)

    def _determine_status_and_recommendations(self,
                                             confidence: float,
                                             risk_score: float,
                                             order_quantity: float,
                                             constraints: OptimizationConstraints) -> tuple[str, List[str]]:
        """
        Determine optimization status and generate recommendations.
        """
        recommendations = []
        status = "APPROVED"

        # High risk conditions
        if risk_score > 0.7:
            status = "REVIEW_NEEDED"
            recommendations.append("High risk detected - manual review recommended")
        elif risk_score > 0.5:
            recommendations.append("Moderate risk - monitor inventory closely")

        # Low confidence conditions
        if confidence < 0.6:
            status = "REVIEW_NEEDED"
            recommendations.append("Low forecast confidence - consider alternative data sources")
        elif confidence < 0.8:
            recommendations.append("Moderate forecast confidence - validate with recent sales data")

        # Order quantity issues
        if order_quantity < constraints.min_order_quantity * 1.2:
            recommendations.append(f"Order quantity near minimum threshold ({constraints.min_order_quantity})")
        elif constraints.max_capacity and order_quantity > constraints.max_capacity * 0.9:
            recommendations.append(f"Order quantity approaching capacity limit ({constraints.max_capacity})")

        if not recommendations:
            recommendations.append("Optimization parameters within normal ranges")

        return status, recommendations

    def batch_optimize(self,
                      forecast_data: pd.DataFrame,
                      inventory_data: Optional[pd.DataFrame] = None,
                      groupby_cols: List[str] = None) -> pd.DataFrame:
        """
        Perform batch optimization across multiple products/stores.

        Args:
            forecast_data: DataFrame with forecasts for multiple items
            inventory_data: Optional inventory data
            groupby_cols: Columns to group by (e.g., ['store_id', 'sku_id'])

        Returns:
            DataFrame with optimization results for each group
        """
        if groupby_cols is None:
            groupby_cols = ['store_id', 'sku_id']

        results = []

        for group_keys, group_data in forecast_data.groupby(groupby_cols):
            try:
                # Get inventory for this group if available
                group_inventory = None
                if inventory_data is not None:
                    mask = True
                    for i, col in enumerate(groupby_cols):
                        if col in inventory_data.columns:
                            mask &= (inventory_data[col] == group_keys[i])
                    group_inventory = inventory_data[mask] if mask.any() else None

                # Optimize for this group
                result = self.optimize(group_data, current_inventory=group_inventory)

                # Create result row
                result_row = dict(zip(groupby_cols, group_keys))
                result_row.update({
                    'optimized_demand': result.optimized_demand,
                    'order_quantity': result.order_quantity,
                    'confidence_level': result.confidence_level,
                    'risk_score': result.risk_score,
                    'status': result.status,
                    'recommendations': '; '.join(result.recommendations)
                })
                results.append(result_row)

            except Exception as e:
                self.logger.warning(f"Failed to optimize group {group_keys}: {e}")
                # Add error result
                result_row = dict(zip(groupby_cols, group_keys))
                result_row.update({
                    'optimized_demand': 0,
                    'order_quantity': 0,
                    'confidence_level': 0,
                    'risk_score': 1.0,
                    'status': 'ERROR',
                    'recommendations': f'Optimization failed: {str(e)}'
                })
                results.append(result_row)

        return pd.DataFrame(results)