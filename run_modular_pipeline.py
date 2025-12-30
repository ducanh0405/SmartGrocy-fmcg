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
    
    
    # Step 5: Channel Analytics
    print("\n" + "="*60)
    print("MODULE 5: CHANNEL ANALYTICS")
    print("="*60)
    
    from src.modules.channel_analytics import ChannelAnalyzer
    
    # Load transaction data for channel analysis
    trans_path = Path("data/2_cleaned/fmcg_sales_3years_1M_cleaned.parquet")
    if trans_path.exists():
        trans_df = pd.read_parquet(trans_path)
        channel_analyzer = ChannelAnalyzer()
        channel_results = channel_analyzer.analyze_channel_performance(trans_df)
        
        # Save results
        import json
        with open("data/5_business/channel_analytics.json", 'w') as f:
            json.dump(channel_results, f, indent=2, default=str)
        print(f"✓ Analyzed {len(channel_results['metrics'])} channels")
    else:
        print("⚠️ Transaction data not found, skipping channel analytics")
        channel_results = None
    
    # Step 6: XYZ Volatility Analysis
    print("\n" + "="*60)
    print("MODULE 6: XYZ VOLATILITY ANALYSIS")
    print("="*60)
    
    from src.modules.inventory_management.xyz_analyzer import XYZAnalyzer
    from src.modules.inventory_management.abc_eoq_analyzer import ABCAnalyzer
    
    if trans_path.exists():
        xyz_analyzer = XYZAnalyzer()
        abc_analyzer = ABCAnalyzer()
        
        # XYZ analysis
        xyz_results = xyz_analyzer.analyze(trans_df)
        
        # ABC analysis
        abc_results, _ = abc_analyzer.analyze(trans_df, value_column='gross_sales', sku_column='sku_id')
        
        # Create ABC-XYZ matrix
        abc_xyz_matrix = xyz_analyzer.create_abc_xyz_matrix(abc_results, xyz_results)
        
        # Save results
        abc_xyz_matrix.to_csv("data/5_business/abc_xyz_matrix.csv", index=False)
        print(f"✓ ABC-XYZ matrix created: {len(abc_xyz_matrix)} SKUs")
        
        # Get recommendations
        xyz_recs = xyz_analyzer.recommend_actions(abc_xyz_matrix)
        with open("data/5_business/xyz_recommendations.json", 'w') as f:
            json.dump(xyz_recs, f, indent=2)
    else:
        print("⚠️ Transaction data not found, skipping XYZ analysis")
        abc_xyz_matrix = None
        xyz_recs = None
    
    # Step 7: Geographic Clustering
    print("\n" + "="*60)
    print("MODULE 7: GEOGRAPHIC CLUSTERING")
    print("="*60)
    
    from src.modules.geographic_analytics import GeoClusterer
    
    if trans_path.exists():
        # Get unique locations
        locations = trans_df[['city', 'latitude', 'longitude']].drop_duplicates()
        
        geo_clusterer = GeoClusterer(n_clusters=8)
        clustered_locations = geo_clusterer.cluster_locations(locations)
        
        # Merge back to sales data
        trans_with_clusters = trans_df.merge(
            clustered_locations[['city', 'geo_cluster_id', 'distance_to_center_km']],
            on='city',
            how='left'
        )
        
        # Regional analysis
        regional_demand = geo_clusterer.analyze_regional_demand(trans_with_clusters)
        
        # Save results
        clustered_locations.to_csv("data/5_business/geo_clusters.csv", index=False)
        regional_demand.to_csv("data/5_business/regional_demand.csv", index=False)
        print(f"✓ Created {geo_clusterer.n_clusters} geographic clusters")
    else:
        print("⚠️ Transaction data not found, skipping geographic clustering")
        regional_demand = None
    
    # Step 8: Weather-Enhanced Forecasting
    print("\n" + "="*60)
    print("MODULE 8: WEATHER IMPACT ANALYSIS")
    print("="*60)
    
    from src.modules.weather_forecasting import WeatherForecaster
    
    if trans_path.exists():
        weather_forecaster = WeatherForecaster()
        weather_impact = weather_forecaster.analyze_weather_impact(trans_df)
        
        # Get recommendations
        weather_recs = weather_forecaster.get_weather_recommendations(weather_impact)
        
        # Save results
        with open("data/5_business/weather_impact.json", 'w') as f:
            json.dump({
                'impact_analysis': weather_impact,
                'recommendations': weather_recs
            }, f, indent=2, default=str)
        print(f"✓ Weather impact analyzed for {len(weather_impact['by_category'])} categories")
    else:
        print("⚠️ Transaction data not found, skipping weather analysis")
        weather_impact = None
        weather_recs = None
    
    # Step 9: Market Basket Analysis
    print("\n" + "="*60)
    print("MODULE 9: MARKET BASKET ANALYSIS")
    print("="*60)
    
    from src.modules.market_basket import MarketBasketAnalyzer
    
    if trans_path.exists():
        basket_analyzer = MarketBasketAnalyzer(
            min_support=0.01,
            min_confidence=0.3,
            min_lift=1.2
        )
        
        # Analyze baskets
        basket_results = basket_analyzer.analyze_transactions(
            transactions_df=trans_df,
            transaction_id_col='date',  # Group by date as proxy for transaction
            item_col='sku_id'
        )
        
        # Get recommendations
        basket_recs = basket_analyzer.get_bundle_recommendations(
            basket_results['rules'],
            top_n=20
        )
        
        # Save results
        with open("data/5_business/market_basket_analysis.json", 'w') as f:
            json.dump({
                'summary': basket_results['summary'],
                'top_rules': basket_results['rules'][:50],  # Top 50 rules
                'bundle_recommendations': basket_recs
            }, f, indent=2, default=str)
        print(f"✓ Found {basket_results['summary']['total_rules']} association rules")
    else:
        print("⚠️ Transaction data not found, skipping market basket analysis")
        basket_results = None
        basket_recs = None
    
    # Step 10: Product Recommendations
    print("\n" + "="*60)
    print("MODULE 10: PRODUCT RECOMMENDATIONS")
    print("="*60)
    
    from src.modules.recommendations import ProductRecommender
    
    if trans_path.exists():
        recommender = ProductRecommender()
        
        # Build recommendation model
        recommender.fit(
            transactions_df=trans_df,
            user_col='store_id',
            item_col='sku_id',
            rating_col='units_sold'
        )
        
        # Get recommendations for top stores
        top_stores = trans_df['store_id'].value_counts().head(10).index.tolist()
        store_recs = {}
        
        for store in top_stores:
            recs = recommender.recommend(store, n_recommendations=5)
            store_recs[store] = recs
        
        # Save results
        with open("data/5_business/product_recommendations.json", 'w') as f:
            json.dump({
                'model_info': {
                    'n_users': recommender.n_users if hasattr(recommender, 'n_users') else 0,
                    'n_items': recommender.n_items if hasattr(recommender, 'n_items') else 0
                },
                'store_recommendations': store_recs
            }, f, indent=2, default=str)
        print(f"✓ Generated recommendations for {len(store_recs)} stores")
    else:
        print("⚠️ Transaction data not found, skipping recommendations")
        store_recs = None
    
    # Step 11: Customer Segmentation
    print("\n" + "="*60)
    print("MODULE 11: CUSTOMER SEGMENTATION (RFM)")
    print("="*60)
    
    from src.modules.customer_segmentation import RFMAnalyzer, CustomerLifetimeValue
    
    if trans_path.exists():
        rfm_analyzer = RFMAnalyzer()
        
        # Perform RFM analysis
        rfm_results = rfm_analyzer.analyze(
            transactions_df=trans_df,
            customer_col='store_id',
            date_col='date',
            value_col='gross_sales'
        )
        
        # Calculate CLV
        clv_results = CustomerLifetimeValue.calculate_clv(
            rfm_df=rfm_results,
            avg_lifespan_years=3.0,
            discount_rate=0.10
        )
        
        # Get segment summary
        segment_summary = rfm_analyzer.get_segment_summary(rfm_results)
        
        # Save results
        clv_results.to_csv("data/5_business/customer_segmentation.csv", index=False)
        with open("data/5_business/rfm_segment_summary.json", 'w') as f:
            json.dump(segment_summary, f, indent=2, default=str)
        print(f"✓ Segmented {len(rfm_results)} customers into {len(segment_summary)} segments")
    else:
        print("⚠️ Transaction data not found, skipping customer segmentation")
        rfm_results = None
        segment_summary = None
    
    # Summary
    print("\n" + "="*60)
    print("MODULAR BUSINESS PIPELINE COMPLETE!")
    print("="*60)
    print(f"✓ Demand Forecasts: {len(forecasts.get('predictions', []))} predictions")
    print(f"✓ Inventory Recommendations: {len(inventory_recs.get('recommendations', []))} SKUs")
    print(f"✓ Pricing Strategies: {len(pricing_recs.get('pricing_strategies', []))} SKUs")
    print(f"✓ LLM Insights: Generated")
    if channel_results:
        print(f"✓ Channel Analytics: {len(channel_results['metrics'])} channels analyzed")
    if abc_xyz_matrix is not None:
        print(f"✓ ABC-XYZ Matrix: {len(abc_xyz_matrix)} SKUs classified")
    if regional_demand is not None:
        print(f"✓ Geographic Clusters: {len(regional_demand)} regions")
    if weather_impact:
        print(f"✓ Weather Impact: {len(weather_impact['by_category'])} categories")
    if basket_results:
        print(f"✓ Market Basket: {basket_results['summary']['total_rules']} association rules")
    if store_recs:
        print(f"✓ Product Recommendations: {len(store_recs)} stores")
    if segment_summary:
        print(f"✓ Customer Segmentation: {len(segment_summary)} RFM segments")
    print("\nOutputs saved to data/5_business/")
    print("  Core Modules:")
    print("    - demand_forecasts.json")
    print("    - inventory_recommendations.json")
    print("    - pricing_recommendations.json")
    print("    - llm_insights.json")
    print("  Advanced Analytics:")
    print("    - channel_analytics.json")
    print("    - abc_xyz_matrix.csv")
    print("    - xyz_recommendations.json")
    print("    - geo_clusters.csv")
    print("    - regional_demand.csv")
    print("    - weather_impact.json")
    print("  Customer & Product Intelligence:")
    print("    - market_basket_analysis.json")
    print("    - product_recommendations.json")
    print("    - customer_segmentation.csv")
    print("    - rfm_segment_summary.json")
    print("="*60)
    
    return {
        "forecasts": forecasts,
        "inventory": inventory_recs,
        "pricing": pricing_recs,
        "insights": insights,
        "channel_analytics": channel_results,
        "abc_xyz_matrix": abc_xyz_matrix.to_dict('records') if abc_xyz_matrix is not None else None,
        "xyz_recommendations": xyz_recs,
        "regional_demand": regional_demand.to_dict('records') if regional_demand is not None else None,
        "weather_impact": weather_impact,
        "weather_recommendations": weather_recs,
        "market_basket": basket_results,
        "basket_recommendations": basket_recs,
        "product_recommendations": store_recs,
        "customer_segmentation": rfm_results.to_dict('records') if rfm_results is not None else None,
        "rfm_segments": segment_summary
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
