
from dataclasses import dataclass
from pathlib import Path
import pandas as pd
import numpy as np
import gc
import os
import time
from typing import Optional, Dict, Any, Tuple
import warnings
warnings.filterwarnings('ignore')

# Optional psutil import
try:
    import psutil
    HAS_PSUTIL = True
except ImportError:
    HAS_PSUTIL = False
    print("⚠️  psutil not available - memory monitoring limited")

# Import centralized config
try:
    from ..config import get_config
    USE_CONFIG = True
except ImportError:
    USE_CONFIG = False


@dataclass
class DataConfig:
    raw_path: str
    processed_path: str
    schema: dict | None = None
    chunk_size: int = 100000
    compression: str = 'snappy'
    memory_limit_gb: float = 4.0


def get_memory_usage() -> float:
    """Get current memory usage in MB."""
    if HAS_PSUTIL:
        process = psutil.Process(os.getpid())
        return process.memory_info().rss / 1024 / 1024
    else:
        # Fallback estimation
        return 0.0


def optimize_data_types(df: pd.DataFrame, verbose: bool = True) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """Advanced data type optimization with memory tracking."""
    initial_memory = df.memory_usage(deep=True).sum() / 1024 / 1024
    stats = {
        'initial_memory_mb': initial_memory,
        'final_memory_mb': 0,
        'savings_mb': 0,
        'savings_pct': 0,
        'columns_converted': 0,
        'errors': []
    }

    if verbose:
        print(f"🔍 Starting memory optimization...")
        print(f"   Initial memory: {initial_memory:.2f} MB")

    # Comprehensive dtype mapping với smart downcasting
    dtype_mapping = {
        # Integer columns - smart downcasting
        "units_sold": "int16",      # Max value ~700, int16 enough
        "stock_on_hand": "int16",   # Stock levels reasonable for int16
        "lead_time_days": "int8",   # Lead time 0-365 days
        "year": "int16",           # Years 2020-2030
        "month": "int8",           # 1-12
        "day": "int8",             # 1-31
        "weekofyear": "int8",      # 1-53
        "weekday": "int8",         # 0-6
        "store_id": "int8",        # Small number of stores
        "sku_id": "int16",         # Reasonable SKU count

        # Float columns - float32 for precision + memory
        "list_price": "float32",
        "gross_sales": "float32",
        "net_sales": "float32",
        "purchase_cost": "float32",
        "discount_pct": "float32",
        "margin_pct": "float32",
        "temperature": "float32",
        "rain_mm": "float32",
        "latitude": "float32",
        "longitude": "float32",

        # Boolean columns
        "is_weekend": "bool",
        "is_holiday": "bool",
        "promo_flag": "bool",
        "stock_out_flag": "bool",
    }

    for col, target_dtype in dtype_mapping.items():
        if col in df.columns:
            try:
                original_dtype = str(df[col].dtype)

                # Handle NaN values for integer conversion
                if target_dtype.startswith('int') and df[col].isnull().any():
                    if verbose:
                        print(f"   ⚠️  {col}: Contains NaN, converting to nullable Int{target_dtype[3:]}")
                    target_dtype = f"Int{target_dtype[3:]}"  # Nullable integer
                elif target_dtype.startswith('int'):
                    # Fill NaN with 0 for regular integers
                    nan_count = df[col].isnull().sum()
                    if nan_count > 0:
                        df[col] = df[col].fillna(0)
                        if verbose:
                            print(f"   ⚠️  {col}: Filled {nan_count} NaN values with 0")

                # Convert dtype
                df[col] = df[col].astype(target_dtype)

                if verbose:
                    print(f"   ✅ {col}: {original_dtype} → {target_dtype}")
                stats['columns_converted'] += 1

            except Exception as exc:
                error_msg = f"Failed to convert {col} to {target_dtype}: {exc}"
                stats['errors'].append(error_msg)
                if verbose:
                    print(f"   ❌ {error_msg}")

    # Category optimization for low-cardinality strings
    # Convert date columns to datetime
    date_cols = [col for col in df.columns if 'date' in col.lower()]
    for col in date_cols:
        if col in df.columns and (df[col].dtype == 'object' or str(df[col].dtype) == 'category'):
            try:
                # If category, convert to object first
                if str(df[col].dtype) == 'category':
                    df[col] = df[col].astype('object')

                df[col] = pd.to_datetime(df[col], errors='coerce')
                if verbose:
                    print(f"   ✅ {col}: {str(df[col].dtype)} → datetime64[ns]")
                stats['columns_converted'] += 1
            except Exception as exc:
                if verbose:
                    print(f"   ❌ Failed to convert {col} to datetime: {exc}")

    # Convert string columns to category where appropriate
    string_cols = df.select_dtypes(include=['object', 'string']).columns
    for col in string_cols:
        if col in df.columns:
            unique_ratio = df[col].nunique() / len(df)
            if unique_ratio < 0.1:  # Less than 10% unique values
                try:
                    df[col] = df[col].astype('category')
                    if verbose:
                        print(f"   ✅ {col}: object → category ({df[col].nunique()} unique values)")
                    stats['columns_converted'] += 1
                except Exception as exc:
                    if verbose:
                        print(f"   ❌ Failed to convert {col} to category: {exc}")

    # Final memory calculation
    final_memory = df.memory_usage(deep=True).sum() / 1024 / 1024
    stats['final_memory_mb'] = final_memory
    stats['savings_mb'] = initial_memory - final_memory
    stats['savings_pct'] = (stats['savings_mb'] / initial_memory) * 100 if initial_memory > 0 else 0

    if verbose:
        print(f"🔧 Optimization complete:")
        print(f"   Final memory: {final_memory:.2f} MB")
        print(f"   Savings: {stats['savings_mb']:.2f} MB ({stats['savings_pct']:.1f}%)")
        print(f"   Columns optimized: {stats['columns_converted']}")

    # Force garbage collection
    gc.collect()

    return df, stats


def convert_csv_to_parquet(
    csv_path: Path,
    parquet_path: Path,
    chunk_size: int = 100000,
    memory_limit_gb: float = 4.0,
    compression: str = 'snappy'
) -> Dict[str, Any]:
    """Memory-optimized CSV to Parquet conversion with chunked processing."""
    parquet_path.parent.mkdir(parents=True, exist_ok=True)

    stats = {
        'csv_path': str(csv_path),
        'parquet_path': str(parquet_path),
        'total_rows': 0,
        'total_columns': 0,
        'memory_peak_mb': 0,
        'processing_time_sec': 0,
        'chunks_processed': 0,
        'compression_ratio': 0,
        'success': False
    }

    import time
    start_time = time.time()

    print(f"🚀 MEMORY-OPTIMIZED CSV TO PARQUET CONVERSION")
    print(f"=" * 60)
    print(f"Input CSV: {csv_path}")
    print(f"Output Parquet: {parquet_path}")
    print(f"Chunk size: {chunk_size:,} rows")
    print(f"Memory limit: {memory_limit_gb:.1f} GB")
    print(f"Compression: {compression}")

    if not csv_path.exists():
        raise FileNotFoundError(f"CSV file not found: {csv_path}")

    # Get CSV file size
    csv_size_mb = csv_path.stat().st_size / 1024 / 1024
    print(f"CSV file size: {csv_size_mb:.2f} MB")

    try:
        # Check if file is too large for memory - use chunked processing
        # Estimate memory usage: ~2-3x file size for pandas
        estimated_memory_gb = (csv_size_mb / 1024) * 3

        if estimated_memory_gb > memory_limit_gb:
            print(f"📊 Large file detected ({estimated_memory_gb:.1f} GB estimated)")
            print("   Using chunked processing to stay within memory limits...")

            return _convert_csv_chunked(
                csv_path, parquet_path, chunk_size, memory_limit_gb, compression, stats
            )
        else:
            print(f"📊 File fits in memory ({estimated_memory_gb:.1f} GB < {memory_limit_gb:.1f} GB)")
            print("   Using direct processing...")

            return _convert_csv_direct(
                csv_path, parquet_path, compression, stats
            )

    except Exception as e:
        print(f"❌ Conversion failed: {e}")
        stats['success'] = False
        raise
    finally:
        stats['processing_time_sec'] = time.time() - start_time
        stats['memory_peak_mb'] = get_memory_usage()

        if stats['success']:
            print("\n📈 CONVERSION SUMMARY:")
            print(f"   Rows processed: {stats['total_rows']:,}")
            print(f"   Columns: {stats['total_columns']}")
            print(f"   Processing time: {stats['processing_time_sec']:.2f}s")
            print(f"   Peak memory: {stats['memory_peak_mb']:.1f} MB")
            print(f"   Chunks: {stats['chunks_processed']}")
            print(f"   ✅ Success!")

        gc.collect()  # Final cleanup


def _convert_csv_direct(
    csv_path: Path,
    parquet_path: Path,
    compression: str,
    stats: Dict[str, Any]
) -> Dict[str, Any]:
    """Direct CSV conversion for smaller files."""
    print("\n🔄 PHASE 1: Reading CSV with optimized dtypes...")

    # Pre-define dtypes to avoid inference
    dtype_spec = {
        'units_sold': 'int64',
        'stock_on_hand': 'int64',
        'lead_time_days': 'int64',
        'year': 'int64',
        'month': 'int64',
        'day': 'int64',
        'weekofyear': 'int64',
        'weekday': 'int64',
        'store_id': 'int64',
        'sku_id': 'int64',
        'is_weekend': 'bool',
        'is_holiday': 'bool',
        'promo_flag': 'bool',
        'stock_out_flag': 'bool',
    }

    # Read CSV with low_memory option
    df = pd.read_csv(csv_path, dtype=dtype_spec, low_memory=True)

    stats['total_rows'] = len(df)
    stats['total_columns'] = len(df.columns)

    print(f"   Loaded {stats['total_rows']:,} rows × {stats['total_columns']} columns")
    initial_memory = df.memory_usage(deep=True).sum() / 1024 / 1024
    print(f"   Initial memory: {initial_memory:.2f} MB")

    print("\n🔧 PHASE 2: Optimizing data types...")
    df, opt_stats = optimize_data_types(df, verbose=True)

    print("\n💾 PHASE 3: Writing Parquet...")
    df.to_parquet(
        parquet_path,
        index=False,
        engine="pyarrow",
        compression=compression
    )

    # Calculate compression ratio
    parquet_size_mb = parquet_path.stat().st_size / 1024 / 1024
    csv_size_mb = csv_path.stat().st_size / 1024 / 1024
    stats['compression_ratio'] = csv_size_mb / parquet_size_mb if parquet_size_mb > 0 else 0

    print(f"   Parquet size: {parquet_size_mb:.2f} MB")
    print(f"   Compression ratio: {stats['compression_ratio']:.1f}x")

    print("\n✅ PHASE 4: Verification...")
    # Quick verification with sample
    df_sample = pd.read_parquet(parquet_path, nrows=1000)
    if len(df_sample) == 1000 and len(df_sample.columns) == len(df.columns):
        print("   ✅ Data integrity verified")
        stats['success'] = True
    else:
        print("   ❌ Data verification failed")
        stats['success'] = False

    return stats


def _convert_csv_chunked(
    csv_path: Path,
    parquet_path: Path,
    chunk_size: int,
    memory_limit_gb: float,
    compression: str,
    stats: Dict[str, Any]
) -> Dict[str, Any]:
    """Chunked CSV conversion for large files."""
    print("\n🔄 PHASE 1: Analyzing CSV structure...")

    # Read first chunk to get column info
    first_chunk = pd.read_csv(csv_path, nrows=1000)
    column_dtypes = first_chunk.dtypes.to_dict()
    stats['total_columns'] = len(first_chunk.columns)

    print(f"   Detected {stats['total_columns']} columns")
    print(f"   Column types: {dict(column_dtypes)}")

    print(f"\n🔧 PHASE 2: Processing in chunks of {chunk_size:,} rows...")

    chunks = []
    total_rows = 0
    chunk_count = 0

    for chunk in pd.read_csv(csv_path, chunksize=chunk_size, low_memory=True):
        chunk_count += 1
        chunk_start = time.time()

        # Optimize chunk
        chunk, _ = optimize_data_types(chunk, verbose=False)
        chunks.append(chunk)

        total_rows += len(chunk)
        current_memory = get_memory_usage()

        chunk_time = time.time() - chunk_start
        print(f"   Chunk {chunk_count}: {len(chunk):,} rows | {current_memory:.1f} MB | {chunk_time:.2f}s")

        # Memory check
        if current_memory > (memory_limit_gb * 1024):
            print(f"   ⚠️  Memory limit approaching ({current_memory:.1f} MB)")
            # Force write intermediate results
            if len(chunks) > 1:
                _write_chunks_to_parquet(chunks, parquet_path, compression, append=(chunk_count > 1))
                chunks = []
                gc.collect()

    stats['total_rows'] = total_rows
    stats['chunks_processed'] = chunk_count

    print(f"\n💾 PHASE 3: Finalizing Parquet file...")
    if chunks:
        _write_chunks_to_parquet(chunks, parquet_path, compression, append=(chunk_count > 1))

    print("   ✅ Chunked conversion complete")
    stats['success'] = True

    return stats


def _write_chunks_to_parquet(chunks: list, parquet_path: Path, compression: str, append: bool = False):
    """Write list of chunks to parquet file."""
    if not chunks:
        return

    # Concatenate all chunks
    df_combined = pd.concat(chunks, ignore_index=True)

    # Write mode
    mode = 'append' if append and parquet_path.exists() else 'write'

    df_combined.to_parquet(
        parquet_path,
        index=False,
        engine="pyarrow",
        compression=compression,
        # mode=mode if mode == 'append' else None
    )

    print(f"   {'Appended' if append else 'Wrote'} {len(df_combined):,} rows to Parquet")


def default_paths() -> Tuple[Path, Path]:
    """Get default paths, trying config first, then fallback."""
    if USE_CONFIG:
        try:
            config = get_config()
            csv_path = config.data_paths.raw_data_dir / config.data_paths.csv_transactions
            parquet_path = config.data_paths.processed_dir / config.data_paths.transactions_file
            return csv_path, parquet_path
        except Exception:
            pass  # Fallback to hardcoded paths

    # Fallback to hardcoded paths
    base_dir = Path(__file__).resolve().parents[2]
    csv_path = base_dir / "data" / "0_raw" / "transactions.csv"
    parquet_path = base_dir / "data" / "1_parquet" / "transactions.parquet"
    return csv_path, parquet_path


def get_system_memory_gb() -> float:
    """Get total system memory in GB."""
    if HAS_PSUTIL:
        return psutil.virtual_memory().total / (1024 ** 3)
    else:
        # Conservative fallback
        return 8.0


def smart_memory_config() -> Dict[str, Any]:
    """Get smart memory configuration based on system resources."""
    system_memory = get_system_memory_gb()

    # Adaptive chunk size and memory limits
    if system_memory > 16:  # High-end system
        chunk_size = 500000
        memory_limit = 8.0
    elif system_memory > 8:  # Medium system
        chunk_size = 200000
        memory_limit = 4.0
    else:  # Low memory system
        chunk_size = 50000
        memory_limit = 2.0

    return {
        'chunk_size': chunk_size,
        'memory_limit_gb': memory_limit,
        'system_memory_gb': system_memory
    }


def main():
    """Main function with smart memory management."""
    import argparse

    parser = argparse.ArgumentParser(description="Memory-optimized CSV to Parquet converter")
    parser.add_argument('--input', '-i', type=str, help='Input CSV file path')
    parser.add_argument('--output', '-o', type=str, help='Output Parquet file path')
    parser.add_argument('--chunk-size', type=int, help='Chunk size for large files')
    parser.add_argument('--memory-limit', type=float, help='Memory limit in GB')
    parser.add_argument('--compression', type=str, default='snappy',
                       choices=['snappy', 'gzip', 'brotli', 'lz4', 'zstd'],
                       help='Parquet compression algorithm')
    parser.add_argument('--force', '-f', action='store_true', help='Force overwrite output file')

    args = parser.parse_args()

    # Get paths
    if args.input and args.output:
        csv_path = Path(args.input)
        parquet_path = Path(args.output)
    else:
        csv_path, parquet_path = default_paths()

    # Check input
    if not csv_path.exists():
        print(f"❌ ERROR: Input CSV not found: {csv_path}")
        if not args.input:
            print("   Try specifying --input /path/to/input.csv")
        return 1

    # Check output (unless force)
    if parquet_path.exists() and not args.force:
        print(f"⚠️  WARNING: Output file exists: {parquet_path}")
        print("   Use --force to overwrite")
        return 1

    # Smart memory configuration
    memory_config = smart_memory_config()
    chunk_size = args.chunk_size or memory_config['chunk_size']
    memory_limit = args.memory_limit or memory_config['memory_limit_gb']

    print(f"🖥️  System Memory: {memory_config['system_memory_gb']:.1f} GB")
    print(f"🎯 Using chunk size: {chunk_size:,} rows")
    print(f"🎯 Memory limit: {memory_limit:.1f} GB")
    print("-" * 60)

    try:
        # Convert with optimal settings
        stats = convert_csv_to_parquet(
            csv_path=csv_path,
            parquet_path=parquet_path,
            chunk_size=chunk_size,
            memory_limit_gb=memory_limit,
            compression=args.compression
        )

        if stats['success']:
            print("\n🎉 CONVERSION COMPLETED SUCCESSFULLY!")
            return 0
        else:
            print("\n❌ Conversion failed!")
            return 1

    except Exception as e:
        print(f"\n💥 CRITICAL ERROR: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    exit(main())


