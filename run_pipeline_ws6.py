from src.production_pipeline import ProductionPipeline
import time
import pandas as pd
from pathlib import Path

print('🔧 RUNNING PRODUCTION PIPELINE WITH WS6 FIXES')
print('=' * 60)

start_time = time.time()

try:
    # Initialize pipeline
    print('🚀 Initializing Production Pipeline...')
    p = ProductionPipeline()

    # Execute production run
    print('⚡ Starting production execution...')
    result = p.execute_production_run()

    execution_time = time.time() - start_time

    print(f'\n✅ Pipeline completed in {execution_time:.2f} seconds')
    print('🎯 Checking WS6 output...')

    # Check WS6 results
    selected_path = Path('data/3_features/selected_features.json')
    if selected_path.exists():
        with open(selected_path, 'r') as f:
            import json
            selected_data = json.load(f)
        print('Selected features saved: {} features'.format(len(selected_data['features'])))
    else:
        print('❌ Selected features file not found')

    # Check master table vs X_train
    master_df = pd.read_parquet('data/3_features/master_table_optimized.parquet')
    x_train_df = pd.read_parquet('data/splits/X_train.parquet')

    print('Master table: {} features'.format(master_df.shape[1]))
    print('X_train: {} features'.format(x_train_df.shape[1]))

    if master_df.shape[1] == x_train_df.shape[1]:
        print('✅ Feature counts match - WS6 working correctly')
    else:
        print('⚠️  Feature counts differ - checking details...')

        # Check correlation in master table
        numeric_cols = [col for col in master_df.columns if pd.api.types.is_numeric_dtype(master_df[col]) and col != 'units_sold']
        if len(numeric_cols) > 10:
            sample_corr = master_df[numeric_cols[:20]].corr()
            high_corr = sum(sum(abs(sample_corr) > 0.95)) - len(sample_corr)  # subtract diagonal
            print('High correlations in master table: {} pairs'.format(high_corr))

    print('\n🎉 WS6 ANALYSIS COMPLETE')

except Exception as e:
    print('❌ Pipeline failed: {}'.format(e))
    import traceback
    traceback.print_exc()