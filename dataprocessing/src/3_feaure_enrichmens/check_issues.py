import polars as pl

print('🔍 CHECKING CURRENT DATA QUALITY ISSUES')
print('=' * 50)

# Load final features
df = pl.read_parquet('../../data/3_features/final_selected_features.parquet')
print(f'Dataset: {df.shape[0]:,} rows × {df.shape[1]} columns')

# 1. Check for duplicates
print(f'\n1. DUPLICATES:')
initial_rows = len(df)
df_no_dup = df.unique()  # Remove exact duplicates
duplicates = initial_rows - len(df_no_dup)
duplicate_pct = (duplicates / initial_rows) * 100
print(f'   Found: {duplicates} duplicate rows ({duplicate_pct:.2f}%)')
print(f'   Expected: 121 rows (0.69%) - {'✅ MATCH' if abs(duplicates - 121) <= 5 else '❌ MISMATCH'}')

# 2. Check object columns
print(f'\n2. OBJECT COLUMNS:')
object_cols = []
for col in df.columns:
    if df[col].dtype == pl.Utf8:
        unique_count = df[col].n_unique()
        object_cols.append((col, unique_count))

print(f'   Found: {len(object_cols)} object columns')
for col, unique_count in object_cols:
    status = '❌ PROBLEM' if col == 'date' or col == 'current_promo_streak' else 'ℹ️  INFO'
    print(f'   {status} {col}: {unique_count} unique values')

# 3. Check column name spaces
print(f'\n3. COLUMN NAME SPACES:')
space_cols = []
for col in df.columns:
    if col.endswith(' ') or col.startswith(' '):
        space_cols.append(col)

print(f'   Found: {len(space_cols)} columns with leading/trailing spaces')
if space_cols:
    for col in space_cols[:5]:  # Show first 5
        print(f'   ❌ \"{col}\"')
    if len(space_cols) > 5:
        print(f'   ... and {len(space_cols) - 5} more')
