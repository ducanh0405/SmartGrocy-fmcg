import polars as pl

df = pl.read_parquet('data/3_features/final_selected_features.parquet')
print('Columns:')
for col in df.columns:
    print(f'  {col}')

print(f'\nTarget in features: {"units_sold" in df.columns}')
print(f'Shape: {df.shape}')
