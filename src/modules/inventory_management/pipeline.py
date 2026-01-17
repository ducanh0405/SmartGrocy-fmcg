"""
Inventory Management Pipeline

Integrates with InventoryManager for real inventory optimization.
"""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

from src.core.utils.logging_config import setup_logger
from src.modules.inventory_management.inventory_manager import (
    InventoryManager,
    InventoryMetrics,
)

logger = setup_logger(__name__)


def run_inventory(
    forecast_results: Dict,
    job_id: str,
    inventory_data_df: Optional[pd.DataFrame] = None,
    lead_time_days: int = 7,
    service_level_target: float = 0.95,
) -> Dict[str, List[Dict[str, Any]]]:
    """
    Run Inventory Optimization (EOQ/Reorder) with real InventoryManager.
    
    Args:
        forecast_results: Output from forecasting step (contains predictions)
        job_id: Unique job identifier
        inventory_data_df: Current inventory levels DataFrame
                          (columns: store_id, sku_id, current_stock, unit_cost, shelf_life_days)
        lead_time_days: Average replenishment lead time
        service_level_target: Target service level (0.95 = 95%)
        
    Returns:
        Dict of replenishment orders grouped by store_id
    """
    logger.info(f"[{job_id}] Starting Inventory Optimization Pipeline...")
    
    # Initialize real inventory manager
    manager = InventoryManager(
        lead_time_days=lead_time_days,
        service_level_target=service_level_target,
    )
    
    # Extract predictions from forecast results
    predictions = []
    if isinstance(forecast_results, dict):
        predictions = forecast_results.get("predictions", [])
        # Handle case where forecast_results is a simple sku -> data mapping
        if not predictions and forecast_results:
            for sku_id, data in forecast_results.items():
                if isinstance(data, dict):
                    predictions.append({
                        "sku_id": sku_id,
                        "store_id": data.get("store_id", "STORE_001"),
                        "expected_demand": data.get("expected_demand", data.get("forecast", 50)),
                    })
    
    # Build inventory lookup from DataFrame
    inventory_lookup = {}
    if inventory_data_df is not None:
        for _, row in inventory_data_df.iterrows():
            key = (row.get("store_id", "STORE_001"), row["sku_id"])
            inventory_lookup[key] = {
                "current_stock": row.get("current_stock", row.get("quantity", 100)),
                "unit_cost": row.get("unit_cost", row.get("cost", 10.0)),
                "shelf_life_days": row.get("shelf_life_days", 30),
            }
    
    # Process each SKU prediction
    orders: Dict[str, List[Dict[str, Any]]] = {}
    recommendations: List[Dict[str, Any]] = []
    
    for pred in predictions:
        sku_id = pred.get("sku_id")
        store_id = pred.get("store_id", "STORE_001")
        expected_demand = pred.get("expected_demand", pred.get("q_50", 50))
        
        # Get inventory data for this SKU
        inv_data = inventory_lookup.get(
            (store_id, sku_id),
            {"current_stock": 100, "unit_cost": 10.0, "shelf_life_days": 30}
        )
        
        current_stock = inv_data["current_stock"]
        unit_cost = inv_data["unit_cost"]
        shelf_life_days = inv_data.get("shelf_life_days")
        
        try:
            # Calculate real inventory metrics
            metrics: InventoryMetrics = manager.calculate_metrics(
                demand_forecast=expected_demand,
                current_inventory=current_stock,
                unit_cost=unit_cost,
                shelf_life_days=shelf_life_days,
            )
            
            # Get action recommendations
            actions = manager.recommend_action(metrics)
            
            # Build recommendation record
            rec = {
                "sku_id": sku_id,
                "store_id": store_id,
                "current_stock": current_stock,
                "expected_demand": expected_demand,
                "reorder_point": round(metrics.reorder_point, 2),
                "safety_stock": round(metrics.safety_stock, 2),
                "eoq": round(metrics.eoq, 2),
                "stockout_risk": round(metrics.stockout_risk, 4),
                "overstock_risk": round(metrics.overstock_risk, 4),
                "spoilage_risk": round(metrics.spoilage_risk, 4),
                "risk_level": metrics.risk_level.value,
                "actions": actions,
            }
            recommendations.append(rec)
            
            # Determine if reorder is needed
            needs_reorder = (
                current_stock <= metrics.reorder_point
                or metrics.stockout_risk > 0.5
            )
            
            if needs_reorder:
                # Calculate order quantity
                order_qty = max(
                    metrics.eoq,
                    metrics.reorder_point - current_stock + metrics.safety_stock
                )
                
                # Add to orders
                if store_id not in orders:
                    orders[store_id] = []
                
                orders[store_id].append({
                    "sku_id": sku_id,
                    "quantity": round(order_qty, 0),
                    "reason": f"Stockout risk: {metrics.stockout_risk:.1%}, below reorder point",
                    "priority": actions[0]["priority"] if actions else "MEDIUM",
                    "eoq": round(metrics.eoq, 2),
                    "reorder_point": round(metrics.reorder_point, 2),
                })
                
        except Exception as e:
            logger.warning(f"[{job_id}] Failed to calculate metrics for {sku_id}: {e}")
            # Fallback to simple logic
            if current_stock < expected_demand * 1.5:
                if store_id not in orders:
                    orders[store_id] = []
                orders[store_id].append({
                    "sku_id": sku_id,
                    "quantity": max(50, expected_demand * 2),
                    "reason": "Fallback: Low stock relative to demand",
                    "priority": "MEDIUM",
                })
    
    # Save recommendations to file
    output_dir = Path("data/5_business")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    output_file = output_dir / f"inventory_recommendations_{job_id}.json"
    try:
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump({
                "job_id": job_id,
                "recommendations": recommendations,
                "orders": orders,
                "summary": {
                    "total_skus": len(recommendations),
                    "total_orders": sum(len(v) for v in orders.values()),
                    "stores_with_orders": len(orders),
                },
            }, f, indent=2, default=str)
        logger.info(f"[{job_id}] Saved recommendations to {output_file}")
    except Exception as e:
        logger.warning(f"[{job_id}] Failed to save recommendations: {e}")
    
    total_orders = sum(len(v) for v in orders.values())
    logger.info(
        f"[{job_id}] Inventory Optimization complete. "
        f"Generated {total_orders} orders for {len(orders)} stores."
    )
    
    return orders
