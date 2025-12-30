"""
Modular Business Pipeline Orchestration

Runs the modular data flow: Demand Forecasting → Inventory + Pricing → LLM Insights
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).resolve().parent))

from src.core.config import get_config


def run_modular_business_pipeline(config=None, features_path=None):
    """
    Run modular business optimization pipeline.
    
    Flow: Demand Forecasting → Inventory + Pricing → LLM Insights
    
    Args:
        config: Pipeline configuration
        features_path: Path to features file (optional)
    
    Returns:
        Dictionary with all module outputs
    """
    import pandas as pd
    from pathlib import Path
    
    if config is None:
        config = get_config()
    
    print("\n" + "="*60)
    print("MODULAR BUSINESS PIPELINE")
    print("="*60)
    print("Flow: Demand Forecasting → Inventory + Pricing → LLM Insights")
    print("="*60)
    
    # Load features
    if features_path is None:
        features_path = Path(config.data_paths.features_dir) / config.data_paths.master_table
        # Try alternative location
        if not Path(features_path).exists():
            features_path = Path(config.data_paths.features_dir) / "final_selected_features.parquet"
    
    if not Path(features_path).exists():
        print(f"❌ Features file not found: {features_path}")
        print("Run feature engineering first with: python pipeline.py full")
        return None
    
    print(f"\nLoading features from {features_path}")
    features_df = pd.read_parquet(features_path)
    print(f"✓ Loaded {len(features_df)} samples")
    
    # Step 1: Demand Forecasting
    print("\n" + "="*60)
    print("MODULE 1: DEMAND FORECASTING")
    print("="*60)
    
    from src.modules.demand_forecasting import DemandForecaster
    
    forecaster = DemandForecaster(
        models_dir="models/xgboost_quantile",
        output_dir="data/5_business"
    )
    
    forecaster.initialize()
    forecasts = forecaster.generate_forecasts(
        features=features_df.head(1000),  # Use first 1000 for demo
        output_path="data/5_business/demand_forecasts.json"
    )
    
    # Step 2: Inventory Management
    print("\n" + "="*60)
    print("MODULE 2: INVENTORY OPTIMIZATION")
    print("="*60)
    
    from src.modules.inventory_management import InventoryOptimizer
    
    inventory_optimizer = InventoryOptimizer(output_dir="data/5_business")
    inventory_recs = inventory_optimizer.optimize(
        forecasts_data=forecasts,
        current_inventory_df=features_df.head(1000) if 'stock_on_hand' in features_df.columns else None
    )
    inventory_optimizer.save_recommendations(
        inventory_recs,
        "data/5_business/inventory_recommendations.json"
    )
    
    # Step 3: Dynamic Pricing
    print("\n" + "="*60)
    print("MODULE 3: DYNAMIC PRICING")
    print("="*60)
    
    from src.modules.dynamic_pricing import PricingOptimizer
    
    pricing_optimizer = PricingOptimizer(output_dir="data/5_business")
    pricing_recs = pricing_optimizer.optimize(
        forecasts_data=forecasts,
        inventory_data=inventory_recs,
        current_prices_df=features_df.head(1000) if 'list_price' in features_df.columns else None
    )
    pricing_optimizer.save_recommendations(
        pricing_recs,
        "data/5_business/pricing_recommendations.json"
    )
    
    # Step 4: LLM Insights Generation
    print("\n" + "="*60)
    print("MODULE 4: LLM INSIGHTS GENERATION")
    print("="*60)
    
    from src.modules.llm_insights import InsightGenerator
    
    insight_gen = InsightGenerator(
        api_key=None,  # Will use GOOGLE_API_KEY from environment
        output_dir="data/5_business"
    )
    
    insights = insight_gen.generate_insights(
        forecasts=forecasts,
        inventory=inventory_recs,
        pricing=pricing_recs
    )
    insight_gen.save_insights(
        insights,
        "data/5_business/llm_insights.json"
    )
    
    # Summary
    print("\n" + "="*60)
    print("MODULAR BUSINESS PIPELINE COMPLETE!")
    print("="*60)
    print(f"✓ Demand Forecasts: {len(forecasts.get('predictions', []))} predictions")
    print(f"✓ Inventory Recommendations: {len(inventory_recs.get('recommendations', []))} SKUs")
    print(f"✓ Pricing Strategies: {len(pricing_recs.get('pricing_strategies', []))} SKUs")
    print(f"✓ LLM Insights: Generated")
    print("\nOutputs saved to data/5_business/")
    print("  - demand_forecasts.json")
    print("  - inventory_recommendations.json")
    print("  - pricing_recommendations.json")
    print("  - llm_insights.json")
    print("="*60)
    
    return {
        "forecasts": forecasts,
        "inventory": inventory_recs,
        "pricing": pricing_recs,
        "insights": insights
    }


if __name__ == "__main__":
    print("Starting Modular Business Pipeline...")
    try:
        results = run_modular_business_pipeline()
        if results:
            print("\n✅ Pipeline completed successfully!")
            sys.exit(0)
        else:
            print("\n❌ Pipeline failed!")
            sys.exit(1)
    except Exception as e:
        print(f"\n❌ Pipeline error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
