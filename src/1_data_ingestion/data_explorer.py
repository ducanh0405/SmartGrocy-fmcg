"""
FMCG Sales Data Explorer

This module provides comprehensive data exploration and analysis capabilities
for FMCG sales data stored in Neo4j graph database.
"""

import os
import sys

# Import centralized configuration
sys.path.append(os.path.join(os.path.dirname(__file__), "..", "..", "src"))
from neo4j import GraphDatabase  # noqa: E402
from utils.config import get_neo4j_connection_params  # noqa: E402


def check_neo4j_schema() -> None:
    """Check and display Neo4j graph schema."""
    print("\nChecking Neo4j graph schema")
    print("-" * 40)

    neo4j_uri, neo4j_auth = get_neo4j_connection_params()
    driver = GraphDatabase.driver(neo4j_uri, auth=neo4j_auth)

    try:
        with driver.session() as session:
            # Count nodes by label
            result = session.run(
                "CALL db.labels() YIELD label RETURN label ORDER BY label"
            )
            labels = [record["label"] for record in result]
            print(f"Node labels: {labels}")

            # Count relationships by type
            result = session.run(
                "CALL db.relationshipTypes() YIELD relationshipType RETURN relationshipType ORDER BY relationshipType"
            )
            rel_types = [record["relationshipType"] for record in result]
            print(f"Relationship types: {rel_types}")

            # Get basic stats
            result = session.run("MATCH (n) RETURN count(n) as nodes")
            nodes = result.single()["nodes"]
            print(f"Total nodes: {nodes:,}")

            result = session.run("MATCH ()-[r]->() RETURN count(r) as relationships")
            relationships = result.single()["relationships"]
            print(f"Total relationships: {relationships:,}")

    except Exception as e:
        print(f"Error checking Neo4j schema: {e}")
    finally:
        driver.close()


def get_graph_summary() -> dict:
    """
    Get summary statistics of the Neo4j graph.

    Returns:
        dict: Summary statistics
    """
    print("Getting Neo4j graph summary...")

    neo4j_uri, neo4j_auth = get_neo4j_connection_params()
    driver = GraphDatabase.driver(neo4j_uri, auth=neo4j_auth)

    try:
        summary = {}

        with driver.session() as session:
            # Node counts by label
            result = session.run(
                "MATCH (n) RETURN labels(n) as labels, count(*) as count"
            )
            node_stats = {}
            for record in result:
                labels = record["labels"]
                count = record["count"]
                label_name = labels[0] if labels else "Unlabeled"
                node_stats[label_name] = count
            summary["node_stats"] = node_stats

            # Relationship counts by type
            result = session.run(
                "MATCH ()-[r]->() RETURN type(r) as type, count(*) as count"
            )
            rel_stats = {}
            for record in result:
                rel_stats[record["type"]] = record["count"]
            summary["relationship_stats"] = rel_stats

            # Total counts
            result = session.run("MATCH (n) RETURN count(n) as total_nodes")
            summary["total_nodes"] = result.single()["total_nodes"]

            result = session.run(
                "MATCH ()-[r]->() RETURN count(r) as total_relationships"
            )
            summary["total_relationships"] = result.single()["total_relationships"]

        print(
            f"Graph has {summary['total_nodes']:,} nodes and {summary['total_relationships']:,} relationships"
        )
        return summary

    except Exception as e:
        print(f"Error getting graph summary: {e}")
        return {}
    finally:
        driver.close()


def analyze_graph_structure(summary: dict) -> None:
    """Analyze the basic structure of the Neo4j graph."""
    print("\n" + "=" * 60)
    print("GRAPH STRUCTURE ANALYSIS")
    print("=" * 60)

    print(f"Total Nodes: {summary.get('total_nodes', 0):,}")
    print(f"Total Relationships: {summary.get('total_relationships', 0):,}")

    print(f"\nNode Types ({len(summary.get('node_stats', {}))} types):")
    node_stats = summary.get("node_stats", {})
    for node_type, count in node_stats.items():
        print(f"  {node_type}: {count:,} nodes")

    print(f"\nRelationship Types ({len(summary.get('relationship_stats', {}))} types):")
    rel_stats = summary.get("relationship_stats", {})
    for rel_type, count in rel_stats.items():
        print(f"  {rel_type}: {count:,} relationships")


def analyze_node_properties() -> None:
    """Analyze properties of nodes in the graph."""
    print("\n" + "=" * 60)
    print("NODE PROPERTIES ANALYSIS")
    print("=" * 60)

    neo4j_uri, neo4j_auth = get_neo4j_connection_params()
    driver = GraphDatabase.driver(neo4j_uri, auth=neo4j_auth)

    try:
        with driver.session() as session:
            # Get Store node properties
            print("Store Nodes Properties:")
            result = session.run("""
            MATCH (s:Store)
            RETURN count(s) as store_count,
                   avg(s.total_net_sales) as avg_sales,
                   max(s.total_net_sales) as max_sales,
                   min(s.total_net_sales) as min_sales
            """)
            record = result.single()
            if record and record["store_count"] > 0:
                print(f"  Count: {record['store_count']}")
                print(f"  Avg Sales: ${record['avg_sales']:,.2f}")
                print(f"  Max Sales: ${record['max_sales']:,.2f}")
                print(f"  Min Sales: ${record['min_sales']:,.2f}")

            # Get Product node properties
            print("\nProduct Nodes Properties:")
            result = session.run("""
            MATCH (p:Product)
            RETURN count(p) as product_count,
                   avg(p.total_net_sales) as avg_sales,
                   max(p.total_net_sales) as max_sales,
                   min(p.total_net_sales) as min_sales
            """)
            record = result.single()
            if record and record["product_count"] > 0:
                print(f"  Count: {record['product_count']}")
                print(f"  Avg Sales: ${record['avg_sales']:,.2f}")
                print(f"  Max Sales: ${record['max_sales']:,.2f}")
                print(f"  Min Sales: ${record['min_sales']:,.2f}")

    except Exception as e:
        print(f"Error analyzing node properties: {e}")
    finally:
        driver.close()


def analyze_sales_patterns() -> None:
    """Analyze sales patterns and business metrics from Neo4j."""
    print("\n" + "=" * 60)
    print("SALES PATTERNS ANALYSIS")
    print("=" * 60)

    neo4j_uri, neo4j_auth = get_neo4j_connection_params()
    driver = GraphDatabase.driver(neo4j_uri, auth=neo4j_auth)

    try:
        with driver.session() as session:
            # Overall sales metrics from relationships
            print("Overall Sales Metrics:")
            print("-" * 25)
            result = session.run("""
            MATCH ()-[r:SELLS]->()
            RETURN sum(r.total_net_sales) as total_sales,
                   sum(r.total_units_sold) as total_units,
                   avg(r.avg_sales_per_transaction) as avg_transaction_value,
                   avg(r.avg_units_per_transaction) as avg_units_per_transaction
            """)
            record = result.single()
            if record:
                print(f"  Total Sales: ${record['total_sales']:,.2f}")
                print(f"  Total Units: {record['total_units']:,.0f}")
                print(f"  Avg Transaction: ${record['avg_transaction_value']:,.2f}")
                print(f"  Avg Units/Trans: {record['avg_units_per_transaction']:.2f}")

            # Top stores by sales
            print("\nTop 10 Stores by Sales:")
            print("-" * 25)
            result = session.run("""
            MATCH (s:Store)
            RETURN s.name as store, s.total_net_sales as total_sales
            ORDER BY s.total_net_sales DESC
            LIMIT 10
            """)
            for record in result:
                print(f"  - {record['store']:<20} ${record['total_sales']:,.2f}")

            # Top products by sales
            print("\nTop 10 Products by Sales:")
            print("-" * 25)
            result = session.run("""
            MATCH (p:Product)
            RETURN p.name as product, p.total_net_sales as total_sales
            ORDER BY p.total_net_sales DESC
            LIMIT 10
            """)
            for record in result:
                print(f"  - {record['product']:<30} ${record['total_sales']:,.2f}")

    except Exception as e:
        print(f"Error analyzing sales patterns: {e}")
    finally:
        driver.close()


def run_complete_data_exploration() -> None:
    """
    Run complete Neo4j graph data exploration analysis.
    """
    print("FMCG SALES DATA EXPLORATION - NEO4J GRAPH")
    print("=" * 60)
    print("Analyzing Neo4j Graph Database")
    print("=" * 60)

    # Check Neo4j schema
    check_neo4j_schema()

    # Get graph summary
    summary = get_graph_summary()

    if not summary:
        print("Failed to get graph summary. Exiting.")
        return

    # Run all analyses
    analyze_graph_structure(summary)
    analyze_node_properties()
    analyze_sales_patterns()

    print("\n" + "=" * 60)
    print("GRAPH EXPLORATION COMPLETED!")
    print("=" * 60)
    print("Neo4j Browser: http://localhost:7474")
    print("Username: neo4j, Password: password123")


if __name__ == "__main__":
    print("Neo4j Graph Data Explorer")
    print("Usage: python data_explorer.py")
    print("- Analyzes the FMCG sales graph in Neo4j")
    print()

    # Run complete data exploration
    run_complete_data_exploration()
