"""
Demo: ABC Analysis + EOQ Optimization

Shows advanced inventory analytics with business-grade insights.
"""

import pandas as pd
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.modules.inventory_management.abc_eoq_analyzer import ABCAnalyzer, EOQOptimizer


def demo_abc_analysis():
    """Demo: ABC Analysis on historical sales data."""
    
    print("="*70)
    print("ABC ANALYSIS DEMO - Pareto Inventory Classification")
    print("="*70)
    
    # Load sales data
    print("\n1. Loading sales data...")
    
    # Use original cleaned data (not transformed features)
    data_path = "data/2_cleaned/fmcg_sales_3years_1M_cleaned.parquet"
    
    if not Path(data_path).exists():
        # Fallback to transactions
        data_path = "data/1_parquet/transactions.parquet"
    
    if not Path(data_path).exists():
        print(f"❌ Data file not found: {data_path}")
        return
    
    df = pd.read_parquet(data_path)
    print(f"✓ Loaded {len(df)} rows from {data_path}")
    
    # Calculate gross_sales if not present
    if 'gross_sales' not in df.columns:
        if 'units_sold' in df.columns and 'list_price' in df.columns:
            print("  Calculating gross_sales = units_sold × list_price...")
            df['gross_sales'] = df['units_sold'] * df['list_price']
        else:
            print("❌ Cannot calculate gross_sales - missing required columns")
            return
    
    print(f"  Total sales value: {df['gross_sales'].sum():,.0f} VND")
    
    # Perform ABC Analysis
    print("\n2. Performing ABC Analysis...")
    analyzer = ABCAnalyzer()
    
    abc_results, summary = analyzer.analyze(
        sales_data=df,
        value_column='gross_sales',
        sku_column='sku_id'
    )
    
    # Display results
    print("\n" + "="*70)
    print("ABC CLASSIFICATION SUMMARY")
    print("="*70)
    
    for abc_class in ['A', 'B', 'C']:
        class_key = f'class_{abc_class.lower()}'
        print(f"\n📊 Class {abc_class}:")
        print(f"  SKU Count: {summary[class_key]['count']}")
        print(f"  Total Value: {summary[class_key]['total_value']:,.0f} VND")
        print(f"  Value %: {summary[class_key]['value_pct']:.1f}%")
        print(f"  Avg Value/SKU: {summary[class_key]['avg_value_per_sku']:,.0f} VND")
    
    # Show top SKUs from each class
    print("\n" + "="*70)
    print("TOP SKUS BY CLASS")
    print("="*70)
    
    for abc_class in ['A', 'B', 'C']:
        class_data = abc_results[abc_results['abc_class'] == abc_class].head(5)
        print(f"\n{abc_class} Class (Top 5):")
        print(f"{'SKU':<15} {'Value':>15} {'Control':<15} {'Review':<15}")
        print("-" * 70)
        for _, row in class_data.iterrows():
            print(f"{row['sku_id']:<15} {row['total_value']:>15,.0f} "
                  f"{row['control_level']:<15} {row['review_frequency']:<15}")
    
    # Get recommendations
    print("\n" + "="*70)
    print("MANAGEMENT RECOMMENDATIONS")
    print("="*70)
    
    recommendations = analyzer.get_recommendations(abc_results)
    
    for rec in recommendations:
        print(f"\n📋 Class {rec['class']} ({rec['sku_count']} SKUs):")
        print("  Actions:")
        for i, action in enumerate(rec['actions'], 1):
            print(f"    {i}. {action}")
        print("  KPIs:")
        for kpi, value in rec['kpis'].items():
            print(f"    - {kpi}: {value}")
    
    # Save results
    output_path = "data/5_business/abc_analysis.csv"
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    abc_results.to_csv(output_path, index=False)
    print(f"\n✓ ABC Analysis saved to: {output_path}")
    print("="*70)


def demo_eoq_optimization():
    """Demo: EOQ Optimization for inventory cost reduction."""
    
    print("\n" + "="*70)
    print("EOQ OPTIMIZATION DEMO - Minimize Inventory Costs")
    print("="*70)
    
    # Load data
    print("\n1. Loading sales data...")
    data_path = "data/2_cleaned/fmcg_sales_3years_1M_cleaned.parquet"
    
    if not Path(data_path).exists():
        data_path = "data/1_parquet/transactions.parquet"
    
    if not Path(data_path).exists():
        print(f"❌ Data file not found")
        return
    
    df = pd.read_parquet(data_path)
    print(f"✓ Loaded {len(df)} rows from {data_path}")
    
    # Prepare data for EOQ
    print("\n2. Preparing inventory data...")
    
    # Aggregate annual demand and avg cost per SKU
    inventory_data = df.groupby('sku_id').agg({
        'units_sold': 'sum',  # Annual demand
        'list_price': 'mean'  # Avg unit cost
    }).reset_index()
    
    inventory_data.columns = ['sku_id', 'annual_demand', 'unit_cost']
    
    print(f"✓ Prepared data for {len(inventory_data)} SKUs")
    
    # Calculate EOQ
    print("\n2. Calculating Economic Order Quantity...")
    optimizer = EOQOptimizer(
        default_ordering_cost=50000,  # 50K VND per order
        default_holding_cost_pct=0.25  # 25% annual holding cost
    )
    
    eoq_results = optimizer.optimize_batch(
        inventory_data=inventory_data,
        demand_column='annual_demand',
        cost_column='unit_cost',
        sku_column='sku_id'
    )
    
    # Display results
    print("\n" + "="*70)
    print("EOQ OPTIMIZATION RESULTS")
    print("="*70)
    
    print(f"\nTotal Annual Inventory Cost: {eoq_results['total_annual_cost'].sum():,.0f} VND")
    print(f"  Ordering Costs: {eoq_results['ordering_cost_annual'].sum():,.0f} VND")
    print(f"  Holding Costs: {eoq_results['holding_cost_annual'].sum():,.0f} VND")
    
    # Show top SKUs by cost
    print("\n" + "="*70)
    print("TOP 10 SKUS BY INVENTORY COST")
    print("="*70)
    
    top_cost_skus = eoq_results.nlargest(10, 'total_annual_cost')
    
    print(f"\n{'SKU':<15} {'EOQ':>8} {'Orders/Yr':>10} {'Reorder Pt':>12} {'Total Cost':>15}")
    print("-" * 70)
    
    for _, row in top_cost_skus.iterrows():
        print(f"{row['sku_id']:<15} {row['eoq']:>8} {row['order_frequency_per_year']:>10.1f} "
              f"{row['reorder_point']:>12} {row['total_annual_cost']:>15,.0f}")
    
    # Calculate savings potential
    print("\n" + "="*70)
    print("COST SAVINGS POTENTIAL")
    print("="*70)
    
    # Assume current practice is ordering monthly (12 times/year)
    current_orders_per_year = 12
    current_ordering_cost = eoq_results['sku_id'].count() * current_orders_per_year * 50000
    
    optimized_ordering_cost = eoq_results['ordering_cost_annual'].sum()
    savings = current_ordering_cost - optimized_ordering_cost
    savings_pct = (savings / current_ordering_cost) * 100
    
    print(f"\nCurrent Practice (Monthly Orders):")
    print(f"  Annual Ordering Cost: {current_ordering_cost:,.0f} VND")
    
    print(f"\nOptimized (EOQ-based Orders):")
    print(f"  Annual Ordering Cost: {optimized_ordering_cost:,.0f} VND")
    
    print(f"\n💰 Potential Savings: {savings:,.0f} VND ({savings_pct:.1f}%)")
    
    # Save results
    output_path = "data/5_business/eoq_optimization.csv"
    eoq_results.to_csv(output_path, index=False)
    print(f"\n✓ EOQ Analysis saved to: {output_path}")
    print("="*70)


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="ABC + EOQ Analysis Demo")
    parser.add_argument(
        '--mode',
        choices=['abc', 'eoq', 'both'],
        default='both',
        help='Analysis mode'
    )
    
    args = parser.parse_args()
    
    try:
        if args.mode in ['abc', 'both']:
            demo_abc_analysis()
        
        if args.mode in ['eoq', 'both']:
            demo_eoq_optimization()
            
        print("\n✅ Analysis complete!")
        
    except Exception as e:
        print(f"\n❌ Demo failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
