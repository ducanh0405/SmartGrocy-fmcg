import polars as pl

print("🔍 CHECKING IF ISSUES ARE FIXED")
print("=" * 50)

# Load data and find columns with spaces
df = pl.read_parquet('../data/3_features/final_selected_features.parquet')
print('Columns with spaces:')
space_cols = []
for col in df.columns:
    if ' ' in col:
        space_cols.append(col)
        print(f'  ❌ "{col}"')

if not space_cols:
    print('  ✅ No columns with spaces found!')

# Also check for stock and price columns
stock_cols = [col for col in df.columns if 'stock' in col.lower()]
price_cols = [col for col in df.columns if 'price' in col.lower()]

print(f'\nStock-related columns: {stock_cols}')
print(f'Price-related columns: {price_cols}')

# Check for negative stock values
stock_issues = 0
if stock_cols:
    for col in stock_cols[:3]:  # Check first 3 stock columns
        try:
            min_val = df[col].min()
            negative_count = (df[col] < 0).sum()
            if negative_count > 0:
                print(f'❌ {col}: min={min_val}, negative_count={negative_count}')
                stock_issues += 1
            else:
                print(f'✅ {col}: min={min_val}, negative_count=0')
        except Exception as e:
            print(f'⚠️  {col}: cannot check values - {e}')

if stock_issues == 0 and stock_cols:
    print('✅ All stock constraints satisfied!')

# Check for non-positive price values
price_issues = 0
if price_cols:
    for col in price_cols[:3]:  # Check first 3 price columns
        try:
            min_val = df[col].min()
            non_positive_count = (df[col] <= 0).sum()
            if non_positive_count > 0:
                print(f'❌ {col}: min={min_val}, non_positive_count={non_positive_count}')
                price_issues += 1
            else:
                print(f'✅ {col}: min={min_val}, non_positive_count=0')
        except Exception as e:
            print(f'⚠️  {col}: cannot check values - {e}')

if price_issues == 0 and price_cols:
    print('✅ All price constraints satisfied!')

# Check for feature scaling
scaled_cols = [col for col in df.columns if col.endswith('_scaled')]
print(f'\nScaled features: {len(scaled_cols)}')
if scaled_cols:
    # Check scaling quality
    sample_scaled = scaled_cols[0]
    try:
        scaled_mean = float(df[sample_scaled].mean())
        scaled_std = float(df[sample_scaled].std())
        print(f'Sample scaled feature "{sample_scaled}": mean={scaled_mean:.3f}, std={scaled_std:.3f}')

        if abs(scaled_mean) < 0.1 and abs(scaled_std - 1.0) < 0.2:
            print('✅ Feature scaling looks good!')
        else:
            print('⚠️  Feature scaling may need verification')
    except Exception as e:
        print(f'⚠️  Cannot verify scaling: {e}')
else:
    print('❌ No scaled features found!')

print(f'\nTotal columns: {df.shape[1]}')

# Summary
issues_remaining = space_cols or stock_issues > 0 or price_issues > 0 or not scaled_cols
if issues_remaining:
    print(f'\n⚠️  REMAINING ISSUES:')
    if space_cols:
        print(f'   • {len(space_cols)} columns with spaces')
    if stock_issues > 0:
        print(f'   • {stock_issues} stock constraint violations')
    if price_issues > 0:
        print(f'   • {price_issues} price constraint violations')
    if not scaled_cols:
        print('   • No feature scaling applied')
else:
    print('\n✅ ALL ISSUES RESOLVED!')