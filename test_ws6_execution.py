import sys
import os
sys.path.append('src/3_feature_enrichment')
sys.path.append('src')

import pandas as pd
from pathlib import Path

try:
    from WS6 import SelectionWorkstream
    print('✅ WS6 import successful')

    # Load master table
    master_path = Path('data/3_features/master_table_optimized.parquet')
    if not master_path.exists():
        print(f'❌ Master table not found: {master_path}')
        sys.exit(1)

    df = pd.read_parquet(master_path)
    print(f'✅ Loaded master table: {df.shape[0]:,} rows × {df.shape[1]} columns')

    # Initialize WS6
    ws6 = SelectionWorkstream()
    print('✅ WS6 initialized')

    # Execute WS6
    print('🚀 Executing WS6 feature selection...')
    result_df = ws6.process(df)
    print(f'✅ WS6 completed: {result_df.shape[0]:,} rows × {result_df.shape[1]} columns')

    # Check if selected features file was created
    selected_path = Path('data/3_features/selected_features.json')
    if selected_path.exists():
        import json
        with open(selected_path, 'r') as f:
            selected_data = json.load(f)
        selected_features = selected_data['features']
        print(f'✅ Selected features saved: {len(selected_features)} features')
        print(f'   Method: {selected_data["metadata"].get("method", "unknown")}')

        # Check feature reduction
        reduction = len(df.columns) - len(result_df.columns)
        print(f'   Features reduced: {len(df.columns)} → {len(result_df.columns)} ({reduction} removed)')

        # Check correlation improvement
        numeric_cols_original = [col for col in df.columns if pd.api.types.is_numeric_dtype(df[col]) and col != 'units_sold']
        numeric_cols_selected = [col for col in result_df.columns if pd.api.types.is_numeric_dtype(result_df[col]) and col != 'units_sold']

        if len(numeric_cols_original) > 10 and len(numeric_cols_selected) > 10:
            # Sample for correlation check
            sample_orig = df[numeric_cols_original[:20]].sample(5000, random_state=42)
            sample_sel = result_df[numeric_cols_selected[:20]].sample(5000, random_state=42)

            corr_orig = sample_orig.corr()
            corr_sel = sample_sel.corr()

            high_corr_orig = sum(sum(abs(corr_orig) > 0.95)) - len(corr_orig)
            high_corr_sel = sum(sum(abs(corr_sel) > 0.95)) - len(corr_sel)

            print(f'   High correlations: {high_corr_orig} → {high_corr_sel} (improved by {high_corr_orig - high_corr_sel})')

    else:
        print('❌ Selected features file not created')

    print('\\n🎉 WS6 TEST COMPLETED SUCCESSFULLY')

except Exception as e:
    print(f'❌ WS6 execution failed: {e}')
    import traceback
    traceback.print_exc()