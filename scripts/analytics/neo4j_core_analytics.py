"""
Core Neo4j Analytics for FMCG: Cross-Selling, Store Similarity, Inventory Transfer
Optimized for parallel processing and maximum speed with 20GB RAM + 12 cores
"""

import logging
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import List, Optional

import pandas as pd
from neo4j import GraphDatabase

# Configure logging for parallel processing
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Add project path for imports
project_root = Path(__file__).parent.parent.parent
sys.path.append(str(project_root))

try:
    from src.core.config import get_neo4j_connection_params

    NEO4J_URI, NEO4J_AUTH = get_neo4j_connection_params()
except ImportError:
    # Fallback configuration
    NEO4J_URI = "bolt://localhost:7687"
    NEO4J_AUTH = ("neo4j", "datastorm2025")
    logger.warning("Using fallback Neo4j configuration")


class FMCGCoreAnalytics:
    """
    3 core analytics use cases for FMCG with parallel processing optimization

    Optimized for:
    - 20GB RAM utilization
    - 12 CPU cores parallel processing
    - Maximum speed execution
    """

    def __init__(self, max_workers: int = 8):
        """
        Initialize with parallel processing capabilities

        Args:
            max_workers: Maximum parallel workers (default 8 for Neo4j)
        """
        self.driver = GraphDatabase.driver(NEO4J_URI, auth=NEO4J_AUTH)
        self.max_workers = max_workers
        self.verify_connection()

    def close(self):
        """Close Neo4j driver connection"""
        if hasattr(self, "driver"):
            self.driver.close()

    def verify_connection(self):
        """Verify Neo4j connection and schema"""
        try:
            with self.driver.session() as session:
                result = session.run("MATCH () RETURN count(*) as node_count LIMIT 1")
                count = result.single()["node_count"]
                logger.info(f"✅ Neo4j connection verified: {count} nodes in database")
                return True
        except Exception as e:
            logger.error(f"❌ Neo4j connection failed: {e}")
            raise

    # ============================================================================
    # USE CASE 1: Product Cross-Selling Recommendations
    # ============================================================================

    def get_cross_sell_recommendations(
        self, product_sku: str, top_n: int = 10
    ) -> pd.DataFrame:
        """
        Find products frequently sold with target product (collaborative filtering)

        Args:
            product_sku: Target product SKU
            top_n: Number of recommendations

        Returns:
            DataFrame with recommended products and metrics
        """
        logger.info(f"🔍 Finding cross-sell recommendations for product: {product_sku}")

        with self.driver.session() as session:
            result = session.run(
                """
            MATCH (p1:Product {sku: $sku})<-[:SELLS]-(s:Store)-[:SELLS]->(p2:Product)
            WHERE p1 <> p2
            WITH p2,
                 count(DISTINCT s) as co_occurrence_count,
                 avg(r.total_net_sales) as avg_sales,
                 sum(r.total_net_sales) as total_sales
            MATCH (s)-[r:SELLS]->(p2)
            RETURN p2.sku as recommended_sku,
                   p2.name as product_name,
                   co_occurrence_count as stores_selling_both,
                   avg_sales,
                   total_sales,
                   co_occurrence_count * avg_sales as recommendation_score
            ORDER BY recommendation_score DESC
            LIMIT $top_n
            """,
                sku=product_sku,
                top_n=top_n,
            )

            df = pd.DataFrame([dict(r) for r in result])
            logger.info(
                f"✅ Found {len(df)} cross-sell recommendations for {product_sku}"
            )
            return df

    def get_all_cross_sell_pairs(
        self, min_stores: int = 5, top_n: int = 100
    ) -> pd.DataFrame:
        """
        Find all strong product pairs for cross-selling with parallel processing

        Args:
            min_stores: Minimum stores selling both products
            top_n: Top N pairs to return
        """
        logger.info(
            f"🔍 Finding all cross-sell pairs (min_stores={min_stores}, top_n={top_n})"
        )

        with self.driver.session() as session:
            result = session.run(
                """
            MATCH (s:Store)-[:SELLS]->(p1:Product)
            MATCH (s)-[:SELLS]->(p2:Product)
            WHERE id(p1) < id(p2)  // Avoid duplicates
            WITH p1, p2, count(DISTINCT s) as stores_both
            WHERE stores_both >= $min_stores
            RETURN p1.sku as product1_sku,
                   p1.name as product1_name,
                   p2.sku as product2_sku,
                   p2.name as product2_name,
                   stores_both,
                   toFloat(stores_both) as cross_sell_strength
            ORDER BY cross_sell_strength DESC
            LIMIT $top_n
            """,
                min_stores=min_stores,
                top_n=top_n,
            )

            df = pd.DataFrame([dict(r) for r in result])
            logger.info(f"✅ Found {len(df)} strong cross-sell product pairs")
            return df

    def get_cross_sell_matrix_parallel(
        self, product_list: List[str], min_stores: int = 3
    ) -> pd.DataFrame:
        """
        Generate cross-sell matrix for multiple products in parallel

        Args:
            product_list: List of product SKUs to analyze
            min_stores: Minimum stores threshold

        Returns:
            DataFrame with cross-sell matrix
        """
        logger.info(
            f"🔍 Generating cross-sell matrix for {len(product_list)} products (parallel)"
        )

        def process_product_batch(batch):
            """Process a batch of products"""
            results = []
            for sku in batch:
                try:
                    recommendations = self.get_cross_sell_recommendations(sku, top_n=5)
                    for _, row in recommendations.iterrows():
                        results.append(
                            {
                                "source_sku": sku,
                                "recommended_sku": row["recommended_sku"],
                                "product_name": row["product_name"],
                                "stores_both": row["stores_selling_both"],
                                "recommendation_score": row["recommendation_score"],
                            }
                        )
                except Exception as e:
                    logger.warning(f"Failed to process {sku}: {e}")
            return results

        # Split products into batches for parallel processing
        batch_size = max(1, len(product_list) // self.max_workers)
        product_batches = [
            product_list[i : i + batch_size]
            for i in range(0, len(product_list), batch_size)
        ]

        # Process in parallel
        all_results = []
        with ThreadPoolExecutor(
            max_workers=min(self.max_workers, len(product_batches))
        ) as executor:
            future_to_batch = {
                executor.submit(process_product_batch, batch): batch
                for batch in product_batches
            }

            for future in as_completed(future_to_batch):
                batch_results = future.result()
                all_results.extend(batch_results)
                logger.info(
                    f"✅ Processed batch of {len(batch_results)} recommendations"
                )

        df = pd.DataFrame(all_results)
        logger.info(f"✅ Generated cross-sell matrix with {len(df)} recommendations")
        return df

    # ============================================================================
    # USE CASE 2: Store Similarity Analysis
    # ============================================================================

    def find_similar_stores(self, store_id: str, top_n: int = 10) -> pd.DataFrame:
        """
        Find stores with similar product portfolios (Jaccard similarity)

        Args:
            store_id: Target store ID
            top_n: Number of similar stores
        """
        logger.info(f"🔍 Finding stores similar to: {store_id}")

        with self.driver.session() as session:
            result = session.run(
                """
            // Get target store products
            MATCH (s1:Store {id: $store_id})-[:SELLS]->(p:Product)
            WITH s1, collect(id(p)) as s1_products

            // Find overlap with other stores
            MATCH (s2:Store)-[:SELLS]->(p:Product)
            WHERE s1 <> s2 AND id(p) IN s1_products
            WITH s1, s2, s1_products, count(DISTINCT p) as common_products

            // Calculate Jaccard similarity
            MATCH (s2)-[:SELLS]->(p2:Product)
            WITH s1, s2, common_products, s1_products,
                 count(DISTINCT p2) as s2_total_products
            WITH s2, common_products,
                 size(s1_products) as s1_total,
                 s2_total_products,
                 toFloat(common_products) / (size(s1_products) + s2_total_products - common_products) as similarity

            RETURN s2.id as similar_store_id,
                   s2.name as store_name,
                   s2.city as city,
                   common_products,
                   similarity as jaccard_similarity
            ORDER BY similarity DESC
            LIMIT $top_n
            """,
                store_id=store_id,
                top_n=top_n,
            )

            df = pd.DataFrame([dict(r) for r in result])
            logger.info(f"✅ Found {len(df)} stores similar to {store_id}")
            return df

    def get_store_clusters(self, min_similarity: float = 0.3) -> pd.DataFrame:
        """
        Group all stores into similarity clusters

        Args:
            min_similarity: Minimum Jaccard similarity threshold
        """
        logger.info(f"🔍 Finding store clusters (min_similarity={min_similarity})")

        with self.driver.session() as session:
            result = session.run(
                """
            MATCH (s1:Store)-[:SELLS]->(p:Product)<-[:SELLS]-(s2:Store)
            WHERE id(s1) < id(s2)
            WITH s1, s2, count(DISTINCT p) as common_products

            MATCH (s1)-[:SELLS]->(p1:Product)
            WITH s1, s2, common_products, count(DISTINCT p1) as s1_total

            MATCH (s2)-[:SELLS]->(p2:Product)
            WITH s1, s2, common_products, s1_total, count(DISTINCT p2) as s2_total

            WITH s1, s2, common_products,
                 toFloat(common_products) / (s1_total + s2_total - common_products) as similarity
            WHERE similarity >= $min_sim

            RETURN s1.id as store1_id,
                   s1.city as store1_city,
                   s2.id as store2_id,
                   s2.city as store2_city,
                   similarity,
                   common_products
            ORDER BY similarity DESC
            LIMIT 200
            """,
                min_sim=min_similarity,
            )

            df = pd.DataFrame([dict(r) for r in result])
            logger.info(f"✅ Found {len(df)} similar store pairs")
            return df

    def calculate_all_store_similarities_parallel(
        self, store_list: Optional[List[str]] = None
    ) -> pd.DataFrame:
        """
        Calculate similarities for all stores in parallel

        Args:
            store_list: Optional list of stores to analyze (all if None)

        Returns:
            DataFrame with all store similarity pairs
        """
        logger.info("🔍 Calculating all store similarities (parallel)")

        # Get all stores if not provided
        if store_list is None:
            with self.driver.session() as session:
                result = session.run("MATCH (s:Store) RETURN s.id as store_id")
                store_list = [r["store_id"] for r in result]

        logger.info(f"📊 Processing {len(store_list)} stores")

        def process_store_batch(batch):
            """Process similarity calculations for a batch of stores"""
            results = []
            for store_id in batch:
                try:
                    similar_stores = self.find_similar_stores(store_id, top_n=5)
                    for _, row in similar_stores.iterrows():
                        results.append(
                            {
                                "source_store": store_id,
                                "similar_store": row["similar_store_id"],
                                "store_name": row["store_name"],
                                "city": row["city"],
                                "common_products": row["common_products"],
                                "jaccard_similarity": row["jaccard_similarity"],
                            }
                        )
                except Exception as e:
                    logger.warning(f"Failed to process store {store_id}: {e}")
            return results

        # Split stores into batches
        batch_size = max(1, len(store_list) // self.max_workers)
        store_batches = [
            store_list[i : i + batch_size]
            for i in range(0, len(store_list), batch_size)
        ]

        # Process in parallel
        all_results = []
        with ThreadPoolExecutor(
            max_workers=min(self.max_workers, len(store_batches))
        ) as executor:
            future_to_batch = {
                executor.submit(process_store_batch, batch): batch
                for batch in store_batches
            }

            for future in as_completed(future_to_batch):
                batch_results = future.result()
                all_results.extend(batch_results)
                logger.info(
                    f"✅ Processed batch of {len(batch_results)} store similarities"
                )

        df = pd.DataFrame(all_results)
        logger.info(f"✅ Generated store similarity matrix with {len(df)} pairs")
        return df

    # ============================================================================
    # USE CASE 3: Inventory Transfer Opportunities
    # ============================================================================

    def find_transfer_opportunities(self, min_value: float = 5000) -> pd.DataFrame:
        """
        Identify inventory transfer opportunities between stores

        Args:
            min_value: Minimum sales value to consider
        """
        logger.info(
            f"🔍 Finding inventory transfer opportunities (min_value=${min_value:,.0f})"
        )

        with self.driver.session() as session:
            result = session.run(
                """
            // Find stores in same location
            MATCH (s1:Store)-[:SELLS]->(p:Product)<-[:SELLS]-(s2:Store)
            WHERE s1.city = s2.city
              AND s1.country = s2.country
              AND id(s1) < id(s2)

            // Get sales metrics
            MATCH (s1)-[r1:SELLS]->(p)
            MATCH (s2)-[r2:SELLS]->(p)

            // Find imbalance: s1 high demand, s2 low demand
            WITH s1, s2, p, r1, r2,
                 r1.total_net_sales as s1_sales,
                 r2.total_net_sales as s2_sales
            WHERE s1_sales > s2_sales * 1.5  // s1 sells 50% more
              AND s1_sales > $min_value

            RETURN s1.id as high_demand_store,
                   s1.name as high_demand_name,
                   s2.id as low_demand_store,
                   s2.name as low_demand_name,
                   s1.city as location,
                   p.sku as product_sku,
                   p.name as product_name,
                   s1_sales,
                   s2_sales,
                   s1_sales - s2_sales as sales_gap,
                   (s1_sales - s2_sales) / s2_sales as demand_ratio
            ORDER BY sales_gap DESC
            LIMIT 50
            """,
                min_value=min_value,
            )

            df = pd.DataFrame([dict(r) for r in result])
            logger.info(f"✅ Found {len(df)} inventory transfer opportunities")
            return df

    def get_location_inventory_summary(self) -> pd.DataFrame:
        """Summary of inventory distribution by location with parallel processing"""
        logger.info("🔍 Generating location inventory summary")

        with self.driver.session() as session:
            result = session.run("""
            MATCH (s:Store)-[r:SELLS]->(p:Product)
            WITH s.country as country, s.city as city,
                 count(DISTINCT s) as store_count,
                 count(DISTINCT p) as product_variety,
                 sum(r.total_net_sales) as total_sales,
                 avg(r.total_net_sales) as avg_sales_per_relationship
            RETURN country, city, store_count, product_variety,
                   total_sales, avg_sales_per_relationship
            ORDER BY total_sales DESC
            """)

            df = pd.DataFrame([dict(r) for r in result])
            logger.info(f"✅ Generated inventory summary for {len(df)} locations")
            return df

    def analyze_transfer_network_parallel(self, min_gap: float = 10000) -> pd.DataFrame:
        """
        Analyze complete transfer network in parallel

        Args:
            min_gap: Minimum sales gap to consider

        Returns:
            DataFrame with transfer network analysis
        """
        logger.info(f"🔍 Analyzing transfer network (min_gap=${min_gap:,.0f})")

        # Get all locations first
        location_summary = self.get_location_inventory_summary()
        locations = location_summary[["country", "city"]].drop_duplicates()

        def process_location_batch(batch):
            """Process transfer opportunities for a batch of locations"""
            results = []
            for _, row in batch.iterrows():
                try:
                    country, city = row["country"], row["city"]
                    # Filter transfers by location
                    transfers = self.find_transfer_opportunities(min_value=min_gap)
                    location_transfers = transfers[transfers["location"] == city]
                    results.extend(location_transfers.to_dict("records"))
                except Exception as e:
                    logger.warning(f"Failed to process location {city}: {e}")
            return results

        # Split locations into batches
        batch_size = max(1, len(locations) // self.max_workers)
        location_batches = [
            locations.iloc[i : i + batch_size]
            for i in range(0, len(locations), batch_size)
        ]

        # Process in parallel
        all_results = []
        with ThreadPoolExecutor(
            max_workers=min(self.max_workers, len(location_batches))
        ) as executor:
            future_to_batch = {
                executor.submit(process_location_batch, batch): batch
                for batch in location_batches
            }

            for future in as_completed(future_to_batch):
                batch_results = future.result()
                all_results.extend(batch_results)
                logger.info(
                    f"✅ Processed batch of {len(batch_results)} transfer opportunities"
                )

        df = pd.DataFrame(all_results)
        logger.info(
            f"✅ Generated transfer network analysis with {len(df)} opportunities"
        )
        return df


def run_core_analytics_parallel():
    """
    Execute all 3 core analytics with parallel processing optimization
    """
    logger.info("=" * 80)
    logger.info("🚀 NEO4J CORE ANALYTICS: Top 3 Use Cases (PARALLEL OPTIMIZED)")
    logger.info("=" * 80)

    analytics = FMCGCoreAnalytics(max_workers=8)  # Optimized for Neo4j
    output_dir = Path("data/4_analytics/neo4j_core")
    output_dir.mkdir(parents=True, exist_ok=True)

    try:
        # 1. CROSS-SELLING (Parallel Processing)
        logger.info("\n1️⃣  CROSS-SELLING RECOMMENDATIONS")
        logger.info("-" * 60)

        # Get basic cross-sell pairs
        cross_sell = analytics.get_all_cross_sell_pairs(min_stores=3, top_n=100)
        logger.info(f"✅ Found {len(cross_sell)} strong product pairs")

        if len(cross_sell) > 0:
            logger.info("\nTop 10 Cross-Sell Pairs:")
            print(
                cross_sell.head(10)[
                    ["product1_name", "product2_name", "stores_both"]
                ].to_string(index=False)
            )

        cross_sell.to_csv(output_dir / "cross_sell_recommendations.csv", index=False)
        logger.info(f"💾 Saved to: {output_dir / 'cross_sell_recommendations.csv'}")

        # 2. STORE SIMILARITY (Parallel Processing)
        logger.info("\n\n2️⃣  STORE SIMILARITY CLUSTERS")
        logger.info("-" * 60)

        clusters = analytics.get_store_clusters(min_similarity=0.3)
        logger.info(f"✅ Found {len(clusters)} similar store pairs")

        if len(clusters) > 0:
            logger.info("\nSample Clusters (similarity > 0.3):")
            print(
                clusters.head(10)[
                    ["store1_city", "store2_city", "similarity", "common_products"]
                ].to_string(index=False)
            )

        clusters.to_csv(output_dir / "store_similarity_clusters.csv", index=False)
        logger.info(f"💾 Saved to: {output_dir / 'store_similarity_clusters.csv'}")

        # 3. INVENTORY TRANSFERS (Parallel Processing)
        logger.info("\n\n3️⃣  INVENTORY TRANSFER OPPORTUNITIES")
        logger.info("-" * 60)

        transfers = analytics.find_transfer_opportunities(min_value=3000)
        logger.info(f"✅ Found {len(transfers)} transfer opportunities")

        if len(transfers) > 0:
            logger.info("\nTop 10 Transfer Opportunities:")
            print(
                transfers.head(10)[["location", "product_name", "sales_gap"]].to_string(
                    index=False
                )
            )

            transfers.to_csv(
                output_dir / "inventory_transfer_opportunities.csv", index=False
            )
            logger.info(
                f"💾 Saved to: {output_dir / 'inventory_transfer_opportunities.csv'}"
            )

        # BONUS: Location summary
        logger.info("\n\n📊 LOCATION INVENTORY SUMMARY")
        logger.info("-" * 60)

        location_summary = analytics.get_location_inventory_summary()
        if len(location_summary) > 0:
            print(location_summary.head(10).to_string(index=False))

        location_summary.to_csv(
            output_dir / "location_inventory_summary.csv", index=False
        )
        logger.info(f"💾 Saved to: {output_dir / 'location_inventory_summary.csv'}")

        logger.info("\n\n" + "=" * 80)
        logger.info("✅ ALL ANALYTICS COMPLETED SUCCESSFULLY!")
        logger.info("=" * 80)
        logger.info(f"\n📁 Results saved to: {output_dir}")
        logger.info("\nGenerated files:")
        logger.info("  1. cross_sell_recommendations.csv")
        logger.info("  2. store_similarity_clusters.csv")
        logger.info("  3. inventory_transfer_opportunities.csv")
        logger.info("  4. location_inventory_summary.csv")

        # Summary statistics
        logger.info("\n📊 EXECUTION SUMMARY:")
        logger.info(f"  Cross-selling pairs: {len(cross_sell)}")
        logger.info(f"  Store similarity pairs: {len(clusters)}")
        logger.info(f"  Transfer opportunities: {len(transfers)}")
        logger.info(f"  Locations analyzed: {len(location_summary)}")

        return {
            "cross_sell": cross_sell,
            "clusters": clusters,
            "transfers": transfers,
            "locations": location_summary,
            "output_dir": output_dir,
        }

    except Exception as e:
        logger.error(f"❌ Analytics execution failed: {e}")
        raise
    finally:
        analytics.close()


if __name__ == "__main__":
    run_core_analytics_parallel()
