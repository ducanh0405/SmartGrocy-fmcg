#!/usr/bin/env python3
"""
Analyze the validation issues in detail
"""

import pandas as pd
import json
from pathlib import Path

def analyze_validation_issues():
    print("🔍 DETAILED VALIDATION ISSUES ANALYSIS")
    print("=" * 50)

    # Load validation results
    with open('data/3_features/comprehensive_evaluation_results.json', 'r') as f:
        results = json.load(f)

    # Load master table
    master_df = pd.read_parquet('data/3_features/master_table_optimized.parquet')

    print("1️⃣ TEMPORAL FEATURES ISSUE:")
    print("-" * 30)

    # Check temporal features
    temporal_cols = [col for col in master_df.columns if any(x in col.lower() for x in ['lag', 'rolling', 'ewm', 'expanding'])]
    rolling_mean_cols = [col for col in master_df.columns if 'rolling_mean' in col.lower()]
    rolling_std_cols = [col for col in master_df.columns if 'rolling_std' in col.lower()]

    print(f"Total temporal features: {len(temporal_cols)}")
    print(f"Rolling mean features: {len(rolling_mean_cols)}")
    print(f"Rolling std features: {len(rolling_std_cols)}")

    if len(rolling_mean_cols) == 0:
        print("❌ MISSING: No rolling_mean features found")
    if len(rolling_std_cols) == 0:
        print("❌ MISSING: No rolling_std features found")

    print(f"\nSample temporal features: {temporal_cols[:5]}")

    print("\n2️⃣ PROMOTIONAL FEATURES ISSUE:")
    print("-" * 30)

    # Check promotional features
    promo_cols = [col for col in master_df.columns if any(x in col.lower() for x in ['promo', 'discount'])]
    print(f"Total promotional features: {len(promo_cols)}")
    print(f"Features: {promo_cols}")

    if len(promo_cols) < 5:
        print("❌ INSUFFICIENT: Expected 5+ promotional features")
        print("Missing patterns: promo_flag, discount, promo_frequency, days_since_promo, promo_lift")

    print("\n3️⃣ MULTICOLLINEARITY ISSUE:")
    print("-" * 30)

    # Check multicollinearity
    numeric_cols = [col for col in master_df.columns if pd.api.types.is_numeric_dtype(master_df[col]) and col != 'units_sold']

    if len(numeric_cols) > 10:
        # Sample for correlation analysis
        sample_size = min(50000, len(master_df))
        sample_df = master_df[numeric_cols].sample(n=sample_size, random_state=42)

        corr_matrix = sample_df.corr()

        # Count highly correlated pairs
        high_corr_count = 0
        for i in range(len(corr_matrix.columns)):
            for j in range(i+1, len(corr_matrix.columns)):
                if abs(corr_matrix.iloc[i, j]) > 0.95:
                    high_corr_count += 1

        print(f"Highly correlated pairs (>0.95): {high_corr_count}")
        print(f"Threshold: 24 pairs")

        if high_corr_count > 24:
            print("❌ TOO HIGH: Exceeds threshold of 24 pairs")
            print("Recommendation: Apply feature selection (WS6) to reduce correlation")

            # Show top correlated pairs
            corr_pairs = []
            for i in range(len(corr_matrix.columns)):
                for j in range(i+1, len(corr_matrix.columns)):
                    corr_val = abs(corr_matrix.iloc[i, j])
                    if corr_val > 0.95:
                        corr_pairs.append((corr_matrix.columns[i], corr_matrix.columns[j], corr_val))

            corr_pairs.sort(key=lambda x: x[2], reverse=True)
            print("\nTop 5 highly correlated pairs:")
            for pair in corr_pairs[:5]:
                print(".3f")

    print("\n4️⃣ FEATURE SELECTION STATUS:")
    print("-" * 30)

    # Check if WS6 was applied
    selected_path = Path('data/3_features/selected_features.json')
    if selected_path.exists():
        with open(selected_path, 'r') as f:
            selected_data = json.load(f)
        selected_features = selected_data['features']
        print("✅ WS6 Applied: {} features selected from {}".format(len(selected_features), len(master_df.columns)))
        print("✅ Feature reduction: {} features removed".format(len(master_df.columns) - len(selected_features)))

        # Check if selected features are in master table
        master_cols = set(master_df.columns)
        selected_cols = set(selected_features)
        if selected_cols.issubset(master_cols):
            print("✅ Selected features present in master table")
        else:
            missing = selected_cols - master_cols
            print("❌ Missing features in master table: {}".format(len(missing)))
    else:
        print("❌ WS6 NOT APPLIED: No selected_features.json found")
        print("💡 Recommendation: Run WS6 feature selection to reduce multicollinearity")

    print("\n5️⃣ RECOMMENDATIONS TO FIX ISSUES:")
    print("-" * 30)

    recommendations = []

    if len(rolling_mean_cols) == 0 or len(rolling_std_cols) == 0:
        recommendations.append("1. Add rolling_mean and rolling_std features in WS1")
        recommendations.append("   - WS1 should create features like: units_sold_rolling_mean_7, units_sold_rolling_std_7")

    if len(promo_cols) < 5:
        recommendations.append("2. Enhance promotional features in WS4")
        recommendations.append("   - Add: promo_frequency, days_since_promo, promo_lift, promo_effectiveness")

    if high_corr_count > 24:
        recommendations.append("3. Apply feature selection (WS6) to reduce multicollinearity")
        recommendations.append("   - Current: {} correlated pairs (threshold: 24)".format(high_corr_count))
        recommendations.append("   - WS6 should reduce to < 25 correlated pairs")

    if not selected_path.exists():
        recommendations.append("4. Run WS6 feature selection")
        recommendations.append("   - Command: python -c \"from src.3_feature_enrichment.WS6 import SelectionWorkstream; ws=SelectionWorkstream(); ws.process(df)\"")

    if len(temporal_cols) < 15:
        recommendations.append("5. Increase temporal feature coverage")
        recommendations.append("   - Current: {} temporal features (recommended: 15+)".format(len(temporal_cols)))

    for rec in recommendations:
        print(rec)

    print("\n🎯 SUMMARY:")
    print("=" * 30)
    print("Overall Score: {:.1f}% - {}".format(results['overall_score'], results['level']))
    print("Tests: {}/{} passed".format(results['passed_tests'], results['total_tests']))
    print("Failed: {}".format(results['failed_tests']))

    if results['overall_score'] >= 90:
        print("✅ QUALITY TARGET ACHIEVED (>=90%)")
    else:
        print("❌ Quality below target: {:.1f}% < 90%".format(results['overall_score']))

    print("\n📊 FEATURE STATISTICS:")
    print("Total features: {}".format(len(master_df.columns)))
    print("Numeric features: {}".format(len(numeric_cols)))
    print("Temporal features: {}".format(len(temporal_cols)))
    print("Promotional features: {}".format(len(promo_cols)))

if __name__ == "__main__":
    analyze_validation_issues()