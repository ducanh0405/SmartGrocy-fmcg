"""
Dynamic Pricing Pipeline

Integrates with PricingOptimizer for real price optimization.
"""

from typing import Dict, Optional

import pandas as pd

from src.core.utils.logging_config import setup_logger
from src.modules.dynamic_pricing.pricing_optimizer import PricingOptimizer

logger = setup_logger(__name__)


def run_pricing(
    job_id: str,
    forecasts_data: Optional[Dict] = None,
    inventory_data: Optional[Dict] = None,
    current_prices_df: Optional[pd.DataFrame] = None,
    cost_data_df: Optional[pd.DataFrame] = None,
    competitor_prices_df: Optional[pd.DataFrame] = None,
) -> Dict:
    """
    Run Dynamic Pricing optimization with real optimizer.
    
    Args:
        job_id: Unique job identifier
        forecasts_data: Demand forecasts from forecasting module
        inventory_data: Inventory recommendations from inventory module
        current_prices_df: Current prices DataFrame
        cost_data_df: Unit costs DataFrame
        competitor_prices_df: Competitor prices DataFrame
        
    Returns:
        Dict of price updates with optimization results
    """
    logger.info(f"[{job_id}] Starting Dynamic Pricing Pipeline...")
    
    # Initialize real optimizer
    optimizer = PricingOptimizer(
        output_dir="data/5_business",
        min_margin_pct=5.0,
        max_premium_over_competitor_pct=20.0,
    )
    
    # Prepare default data if not provided (for backward compatibility)
    if forecasts_data is None:
        logger.warning(f"[{job_id}] No forecast data provided, using mock predictions")
        forecasts_data = {
            "predictions": [
                {"store_id": "STORE_001", "sku_id": "SKU001", "expected_demand": 100},
                {"store_id": "STORE_001", "sku_id": "SKU002", "expected_demand": 250},
            ],
            "generated_at": pd.Timestamp.now().isoformat(),
        }
    
    if inventory_data is None:
        logger.warning(f"[{job_id}] No inventory data provided, using mock recommendations")
        inventory_data = {
            "recommendations": [
                {
                    "store_id": "STORE_001",
                    "sku_id": "SKU001",
                    "action": "reorder",
                    "current_stock": 50,
                    "days_of_supply": 5,
                },
                {
                    "store_id": "STORE_001",
                    "sku_id": "SKU002",
                    "action": "hold",
                    "current_stock": 500,
                    "days_of_supply": 20,
                },
            ]
        }
    
    # Run real optimization
    try:
        pricing_results = optimizer.optimize(
            forecasts_data=forecasts_data,
            inventory_data=inventory_data,
            current_prices_df=current_prices_df,
            cost_data_df=cost_data_df,
            competitor_prices_df=competitor_prices_df,
        )
        
        # Extract price updates in simple format for backward compatibility
        price_updates = {}
        for strategy in pricing_results.get("pricing_strategies", []):
            sku_id = strategy.get("sku_id")
            if sku_id:
                price_updates[sku_id] = {
                    "old_price": strategy.get("current_price", 0),
                    "new_price": strategy.get("recommended_price", 0),
                    "strategy": strategy.get("strategy", "maintain"),
                    "reason": strategy.get("reason", ""),
                }
        
        logger.info(
            f"[{job_id}] Dynamic Pricing complete. "
            f"Optimized {len(price_updates)} SKUs. "
            f"Summary: {pricing_results.get('summary', {})}"
        )
        
        return {
            "price_updates": price_updates,
            "full_results": pricing_results,
            "job_id": job_id,
        }
        
    except Exception as e:
        logger.error(f"[{job_id}] Pricing optimization failed: {e}")
        # Return minimal fallback
        return {
            "price_updates": {},
            "error": str(e),
            "job_id": job_id,
        }
