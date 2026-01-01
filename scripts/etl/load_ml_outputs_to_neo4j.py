#!/usr/bin/env python3
"""
ETL Script: Load ML Outputs to Neo4j
===================================

Loads machine learning pipeline outputs (forecasts, inventory, pricing)
from JSON files into Neo4j as nodes and relationships.

Usage:
    python scripts/etl/load_ml_outputs_to_neo4j.py
"""

import json
import sys
import logging
from pathlib import Path
from typing import Dict, List, Any

# Add src to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / 'src'))

from core.database.neo4j_manager import Neo4jManager

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class MLOutputLoader:
    """Loads ML pipeline outputs into Neo4j knowledge graph."""
    
    def __init__(self,
                 uri: str = "bolt://localhost:7687",
                 username: str = "neo4j",
                 password: str = "datastorm2025"):
        """Initialize ML output loader."""
        self.neo4j = Neo4jManager(uri, username, password)
        self.stats = {
            'forecasts_loaded': 0,
            'inventory_loaded': 0,
            'pricing_loaded': 0,
            'relationships_created': 0
        }
        
    def load_all_outputs(self, data_dir: str = "data/5_business") -> bool:
        """
        Load all ML outputs from JSON files.
        
        Args:
            data_dir: Directory containing ML output JSON files
            
        Returns:
            True if successful
        """
        logger.info("🤖 Loading ML Outputs to Neo4j Knowledge Graph")
        logger.info(f"   Data directory: {data_dir}")
        
        try:
            # Step 1: Load Forecasts
            logger.info("📊 Step 1: Loading demand forecasts...")
            forecast_path = Path(data_dir) / "demand_forecasts.json"
            if forecast_path.exists():
                forecasts_loaded = self.load_forecasts(str(forecast_path))
                self.stats['forecasts_loaded'] = forecasts_loaded
                logger.info(f"   ✅ Loaded {forecasts_loaded} forecast nodes")
            else:
                logger.warning(f"   ⚠️ Forecast file not found: {forecast_path}")
            
            # Step 2: Load Inventory Recommendations
            logger.info("📦 Step 2: Loading inventory recommendations...")
            inventory_path = Path(data_dir) / "inventory_recommendations.json"
            if inventory_path.exists():
                inventory_loaded = self.load_inventory(str(inventory_path))
                self.stats['inventory_loaded'] = inventory_loaded
                logger.info(f"   ✅ Loaded {inventory_loaded} inventory nodes")
            else:
                logger.warning(f"   ⚠️ Inventory file not found: {inventory_path}")
            
            # Step 3: Load Pricing Strategies
            logger.info("💰 Step 3: Loading pricing strategies...")
            pricing_path = Path(data_dir) / "pricing_recommendations.json"
            if pricing_path.exists():
                pricing_loaded = self.load_pricing(str(pricing_path))
                self.stats['pricing_loaded'] = pricing_loaded
                logger.info(f"   ✅ Loaded {pricing_loaded} pricing nodes")
            else:
                logger.warning(f"   ⚠️ Pricing file not found: {pricing_path}")
            
            # Report
            self._print_summary()
            
            logger.info("🎉 ML Outputs loaded successfully!")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to load ML outputs: {e}")
            import traceback
            traceback.print_exc()
            return False
        finally:
            self.neo4j.close()
    
    def load_forecasts(self, filepath: str) -> int:
        """
        Load demand forecasts as Forecast nodes.
        
        Creates:
            (:Forecast {sku_id, store_id, date, q_02, q_50, q_98, confidence})
            (Forecast)-[:PREDICTS]->(Product)
            (Forecast)-[:FOR_STORE]->(Store)
        """
        with open(filepath, 'r') as f:
            data = json.load(f)
        
        predictions = data.get('predictions', [])
        if not predictions:
            logger.warning("No forecasts found in file")
            return 0
        
        # Batch load forecasts
        batch_size = 1000
        total_loaded = 0
        
        with self.neo4j.session() as session:
            for i in range(0, len(predictions), batch_size):
                batch = predictions[i:i+batch_size]
                
                # Create Forecast nodes
                query = """
                UNWIND $forecasts as forecast
                MERGE (f:Forecast {
                    forecast_id: forecast.sku_id + '_' + forecast.store_id + '_' + forecast.date
                })
                SET f.sku_id = forecast.sku_id,
                    f.store_id = forecast.store_id,
                    f.date = forecast.date,
                    f.q_02 = toFloat(forecast.q_02),
                    f.q_50 = toFloat(forecast.q_50),
                    f.q_98 = toFloat(forecast.q_98),
                    f.confidence = toFloat(coalesce(forecast.confidence, 0.85)),
                    f.prediction_interval_width = toFloat(forecast.q_98 - forecast.q_02)
                RETURN count(f) as created
                """
                
                result = session.run(query, forecasts=batch)
                count = result.single()['created']
                total_loaded += count
                
                logger.info(f"   Loaded batch {i//batch_size + 1}: {count} forecasts")
            
            # Create PREDICTS relationships
            logger.info("   Creating PREDICTS relationships...")
            rel_query = """
            MATCH (f:Forecast), (p:Product)
            WHERE f.sku_id = p.sku_id
            MERGE (f)-[:PREDICTS]->(p)
            RETURN count(*) as created
            """
            result = session.run(rel_query)
            rel_count = result.single()['created']
            logger.info(f"   ✅ Created {rel_count} PREDICTS relationships")
            self.stats['relationships_created'] += rel_count
            
            # Create FOR_STORE relationships
            logger.info("   Creating FOR_STORE relationships...")
            store_query = """
            MATCH (f:Forecast), (s:Store)
            WHERE f.store_id = s.store_id
            MERGE (f)-[:FOR_STORE]->(s)
            RETURN count(*) as created
            """
            result = session.run(store_query)
            store_count = result.single()['created']
            logger.info(f"   ✅ Created {store_count} FOR_STORE relationships")
            self.stats['relationships_created'] += store_count
        
        return total_loaded
    
    def load_inventory(self, filepath: str) -> int:
        """
        Load inventory recommendations as InventoryRecommendation nodes.
        
        Creates:
            (:InventoryRec {sku_id, store_id, priority, reorder_point, safety_stock, abc_class, xyz_class})
            (InventoryRec)-[:FOR_SKU]->(Product)
            (InventoryRec)-[:AT_STORE]->(Store)
        """
        with open(filepath, 'r') as f:
            data = json.load(f)
        
        recommendations = data.get('recommendations', [])
        if not recommendations:
            logger.warning("No inventory recommendations found")
            return 0
        
        batch_size = 1000
        total_loaded = 0
        
        with self.neo4j.session() as session:
            for i in range(0, len(recommendations), batch_size):
                batch = recommendations[i:i+batch_size]
                
                # Create InventoryRec nodes
                query = """
                UNWIND $recs as rec
                MERGE (inv:InventoryRec {
                    inventory_id: rec.sku_id + '_' + rec.store_id
                })
                SET inv.sku_id = rec.sku_id,
                    inv.store_id = rec.store_id,
                    inv.priority = rec.priority,
                    inv.current_stock = toInteger(rec.current_stock),
                    inv.reorder_point = toInteger(rec.reorder_point),
                    inv.safety_stock = toInteger(rec.safety_stock),
                    inv.abc_class = rec.abc_class,
                    inv.xyz_class = rec.xyz_class,
                    inv.stockout_risk = toFloat(coalesce(rec.stockout_risk, 0.0))
                RETURN count(inv) as created
                """
                
                result = session.run(query, recs=batch)
                count = result.single()['created']
                total_loaded += count
                
                logger.info(f"   Loaded batch {i//batch_size + 1}: {count} inventory recs")
            
            # Create FOR_SKU relationships
            logger.info("   Creating FOR_SKU relationships...")
            rel_query = """
            MATCH (inv:InventoryRec), (p:Product)
            WHERE inv.sku_id = p.sku_id
            MERGE (inv)-[:FOR_SKU]->(p)
            RETURN count(*) as created
            """
            result = session.run(rel_query)
            rel_count = result.single()['created']
            logger.info(f"   ✅ Created {rel_count} FOR_SKU relationships")
            self.stats['relationships_created'] += rel_count
            
            # Create AT_STORE relationships
            logger.info("   Creating AT_STORE relationships...")
            store_query = """
            MATCH (inv:InventoryRec), (s:Store)
            WHERE inv.store_id = s.store_id
            MERGE (inv)-[:AT_STORE]->(s)
            RETURN count(*) as created
            """
            result = session.run(store_query)
            store_count = result.single()['created']
            logger.info(f"   ✅ Created {store_count} AT_STORE relationships")
            self.stats['relationships_created'] += store_count
        
        return total_loaded
    
    def load_pricing(self, filepath: str) -> int:
        """
        Load pricing strategies as PricingStrategy nodes.
        
        Creates:
            (:PricingStrategy {sku_id, store_id, strategy, elasticity, revenue_impact})
            (PricingStrategy)-[:APPLIES_TO]->(Product)
            (PricingStrategy)-[:FOR_STORE]->(Store)
        """
        with open(filepath, 'r') as f:
            data = json.load(f)
        
        strategies = data.get('pricing_strategies', [])
        if not strategies:
            logger.warning("No pricing strategies found")
            return 0
        
        batch_size = 1000
        total_loaded = 0
        
        with self.neo4j.session() as session:
            for i in range(0, len(strategies), batch_size):
                batch = strategies[i:i+batch_size]
                
                # Create PricingStrategy nodes
                query = """
                UNWIND $strats as strat
                MERGE (price:PricingStrategy {
                    pricing_id: strat.sku_id + '_' + strat.store_id
                })
                SET price.sku_id = strat.sku_id,
                    price.store_id = strat.store_id,
                    price.strategy = strat.strategy,
                    price.current_price = toFloat(strat.current_price),
                    price.recommended_price = toFloat(strat.recommended_price),
                    price.elasticity = toFloat(strat.elasticity),
                    price.revenue_impact = toFloat(strat.revenue_impact),
                    price.price_change_pct = toFloat(coalesce(strat.price_change_pct, 0.0))
                RETURN count(price) as created
                """
                
                result = session.run(query, strats=batch)
                count = result.single()['created']
                total_loaded += count
                
                logger.info(f"   Loaded batch {i//batch_size + 1}: {count} pricing strategies")
            
            # Create APPLIES_TO relationships
            logger.info("   Creating APPLIES_TO relationships...")
            rel_query = """
            MATCH (price:PricingStrategy), (p:Product)
            WHERE price.sku_id = p.sku_id
            MERGE (price)-[:APPLIES_TO]->(p)
            RETURN count(*) as created
            """
            result = session.run(rel_query)
            rel_count = result.single()['created']
            logger.info(f"   ✅ Created {rel_count} APPLIES_TO relationships")
            self.stats['relationships_created'] += rel_count
            
            # Create FOR_STORE relationships
            logger.info("   Creating FOR_STORE relationships...")
            store_query = """
            MATCH (price:PricingStrategy), (s:Store)
            WHERE price.store_id = s.store_id
            MERGE (price)-[:FOR_STORE]->(s)
            RETURN count(*) as created
            """
            result = session.run(store_query)
            store_count = result.single()['created']
            logger.info(f"   ✅ Created {store_count} FOR_STORE relationships")
            self.stats['relationships_created'] += store_count
        
        return total_loaded
    
    def _print_summary(self):
        """Print loading summary."""
        logger.info("="*60)
        logger.info("ML OUTPUTS LOADING SUMMARY")
        logger.info("="*60)
        logger.info(f"Forecast Nodes:        {self.stats['forecasts_loaded']:,}")
        logger.info(f"Inventory Nodes:       {self.stats['inventory_loaded']:,}")
        logger.info(f"Pricing Nodes:         {self.stats['pricing_loaded']:,}")
        logger.info(f"Relationships Created: {self.stats['relationships_created']:,}")
        logger.info("="*60)


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Load ML outputs to Neo4j")
    parser.add_argument(
        '--data-dir', '-d',
        default='data/5_business',
        help='Directory containing ML output JSON files'
    )
    parser.add_argument(
        '--uri', '-u',
        default='bolt://localhost:7687',
        help='Neo4j connection URI'
    )
    parser.add_argument(
        '--username',
        default='neo4j',
        help='Neo4j username'
    )
    parser.add_argument(
        '--password',
        default='datastorm2025',
        help='Neo4j password'
    )
    
    args = parser.parse_args()
    
    # Initialize loader
    loader = MLOutputLoader(
        uri=args.uri,
        username=args.username,
        password=args.password
    )
    
    # Load all outputs
    success = loader.load_all_outputs(args.data_dir)
    
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
