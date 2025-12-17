import pandas as pd
import random
from faker import Faker
from datetime import datetime, timedelta

fake = Faker()

def generate_data(num_products=50, num_transactions=500):
    print(f"🎲 Đang tạo dữ liệu giả lập...")
    
    # 1. Tạo danh sách 50 sản phẩm
    products = []
    categories = ["Bakery", "Beverage", "Snack", "Dairy", "Vegetable"]
    for i in range(num_products):
        products.append({
            "SKU": f"SKU_{i+1:03d}",
            "Product_Name": f"{fake.word().capitalize()} {fake.word()}", 
            "Category": random.choice(categories),
            "Price": round(random.uniform(20.0, 100.0), 2)
        })
    
    # 2. Tạo 500 giao dịch bán hàng ngẫu nhiên
    transactions = []
    start_date = datetime(2024, 1, 1)
    
    for _ in range(num_transactions):
        prod = random.choice(products)
        date = start_date + timedelta(days=random.randint(0, 60))
        qty = random.randint(1, 20)
        
        transactions.append({
            "Date": date.strftime("%Y-%m-%d"),
            "SKU": prod["SKU"],
            "Product_Name": prod["Product_Name"],
            "Category": prod["Category"],
            "Price": prod["Price"],
            "Quantity": qty
        })
        
    # Lưu ra file CSV
    df = pd.DataFrame(transactions)
    df.to_csv("dummy_sales.csv", index=False)
    print(f"✅ Đã tạo xong file 'dummy_sales.csv' với {len(df)} dòng!")

if __name__ == "__main__":
    generate_data()