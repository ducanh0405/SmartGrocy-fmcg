"""
Demo: Actionable Insights Generation

Tests the ActionableInsightsGenerator with sample data.
"""

import pandas as pd
import sys
import json
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.modules.llm_insights.actionable_insights import ActionableInsightsGenerator


def create_sample_data():
    """Create sample forecast and inventory data for testing."""
    
    # Sample forecasts
    forecasts = {
        'predictions': [
            {'sku_id': 'SKU0018', 'q_50': 150, 'historical_avg': 120, 'unit_price': 10000},
            {'sku_id': 'SKU0027', 'q_50': 140, 'historical_avg': 130, 'unit_price': 9500},
            {'sku_id': 'SKU0099', 'q_50': 180, 'historical_avg': 140, 'unit_price': 8000},
            {'sku_id': 'SKU0056', 'q_50': 50, 'historical_avg': 80, 'unit_price': 7000},
        ]
    }
    
    # Sample inventory
    inventory = {
        'recommendations': [
            {
                'sku_id': 'SKU0018',
                'stockout_risk': 0.85,
                'forecast_revenue': 1500000,
                'days_until_stockout': 2,
                'eoq': 5000,
                'current_order_qty': 3000
            },
            {
                'sku_id': 'SKU0027',
                'stockout_risk': 0.75,
                'forecast_revenue': 1330000,
                'days_until_stockout': 3,
                'eoq': 4800,
                'current_order_qty': 4700
            },
            {
                'sku_id': 'SKU0040',
                'stockout_risk': 0.1,
                'overstock_risk': 0.8,
                'days_of_supply': 75,
                'inventory_value': 500000,
                'eoq': 2000,
                'current_order_qty': 2100
            },
            {
                'sku_id': 'SKU0056',
                'stockout_risk': 0.2,
                'days_of_supply': 90,
                'inventory_value': 300000,
                'eoq': 1500,
                'current_order_qty': 4500,
                'current_annual_cost': 250000,
                'optimal_annual_cost': 150000
            }
        ]
    }
    
    # Sample pricing
    pricing = {
        'pricing_strategies': []
    }
    
    return forecasts, inventory, pricing


def demo_insights_generation():
    """Demo: Generate actionable insights from sample data."""
    
    print("="*70)
    print("ACTIONABLE INSIGHTS DEMO")
    print("="*70)
    
    # Create sample data
    print("\n1. Preparing sample data...")
    forecasts, inventory, pricing = create_sample_data()
    print(f"✓ Forecasts: {len(forecasts['predictions'])} SKUs")
    print(f"✓ Inventory: {len(inventory['recommendations'])} SKUs")
    
    # Load ABC classification if available
    abc_path = "data/5_business/abc_analysis.csv"
    abc_classification = None
    if Path(abc_path).exists():
        abc_classification = pd.read_csv(abc_path)
        print(f"✓ ABC Classification: {len(abc_classification)} SKUs")
    
    # Generate insights
    print("\n2. Generating actionable insights...")
    generator = ActionableInsightsGenerator(
        revenue_threshold_high=1000000,
        revenue_threshold_low=100000
    )
    
    insights = generator.generate_insights(
        forecasts=forecasts,
        inventory=inventory,
        pricing=pricing,
        abc_classification=abc_classification
    )
    
    # Display results
    print("\n" + "="*70)
    print("INSIGHTS SUMMARY")
    print("="*70)
    
    summary = insights['summary']
    print(f"\nTotal Insights: {summary['total_insights']}")
    print(f"  Critical: {summary['critical']}")
    print(f"  High: {summary['high']}")
    print(f"  Medium: {summary['medium']}")
    print(f"  Low: {summary['low']}")
    
    # Risk Alerts
    if insights['alerts']:
        print("\n" + "="*70)
        print("⚠️  RISK ALERTS")
        print("="*70)
        
        for i, alert in enumerate(insights['alerts'], 1):
            print(f"\n[{i}] {alert['category']} - Priority: {alert['priority']}")
            print(f"  Situation: {alert['situation']}")
            print(f"  Impact: {alert['impact']}")
            print(f"  Action: {alert['action']}")
            print(f"  Timeline: {alert['timeline']}")
            
            if 'details' in alert and 'top_risk_skus' in alert['details']:
                print(f"  Affected SKUs: {alert['affected_skus']}")
                print("  Top 3:")
                for sku in alert['details']['top_risk_skus'][:3]:
                    print(f"    - {sku['sku_id']}: {sku['stockout_risk']} risk")
    
    # Opportunities
    if insights['opportunities']:
        print("\n" + "="*70)
        print("💡 OPPORTUNITIES")
        print("="*70)
        
        for i, opp in enumerate(insights['opportunities'], 1):
            print(f"\n[{i}] {opp['category']} - Priority: {opp['priority']}")
            print(f"  Situation: {opp['situation']}")
            print(f"  Impact: {opp['impact']}")
            print(f"  Action: {opp['action']}")
            print(f"  Timeline: {opp['timeline']}")
    
    # Executive Summary
    print("\n" + "="*70)
    print("📊 EXECUTIVE SUMMARY (1-Page)")
    print("="*70)
    
    exec_summary = insights['executive_summary']
    print(f"\nPeriod: {exec_summary['period']}")
    print(f"Generated: {exec_summary['generated_at']}")
    
    print("\n🎯 Top Risks:")
    for i, risk in enumerate(exec_summary.get('top_risks', []), 1):
        print(f"  {i}. {risk['issue']}: {risk['action']} ({risk['timeline']})")
    
    print("\n💰 Top Opportunities:")
    for i, opp in enumerate(exec_summary.get('top_opportunities', []), 1):
        print(f"  {i}. {opp['opportunity']}: {opp['impact']}")
    
    print("\n📈 Key Metrics:")
    for metric, value in exec_summary['key_metrics'].items():
        print(f"  - {metric}: {value}")
    
    print("\n✅ This Week's Actions:")
    for action in exec_summary.get('this_week_actions', []):
        print(f"  {action}")
    
    # Save to file
    output_path = "data/5_business/actionable_insights_demo.json"
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(insights, f, indent=2, ensure_ascii=False)
    
    print(f"\n✓ Insights saved to: {output_path}")
    print("="*70)


def demo_with_real_data():
    """Demo: Generate insights from actual pipeline outputs."""
    
    print("\n" + "="*70)
    print("REAL DATA INSIGHTS DEMO")
    print("="*70)
    
    # Load real data from modular pipeline outputs
    forecasts_path = "data/5_business/demand_forecasts.json"
    inventory_path = "data/5_business/inventory_recommendations.json"
    pricing_path = "data/5_business/pricing_recommendations.json"
    abc_path = "data/5_business/abc_analysis.csv"
    
    if not Path(forecasts_path).exists():
        print("\n⚠️  Run modular pipeline first: python run_modular_pipeline.py")
        return
    
    print("\n1. Loading pipeline outputs...")
    
    with open(forecasts_path) as f:
        forecasts = json.load(f)
    
    with open(inventory_path) as f:
        inventory = json.load(f)
    
    with open(pricing_path) as f:
        pricing = json.load(f)
    
    abc_classification = None
    if Path(abc_path).exists():
        abc_classification = pd.read_csv(abc_path)
    
    print(f"✓ Loaded forecasts, inventory, pricing data")
    
    # Generate insights
    print("\n2. Analyzing real business data...")
    generator = ActionableInsightsGenerator()
    
    insights = generator.generate_insights(
        forecasts=forecasts,
        inventory=inventory,
        pricing=pricing,
        abc_classification=abc_classification
    )
    
    print(f"\n✓ Generated {insights['summary']['total_insights']} insights from real data")
    
    # Save
    output_path = "data/5_business/actionable_insights_real.json"
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(insights, f, indent=2, ensure_ascii=False)
    
    print(f"✓ Saved to: {output_path}")
    print("\n💡 Review the executive summary for immediate actions!")
    print("="*70)


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Actionable Insights Demo")
    parser.add_argument(
        '--mode',
        choices=['sample', 'real'],
        default='sample',
        help='Data source: sample or real pipeline outputs'
    )
    
    args = parser.parse_args()
    
    try:
        if args.mode == 'sample':
            demo_insights_generation()
        else:
            demo_with_real_data()
        
        print("\n✅ Demo complete!")
        
    except Exception as e:
        print(f"\n❌ Demo failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
