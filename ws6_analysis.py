print('🔍 WS6 FEATURE SELECTION OUTPUT ANALYSIS')
print('=' * 50)

import pandas as pd
import json
from pathlib import Path
import numpy as np

# 1. Check WS6 output - selected features
print('1️⃣ WS6 FEATURE SELECTION RESULTS:')
print('-' * 30)

selected_features_path = Path('data/3_features/selected_features.json')
if selected_features_path.exists():
    with open(selected_features_path, 'r') as f:
        selected_data = json.load(f)

    selected_features = selected_data['features']
    metadata = selected_data['metadata']

    print('✅ Selected features file exists')
    print(f'   Total selected features: {len(selected_features)}')
    print(f'   Selection method: {metadata.get("method", "unknown")}')
    print(f'   Selection timestamp: {metadata.get("timestamp", "unknown")}')

    # Show feature types
    temporal = [f for f in selected_features if any(x in f.lower() for x in ['lag', 'rolling', 'ewm', 'expanding'])]
    promo = [f for f in selected_features if any(x in f.lower() for x in ['promo', 'discount'])]
    agg = [f for f in selected_features if any(x in f.lower() for x in ['mean', 'std', 'sum', 'count'])]
    other = [f for f in selected_features if f not in temporal + promo + agg]

    print(f'   Temporal features: {len(temporal)}')
    print(f'   Promotional features: {len(promo)}')
    print(f'   Aggregated features: {len(agg)}')
    print(f'   Other features: {len(other)}')

    print(f'\n   Sample features: {selected_features[:10]}')

else:
    print('❌ Selected features file not found')

# 2. Check master table after WS6
print('\n\n2️⃣ MASTER TABLE AFTER WS6:')
print('-' * 30)

master_path = Path('data/3_features/master_table_optimized.parquet')
if master_path.exists():
    df = pd.read_parquet(master_path)
    print(f'✅ Master table loaded: {df.shape[0]:,} rows × {df.shape[1]} columns')

    # Check if features match selection
    if selected_features_path.exists():
        selected_cols = set(selected_features)
        df_cols = set(df.columns)

        if selected_cols.issubset(df_cols):
            print('✅ All selected features present in master table')
        else:
            missing = selected_cols - df_cols
            extra = df_cols - selected_cols
            print('⚠️  Feature mismatch:')
            if missing:
                print(f'     Missing in master table: {len(missing)} features')
            if extra:
                print(f'     Extra in master table: {len(extra)} features')

    # Check target variable
    if 'units_sold' in df.columns:
        print('✅ Target variable present: units_sold')
        target_stats = df['units_sold'].describe()
        print(f'   Target stats: mean={target_stats["mean"]:.2f}, std={target_stats["std"]:.2f}, min={target_stats["min"]:.2f}, max={target_stats["max"]:.2f}')
    else:
        print('❌ Target variable missing')

else:
    print('❌ Master table not found')

# 3. Check model training input data
print('\n\n3️⃣ MODEL TRAINING INPUT DATA:')
print('-' * 30)

train_files = [
    'data/splits/X_train.parquet',
    'data/splits/y_train.parquet',
    'data/splits/X_test.parquet',
    'data/splits/y_test.parquet'
]

for file_path in train_files:
    path = Path(file_path)
    if path.exists():
        try:
            df_temp = pd.read_parquet(path)
            print(f'✅ {Path(file_path).name}: {df_temp.shape[0]:,} rows × {df_temp.shape[1]} columns')

            # Check for training data specifically
            if 'X_train' in file_path:
                # Verify features match selection
                if selected_features_path.exists():
                    feature_cols = [col for col in df_temp.columns if col != 'units_sold']
                    if set(feature_cols) == set(selected_features):
                        print('   ✅ Features match WS6 selection')
                    else:
                        print('   ⚠️  Feature count mismatch: X_train has {}, WS6 selected {}'.format(len(feature_cols), len(selected_features)))

        except Exception as e:
            print('❌ {}: Error loading - {}'.format(Path(file_path).name, e))
    else:
        print('❌ {}: File not found'.format(Path(file_path).name))

# 4. Check feature importance if available
print('\n\n4️⃣ FEATURE IMPORTANCE ANALYSIS:')
print('-' * 30)

importance_path = Path('models/xgboost_quantile/feature_importance.csv')
if importance_path.exists():
    try:
        imp_df = pd.read_csv(importance_path)
        print('✅ Feature importance loaded: {} features'.format(len(imp_df)))

        # Show top 10 most important
        if len(imp_df) >= 10:
            print('\n   Top 10 most important features:')
            top_10 = imp_df.head(10)
            for i, row in top_10.iterrows():
                print('      {:2d}. {:30} {:.4f}'.format(i+1, row['feature'], row['importance']))

        # Check feature types in top 20
        top_20 = imp_df.head(20)
        temporal_count = sum(1 for f in top_20['feature'] if any(x in f.lower() for x in ['lag', 'rolling', 'ewm']))
        promo_count = sum(1 for f in top_20['feature'] if any(x in f.lower() for x in ['promo', 'discount']))
        agg_count = sum(1 for f in top_20['feature'] if any(x in f.lower() for x in ['mean', 'std', 'sum']))

        print('\n   Top 20 feature composition:')
        print('      Temporal: {}'.format(temporal_count))
        print('      Promotional: {}'.format(promo_count))
        print('      Aggregated: {}'.format(agg_count))
        print('      Other: {}'.format(20 - temporal_count - promo_count - agg_count))

    except Exception as e:
        print('❌ Error loading feature importance: {}'.format(e))
else:
    print('❌ Feature importance file not found')

# 5. Correlation analysis after WS6
print('\n\n5️⃣ CORRELATION ANALYSIS AFTER WS6:')
print('-' * 30)

if master_path.exists():
    try:
        # Sample for correlation analysis to avoid memory issues
        sample_size = min(50000, len(df))
        df_sample = df.sample(n=sample_size, random_state=42)

        # Get numeric columns only
        numeric_cols = [col for col in df_sample.columns
                       if pd.api.types.is_numeric_dtype(df_sample[col]) and col != 'units_sold']

        if len(numeric_cols) > 10:
            # Calculate correlation matrix
            corr_matrix = df_sample[numeric_cols].corr()

            # Find highly correlated pairs
            high_corr_pairs = []
            for i in range(len(numeric_cols)):
                for j in range(i+1, len(numeric_cols)):
                    corr_val = abs(corr_matrix.iloc[i, j])
                    if corr_val > 0.95:  # Very high correlation threshold
                        high_corr_pairs.append((numeric_cols[i], numeric_cols[j], corr_val))

            print('✅ Correlation analysis completed')
            print('   Sample size: {:,} rows'.format(sample_size))
            print('   Numeric features: {}'.format(len(numeric_cols)))
            print('   Highly correlated pairs (>0.95): {}'.format(len(high_corr_pairs)))

            if high_corr_pairs:
                print('\n   Top highly correlated pairs:')
                # Sort by correlation strength
                high_corr_pairs.sort(key=lambda x: x[2], reverse=True)
                for pair in high_corr_pairs[:5]:
                    print('      {:.3f}: {} ↔ {}'.format(pair[2], pair[0], pair[1]))
            else:
                print('   ✅ No highly correlated pairs found (>0.95)')

        else:
            print('⚠️  Not enough numeric features for correlation analysis')

    except Exception as e:
        print('❌ Error in correlation analysis: {}'.format(e))

print('\n' + '=' * 50)
print('ANALYSIS COMPLETE')