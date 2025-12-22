
from dataclasses import dataclass
from pathlib import Path
import pandas as pd


@dataclass
class DataConfig:
    raw_path: str
    processed_path: str
    schema: dict | None = None


def optimize_data_types(df: pd.DataFrame) -> pd.DataFrame:
    """Downcast common retail columns to reduce memory footprint."""
    dtype_mapping = {
        "units_sold": "int16",
        "stock_on_hand": "int16",
        "lead_time_days": "int16",
        "year": "int16",
        "month": "int8",
        "day": "int8",
        "weekofyear": "int8",
        "weekday": "int8",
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
        "is_weekend": "bool",
        "is_holiday": "bool",
        "promo_flag": "bool",
        "stock_out_flag": "bool",
    }

    for col, dtype in dtype_mapping.items():
        if col in df.columns:
            try:
                df[col] = df[col].astype(dtype)
                print(f"[OK] Converted {col} to {dtype}")
            except Exception as exc:  # pragma: no cover - logging path
                print(f"[ERROR] Failed to convert {col} to {dtype}: {exc}")
    return df


def convert_csv_to_parquet(csv_path: Path, parquet_path: Path) -> None:
    """Ingest CSV, optimize dtypes, and write to Parquet."""
    parquet_path.parent.mkdir(parents=True, exist_ok=True)

    print(f"Input CSV: {csv_path}")
    print(f"Output Parquet: {parquet_path}")

    print("Reading CSV file...")
    df = pd.read_csv(csv_path)
    print(f"Data shape: {df.shape}")
    print(f"Columns: {list(df.columns)}")
    print(f"Memory usage before optimization: {df.memory_usage(deep=True).sum() / 1024 / 1024:.2f} MB")

    print("Optimizing data types...")
    df_original_memory = df.memory_usage(deep=True).sum()
    df = optimize_data_types(df)
    df_optimized_memory = df.memory_usage(deep=True).sum()
    memory_savings = (df_original_memory - df_optimized_memory) / 1024 / 1024
    memory_savings_pct = (memory_savings / (df_original_memory / 1024 / 1024)) * 100

    print(f"Memory usage after optimization: {df_optimized_memory / 1024 / 1024:.2f} MB")
    print(f"Memory savings: {memory_savings:.2f} MB ({memory_savings_pct:.1f}%)")

    print("Converting to Parquet format...")
    df.to_parquet(parquet_path, index=False, engine="pyarrow")
    print(f"Successfully saved Parquet file to: {parquet_path}")

    # Quick verification
    df_parquet = pd.read_parquet(parquet_path)
    if df.equals(df_parquet):
        print("[OK] Data integrity verified: Original and Parquet data match perfectly")
    else:
        print("[WARNING] Data mismatch detected between original and Parquet")


def default_paths() -> tuple[Path, Path]:
    base_dir = Path(__file__).resolve().parents[2]
    csv_path = base_dir / "data" / "0_raw" / "transactions.csv"
    parquet_path = base_dir / "data" / "1_parquet" / "transactions.parquet"
    return csv_path, parquet_path


if __name__ == "__main__":
    csv_path, parquet_path = default_paths()
    if not csv_path.exists():
        print(f"WARNING: CSV input not found: {csv_path}")
        raise SystemExit(1)
    convert_csv_to_parquet(csv_path, parquet_path)


