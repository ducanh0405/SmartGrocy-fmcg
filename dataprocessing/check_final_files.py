import polars as pl

# Check final files
parquet_file = 'data/3_features/final_selected_features.parquet'
csv_file = 'data/3_features/final_selected_features.csv'

print('🔍 CHECKING FINAL FILES')
print('=' * 40)

# Check parquet
df_pq = pl.read_parquet(parquet_file)
print(f'Parquet: {df_pq.shape[0]:,} rows × {df_pq.shape[1]} columns')

# Check CSV
df_csv = pl.read_csv(csv_file)
print(f'CSV: {df_csv.shape[0]:,} rows × {df_csv.shape[1]} columns')

# Check duplicates
dup_pq = len(df_pq) - len(df_pq.unique())
dup_csv = len(df_csv) - len(df_csv.unique())
print(f'Duplicates in parquet: {dup_pq}')
print(f'Duplicates in CSV: {dup_csv}')

# Check scaled features
scaled_cols = [col for col in df_pq.columns if col.endswith('_scaled')]
print(f'Scaled features: {len(scaled_cols)}')

# Check column spaces
space_cols = [col for col in df_pq.columns if ' ' in col]
print(f'Columns with spaces: {len(space_cols)}')
if space_cols:
    print(f'  Spaces in: {space_cols[:3]}')

# Check stock/price issues
stock_cols = [col for col in df_pq.columns if 'stock' in col.lower()]
price_cols = [col for col in df_pq.columns if 'price' in col.lower()]

print(f'\nStock columns: {len(stock_cols)}')
print(f'Price columns: {len(price_cols)}')

if stock_cols:
    for col in stock_cols[:2]:
        min_val = df_pq[col].min()
        neg_count = (df_pq[col] < 0).sum()
        print(f'  {col}: min={min_val:.3f}, negatives={neg_count}')

if price_cols:
    for col in price_cols[:2]:
        min_val = df_pq[col].min()
        zero_count = (df_pq[col] <= 0).sum()
        print(f'  {col}: min={min_val:.3f}, non-positive={zero_count}')