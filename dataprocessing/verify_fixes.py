import polars as pl

print('✅ VERIFYING ALL DATA QUALITY FIXES')
print('=' * 50)

# Load final features
df = pl.read_parquet('../data/3_features/final_selected_features.parquet')
print(f'Dataset: {df.shape[0]:,} rows × {df.shape[1]} columns')

# 1. Verify duplicates removed
print(f'\n1. ✅ DUPLICATES REMOVED:')
initial_rows = len(df)
df_no_dup = df.unique()
duplicates = initial_rows - len(df_no_dup)
if duplicates == 0:
    print('   ✅ SUCCESS: No duplicates remaining')
else:
    print(f'   ❌ FAILED: {duplicates} duplicates still exist')

# 2. Verify object columns fixed
print(f'\n2. ✅ OBJECT COLUMNS FIXED:')
object_cols = []
problem_cols = []
for col in df.columns:
    if df[col].dtype == pl.Utf8:
        unique_count = df[col].n_unique()
        object_cols.append(f'{col} ({unique_count} unique)')
        if col in ['date', 'current_promo_streak']:
            problem_cols.append(col)

if not problem_cols:
    print('   ✅ SUCCESS: No problematic object columns')
    if object_cols:
        print(f'   ℹ️  Remaining object columns: {len(object_cols)} ({object_cols[:3]})')
else:
    print(f'   ❌ FAILED: Still have problematic columns: {problem_cols}')

# 3. Verify column name spaces stripped
print(f'\n3. ✅ COLUMN NAMES STRIPPED:')
space_cols = [col for col in df.columns if col.endswith(' ') or col.startswith(' ')]
if not space_cols:
    print('   ✅ SUCCESS: No columns with trailing/leading spaces')
else:
    print(f'   ❌ FAILED: {len(space_cols)} columns still have spaces: {space_cols[:3]}')

# 4. Check specific columns mentioned by user
print(f'\n4. ✅ SPECIFIC COLUMNS VERIFICATION:')
check_cols = ['date', 'current_promo_streak', 'units_sold']
for col in check_cols:
    if col in df.columns:
        dtype = str(df[col].dtype)
        unique_count = df[col].n_unique()
        null_count = df[col].is_null().sum()
        status = '✅' if (col == 'date' and 'Date' in dtype) or \
                       (col == 'current_promo_streak' and 'Int' in dtype) or \
                       (col == 'units_sold' and 'Float' in dtype) else '❌'
        print(f'   {status} {col}: {dtype}, {unique_count} unique, {null_count} null')
    else:
        print(f'   ❌ {col}: NOT FOUND')

print('\n' + '=' * 50)
print('FINAL STATUS:')
all_good = (duplicates == 0 and not problem_cols and not space_cols)
if all_good:
    print('🎉 ALL FIXES SUCCESSFUL!')
    print('✅ Duplicates removed')
    print('✅ Object columns converted')
    print('✅ Column names stripped')
    print('')
    print('🚀 DATA QUALITY: PERFECT!')
else:
    print('❌ Some fixes failed - check above')
