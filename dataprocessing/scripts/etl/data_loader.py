"""
Data Loading Module

This module provides functionality to load FMCG sales data from Parquet files
into PostgreSQL database with optimized chunked loading.
"""

import pandas as pd
from sqlalchemy import create_engine, text
import time
import os
from pathlib import Path

# Import centralized configuration
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

from utils.config import get_db_connection_string

# Main sample data file path
SAMPLE_DATA_PATH = "data/sample/sample_fmcg_sales_1percent_timebased.parquet"

def load_fmcg_sales_data(parquet_path: str, table_name: str = "fmcg_sales_data",
                        chunk_size: int = 10000) -> bool:
    """
    Load FMCG sales data from Parquet file to PostgreSQL database.

    Args:
        parquet_path: Path to the Parquet file
        table_name: Name of the table to create/load data into
        chunk_size: Number of rows to load per batch

    Returns:
        bool: True if successful, False otherwise
    """
    print("=" * 60)
    print(f"FMCG SALES DATA LOADING - {table_name.upper()}")
    print("=" * 60)

    # Validate input file
    if not os.path.exists(parquet_path):
        print(f"ERROR: File not found: {parquet_path}")
        return False

    # Load data
    print(f"Loading data from: {parquet_path}")
    try:
        df = pd.read_parquet(parquet_path)
        total_rows = len(df)
        print(f"SUCCESS: Data loaded: {total_rows:,} rows, {len(df.columns)} columns")
    except Exception as e:
        print(f"ERROR loading data: {e}")
        return False

    # Database connection
    pg_conn = get_db_connection_string()
    engine = create_engine(pg_conn)

    try:
        # Create table with simplified schema for main data
        print(f"Preparing table: {table_name}")
        with engine.connect() as conn:
            conn.execute(text(f"DROP TABLE IF EXISTS {table_name}"))

            # Create table with core columns
            conn.execute(text(f"""
                CREATE TABLE {table_name} (
                    date DATE,
                    year INTEGER,
                    month INTEGER,
                    day INTEGER,
                    store_id VARCHAR(50),
                    sku_id VARCHAR(50),
                    units_sold INTEGER,
                    gross_sales DECIMAL(12,2),
                    net_sales DECIMAL(12,2),
                    list_price DECIMAL(10,2),
                    discount_pct DECIMAL(5,4),
                    promo_flag BOOLEAN,
                    stock_on_hand INTEGER
                )
            """))
            conn.commit()
        print("Table created successfully")

        # Load data in chunks
        chunks = [df[i:i + chunk_size] for i in range(0, total_rows, chunk_size)]
        total_chunks = len(chunks)

        print(f"Loading in {total_chunks} chunks of {chunk_size:,} rows each")
        print("-" * 50)

        start_time = time.time()
        loaded_total = 0

        for i, chunk in enumerate(chunks, 1):
            chunk_start = time.time()

            # Select only columns that exist in our table schema
            columns_to_load = ['date', 'year', 'month', 'day', 'store_id', 'sku_id',
                             'units_sold', 'gross_sales', 'net_sales', 'list_price',
                             'discount_pct', 'promo_flag', 'stock_on_hand']

            # Filter to available columns
            available_columns = [col for col in columns_to_load if col in chunk.columns]
            chunk_filtered = chunk[available_columns]

            # Insert chunk
            chunk_filtered.to_sql(table_name, engine, if_exists='append', index=False, chunksize=1000)

            # Progress tracking
            loaded_total += len(chunk)
            chunk_time = time.time() - chunk_start
            elapsed = time.time() - start_time
            progress = (loaded_total / total_rows) * 100

            # ETA calculation
            if i > 1:
                avg_time = elapsed / i
                remaining = total_chunks - i
                eta = (avg_time * remaining) / 60
            else:
                eta = 0

            if i % 5 == 0 or i == total_chunks:
                print(f"Chunk {i:2d}/{total_chunks} | Loaded: {loaded_total:7,d}/{total_rows:,} "
                      f"({progress:5.1f}%) | ETA: {eta:.1f}min")

        # Final verification
        with engine.connect() as conn:
            result = conn.execute(text(f"SELECT COUNT(*) FROM {table_name}"))
            final_count = result.fetchone()[0]

        total_time = time.time() - start_time
        speed = final_count / total_time

        print("-" * 50)
        print("LOADING COMPLETED SUCCESSFULLY!")
        print(f"Total rows loaded: {final_count:,}")
        print(f"Total time: {total_time:.2f} seconds")
        print(f"Average speed: {speed:.0f} rows/second")
        print(f"Table: {table_name}")
        print("-" * 50)

        return True

    except Exception as e:
        print(f"ERROR during loading: {e}")
        return False

def verify_data_loading(table_name: str = "fmcg_sales_data") -> None:
    """
    Verify that data was loaded correctly.
    """
    print(f"\nVerifying data in table: {table_name}")

    pg_conn = get_db_connection_string()
    engine = create_engine(pg_conn)

    try:
        with engine.connect() as conn:
            # Get row count
            result = conn.execute(text(f"SELECT COUNT(*) FROM {table_name}"))
            count = result.fetchone()[0]
            print(f"Total rows: {count:,}")

            # Get sample data
            result = conn.execute(text(f"SELECT * FROM {table_name} LIMIT 3"))
            rows = result.fetchall()
            columns = result.keys()

            print(f"Columns: {len(columns)}")
            print("Sample data:")
            for i, row in enumerate(rows, 1):
                print(f"  Row {i}: store_id={row[4]}, sku_id={row[5]}, units_sold={row[6]}")

    except Exception as e:
        print(f"Error verifying data: {e}")

if __name__ == "__main__":
    # Load the main sample data file
    parquet_path = SAMPLE_DATA_PATH

    if os.path.exists(parquet_path):
        print(f"Loading main sample data: {parquet_path}")
        success = load_fmcg_sales_data(parquet_path, "fmcg_sales_sample")
        if success:
            verify_data_loading("fmcg_sales_sample")
            print("\n✅ Sample data loaded successfully!")
            print("📊 Ready for data quality analysis and baseline modeling!")
        else:
            print("\n❌ Data loading failed. Check logs above.")
    else:
        print(f"❌ Main sample file not found: {parquet_path}")
        print("💡 Please run the sampling script first:")
        print("   python scripts/gen_sample_data/create_time_based_sample.py")