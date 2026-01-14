"""
Memory Optimization Utilities
=============================

Advanced memory optimization for large datasets with automatic type conversion
and memory usage monitoring.
"""

import gc
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

import numpy as np
import pandas as pd
import psutil


class MemoryOptimizer:
    """
    Advanced memory optimizer for pandas DataFrames.

    Provides automatic type conversion, memory monitoring, and optimization
    strategies for large datasets.
    """

    def __init__(self):
        self.optimization_stats = {
            "initial_memory_mb": 0,
            "final_memory_mb": 0,
            "memory_saved_mb": 0,
            "memory_saved_pct": 0,
            "optimizations_applied": [],
        }

    def optimize_dataframe(
        self,
        df: pd.DataFrame,
        aggressive: bool = False,
        preserve_dtypes: Optional[Dict[str, str]] = None,
    ) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        """
        Optimize DataFrame memory usage.

        Args:
            df: Input DataFrame
            aggressive: Use aggressive optimization (may lose precision)
            preserve_dtypes: Columns to preserve original dtypes

        Returns:
            Tuple of (optimized_df, optimization_stats)
        """
        preserve_dtypes = preserve_dtypes or {}

        # Reset stats
        self.optimization_stats = {
            "initial_memory_mb": 0,
            "final_memory_mb": 0,
            "memory_saved_mb": 0,
            "memory_saved_pct": 0,
            "optimizations_applied": [],
        }

        df_optimized = df.copy()
        initial_memory = df.memory_usage(deep=True).sum() / 1024 / 1024
        self.optimization_stats["initial_memory_mb"] = initial_memory

        try:
            # 1. Convert object columns to category if appropriate
            df_optimized = self._optimize_object_columns(df_optimized, preserve_dtypes)

            # 2. Downcast numeric types
            df_optimized = self._optimize_numeric_columns(
                df_optimized, aggressive, preserve_dtypes
            )

            # 3. Optimize datetime columns
            df_optimized = self._optimize_datetime_columns(df_optimized)

            # 4. Force garbage collection
            gc.collect()

            # Calculate final memory
            final_memory = df_optimized.memory_usage(deep=True).sum() / 1024 / 1024
            self.optimization_stats["final_memory_mb"] = final_memory
            self.optimization_stats["memory_saved_mb"] = initial_memory - final_memory
            self.optimization_stats["memory_saved_pct"] = (
                self.optimization_stats["memory_saved_mb"] / initial_memory * 100
                if initial_memory > 0
                else 0
            )

            print("Memory optimization completed:")
            print(f"  Initial: {initial_memory:.1f} MB")
            print(f"  Final: {final_memory:.1f} MB")
            print(
                f"  Saved: {self.optimization_stats['memory_saved_mb']:.1f} MB "
                f"({self.optimization_stats['memory_saved_pct']:.1f}%)"
            )
            print(
                f"  Optimizations: {len(self.optimization_stats['optimizations_applied'])} applied"
            )

            return df_optimized, self.optimization_stats

        except Exception as e:
            print(f"Memory optimization failed: {e}")
            return df, self.optimization_stats

    def _optimize_object_columns(
        self, df: pd.DataFrame, preserve_dtypes: Dict[str, str]
    ) -> pd.DataFrame:
        """Optimize object columns by converting to category where appropriate."""
        object_cols = df.select_dtypes(include=["object"]).columns

        for col in object_cols:
            if col in preserve_dtypes:
                continue

            try:
                # Check if column should be converted to category
                unique_count = df[col].nunique()
                total_count = len(df)

                # Convert if unique values are < 10% of total or < 1000
                if unique_count < min(1000, total_count * 0.1):
                    df[col] = df[col].astype("category")
                    self.optimization_stats["optimizations_applied"].append(
                        f"category_{col}"
                    )
            except Exception as e:
                print(f"Warning: Could not optimize column {col}: {e}")

        return df

    def _optimize_numeric_columns(
        self, df: pd.DataFrame, aggressive: bool, preserve_dtypes: Dict[str, str]
    ) -> pd.DataFrame:
        """Optimize numeric columns by downcasting."""

        # Float64 -> Float32
        float64_cols = df.select_dtypes(include=["float64"]).columns
        for col in float64_cols:
            if col in preserve_dtypes:
                continue

            try:
                # Check if values can fit in float32
                min_val, max_val = df[col].min(), df[col].max()
                if abs(min_val) < 3.4e38 and abs(max_val) < 3.4e38:
                    df[col] = df[col].astype("float32")
                    self.optimization_stats["optimizations_applied"].append(
                        f"float32_{col}"
                    )
            except Exception as e:
                print(f"Warning: Could not convert {col} to float32: {e}")

        # Int64 -> Int32/Int16/Int8
        int64_cols = df.select_dtypes(include=["int64"]).columns
        for col in int64_cols:
            if col in preserve_dtypes:
                continue

            try:
                min_val, max_val = df[col].min(), df[col].max()

                # Try to find the smallest integer type
                if min_val >= -128 and max_val <= 127:
                    df[col] = df[col].astype("int8")
                    self.optimization_stats["optimizations_applied"].append(
                        f"int8_{col}"
                    )
                elif min_val >= -32768 and max_val <= 32767:
                    df[col] = df[col].astype("int16")
                    self.optimization_stats["optimizations_applied"].append(
                        f"int16_{col}"
                    )
                elif min_val >= -2147483648 and max_val <= 2147483647:
                    df[col] = df[col].astype("int32")
                    self.optimization_stats["optimizations_applied"].append(
                        f"int32_{col}"
                    )
            except Exception as e:
                print(f"Warning: Could not optimize {col}: {e}")

        return df

    def _optimize_datetime_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Optimize datetime columns."""
        # Convert object datetime columns to datetime if possible
        object_cols = df.select_dtypes(include=["object"]).columns

        for col in object_cols:
            try:
                # Try to convert to datetime
                if df[col].astype(str).str.match(r"\d{4}-\d{2}-\d{2}").all():
                    df[col] = pd.to_datetime(df[col])
                    self.optimization_stats["optimizations_applied"].append(
                        f"datetime_{col}"
                    )
            except:
                pass  # Skip if conversion fails

        return df

    def get_memory_usage(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Get detailed memory usage information."""
        memory_usage = df.memory_usage(deep=True)
        total_memory = memory_usage.sum()

        return {
            "total_mb": total_memory / 1024 / 1024,
            "by_column_mb": (memory_usage / 1024 / 1024).to_dict(),
            "system_memory": {
                "total": psutil.virtual_memory().total / 1024 / 1024,
                "available": psutil.virtual_memory().available / 1024 / 1024,
                "used_percent": psutil.virtual_memory().percent,
            },
        }

    def save_optimized_dataframe(
        self, df: pd.DataFrame, output_path: Path, compression: str = "snappy"
    ) -> None:
        """Save optimized DataFrame with appropriate compression."""
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Choose optimal compression based on size
        memory_mb = df.memory_usage(deep=True).sum() / 1024 / 1024

        if memory_mb > 1000:  # Large dataset
            compression = "lz4" if compression == "snappy" else compression
        elif memory_mb > 100:  # Medium dataset
            compression = "snappy"
        else:  # Small dataset
            compression = None

        df.to_parquet(output_path, compression=compression, index=False)
        print(
            f"Optimized DataFrame saved to: {output_path} (compression: {compression})"
        )


def optimize_memory_pipeline(
    input_path: Path, output_path: Path, chunk_size: int = 100000
) -> Dict[str, Any]:
    """
    Optimize memory usage of a large parquet file using chunked processing.

    Args:
        input_path: Path to input parquet file
        output_path: Path to output optimized file
        chunk_size: Size of chunks to process

    Returns:
        Optimization statistics
    """
    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    optimizer = MemoryOptimizer()
    total_stats = {
        "chunks_processed": 0,
        "total_memory_saved_mb": 0,
        "total_memory_saved_pct": 0,
        "chunks": [],
    }

    try:
        # For large files, process in chunks
        if input_path.stat().st_size > 500 * 1024 * 1024:  # > 500MB
            print(f"Large file detected, processing in chunks of {chunk_size}")

            # Read entire file first to get structure
            df_full = pd.read_parquet(input_path)
            n_chunks = len(df_full) // chunk_size + 1

            optimized_chunks = []

            for i in range(n_chunks):
                start_idx = i * chunk_size
                end_idx = min((i + 1) * chunk_size, len(df_full))

                chunk = df_full.iloc[start_idx:end_idx].copy()
                chunk_optimized, chunk_stats = optimizer.optimize_dataframe(chunk)

                optimized_chunks.append(chunk_optimized)
                total_stats["chunks"].append(chunk_stats)
                total_stats["chunks_processed"] += 1

                print(
                    f"Processed chunk {i + 1}/{n_chunks}: "
                    f"{chunk_stats['memory_saved_mb']:.1f} MB saved"
                )

            # Combine optimized chunks
            df_optimized = pd.concat(optimized_chunks, ignore_index=True)

        else:
            # Process entire file
            df_full = pd.read_parquet(input_path)
            df_optimized, chunk_stats = optimizer.optimize_dataframe(df_full)
            total_stats["chunks"].append(chunk_stats)
            total_stats["chunks_processed"] = 1

        # Calculate total stats
        total_initial = sum(
            chunk["initial_memory_mb"] for chunk in total_stats["chunks"]
        )
        total_final = sum(chunk["final_memory_mb"] for chunk in total_stats["chunks"])
        total_saved = total_initial - total_final
        total_saved_pct = (
            (total_saved / total_initial * 100) if total_initial > 0 else 0
        )

        total_stats["total_memory_saved_mb"] = total_saved
        total_stats["total_memory_saved_pct"] = total_saved_pct

        # Save optimized file
        optimizer.save_optimized_dataframe(df_optimized, output_path)

        print("Pipeline memory optimization completed:")
        print(f"  Total memory saved: {total_saved:.1f} MB ({total_saved_pct:.1f}%)")
        print(f"  Chunks processed: {total_stats['chunks_processed']}")
        print(f"  Output saved to: {output_path}")

        return total_stats

    except Exception as e:
        print(f"Pipeline memory optimization failed: {e}")
        raise


# Convenience function for direct use
def optimize_memory_usage(df: pd.DataFrame) -> pd.DataFrame:
    """Convenience function to optimize DataFrame memory usage."""
    optimizer = MemoryOptimizer()
    df_optimized, _ = optimizer.optimize_dataframe(df)
    return df_optimized


if __name__ == "__main__":
    # Test the optimizer
    import numpy as np

    # Create test DataFrame
    np.random.seed(42)
    df = pd.DataFrame(
        {
            "int_col": np.random.randint(0, 1000, 10000),
            "float_col": np.random.random(10000),
            "category_col": np.random.choice(["A", "B", "C"], 10000),
            "string_col": ["test"] * 10000,
        }
    )

    optimizer = MemoryOptimizer()
    df_optimized, stats = optimizer.optimize_dataframe(df)

    print("Test optimization results:")
    print(f"Memory saved: {stats['memory_saved_mb']:.2f} MB")
    print(f"Optimizations applied: {stats['optimizations_applied']}")


if __name__ == "__main__":
    main()
