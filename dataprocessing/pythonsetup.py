import os
import logging
from pathlib import Path

# Cấu hình log để nhìn cho chuyên nghiệp
logging.basicConfig(level=logging.INFO, format='[%(levelname)s] %(message)s')
logger = logging.getLogger(__name__)

def create_structure():
    """Tự động tạo cấu trúc dự án chuẩn Retail Data Science"""
    
    base_path = Path.cwd()
    logger.info(f"🚀 Bắt đầu khởi tạo dự án tại: {base_path}")

    # 1. Định nghĩa cấu trúc thư mục (T.S.L.T.C)
    directories = [
        "configs",
        "data/0_raw",         # Dữ liệu thô
        "data/1_parquet",     # Tối ưu (Parquet)
        "data/2_cleaned",     # Sạch (No outliers)
        "data/3_grid",        # Lấp (Sparsity handling)
        "data/4_features",    # Tạo (Rolling/Lag)
        "models",             # Lưu model đã train
        "notebooks",          # Nháp
        "src/1_ingest_optimize",
        "src/2_clean_retail",
        "src/3_handle_sparsity",
        "src/4_feature_eng",
        "src/5_validation",
        "src/utils",
        "tests"
    ]

    for dir_path in directories:
        full_path = base_path / dir_path
        full_path.mkdir(parents=True, exist_ok=True)
        # Tạo file __init__.py để Python hiểu là package (chỉ cho folder src)
        if "src" in dir_path:
            (full_path / "__init__.py").touch()
            
    logger.info("✅ Đã tạo xong cây thư mục.")

    # 2. Tạo các file cấu hình và quy tắc quan trọng
    files_to_create = {
        
        # .gitignore: Quan trọng nhất để không push rác lên Git
        ".gitignore": """
# Data
data/
*.parquet
*.csv
*.feather

# Python
__pycache__/
*.pyc
.ipynb_checkpoints/
.env
logs/
""",

        # requirements.txt: Các thư viện chuẩn cho dự án này
        "requirements.txt": """
polars>=0.20.0
pandera
hydra-core
loguru
plotly
scikit-learn
lightgbm
pyarrow
""",

        # Config mẫu cho Hydra
        "configs/data_config.yaml": """
raw_path: "data/0_raw/transactions.csv"
processed_path: "data/1_parquet/transactions.parquet"
schema:
  store_id: "Categorical"
  item_id: "Categorical"
  sales: "Int16"
  price: "Float32"
""",

        "configs/feature_config.yaml": """
rolling_windows: [7, 14, 28]
lags: [1, 7]
use_lunar_calendar: true
""",

        # .cursorrules: Bộ não cho AI (Đã tối ưu hóa cho bạn)
        ".cursorrules": """
# SmartGrocy Project Rules

## Role
Act as a Senior Data Engineer & MLOps Specialist focusing on Retail AI.

## Tech Stack
- Data: Polars (Strictly prefer over Pandas), PyArrow.
- Config: Hydra (Omegaconf).
- Validation: Pandera.

## Coding Standards
1. **Polars First:** Always use `pl.scan_parquet()` (Lazy API) for large datasets.
2. **Type Safety:** Enforce `pl.Int16/32` and `pl.Float32` immediately upon loading.
3. **Retail Logic:** - Distinguish between `0` (Zero Demand) and `null` (Stock-out).
   - Validation split must be Time-based (No random shuffle).
4. **Structure:** Follow the T.S.L.T.C flow (Ingest -> Clean -> Grid -> Feature -> Split).

## Directory Map
- `src/1_ingest_optimize`: Convert CSV to Parquet, Downcast types.
- `src/2_clean_retail`: Handle negative sales (returns), outliers.
- `src/3_handle_sparsity`: Create Store-Item-Date Grid.
- `src/4_feature_eng`: Rolling windows, Lag features, Lunar Date.
- `src/5_validation`: TimeSeriesSplit logic.
"""
    }

    for filename, content in files_to_create.items():
        file_path = base_path / filename
        if not file_path.exists():
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(content.strip())
            logger.info(f"📝 Đã tạo file: {filename}")
        else:
            logger.warning(f"⚠️ File đã tồn tại: {filename} (Bỏ qua)")

    # 3. Tạo file main.py mẫu
    main_content = """
import hydra
from omegaconf import DictConfig
from loguru import logger

@hydra.main(version_base=None, config_path="configs", config_name="data_config")
def main(cfg: DictConfig):
    logger.info("🚀 SmartGrocy Pipeline Started")
    logger.info(f"Loading data from: {cfg.raw_path}")
    
    # Example flow:
    # 1. Ingest
    # 2. Clean
    # 3. Grid
    # ...
    
    logger.success("Pipeline finished successfully!")

if __name__ == "__main__":
    main()
"""
    main_path = base_path / "main.py"
    if not main_path.exists():
        with open(main_path, "w", encoding="utf-8") as f:
            f.write(main_content.strip())
        logger.info("📝 Đã tạo file: main.py")

    logger.info("-" * 50)
    logger.info("🎉 THIẾT LẬP HOÀN TẤT! DỰ ÁN SẴN SÀNG.")
    logger.info("👉 Bước tiếp theo: Chạy 'pip install -r requirements.txt'")

if __name__ == "__main__":
    create_structure()