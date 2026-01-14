#!/usr/bin/env python3
"""
Load Time-Based FMCG Sample Data into Neo4j

This script loads the 1% time-based sample data into Neo4j graph database,
creating Store and Product nodes with SALES relationships.
"""

import os
import sys
from pathlib import Path

import polars as pl
from neo4j import GraphDatabase

# Import centralized configuration
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / "src"))
try:
    from config import load_development_config

    config = load_development_config()
    NEO4J_URI = f"bolt://{config.database.neo4j_host}:{config.database.neo4j_port}"
    NEO4J_AUTH = (config.database.neo4j_user, config.database.neo4j_password)
    print(f"✅ Using config system: {NEO4J_URI}")
except Exception as e:
    print(f"⚠️  Config system failed ({e}), using fallback")
    # Fallback with hardcoded values for development
    NEO4J_URI = "bolt://localhost:7687"
    NEO4J_AUTH = ("neo4j", "password123")
    print(f"✅ Using fallback: {NEO4J_URI}")


class FMCGSampleNeo4jLoader:
    def __init__(self):
        try:
            print("🔌 Connecting to Neo4j...")
            self.neo4j_driver = GraphDatabase.driver(NEO4J_URI, auth=NEO4J_AUTH)
            self.neo4j_driver.verify_connectivity()
            print("✅ Neo4j connection successful!")
        except Exception as e:
            print(f"❌ Neo4j connection error: {e}")
            print("💡 Make sure Neo4j container is running: docker-compose up neo4j")
            sys.exit(1)

    def create_schema(self):
        """Create Neo4j schema constraints and indexes."""
        print("🏗️ Creating Neo4j schema...")

        with self.neo4j_driver.session() as session:
            # Create constraints
            session.run(
                "CREATE CONSTRAINT store_id_unique IF NOT EXISTS FOR (s:Store) REQUIRE s.id IS UNIQUE"
            )
            session.run(
                "CREATE CONSTRAINT product_sku_unique IF NOT EXISTS FOR (p:Product) REQUIRE p.sku IS UNIQUE"
            )
            session.run(
                "CREATE CONSTRAINT supplier_id_unique IF NOT EXISTS FOR (sup:Supplier) REQUIRE sup.id IS UNIQUE"
            )

            # Create indexes
            session.run(
                "CREATE INDEX store_country_idx IF NOT EXISTS FOR (s:Store) ON (s.country)"
            )
            session.run(
                "CREATE INDEX store_city_idx IF NOT EXISTS FOR (s:Store) ON (s.city)"
            )
            session.run(
                "CREATE INDEX product_category_idx IF NOT EXISTS FOR (p:Product) ON (p.category)"
            )
            session.run(
                "CREATE INDEX product_brand_idx IF NOT EXISTS FOR (p:Product) ON (p.brand)"
            )

        print("✅ Schema created successfully!")

    def load_sample_data(self, parquet_path: str):
        """
        Load FMCG sample data from parquet file into Neo4j.

        Args:
            parquet_path: Path to the sample parquet file
        """
        print(f"📂 Loading data from: {parquet_path}")

        # Load data with Polars for efficiency
        try:
            df = pl.read_parquet(parquet_path).to_pandas()
            print(f"📊 Loaded {len(df):,} rows, {len(df.columns)} columns")
        except Exception as e:
            print(f"❌ Error loading parquet file: {e}")
            return False

        # Take a sample for development
        original_size = len(df)
        if len(df) > 10000:
            # Sample 10K rows for development
            df = df.sample(n=10000, random_state=42).reset_index(drop=True)
            print(
                f"📊 Sampled down to {len(df):,} rows for development (from {original_size:,})"
            )

        # Show data info
        print(f"📅 Date range: {df['date'].min()} to {df['date'].max()}")
        print(f"🏪 Unique stores: {df['store_id'].nunique()}")
        print(f"📦 Unique products: {df['sku_id'].nunique()}")
        print(f"🏭 Unique suppliers: {df['supplier_id'].nunique()}")

        # Clear existing data
        print("🧹 Clearing existing data...")
        with self.neo4j_driver.session() as session:
            session.run("MATCH (n) DETACH DELETE n")

        # Create schema
        self.create_schema()

        # Load data in batches
        batch_size = 1000
        total_processed = 0

        print(f"📤 Loading data in batches of {batch_size}...")

        for i in range(0, len(df), batch_size):
            batch = df.iloc[i : i + batch_size]
            self._load_batch(batch)
            total_processed += len(batch)
            progress = (total_processed / len(df)) * 100
            print(
                f"📊 Progress: {total_processed:,}/{len(df):,} rows ({progress:.1f}%)"
            )

        print("✅ Data loading completed!")
        return True

    def _load_batch(self, batch_df):
        """Load a batch of FMCG data into Neo4j."""
        with self.neo4j_driver.session() as session:
            for _, row in batch_df.iterrows():
                try:
                    # Extract data
                    store_data = {
                        "id": row["store_id"],
                        "country": row["country"],
                        "city": row["city"],
                        "channel": row["channel"],
                        "latitude": float(row["latitude"]),
                        "longitude": float(row["longitude"]),
                    }

                    product_data = {
                        "sku": row["sku_id"],
                        "name": row["sku_name"],
                        "category": row["category"],
                        "subcategory": row["subcategory"],
                        "brand": row["brand"],
                    }

                    supplier_data = {
                        "id": row["supplier_id"],
                        "lead_time_days": int(row["lead_time_days"]),
                    }

                    sales_data = {
                        "date": str(row["date"]).split(" ")[
                            0
                        ],  # Handle datetime format
                        "year": int(row["year"]),
                        "month": int(row["month"]),
                        "day": int(row["day"]),
                        "weekday": int(row["weekday"]),
                        "is_weekend": bool(row["is_weekend"]),
                        "is_holiday": bool(row["is_holiday"]),
                        "temperature": float(row["temperature"]),
                        "rain_mm": float(row["rain_mm"]),
                        "units_sold": int(row["units_sold"]),
                        "list_price": float(row["list_price"]),
                        "discount_pct": float(row["discount_pct"]),
                        "promo_flag": bool(row["promo_flag"]),
                        "gross_sales": float(row["gross_sales"]),
                        "net_sales": float(row["net_sales"]),
                        "stock_on_hand": int(row["stock_on_hand"]),
                        "stock_out_flag": bool(row["stock_out_flag"]),
                        "purchase_cost": float(row["purchase_cost"]),
                        "margin_pct": float(row["margin_pct"]),
                    }

                    # Create Store node
                    session.run(
                        """
                    MERGE (s:Store {id: $id})
                    ON CREATE SET s.country = $country,
                                  s.city = $city,
                                  s.channel = $channel,
                                  s.latitude = $latitude,
                                  s.longitude = $longitude,
                                  s.created_at = datetime()
                    """,
                        **store_data,
                    )

                    # Create Product node
                    session.run(
                        """
                    MERGE (p:Product {sku: $sku})
                    ON CREATE SET p.name = $name,
                                  p.category = $category,
                                  p.subcategory = $subcategory,
                                  p.brand = $brand,
                                  p.created_at = datetime()
                    """,
                        **product_data,
                    )

                    # Create Supplier node
                    session.run(
                        """
                    MERGE (sup:Supplier {id: $id})
                    ON CREATE SET sup.lead_time_days = $lead_time_days,
                                  sup.created_at = datetime()
                    """,
                        **supplier_data,
                    )

                    # Create SALES relationship with rich properties
                    session.run(
                        """
                    MATCH (s:Store {id: $store_id_param})
                    MATCH (p:Product {sku: $product_sku_param})
                    CREATE (s)-[:SOLD {
                        date: $date_param,
                        year: $year_param,
                        month: $month_param,
                        day: $day_param,
                        weekday: $weekday_param,
                        is_weekend: $is_weekend_param,
                        is_holiday: $is_holiday_param,
                        temperature: $temperature_param,
                        rain_mm: $rain_mm_param,
                        units_sold: $units_sold_param,
                        list_price: $list_price_param,
                        discount_pct: $discount_pct_param,
                        promo_flag: $promo_flag_param,
                        gross_sales: $gross_sales_param,
                        net_sales: $net_sales_param,
                        stock_on_hand: $stock_on_hand_param,
                        stock_out_flag: $stock_out_flag_param,
                        purchase_cost: $purchase_cost_param,
                        margin_pct: $margin_pct_param
                    }]->(p)
                    """,
                        store_id_param=str(store_data["id"]),
                        product_sku_param=str(product_data["sku"]),
                        date_param=str(sales_data["date"]),
                        year_param=int(sales_data["year"]),
                        month_param=int(sales_data["month"]),
                        day_param=int(sales_data["day"]),
                        weekday_param=int(sales_data["weekday"]),
                        is_weekend_param=bool(sales_data["is_weekend"]),
                        is_holiday_param=bool(sales_data["is_holiday"]),
                        temperature_param=float(sales_data["temperature"]),
                        rain_mm_param=float(sales_data["rain_mm"]),
                        units_sold_param=int(sales_data["units_sold"]),
                        list_price_param=float(sales_data["list_price"]),
                        discount_pct_param=float(sales_data["discount_pct"]),
                        promo_flag_param=bool(sales_data["promo_flag"]),
                        gross_sales_param=float(sales_data["gross_sales"]),
                        net_sales_param=float(sales_data["net_sales"]),
                        stock_on_hand_param=int(sales_data["stock_on_hand"]),
                        stock_out_flag_param=bool(sales_data["stock_out_flag"]),
                        purchase_cost_param=float(sales_data["purchase_cost"]),
                        margin_pct_param=float(sales_data["margin_pct"]),
                    )

                    # Create SUPPLIED_BY relationship
                    session.run(
                        """
                    MATCH (p:Product {sku: $product_sku})
                    MATCH (sup:Supplier {id: $supplier_id})
                    MERGE (p)-[:SUPPLIED_BY {
                        lead_time_days: $lead_time_days
                    }]->(sup)
                    """,
                        product_sku=product_data["sku"],
                        supplier_id=supplier_data["id"],
                        lead_time_days=supplier_data["lead_time_days"],
                    )

                except Exception as e:
                    print(f"⚠️ Error processing row: {e}")
                    print(f"   Store data: {store_data}")
                    print(f"   Product data: {product_data}")
                    print(f"   Sales data keys: {list(sales_data.keys())}")
                    continue

    def verify_loaded_data(self):
        """Verify that data was loaded correctly."""
        print("\n🔍 Verifying loaded data...")

        with self.neo4j_driver.session() as session:
            # Count nodes
            result = session.run("MATCH (n) RETURN count(n) as node_count")
            node_count = result.single()["node_count"]
            print(f"📊 Total nodes: {node_count:,}")

            # Count relationships
            result = session.run("MATCH ()-[r]->() RETURN count(r) as rel_count")
            rel_count = result.single()["rel_count"]
            print(f"🔗 Total relationships: {rel_count:,}")

            # Get node labels and counts
            result = session.run(
                'CALL db.labels() YIELD label CALL { WITH label MATCH (n:`"+label+"`) RETURN count(n) as count } RETURN label, count ORDER BY count DESC'
            )
            print("🏷️ Node types:")
            for record in result:
                print(f"  {record['label']}: {record['count']:,}")

            # Get relationship types and counts
            result = session.run(
                'CALL db.relationshipTypes() YIELD relationshipType CALL { WITH relationshipType MATCH ()-[r:`"+relationshipType+"`]->() RETURN count(r) as count } RETURN relationshipType, count ORDER BY count DESC'
            )
            print("🔗 Relationship types:")
            for record in result:
                print(f"  {record['relationshipType']}: {record['count']:,}")

            # Sample data verification
            print("\n📋 Sample verification:")
            result = session.run(
                "MATCH (s:Store)-[r:SOLD]->(p:Product) RETURN s.id, p.name, r.units_sold, r.net_sales LIMIT 5"
            )
            for record in result:
                print(
                    f"  Store {record['s.id']} sold {record['r.units_sold']} units of {record['p.name']} for ${record['r.net_sales']:.2f}"
                )

    def close(self):
        """Close database connections."""
        if self.neo4j_driver:
            self.neo4j_driver.close()
            print("🔌 Neo4j connection closed.")


def main():
    print("🚀 FMCG Sample Data Loader - Neo4j")
    print("=" * 50)

    # Check for command line argument first (when called from pipeline)
    if len(sys.argv) > 1:
        sample_path = sys.argv[1]
        print(f"📂 Using data path from arguments: {sample_path}")
    else:
        # Default: use cleaned data with sample for development
        sample_path = str(
            Path(__file__).resolve().parent.parent.parent
            / "data"
            / "2_cleaned"
            / "fmcg_sales_3years_1M_cleaned.parquet"
        )
        print(f"📂 Using default cleaned data: {sample_path}")

    # Check if file exists
    if not os.path.exists(sample_path):
        print(f"❌ Data file not found: {sample_path}")
        print("💡 Available data files:")
        print("   data/2_cleaned/fmcg_sales_3years_1M_cleaned.parquet")
        print("   data/3_features/final_selected_features.parquet")
        sys.exit(1)

    # Initialize loader
    loader = FMCGSampleNeo4jLoader()

    try:
        # Load data
        success = loader.load_sample_data(sample_path)

        if success:
            # Verify data
            loader.verify_loaded_data()

            print("\n" + "=" * 50)
            print("✅ SAMPLE DATA LOADED SUCCESSFULLY!")
            print("🔗 Neo4j Browser: http://localhost:7474")
            print("👤 Username: neo4j")
            print("🔑 Password: password123")
            print("\n📊 Try these sample queries:")
            print(
                "  MATCH (s:Store)-[r:SOLD]->(p:Product) RETURN s.city, p.category, sum(r.net_sales) as total_sales ORDER BY total_sales DESC LIMIT 10"
            )
            print(
                "  MATCH (p:Product) RETURN p.category, count(p) as products ORDER BY products DESC"
            )
            print(
                "  MATCH (s:Store) RETURN s.country, count(s) as stores ORDER BY stores DESC"
            )
            print("=" * 50)

    except Exception as e:
        print(f"❌ Pipeline error: {e}")
    finally:
        loader.close()


if __name__ == "__main__":
    main()
