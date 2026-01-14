
import time
import schedule
import logging
from datetime import datetime
from src.core.utils.logging_config import setup_logger
from src.core.utils.alerting import send_slack_alert

# Pipeline Steps
from src.modules.demand_forecasting.pipeline import run_forecasting
from src.modules.dynamic_pricing.pipeline import run_pricing
from src.modules.inventory_management.pipeline import run_inventory
from src.modules.llm_insights.batch_generator import generate_daily_insights_batch

# Setup Enterprise Logger
logger = setup_logger(__name__)

def daily_job():
    """
    Daily Batch Operation:
    1. Data Ingestion (Mock)
    2. Dynamic Pricing
    3. Demand Forecasting
    4. Inventory Optimization
    5. Batch AI Insights (Cached)
    """
    job_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    logger.info("=== STARTING DAILY BATCH JOB ===", extra={"job_id": job_id})
    
    try:
        # 1. Data Ingestion & Quality Check
        logger.info("Step 1: Ingesting Data...", extra={"pipeline_step": "ingestion", "job_id": job_id})
        # (Mocking ingestion for now)
        
        # 2. Dynamic Pricing
        logger.info("Step 2: Calculating Dynamic Prices...", extra={"pipeline_step": "pricing", "job_id": job_id})
        price_updates = run_pricing(job_id=job_id)
        
        # 3. Demand Forecasting (Dependent on new prices)
        logger.info("Step 3: Running Forecast Model...", extra={"pipeline_step": "forecasting", "job_id": job_id})
        forecast_results = run_forecasting(price_updates, job_id=job_id)
        
        # 4. Inventory Optimization
        logger.info("Step 4: Calculating Replenishment (EOQ)...", extra={"pipeline_step": "inventory", "job_id": job_id})
        orders = run_inventory(forecast_results, job_id=job_id)
        
        # 5. Generate AI Report (Batch Cache)
        logger.info("Step 5: Generating Batch AI Insights...", extra={"pipeline_step": "ai_insights", "job_id": job_id})
        
        # Prepare valid data verification summary for the prompt
        # In a real scenario, these numbers would come from the previous steps' returns
        data_summary = {
            "job_id": job_id,
            "revenue": 150000, # Mock value
            "risk_sku": "SKU_12345", # Mock value
            "risk_prob": 85, # Mock value
            "total_orders": len(orders),
            "total_items": sum(len(items) for items in orders.values()) if orders else 0
        }
        
        generate_daily_insights_batch(data_summary, output_path=f"data/daily_insights_{job_id}.json")
        
        logger.info("=== DAILY JOB COMPLETED SUCCESSFULLY ===", extra={"job_id": job_id})
        send_slack_alert(f"✅ Daily Pipeline {job_id} completed successfully.", level="INFO")
        
    except Exception as e:
        logger.critical("=== JOB FAILED ===", extra={"error": str(e), "job_id": job_id})
        send_slack_alert(f"🚨 Daily Pipeline {job_id} CRASHED!\nError: {str(e)}", level="ERROR")

def start_scheduler():
    # Schedule to run at 02:00 AM every day
    schedule.every().day.at("02:00").do(daily_job)
    
    logger.info("Orchestrator started. Waiting for next schedule...", extra={"service": "orchestrator"})
    
    # Run once immediately for verification (Optional, usually for dev)
    # daily_job() 
    
    while True:
        schedule.run_pending()
        time.sleep(60)

if __name__ == "__main__":
    start_scheduler()
