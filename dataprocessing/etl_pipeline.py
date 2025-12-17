import pandas as pd
from sqlalchemy import create_engine
from neo4j import GraphDatabase
import sys
import os

# --- 1. CẤU HÌNH KẾT NỐI (Hardcoded) ---
# PostgreSQL Local
PG_CONN = "postgresql://postgres:Ducanh0405@localhost:5435/datastorm"

# Neo4j Aura Cloud
NEO4J_URI = "neo4j+s://26f6e60b.databases.neo4j.io"
NEO4J_AUTH = ("neo4j", "c_gEu-rCwohPwT71r_FnsYhA3QKQFa25Ab8o_LvrJTQ")

class DataPipeline:
    def __init__(self):
        try:
            print("🔌 Dang ket noi Database...")
            # Kết nối PostgreSQL
            self.pg_engine = create_engine(PG_CONN)
            
            # Kết nối Neo4j (Chỉ kiểm tra kết nối, chưa load dữ liệu)
            self.neo4j_driver = GraphDatabase.driver(NEO4J_URI, auth=NEO4J_AUTH)
            self.neo4j_driver.verify_connectivity()
            
            print("✅ Ket noi thanh cong ca PostgreSQL va Neo4j!")
        except Exception as e:
            print(f"❌ Loi ket noi: {e}")
            sys.exit(1)
        
    def load_raw_data(self, file_path):
        """
        Chiến lược ELT: Load thẳng dữ liệu thô vào bảng 'raw_sales'.
        """
        print(f"🚀 Bat dau xu ly file: {file_path}")
        
        # 2. Đọc dữ liệu (Tự động nhận diện Parquet hoặc CSV)
        try:
            if file_path.endswith('.parquet'):
                print("📖 Phat hien file Parquet (Retail/Food Data)...")
                # Yêu cầu cài thư viện: pip install pyarrow fastparquet
                df = pd.read_parquet(file_path)
            else:
                print("📖 Phat hien file CSV...")
                df = pd.read_csv(file_path)
        except Exception as e:
            print(f"❌ Loi doc file: {e}")
            return

        print(f"📊 Du lieu co {len(df)} dong. Dang day vao DB...")

        # 3. Đẩy vào PostgreSQL (Bảng raw_sales)
        # if_exists='replace': Xóa bảng cũ và tạo lại mới (cho dữ liệu Raw)
        try:
            df.to_sql('raw_sales', self.pg_engine, if_exists='replace', index=False, chunksize=10000)
            print("✅ THANH CONG! Du lieu da vao bang 'raw_sales'.")
            print("👉 Code Python ket thuc. Hay dung dbt de tach bang.")
        except Exception as e:
            print(f"❌ Loi khi day vao DB: {e}")

    def close(self):
        self.neo4j_driver.close()

if __name__ == "__main__":
    pipeline = DataPipeline()
    try:
        # Đường dẫn tuyệt đối tới file parquet cần load
        parquet_path = r"D:\datastorm\dataprocessing\data\raw\data\fmcg_sales_3years_1M_rows.parquet"
        if os.path.exists(parquet_path):
            pipeline.load_raw_data(parquet_path)
        else:
            print(f"⚠️ Khong tim thay file du lieu: {parquet_path}")
    finally:
        pipeline.close()
    