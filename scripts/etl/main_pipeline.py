"""
FMCG Data Pipeline - Direct to Neo4j

This pipeline loads FMCG sales data directly into Neo4j graph database,
bypassing traditional relational database staging.
"""

import os
import sys

import pandas as pd
from neo4j import GraphDatabase

# Import centralized configuration
sys.path.append(os.path.join(os.path.dirname(__file__), "..", "..", "src"))
from utils.config import get_neo4j_connection_params

# Main sample data file path
SAMPLE_DATA_PATH = "data/sample/sample_fmcg_sales_1percent_timebased.parquet"

NEO4J_URI, NEO4J_AUTH = get_neo4j_connection_params()


class Neo4jDataPipeline:
    def __init__(self):
        try:
            print("Connecting to Neo4j...")
            self.neo4j_driver = GraphDatabase.driver(NEO4J_URI, auth=NEO4J_AUTH)
            self.neo4j_driver.verify_connectivity()
            print("Neo4j connection successful!")
        except Exception as e:
            print(f"Neo4j connection error: {e}")
            sys.exit(1)

    def create_schema(self):
        """Create Neo4j schema constraints and indexes."""
        print("Creating Neo4j schema...")

        with self.neo4j_driver.session() as session:
            # Create constraints
            session.run(
                "CREATE CONSTRAINT store_id_unique IF NOT EXISTS FOR (s:Store) REQUIRE s.id IS UNIQUE"
            )
            session.run(
                "CREATE CONSTRAINT product_sku_unique IF NOT EXISTS FOR (p:Product) REQUIRE p.sku IS UNIQUE"
            )

            # Create indexes
            session.run(
                "CREATE INDEX store_name_idx IF NOT EXISTS FOR (s:Store) ON (s.name)"
            )
            session.run(
                "CREATE INDEX product_name_idx IF NOT EXISTS FOR (p:Product) ON (p.name)"
            )

        print("Schema created successfully!")

    def load_raw_data(self, file_path, sample_percentage=1.0):
        """
        Load FMCG data directly into Neo4j graph.
        Creates Store and Product nodes, and SALES relationships.

        Args:
            file_path: Path to data file
            sample_percentage: Percentage of data to load (0.01 = 1%, 1.0 = 100%)
        """
        print(f"Starting to process file: {file_path}")
        print(f"Sample percentage: {sample_percentage}%")

        # 1. Read data
        try:
            if file_path.endswith(".parquet"):
                print("Detected Parquet file...")
                df = pd.read_parquet(file_path)
            else:
                print("Detected CSV file...")
                df = pd.read_csv(file_path)
        except Exception as e:
            print(f"File reading error: {e}")
            return False

        original_rows = len(df)
        print(f"Original data has {original_rows:,} rows, {len(df.columns)} columns")

        # 2. Sample data if needed
        if sample_percentage < 100.0:
            sample_size = int(original_rows * sample_percentage / 100.0)
            if sample_size < 1:
                sample_size = 1

            print(
                f"Sampling {sample_percentage}%: selecting {sample_size:,} rows out of {original_rows:,}"
            )
            df = df.sample(n=sample_size, random_state=42).reset_index(drop=True)
            print(f"Sampled data has {len(df):,} rows")
        else:
            print("Loading 100% of data (no sampling)")

        # 2. Clear existing data
        print("Clearing existing data...")
        with self.neo4j_driver.session() as session:
            session.run("MATCH (n) DETACH DELETE n")

        # 3. Create schema
        self.create_schema()

        # 4. Process and load data in batches
        batch_size = 5000
        total_processed = 0

        print(f"Loading data in batches of {batch_size}...")

        for i in range(0, len(df), batch_size):
            batch = df.iloc[i : i + batch_size]
            self._load_batch(batch)
            total_processed += len(batch)
            progress = (total_processed / len(df)) * 100
            print(f"Progress: {total_processed:,}/{len(df):,} rows ({progress:.1f}%)")

        print("SUCCESS! Data loaded into Neo4j graph.")
        return True

    def _load_batch(self, batch_df):
        """Load a batch of data into Neo4j."""
        with self.neo4j_driver.session() as session:
            for _, row in batch_df.iterrows():
                # Check data structure - handle both formats
                if "store_id" in batch_df.columns and "sku_id" in batch_df.columns:
                    # Original format (CSV)
                    store_id = row["store_id"]
                    store_name = f"Store {store_id.replace('STORE', '')}"
                    product_id = row["sku_id"]
                    product_name = f"Product {product_id.replace('SKU', '')}"
                    units_sold = int(row["units_sold"])
                    gross_sales = float(row["gross_sales"])
                    net_sales = float(row["net_sales"])
                elif "city" in batch_df.columns and "product" in batch_df.columns:
                    # Parquet format (full dataset)
                    store_id = row["city"]  # Use city as store
                    store_name = f"Store {store_id}"
                    product_id = f"{row['category']}_{row['product']}"  # Combine category + product
                    product_name = f"{row['category']} - {row['product']}"
                    units_sold = int(row["quantity"])
                    gross_sales = float(row["total_sales"])
                    net_sales = float(
                        row["total_sales"]
                    )  # No separate net_sales in this format
                else:
                    print(f"Unknown data format. Columns: {list(batch_df.columns)}")
                    continue

                # Create Store node
                session.run(
                    """
                MERGE (s:Store {id: $store_id})
                ON CREATE SET s.name = $store_name,
                              s.created_at = datetime()
                """,
                    store_id=store_id,
                    store_name=store_name,
                )

                # Create Product node
                session.run(
                    """
                MERGE (p:Product {id: $product_id})
                ON CREATE SET p.name = $product_name,
                              p.created_at = datetime()
                """,
                    product_id=product_id,
                    product_name=product_name,
                )

                # Create SALES relationship
                # Handle date format - extract date part only
                date_str = (
                    str(row["date"]).split(" ")[0]
                    if " " in str(row["date"])
                    else str(row["date"])
                )

                session.run(
                    """
                MATCH (s:Store {id: $store_id})
                MATCH (p:Product {id: $product_id})
                CREATE (s)-[:SOLD {
                    date: date($date),
                    units_sold: $units_sold,
                    gross_sales: $gross_sales,
                    net_sales: $net_sales
                }]->(p)
                """,
                    store_id=store_id,
                    product_id=product_id,
                    date=date_str,
                    units_sold=units_sold,
                    gross_sales=gross_sales,
                    net_sales=net_sales,
                )

    def close(self):
        """Close database connections."""
        if self.neo4j_driver:
            self.neo4j_driver.close()
            print("Neo4j connection closed.")


if __name__ == "__main__":
    print("FMCG Data Pipeline - Direct to Neo4j")
    print("=" * 50)

    pipeline = Neo4jDataPipeline()

    try:
        # Use the main sample data file
        data_file = SAMPLE_DATA_PATH

        if not os.path.exists(data_file):
            print(f"❌ Main sample file not found: {data_file}")
            print("💡 Please run the sampling script first:")
            print("   python scripts/gen_sample_data/create_time_based_sample.py")
            success = False
        else:
            print(f"✅ Using main sample file: {data_file}")

        # Load the complete main sample dataset (already 1% time-based sample)
        success = pipeline.load_raw_data(data_file, sample_percentage=100.0)

        if success:
            print("\n" + "=" * 50)
            print("PIPELINE COMPLETED SUCCESSFULLY!")
            print("Neo4j Browser: http://localhost:7474")
            print("Username: neo4j, Password: password123")
            print("=" * 50)

    except Exception as e:
        print(f"Pipeline error: {e}")
    finally:
        pipeline.close()
