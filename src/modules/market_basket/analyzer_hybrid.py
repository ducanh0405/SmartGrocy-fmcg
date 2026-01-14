
import logging
import pandas as pd
from typing import List, Dict, Any, Optional
from mlxtend.frequent_patterns import apriori, association_rules
from src.core.database.neo4j_manager import Neo4jManager

# Use standard logger configuration
import logging

logger = logging.getLogger(__name__)

class MarketBasketHybrid:
    """
    Hybrid Market Basket Analyzer implementing the Circuit Breaker pattern.
    
    Strategies:
    1. Primary: Neo4j Graph Database (High performance for complex queries)
    2. Fallback: Python/Mlxtend (In-memory calculation if DB is down)
    """
    
    def __init__(self, use_graph_db: bool = True):
        self.use_graph_db = use_graph_db
        self.graph_manager = None
        
        if self.use_graph_db:
            try:
                self.graph_manager = Neo4jManager()
                # Fail fast test
                if not self.graph_manager.verify_connectivity():
                    logger.warning("⚠️ Neo4j connectivity check failed. Switching to Python Fallback mode.")
                    self.use_graph_db = False
                else:
                    logger.info("✅ Neo4j connection established for Market Basket Analysis.")
            except Exception as e:
                logger.warning(f"⚠️ Neo4j initialization failed: {e}. Switching to Python Fallback mode.")
                self.use_graph_db = False

    def get_associations(self, transactions: pd.DataFrame, min_support: float = 0.01) -> pd.DataFrame:
        """
        Get association rules using the best available backend.
        
        Args:
            transactions: DataFrame with columns ['transaction_id', 'sku_id', 'quantity']
            min_support: Minimum support threshold
            
        Returns:
            DataFrame with columns ['source', 'target', 'lift', 'confidence', 'support']
        """
        if self.use_graph_db:
            try:
                return self._query_neo4j(min_support)
            except Exception as e:
                logger.error(f"❌ Neo4j Query Error: {e}. Falling back to Python calculation.")
                # Circuit breaker tripped: switch to fallback for this execution
                return self._calculate_with_python(transactions, min_support)
        else:
            return self._calculate_with_python(transactions, min_support)

    def _calculate_with_python(self, df: pd.DataFrame, min_support: float) -> pd.DataFrame:
        """Fallback: Calculate association rules in memory using Apriori."""
        logger.info("🔄 Running Market Basket Analysis in Memory (Python Fallback)...")
        
        if df.empty:
            logger.warning("Empty transaction data for python calculation.")
            return pd.DataFrame()

        # 1. Pivot data: Transaction x SKU
        # Ensure we just have 0/1 for presence
        try:
            basket = (df.groupby(['transaction_id', 'sku_id'])['quantity']
                      .sum().unstack().reset_index().fillna(0)
                      .set_index('transaction_id'))
            
            # Convert to boolean (presence/absence)
            basket_sets = basket.apply(lambda x: x > 0)

            # 2. Calculate frequent itemsets
            frequent_itemsets = apriori(basket_sets, min_support=min_support, use_colnames=True)
            
            if frequent_itemsets.empty:
                logger.info("No frequent itemsets found with current support threshold.")
                return pd.DataFrame()

            # 3. Generate rules
            rules = association_rules(frequent_itemsets, metric="lift", min_threshold=1)
            
            if rules.empty:
                return pd.DataFrame()

            # Format output to match Neo4j/Frontend expectations
            # flatten sets to strings if necessary, though mlxtend usually gives frozensets
            
            result = rules[['antecedents', 'consequents', 'lift', 'confidence', 'support']].copy()
            
            # Helper to convert frozenset to string/id
            def get_item(s):
                return list(s)[0] if len(s) > 0 else None

            result['source'] = result['antecedents'].apply(get_item)
            result['target'] = result['consequents'].apply(get_item)
            
            # Select and rename
            final_df = result[['source', 'target', 'lift', 'confidence', 'support']]
            
            logger.info(f"✅ Generated {len(final_df)} rules using Python backend.")
            return final_df.sort_values('lift', ascending=False)
            
        except Exception as e:
            logger.error(f"❌ Python fallback calculation failed: {e}")
            return pd.DataFrame()

    def _query_neo4j(self, min_support: float) -> pd.DataFrame:
        """
        Query Neo4j for association rules.
        Assumes graph has COMPLEMENTS relationships or raw transaction projections.
        
        For this implementation, we'll verify if we have pre-calculated COMPLEMENTS
        or if we need to run a graph algorithm.
        """
        # This is a simplified query assuming we use the COMPLEMENTS relationships 
        # created in step 6 which approximate market basket associations.
        
        query = """
        MATCH (p1:Product)-[r:COMPLEMENTS]->(p2:Product)
        WHERE r.strength > 0
        RETURN p1.sku_id as source, 
               p2.sku_id as target, 
               r.strength as raw_strength,
               // Normalize approximate lift/confidence (placeholder logic for graph)
               1.0 + (r.strength / 100.0) as lift, 
               0.5 as confidence,
               0.1 as support
        ORDER BY r.strength DESC
        LIMIT 1000
        """
        
        try:
            results = self.graph_manager._execute_with_retry(query)
            df = pd.DataFrame(results)
            
            if df.empty:
                logger.warning("Neo4j returned no rules. Trying fallback.")
                raise ValueError("No rules found in Neo4j")
                
            return df
            
        except Exception as e:
            raise e # Re-raise to trigger fallback

    def close(self):
        if self.graph_manager:
            self.graph_manager.close()
