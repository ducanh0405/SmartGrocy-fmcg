"""
Demo: Advanced Analytics Modules

Demonstrates 4 new modules:
1. Channel Analytics
2. XYZ Volatility Analysis  
3. Geographic Clustering
4. Weather-Enhanced Forecasting
"""

import pandas as pd
import sys
import json
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.modules.channel_analytics.channel_analyzer import ChannelAnalyzer
from src.modules.inventory_management.xyz_analyzer import XYZAnalyzer
from src.modules.inventory_management.abc_eoq_analyzer import ABCAnalyzer
from src.modules.geographic_analytics.geo_clusterer import GeoClusterer
from src.modules.weather_forecasting.weather_forecaster import WeatherForecaster


def demo_advanced_analytics():
    """Demo all 4 advanced analytics modules."""
    
    print("="*80)
    print("ADVANCED ANALYTICS DEMO - 4 New Modules")
    print("="*80)
    
    # Load data
    print("\n📊 Loading data...")
    data_path = "data/2_cleaned/fmcg_sales_3years_1M_cleaned.parquet"
    
    if not Path(data_path).exists():
        print(f"❌ Data file not found: {data_path}")
        return
    
    df = pd.read_parquet(data_path)
    print(f"✓ Loaded {len(df):,} transactions")
    print(f"  Columns: {', '.join(df.columns[:10])}...")
    
    # ========== MODULE 1: CHANNEL ANALYTICS ==========
    print("\n" + "="*80)
    print("📺 MODULE 1: CHANNEL ANALYTICS")
    print("="*80)
    
    channel_analyzer = ChannelAnalyzer()
    channel_results = channel_analyzer.analyze_channel_performance(df)
    
    print("\n🎯 Channel Performance:")
    for channel, metrics in channel_results['metrics'].items():
        print(f"\n  {channel}:")
        print(f"    Revenue: {metrics['total_revenue']:,.0f} VND ({metrics['revenue_share_pct']:.1f}%)")
        if 'growth_rate_pct' in metrics:
            print(f"    Growth: {metrics['growth_rate_pct']:.1f}%")
        if 'avg_margin_pct' in metrics:
            print(f"    Margin: {metrics['avg_margin_pct']:.1f}%")
    
    # Channel opportunities
    opportunities = channel_analyzer.identify_channel_opportunities(df)
    print(f"\n💡 Opportunities ({len(opportunities)}):")
    for opp in opportunities[:3]:
        print(f"  • {opp['type']}: {opp['recommendation']}")
    
    # ========== MODULE 2: XYZ VOLATILITY ==========
    print("\n" + "="*80)
    print("📈 MODULE 2: XYZ VOLATILITY ANALYSIS")
    print("="*80)
    
    xyz_analyzer = XYZAnalyzer()
    xyz_results = xyz_analyzer.analyze(df)
    
    xyz_summary = xyz_analyzer.get_xyz_summary(xyz_results)
    print("\n🎲 XYZ Classification:")
    for xyz_class in ['X', 'Y', 'Z']:
        data = xyz_summary[f'class_{xyz_class.lower()}']
        print(f"\n  Class {xyz_class} ({'Stable' if xyz_class=='X' else 'Variable' if xyz_class=='Y' else 'Volatile'}):")
        print(f"    SKUs: {data['count']} ({data['pct']:.1f}%)")
        print(f"    Avg CV: {data['avg_cv']:.3f}")
        print(f"    Predictability: {data['avg_predictability']:.1f}%")
    
    # ABC-XYZ Matrix
    print("\n🔲 Creating ABC-XYZ Matrix...")
    abc_analyzer = ABCAnalyzer()
    abc_results, _ = abc_analyzer.analyze(df, value_column='gross_sales', sku_column='sku_id')
    
    abc_xyz_matrix = xyz_analyzer.create_abc_xyz_matrix(abc_results, xyz_results)
    matrix_summary = xyz_analyzer.get_abc_xyz_matrix_summary(abc_xyz_matrix)
    
    print("\n  ABC-XYZ Matrix (SKU counts):")
    print(matrix_summary)
    
    # Recommendations
    recommendations = xyz_analyzer.recommend_actions(abc_xyz_matrix)
    print(f"\n💡 ABC-XYZ Recommendations ({len(recommendations)}):")
    for rec in recommendations:
        print(f"\n  {rec['segment']} Segment ({rec['sku_count']} SKUs) - {rec['priority']}:")
        print(f"    Issue: {rec['issue']}")
        print(f"    Top Action: {rec['actions'][0]}")
    
    # ========== MODULE 3: GEOGRAPHIC CLUSTERING ==========
    print("\n" + "="*80)
    print("🗺️  MODULE 3: GEOGRAPHIC CLUSTERING")
    print("="*80)
    
    # Get unique locations
    locations = df[['city', 'latitude', 'longitude']].drop_duplicates()
    print(f"\n📍 Clustering {len(locations)} unique cities...")
    
    geo_clusterer = GeoClusterer(n_clusters=8)
    clustered_locations = geo_clusterer.cluster_locations(locations)
    
    print(f"\n✓ Created {geo_clusterer.n_clusters} geographic clusters")
    
    # Merge back to sales data
    df_with_clusters = df.merge(
        clustered_locations[['city', 'geo_cluster_id', 'distance_to_center_km']],
        on='city',
        how='left'
    )
    
    # Regional demand analysis
    regional_demand = geo_clusterer.analyze_regional_demand(df_with_clusters)
    
    print("\n🌍 Regional Demand Analysis:")
    print(f"\n{'Cluster':<10} {'Stores':<10} {'Demand Index':<15} {'Type':<20}")
    print("-" * 80)
    for _, row in regional_demand.iterrows():
        print(f"{int(row['geo_cluster_id']):<10} {int(row['unique_stores']):<10} "
              f"{row['demand_index']:<15.1f} {row['region_type']:<20}")
    
    # ========== MODULE 4: WEATHER FORECASTING ==========
    print("\n" + "="*80)
    print("🌤️  MODULE 4: WEATHER-ENHANCED FORECASTING")
    print("="*80)
    
    weather_forecaster = WeatherForecaster()
    weather_impact = weather_forecaster.analyze_weather_impact(df)
    
    print("\n🌡️  Overall Weather Correlation:")
    print(f"  Temperature: {weather_impact['overall_correlation']['temperature']:.3f}")
    print(f"  Rainfall: {weather_impact['overall_correlation']['rainfall']:.3f}")
    
    print("\n📦 Category-Specific Weather Sensitivity:")
    print(f"\n{'Category':<20} {'Temp Sensitivity':<20} {'Rain Sensitivity':<20}")
    print("-" * 80)
    
    for category, data in list(weather_impact['by_category'].items())[:5]:
        print(f"{category:<20} {data['temp_sensitivity']:<20} {data['rain_sensitivity']:<20}")
    
    # Weather recommendations
    weather_recs = weather_forecaster.get_weather_recommendations(weather_impact)
    print(f"\n💡 Weather-Based Recommendations ({len(weather_recs)}):")
    for rec in weather_recs[:3]:
        print(f"\n  {rec['category']} - {rec['type']}:")
        print(f"    {rec['recommendation']}")
        print(f"    Action: {rec['action']}")
    
    # ========== SAVE RESULTS ==========
    print("\n" + "="*80)
    print("💾 SAVING RESULTS")
    print("="*80)
    
    output_dir = Path("data/5_business")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Save all results
    results = {
        'channel_analytics': channel_results,
        'xyz_analysis': {
            'summary': xyz_summary,
            'matrix_summary': matrix_summary.to_dict(),
            'recommendations': recommendations
        },
        'geographic_clustering': {
            'regional_demand': regional_demand.to_dict('records'),
            'cluster_count': geo_clusterer.n_clusters
        },
        'weather_impact': weather_impact
    }
    
    output_path = output_dir / "advanced_analytics_results.json"
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, default=str, ensure_ascii=False)
    
    # Save ABC-XYZ matrix
    abc_xyz_matrix.to_csv(output_dir / "abc_xyz_matrix.csv", index=False)
    
    # Save clustered locations
    clustered_locations.to_csv(output_dir / "geo_clusters.csv", index=False)
    
    print(f"\n✓ Results saved to: {output_path}")
    print(f"✓ ABC-XYZ matrix: {output_dir / 'abc_xyz_matrix.csv'}")
    print(f"✓ Geo clusters: {output_dir / 'geo_clusters.csv'}")
    print("="*80)


if __name__ == "__main__":
    try:
        demo_advanced_analytics()
        print("\n✅ Demo complete!")
        
    except Exception as e:
        print(f"\n❌ Demo failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
