
from dataclasses import dataclass
import pandas as pd
import polars as pl
import os
from pathlib import Path

@dataclass
class DataConfig:
    raw_path: str
    processed_path: str
    schema: dict

def optimize_data_types(df):
    """
    Optimize data types for retail sales data to reduce memory usage.
    - Quantities (units_sold, stock_on_hand): int16 (max ~32k)
    - Prices (list_price, gross_sales, net_sales, purchase_cost): float32
    - Percentages (discount_pct, margin_pct): float32
    - Time-related integers: int16
    - Boolean flags: bool
    - Coordinates: float32
    """
    dtype_mapping = {
        # Quantities - int16 (max 32,767)
        'units_sold': 'int16',
        'stock_on_hand': 'int16',
        'lead_time_days': 'int16',

        # Time-related integers - int16
        'year': 'int16',
        'month': 'int8',  # 1-12
        'day': 'int8',    # 1-31
        'weekofyear': 'int8',  # 1-53
        'weekday': 'int8',     # 0-6

        # Prices and monetary values - float32
        'list_price': 'float32',
        'gross_sales': 'float32',
        'net_sales': 'float32',
        'purchase_cost': 'float32',

        # Percentages - float32
        'discount_pct': 'float32',
        'margin_pct': 'float32',

        # Weather data - float32
        'temperature': 'float32',
        'rain_mm': 'float32',

        # Geographic coordinates - float32
        'latitude': 'float32',
        'longitude': 'float32',

        # Boolean flags - bool
        'is_weekend': 'bool',
        'is_holiday': 'bool',
        'promo_flag': 'bool',
        'stock_out_flag': 'bool'
    }

    # Apply the data type conversions
    for col, dtype in dtype_mapping.items():
        if col in df.columns:
            try:
                df[col] = df[col].astype(dtype)
                print(f"[OK] Converted {col} to {dtype}")
            except Exception as e:
                print(f"[ERROR] Failed to convert {col} to {dtype}: {e}")

    return df

def main():
    # Define file paths
    csv_file_path = r"D:\datastorm\dataprocessing\data\0_raw\transactions.csv"
    output_dir = r"D:\datastorm\dataprocessing\data\1_parquet"
    parquet_file_path = os.path.join(output_dir, "transactions.parquet")

    # Create output directory if it doesn't exist
    os.makedirs(output_dir, exist_ok=True)

    print(f"Input CSV: {csv_file_path}")
    print(f"Output Parquet: {parquet_file_path}")
    print()

    # Read CSV file
    print("Reading CSV file...")
    df = pd.read_csv(csv_file_path)
    print(f"Data shape: {df.shape}")
    print(f"Columns: {list(df.columns)}")
    print(f"Memory usage before optimization: {df.memory_usage(deep=True).sum() / 1024 / 1024:.2f} MB")
    print()

    # Optimize data types for memory efficiency
    print("Optimizing data types...")
    df_original_memory = df.memory_usage(deep=True).sum()
    df = optimize_data_types(df)
    df_optimized_memory = df.memory_usage(deep=True).sum()
    memory_savings = (df_original_memory - df_optimized_memory) / 1024 / 1024
    memory_savings_pct = (memory_savings / (df_original_memory / 1024 / 1024)) * 100

    print(f"Memory usage after optimization: {df_optimized_memory / 1024 / 1024:.2f} MB")
    print(f"Memory savings: {memory_savings:.2f} MB ({memory_savings_pct:.1f}%)")
    print()

    # Display first few rows to verify data
    print("First few rows:")
    print(df.head())
    print()

    # Convert to Parquet format
    print("Converting to Parquet format...")
    df.to_parquet(parquet_file_path, index=False, engine='pyarrow')
    print(f"Successfully saved Parquet file to: {parquet_file_path}")

    # Check file size comparison
    csv_size = os.path.getsize(csv_file_path) / 1024 / 1024  # MB
    parquet_size = os.path.getsize(parquet_file_path) / 1024 / 1024  # MB
    compression_ratio = csv_size / parquet_size

    print(f"\nFile size comparison:")
    print(f"CSV size: {csv_size:.2f} MB")
    print(f"Parquet size: {parquet_size:.2f} MB")
    print(f"Compression ratio: {compression_ratio:.2f}x")
    print()

    # Verify the Parquet file can be read back
    print("Verifying Parquet file...")
    df_parquet = pd.read_parquet(parquet_file_path)
    print(f"Parquet data shape: {df_parquet.shape}")
    print("Parquet file verification successful!")

    # Compare original vs parquet data
    if df.equals(df_parquet):
        print("[OK] Data integrity verified: Original and Parquet data match perfectly")
    else:
        print("[WARNING] Data mismatch detected between original and Parquet")

if __name__ == "__main__":
    main()
