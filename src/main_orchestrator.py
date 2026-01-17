"""
Main Orchestrator - Daily Batch Pipeline

Coordinates all modules with real data flow:
1. Data Ingestion
2. Dynamic Pricing (real optimizer)
3. Demand Forecasting (with price adjustments)
4. Inventory Optimization (real manager with EOQ)
5. LLM Insights (using actual results)
"""

import time
from datetime import datetime
from typing import Dict, Any

import schedule

from src.core.utils.alerting import send_slack_alert
from src.core.utils.logging_config import setup_logger
from src.modules.demand_forecasting.pipeline import run_forecasting
from src.modules.dynamic_pricing.pipeline import run_pricing
from src.modules.inventory_management.pipeline import run_inventory
from src.modules.llm_insights.insight_generator import InsightGenerator

# Setup Enterprise Logger
logger = setup_logger(__name__)


def _extract_real_summary(
    forecast_results: Dict[str, Any],
    pricing_results: Dict[str, Any],
    inventory_orders: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Extract real metrics from pipeline results for insights generation.
    
    Args:
        forecast_results: Output from forecasting step
        pricing_results: Output from pricing step
        inventory_orders: Output from inventory step
        
    Returns:
        Summary dict with real metrics
    """
    # Extract forecast metrics
    predictions = forecast_results.get("predictions", [])
    total_demand = sum(p.get("expected_demand", 0) for p in predictions)
    
    # Extract pricing metrics
    price_updates = pricing_results.get("price_updates", {})
    full_pricing = pricing_results.get("full_results", {})
    pricing_summary = full_pricing.get("summary", {})
    
    # Calculate estimated revenue from pricing
    estimated_revenue = 0.0
    for sku_id, update in price_updates.items():
        new_price = update.get("new_price", 0)
        # Find corresponding demand
        for pred in predictions:
            if pred.get("sku_id") == sku_id:
                estimated_revenue += new_price * pred.get("expected_demand", 0)
                break
    
    # Extract inventory metrics
    total_orders = sum(len(items) for items in inventory_orders.values())
    
    # Find highest risk SKU
    risk_sku = "N/A"
    risk_prob = 0.0
    for store_orders in inventory_orders.values():
        for order in store_orders:
            # Check if this has risk info
            if "stockout_risk" in str(order):
                risk_sku = order.get("sku_id", risk_sku)
    
    return {
        "total_skus_forecasted": len(predictions),
        "total_demand": round(total_demand, 0),
        "estimated_revenue": round(estimated_revenue, 2),
        "price_changes": len(price_updates),
        "clearance_count": pricing_summary.get("clearance_count", 0),
        "premium_count": pricing_summary.get("premium_count", 0),
        "total_orders": total_orders,
        "stores_with_orders": len(inventory_orders),
        "high_risk_sku": risk_sku,
    }


def daily_job():
    """
    Daily Batch Operation with REAL module integration:
    
    1. Data Ingestion & Quality Check
    2. Dynamic Pricing (using real PricingOptimizer)
    3. Demand Forecasting (with price adjustments via elasticity)
    4. Inventory Optimization (using real InventoryManager with EOQ)
    5. LLM Insights (using actual pipeline results)
    """
    job_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    logger.info("=" * 60)
    logger.info("STARTING DAILY BATCH JOB", extra={"job_id": job_id})
    logger.info("=" * 60)

    try:
        # =====================================================================
        # Step 1: Data Ingestion & Quality Check
        # =====================================================================
        logger.info(
            "Step 1: Ingesting Data...",
            extra={"pipeline_step": "ingestion", "job_id": job_id}
        )
        # TODO: Implement real data ingestion from database/files
        # For now, the individual pipelines handle their own data loading
        
        # =====================================================================
        # Step 2: Dynamic Pricing
        # =====================================================================
        logger.info(
            "Step 2: Calculating Dynamic Prices...",
            extra={"pipeline_step": "pricing", "job_id": job_id}
        )
        pricing_results = run_pricing(job_id=job_id)
        price_updates = pricing_results.get("price_updates", {})
        logger.info(
            f"Pricing complete: {len(price_updates)} SKUs optimized",
            extra={"job_id": job_id}
        )

        # =====================================================================
        # Step 3: Demand Forecasting (receives price updates for elasticity)
        # =====================================================================
        logger.info(
            "Step 3: Running Forecast Model...",
            extra={"pipeline_step": "forecasting", "job_id": job_id}
        )
        forecast_results = run_forecasting(price_updates, job_id=job_id)
        logger.info(
            f"Forecasting complete: {len(forecast_results.get('predictions', forecast_results))} SKUs",
            extra={"job_id": job_id}
        )

        # =====================================================================
        # Step 4: Inventory Optimization (receives forecasts)
        # =====================================================================
        logger.info(
            "Step 4: Calculating Replenishment (EOQ)...",
            extra={"pipeline_step": "inventory", "job_id": job_id}
        )
        inventory_orders = run_inventory(forecast_results, job_id=job_id)
        total_orders = sum(len(items) for items in inventory_orders.values())
        logger.info(
            f"Inventory optimization complete: {total_orders} reorder recommendations",
            extra={"job_id": job_id}
        )

        # =====================================================================
        # Step 5: Generate LLM Insights (using REAL data from all modules)
        # =====================================================================
        logger.info(
            "Step 5: Generating AI Insights...",
            extra={"pipeline_step": "ai_insights", "job_id": job_id}
        )
        
        # Extract real summary from pipeline results
        real_summary = _extract_real_summary(
            forecast_results=forecast_results,
            pricing_results=pricing_results,
            inventory_orders=inventory_orders,
        )
        real_summary["job_id"] = job_id
        
        # Initialize InsightGenerator and generate insights
        try:
            insight_generator = InsightGenerator()
            
            # Prepare data structures for insight generation
            forecasts_dict = {
                "predictions": forecast_results.get("predictions", []),
                "summary": real_summary,
            }
            
            inventory_dict = {
                "recommendations": [],
                "orders": inventory_orders,
            }
            # Flatten orders to recommendations format
            for store_orders in inventory_orders.values():
                for order in store_orders:
                    inventory_dict["recommendations"].append(order)
            
            pricing_dict = pricing_results.get("full_results", {
                "pricing_strategies": list(price_updates.values()),
                "summary": real_summary,
            })
            
            # Generate comprehensive insights
            insights = insight_generator.generate_insights(
                forecasts=forecasts_dict,
                inventory=inventory_dict,
                pricing=pricing_dict,
            )
            
            # Save insights
            insight_generator.save_insights(
                insights=insights,
                output_path=f"data/5_business/daily_insights_{job_id}.json",
            )
            
            logger.info(
                "AI Insights generated successfully",
                extra={"job_id": job_id}
            )
            
        except Exception as insight_error:
            logger.warning(
                f"AI Insights generation failed (non-critical): {insight_error}",
                extra={"job_id": job_id}
            )

        # =====================================================================
        # Job Complete
        # =====================================================================
        logger.info("=" * 60)
        logger.info("DAILY JOB COMPLETED SUCCESSFULLY", extra={"job_id": job_id})
        logger.info(f"Summary: {real_summary}")
        logger.info("=" * 60)
        
        send_slack_alert(
            f"✅ Daily Pipeline {job_id} completed successfully.\n"
            f"- Forecasted: {real_summary['total_skus_forecasted']} SKUs\n"
            f"- Price changes: {real_summary['price_changes']}\n"
            f"- Reorder recommendations: {real_summary['total_orders']}",
            level="INFO"
        )

    except Exception as e:
        logger.critical(
            "JOB FAILED",
            extra={"error": str(e), "job_id": job_id},
            exc_info=True
        )
        send_slack_alert(
            f"🚨 Daily Pipeline {job_id} CRASHED!\nError: {str(e)}",
            level="ERROR"
        )
        raise


def start_scheduler():
    """Start the daily job scheduler."""
    # Schedule to run at 02:00 AM every day
    schedule.every().day.at("02:00").do(daily_job)

    logger.info(
        "Orchestrator started. Waiting for next schedule (02:00 AM daily)...",
        extra={"service": "orchestrator"}
    )

    # Uncomment to run once immediately for verification (dev mode)
    # daily_job()

    while True:
        schedule.run_pending()
        time.sleep(60)


if __name__ == "__main__":
    start_scheduler()
