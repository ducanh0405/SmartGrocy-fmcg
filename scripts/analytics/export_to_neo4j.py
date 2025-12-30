"""
Export Pipeline Results to Neo4j Database

Uploads all module outputs to Neo4j for dashboard consumption.
Creates nodes and relationships for easy querying from external dashboards.
"""

import json
import pandas as pd
from pathlib import Path
from datetime import datetime
from typing import Dict, List
import logging

from src.core.database.neo4j_manager import Neo4jManager


class ResultsExporter:
    """Export pipeline results to Neo4j database."""
    
    def __init__(self, data_dir: str = "data/5_business"):
        """Initialize exporter."""
        self.data_dir = Path(data_dir)
        self.neo4j = Neo4jManager()
        self.logger = logging.getLogger(__name__)
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
    
    def export_all_results(self):
        """Export all pipeline results to Neo4j."""
        print("="*80)
        print("EXPORTING PIPELINE RESULTS TO NEO4J")
        print("="*80)
        
        # Ensure connection
        self.neo4j.ensure_connected()
        
        # Export metadata
        self._export_pipeline_metadata()
        
        # Export demand forecasts
        self._export_demand_forecasts()
        
        # Export inventory recommendations
        self._export_inventory_recommendations()
        
        # Export pricing strategies
        self._export_pricing_strategies()
        
        # Export channel analytics
        self._export_channel_analytics()
        
        # Export ABC-XYZ matrix
        self._export_abc_xyz_matrix()
        
        # Export geographic clusters
        self._export_geographic_clusters()
        
        # Export weather impact
        self._export_weather_impact()
        
        # Export customer segments
        self._export_customer_segments()
        
        # Export LLM insights
        self._export_llm_insights()
        
        print("\n" + "="*80)
        print("EXPORT COMPLETE")
        print("="*80)
        print("Dashboard can now query Neo4j for:")
        print("  - Demand forecasts")
        print("  - Inventory recommendations")
        print("  - Pricing strategies")
        print("  - Channel performance")
        print("  - ABC-XYZ segments")
        print("  - Geographic clusters")
        print("  - Weather impact")
        print("  - Customer segments")
        print("  - AI insights")
        print("="*80)
    
    def _export_pipeline_metadata(self):
        """Export pipeline run metadata."""
        print("\n[1/9] Exporting pipeline metadata...")
        
        query = """
        MERGE (run:PipelineRun {run_id: $run_id})
        SET run.timestamp = $timestamp,
            run.status = $status,
            run.modules_count = $modules_count
        """
        
        self.neo4j.execute_query(query, {
            'run_id': datetime.now().strftime("%Y%m%d_%H%M%S"),
            'timestamp': datetime.now().isoformat(),
            'status': 'completed',
            'modules_count': 11
        })
        
        print("  ✓ Pipeline metadata exported")
    
    def _export_demand_forecasts(self):
        """Export demand forecasts."""
        print("\n[2/9] Exporting demand forecasts...")
        
        filepath = self.data_dir / "demand_forecasts.json"
        if not filepath.exists():
            print("  ⚠️  File not found, skipping")
            return
        
        with open(filepath) as f:
            data = json.load(f)
        
        forecasts = data.get('predictions', [])[:1000]  # Limit to 1000 for demo
        
        # Batch insert
        query = """
        UNWIND $forecasts AS f
        MERGE (fc:Forecast {forecast_id: f.forecast_id})
        SET fc.sku_id = f.sku_id,
            fc.date = f.date,
            fc.prediction = f.prediction,
            fc.lower_bound = f.lower_bound,
            fc.upper_bound = f.upper_bound,
            fc.confidence_interval_width = f.confidence_interval_width
        
        WITH fc, f
        MATCH (s:SKU {sku_id: f.sku_id})
        MERGE (s)-[:HAS_FORECAST]->(fc)
        """
        
       self.neo4j.execute_query(query, {'forecasts': forecasts[:100]})  # Batch of 100
        
        print(f"  ✓ Exported {min(len(forecasts), 100)} forecasts")
    
    def _export_inventory_recommendations(self):
        """Export inventory recommendations."""
        print("\n[3/9] Exporting inventory recommendations...")
        
        filepath = self.data_dir / "inventory_recommendations.json"
        if not filepath.exists():
            print("  ⚠️  File not found, skipping")
            return
        
        with open(filepath) as f:
            data = json.load(f)
        
        recommendations = data.get('recommendations', [])[:100]
        
        query = """
        UNWIND $recs AS r
        MERGE (rec:InventoryRecommendation {sku_id: r.sku_id})
        SET rec.recommended_order_qty = r.recommended_order_qty,
            rec.reorder_point = r.reorder_point,
            rec.safety_stock = r.safety_stock,
            rec.risk_level = r.risk_level,
            rec.action = r.action
        
        WITH rec, r
        MATCH (s:SKU {sku_id: r.sku_id})
        MERGE (s)-[:HAS_INVENTORY_REC]->(rec)
        """
        
        self.neo4j.execute_query(query, {'recs': recommendations})
        
        print(f"  ✓ Exported {len(recommendations)} inventory recommendations")
    
    def _export_pricing_strategies(self):
        """Export pricing strategies."""
        print("\n[4/9] Exporting pricing strategies...")
        
        filepath = self.data_dir / "pricing_recommendations.json"
        if not filepath.exists():
            print("  ⚠️  File not found, skipping")
            return
        
        with open(filepath) as f:
            data = json.load(f)
        
        strategies = data.get('pricing_strategies', [])[:100]
        
        query = """
        UNWIND $strategies AS s
        MERGE (ps:PricingStrategy {sku_id: s.sku_id})
        SET ps.current_price = s.current_price,
            ps.recommended_price = s.recommended_price,
            ps.price_change_pct = s.price_change_pct,
            ps.strategy = s.strategy,
            ps.expected_impact = s.expected_impact
        
        WITH ps, s
        MATCH (sku:SKU {sku_id: s.sku_id})
        MERGE (sku)-[:HAS_PRICING_STRATEGY]->(ps)
        """
        
        self.neo4j.execute_query(query, {'strategies': strategies})
        
        print(f"  ✓ Exported {len(strategies)} pricing strategies")
    
    def _export_channel_analytics(self):
        """Export channel analytics."""
        print("\n[5/9] Exporting channel analytics...")
        
        filepath = self.data_dir / "channel_analytics.json"
        if not filepath.exists():
            print("  ⚠️  File not found, skipping")
            return
        
        with open(filepath) as f:
            data = json.load(f)
        
        channels = []
        for channel_name, metrics in data.get('metrics', {}).items():
            channels.append({
                'name': channel_name,
                **metrics
            })
        
        query = """
        UNWIND $channels AS c
        MERGE (ch:Channel {name: c.name})
        SET ch.total_revenue = c.total_revenue,
            ch.revenue_share_pct = c.revenue_share_pct,
            ch.avg_margin_pct = c.avg_margin_pct,
            ch.growth_rate_pct = c.growth_rate_pct
        """
        
        self.neo4j.execute_query(query, {'channels': channels})
        
        print(f"  ✓ Exported {len(channels)} channels")
    
    def _export_abc_xyz_matrix(self):
        """Export ABC-XYZ matrix."""
        print("\n[6/9] Exporting ABC-XYZ matrix...")
        
        filepath = self.data_dir / "abc_xyz_matrix.csv"
        if not filepath.exists():
            print("  ⚠️  File not found, skipping")
            return
        
        df = pd.read_csv(filepath)
        matrix_data = df.head(100).to_dict('records')
        
        query = """
        UNWIND $items AS item
        MATCH (s:SKU {sku_id: item.sku_id})
        SET s.abc_class = item.abc_class,
            s.xyz_class = item.xyz_class,
            s.abc_xyz_segment = item.abc_xyz_segment,
            s.coefficient_of_variation = item.cv,
            s.safety_stock_multiplier = item.safety_stock_multiplier
        """
        
        self.neo4j.execute_query(query, {'items': matrix_data})
        
        print(f"  ✓ Exported {len(matrix_data)} ABC-XYZ classifications")
    
    def _export_geographic_clusters(self):
        """Export geographic clusters."""
        print("\n[7/9] Exporting geographic clusters...")
        
        filepath = self.data_dir / "geo_clusters.csv"
        if not filepath.exists():
            print("  ⚠️  File not found, skipping")
            return
        
        df = pd.read_csv(filepath)
        clusters_data = df.to_dict('records')
        
        query = """
        UNWIND $cities AS city
        MERGE (c:City {name: city.city})
        SET c.latitude = city.latitude,
            c.longitude = city.longitude,
            c.geo_cluster_id = city.geo_cluster_id,
            c.distance_to_center_km = city.distance_to_center_km
        """
        
        self.neo4j.execute_query(query, {'cities': clusters_data})
        
        print(f"  ✓ Exported {len(clusters_data)} city clusters")
    
    def _export_weather_impact(self):
        """Export weather impact analysis."""
        print("\n[8/9] Exporting weather impact...")
        
        filepath = self.data_dir / "weather_impact.json"
        if not filepath.exists():
            print("  ⚠️  File not found, skipping")
            return
        
        with open(filepath) as f:
            data = json.load(f)
        
        impact_data = data.get('impact_analysis', {})
        categories = []
        
        for cat_name, cat_data in impact_data.get('by_category', {}).items():
            categories.append({
                'name': cat_name,
                **cat_data
            })
        
        query = """
        UNWIND $categories AS cat
        MERGE (c:Category {name: cat.name})
        SET c.temp_correlation = cat.temp_correlation,
            c.rain_correlation = cat.rain_correlation,
            c.temp_sensitivity = cat.temp_sensitivity,
            c.rain_sensitivity = cat.rain_sensitivity
        """
        
        self.neo4j.execute_query(query, {'categories': categories})
        
        print(f"  ✓ Exported weather impact for {len(categories)} categories")
    
    def _export_customer_segments(self):
        """Export customer segmentation."""
        print("\n[9/9] Exporting customer segments...")
        
        filepath = self.data_dir / "customer_segmentation.csv"
        if not filepath.exists():
            print("  ⚠️  File not found with demo data)")
            return
        
        df = pd.read_csv(filepath)
        customers = df.head(100).to_dict('records')
        
        query = """
        UNWIND $customers AS cust
        MERGE (c:Customer {customer_id: cust.store_id})
        SET c.rfm_score = cust.rfm_score,
            c.segment = cust.segment,
            c.recency_days = cust.recency_days,
            c.frequency = cust.frequency,
            c.monetary = cust.monetary,
            c.clv_npv = cust.clv_npv
        """
        
        self.neo4j.execute_query(query, {'customers': customers})
        
        print(f"  ✓ Exported {len(customers)} customer segments")
    
    def _export_llm_insights(self):
        """Export LLM insights."""
        print("\n[10/9] Exporting LLM insights...")
        
        filepath = self.data_dir / "llm_insights.json"
        if not filepath.exists():
            print("  ⚠️  File not found, skipping")
            return
        
        with open(filepath) as f:
            data = json.load(f)
        
        # Create insight nodes
        query = """
        CREATE (insight:LLMInsight {
            timestamp: $timestamp,
            executive_summary: $executive_summary
        })
        """
        
        self.neo4j.execute_query(query, {
            'timestamp': datetime.now().isoformat(),
            'executive_summary': data.get('executive_summary', '')
        })
        
        print("  ✓ Exported LLM insights")
    
    def create_dashboard_views(self):
        """Create optimized views for dashboard queries."""
        print("\n" + "="*80)
        print("CREATING DASHBOARD VIEWS")
        print("="*80)
        
        # View 1: Latest forecasts by SKU
        query1 = """
        CREATE INDEX forecast_sku_idx IF NOT EXISTS FOR (f:Forecast) ON (f.sku_id)
        """
        self.neo4j.execute_query(query1, {})
        
        # View 2: High-risk inventory items
        query2 = """
        CREATE INDEX inventory_risk_idx IF NOT EXISTS FOR (i:InventoryRecommendation) ON (i.risk_level)
        """
        self.neo4j.execute_query(query2, {})
        
        # View 3: Customer segment index
        query3 = """
        CREATE INDEX customer_segment_idx IF NOT EXISTS FOR (c:Customer) ON (c.segment)
        """
        self.neo4j.execute_query(query3, {})
        
        print("✓ Created database indexes for fast dashboard queries")
        print("="*80)


def main():
    """Main export function."""
    try:
        exporter = ResultsExporter()
        
        # Export all results
        exporter.export_all_results()
        
        # Create dashboard views
        exporter.create_dashboard_views()
        
        print("\n✅ Export complete! Dashboard can now query Neo4j database.")
        
    except Exception as e:
        print(f"\n❌ Export failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
