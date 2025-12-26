"""
Neo4j Graph Database Manager for Datastorm FMCG Forecasting
==========================================================

Handles schema creation, data loading, and relationship queries for FMCG demand forecasting.
Provides production-ready connection management with retry logic and transaction handling.
"""

from neo4j import GraphDatabase
import pandas as pd
import numpy as np
import logging
from typing import Dict, List, Optional, Any, Tuple
from contextlib import contextmanager
from pathlib import Path
import time
from datetime import datetime
import json

logger = logging.getLogger(__name__)


class Neo4jManager:
    """
    Production-ready Neo4j manager for FMCG demand forecasting

    Responsibilities:
    - Connection management with retry logic
    - Schema creation (constraints, indices)
    - Batch data loading with transaction handling
    - Query execution with error handling
    - Health checks and monitoring
    """

    def __init__(self,
                 uri: str = "bolt://localhost:7687",
                 username: str = "neo4j",
                 password: str = "datastorm2025",
                 max_connection_lifetime: int = 3600,
                 max_retry_attempts: int = 3,
                 retry_delay: float = 1.0):
        """
        Initialize Neo4j connection with robust error handling.

        Args:
            uri: Neo4j connection URI
            username: Neo4j username
            password: Neo4j password
            max_connection_lifetime: Maximum connection lifetime in seconds
            max_retry_attempts: Maximum number of retry attempts for operations
            retry_delay: Delay between retry attempts in seconds
        """
        self.uri = uri
        self.username = username
        self.password = password
        self.max_connection_lifetime = max_connection_lifetime
        self.max_retry_attempts = max_retry_attempts
        self.retry_delay = retry_delay

        self.driver: Optional[Any] = None
        self.is_connected = False
        self.connection_start_time = None

        # Initialize connection
        self._connect()

    def _connect(self) -> None:
        """Establish connection to Neo4j with retry logic."""
        for attempt in range(self.max_retry_attempts):
            try:
                logger.info(f"Attempting to connect to Neo4j (attempt {attempt + 1}/{self.max_retry_attempts})")
                self.driver = GraphDatabase.driver(
                    self.uri,
                    auth=(self.username, self.password),
                    max_connection_lifetime=self.max_connection_lifetime
                )

                # Verify connectivity
                self.driver.verify_connectivity()
                self.is_connected = True
                self.connection_start_time = time.time()

                logger.info(" Successfully connected to Neo4j")
                return

            except Exception as e:
                logger.warning(f"Connection attempt {attempt + 1} failed: {e}")
                if attempt < self.max_retry_attempts - 1:
                    time.sleep(self.retry_delay * (2 ** attempt))  # Exponential backoff
                else:
                    logger.error(f" Failed to connect to Neo4j after {self.max_retry_attempts} attempts")
                    raise ConnectionError(f"Cannot connect to Neo4j at {self.uri}: {e}")

    def _ensure_connection(self) -> None:
        """Ensure connection is still valid, reconnect if necessary."""
        if not self.is_connected or self.driver is None:
            logger.info("Connection lost, attempting to reconnect...")
            self._connect()
            return

        # Check if connection has exceeded lifetime
        if self.connection_start_time and (time.time() - self.connection_start_time) > self.max_connection_lifetime:
            logger.info("Connection lifetime exceeded, reconnecting...")
            self.close()
            self._connect()

    @contextmanager
    def _get_session(self):
        """Context manager for Neo4j sessions with automatic error handling."""
        self._ensure_connection()
        session = None
        try:
            session = self.driver.session()
            yield session
        except Exception as e:
            logger.error(f"Session error: {e}")
            raise
        finally:
            if session:
                session.close()

    def _execute_with_retry(self, query: str, parameters: Dict = None, write: bool = False) -> Any:
        """
        Execute Cypher query with retry logic.

        Args:
            query: Cypher query string
            parameters: Query parameters
            write: Whether this is a write operation (affects transaction handling)

        Returns:
            Query result
        """
        parameters = parameters or {}

        for attempt in range(self.max_retry_attempts):
            try:
                with self._get_session() as session:
                    if write:
                        # Use write transaction for modifications
                        consumed_result = session.execute_write(lambda tx: tx.run(query, **parameters).consume())
                    else:
                        # Use read transaction for queries
                        consumed_result = session.execute_read(lambda tx: tx.run(query, **parameters).consume())

                    return consumed_result

            except Exception as e:
                logger.warning(f"Query attempt {attempt + 1} failed: {e}")
                if attempt < self.max_retry_attempts - 1:
                    time.sleep(self.retry_delay * (2 ** attempt))
                else:
                    logger.error(f"Query failed after {self.max_retry_attempts} attempts: {query}")
                    raise

    def verify_connectivity(self) -> bool:
        """
        Verify database connectivity and basic functionality.

        Returns:
            True if connection is working
        """
        try:
            def test_query(tx):
                result = tx.run("RETURN 1 as test")
                record = result.single()
                return record["test"] if record else None

            with self._get_session() as session:
                test_result = session.execute_read(test_query)
                if test_result == 1:
                    logger.info(" Neo4j connectivity verified")
                    return True
                else:
                    logger.error(" Neo4j connectivity test failed - unexpected response")
                    return False
        except Exception as e:
            logger.error(f" Neo4j connectivity test failed: {e}")
            return False

    def create_schema(self) -> None:
        """
        Create graph schema for FMCG forecasting with constraints and indices.

        Node types:
        - (:Product {product_id, sku_id, category, subcategory, price, brand})
        - (:Store {store_id, location, region, capacity, latitude, longitude})
        - (:Date {date, year, month, day, day_of_week, is_holiday})
        - (:Category {category_name, level})
        - (:Supplier {supplier_id, lead_time_days})

        Relationships:
        - (:Product)-[:BELONGS_TO]->(:Category)
        - (:Product)-[:SOLD_AT]->(:Store)
        - (:Product)-[:COMPLEMENTS]->(:Product)
        - (:Product)-[:SUBSTITUTES]->(:Product)
        - (:Store)-[:NEARBY {distance_km}]->(:Store)
        - (:Store)-[:IN_REGION]->(:Region)
        - (:Product)-[:SUPPLIED_BY]->(:Supplier)
        """
        logger.info(" Creating Neo4j schema for FMCG forecasting...")

        # Create constraints
        constraints = [
            "CREATE CONSTRAINT product_id_unique IF NOT EXISTS FOR (p:Product) REQUIRE p.product_id IS UNIQUE",
            "CREATE CONSTRAINT store_id_unique IF NOT EXISTS FOR (s:Store) REQUIRE s.store_id IS UNIQUE",
            "CREATE CONSTRAINT date_unique IF NOT EXISTS FOR (d:Date) REQUIRE d.date IS UNIQUE",
            "CREATE CONSTRAINT category_name_unique IF NOT EXISTS FOR (c:Category) REQUIRE c.category_name IS UNIQUE",
            "CREATE CONSTRAINT supplier_id_unique IF NOT EXISTS FOR (sup:Supplier) REQUIRE sup.supplier_id IS UNIQUE"
        ]

        for constraint in constraints:
            try:
                self._execute_with_retry(constraint, write=True)
                logger.debug(f"Created constraint: {constraint.split('FOR')[0].strip()}")
            except Exception as e:
                logger.warning(f"Constraint creation failed (may already exist): {e}")

        # Create indices for performance
        indices = [
            "CREATE INDEX product_category_idx IF NOT EXISTS FOR (p:Product) ON (p.category)",
            "CREATE INDEX product_brand_idx IF NOT EXISTS FOR (p:Product) ON (p.brand)",
            "CREATE INDEX store_region_idx IF NOT EXISTS FOR (s:Store) ON (s.region)",
            "CREATE INDEX store_location_idx IF NOT EXISTS FOR (s:Store) ON (s.location)",
            "CREATE INDEX date_year_month_idx IF NOT EXISTS FOR (d:Date) ON (d.year, d.month)",
            "CREATE INDEX sales_date_store_idx IF NOT EXISTS FOR ()-[r:SOLD_AT]-() ON (r.date, r.store_id)",
            "CREATE INDEX sales_product_store_idx IF NOT EXISTS FOR ()-[r:SOLD_AT]-() ON (r.product_id, r.store_id)"
        ]

        for index in indices:
            try:
                self._execute_with_retry(index, write=True)
                logger.debug(f"Created index: {index.split('FOR')[0].strip()}")
            except Exception as e:
                logger.warning(f"Index creation failed (may already exist): {e}")

        logger.info(" Schema created successfully with constraints and indices")
        return True

    def load_products(self, products_df: pd.DataFrame, batch_size: int = 1000) -> int:
        """
        Load products with batch processing.

        Args:
            products_df: DataFrame with product data
            batch_size: Batch size for processing

        Returns:
            Number of products loaded
        """
        logger.info(f" Loading {len(products_df)} products in batches of {batch_size}...")

        # Ensure required columns exist
        required_cols = ['sku_id', 'category']
        missing_cols = set(required_cols) - set(products_df.columns)
        if missing_cols:
            raise ValueError(f"Missing required columns: {missing_cols}")

        # Prepare data
        products_df = products_df.copy()
        products_df['product_id'] = products_df['sku_id'].astype(str)
        products_df['category'] = products_df['category'].astype(str)
        products_df['subcategory'] = products_df.get('subcategory', pd.Series('', index=products_df.index)).astype(str)
        products_df['brand'] = products_df.get('brand', pd.Series('', index=products_df.index)).astype(str)
        products_df['price'] = pd.to_numeric(products_df.get('price', 0), errors='coerce').fillna(0)

        total_loaded = 0

        for i in range(0, len(products_df), batch_size):
            batch = products_df.iloc[i:i+batch_size]
            batch_data = batch.to_dict('records')

            query = """
            UNWIND $products AS product
            MERGE (p:Product {product_id: product.product_id})
            ON CREATE SET
                p.sku_id = product.sku_id,
                p.category = product.category,
                p.subcategory = product.subcategory,
                p.brand = product.brand,
                p.price = product.price,
                p.created_at = datetime()
            ON MATCH SET
                p.updated_at = datetime()
            """

            try:
                consumed_result = self._execute_with_retry(query, {"products": batch_data}, write=True)
                batch_loaded = consumed_result.counters.nodes_created
                total_loaded += batch_loaded
                logger.info(f"  Loaded batch {i//batch_size + 1}: {batch_loaded} products")
            except Exception as e:
                logger.error(f"Failed to load product batch {i//batch_size + 1}: {e}")
                continue

        logger.info(f" Loaded {total_loaded} products total")
        return total_loaded

    def load_stores(self, stores_df: pd.DataFrame) -> int:
        """
        Load stores.

        Args:
            stores_df: DataFrame with store data

        Returns:
            Number of stores loaded
        """
        logger.info(f" Loading {len(stores_df)} stores...")

        # Ensure required columns exist
        required_cols = ['store_id']
        missing_cols = set(required_cols) - set(stores_df.columns)
        if missing_cols:
            raise ValueError(f"Missing required columns: {missing_cols}")

        # Prepare data
        stores_df = stores_df.copy()
        stores_df['store_id'] = stores_df['store_id'].astype(str)
        stores_df['location'] = stores_df.get('city', stores_df.get('location', '')).astype(str)
        stores_df['region'] = stores_df.get('country', stores_df.get('region', '')).astype(str)
        stores_df['latitude'] = pd.to_numeric(stores_df.get('latitude', 0), errors='coerce').fillna(0)
        stores_df['longitude'] = pd.to_numeric(stores_df.get('longitude', 0), errors='coerce').fillna(0)

        stores_data = stores_df.to_dict('records')

        query = """
        UNWIND $stores AS store
        MERGE (s:Store {store_id: store.store_id})
        ON CREATE SET
            s.location = store.location,
            s.region = store.region,
            s.latitude = store.latitude,
            s.longitude = store.longitude,
            s.created_at = datetime()
        ON MATCH SET
            s.updated_at = datetime()
        """

        try:
            consumed_result = self._execute_with_retry(query, {"stores": stores_data}, write=True)
            stores_loaded = consumed_result.counters.nodes_created
            logger.info(f" Loaded {stores_loaded} stores")
            return stores_loaded
        except Exception as e:
            logger.error(f"Failed to load stores: {e}")
            raise

    def load_transactions(self, transactions_df: pd.DataFrame, batch_size: int = 1000) -> int:
        """
        Load sales transactions with relationships.

        Args:
            transactions_df: DataFrame with transaction data
            batch_size: Batch size for processing

        Returns:
            Number of transactions loaded
        """
        logger.info(f" Loading {len(transactions_df)} transactions in batches of {batch_size}...")

        # Ensure required columns exist
        required_cols = ['date', 'store_id', 'sku_id', 'units_sold']
        missing_cols = set(required_cols) - set(transactions_df.columns)
        if missing_cols:
            raise ValueError(f"Missing required columns: {missing_cols}")

        # Prepare data
        transactions_df = transactions_df.copy()
        transactions_df['date'] = pd.to_datetime(transactions_df['date']).dt.strftime('%Y-%m-%d')
        transactions_df['store_id'] = transactions_df['store_id'].astype(str)
        transactions_df['sku_id'] = transactions_df['sku_id'].astype(str)
        transactions_df['product_id'] = transactions_df['sku_id']  # For relationship matching
        transactions_df['units_sold'] = pd.to_numeric(transactions_df['units_sold'], errors='coerce').fillna(0).astype(int)

        # Add optional columns with defaults
        transactions_df['price'] = pd.to_numeric(transactions_df.get('list_price', transactions_df.get('price', 0)), errors='coerce').fillna(0)
        transactions_df['discount_pct'] = pd.to_numeric(transactions_df.get('discount_pct', 0), errors='coerce').fillna(0)
        transactions_df['promo_flag'] = transactions_df.get('promo_flag', False).astype(bool)

        total_loaded = 0

        for i in range(0, len(transactions_df), batch_size):
            batch = transactions_df.iloc[i:i+batch_size]
            batch_data = batch.to_dict('records')

            query = """
            UNWIND $transactions AS tx
            MATCH (p:Product {product_id: tx.product_id})
            MATCH (s:Store {store_id: tx.store_id})
            CREATE (s)-[:SOLD_AT {
                date: date(tx.date),
                year: date(tx.date).year,
                month: date(tx.date).month,
                day: date(tx.date).day,
                day_of_week: date(tx.date).dayOfWeek,
                units_sold: tx.units_sold,
                price: tx.price,
                discount_pct: tx.discount_pct,
                promo_flag: tx.promo_flag,
                created_at: datetime()
            }]->(p)
            """

            try:
                consumed_result = self._execute_with_retry(query, {"transactions": batch_data}, write=True)
                batch_loaded = consumed_result.counters.relationships_created
                total_loaded += batch_loaded
                logger.info(f"  Loaded batch {i//batch_size + 1}: {batch_loaded} transactions")
            except Exception as e:
                logger.error(f"Failed to load transaction batch {i//batch_size + 1}: {e}")
                continue

        logger.info(f" Loaded {total_loaded} transactions total")
        return total_loaded

    def create_product_relationships(self) -> Dict[str, int]:
        """
        Create relationships between products based on sales patterns.

        Creates COMPLEMENTS and SUBSTITUTES relationships.

        Returns:
            Dictionary with counts of relationships created
        """
        logger.info(" Creating product relationships...")

        relationships_created = {}

        # Create COMPLEMENTS relationships (products bought together frequently)
        complements_query = """
        MATCH (s:Store)-[r1:SOLD_AT]->(p1:Product),
              (s:Store)-[r2:SOLD_AT]->(p2:Product)
        WHERE r1.date = r2.date
          AND p1.product_id < p2.product_id
          AND r1.units_sold > 0
          AND r2.units_sold > 0
        WITH p1, p2, count(*) as co_occurrences
        WHERE co_occurrences >= 5
        MERGE (p1)-[c:COMPLEMENTS]-(p2)
        ON CREATE SET c.strength = co_occurrences, c.created_at = datetime()
        RETURN count(c) as complements_created
        """

        try:
            result = self._execute_with_retry(complements_query, write=True)
            record = result.single()
            relationships_created['complements'] = record['complements_created'] if record else 0
            logger.info(f" Created {relationships_created['complements']} COMPLEMENTS relationships")
        except Exception as e:
            logger.error(f"Failed to create COMPLEMENTS relationships: {e}")
            relationships_created['complements'] = 0

        # Create SUBSTITUTES relationships (products in same category)
        substitutes_query = """
        MATCH (p1:Product), (p2:Product)
        WHERE p1.category = p2.category
          AND p1.product_id < p2.product_id
          AND p1.product_id <> p2.product_id
        MERGE (p1)-[s:SUBSTITUTES]-(p2)
        ON CREATE SET s.created_at = datetime()
        RETURN count(s) as substitutes_created
        """

        try:
            result = self._execute_with_retry(substitutes_query, write=True)
            record = result.single()
            relationships_created['substitutes'] = record['substitutes_created'] if record else 0
            logger.info(f" Created {relationships_created['substitutes']} SUBSTITUTES relationships")
        except Exception as e:
            logger.error(f"Failed to create SUBSTITUTES relationships: {e}")
            relationships_created['substitutes'] = 0

        return relationships_created

    def create_store_relationships(self) -> Dict[str, int]:
        """
        Create relationships between stores based on proximity.

        Creates NEARBY and IN_REGION relationships.

        Returns:
            Dictionary with counts of relationships created
        """
        logger.info(" Creating store relationships...")

        relationships_created = {}

        # Create NEARBY relationships (stores within 100km)
        nearby_query = """
        MATCH (s1:Store), (s2:Store)
        WHERE s1.store_id < s2.store_id
          AND s1.latitude IS NOT NULL
          AND s1.longitude IS NOT NULL
          AND s2.latitude IS NOT NULL
          AND s2.longitude IS NOT NULL
        WITH s1, s2,
             point({latitude: s1.latitude, longitude: s1.longitude}) AS p1,
             point({latitude: s2.latitude, longitude: s2.longitude}) AS p2
        WITH s1, s2,
             point.distance(p1, p2) / 1000 AS distance_km
        WHERE distance_km <= 100
        MERGE (s1)-[n:NEARBY {distance_km: distance_km}]-(s2)
        ON CREATE SET n.created_at = datetime()
        RETURN count(n) as nearby_created
        """

        try:
            result = self._execute_with_retry(nearby_query, write=True)
            record = result.single()
            relationships_created['nearby'] = record['nearby_created'] if record else 0
            logger.info(f" Created {relationships_created['nearby']} NEARBY relationships")
        except Exception as e:
            logger.error(f"Failed to create NEARBY relationships: {e}")
            relationships_created['nearby'] = 0

        # Create IN_REGION relationships
        region_query = """
        MATCH (s:Store)
        WHERE s.region IS NOT NULL AND s.region <> ""
        MERGE (r:Region {name: s.region})
        MERGE (s)-[:IN_REGION]->(r)
        ON CREATE SET r.created_at = datetime()
        RETURN count(*) as regions_created
        """

        try:
            result = self._execute_with_retry(region_query, write=True)
            record = result.single()
            relationships_created['in_region'] = record['regions_created'] if record else 0
            logger.info(f" Created {relationships_created['in_region']} IN_REGION relationships")
        except Exception as e:
            logger.error(f"Failed to create IN_REGION relationships: {e}")
            relationships_created['in_region'] = 0

        return relationships_created

    def get_product_recommendations(self, product_id: str, limit: int = 5) -> List[Dict]:
        """
        Get recommended products based on graph relationships.

        Args:
            product_id: Product ID to get recommendations for
            limit: Maximum number of recommendations

        Returns:
            List of recommended products with relationship info
        """
        query = """
        MATCH (p1:Product {product_id: $product_id})-[r:COMPLEMENTS]-(p2:Product)
        RETURN p2.product_id as product_id,
               p2.category as category,
               p2.price as price,
               r.strength as relationship_strength,
               'complements' as relationship_type
        ORDER BY r.strength DESC
        LIMIT $limit
        """

        try:
            result = self._execute_with_retry(query, {"product_id": product_id, "limit": limit})
            recommendations = [record.data() for record in result]
            logger.info(f"Found {len(recommendations)} product recommendations for {product_id}")
            return recommendations
        except Exception as e:
            logger.error(f"Failed to get product recommendations: {e}")
            return []

    def get_store_network(self, store_id: str, max_distance_km: float = 100.0) -> List[Dict]:
        """
        Get nearby stores within distance.

        Args:
            store_id: Store ID to find nearby stores for
            max_distance_km: Maximum distance in kilometers

        Returns:
            List of nearby stores with distance info
        """
        query = """
        MATCH (s1:Store {store_id: $store_id})-[r:NEARBY]-(s2:Store)
        WHERE r.distance_km <= $max_distance_km
        RETURN s2.store_id as store_id,
               s2.location as location,
               r.distance_km as distance_km
        ORDER BY r.distance_km
        """

        try:
            result = self._execute_with_retry(query, {"store_id": store_id, "max_distance_km": max_distance_km})
            nearby_stores = [record.data() for record in result]
            logger.info(f"Found {len(nearby_stores)} nearby stores for {store_id}")
            return nearby_stores
        except Exception as e:
            logger.error(f"Failed to get store network: {e}")
            return []

    def analyze_demand_propagation(self, product_id: str, max_depth: int = 3) -> Dict:
        """
        Analyze how demand for one product affects related products.

        Args:
            product_id: Product ID to analyze
            max_depth: Maximum depth for relationship traversal

        Returns:
            Analysis of demand propagation network
        """
        query = """
        MATCH path = (p1:Product {product_id: $product_id})-[:COMPLEMENTS*1..$max_depth]-(p2:Product)
        WHERE p1 <> p2
        WITH p2, min(length(path)) as shortest_path
        RETURN p2.product_id as product_id,
               p2.category as category,
               shortest_path,
               count(*) as paths_count
        ORDER BY shortest_path, paths_count DESC
        LIMIT 20
        """

        try:
            result = self._execute_with_retry(query, {"product_id": product_id, "max_depth": max_depth})
            propagation_analysis = {
                'source_product': product_id,
                'affected_products': [record.data() for record in result],
                'max_depth': max_depth
            }
            logger.info(f"Analyzed demand propagation for {product_id}: {len(propagation_analysis['affected_products'])} affected products")
            return propagation_analysis
        except Exception as e:
            logger.error(f"Failed to analyze demand propagation: {e}")
            return {'source_product': product_id, 'affected_products': [], 'max_depth': max_depth}

    def get_database_stats(self) -> Dict:
        """
        Get comprehensive database statistics.

        Returns:
            Dictionary with database statistics
        """
        stats = {}

        # Node counts by label
        node_query = """
        CALL db.labels() YIELD label
        CALL {
            WITH label
            MATCH (n:`\"+label+\"`)
            RETURN count(n) as count
        }
        RETURN label, count ORDER BY count DESC
        """

        try:
            result = self._execute_with_retry(node_query)
            stats['nodes_by_label'] = {record['label']: record['count'] for record in result}
        except Exception as e:
            logger.error(f"Failed to get node statistics: {e}")
            stats['nodes_by_label'] = {}

        # Relationship counts by type
        rel_query = """
        CALL db.relationshipTypes() YIELD relationshipType
        CALL {
            WITH relationshipType
            MATCH ()-[r:`\"+relationshipType+\"`]-()
            RETURN count(r) as count
        }
        RETURN relationshipType, count ORDER BY count DESC
        """

        try:
            result = self._execute_with_retry(rel_query)
            stats['relationships_by_type'] = {record['relationshipType']: record['count'] for record in result}
        except Exception as e:
            logger.error(f"Failed to get relationship statistics: {e}")
            stats['relationships_by_type'] = {}

        # Total counts
        total_query = """
        MATCH (n) RETURN count(n) as nodes
        MATCH ()-[r]-() RETURN count(r) as relationships
        """

        try:
            result = self._execute_with_retry(total_query)
            record = result.single()
            stats['total_nodes'] = record['nodes'] if record else 0
            stats['total_relationships'] = record['relationships'] if record else 0
        except Exception as e:
            logger.error(f"Failed to get total counts: {e}")
            stats['total_nodes'] = 0
            stats['total_relationships'] = 0

        return stats

    def clear_database(self) -> bool:
        """
        Clear all data from the database (use with caution!).

        Returns:
            True if successful
        """
        logger.warning(" Clearing all data from Neo4j database...")

        try:
            self._execute_with_retry("MATCH (n) DETACH DELETE n", write=True)
            logger.info(" Database cleared successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to clear database: {e}")
            return False

    def close(self) -> None:
        """Close database connection."""
        if self.driver:
            self.driver.close()
            self.is_connected = False
            logger.info(" Neo4j connection closed")

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()