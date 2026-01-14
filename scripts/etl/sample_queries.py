#!/usr/bin/env python3
"""
Sample queries to verify FMCG sample data loaded in Neo4j
"""

import os
import sys

# Import centralized configuration
sys.path.append(os.path.join(os.path.dirname(__file__), "..", "..", "src"))
from neo4j import GraphDatabase
from utils.config import get_neo4j_connection_params

NEO4J_URI, NEO4J_AUTH = get_neo4j_connection_params()


def run_sample_queries():
    """Run sample queries on the loaded FMCG data."""
    driver = GraphDatabase.driver(NEO4J_URI, auth=NEO4J_AUTH)

    try:
        with driver.session() as session:
            print("=== FMCG SAMPLE DATA ANALYSIS ===")

            # Query 1: Top products by total sales
            result = session.run("""
            MATCH (s:Store)-[r:SOLD]->(p:Product)
            RETURN p.name as product, sum(r.net_sales) as total_sales, count(r) as transactions
            ORDER BY total_sales DESC
            LIMIT 5
            """)
            print("\n📦 Top 5 Products by Sales:")
            for record in result:
                product_name = (
                    str(record["product"])[:28] if record["product"] else "Unknown"
                )
                total_sales = (
                    float(record["total_sales"]) if record["total_sales"] else 0.0
                )
                transactions = (
                    int(record["transactions"]) if record["transactions"] else 0
                )
                print(f"  - {product_name:<30} Sales: ${total_sales:,.2f}  Trans: {transactions}")

            # Query 2: Store performance
            result = session.run("""
            MATCH (s:Store)-[r:SOLD]->(p:Product)
            RETURN s.city as city, s.country as country, count(distinct r) as transactions, sum(r.net_sales) as total_sales
            ORDER BY total_sales DESC
            LIMIT 5
            """)
            print("\n🏪 Top 5 Stores by Sales:")
            for record in result:
                city = str(record["city"]) if record["city"] else "Unknown"
                country = str(record["country"]) if record["country"] else "Unknown"
                city_country = f"{city}, {country}"
                city_country = (
                    city_country[:28] if len(city_country) > 28 else city_country
                )
                total_sales = (
                    float(record["total_sales"]) if record["total_sales"] else 0.0
                )
                transactions = (
                    int(record["transactions"]) if record["transactions"] else 0
                )
                print(f"  - {city_country:<30} Sales: ${total_sales:,.2f}  Trans: {transactions}")

            # Query 3: Category analysis
            result = session.run("""
            MATCH (s:Store)-[r:SOLD]->(p:Product)
            RETURN p.category as category, count(distinct p) as products, sum(r.net_sales) as total_sales
            ORDER BY total_sales DESC
            LIMIT 5
            """)
            print("\n📊 Top Categories by Sales:")
            for record in result:
                category = (
                    str(record["category"])[:15] if record["category"] else "Unknown"
                )
                products = int(record["products"]) if record["products"] else 0
                total_sales = (
                    float(record["total_sales"]) if record["total_sales"] else 0.0
                )
                print(f"  - {category:<20} Sales: ${total_sales:,.2f}  Prods: {products}")

            # Query 4: Date range analysis
            result = session.run("""
            MATCH (s:Store)-[r:SOLD]->(p:Product)
            RETURN min(r.date) as start_date, max(r.date) as end_date, count(r) as total_transactions
            """)
            record = result.single()
            if record:
                print("\n📅 Data Time Range:")
                print(f"  Start: {record['start_date']}")
                print(f"  End:   {record['end_date']}")
                print(f"  Total Transactions: {record['total_transactions']:,}")

            # Query 5: Geographic distribution
            result = session.run("""
            MATCH (s:Store)
            RETURN s.country as country, count(s) as stores
            ORDER BY stores DESC
            """)
            print("\n🌍 Geographic Distribution:")
            for record in result:
                country = str(record["country"]) if record["country"] else "Unknown"
                stores = int(record["stores"]) if record["stores"] else 0
                print(f"  {country:<12} {stores:>3} stores")

    except Exception as e:
        print(f"❌ Query error: {e}")
    finally:
        driver.close()


if __name__ == "__main__":
    run_sample_queries()
