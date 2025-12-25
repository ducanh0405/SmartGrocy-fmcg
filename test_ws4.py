import sys
import os
sys.path.append('src/3_feature_enrichment')

try:
    from WS4 import PromotionalWorkstream
    import pandas as pd
    from pathlib import Path

    # Load raw data
    raw_path = Path('data/0_raw/data/fmcg_sales_3years_1M_rows.parquet')
    if raw_path.exists():
        df = pd.read_parquet(raw_path)
        print('Loaded raw data: {:,} rows × {} columns'.format(df.shape[0], df.shape[1]))

        # Create sample for testing
        sample_df = df.head(10000).copy()  # Small sample for testing
        print('Using sample: {:,} rows'.format(sample_df.shape[0]))

        # Initialize WS4
        ws4 = PromotionalWorkstream()
        print('WS4 initialized')

        # Process
        result_df = ws4.execute(sample_df)
        print('WS4 completed: {} columns'.format(result_df.shape[1]))

        # Check created features
        promo_features = [col for col in result_df.columns if any(x in col.lower() for x in ['promo', 'discount'])]
        print('\nPromotional features created ({}):'.format(len(promo_features)))
        for col in promo_features[:10]:  # Show first 10
            print('  {}'.format(col))

        # Check specific missing features
        missing_features = ['promo_frequency', 'days_since_promo', 'promo_lift', 'typical_promo_interval']
        found_missing = []
        for feature in missing_features:
            matches = [col for col in result_df.columns if feature in col.lower()]
            if matches:
                found_missing.extend(matches)

        print('\nFeatures found for missing patterns:')
        for feature in found_missing:
            print('  {} {}'.format('✅', feature))

        # Check if has_discount was created
        if 'has_discount' in result_df.columns:
            has_discount_count = result_df['has_discount'].sum()
            print('\nHas discount count: {} out of {}'.format(has_discount_count, len(result_df)))

    else:
        print('Raw data not found: {}'.format(raw_path))

except Exception as e:
    print('Error: {}'.format(e))
    import traceback
    traceback.print_exc()