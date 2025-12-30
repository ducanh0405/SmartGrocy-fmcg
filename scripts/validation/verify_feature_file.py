#!/usr/bin/env python3
"""Verify feature file has correct number of rows."""
import pandas as pd
from pathlib import Path

file_path = Path("data/3_features/final_selected_features.parquet")

if file_path.exists():
    df = pd.read_parquet(file_path)
    print(f"File: {file_path.name}")
    print(f"Rows: {df.shape[0]:,}")
    print(f"Columns: {df.shape[1]}")
    print(f"Date range: {df['date'].min()} to {df['date'].max()}")
    print(f"Expected: 1,100,000 rows")
    
    if df.shape[0] == 1100000:
        print("\nSTATUS: CORRECT - File has full dataset")
    elif df.shape[0] == 11000:
        print("\nSTATUS: WARNING - File has sample data (11K rows)")
    elif df.shape[0] == 1000:
        print("\nSTATUS: ERROR - File has only 1K rows (test data)")
    else:
        print(f"\nSTATUS: UNEXPECTED - File has {df.shape[0]:,} rows")
else:
    print(f"ERROR: File not found: {file_path}")
