# Neo4j Graph Database Integration Guide
## FMCG Demand Forecasting Project

This guide provides comprehensive documentation for the Neo4j graph database integration in the Datastorm FMCG demand forecasting project.

## Table of Contents

1. [Overview](#overview)
2. [Architecture](#architecture)
3. [Setup Instructions](#setup-instructions)
4. [Graph Schema](#graph-schema)
5. [ETL Pipeline](#etl-pipeline)
6. [Query Examples](#query-examples)
7. [Performance Tuning](#performance-tuning)
8. [Troubleshooting](#troubleshooting)
9. [API Reference](#api-reference)

## Overview

The Neo4j integration transforms traditional tabular FMCG sales data into a graph database structure optimized for relationship-based analytics and demand forecasting. This enables advanced analytics like:

- **Product Recommendations**: Find complementary and substitute products
- **Demand Propagation**: Analyze how demand for one product affects related products
- **Store Network Analysis**: Understand store relationships and regional patterns
- **Supply Chain Optimization**: Analyze supplier relationships and lead times
- **Seasonal Pattern Discovery**: Advanced temporal relationship analysis

## Architecture

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   FMCG Data     │───▶│   ETL Pipeline   │───▶│   Neo4j Graph   │
│   (Parquet)     │    │   (Python)       │    │   (Graph DB)    │
└─────────────────┘    └──────────────────┘    └─────────────────┘
                              │
                              ▼
                       ┌──────────────────┐
                       │   Analytics      │
                       │   Queries        │
                       └──────────────────┘
```

### Components

- **Neo4jManager**: Production-ready connection and data management
- **FMCGNeo4jLoader**: ETL pipeline for data transformation
- **Neo4jQueries**: Pre-built Cypher queries for common analytics
- **Docker Compose**: Containerized Neo4j deployment

## Setup Instructions

### Prerequisites

- Docker and Docker Compose
- Python 3.8+
- 4GB+ available RAM
- 10GB+ available disk space
- Neo4j Python driver: `pip install neo4j==5.15.0`
- Optional: `pip install py2neo==2021.2.3`

### 1. Start Neo4j Container

```bash
# Navigate to project root
cd datastorm/smartgrocy

# Start Neo4j with optimized configuration
docker-compose up neo4j -d

# Wait for health check to pass (may take 30-60 seconds)
docker-compose ps

# Monitor startup logs
docker-compose logs -f neo4j
```

### 2. Verify Installation

```bash
# Check container status (should show 'healthy')
docker-compose ps

# Test connection with cypher-shell
docker-compose exec neo4j cypher-shell -u neo4j -p datastorm2025 "MATCH () RETURN count(*) limit 1;"

# Access Neo4j Browser
open http://localhost:7474

# Login credentials:
# Username: neo4j
# Password: datastorm2025
```

### 3. Load Data

#### Option A: Via Pipeline (Recommended)

```bash
# Run full pipeline with Neo4j loading (development mode)
python pipeline.py full --config development

# Skip Neo4j loading if needed
python pipeline.py full --config development --skip-neo4j

# Production pipeline (Neo4j required)
python pipeline.py full --config production

# Run only Neo4j loading
python -c "
from src.database.neo4j_manager import Neo4jManager
neo4j = Neo4jManager()
# Load your data...
"
```

#### Option B: Via ETL Script (Advanced)

```bash
# Load master table (preferred for full dataset)
python scripts/etl/load_to_neo4j.py --input data/3_features/master_table_cleaned.parquet

# Load cleaned data (fallback)
python scripts/etl/load_to_neo4j.py --input data/2_cleaned/fmcg_sales_3years_1M_cleaned.parquet

# Load with sample size for testing (development)
python scripts/etl/load_to_neo4j.py --input data/3_features/master_table_cleaned.parquet --sample 10000 --batch-size 500

# Custom connection settings
python scripts/etl/load_to_neo4j.py --input data.parquet --uri bolt://localhost:7687 --username neo4j --password datastorm2025

# Clear database before loading (destructive)
python scripts/etl/load_to_neo4j.py --input data.parquet --clear-db
```

### 4. Test Implementation

```bash
# Test Neo4j container startup
docker-compose up neo4j -d
sleep 30
docker-compose ps  # Should show 'healthy'

# Load test data
python scripts/etl/load_to_neo4j.py --input data/3_features/master_table_cleaned.parquet --sample 1000

# Test queries
python -c "
from src.database.neo4j_manager import Neo4jManager
neo4j = Neo4jManager('bolt://localhost:7687', 'neo4j', 'datastorm2025')
print('Connection test:', neo4j.verify_connectivity())
print('Product recommendations:', neo4j.get_product_recommendations('some_product_id', limit=5))
"
```

### 5. Run Analytics Queries

```python
from src.database.neo4j_manager import Neo4jManager
from src.database.neo4j_queries import Neo4jQueries

# Connect to Neo4j
neo4j = Neo4jManager()

# Get product recommendations
recommendations = neo4j.get_product_recommendations('PRODUCT_123')

# Run analytical queries
query = Neo4jQueries.analyze_category_performance()
results = neo4j._execute_with_retry(query)
```

## Graph Schema

### Node Types

#### Product Node
```cypher
(:Product {
  product_id: "P001",
  sku_id: "SKU001",
  category: "Beverages",
  subcategory: "Soft Drinks",
  brand: "Coca-Cola",
  price: 1.99
})
```

#### Store Node
```cypher
(:Store {
  store_id: "S001",
  location: "New York",
  region: "Northeast",
  latitude: 40.7128,
  longitude: -74.0060
})
```

#### Date Node
```cypher
(:Date {
  date: date('2023-01-01'),
  year: 2023,
  month: 1,
  day: 1,
  day_of_week: 6,
  is_holiday: false
})
```

#### Category Node
```cypher
(:Category {
  category_name: "Beverages",
  level: 1
})
```

#### Supplier Node
```cypher
(:Supplier {
  supplier_id: "SUP001",
  lead_time_days: 7
})
```

### Relationship Types

#### Sales Relationships
```cypher
(store:Store)-[:SOLD_AT {
  date: date('2023-01-01'),
  units_sold: 100,
  price: 1.99,
  discount_pct: 0.1,
  promo_flag: true
}]->(product:Product)
```

#### Product Relationships
```cypher
// Complementary products
(product1:Product)-[:COMPLEMENTS {
  strength: 0.85
}]->(product2:Product)

// Substitute products
(product1:Product)-[:SUBSTITUTES]->(product2:Product)
```

#### Store Relationships
```cypher
// Nearby stores
(store1:Store)-[:NEARBY {
  distance_km: 45.2
}]->(store2:Store)

// Regional grouping
(store:Store)-[:IN_REGION]->(region:Region)
```

#### Supply Chain Relationships
```cypher
(product:Product)-[:SUPPLIED_BY {
  lead_time_days: 5
}]->(supplier:Supplier)
```

## ETL Pipeline

### Data Flow

```
Raw Data → Validation → Entity Extraction → Relationship Creation → Graph Loading
```

### ETL Steps

1. **Data Validation**: Check required columns and data types
2. **Entity Extraction**: Extract unique products, stores, suppliers
3. **Schema Creation**: Create constraints and indices
4. **Batch Loading**: Load entities in optimized batches
5. **Relationship Creation**: Calculate and create product/store relationships
6. **Validation**: Verify data integrity

### Configuration Options

```python
# ETL Configuration
etl_config = {
    'batch_size': 1000,           # Records per batch
    'sample_size': 50000,         # Development sample size
    'max_retries': 3,             # Connection retry attempts
    'relationship_threshold': 0.7 # Correlation threshold for complements
}
```

## Query Examples

### Basic Analytics

#### Find Top Selling Products by Category
```cypher
MATCH (p:Product)-[:BELONGS_TO]->(c:Category)
MATCH (s:Store)-[r:SOLD_AT]->(p)
RETURN c.category_name,
       p.product_id,
       sum(r.units_sold) as total_units,
       sum(r.price * r.units_sold) as total_revenue
ORDER BY total_revenue DESC
LIMIT 10
```

#### Analyze Seasonal Demand Patterns
```cypher
MATCH (s:Store)-[r:SOLD_AT]->(p:Product {product_id: 'P001'})
RETURN r.month,
       avg(r.units_sold) as avg_monthly_demand,
       stdev(r.units_sold) as demand_variability,
       count(r) as transaction_count
ORDER BY r.month
```

#### Find Store Network
```cypher
MATCH (s1:Store {store_id: 'S001'})-[r:NEARBY]->(s2:Store)
WHERE r.distance_km <= 50
RETURN s2.store_id, s2.location, r.distance_km
ORDER BY r.distance_km
```

### Advanced Analytics

#### Demand Propagation Analysis
```cypher
MATCH path = (p1:Product {product_id: 'BEVERAGE_001'})
                    -[:COMPLEMENTS*1..3]->(p2:Product)
WHERE p1 <> p2
RETURN p2.product_id,
       p2.category,
       min(length(path)) as shortest_path,
       count(path) as connection_strength
ORDER BY shortest_path, connection_strength DESC
```

#### Price Elasticity Analysis
```cypher
MATCH (s:Store)-[r:SOLD_AT]->(p:Product)
WITH r.price as price,
     avg(r.units_sold) as avg_demand,
     count(r) as transactions
WHERE transactions >= 10
RETURN price,
       avg_demand,
       transactions,
       (avg_demand - lag(avg_demand) OVER (ORDER BY price)) /
       (price - lag(price) OVER (ORDER BY price)) as price_elasticity
ORDER BY price
```

#### Optimal Inventory Levels
```cypher
MATCH (s:Store)-[r:SOLD_AT]->(p:Product)
WITH p.product_id as product_id,
     collect(r.units_sold) as demand_values
WHERE size(demand_values) >= 30
WITH product_id,
     avg(demand_values) as avg_demand,
     stdev(demand_values) as demand_std
RETURN product_id,
       avg_demand,
       demand_std,
       avg_demand + (demand_std * 1.96) as safety_stock_95pct,
       avg_demand + (demand_std * 2.58) as safety_stock_99pct
ORDER BY safety_stock_95pct DESC
```

### Using Query Templates

```python
from src.database.neo4j_queries import Neo4jQueries, get_query_templates

# Get available query templates
templates = get_query_templates()

# Use specific query
complements_query = Neo4jQueries.get_complementary_products("BEVERAGE_001")
substitutes_query = Neo4jQueries.get_substitute_products("BEVERAGE_001")

# Execute queries
neo4j = Neo4jManager()
results = neo4j._execute_with_retry(complements_query, {"product_id": "BEVERAGE_001"})
```

## Performance Tuning

### Memory Configuration

```yaml
# docker-compose.yml
environment:
  - NEO4J_dbms_memory_heap_initial__size=512m
  - NEO4J_dbms_memory_heap_max__size=2g
  - NEO4J_dbms_memory_pagecache_size=1g
```

### Index Optimization

```cypher
// Essential indices for FMCG analytics
CREATE INDEX product_category_idx FOR (p:Product) ON (p.category);
CREATE INDEX product_brand_idx FOR (p:Product) ON (p.brand);
CREATE INDEX store_region_idx FOR (s:Store) ON (s.region);
CREATE INDEX sales_date_store_idx FOR ()-[r:SOLD_AT]-() ON (r.date, r.store_id);
CREATE INDEX sales_product_store_idx FOR ()-[r:SOLD_AT]-() ON (r.product_id, r.store_id);
```

### Batch Processing Optimization

```python
# Optimal batch sizes
batch_config = {
    'products': 1000,
    'stores': 500,
    'transactions': 5000,  # Smaller for relationships
    'relationships': 1000
}
```

### Query Optimization

```cypher
// Use PROFILE to analyze query performance
PROFILE MATCH (p:Product)-[r:SOLD_AT]->(s:Store)
WHERE r.date >= date('2023-01-01')
RETURN count(r)

// Use indexes effectively
MATCH (p:Product {category: 'Beverages'})
USING INDEX p:Product(category)
RETURN p.product_id
```

## Troubleshooting

### Common Issues

#### Connection Problems

**Issue**: Cannot connect to Neo4j
```bash
# Check container status
docker-compose ps

# Check logs
docker-compose logs neo4j

# Verify port availability
netstat -an | grep 7687
```

**Solution**:
```bash
# Restart container
docker-compose restart neo4j

# Check resource usage
docker stats

# Verify credentials in docker-compose.yml
```

#### Memory Issues

**Issue**: Neo4j runs out of memory
```bash
# Check memory usage
docker stats

# View Neo4j logs
docker-compose logs neo4j | grep memory
```

**Solution**:
```yaml
# Increase memory in docker-compose.yml
environment:
  - NEO4J_dbms_memory_heap_max__size=4g
  - NEO4J_dbms_memory_pagecache_size=2g
```

#### Data Loading Failures

**Issue**: ETL pipeline fails during data loading
```bash
# Check data format
python -c "import pandas as pd; df = pd.read_parquet('data/2_cleaned/fmcg_sales_cleaned.parquet'); print(df.dtypes)"

# Validate data
python -c "
from scripts.etl.load_to_neo4j import FMCGNeo4jLoader
loader = FMCGNeo4jLoader()
df = loader._load_and_prepare_data('data/2_cleaned/fmcg_sales_cleaned.parquet')
print(f'Validation result: {len(df)} rows')
"
```

**Solution**:
```python
# Clean data before loading
df = df.dropna(subset=['date', 'store_id', 'sku_id'])
df['date'] = pd.to_datetime(df['date'])
df.to_parquet('cleaned_data.parquet')
```

#### Query Performance Issues

**Issue**: Queries are slow
```cypher
// Profile slow queries
PROFILE MATCH (p:Product)-[r:SOLD_AT]->(s:Store)
RETURN count(r)

// Check if indices are being used
EXPLAIN MATCH (p:Product {category: 'Beverages'})
RETURN p.product_id
```

**Solution**:
```cypher
// Create missing indices
CREATE INDEX product_category_idx FOR (p:Product) ON (p.category);
CREATE INDEX sales_date_idx FOR ()-[r:SOLD_AT]-() ON (r.date);
```

### Debug Mode

Enable debug logging:
```python
import logging
logging.basicConfig(level=logging.DEBUG)

# Run with debug output
neo4j = Neo4jManager()
neo4j.logger.setLevel(logging.DEBUG)
```

### Health Checks

```python
# Check Neo4j health
from src.database.neo4j_manager import Neo4jManager

neo4j = Neo4jManager()
print(f"Connected: {neo4j.is_connected}")
print(f"Stats: {neo4j.get_database_stats()}")

# Test basic operations
try:
    neo4j.verify_connectivity()
    print("✅ Neo4j is healthy")
except Exception as e:
    print(f"❌ Health check failed: {e}")
```

## API Reference

### Neo4jManager

#### Constructor
```python
Neo4jManager(
    uri="bolt://localhost:7687",
    username="neo4j",
    password="datastorm2025",
    max_connection_lifetime=3600,
    max_retry_attempts=3,
    retry_delay=1.0
)
```

#### Core Methods

**Connection Management:**
- `verify_connectivity() -> bool`: Test database connection
- `close()`: Close database connection

**Schema Operations:**
- `create_schema() -> None`: Create constraints and indices

**Data Loading:**
- `load_products(products_df, batch_size=1000) -> int`: Load product nodes
- `load_stores(stores_df) -> int`: Load store nodes
- `load_transactions(transactions_df, batch_size=1000) -> int`: Load sales relationships

**Relationship Creation:**
- `create_product_relationships() -> Dict[str, int]`: Create product relationships
- `create_store_relationships() -> Dict[str, int]`: Create store relationships

**Analytics:**
- `get_product_recommendations(product_id, limit=5) -> List[Dict]`: Get complementary products
- `get_store_network(store_id, max_distance_km=100) -> List[Dict]`: Get nearby stores
- `analyze_demand_propagation(product_id, max_depth=3) -> Dict`: Analyze demand propagation

**Utilities:**
- `get_database_stats() -> Dict`: Get database statistics
- `clear_database() -> bool`: Clear all data (destructive)

### Neo4jQueries

Static methods for Cypher query generation:

- `get_complementary_products(product_id) -> str`
- `get_substitute_products(product_id) -> str`
- `get_store_network(store_id, max_distance) -> str`
- `analyze_category_performance() -> str`
- `find_demand_propagation_chains(product_id, max_depth) -> str`
- And many more...

### FMCGNeo4jLoader

ETL pipeline class:

```python
loader = FMCGNeo4jLoader(
    uri="bolt://localhost:7687",
    username="neo4j",
    password="datastorm2025",
    batch_size=1000
)

success = loader.load_data('data.parquet', sample_size=10000)
```

## Best Practices

### Data Management

1. **Use Appropriate Batch Sizes**: Balance memory usage with transaction overhead
2. **Validate Data Before Loading**: Clean data prevents ETL failures
3. **Monitor Memory Usage**: Neo4j performance depends on available RAM
4. **Create Indices Strategically**: Index frequently queried properties

### Query Optimization

1. **Use EXPLAIN/PROFILE**: Analyze query execution plans
2. **Leverage Indices**: Ensure queries use available indices
3. **Batch Large Operations**: Break complex queries into smaller operations
4. **Cache Results**: Consider caching for frequently accessed data

### Production Deployment

1. **Resource Allocation**: Allocate sufficient CPU, memory, and disk
2. **Backup Strategy**: Regular database backups
3. **Monitoring**: Track performance metrics and query patterns
4. **Security**: Use strong passwords and network security

## Conclusion

This Neo4j integration provides a powerful foundation for relationship-based FMCG analytics. The graph structure enables advanced demand forecasting capabilities that traditional relational databases cannot easily support.

For questions or issues, refer to the troubleshooting section or check the project documentation.