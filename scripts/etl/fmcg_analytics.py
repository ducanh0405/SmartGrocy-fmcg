"""
FMCG Sales Analytics using Neo4j Graph Database

Run advanced analytics queries on the FMCG sales graph data.
"""

import os
import sys

from neo4j import GraphDatabase

# Import centralized configuration
sys.path.append(os.path.join(os.path.dirname(__file__), "..", "..", "src"))
from utils.config import get_neo4j_connection_params

NEO4J_URI, NEO4J_AUTH = get_neo4j_connection_params()


def run_fmcg_analytics():
    """Run comprehensive FMCG analytics queries."""
    print("FMCG SALES ANALYTICS")
    print("=" * 50)

    driver = GraphDatabase.driver(NEO4J_URI, auth=NEO4J_AUTH)

    try:
        with driver.session() as session:
            # 1. Store Performance Analysis
            print("\n1. STORE PERFORMANCE ANALYSIS")
            print("-" * 30)

            result = session.run("""
            MATCH (s:Store)
            RETURN s.name as store,
                   s.total_net_sales as total_sales,
                   s.total_units_sold as total_units,
                   s.total_transactions as transactions,
                   s.avg_daily_sales as avg_daily_sales
            ORDER BY s.total_net_sales DESC
            LIMIT 10
            """)

            print("Top 10 Stores by Total Sales:")
            for record in result:
                print(
                    f"  {record['store']:12} | Sales: ${record['total_sales']:>12,.2f} | Units: {record['total_units']:>8,} | Transactions: {record['transactions']:>6,}"
                )

            # 2. Product Performance Analysis
            print("\n\n2. PRODUCT PERFORMANCE ANALYSIS")
            print("-" * 30)

            result = session.run("""
            MATCH (p:Product)
            RETURN p.name as product,
                   p.total_net_sales as total_sales,
                   p.total_units_sold as total_units,
                   p.total_transactions as transactions,
                   p.avg_daily_sales as avg_daily_sales
            ORDER BY p.total_net_sales DESC
            LIMIT 10
            """)

            print("Top 10 Products by Total Sales:")
            for record in result:
                print(
                    f"  {record['product']:12} | Sales: ${record['total_sales']:>12,.2f} | Units: {record['total_units']:>8,} | Transactions: {record['transactions']:>6,}"
                )

            # 3. Store-Product Relationship Analysis
            print("\n\n3. STORE-PRODUCT RELATIONSHIP ANALYSIS")
            print("-" * 30)

            # Most profitable store-product combinations
            result = session.run("""
            MATCH (s:Store)-[r:SELLS]->(p:Product)
            RETURN s.name as store,
                   p.name as product,
                   r.total_net_sales as relationship_sales,
                   r.transaction_count as transactions,
                   r.avg_sales_per_transaction as avg_transaction
            ORDER BY r.total_net_sales DESC
            LIMIT 10
            """)

            print("Top 10 Store-Product Combinations by Sales:")
            for record in result:
                print(
                    f"  {record['store']:12} + {record['product']:12} | Sales: ${record['relationship_sales']:>12,.2f} | Transactions: {record['transactions']:>4,}"
                )

            # 4. Store Diversity Analysis
            print("\n\n4. STORE DIVERSITY ANALYSIS")
            print("-" * 30)

            result = session.run("""
            MATCH (s:Store)-[r:SELLS]->(p:Product)
            WITH s.name as store, count(p) as product_count,
                 sum(r.total_net_sales) as total_sales,
                 avg(r.total_net_sales) as avg_product_sales
            RETURN store, product_count, total_sales, avg_product_sales
            ORDER BY product_count DESC
            """)

            print("Store Product Diversity:")
            for record in result:
                print(
                    f"  {record['store']:12} | Products: {record['product_count']:>3} | Total Sales: ${record['total_sales']:>12,.2f} | Avg per Product: ${record['avg_product_sales']:>10,.2f}"
                )

            # 5. Product Cross-Selling Analysis
            print("\n\n5. PRODUCT CROSS-SELLING ANALYSIS")
            print("-" * 30)

            # Find products that are often sold together (by store)
            result = session.run("""
            MATCH (s:Store)-[r1:SELLS]->(p1:Product),
                  (s:Store)-[r2:SELLS]->(p2:Product)
            WHERE p1 <> p2
            WITH p1.name as product1, p2.name as product2,
                 count(s) as stores_selling_both,
                 avg(r1.total_net_sales + r2.total_net_sales) as combined_sales
            RETURN product1, product2, stores_selling_both, combined_sales
            ORDER BY stores_selling_both DESC, combined_sales DESC
            LIMIT 10
            """)

            print("Products Frequently Sold Together:")
            for record in result:
                print(
                    f"  {record['product1']:12} + {record['product2']:12} | Stores: {record['stores_selling_both']:>2} | Combined Sales: ${record['combined_sales']:>10,.2f}"
                )

            # 6. Sales Distribution Analysis
            print("\n\n6. SALES DISTRIBUTION ANALYSIS")
            print("-" * 30)

            result = session.run("""
            MATCH (s:Store)-[r:SELLS]->(p:Product)
            WITH r.total_net_sales as sales_amount
            RETURN
                count(*) as total_relationships,
                avg(sales_amount) as avg_sales,
                percentileDisc(sales_amount, 0.5) as median_sales,
                percentileDisc(sales_amount, 0.9) as p90_sales,
                max(sales_amount) as max_sales,
                min(sales_amount) as min_sales
            """)

            record = result.single()
            if record:
                print("Sales Distribution Statistics:")
                print(f"  Total Relationships: {record['total_relationships']:,}")
                print(f"  Average Sales: ${record['avg_sales']:,.2f}")
                print(f"  Median Sales: ${record['median_sales']:,.2f}")
                print(f"  90th Percentile: ${record['p90_sales']:,.2f}")
                print(f"  Max Sales: ${record['max_sales']:,.2f}")
                print(f"  Min Sales: ${record['min_sales']:,.2f}")

            # 7. Network Analysis
            print("\n\n7. NETWORK ANALYSIS")
            print("-" * 30)

            # Graph density and connectivity
            result = session.run("""
            MATCH (s:Store), (p:Product)
            OPTIONAL MATCH (s)-[r:SELLS]->(p)
            WITH count(s) as total_stores, count(p) as total_products,
                 count(r) as actual_relationships
            RETURN total_stores, total_products,
                   actual_relationships,
                   (toFloat(actual_relationships) / (total_stores * total_products)) * 100 as network_density_pct
            """)

            record = result.single()
            if record:
                print("Network Statistics:")
                print(f"  Total Stores: {record['total_stores']}")
                print(f"  Total Products: {record['total_products']}")
                print(f"  Actual Relationships: {record['actual_relationships']}")
                print(f"  Network Density: {record['network_density_pct']:.1f}%")

            # 8. Business Insights
            print("\n\n8. BUSINESS INSIGHTS")
            print("-" * 30)

            # Identify high-value store-product combinations
            result = session.run("""
            MATCH (s:Store)-[r:SELLS]->(p:Product)
            WHERE r.total_net_sales > 1000000  // High-value combinations
            RETURN s.name as store, p.name as product,
                   r.total_net_sales as sales, r.transaction_count as transactions
            ORDER BY r.total_net_sales DESC
            """)

            high_value_combinations = list(result)
            if high_value_combinations:
                print(
                    f"High-Value Combinations (Sales > $1M): {len(high_value_combinations)}"
                )
                for record in high_value_combinations[:5]:  # Show top 5
                    print(
                        f"  {record['store']:12} + {record['product']:12} | Sales: ${record['sales']:>12,.2f} | Transactions: {record['transactions']:>4,}"
                    )
            else:
                print("No high-value combinations found (> $1M)")

    except Exception as e:
        print(f"Analytics query failed: {e}")
    finally:
        driver.close()


def export_graph_data():
    """Export graph data for external analysis."""
    print("\nEXPORTING GRAPH DATA")
    print("=" * 30)

    driver = GraphDatabase.driver(NEO4J_URI, auth=NEO4J_AUTH)

    try:
        with driver.session() as session:
            # Export stores data
            result = session.run("""
            MATCH (s:Store)
            RETURN s.id, s.name, s.total_net_sales, s.total_units_sold, s.total_transactions
            ORDER BY s.total_net_sales DESC
            """)

            stores = [dict(record) for record in result]
            print(f"Exported {len(stores)} stores")

            # Export products data
            result = session.run("""
            MATCH (p:Product)
            RETURN p.sku, p.name, p.total_net_sales, p.total_units_sold, p.total_transactions
            ORDER BY p.total_net_sales DESC
            """)

            products = [dict(record) for record in result]
            print(f"Exported {len(products)} products")

            # Export relationships data
            result = session.run("""
            MATCH (s:Store)-[r:SELLS]->(p:Product)
            RETURN s.id as store_id, p.sku as product_sku,
                   r.total_net_sales, r.total_units_sold, r.transaction_count
            ORDER BY r.total_net_sales DESC
            """)

            relationships = [dict(record) for record in result]
            print(f"Exported {len(relationships)} relationships")

            print("\nData export completed. Ready for external analysis.")
            return stores, products, relationships

    except Exception as e:
        print(f"Export failed: {e}")
        return None, None, None
    finally:
        driver.close()


if __name__ == "__main__":
    # Run comprehensive analytics
    run_fmcg_analytics()

    # Export data for further analysis
    print("\n" + "=" * 50)
    stores, products, relationships = export_graph_data()

    print("\n" + "=" * 50)
    print("ANALYTICS COMPLETED!")
    print("Neo4j Browser: http://localhost:7474")
    print("Username: neo4j")
    print("Password: password123")
    print("=" * 50)
