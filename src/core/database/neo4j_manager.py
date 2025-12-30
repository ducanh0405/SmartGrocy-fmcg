"""
Neo4j Database Manager for FMCG Sales Forecasting
==================================================

Provides a production-ready wrapper for Neo4j database operations
including connection management, schema creation, and data loading.
"""

import logging
from typing import Dict, List, Any, Optional, Tuple
from contextlib import contextmanager

from neo4j import GraphDatabase
from neo4j.exceptions import ServiceUnavailable, AuthError

logger = logging.getLogger(__name__)


class Neo4jManager:
    """
    Production-ready Neo4j connection and data management.
    
    Features:
    - Automatic connection retry
    - Schema creation with constraints and indexes
    - Batch loading for products, stores, and transactions
    - Relationship creation for product and store networks
    """
    
    def __init__(
        self,
        uri: str = "bolt://localhost:7687",
        username: str = "neo4j",
        password: str = "datastorm2025",
        max_connection_lifetime: int = 3600,
        max_retry_attempts: int = 3,
        retry_delay: float = 1.0
    ):
        """
        Initialize Neo4j connection.
        
        Args:
            uri: Neo4j connection URI (bolt protocol)
            username: Neo4j username
            password: Neo4j password
            max_connection_lifetime: Max connection lifetime in seconds
            max_retry_attempts: Number of retry attempts
            retry_delay: Delay between retries in seconds
        """
        self.uri = uri
        self.username = username
        self.password = password
        self.max_retry_attempts = max_retry_attempts
        self.retry_delay = retry_delay
        
        self._driver = None
        self._is_connected = False
        
        # Initialize connection
        self._connect()
    
    def _connect(self) -> None:
        """Establish connection to Neo4j."""
        try:
            self._driver = GraphDatabase.driver(
                self.uri,
                auth=(self.username, self.password)
            )
            self._is_connected = True
            logger.info(f"✅ Connected to Neo4j at {self.uri}")
        except Exception as e:
            logger.error(f"❌ Failed to connect to Neo4j: {e}")
            raise
    
    @property
    def is_connected(self) -> bool:
        """Check if connected to Neo4j."""
        return self._is_connected and self._driver is not None
    
    def verify_connectivity(self) -> bool:
        """Verify Neo4j connection is working."""
        try:
            with self._driver.session() as session:
                result = session.run("RETURN 1 as test")
                result.single()
                logger.info("✅ Neo4j connectivity verified")
                return True
        except Exception as e:
            logger.error(f"❌ Connectivity check failed: {e}")
            return False
    
    def close(self) -> None:
        """Close Neo4j driver connection."""
        if self._driver:
            self._driver.close()
            self._is_connected = False
            logger.info("🔌 Neo4j connection closed")
    
    @contextmanager
    def session(self):
        """Context manager for Neo4j sessions."""
        session = self._driver.session()
        try:
            yield session
        finally:
            session.close()
    
    def _execute_with_retry(self, query: str, params: Optional[Dict] = None) -> List[Dict]:
        """Execute query with retry logic."""
        import time
        
        for attempt in range(self.max_retry_attempts):
            try:
                with self._driver.session() as session:
                    result = session.run(query, params or {})
                    return [dict(record) for record in result]
            except ServiceUnavailable as e:
                logger.warning(f"Attempt {attempt + 1} failed: {e}")
                if attempt < self.max_retry_attempts - 1:
                    time.sleep(self.retry_delay)
                else:
                    raise
        return []
    
    # =========================================================================
    # Schema Operations
    # =========================================================================
    
    def create_schema(self) -> bool:
        """Create Neo4j schema with constraints and indexes."""
        logger.info("🏗️ Creating Neo4j schema...")
        
        schema_queries = [
            # Constraints
            "CREATE CONSTRAINT product_sku IF NOT EXISTS FOR (p:Product) REQUIRE p.sku_id IS UNIQUE",
            "CREATE CONSTRAINT store_id IF NOT EXISTS FOR (s:Store) REQUIRE s.store_id IS UNIQUE",
            
            # Indexes for common query patterns
            "CREATE INDEX product_category IF NOT EXISTS FOR (p:Product) ON (p.category)",
            "CREATE INDEX product_brand IF NOT EXISTS FOR (p:Product) ON (p.brand)",
            "CREATE INDEX store_location IF NOT EXISTS FOR (s:Store) ON (s.location)",
            "CREATE INDEX store_region IF NOT EXISTS FOR (s:Store) ON (s.region)",
        ]
        
        try:
            with self._driver.session() as session:
                for query in schema_queries:
                    try:
                        session.run(query)
                    except Exception as e:
                        # Ignore "already exists" errors
                        if "already exists" not in str(e).lower():
                            logger.warning(f"Schema query warning: {e}")
            
            logger.info("✅ Schema created successfully")
            return True
        except Exception as e:
            logger.error(f"❌ Schema creation failed: {e}")
            return False
    
    # =========================================================================
    # Data Loading Operations
    # =========================================================================
    
    def load_products(self, products_df, batch_size: int = 1000) -> int:
        """
        Load products into Neo4j.
        
        Args:
            products_df: DataFrame with product data
            batch_size: Batch size for loading
            
        Returns:
            Number of products loaded
        """
        logger.info(f"📦 Loading {len(products_df)} products...")
        
        query = """
        UNWIND $batch AS row
        MERGE (p:Product {sku_id: row.sku_id})
        SET p.category = row.category,
            p.brand = row.brand,
            p.price = row.price
        """
        
        total_loaded = 0
        for i in range(0, len(products_df), batch_size):
            batch = products_df.iloc[i:i + batch_size].to_dict('records')
            try:
                with self._driver.session() as session:
                    session.run(query, batch=batch)
                    total_loaded += len(batch)
            except Exception as e:
                logger.error(f"Failed to load product batch: {e}")
        
        logger.info(f"✅ Loaded {total_loaded} products")
        return total_loaded
    
    def load_stores(self, stores_df) -> int:
        """
        Load stores into Neo4j.
        
        Args:
            stores_df: DataFrame with store data
            
        Returns:
            Number of stores loaded
        """
        logger.info(f"🏪 Loading {len(stores_df)} stores...")
        
        query = """
        UNWIND $batch AS row
        MERGE (s:Store {store_id: row.store_id})
        SET s.location = row.location,
            s.region = row.region,
            s.latitude = row.latitude,
            s.longitude = row.longitude
        """
        
        batch = stores_df.to_dict('records')
        try:
            with self._driver.session() as session:
                session.run(query, batch=batch)
            logger.info(f"✅ Loaded {len(batch)} stores")
            return len(batch)
        except Exception as e:
            logger.error(f"Failed to load stores: {e}")
            return 0
    
    
    def load_categories(self, products_df) -> int:
        """
        Load product categories as nodes.
        
        Args:
            products_df: DataFrame with product data including category
            
        Returns:
            Number of categories loaded
        """
        categories = products_df['category'].unique()
        logger.info(f"📂 Loading {len(categories)} categories...")
        
        query = """
        UNWIND $batch AS category_name
        MERGE (c:Category {name: category_name})
        """
        
        try:
            with self._driver.session() as session:
                session.run(query, batch=categories.tolist())
            logger.info(f"✅ Loaded {len(categories)} categories")
            return len(categories)
        except Exception as e:
            logger.error(f"Failed to load categories: {e}")
            return 0
    
    def load_cities(self, stores_df) -> int:
        """
        Load cities as nodes.
        
        Args:
            stores_df: DataFrame with store data including location
            
        Returns:
            Number of cities loaded
        """
        cities = stores_df['location'].unique()
        logger.info(f"🏙️ Loading {len(cities)} cities...")
        
        query = """
        UNWIND $batch AS city_name
        MERGE (c:City {name: city_name})
        """
        
        try:
            with self._driver.session() as session:
                session.run(query, batch=cities.tolist())
            logger.info(f"✅ Loaded {len(cities)} cities")
            return len(cities)
        except Exception as e:
            logger.error(f"Failed to load cities: {e}")
            return 0
    
    def create_belongs_to_relationships(self) -> int:
        """
        Create (Product)-[:BELONGS_TO]->(Category) relationships.
        
        Returns:
            Number of relationships created
        """
        logger.info("🔗 Creating BELONGS_TO relationships...")
        
        query = """
        MATCH (p:Product)
        WHERE p.category IS NOT NULL
        MERGE (c:Category {name: p.category})
        MERGE (p)-[:BELONGS_TO]->(c)
        RETURN count(*) as count
        """
        
        try:
            with self._driver.session() as session:
                result = session.run(query)
                count = result.single()['count']
            logger.info(f"✅ Created {count} BELONGS_TO relationships")
            return count
        except Exception as e:
            logger.error(f"Failed to create BELONGS_TO relationships: {e}")
            return 0
    
    def create_located_in_relationships(self) -> int:
        """
        Create (Store)-[:LOCATED_IN]->(City) relationships.
        
        Returns:
            Number of relationships created
        """
        logger.info("🔗 Creating LOCATED_IN relationships...")
        
        query = """
        MATCH (s:Store)
        WHERE s.location IS NOT NULL
        MERGE (c:City {name: s.location})
        MERGE (s)-[:LOCATED_IN]->(c)
        RETURN count(*) as count
        """
        
        try:
            with self._driver.session() as session:
                result = session.run(query)
                count = result.single()['count']
            logger.info(f"✅ Created {count} LOCATED_IN relationships")
            return count
        except Exception as e:
            logger.error(f"Failed to create LOCATED_IN relationships: {e}")
            return 0
    
    def load_aggregated_stocks(self, transactions_df, batch_size: int = 5000) -> int:
        """
        Load aggregated STOCKS relationships instead of individual transactions.
        This creates (Store)-[:STOCKS {total_units, avg_price}]->(Product) relationships.
        
        Args:
            transactions_df: DataFrame with transaction data
            batch_size: Batch size for loading
            
        Returns:
            Number of aggregated relationships created
        """
        logger.info(f"📊 Aggregating {len(transactions_df)} transactions into STOCKS relationships...")
        
        # Aggregate transactions by store and product
        import pandas as pd
        agg_data = transactions_df.groupby(['store_id', 'sku_id', 'product_id']).agg({
            'units_sold': 'sum',
            'list_price': 'mean',
            'discount_pct': 'mean'
        }).reset_index()
        
        # Rename product_id to match sku_id for consistency
        if 'product_id' in agg_data.columns:
            agg_data['sku_id'] = agg_data['product_id']
        
        # Convert to native Python types to avoid Neo4j driver issues with Numpy
        agg_data['units_sold'] = agg_data['units_sold'].astype(int)
        agg_data['list_price'] = agg_data['list_price'].astype(float)
        agg_data['discount_pct'] = agg_data['discount_pct'].astype(float)
        
        logger.info(f"📦 Aggregated into {len(agg_data)} unique Store-Product pairs")
        
        query = """
        UNWIND $batch AS row
        MATCH (s:Store {store_id: row.store_id})
        MATCH (p:Product {sku_id: row.sku_id})
        MERGE (s)-[r:STOCKS]->(p)
        SET r.total_units = row.units_sold,
            r.avg_price = row.list_price,
            r.avg_discount = row.discount_pct,
            r.strength = row.units_sold
        """
        
        total_loaded = 0
        for i in range(0, len(agg_data), batch_size):
            batch = agg_data.iloc[i:i + batch_size].to_dict('records')
            
            try:
                with self._driver.session() as session:
                    session.run(query, batch=batch)
                    total_loaded += len(batch)
                    
                if (i // batch_size) % 10 == 0:
                    logger.info(f"  Progress: {total_loaded}/{len(agg_data)} ({total_loaded/len(agg_data)*100:.1f}%)")
            except Exception as e:
                logger.error(f"Failed to load STOCKS batch: {e}")
        
        logger.info(f"✅ Created {total_loaded} aggregated STOCKS relationships")
        return total_loaded

    
    # =========================================================================
    # Temporal Dynamics & Time Series
    # =========================================================================

    def create_time_schema(self) -> bool:
        """Create constraints and indexes for temporal nodes."""
        logger.info("⏳ Creating temporal schema...")
        queries = [
            "CREATE CONSTRAINT time_period_id IF NOT EXISTS FOR (t:TimePeriod) REQUIRE t.period_id IS UNIQUE",
            "CREATE INDEX time_period_year IF NOT EXISTS FOR (t:TimePeriod) ON (t.year)",
            "CREATE INDEX time_period_date IF NOT EXISTS FOR (t:TimePeriod) ON (t.start_date)"
        ]
        
        try:
            with self._driver.session() as session:
                for query in queries:
                    session.run(query)
            logger.info("✅ Temporal schema created")
            return True
        except Exception as e:
            logger.error(f"❌ Temporal schema creation failed: {e}")
            return False

    def create_time_periods(self, start_date: str, end_date: str) -> int:
        """
        Create a linked list of TimePeriod nodes (Weeks).
        
        Args:
            start_date: Start date string (YYYY-MM-DD)
            end_date: End date string (YYYY-MM-DD)
            
        Returns:
            Number of periods created
        """
        logger.info(f"⏳ Creating time periods from {start_date} to {end_date}...")
        
        # Generator for weeks
        import pandas as pd
        dates = pd.date_range(start=start_date, end=end_date, freq='W-MON')
        periods = []
        
        for date in dates:
            year, week, _ = date.isocalendar()
            period_id = f"{year}-W{week:02d}"
            periods.append({
                'period_id': period_id,
                'year': year,
                'week': week,
                'start_date': date.strftime('%Y-%m-%d'),
                'season': self._get_season(date.month)
            })
            
        query = """
        UNWIND $batch AS row
        MERGE (t:TimePeriod {period_id: row.period_id})
        SET t.year = row.year,
            t.week = row.week,
            t.start_date = row.start_date,
            t.season = row.season
        """
        
        # Link periods query
        link_query = """
        MATCH (t:TimePeriod)
        WITH t ORDER BY t.period_id
        WITH collect(t) as periods
        FOREACH (i in range(0, size(periods)-2) |
            FOREACH (p1 in [periods[i]] |
                FOREACH (p2 in [periods[i+1]] |
                    MERGE (p1)-[:NEXT_PERIOD]->(p2)
                )
            )
        )
        """
        
        try:
            with self._driver.session() as session:
                # Create nodes
                session.run(query, batch=periods)
                # Create links
                session.run(link_query)
                
            logger.info(f"✅ Created {len(periods)} linked TimePeriod nodes")
            return len(periods)
        except Exception as e:
            logger.error(f"Failed to create time periods: {e}")
            return 0

    def _get_season(self, month: int) -> str:
        """Helper to determine season from month."""
        if month in [12, 1, 2]: return 'Winter'
        elif month in [3, 4, 5]: return 'Spring'
        elif month in [6, 7, 8]: return 'Summer'
        else: return 'Autumn'

    def load_weekly_sales_data(self, weekly_df, batch_size: int = 5000) -> int:
        """
        Load weekly sales data as relationships with temporal context.
        Creates: (Store)-[:SOLD_IN {week: '...'}]->(Product)
        
        Args:
            weekly_df: DataFrame with weekly aggregated data
            batch_size: Batch size
            
        Returns:
            Number of relationships created
        """
        logger.info(f"📈 Loading {len(weekly_df)} weekly sales records...")
        
        # Ensure data types
        weekly_df['period_id'] = weekly_df['period_id'].astype(str)
        weekly_df['year'] = weekly_df['year'].astype(int)
        
        query = """
        UNWIND $batch AS row
        MATCH (s:Store {store_id: row.store_id})
        MATCH (p:Product {sku_id: row.sku_id})
        MERGE (s)-[r:SOLD_IN_WEEK {period_id: row.period_id}]->(p)
        SET r.units = row.units_sold,
            r.avg_price = row.list_price,
            r.revenue = row.gross_sales,
            r.week = row.week,
            r.year = row.year
        """
        
        total_loaded = 0
        # Convert NaN to None/0 for Neo4j (fix: use fillna instead of pd.notnull)
        records = weekly_df.fillna(0).to_dict('records')
        
        for i in range(0, len(records), batch_size):
            batch = records[i:i + batch_size]
            try:
                with self._driver.session() as session:
                    session.run(query, batch=batch)
                    total_loaded += len(batch)
                    
                if (i // batch_size) % 5 == 0:
                    logger.info(f"  Progress: {total_loaded}/{len(records)} weekly records")
            except Exception as e:
                logger.error(f"Failed to load weekly sales batch: {e}")
                
        logger.info(f"✅ Created {total_loaded} SOLD_IN_WEEK relationships")
        return total_loaded

    # =========================================================================
    # Relationship Creation
    # =========================================================================
    
    def create_product_relationships(self) -> Dict[str, int]:
        """
        Create product relationships (complements, substitutes).
        
        Returns:
            Dictionary with relationship counts
        """
        logger.info("🔗 Creating product relationships...")
        
        # Create COMPLEMENTS relationships (products frequently bought together)
        complements_query = """
        MATCH (s:Store)-[:SOLD]->(p1:Product)
        MATCH (s)-[:SOLD]->(p2:Product)
        WHERE id(p1) < id(p2)
        WITH p1, p2, count(DISTINCT s) as co_occurrence
        WHERE co_occurrence >= 3
        MERGE (p1)-[r:COMPLEMENTS]->(p2)
        SET r.strength = co_occurrence
        RETURN count(r) as relationships_created
        """
        
        # Create SUBSTITUTES relationships (same category products)
        substitutes_query = """
        MATCH (p1:Product), (p2:Product)
        WHERE p1.category = p2.category 
        AND id(p1) < id(p2)
        AND p1.brand <> p2.brand
        MERGE (p1)-[r:SUBSTITUTES]->(p2)
        RETURN count(r) as relationships_created
        """
        
        results = {'complements': 0, 'substitutes': 0}
        
        try:
            with self._driver.session() as session:
                # Complements
                result = session.run(complements_query)
                results['complements'] = result.single()['relationships_created']
                
                # Substitutes
                result = session.run(substitutes_query)
                results['substitutes'] = result.single()['relationships_created']
            
            logger.info(f"✅ Created {results['complements']} COMPLEMENTS, {results['substitutes']} SUBSTITUTES")
        except Exception as e:
            logger.error(f"Failed to create product relationships: {e}")
        
        return results
    
    def create_store_relationships(self) -> Dict[str, int]:
        """
        Create store relationships (nearby stores, same region).
        
        Returns:
            Dictionary with relationship counts
        """
        logger.info("🏪 Creating store relationships...")
        
        # Create NEARBY relationships (stores in same location)
        nearby_query = """
        MATCH (s1:Store), (s2:Store)
        WHERE s1.location = s2.location 
        AND id(s1) < id(s2)
        MERGE (s1)-[r:NEARBY]->(s2)
        RETURN count(r) as relationships_created
        """
        
        # Create IN_REGION relationships
        region_query = """
        MATCH (s1:Store), (s2:Store)
        WHERE s1.region = s2.region 
        AND id(s1) < id(s2)
        AND s1.location <> s2.location
        MERGE (s1)-[r:IN_REGION]->(s2)
        RETURN count(r) as relationships_created
        """
        
        results = {'nearby': 0, 'in_region': 0}
        
        try:
            with self._driver.session() as session:
                result = session.run(nearby_query)
                results['nearby'] = result.single()['relationships_created']
                
                result = session.run(region_query)
                results['in_region'] = result.single()['relationships_created']
            
            logger.info(f"✅ Created {results['nearby']} NEARBY, {results['in_region']} IN_REGION")
        except Exception as e:
            logger.error(f"Failed to create store relationships: {e}")
        
        return results

    def create_demand_spillover_relationships(self) -> int:
        """
        Create DEMAND_SPILLOVER relationships based on COMPLEMENTS.
        Rule: If products are complements, demand spills over with a coefficient
        based on relationship strength.
        
        Returns:
            Number of relationships created
        """
        logger.info("🌊 Creating DEMAND_SPILLOVER relationships...")
        
        query = """
        MATCH (p1:Product)-[r:COMPLEMENTS]->(p2:Product)
        WHERE r.strength > 5  // Threshold for significant relationship
        
        // Calculate spillover coefficient (normalize strength to 0-1 range approx)
        // Assuming max strength might be around 100 based on transaction counts
        WITH p1, p2, r, 
             CASE 
                WHEN r.strength > 100 THEN 0.5 
                ELSE r.strength / 200.0 
             END as spillover
             
        MERGE (p1)-[ds:DEMAND_SPILLOVER]->(p2)
        SET ds.coefficient = spillover,
            ds.lag_weeks = 0, // Immediate spillover assumed for cross-sell
            ds.type = 'complementary'
            
        RETURN count(ds) as count
        """
        
        try:
            with self._driver.session() as session:
                result = session.run(query)
                count = result.single()['count']
            logger.info(f"✅ Created {count} DEMAND_SPILLOVER relationships")
            return count
        except Exception as e:
            logger.error(f"Failed to create DEMAND_SPILLOVER relationships: {e}")
            return 0
    
    # =========================================================================
    # Analytics Queries
    # =========================================================================
    
    def get_product_recommendations(self, product_id: str, limit: int = 5) -> List[Dict]:
        """Get product recommendations based on co-purchase patterns."""
        query = """
        MATCH (p1:Product {sku_id: $product_id})-[r:COMPLEMENTS]-(p2:Product)
        RETURN p2.sku_id as recommended_sku,
               p2.category as category,
               p2.brand as brand,
               r.strength as strength
        ORDER BY r.strength DESC
        LIMIT $limit
        """
        return self._execute_with_retry(query, {'product_id': product_id, 'limit': limit})
    
    def get_store_network(self, store_id: str, max_distance_km: int = 100) -> List[Dict]:
        """Get nearby stores for a given store."""
        query = """
        MATCH (s1:Store {store_id: $store_id})-[r:NEARBY|IN_REGION]-(s2:Store)
        RETURN s2.store_id as store_id,
               s2.location as location,
               s2.region as region,
               type(r) as relationship_type
        LIMIT 20
        """
        return self._execute_with_retry(query, {'store_id': store_id})
    
    def get_database_stats(self) -> Dict[str, Any]:
        """Get database statistics."""
        stats = {
            'total_nodes': 0,
            'total_relationships': 0,
            'nodes_by_label': {},
            'relationships_by_type': {}
        }
        
        try:
            with self._driver.session() as session:
                # Total nodes
                result = session.run("MATCH (n) RETURN count(n) as count")
                stats['total_nodes'] = result.single()['count']
                
                # Total relationships
                result = session.run("MATCH ()-[r]->() RETURN count(r) as count")
                stats['total_relationships'] = result.single()['count']
                
                # Nodes by label
                result = session.run("MATCH (n) RETURN labels(n)[0] as label, count(n) as count")
                for record in result:
                    stats['nodes_by_label'][record['label']] = record['count']
                
                # Relationships by type
                result = session.run("MATCH ()-[r]->() RETURN type(r) as type, count(r) as count")
                for record in result:
                    stats['relationships_by_type'][record['type']] = record['count']
                    
        except Exception as e:
            logger.error(f"Failed to get database stats: {e}")
        
        return stats
    
    def clear_database(self) -> bool:
        """Clear all data from database. WARNING: Destructive!"""
        logger.warning("⚠️ Clearing all data from Neo4j database...")
        
        try:
            with self._driver.session() as session:
                session.run("MATCH (n) DETACH DELETE n")
            logger.info("✅ Database cleared")
            return True
        except Exception as e:
            logger.error(f"Failed to clear database: {e}")
            return False
