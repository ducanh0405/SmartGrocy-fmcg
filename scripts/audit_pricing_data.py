"""
Audit raw pricing data to identify margin calculation issues
"""
import pandas as pd
import numpy as np
import os
from pathlib import Path

def audit_pricing_data():
    """Comprehensive pricing audit"""

    print("=" * 80)
    print("📊 PRICING DATA AUDIT")
    print("=" * 80)

    # Load cleaned data (most recent processed version)
    data_path = "data/2_cleaned/fmcg_sales_3years_1M_cleaned.parquet"
    if not os.path.exists(data_path):
        print(f"❌ CRITICAL: Data file not found: {data_path}")
        return None

    print(f"Loading data from: {data_path}")
    df_raw = pd.read_parquet(data_path)

    print(f"Dataset shape: {df_raw.shape}")
    print(f"Date range: {df_raw['date'].min()} to {df_raw['date'].max()}")

    # 1. Check for required columns
    required_cols = ['list_price', 'purchase_cost', 'units_sold', 'margin_pct']
    missing_cols = [col for col in required_cols if col not in df_raw.columns]
    if missing_cols:
        print(f"❌ CRITICAL: Missing columns: {missing_cols}")
        return df_raw

    # 2. Price statistics (list_price)
    print("\n💰 LIST PRICE ANALYSIS:")
    print(".2f")
    print(".2f")
    print(".2f")
    print(".2f")
    print(f"   Zero prices: {(df_raw['list_price'] == 0).sum()}")
    print(f"   Negative prices: {(df_raw['list_price'] < 0).sum()}")

    # 3. Cost statistics (purchase_cost)
    print("\n💵 PURCHASE COST ANALYSIS:")
    print(".2f")
    print(".2f")
    print(".2f")
    print(".2f")
    print(f"   Zero costs: {(df_raw['purchase_cost'] == 0).sum()}")
    print(f"   Negative costs: {(df_raw['purchase_cost'] < 0).sum()}")

    # 4. Current margin analysis
    print("\n📈 CURRENT MARGIN ANALYSIS (margin_pct column):")
    print(".2f")
    print(".2f")
    print(".2f")
    print(".2f")

    negative_margins = (df_raw['margin_pct'] < 0).sum()
    severe_negative = (df_raw['margin_pct'] < -50).sum()
    print(f"   Negative margins: {negative_margins} ({negative_margins/len(df_raw)*100:.1f}%)")
    print(f"   Severe negative (<-50%): {severe_negative} ({severe_negative/len(df_raw)*100:.1f}%)")

    # 5. Calculate alternative margin formulas for comparison
    print("\n🔍 ALTERNATIVE MARGIN CALCULATIONS:")

    # Method 1: Standard margin formula ((price - cost) / price) * 100
    df_raw['margin_v1'] = ((df_raw['list_price'] - df_raw['purchase_cost']) / df_raw['list_price']) * 100

    # Method 2: Markup formula ((price - cost) / cost) * 100
    df_raw['margin_v2'] = np.where(
        df_raw['purchase_cost'] > 0,
        ((df_raw['list_price'] - df_raw['purchase_cost']) / df_raw['purchase_cost']) * 100,
        np.nan
    )

    print("Method 1 - Standard Margin ((Price-Cost)/Price):")
    print(".2f")
    print(".2f")
    v1_negative = (df_raw['margin_v1'] < 0).sum()
    print(f"   Negative margins: {v1_negative} ({v1_negative/len(df_raw)*100:.1f}%)")

    print("Method 2 - Markup ((Price-Cost)/Cost):")
    print(".2f")
    print(".2f")
    v2_negative = (df_raw['margin_v2'] < 0).sum()
    print(f"   Negative margins: {v2_negative} ({v2_negative/len(df_raw)*100:.1f}%)")

    # 6. Check price vs cost relationship
    print("\n🔍 PRICE vs COST RELATIONSHIP:")
    cost_higher = (df_raw['purchase_cost'] > df_raw['list_price']).sum()
    print(f"   Records where cost > price: {cost_higher} ({cost_higher/len(df_raw)*100:.1f}%)")

    if cost_higher > 0:
        print("   🚨 CRITICAL: Cost higher than price suggests data quality issues!")
        problematic = df_raw[df_raw['purchase_cost'] > df_raw['list_price']].head(10)
        print("\n   Sample problematic records:")
        print(problematic[['list_price', 'purchase_cost', 'margin_pct', 'units_sold']].to_string())

    # 7. Check for unit mismatches (e.g., cost in cents vs dollars)
    print("\n⚠️  UNIT MISMATCH CHECK:")
    price_range = df_raw['list_price'].max() - df_raw['list_price'].min()
    cost_range = df_raw['purchase_cost'].max() - df_raw['purchase_cost'].min()
    print(".2f")
    print(".2f")

    # Check if cost is suspiciously larger than price (magnitude difference)
    cost_price_ratio = df_raw['purchase_cost'].mean() / df_raw['list_price'].mean()
    if cost_price_ratio > 5:
        print(".1f")
        print("   💡 SOLUTION: Divide purchase_cost by 100 or check data units")
    elif cost_price_ratio < 0.2:
        print(".1f")
        print("   💡 SOLUTION: Multiply purchase_cost by 100 or check data units")

    # 8. Analyze margins by category
    print("\n📊 MARGIN ANALYSIS BY CATEGORY:")
    category_margins = df_raw.groupby('category')['margin_pct'].agg(['mean', 'median', 'std', 'count'])
    print(category_margins.sort_values('mean'))

    # 9. Export problematic records
    os.makedirs('reports', exist_ok=True)
    problematic_df = df_raw[df_raw['margin_pct'] < 0]
    problematic_df.to_csv("reports/problematic_pricing_records.csv", index=False)
    print(f"\n✅ Exported {len(problematic_df)} problematic records to reports/problematic_pricing_records.csv")

    # 10. Summary and recommendations
    print("\n" + "=" * 80)
    print("📋 AUDIT SUMMARY & RECOMMENDATIONS")
    print("=" * 80)

    negative_rate = negative_margins / len(df_raw)
    if negative_rate > 0.3:
        print("🚨 CRITICAL: >30% negative margins indicates systematic pricing issues")
        print("   💡 Check: Unit mismatch, incorrect margin formula, data corruption")
    elif negative_rate > 0:
        print("⚠️  WARNING: Some negative margins detected")
        print("   💡 Check: Promotional pricing, loss leaders, calculation errors")

    if cost_higher > 0:
        print("🚨 CRITICAL: Cost > Price in some records")
        print("   💡 Check: Data entry errors, unit mismatches, calculation bugs")

    return df_raw

if __name__ == "__main__":
    audit_pricing_data()