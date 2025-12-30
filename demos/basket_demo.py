"""
Demo: Market Basket Analysis

Discover product affinity and bundling opportunities.
"""

import pandas as pd
import sys
import json
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.modules.market_basket.basket_analyzer import MarketBasketAnalyzer


def demo_market_basket():
    """Demo: Run market basket analysis on transaction data."""
    
    print("="*70)
    print("MARKET BASKET ANALYSIS DEMO - Product Affinity Discovery")
    print("="*70)
    
    # Load transaction data
    print("\n1. Loading transaction data...")
    data_path = "data/2_cleaned/fmcg_sales_3years_1M_cleaned.parquet"
    
    if not Path(data_path).exists():
        print(f"❌ Data file not found: {data_path}")
        return
    
    df = pd.read_parquet(data_path)
    print(f"✓ Loaded {len(df)} transactions")
    
    # Create transaction ID (date + store combination)
    print("\n2. Preparing basket format...")
    df['transaction_id'] = df['date'].astype(str) + '_' + df['store_id'].astype(str)
    
    # Sample for demo (analyze 1 month of data)
    sample_df = df[df['date'] >= df['date'].max() - pd.Timedelta(days=30)]
    print(f"✓ Analyzing {len(sample_df)} transactions from last 30 days")
    
    # Run analysis
    print("\n3. Running Market Basket Analysis...")
    analyzer = MarketBasketAnalyzer(
        min_support=0.01,    # 1% minimum support
        min_confidence=0.3,  # 30% confidence
        min_lift=1.2         # 1.2x lift
    )
    
    results = analyzer.analyze_transactions(
        transactions_df=sample_df,
        transaction_id_col='transaction_id',
        item_col='sku_id'
    )
    
    # Display results
    print("\n" + "="*70)
    print("ANALYSIS SUMMARY")
    print("="*70)
    
    summary = results['summary']
    print(f"\nBaskets Analyzed: {summary['total_baskets']:,}")
    print(f"Unique Items: {summary['unique_items']}")
    print(f"Frequent Itemsets: {summary['frequent_itemsets']}")
    print(f"Association Rules: {summary['association_rules']}")
    print(f"Bundling Opportunities: {summary['bundling_opportunities']}")
    
    # Top Association Rules
    print("\n" + "="*70)
    print("📊 TOP 10 ASSOCIATION RULES")
    print("="*70)
    
    rules = results['association_rules'][:10]
    
    print(f"\n{'Rule':<40} {'Support':>10} {'Confidence':>12} {'Lift':>8}")
    print("-" * 70)
    
    for rule in rules:
        antecedent = ' + '.join(rule['antecedent'])
        consequent = ' + '.join(rule['consequent'])
        rule_str = f"{antecedent} → {consequent}"
        
        print(f"{rule_str:<40} {rule['support']:>10.1%} {rule['confidence']:>12.1%} {rule['lift']:>8.2f}")
    
    # Bundle Opportunities
    print("\n" + "="*70)
    print("🎁 TOP 5 BUNDLING OPPORTUNITIES")
    print("="*70)
    
    bundles = results['recommendations']['bundles'][:5]
    
    for i, bundle in enumerate(bundles, 1):
        print(f"\n[{i}] {' + '.join(bundle['bundle'])}")
        print(f"  Lift: {bundle['lift']:.2f}x ({bundle['expected_uplift']} vs random)")
        print(f"  Confidence: {bundle['confidence']:.1%}")
        print(f"  💡 {bundle['recommendation']}")
    
    # Cross-sell Recommendations
    print("\n" + "="*70)
    print("🔗 TOP 5 CROSS-SELL OPPORTUNITIES")
    print("="*70)
    
    cross_sell = results['recommendations']['cross_sell'][:5]
    
    for i, opp in enumerate(cross_sell, 1):
        print(f"\n[{i}] Product: {opp['product']}")
        print(f"  Recommend: {', '.join(opp['recommend'])}")
        print(f"  Avg Lift: {opp['avg_lift']:.2f}x")
        print(f"  💡 {opp['strategy']}")
    
    # Layout Suggestions
    print("\n" + "="*70)
    print("🏪 TOP 5 SHELF LAYOUT SUGGESTIONS")
    print("="*70)
    
    layout = results['recommendations']['layout_suggestions'][:5]
    
    for i, suggestion in enumerate(layout, 1):
        print(f"\n[{i}] {suggestion['recommendation']}")
        print(f"  Affinity Strength: {suggestion['affinity_strength']:.2f}")
    
    # Save results
    output_path = "data/5_business/market_basket_analysis.json"
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    # Convert for JSON serialization
    json_results = {
        'summary': summary,
        'top_rules': rules[:20],
        'bundles': bundles[:20],
        'cross_sell': cross_sell[:30],
        'layout_suggestions': layout
    }
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(json_results, f, indent=2, ensure_ascii=False)
    
    print(f"\n✓ Results saved to: {output_path}")
    print("="*70)


if __name__ == "__main__":
    try:
        demo_market_basket()
        print("\n✅ Demo complete!")
        
    except Exception as e:
        print(f"\n❌ Demo failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
