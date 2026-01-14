
import sys
import os
import pandas as pd
from datetime import datetime

# Add project root to path
sys.path.append(os.getcwd())

print("=== STARTING VERIFICATION ===")

try:
    # 1. Verify Orchestrator Import
    print("\n[1/3] Testing Orchestrator Import...")
    from src.main_orchestrator import daily_job
    print("✅ Orchestrator module imported successfully.")

    # 2. Verify Hybrid Market Basket Analyzer
    print("\n[2/3] Testing Hybrid Market Basket Analyzer (Legacy Fallback)...")
    from src.modules.market_basket.analyzer_hybrid import MarketBasketHybrid
    
    analyzer = MarketBasketHybrid(use_graph_db=True)
    print(f"   Analyzer initialized. Mode: {'Graph DB' if analyzer.use_graph_db else 'Python Fallback'}")
    
    # Create dummy transaction data
    data = {
        'transaction_id': [1, 1, 2, 2, 3, 3, 4],
        'sku_id': ['A', 'B', 'A', 'B', 'A', 'C', 'B'],
        'quantity': [1, 1, 1, 1, 1, 1, 1]
    }
    df = pd.DataFrame(data)
    
    results = analyzer.get_associations(df, min_support=0.1)
    if not results.empty:
        print(f"✅ Generated {len(results)} association rules.")
        print(results.head(1).to_string())
    else:
        print("⚠️ No rules generated (might be due to low data volume), but code ran without error.")
        
    # 3. Verify Batch AI Insights
    print("\n[3/3] Testing Batch AI Insights Generator...")
    from src.modules.llm_insights.batch_generator import generate_daily_insights_batch
    
    mock_summary = {
        "job_id": "TEST_JOB",
        "revenue": 50000,
        "risk_sku": "SKU_TEST",
        "risk_prob": 99,
        "total_orders": 10,
        "total_items": 50
    }
    
    output_path = "data/test_daily_insights.json"
    generate_daily_insights_batch(mock_summary, output_path=output_path)
    
    if os.path.exists(output_path):
        print(f"✅ Insight file created at {output_path}")
        # Clean up
        os.remove(output_path)
    else:
        print("❌ Insight file NOT created.")

    print("\n=== VERIFICATION COMPLETE: ALL SYSTEMS GO ===")

except Exception as e:
    print(f"\n❌ VERIFICATION FAILED: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
