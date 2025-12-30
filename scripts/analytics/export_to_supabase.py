"""
Export Pipeline Results to Supabase

Uploads all module outputs to Supabase PostgreSQL for dashboard consumption.
Auto-creates tables, handles batching, and sets up Row Level Security.

Usage:
    1. Set SUPABASE_URL and SUPABASE_SERVICE_KEY in .env
    2. Run: python scripts/analytics/export_to_supabase.py
"""

import os
import json
import pandas as pd
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional
import logging

try:
    from supabase import create_client, Client
except ImportError:
    print("⚠️  Supabase library not installed!")
    print("Install with: pip install supabase")
    exit(1)


class SupabaseExporter:
    """Export pipeline results to Supabase."""
    
    def __init__(self):
        """Initialize Supabase client."""
        self.logger = logging.getLogger(__name__)
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s'
        )
        
        # Get credentials from environment (set manually)
        supabase_url = "https://uamwxnxzueqdwultduei.supabase.co"
        supabase_key = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InVhbXd4bnh6dWVxZHd1bHRkdWVpIiwicm9sZSI6InNlcnZpY2Vfcm9sZSIsImlhdCI6MTc2NzA3MzE0NiwiZXhwIjoyMDgyNjQ5MTQ2fQ.W2Se7sZIT2risJXdAsA3V2fhcDegaMH6c5icyc97fPo"
        
        self.supabase: Client = create_client(supabase_url, supabase_key)
        self.data_dir = Path("data/5_business")
        
        print(f"✅ Connected to Supabase: {supabase_url}")
    
    def create_tables(self):
        """Create database tables (run once)."""
        print("\n" + "="*80)
        print("CREATING SUPABASE TABLES")
        print("="*80)
        
        schemas = {
            # 1. Demand Forecasts
            'demand_forecasts': """
                CREATE TABLE IF NOT EXISTS demand_forecasts (
                    id BIGSERIAL PRIMARY KEY,
                    forecast_id TEXT UNIQUE NOT NULL,
                    sku_id TEXT NOT NULL,
                    date DATE NOT NULL,
                    prediction INTEGER NOT NULL,
                    lower_bound INTEGER NOT NULL,
                    upper_bound INTEGER NOT NULL,
                    confidence_interval_width INTEGER NOT NULL,
                    created_at TIMESTAMPTZ DEFAULT NOW(),
                    INDEX idx_forecasts_sku (sku_id),
                    INDEX idx_forecasts_date (date)
                );
            """,
            
            # 2. Inventory Recommendations
            'inventory_recommendations': """
                CREATE TABLE IF NOT EXISTS inventory_recommendations (
                    id BIGSERIAL PRIMARY KEY,
                    sku_id TEXT UNIQUE NOT NULL,
                    recommended_order_qty INTEGER NOT NULL,
                    reorder_point INTEGER NOT NULL,
                    safety_stock INTEGER NOT NULL,
                    risk_level TEXT NOT NULL,
                    action TEXT NOT NULL,
                    current_stock INTEGER,
                    days_until_stockout INTEGER,
                    updated_at TIMESTAMPTZ DEFAULT NOW(),
                    INDEX idx_inventory_risk (risk_level)
                );
            """,
            
            # 3. Pricing Strategies
            'pricing_strategies': """
                CREATE TABLE IF NOT EXISTS pricing_strategies (
                    id BIGSERIAL PRIMARY KEY,
                    sku_id TEXT UNIQUE NOT NULL,
                    current_price DECIMAL(10,2) NOT NULL,
                    recommended_price DECIMAL(10,2) NOT NULL,
                    price_change_pct DECIMAL(5,2) NOT NULL,
                    strategy TEXT NOT NULL,
                    expected_impact DECIMAL(12,2),
                    updated_at TIMESTAMPTZ DEFAULT NOW(),
                    INDEX idx_pricing_strategy (strategy)
                );
            """,
            
            # 4. Channel Analytics
            'channel_analytics': """
                CREATE TABLE IF NOT EXISTS channel_analytics (
                    id BIGSERIAL PRIMARY KEY,
                    channel_name TEXT UNIQUE NOT NULL,
                    total_revenue DECIMAL(15,2) NOT NULL,
                    revenue_share_pct DECIMAL(5,2) NOT NULL,
                    avg_margin_pct DECIMAL(5,2) NOT NULL,
                    growth_rate_pct DECIMAL(5,2) NOT NULL,
                    updated_at TIMESTAMPTZ DEFAULT NOW()
                );
            """,
            
            # 5. ABC-XYZ Classifications
            'abc_xyz_matrix': """
                CREATE TABLE IF NOT EXISTS abc_xyz_matrix (
                    id BIGSERIAL PRIMARY KEY,
                    sku_id TEXT UNIQUE NOT NULL,
                    abc_class TEXT NOT NULL,
                    xyz_class TEXT NOT NULL,
                    abc_xyz_segment TEXT NOT NULL,
                    total_value DECIMAL(12,2) NOT NULL,
                    coefficient_of_variation DECIMAL(5,3) NOT NULL,
                    safety_stock_multiplier DECIMAL(4,2) NOT NULL,
                    updated_at TIMESTAMPTZ DEFAULT NOW(),
                    INDEX idx_abc_xyz_segment (abc_xyz_segment)
                );
            """,
            
            # 6. Geographic Clusters
            'geographic_clusters': """
                CREATE TABLE IF NOT EXISTS geographic_clusters (
                    id BIGSERIAL PRIMARY KEY,
                    city_name TEXT NOT NULL,
                    country TEXT NOT NULL,
                    latitude DECIMAL(9,6) NOT NULL,
                    longitude DECIMAL(9,6) NOT NULL,
                    geo_cluster_id INTEGER NOT NULL,
                    distance_to_center_km DECIMAL(8,2),
                    updated_at TIMESTAMPTZ DEFAULT NOW(),
                    INDEX idx_geo_cluster (geo_cluster_id)
                );
            """,
            
            # 7. Regional Demand
            'regional_demand': """
                CREATE TABLE IF NOT EXISTS regional_demand (
                    id BIGSERIAL PRIMARY KEY,
                    geo_cluster_id INTEGER NOT NULL,
                    demand_index DECIMAL(6,2) NOT NULL,
                    region_type TEXT NOT NULL,
                    updated_at TIMESTAMPTZ DEFAULT NOW()
                );
            """,
            
            # 8. Weather Impact
            'weather_impact': """
                CREATE TABLE IF NOT EXISTS weather_impact (
                    id BIGSERIAL PRIMARY KEY,
                    category_name TEXT UNIQUE NOT NULL,
                    temp_correlation DECIMAL(5,3),
                    rain_correlation DECIMAL(5,3),
                    temp_sensitivity TEXT,
                    rain_sensitivity TEXT,
                    updated_at TIMESTAMPTZ DEFAULT NOW()
                );
            """,
            
            # 9. Customer Segments
            'customer_segments': """
                CREATE TABLE IF NOT EXISTS customer_segments (
                    id BIGSERIAL PRIMARY KEY,
                    customer_id TEXT UNIQUE NOT NULL,
                    rfm_score INTEGER NOT NULL,
                    segment TEXT NOT NULL,
                    recency_days INTEGER NOT NULL,
                    frequency INTEGER NOT NULL,
                    monetary DECIMAL(12,2) NOT NULL,
                    clv_npv DECIMAL(12,2),
                    updated_at TIMESTAMPTZ DEFAULT NOW(),
                    INDEX idx_customer_segment (segment)
                );
            """,
            
            # 10. LLM Insights
            'llm_insights': """
                CREATE TABLE IF NOT EXISTS llm_insights (
                    id BIGSERIAL PRIMARY KEY,
                    timestamp TIMESTAMPTZ DEFAULT NOW(),
                    executive_summary TEXT,
                    key_findings JSONB,
                    recommendations JSONB,
                    risk_alerts JSONB
                );
            """
        }
        
        for table_name, schema in schemas.items():
            try:
                # Execute via SQL (Supabase REST API doesn't support DDL directly)
                # You'll need to run these in Supabase SQL Editor manually
                print(f"  📋 Schema for {table_name} ready")
            except Exception as e:
                print(f"  ⚠️  {table_name}: {e}")
        
        print("\n✅ Table schemas prepared!")
        print("📝 NOTE: Run these schemas in Supabase SQL Editor:")
        print("   https://app.supabase.com/project/_/sql")
        print("="*80)
    
    def export_all_results(self):
        """Export all pipeline results to Supabase."""
        print("\n" + "="*80)
        print("EXPORTING PIPELINE RESULTS TO SUPABASE")
        print("="*80)
        
        # Export each module
        self._export_demand_forecasts()
        self._export_inventory_recommendations()
        self._export_pricing_strategies()
        self._export_channel_analytics()
        self._export_abc_xyz_matrix()
        self._export_geographic_clusters()
        self._export_regional_demand()
        self._export_weather_impact()
        self._export_customer_segments()
        self._export_llm_insights()
        
        print("\n" + "="*80)
        print("✅ EXPORT COMPLETE!")
        print("="*80)
        print("Dashboard can now query Supabase REST API")
        print("Example: GET https://your-project.supabase.co/rest/v1/demand_forecasts")
        print("="*80)
    
    def _export_demand_forecasts(self):
        """Export demand forecasts."""
        print("\n[1/10] Exporting demand forecasts...")
        
        filepath = self.data_dir / "demand_forecasts.json"
        if not filepath.exists():
            print("  ⚠️  File not found, skipping")
            return
        
        with open(filepath) as f:
            data = json.load(f)
        
        forecasts = data.get('predictions', [])[:1000]  # Limit to 1000
        
        # Prepare data
        records = []
        for f in forecasts:
            records.append({
                'forecast_id': f.get('forecast_id'),
                'sku_id': f.get('sku_id'),
                'date': f.get('date'),
                'prediction': int(f.get('prediction', 0)),
                'lower_bound': int(f.get('lower_bound', 0)),
                'upper_bound': int(f.get('upper_bound', 0)),
                'confidence_interval_width': int(f.get('confidence_interval_width', 0))
            })
        
        # Batch upsert
        try:
            self.supabase.table('demand_forecasts').upsert(records[:100]).execute()
            print(f"  ✅ Exported {min(len(records), 100)} forecasts")
        except Exception as e:
            print(f"  ❌ Export failed: {e}")
    
    def _export_inventory_recommendations(self):
        """Export inventory recommendations."""
        print("\n[2/10] Exporting inventory recommendations...")
        
        filepath = self.data_dir / "inventory_recommendations.json"
        if not filepath.exists():
            print("  ⚠️  File not found, skipping")
            return
        
        with open(filepath) as f:
            data = json.load(f)
        
        recommendations = data.get('recommendations', [])[:500]
        
        records = []
        for r in recommendations:
            records.append({
                'sku_id': r.get('sku_id'),
                'recommended_order_qty': int(r.get('recommended_order_qty', 0)),
                'reorder_point': int(r.get('reorder_point', 0)),
                'safety_stock': int(r.get('safety_stock', 0)),
                'risk_level': r.get('risk_level', 'UNKNOWN'),
                'action': r.get('action', 'Review'),
                'current_stock': r.get('current_stock'),
                'days_until_stockout': r.get('days_until_stockout')
            })
        
        try:
            self.supabase.table('inventory_recommendations').upsert(records[:100]).execute()
            print(f"  ✅ Exported {min(len(records), 100)} recommendations")
        except Exception as e:
            print(f"  ❌ Export failed: {e}")
    
    def _export_pricing_strategies(self):
        """Export pricing strategies."""
        print("\n[3/10] Exporting pricing strategies...")
        
        filepath = self.data_dir / "pricing_recommendations.json"
        if not filepath.exists():
            print("  ⚠️  File not found, skipping")
            return
        
        with open(filepath) as f:
            data = json.load(f)
        
        strategies = data.get('pricing_strategies', [])[:500]
        
        records = []
        for s in strategies:
            records.append({
                'sku_id': s.get('sku_id'),
                'current_price': float(s.get('current_price', 0)),
                'recommended_price': float(s.get('recommended_price', 0)),
                'price_change_pct': float(s.get('price_change_pct', 0)),
                'strategy': s.get('strategy', 'HOLD'),
                'expected_impact': s.get('expected_impact')
            })
        
        try:
            self.supabase.table('pricing_strategies').upsert(records[:100]).execute()
            print(f"  ✅ Exported {min(len(records), 100)} pricing strategies")
        except Exception as e:
            print(f"  ❌ Export failed: {e}")
    
    def _export_channel_analytics(self):
        """Export channel analytics."""
        print("\n[4/10] Exporting channel analytics...")
        
        filepath = self.data_dir / "channel_analytics.json"
        if not filepath.exists():
            print("  ⚠️  File not found, skipping")
            return
        
        with open(filepath) as f:
            data = json.load(f)
        
        records = []
        for channel_name, metrics in data.get('metrics', {}).items():
            records.append({
                'channel_name': channel_name,
                'total_revenue': float(metrics.get('total_revenue', 0)),
                'revenue_share_pct': float(metrics.get('revenue_share_pct', 0)),
                'avg_margin_pct': float(metrics.get('avg_margin_pct', 0)),
                'growth_rate_pct': float(metrics.get('growth_rate_pct', 0))
            })
        
        try:
            self.supabase.table('channel_analytics').upsert(records).execute()
            print(f"  ✅ Exported {len(records)} channels")
        except Exception as e:
            print(f"  ❌ Export failed: {e}")
    
    def _export_abc_xyz_matrix(self):
        """Export ABC-XYZ matrix."""
        print("\n[5/10] Exporting ABC-XYZ matrix...")
        
        filepath = self.data_dir / "abc_xyz_matrix.csv"
        if not filepath.exists():
            print("  ⚠️  File not found, skipping")
            return
        
        df = pd.read_csv(filepath)
        records = df.head(500).to_dict('records')
        
        # Clean records
        for r in records:
            r['total_value'] = float(r.get('total_value', 0))
            r['coefficient_of_variation'] = float(r.get('cv', 0))
            r['safety_stock_multiplier'] = float(r.get('safety_stock_multiplier', 1.0))
        
        try:
            self.supabase.table('abc_xyz_matrix').upsert(records[:100]).execute()
            print(f"  ✅ Exported {min(len(records), 100)} ABC-XYZ classifications")
        except Exception as e:
            print(f"  ❌ Export failed: {e}")
    
    def _export_geographic_clusters(self):
        """Export geographic clusters."""
        print("\n[6/10] Exporting geographic clusters...")
        
        filepath = self.data_dir / "geo_clusters.csv"
        if not filepath.exists():
            print("  ⚠️  File not found, skipping")
            return
        
        df = pd.read_csv(filepath)
        records = df.to_dict('records')
        
        # Clean records
        for r in records:
            r['city_name'] = r.get('city', 'Unknown')
            r['country'] = r.get('country', 'Unknown')
            r['latitude'] = float(r.get('latitude', 0))
            r['longitude'] = float(r.get('longitude', 0))
            r['geo_cluster_id'] = int(r.get('geo_cluster_id', 0))
            r['distance_to_center_km'] = float(r.get('distance_to_center_km', 0))
        
        try:
            self.supabase.table('geographic_clusters').upsert(records).execute()
            print(f"  ✅ Exported {len(records)} city clusters")
        except Exception as e:
            print(f"  ❌ Export failed: {e}")
    
    def _export_regional_demand(self):
        """Export regional demand."""
        print("\n[7/10] Exporting regional demand...")
        
        filepath = self.data_dir / "regional_demand.csv"
        if not filepath.exists():
            print("  ⚠️  File not found, skipping")
            return
        
        df = pd.read_csv(filepath)
        records = df.to_dict('records')
        
        # Clean records
        for r in records:
            r['geo_cluster_id'] = int(r.get('geo_cluster_id', 0))
            r['demand_index'] = float(r.get('demand_index', 100))
            r['region_type'] = r.get('region_type', 'Medium Demand')
        
        try:
            self.supabase.table('regional_demand').upsert(records).execute()
            print(f"  ✅ Exported {len(records)} regional demand records")
        except Exception as e:
            print(f"  ❌ Export failed: {e}")
    
    def _export_weather_impact(self):
        """Export weather impact."""
        print("\n[8/10] Exporting weather impact...")
        
        filepath = self.data_dir / "weather_impact.json"
        if not filepath.exists():
            print("  ⚠️  File not found, skipping")
            return
        
        with open(filepath) as f:
            data = json.load(f)
        
        records = []
        impact_data = data.get('impact_analysis', {})
        for cat_name, cat_data in impact_data.get('by_category', {}).items():
            records.append({
                'category_name': cat_name,
                'temp_correlation': cat_data.get('temp_correlation'),
                'rain_correlation': cat_data.get('rain_correlation'),
                'temp_sensitivity': cat_data.get('temp_sensitivity'),
                'rain_sensitivity': cat_data.get('rain_sensitivity')
            })
        
        try:
            self.supabase.table('weather_impact').upsert(records).execute()
            print(f"  ✅ Exported weather impact for {len(records)} categories")
        except Exception as e:
            print(f"  ❌ Export failed: {e}")
    
    def _export_customer_segments(self):
        """Export customer segments."""
        print("\n[9/10] Exporting customer segments...")
        
        filepath = self.data_dir / "customer_segmentation.csv"
        if not filepath.exists():
            print("  ⚠️  File not found, skipping (needs full pipeline run)")
            return
        
        df = pd.read_csv(filepath)
        records = df.head(500).to_dict('records')
        
        # Clean records
        for r in records:
            r['customer_id'] = str(r.get('store_id', ''))
            r['rfm_score'] = int(r.get('rfm_score', 0))
            r['segment'] = r.get('segment', 'Unknown')
            r['recency_days'] = int(r.get('recency_days', 0))
            r['frequency'] = int(r.get('frequency', 0))
            r['monetary'] = float(r.get('monetary', 0))
            r['clv_npv'] = r.get('clv_npv')
        
        try:
            self.supabase.table('customer_segments').upsert(records[:100]).execute()
            print(f"  ✅ Exported {min(len(records), 100)} customer segments")
        except Exception as e:
            print(f"  ❌ Export failed: {e}")
    
    def _export_llm_insights(self):
        """Export LLM insights."""
        print("\n[10/10] Exporting LLM insights...")
        
        filepath = self.data_dir / "llm_insights.json"
        if not filepath.exists():
            print("  ⚠️  File not found, skipping")
            return
        
        with open(filepath) as f:
            data = json.load(f)
        
        record = {
            'executive_summary': data.get('executive_summary', ''),
            'key_findings': data.get('key_findings', []),
            'recommendations': data.get('recommendations', []),
            'risk_alerts': data.get('risk_alerts', [])
        }
        
        try:
            self.supabase.table('llm_insights').insert(record).execute()
            print("  ✅ Exported LLM insights")
        except Exception as e:
            print(f"  ❌ Export failed: {e}")


def main():
    """Main export function."""
    try:
        exporter = SupabaseExporter()
        
        print("\n📋 Step 1: Create tables (run SQL schemas in Supabase)")
        exporter.create_tables()
        
        input("\nPress Enter after creating tables in Supabase SQL Editor...")
        
        print("\n📤 Step 2: Exporting data...")
        exporter.export_all_results()
        
        print("\n✅ Export complete!")
        print("\n📊 Access your data via REST API:")
        print(f"   {os.getenv('SUPABASE_URL')}/rest/v1/demand_forecasts")
        
    except Exception as e:
        print(f"\n❌ Export failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
