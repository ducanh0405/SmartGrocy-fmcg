"""
Demo: Customer Segmentation with RFM Analysis

Segment customers for targeted marketing campaigns.
"""

import pandas as pd
import sys
import json
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.modules.customer_segmentation.rfm_analyzer import RFMAnalyzer, CustomerLifetimeValue


def demo_rfm_analysis():
    """Demo: RFM Analysis for customer segmentation."""
    
    print("="*70)
    print("CUSTOMER SEGMENTATION DEMO - RFM Analysis")
    print("="*70)
    
    # Load data
    print("\n1. Loading transaction data...")
    data_path = "data/2_cleaned/fmcg_sales_3years_1M_cleaned.parquet"
    
    if not Path(data_path).exists():
        print(f"❌ Data file not found: {data_path}")
        return
    
    df = pd.read_parquet(data_path)
    print(f"✓ Loaded {len(df)} transactions")
    
    # Calculate gross_sales if needed
    if 'gross_sales' not in df.columns:
        df['gross_sales'] = df['units_sold'] * df['list_price']
    
    # Perform RFM Analysis
    print("\n2. Performing RFM Analysis...")
    rfm_analyzer = RFMAnalyzer()
    
    rfm_results = rfm_analyzer.analyze(
        transactions_df=df,
        customer_col='store_id',
        date_col='date',
        value_col='gross_sales'
    )
    
    print(f"✓ Analyzed {len(rfm_results)} customers")
    
    # Display results
    print("\n" + "="*70)
    print("RFM ANALYSIS RESULTS")
    print("="*70)
    
    print(f"\n{'Customer':<15} {'Recency':>10} {'Frequency':>12} {'Monetary':>15} {'RFM Score':>12} {'Segment':<25}")
    print("-" * 70)
    
    for _, row in rfm_results.head(10).iterrows():
        print(f"{row['store_id']:<15} {row['recency_days']:>10} {row['frequency']:>12} "
              f"{row['monetary']:>15,.0f} {row['rfm_score']:>12.2f} {row['segment']:<25}")
    
    # Segment Summary
    print("\n" + "="*70)
    print("📊 SEGMENT SUMMARY")
    print("="*70)
    
    segment_summary = rfm_analyzer.get_segment_summary(rfm_results)
    
    print(f"\n{'Segment':<25} {'Count':>8} {'% Cust':>8} {'% Rev':>8} {'Avg Monetary':>15} {'Total Revenue':>18}")
    print("-" * 70)
    
    for segment, row in segment_summary.iterrows():
        print(f"{segment:<25} {int(row['customer_count']):>8} {row['pct_customers']:>7.1f}% "
              f"{row['pct_revenue']:>7.1f}% {row['avg_monetary']:>15,.0f} {row['total_revenue']:>18,.0f}")
    
    # Top segment insights
    print("\n" + "="*70)
    print("🎯 KEY INSIGHTS")
    print("="*70)
    
    top_segment = segment_summary.index[0]
    top_segment_data = segment_summary.iloc[0]
    
    print(f"\n💎 Top Segment: {top_segment}")
    print(f"  Customers: {int(top_segment_data['customer_count'])} ({top_segment_data['pct_customers']:.1f}%)")
    print(f"  Revenue: {top_segment_data['total_revenue']:,.0f} VND ({top_segment_data['pct_revenue']:.1f}%)")
    print(f"  Avg CLV: {top_segment_data['avg_clv']:,.0f} VND")
    
    # Champions analysis
    champions = rfm_results[rfm_results['segment'] == 'Champions']
    if not champions.empty:
        print(f"\n👑 Champions ({len(champions)} customers):")
        print(f"  Avg Purchase Frequency: {champions['frequency'].mean():.1f} times")
        print(f"  Avg Monetary Value: {champions['monetary'].mean():,.0f} VND")
        print(f"  Total Revenue: {champions['monetary'].sum():,.0f} VND")
    
    # At Risk analysis
    at_risk = rfm_results[rfm_results['segment'].isin(['At Risk', "Can't Lose Them"])]
    if not at_risk.empty:
        print(f"\n⚠️  At Risk Customers ({len(at_risk)} customers):")
        print(f"  Total At-Risk Revenue: {at_risk['monetary'].sum():,.0f} VND")
        print(f"  Avg Recency: {at_risk['recency_days'].mean():.0f} days (URGENT!)")
    
    # Marketing Recommendations
    print("\n" + "="*70)
    print("💡 MARKETING RECOMMENDATIONS")
    print("="*70)
    
    recommendations = rfm_analyzer.get_segment_recommendations(segment_summary)
    
    # Show top 3 segments
    for segment in segment_summary.head(3).index:
        if segment in recommendations:
            print(f"\n📋 {segment} Strategy:")
            for i, rec in enumerate(recommendations[segment], 1):
                print(f"  {i}. {rec}")
    
    # Churn Risk
    print("\n" + "="*70)
    print("🚨 CHURN RISK ANALYSIS")
    print("="*70)
    
    rfm_with_churn = rfm_analyzer.calculate_churn_risk(rfm_results)
    
    churn_summary = rfm_with_churn.groupby('churn_risk').agg({
        'store_id': 'count',
        'monetary': 'sum'
    })
    churn_summary.columns = ['customer_count', 'total_revenue']
    
    print(f"\n{'Risk Level':<15} {'Customers':>12} {'Revenue at Risk':>20}")
    print("-" * 70)
    
    for risk, row in churn_summary.iterrows():
        print(f"{risk:<15} {int(row['customer_count']):>12} {row['total_revenue']:>20,.0f}")
    
    # CLV Calculation
    print("\n" + "="*70)
    print("💰 CUSTOMER LIFETIME VALUE (CLV)")
    print("="*70)
    
    print("\n3. Calculating CLV...")
    clv_results = CustomerLifetimeValue.calculate_clv(rfm_results)
    clv_with_tiers = CustomerLifetimeValue.segment_by_clv(clv_results)
    
    print(f"\n{'CLV Tier':<15} {'Customers':>12} {'Avg CLV (NPV)':>18} {'Total CLV':>20}")
    print("-" * 70)
    
    clv_tier_summary = clv_with_tiers.groupby('clv_tier').agg({
        'store_id': 'count',
        'clv_npv': ['mean', 'sum']
    })
    
    for tier in ['Tier_4', 'Tier_3', 'Tier_2', 'Tier_1']:
        if tier in clv_tier_summary.index:
            row = clv_tier_summary.loc[tier]
            print(f"{tier:<15} {int(row[('store_id', 'count')]):>12} "
                  f"{row[('clv_npv', 'mean')]:>18,.0f} {row[('clv_npv', 'sum')]:>20,.0f}")
    
    # Save results
    output_path = "data/5_business/customer_segmentation.json"
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    results = {
        'segment_summary': segment_summary.reset_index().to_dict('records'),
        'top_customers': rfm_results.head(20).to_dict('records'),
        'churn_risk_summary': churn_summary.reset_index().to_dict('records'),
        'marketing_recommendations': recommendations
    }
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, default=str, ensure_ascii=False)
    
    # Also save full RFM results
    csv_path = "data/5_business/rfm_analysis.csv"
    clv_with_tiers.to_csv(csv_path, index=False)
    
    print(f"\n✓ Results saved to: {output_path}")
    print(f"✓ Full RFM data saved to: {csv_path}")
    print("="*70)


if __name__ == "__main__":
    try:
        demo_rfm_analysis()
        print("\n✅ Demo complete!")
        
    except Exception as e:
        print(f"\n❌ Demo failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
