#!/usr/bin/env python3
"""
Kiểm tra dữ liệu Neo4j đã hoàn thiện chưa.
"""
import pandas as pd
from pathlib import Path
import json

print("="*80)
print("KIỂM TRA DỮ LIỆU NEO4J")
print("="*80)

neo4j_data_dir = Path("data/4_analytics/neo4j_core")

if not neo4j_data_dir.exists():
    print(f"\nERROR: Thư mục không tồn tại: {neo4j_data_dir}")
    exit(1)

print(f"\nThư mục: {neo4j_data_dir}")

# Kiểm tra các file graph data
graph_files = {
    "cross_sell_recommendations.csv": "Cross-sell recommendations",
    "store_similarity_clusters.csv": "Store similarity clusters",
    "inventory_transfer_opportunities.csv": "Inventory transfer opportunities",
    "location_inventory_summary.csv": "Location inventory summary"
}

print("\n" + "="*80)
print("GRAPH DATA FILES")
print("="*80)

all_files_exist = True
for filename, description in graph_files.items():
    file_path = neo4j_data_dir / filename
    if file_path.exists():
        try:
            df = pd.read_csv(file_path)
            file_size = file_path.stat().st_size / 1024  # KB
            print(f"\n{description} ({filename}):")
            print(f"  Rows: {len(df):,}")
            print(f"  Columns: {len(df.columns)}")
            print(f"  File size: {file_size:.2f} KB")
            print(f"  Columns: {list(df.columns)[:5]}{'...' if len(df.columns) > 5 else ''}")
            
            # Kiểm tra dữ liệu có hợp lệ không
            if len(df) == 0:
                print(f"  WARNING: File rỗng!")
            elif len(df) < 10:
                print(f"  WARNING: File có ít dữ liệu ({len(df)} rows)")
            else:
                print(f"  Status: OK")
                
            # Hiển thị sample data
            if len(df) > 0:
                print(f"  Sample data (first row):")
                for col in df.columns[:3]:
                    print(f"    {col}: {df[col].iloc[0]}")
        except Exception as e:
            print(f"\n{description} ({filename}):")
            print(f"  ERROR: Không thể đọc file - {e}")
            all_files_exist = False
    else:
        print(f"\n{description} ({filename}):")
        print(f"  ERROR: File không tồn tại!")
        all_files_exist = False

# Kiểm tra Neo4j connection và data loading
print("\n" + "="*80)
print("NEO4J CONNECTION & DATA LOADING")
print("="*80)

try:
    from neo4j import GraphDatabase
    
    # Thử kết nối Neo4j
    uri = "bolt://localhost:7687"
    username = "neo4j"
    password = "datastorm2025"
    
    try:
        driver = GraphDatabase.driver(uri, auth=(username, password))
        driver.verify_connectivity()
        print("\nNeo4j Connection: OK")
        
        # Kiểm tra dữ liệu trong Neo4j
        with driver.session() as session:
            # Đếm nodes
            result = session.run("MATCH (n) RETURN count(n) as count")
            node_count = result.single()['count']
            print(f"  Total nodes: {node_count:,}")
            
            # Đếm relationships
            result = session.run("MATCH ()-[r]->() RETURN count(r) as count")
            rel_count = result.single()['count']
            print(f"  Total relationships: {rel_count:,}")
            
            # Đếm stores
            result = session.run("MATCH (s:Store) RETURN count(s) as count")
            store_count = result.single()['count']
            print(f"  Stores: {store_count:,}")
            
            # Đếm products
            result = session.run("MATCH (p:Product) RETURN count(p) as count")
            product_count = result.single()['count']
            print(f"  Products: {product_count:,}")
            
            # Đếm transactions
            result = session.run("MATCH ()-[r:SOLD_AT|SOLD]->() RETURN count(r) as count")
            transaction_count = result.single()['count']
            print(f"  Transactions: {transaction_count:,}")
            
            if node_count == 0:
                print("\n  WARNING: Neo4j database rỗng - cần load dữ liệu!")
            elif node_count < 100:
                print(f"\n  WARNING: Neo4j có ít dữ liệu ({node_count} nodes) - có thể là sample data")
            else:
                print(f"\n  Status: OK - Neo4j có dữ liệu")
        
        driver.close()
        
    except Exception as e:
        print(f"\nNeo4j Connection: FAILED")
        print(f"  Error: {e}")
        print(f"  Note: Neo4j có thể chưa được start hoặc credentials sai")
        
except ImportError:
    print("\nNeo4j Connection: SKIPPED")
    print("  Note: neo4j package chưa được cài đặt")

# Kiểm tra pipeline execution summary
print("\n" + "="*80)
print("PIPELINE EXECUTION STATUS")
print("="*80)

summary_path = Path("data/3_features/pipeline_execution_summary.json")
if summary_path.exists():
    try:
        with open(summary_path, 'r') as f:
            summary = json.load(f)
        
        print(f"\nFeature Engineering Pipeline:")
        print(f"  Workstreams executed: {summary.get('successful_workstreams', 0)}/{summary.get('total_workstreams', 0)}")
        print(f"  Features created: {summary.get('features_created', 0)}")
        print(f"  Final shape: {summary.get('final_dataset_shape', 'N/A')}")
        
        # Kiểm tra WS7 (Graph Features)
        workstreams = summary.get('workstreams_executed', [])
        if isinstance(workstreams, list):
            ws7_executed = any('WS7' in str(ws) or 'Graph' in str(ws) for ws in workstreams)
        else:
            ws7_executed = False
            
        print(f"  WS7 (Graph Features) executed: {ws7_executed}")
        
    except Exception as e:
        print(f"\nERROR: Không thể đọc pipeline summary - {e}")
else:
    print("\nPipeline summary: Không tìm thấy file")

# Tổng kết
print("\n" + "="*80)
print("TỔNG KẾT")
print("="*80)

if all_files_exist:
    print("\nGraph Data Files: TẤT CẢ FILES ĐÃ TỒN TẠI")
else:
    print("\nGraph Data Files: MỘT SỐ FILES BỊ THIẾU")

print("\n" + "="*80)
