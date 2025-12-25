#!/usr/bin/env python3
"""
Debug pipeline workstreams to see which one drops promotional features
"""

import sys
import os
sys.path.append('src/3_feature_enrichment')
sys.path.append('src')

import pandas as pd
from pathlib import Path

def debug_workstreams():
    print("🔍 DEBUGGING PIPELINE WORKSTREAMS")
    print("=" * 50)

    # Load raw data
    raw_path = Path('data/0_raw/data/fmcg_sales_3years_1M_rows.parquet')
    if not raw_path.exists():
        print("❌ Raw data not found")
        return

    df = pd.read_parquet(raw_path)
    print("✅ Loaded raw data: {:,} rows × {} columns".format(df.shape[0], df.shape[1]))

    # Test each workstream
    workstreams = []

    try:
        from WS1 import TemporalWorkstream
        workstreams.append(('WS1', TemporalWorkstream()))
    except Exception as e:
        print("❌ WS1 import failed: {}".format(e))

    try:
        from WS4 import PromotionalWorkstream
        workstreams.append(('WS4', PromotionalWorkstream()))
    except Exception as e:
        print("❌ WS4 import failed: {}".format(e))

    try:
        from WS6 import SelectionWorkstream
        workstreams.append(('WS6', SelectionWorkstream()))
    except Exception as e:
        print("❌ WS6 import failed: {}".format(e))

    # Run each workstream and track features
    current_df = df.copy()
    feature_counts = {'raw': df.shape[1]}

    for name, ws in workstreams:
        print("\n🛠️  RUNNING {}".format(name))

        try:
            if hasattr(ws, 'execute'):
                result_df = ws.execute(current_df.copy())
            else:
                result_df = ws.process(current_df.copy())

            promo_features = [col for col in result_df.columns if any(x in col.lower() for x in ['promo', 'discount'])]
            print("   Input columns: {}".format(current_df.shape[1]))
            print("   Output columns: {}".format(result_df.shape[1]))
            print("   Promotional features: {}".format(len(promo_features)))

            if promo_features:
                print("   Sample promo features: {}".format(promo_features[:5]))

            current_df = result_df
            feature_counts[name] = result_df.shape[1]

        except Exception as e:
            print("   ❌ {} failed: {}".format(name, e))
            break

    print("\n📊 FEATURE COUNT SUMMARY:")
    for stage, count in feature_counts.items():
        print("   {}: {} columns".format(stage, count))

    # Check final promotional features
    final_promo = [col for col in current_df.columns if any(x in col.lower() for x in ['promo', 'discount'])]
    print("\n🎯 FINAL PROMOTIONAL FEATURES ({}):".format(len(final_promo)))
    for col in final_promo[:10]:
        print("   {}".format(col))

    # Check correlation in final dataset
    numeric_cols = [col for col in current_df.columns if pd.api.types.is_numeric_dtype(current_df[col]) and col != 'units_sold']
    if len(numeric_cols) > 10:
        sample = current_df[numeric_cols].sample(min(5000, len(current_df)), random_state=42)
        corr_matrix = sample.corr()

        high_corr_count = 0
        for i in range(len(corr_matrix.columns)):
            for j in range(i+1, len(corr_matrix.columns)):
                if abs(corr_matrix.iloc[i, j]) > 0.95:
                    high_corr_count += 1

        print("\n🔗 CORRELATION ANALYSIS:")
        print("   Highly correlated pairs (>0.95): {}".format(high_corr_count))
        print("   Numeric features: {}".format(len(numeric_cols)))

if __name__ == "__main__":
    debug_workstreams()