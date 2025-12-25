from src.production_pipeline import ProductionPipeline
import pandas as pd
from pathlib import Path
import json

print('🔧 TESTING WS6 WITH SAMPLE DATA')
print('=' * 40)

try:
    # Run pipeline with sample data
    print('Running pipeline...')
    p = ProductionPipeline()
    result = p.execute_production_run(sample_data=True)

    print('✅ Pipeline completed')

    # Check WS6 results
    selected_path = Path('data/3_features/selected_features.json')
    if selected_path.exists():
        with open(selected_path, 'r') as f:
            selected_data = json.load(f)
        selected_features = selected_data['features']
        print('✅ Selected features saved: {} features'.format(len(selected_features)))
        print('Method: {}'.format(selected_data['metadata'].get('method', 'unknown')))
    else:
        print('❌ Selected features file not found')

    # Check feature counts
    master_df = pd.read_parquet('data/3_features/master_table_optimized.parquet')
    x_train_df = pd.read_parquet('data/splits/X_train.parquet')

    print('Master table: {} features'.format(master_df.shape[1]))
    print('X_train: {} features'.format(x_train_df.shape[1]))

    if master_df.shape[1] == x_train_df.shape[1]:
        print('✅ Feature counts match!')
    else:
        print('❌ Feature counts differ')

    print('🎉 Test complete')

except Exception as e:
    print('❌ Error: {}'.format(e))
    import traceback
    traceback.print_exc()