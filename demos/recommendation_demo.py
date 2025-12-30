"""
Demo: Product Recommendation Engine

"Customers who bought X also bought Y" recommendations.
"""

import pandas as pd
import sys
import json
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.modules.recommendations.recommender import ProductRecommender, HybridRecommender


def demo_product_recommendations():
    """Demo: Product recommendation engine."""
    
    print("="*70)
    print("PRODUCT RECOMMENDATION ENGINE DEMO")
    print("="*70)
    
    # Load data
    print("\n1. Loading transaction data...")
    data_path = "data/2_cleaned/fmcg_sales_3years_1M_cleaned.parquet"
    
    if not Path(data_path).exists():
        print(f"❌ Data file not found: {data_path}")
        return
    
    df = pd.read_parquet(data_path)
    print(f"✓ Loaded {len(df)} transactions")
    
    # Sample recent data for faster demo
    sample_df = df[df['date'] >= df['date'].max() - pd.Timedelta(days=90)]
    print(f"✓ Using last 90 days: {len(sample_df)} transactions")
    
    # Train recommender
    print("\n2. Training recommendation model...")
    recommender = ProductRecommender(min_support=5, top_n=10)
    recommender.fit(
        transactions_df=sample_df,
        user_col='store_id',
        item_col='sku_id',
        rating_col='units_sold'
    )
    
    print("\n" + "="*70)
    print("MODEL TRAINED SUCCESSFULLY")
    print("="*70)
    
    # Get recommendations for top SKUs
    print("\n3. Generating recommendations for top selling SKUs...")
    
    top_skus = sample_df.groupby('sku_id')['units_sold'].sum().nlargest(5).index.tolist()
    
    all_recommendations = {}
    
    for sku in top_skus:
        print(f"\n📦 Product: {sku}")
        print("-" * 70)
        
        recs = recommender.recommend_for_item(sku)
        
        if recs:
            print(f"{'Recommended Item':<20} {'Similarity':>12} {'Confidence':>12} {'Reason':<30}")
            print("-" * 70)
            
            for rec in recs[:5]:
                print(f"{rec['item_id']:<20} {rec['similarity_score']:>12.3f} {rec['confidence']:>12} {rec['reason']:<30}")
            
            all_recommendations[sku] = recs
        else:
            print("  No recommendations available")
    
    # Basket recommendations
    print("\n" + "="*70)
    print("🛒 BASKET-BASED RECOMMENDATIONS")
    print("="*70)
    
    sample_basket = top_skus[:2]
    print(f"\nCurrent Basket: {', '.join(sample_basket)}")
    print("-" * 70)
    
    basket_recs = recommender.recommend_for_basket(sample_basket)
    
    if basket_recs:
        print(f"\n{'Recommended':<15} {'Avg Score':>12} {'Max Score':>12} {'Matches':>10} {'Reason':<35}")
        print("-" * 70)
        
        for rec in basket_recs[:8]:
            print(f"{rec['item_id']:<15} {rec['avg_score']:>12.3f} {rec['max_score']:>12.3f} "
                  f"{rec['matches_basket_items']:>10} {rec['reason']:<35}")
    
    # Bundle recommendations
    print("\n" + "="*70)
    print("🎁 BUNDLE OPPORTUNITIES")
    print("="*70)
    
    bundles = recommender.get_bundle_recommendations(min_bundle_score=0.6)
    
    print(f"\nFound {len(bundles)} strong bundle opportunities")
    print(f"\n{'Bundle':<40} {'Score':>10} {'Confidence':>12} {'Expected Uplift':<20}")
    print("-" * 70)
    
    for bundle in bundles[:10]:
        bundle_str = ' + '.join(bundle['items'])
        print(f"{bundle_str:<40} {bundle['bundle_score']:>10.3f} {bundle['confidence']:>12} {bundle['expected_uplift']:<20}")
    
    # Cross-sell matrix
    print("\n" + "="*70)
    print("🔗 CROSS-SELL STRATEGY MATRIX")
    print("="*70)
    
    cross_sell_matrix = recommender.get_cross_sell_matrix()
    
    print(f"\nGenerated cross-sell recommendations for {len(cross_sell_matrix)} products")
    print(f"\n{'Product':<15} {'Recommend':<15} {'Score':>10} {'Strategy':<45}")
    print("-" * 70)
    
    for _, row in cross_sell_matrix.head(10).iterrows():
        print(f"{row['product']:<15} {row['recommend']:<15} {row['score']:>10.3f} {row['strategy'][:45]}")
    
    # Save results
    output_path = "data/5_business/product_recommendations.json"
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    results = {
        'individual_recommendations': {k: v[:5] for k, v in all_recommendations.items()},
        'basket_recommendations': basket_recs[:10],
        'bundles': bundles[:20],
        'cross_sell_matrix': cross_sell_matrix.head(50).to_dict('records')
    }
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, default=str, ensure_ascii=False)
    
    print(f"\n✓ Results saved to: {output_path}")
    print("="*70)


def demo_hybrid_recommender():
    """Demo: Hybrid recommendation engine."""
    
    print("\n" + "="*70)
    print("HYBRID RECOMMENDER DEMO")
    print("="*70)
    
    # Load data
    data_path = "data/2_cleaned/fmcg_sales_3years_1M_cleaned.parquet"
    df = pd.read_parquet(data_path)
    
    sample_df = df[df['date'] >= df['date'].max() - pd.Timedelta(days=90)]
    
    # Train hybrid model
    print("\n1. Training hybrid recommender (item-based + popularity)...")
    hybrid = HybridRecommender(
        item_based_weight=0.7,
        popularity_weight=0.3
    )
    
    hybrid.fit(
        transactions_df=sample_df,
        user_col='store_id',
        item_col='sku_id'
    )
    
    # Get hybrid recommendations
    print("\n2. Generating hybrid recommendations...")
    
    top_sku = sample_df.groupby('sku_id')['units_sold'].sum().idxmax()
    
    print(f"\n📦 Hybrid recommendations for: {top_sku}")
    print("-" * 70)
    
    hybrid_recs = hybrid.recommend(top_sku, top_n=10)
    
    print(f"{'Recommended':<15} {'Combined':>10} {'Item Sim':>10} {'Popularity':>12} {'Reason':<30}")
    print("-" * 70)
    
    for rec in hybrid_recs:
        print(f"{rec['item_id']:<15} {rec['combined_score']:>10.3f} {rec['item_similarity']:>10.3f} "
              f"{rec['popularity']:>12.3f} {rec['reason']:<30}")
    
    print("\n✓ Hybrid model balances relevance + popularity")
    print("="*70)


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Product Recommendation Demo")
    parser.add_argument(
        '--mode',
        choices=['standard', 'hybrid', 'both'],
        default='both',
        help='Recommender type'
    )
    
    args = parser.parse_args()
    
    try:
        if args.mode in ['standard', 'both']:
            demo_product_recommendations()
        
        if args.mode in ['hybrid', 'both']:
            demo_hybrid_recommender()
        
        print("\n✅ Demo complete!")
        
    except Exception as e:
        print(f"\n❌ Demo failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
