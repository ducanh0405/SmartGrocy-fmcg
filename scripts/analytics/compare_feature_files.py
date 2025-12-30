#!/usr/bin/env python3
"""
Compare two feature files to identify differences.
"""
import pandas as pd
import numpy as np
from pathlib import Path

print("="*80)
print("COMPARING FEATURE FILES")
print("="*80)

file1 = Path("data/3_features/final_selected_features.parquet")
file2 = Path("data/3_features/final_selected_features_cleaned.parquet")

# Load both files
print("\nLoading files...")
df1 = pd.read_parquet(file1) if file1.exists() else None
df2 = pd.read_parquet(file2) if file2.exists() else None

if df1 is None:
    print(f"ERROR: {file1} not found")
    exit(1)

if df2 is None:
    print(f"ERROR: {file2} not found")
    exit(1)

print(f"\nFile 1: {file1.name}")
print(f"  Shape: {df1.shape[0]:,} rows × {df1.shape[1]} columns")
print(f"  Memory: {df1.memory_usage(deep=True).sum() / 1024**2:.2f} MB")
print(f"  File size: {file1.stat().st_size / 1024**2:.2f} MB")

print(f"\nFile 2: {file2.name}")
print(f"  Shape: {df2.shape[0]:,} rows × {df2.shape[1]} columns")
print(f"  Memory: {df2.memory_usage(deep=True).sum() / 1024**2:.2f} MB")
print(f"  File size: {file2.stat().st_size / 1024**2:.2f} MB")

# Compare shapes
print("\n" + "="*80)
print("SHAPE COMPARISON")
print("="*80)
print(f"Rows difference: {df1.shape[0]:,} vs {df2.shape[0]:,} (diff: {df1.shape[0] - df2.shape[0]:,})")
print(f"Columns difference: {df1.shape[1]} vs {df2.shape[1]} (diff: {df1.shape[1] - df2.shape[1]})")

# Compare columns
print("\n" + "="*80)
print("COLUMN COMPARISON")
print("="*80)

cols1 = set(df1.columns)
cols2 = set(df2.columns)

only_in_file1 = cols1 - cols2
only_in_file2 = cols2 - cols1
common_cols = cols1 & cols2

print(f"Columns in file1 only: {len(only_in_file1)}")
if len(only_in_file1) > 0:
    print(f"  {list(only_in_file1)[:10]}{'...' if len(only_in_file1) > 10 else ''}")

print(f"\nColumns in file2 only: {len(only_in_file2)}")
if len(only_in_file2) > 0:
    print(f"  {list(only_in_file2)[:10]}{'...' if len(only_in_file2) > 10 else ''}")

print(f"\nCommon columns: {len(common_cols)}")

# Compare data types for common columns
print("\n" + "="*80)
print("DATA TYPE COMPARISON (Common Columns)")
print("="*80)

dtype_differences = []
for col in sorted(common_cols):
    dtype1 = df1[col].dtype
    dtype2 = df2[col].dtype
    if dtype1 != dtype2:
        dtype_differences.append((col, dtype1, dtype2))

if len(dtype_differences) > 0:
    print(f"Found {len(dtype_differences)} columns with different data types:")
    for col, dt1, dt2 in dtype_differences[:10]:
        print(f"  {col}: {dt1} vs {dt2}")
    if len(dtype_differences) > 10:
        print(f"  ... and {len(dtype_differences) - 10} more")
else:
    print("All common columns have same data types")

# Compare sample data for common columns
print("\n" + "="*80)
print("SAMPLE DATA COMPARISON")
print("="*80)

# Check if they have same index/keys
if 'date' in common_cols and 'store_id' in common_cols and 'sku_id' in common_cols:
    # Try to merge on keys
    try:
        # Get first few rows for comparison
        sample_size = min(5, len(df1), len(df2))
        sample1 = df1[['date', 'store_id', 'sku_id'] + list(common_cols)[:5]].head(sample_size)
        sample2 = df2[['date', 'store_id', 'sku_id'] + list(common_cols)[:5]].head(sample_size)
        
        print(f"\nFirst {sample_size} rows comparison:")
        print("\nFile 1 sample:")
        print(sample1.to_string())
        print("\nFile 2 sample:")
        print(sample2.to_string())
    except Exception as e:
        print(f"Could not compare samples: {e}")

# Compare key statistics
print("\n" + "="*80)
print("STATISTICAL COMPARISON (Common Numeric Columns)")
print("="*80)

numeric_cols = [col for col in common_cols if pd.api.types.is_numeric_dtype(df1[col]) and pd.api.types.is_numeric_dtype(df2[col])]

if len(numeric_cols) > 0:
    print(f"\nComparing {len(numeric_cols)} numeric columns...")
    
    # Compare means
    means1 = df1[numeric_cols].mean()
    means2 = df2[numeric_cols].mean()
    mean_diff = (means1 - means2).abs()
    
    print(f"\nColumns with largest mean differences:")
    top_diff = mean_diff.nlargest(10)
    for col, diff in top_diff.items():
        print(f"  {col}: {means1[col]:.4f} vs {means2[col]:.4f} (diff: {diff:.4f})")

# Check for missing values
print("\n" + "="*80)
print("MISSING VALUES COMPARISON")
print("="*80)

missing1 = df1.isnull().sum()
missing2 = df2.isnull().sum()

cols_with_missing1 = missing1[missing1 > 0]
cols_with_missing2 = missing2[missing2 > 0]

print(f"\nFile 1 - Columns with missing values: {len(cols_with_missing1)}")
if len(cols_with_missing1) > 0:
    for col, count in cols_with_missing1.head(10).items():
        pct = count / len(df1) * 100
        print(f"  {col}: {count:,} ({pct:.2f}%)")

print(f"\nFile 2 - Columns with missing values: {len(cols_with_missing2)}")
if len(cols_with_missing2) > 0:
    for col, count in cols_with_missing2.head(10).items():
        pct = count / len(df2) * 100
        print(f"  {col}: {count:,} ({pct:.2f}%)")

# Check date ranges
print("\n" + "="*80)
print("DATE RANGE COMPARISON")
print("="*80)

if 'date' in common_cols:
    print(f"File 1 date range: {df1['date'].min()} to {df1['date'].max()}")
    print(f"File 2 date range: {df2['date'].min()} to {df2['date'].max()}")
    
    unique_dates1 = df1['date'].nunique()
    unique_dates2 = df2['date'].nunique()
    print(f"File 1 unique dates: {unique_dates1}")
    print(f"File 2 unique dates: {unique_dates2}")

# Check store/SKU counts
if 'store_id' in common_cols:
    print(f"\nFile 1 unique stores: {df1['store_id'].nunique()}")
    print(f"File 2 unique stores: {df2['store_id'].nunique()}")

if 'sku_id' in common_cols:
    print(f"File 1 unique SKUs: {df1['sku_id'].nunique()}")
    print(f"File 2 unique SKUs: {df2['sku_id'].nunique()}")

# Summary
print("\n" + "="*80)
print("SUMMARY")
print("="*80)

print(f"\nKey Differences:")
print(f"  1. Row count: {df1.shape[0]:,} vs {df2.shape[0]:,}")
print(f"  2. Column count: {df1.shape[1]} vs {df2.shape[1]}")
print(f"  3. Columns only in file1: {len(only_in_file1)}")
print(f"  4. Columns only in file2: {len(only_in_file2)}")
print(f"  5. Data type differences: {len(dtype_differences)}")
print(f"  6. Memory usage: {df1.memory_usage(deep=True).sum() / 1024**2:.2f} MB vs {df2.memory_usage(deep=True).sum() / 1024**2:.2f} MB")

print("\n" + "="*80)
