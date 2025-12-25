"""
Pre-built Cypher Queries for FMCG Analytics
===========================================

Repository of useful Cypher queries for common FMCG demand forecasting analytics.
Organized by use case for easy reference and reuse.
"""

from typing import Dict, Any, List
import logging

logger = logging.getLogger(__name__)


class Neo4jQueries:
    """Repository of useful Cypher queries for FMCG forecasting analytics"""

    @staticmethod
    def get_complementary_products(product_id: str) -> str:
        """
        Find products frequently bought together (complements).

        Args:
            product_id: Product ID to find complements for

        Returns:
            Cypher query string
        """
        return """
        MATCH (p1:Product {product_id: $product_id})-[r:COMPLEMENTS]-(p2:Product)
        RETURN p2.product_id as product_id,
               p2.category as category,
               p2.subcategory as subcategory,
               p2.brand as brand,
               p2.price as price,
               r.strength as co_occurrence_strength
        ORDER BY r.strength DESC
        LIMIT 10
        """

    @staticmethod
    def get_substitute_products(product_id: str) -> str:
        """
        Find substitute products in the same category.

        Args:
            product_id: Product ID to find substitutes for

        Returns:
            Cypher query string
        """
        return """
        MATCH (p1:Product {product_id: $product_id})-[:SUBSTITUTES]-(p2:Product)
        RETURN p2.product_id as product_id,
               p2.category as category,
               p2.subcategory as subcategory,
               p2.brand as brand,
               p2.price as price
        ORDER BY p2.price ASC
        LIMIT 10
        """

    @staticmethod
    def get_store_network(store_id: str, max_distance: float = 100.0) -> str:
        """
        Get stores within specified distance.

        Args:
            store_id: Store ID to find nearby stores for
            max_distance: Maximum distance in kilometers

        Returns:
            Cypher query string
        """
        return f"""
        MATCH (s1:Store {{store_id: $store_id}})-[r:NEARBY]-(s2:Store)
        WHERE r.distance_km <= {max_distance}
        RETURN s2.store_id as store_id,
               s2.location as location,
               s2.region as region,
               r.distance_km as distance_km,
               s2.latitude as latitude,
               s2.longitude as longitude
        ORDER BY r.distance_km ASC
        """

    @staticmethod
    def analyze_category_performance() -> str:
        """
        Analyze sales performance by product category.

        Returns:
            Cypher query string
        """
        return """
        MATCH (p:Product)-[:BELONGS_TO]->(c:Category)
        MATCH (s:Store)-[r:SOLD_AT]->(p)
        RETURN c.category_name as category,
               count(r) as total_transactions,
               sum(r.units_sold) as total_units_sold,
               avg(r.units_sold) as avg_units_per_transaction,
               sum(r.price * r.units_sold) as total_revenue,
               avg(r.price) as avg_price,
               count(DISTINCT p.product_id) as unique_products,
               count(DISTINCT s.store_id) as stores_selling
        ORDER BY total_revenue DESC
        """

    @staticmethod
    def find_demand_propagation_chains(product_id: str, max_depth: int = 3) -> str:
        """
        Find demand propagation chains through the product network.

        Args:
            product_id: Starting product ID
            max_depth: Maximum chain length

        Returns:
            Cypher query string
        """
        return f"""
        MATCH path = (p1:Product {{product_id: $product_id}})-[:COMPLEMENTS*{1 if max_depth == 1 else f"1..{max_depth}"}]->(p2:Product)
        WHERE p1 <> p2
        WITH p2, min(length(path)) as shortest_path_length, collect(path) as paths
        RETURN p2.product_id as product_id,
               p2.category as category,
               shortest_path_length,
               size(paths) as number_of_paths
        ORDER BY shortest_path_length ASC, number_of_paths DESC
        LIMIT 20
        """

    @staticmethod
    def get_seasonal_demand_patterns(product_id: str = None) -> str:
        """
        Analyze seasonal demand patterns by month/week.

        Args:
            product_id: Optional product ID filter

        Returns:
            Cypher query string
        """
        product_filter = f"MATCH (p:Product {{product_id: '{product_id}'}})" if product_id else "MATCH (p:Product)"
        return f"""
        {product_filter}
        MATCH (s:Store)-[r:SOLD_AT]->(p)
        RETURN r.month as month,
               r.year as year,
               sum(r.units_sold) as total_units,
               avg(r.units_sold) as avg_units_per_transaction,
               count(r) as transaction_count,
               count(DISTINCT s.store_id) as stores_count
        ORDER BY r.year, r.month
        """

    @staticmethod
    def analyze_price_elasticity(product_id: str = None) -> str:
        """
        Analyze how price changes affect demand.

        Args:
            product_id: Optional product ID filter

        Returns:
            Cypher query string
        """
        product_filter = f"MATCH (p:Product {{product_id: '{product_id}'}})" if product_id else "MATCH (p:Product)"
        return f"""
        {product_filter}
        MATCH (s:Store)-[r:SOLD_AT]->(p)
        WITH r.price as price,
             avg(r.units_sold) as avg_demand,
             count(r) as transaction_count
        WHERE transaction_count >= 5
        RETURN price,
               avg_demand,
               transaction_count
        ORDER BY price ASC
        """

    @staticmethod
    def get_promotional_impact_analysis() -> str:
        """
        Analyze the impact of promotions on sales.

        Returns:
            Cypher query string
        """
        return """
        MATCH (s:Store)-[r:SOLD_AT]->(p:Product)
        RETURN r.promo_flag as on_promotion,
               count(r) as transaction_count,
               sum(r.units_sold) as total_units,
               avg(r.units_sold) as avg_units_per_transaction,
               sum(r.price * r.units_sold) as total_revenue,
               avg(r.price) as avg_price,
               avg(r.discount_pct) as avg_discount
        ORDER BY on_promotion DESC
        """

    @staticmethod
    def find_high_demand_stores(product_id: str, limit: int = 10) -> str:
        """
        Find stores with highest demand for a specific product.

        Args:
            product_id: Product ID to analyze
            limit: Maximum number of stores to return

        Returns:
            Cypher query string
        """
        return f"""
        MATCH (s:Store)-[r:SOLD_AT]->(p:Product {{product_id: $product_id}})
        RETURN s.store_id as store_id,
               s.location as location,
               s.region as region,
               sum(r.units_sold) as total_units_sold,
               avg(r.units_sold) as avg_units_per_transaction,
               count(r) as transaction_count,
               sum(r.price * r.units_sold) as total_revenue
        ORDER BY total_units_sold DESC
        LIMIT {limit}
        """

    @staticmethod
    def analyze_supply_chain_efficiency() -> str:
        """
        Analyze supply chain efficiency by supplier lead times and sales.

        Returns:
            Cypher query string
        """
        return """
        MATCH (p:Product)-[sup:SUPPLIED_BY]->(s:Supplier)
        MATCH (store:Store)-[r:SOLD_AT]->(p)
        RETURN s.supplier_id as supplier_id,
               sup.lead_time_days as lead_time_days,
               count(DISTINCT p.product_id) as products_supplied,
               sum(r.units_sold) as total_units_sold,
               avg(r.units_sold) as avg_demand,
               count(r) as total_transactions
        ORDER BY total_units_sold DESC
        """

    @staticmethod
    def get_regional_demand_comparison() -> str:
        """
        Compare demand patterns across regions.

        Returns:
            Cypher query string
        """
        return """
        MATCH (s:Store)-[r:SOLD_AT]->(p:Product)
        MATCH (s)-[:IN_REGION]->(reg:Region)
        RETURN reg.name as region,
               count(DISTINCT s.store_id) as store_count,
               count(DISTINCT p.product_id) as product_count,
               sum(r.units_sold) as total_units_sold,
               avg(r.units_sold) as avg_units_per_transaction,
               sum(r.price * r.units_sold) as total_revenue,
               count(r) as transaction_count
        ORDER BY total_revenue DESC
        """

    @staticmethod
    def find_product_clusters_by_demand_pattern() -> str:
        """
        Find clusters of products with similar demand patterns.

        Returns:
            Cypher query string
        """
        return """
        MATCH (p1:Product)<-[r1:SOLD_AT]-(s:Store)-[r2:SOLD_AT]->(p2:Product)
        WHERE p1.product_id < p2.product_id
          AND r1.date = r2.date
        WITH p1, p2,
             collect(r1.units_sold) as p1_demand,
             collect(r2.units_sold) as p2_demand
        WHERE size(p1_demand) >= 10
        WITH p1, p2,
             avg(p1_demand) as p1_avg_demand,
             stdev(p1_demand) as p1_demand_std,
             avg(p2_demand) as p2_avg_demand,
             stdev(p2_demand) as p2_demand_std
        WHERE p1_demand_std > 0 AND p2_demand_std > 0
        WITH p1, p2,
             abs(p1_avg_demand - p2_avg_demand) / ((p1_demand_std + p2_demand_std)/2) as demand_similarity
        WHERE demand_similarity < 0.5
        RETURN p1.product_id as product_1,
               p1.category as category_1,
               p2.product_id as product_2,
               p2.category as category_2,
               demand_similarity
        ORDER BY demand_similarity ASC
        LIMIT 20
        """

    @staticmethod
    def analyze_store_performance_comparison() -> str:
        """
        Compare performance across stores with similar characteristics.

        Returns:
            Cypher query string
        """
        return """
        MATCH (s:Store)-[r:SOLD_AT]->(p:Product)
        WITH s,
             sum(r.units_sold) as total_units,
             sum(r.price * r.units_sold) as total_revenue,
             count(r) as transaction_count,
             count(DISTINCT p.product_id) as unique_products
        RETURN s.store_id as store_id,
               s.location as location,
               s.region as region,
               total_units,
               total_revenue,
               transaction_count,
               unique_products,
               total_revenue / transaction_count as avg_transaction_value,
               total_units / transaction_count as avg_units_per_transaction
        ORDER BY total_revenue DESC
        """

    @staticmethod
    def get_demand_forecast_accuracy_baseline() -> str:
        """
        Calculate baseline forecast accuracy using naive methods.

        Returns:
            Cypher query string
        """
        return """
        MATCH (s:Store)-[r:SOLD_AT]->(p:Product)
        WITH p, s, r.date as date, sum(r.units_sold) as daily_demand
        ORDER BY p.product_id, s.store_id, date
        WITH p, s,
             collect({date: date, demand: daily_demand}) as demand_history
        WHERE size(demand_history) >= 7
        UNWIND range(1, size(demand_history) - 1) as i
        WITH p, s,
             demand_history[i] as current,
             demand_history[i-1] as previous
        RETURN p.product_id as product_id,
               s.store_id as store_id,
               current.date as forecast_date,
               previous.demand as naive_forecast,
               current.demand as actual_demand,
               abs(previous.demand - current.demand) as absolute_error,
               abs(previous.demand - current.demand) / nullif(previous.demand, 0) * 100 as percentage_error
        ORDER BY forecast_date DESC
        LIMIT 1000
        """

    @staticmethod
    def find_optimal_inventory_levels() -> str:
        """
        Analyze optimal inventory levels based on demand patterns.

        Returns:
            Cypher query string
        """
        return """
        MATCH (s:Store)-[r:SOLD_AT]->(p:Product)
        WITH p.product_id as product_id,
             s.store_id as store_id,
             collect(r.units_sold) as demand_values
        WHERE size(demand_values) >= 30
        WITH product_id, store_id, demand_values,
             avg(demand_values) as avg_demand,
             stdev(demand_values) as demand_std
        WHERE demand_std > 0
        RETURN product_id,
               store_id,
               avg_demand,
               demand_std,
               avg_demand + (demand_std * 1.96) as safety_stock_95pct,
               avg_demand + (demand_std * 2.58) as safety_stock_99pct,
               avg_demand * 7 as weekly_inventory_target,
               avg_demand * 30 as monthly_inventory_target
        ORDER BY safety_stock_95pct DESC
        LIMIT 50
        """


# Convenience functions for common queries
def get_query_templates() -> Dict[str, Dict[str, Any]]:
    """
    Get all available query templates with descriptions.

    Returns:
        Dictionary of query templates with metadata
    """
    return {
        'complementary_products': {
            'description': 'Find products frequently bought together',
            'function': Neo4jQueries.get_complementary_products,
            'parameters': ['product_id'],
            'returns': ['product_id', 'category', 'price', 'co_occurrence_strength']
        },
        'substitute_products': {
            'description': 'Find substitute products in same category',
            'function': Neo4jQueries.get_substitute_products,
            'parameters': ['product_id'],
            'returns': ['product_id', 'category', 'brand', 'price']
        },
        'store_network': {
            'description': 'Get nearby stores within distance',
            'function': Neo4jQueries.get_store_network,
            'parameters': ['store_id', 'max_distance'],
            'returns': ['store_id', 'location', 'distance_km']
        },
        'category_performance': {
            'description': 'Analyze sales by product category',
            'function': Neo4jQueries.analyze_category_performance,
            'parameters': [],
            'returns': ['category', 'total_transactions', 'total_revenue']
        },
        'demand_propagation': {
            'description': 'Find demand propagation chains',
            'function': Neo4jQueries.find_demand_propagation_chains,
            'parameters': ['product_id', 'max_depth'],
            'returns': ['product_id', 'shortest_path_length', 'number_of_paths']
        },
        'seasonal_patterns': {
            'description': 'Analyze seasonal demand patterns',
            'function': Neo4jQueries.get_seasonal_demand_patterns,
            'parameters': ['product_id'],
            'returns': ['month', 'total_units', 'avg_units_per_transaction']
        },
        'price_elasticity': {
            'description': 'Analyze price elasticity of demand',
            'function': Neo4jQueries.analyze_price_elasticity,
            'parameters': ['product_id'],
            'returns': ['price', 'avg_demand', 'transaction_count']
        },
        'promotional_impact': {
            'description': 'Analyze promotional impact on sales',
            'function': Neo4jQueries.get_promotional_impact_analysis,
            'parameters': [],
            'returns': ['on_promotion', 'total_units', 'total_revenue']
        },
        'supply_chain_efficiency': {
            'description': 'Analyze supply chain efficiency',
            'function': Neo4jQueries.analyze_supply_chain_efficiency,
            'parameters': [],
            'returns': ['supplier_id', 'lead_time_days', 'total_units_sold']
        },
        'regional_comparison': {
            'description': 'Compare demand across regions',
            'function': Neo4jQueries.get_regional_demand_comparison,
            'parameters': [],
            'returns': ['region', 'total_units_sold', 'total_revenue']
        }
    }


def validate_query_parameters(query_name: str, **kwargs) -> List[str]:
    """
    Validate parameters for a given query.

    Args:
        query_name: Name of the query template
        **kwargs: Query parameters

    Returns:
        List of validation errors (empty if valid)
    """
    templates = get_query_templates()

    if query_name not in templates:
        return [f"Unknown query template: {query_name}"]

    template = templates[query_name]
    required_params = template['parameters']
    errors = []

    for param in required_params:
        if param not in kwargs:
            errors.append(f"Missing required parameter: {param}")

    return errors