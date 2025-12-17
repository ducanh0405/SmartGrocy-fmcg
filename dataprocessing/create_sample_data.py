import polars as pl
import numpy as np
from pathlib import Path

def create_sample_data():
    """
    Tạo sample data 1% từ bộ dữ liệu FMCG sales gốc
    """

    # Đường dẫn file
    input_file = "data/raw/data/fmcg_sales_3years_1M_rows.parquet"
    sample_dir = "data/sample"
    output_csv = f"{sample_dir}/sample_fmcg_sales_1percent.csv"
    output_parquet = f"{sample_dir}/sample_fmcg_sales_1percent.parquet"

    print("🔍 Đọc file dữ liệu gốc...")

    # Đọc file parquet với Polars
    print("   Đang tải dữ liệu...")
    df = pl.read_parquet(input_file)

    # Lấy tổng số rows
    total_rows = len(df)
    sample_size = int(total_rows * 0.01)  # 1% của dữ liệu

    print(f"📊 Tổng số rows: {total_rows:,}")
    print(f"🎯 Sample size (1%): {sample_size:,} rows")

    # Tạo sample ngẫu nhiên
    print("🔀 Tạo sample ngẫu nhiên...")

    # Sử dụng sample method trên DataFrame
    df_sample = df.sample(n=sample_size, seed=42)

    print(f"✅ Sample created: {len(df_sample):,} rows")

    # Hiển thị thông tin cơ bản về sample
    print("\n📋 Thông tin sample data:")
    print(f"   - Số cột: {len(df_sample.columns)}")
    print(f"   - Shape: {df_sample.shape}")

    # Hiển thị schema
    print("\n📝 Schema của dữ liệu:")
    for col, dtype in df_sample.schema.items():
        print(f"   - {col}: {dtype}")

    # Kiểm tra missing values
    print("\n🔍 Kiểm tra missing values:")
    missing_info = df_sample.null_count()
    has_missing = False
    for col in df_sample.columns:
        null_count = missing_info.select(col).item()
        if null_count > 0:
            has_missing = True
            pct = (null_count / len(df_sample)) * 100
            print(".1f")

    if not has_missing:
        print("   ✅ Không có missing values!")

    # Lưu sample data
    print("\n💾 Lưu sample data...")

    # Tạo thư mục nếu chưa có
    Path(sample_dir).mkdir(parents=True, exist_ok=True)

    # Lưu dưới dạng CSV (cho dễ đọc)
    df_sample.write_csv(output_csv)
    print(f"   ✅ Đã lưu CSV: {output_csv}")

    # Lưu dưới dạng Parquet (cho hiệu suất tốt hơn)
    df_sample.write_parquet(output_parquet)
    print(f"   ✅ Đã lưu Parquet: {output_parquet}")

    # Hiển thị sample của dữ liệu
    print("\n📊 Sample preview (5 rows đầu tiên):")
    print(df_sample.head(5).to_pandas())

    print("\n🎉 Hoàn thành! Sample data đã được tạo thành công.")
    print(f"   📁 Files created:")
    print(f"      - {output_csv}")
    print(f"      - {output_parquet}")

if __name__ == "__main__":
    create_sample_data()
