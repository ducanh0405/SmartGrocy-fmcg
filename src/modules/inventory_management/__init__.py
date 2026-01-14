"""
Inventory Management Module - Refactored for Modular Architecture

Consumes demand forecasts and optimizes inventory levels.
"""

import json
import logging
from pathlib import Path
from typing import Dict, Optional

import pandas as pd

from .inventory_manager import InventoryManager, InventoryMetrics, RiskLevel

__all__ = ["InventoryOptimizer", "InventoryManager", "InventoryMetrics", "RiskLevel"]


class InventoryOptimizer:
    """
    Optimize inventory levels based on demand forecasts.

    Consumes output from demand forecasting module and generates
    inventory recommendations.
    """

    def __init__(
        self,
        output_dir: str = "data/5_business",
        logger: Optional[logging.Logger] = None,
    ):
        """
        Initialize inventory optimizer.

        Args:
            output_dir: Directory to save inventory recommendations
            logger: Optional logger instance
        """
        self.output_dir = Path(output_dir)
        self.logger = logger or self._setup_logger()

        # Initialize inventory manager with default parameters
        self.inventory_manager = InventoryManager(
            lead_time_days=7,
            holding_cost_pct=0.15,
            shortage_cost_pct=0.30,
            service_level_target=0.95,
        )

    def _setup_logger(self) -> logging.Logger:
        """Setup default logger."""
        logger = logging.getLogger("InventoryOptimizer")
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
        self, forecasts_data: Dict, current_inventory_df: Optional[pd.DataFrame] = None
    ) -> Dict:
        """
        Optimize inventory based on demand forecasts.

        Args:
            forecasts_data: Demand forecasts from forecasting module
            current_inventory_df: Current inventory levels (optional)

        Returns:
            Dictionary with inventory recommendations
        """
        self.logger.info("=" * 60)
        self.logger.info("INVENTORY OPTIMIZATION - Starting")
        self.logger.info("=" * 60)

        # Extract predictions from forecasts
        predictions = forecasts_data.get("predictions", [])

        if not predictions:
            self.logger.warning("No predictions found in forecasts data")
            return {}

        recommendations = []
        summary_stats = {
            "total_skus": 0,
            "reorder_needed": 0,
            "stockout_risk_count": 0,
            "overstock_risk_count": 0,
            "risk_distribution": {"LOW": 0, "MEDIUM": 0, "HIGH": 0, "CRITICAL": 0},
        }

        for pred in predictions:
            try:
                # Extract data
                store_id = pred.get("store_id")
                sku_id = pred.get("sku_id")
                expected_demand = pred.get("expected_demand", pred.get("q_50", 0))

                # Get current inventory (use forecast as placeholder if not available)
                if current_inventory_df is not None:
                    mask = (current_inventory_df["store_id"] == store_id) & (
                        current_inventory_df["sku_id"] == sku_id
                    )
                    if mask.any():
                        current_stock = current_inventory_df.loc[
                            mask, "stock_on_hand"
                        ].iloc[0]
                    else:
                        current_stock = expected_demand * 5  # Default: 5 days of stock
                else:
                    current_stock = expected_demand * 5

                # Assume unit cost (in real implementation, load from database)
                unit_cost = 5.0

                # Calculate metrics
                metrics = self.inventory_manager.calculate_metrics(
                    demand_forecast=expected_demand,
                    current_inventory=current_stock,
                    unit_cost=unit_cost,
                )

                # Generate recommendation
                actions = self.inventory_manager.recommend_action(metrics)
                primary_action = actions[0] if actions else {}

                # Determine action type
                if metrics.stockout_risk > 0.5:
                    action_type = "REORDER"
                    summary_stats["reorder_needed"] += 1
                elif metrics.overstock_risk > 0.5:
                    action_type = "REDUCE"
                else:
                    action_type = "MAINTAIN"

                # Count risks
                if metrics.stockout_risk > 0.5:
                    summary_stats["stockout_risk_count"] += 1
                if metrics.overstock_risk > 0.5:
                    summary_stats["overstock_risk_count"] += 1

                # Risk distribution
                summary_stats["risk_distribution"][metrics.risk_level.value] += 1

                recommendation = {
                    "store_id": store_id,
                    "sku_id": sku_id,
                    "current_stock": int(current_stock),
                    "recommended_stock": int(
                        metrics.reorder_point + metrics.safety_stock
                    ),
                    "reorder_quantity": int(max(0, metrics.eoq - current_stock)),
                    "safety_stock": int(metrics.safety_stock),
                    "reorder_point": int(metrics.reorder_point),
                    "stockout_risk": metrics.risk_level.value
                    if metrics.stockout_risk > 0.3
                    else "LOW",
                    "overstock_risk": metrics.risk_level.value
                    if metrics.overstock_risk > 0.3
                    else "LOW",
                    "action": action_type,
                    "priority": primary_action.get("priority", "LOW"),
                    "recommendation": primary_action.get(
                        "action", "Maintain current levels"
                    ),
                }

                recommendations.append(recommendation)
                summary_stats["total_skus"] += 1

            except Exception as e:
                self.logger.error(
                    f"Failed to optimize inventory for {store_id}/{sku_id}: {e}"
                )
                continue

        # Build output
        output = {
            "generated_date": pd.Timestamp.now().strftime("%Y-%m-%d"),
            "recommendations": recommendations,
            "summary": summary_stats,
        }

        self.logger.info("=" * 60)
        self.logger.info("INVENTORY OPTIMIZATION COMPLETE")
        self.logger.info(f"Total SKUs processed: {summary_stats['total_skus']}")
        self.logger.info(f"Reorders needed: {summary_stats['reorder_needed']}")
        self.logger.info(f"Stockout risks: {summary_stats['stockout_risk_count']}")
        self.logger.info("=" * 60)

        return output

    def save_recommendations(self, recommendations: Dict, output_path: str) -> None:
        """
        Save inventory recommendations to JSON file.

        Args:
            recommendations: Recommendations dictionary
            output_path: Path to save JSON file
        """
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        with open(output_file, "w") as f:
            json.dump(recommendations, f, indent=2)

        self.logger.info(f"[OK] Saved inventory recommendations to {output_file}")
