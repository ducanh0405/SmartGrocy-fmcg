"""
Dashboard Data Aggregator

Consolidates outputs from all 11 modules into dashboard-ready format.
"""

import json
import pandas as pd
from pathlib import Path
from typing import Dict, List
from datetime import datetime


class DashboardDataAggregator:
    """Aggregate module outputs for dashboard consumption."""
    
    def __init__(self, data_dir: str = "data/5_business"):
        """Initialize aggregator."""
        self.data_dir = Path(data_dir)
        self.dashboard_data = {}
    
    def aggregate_all_modules(self) -> Dict:
        """
        Aggregate all module outputs into single dashboard dataset.
        
        Returns:
            Dictionary with dashboard-ready data
        """
        print("="*80)
        print("DASHBOARD DATA AGGREGATION")
        print("="*80)
        
        # 1. Core Metrics Summary
        self.dashboard_data['summary'] = self._create_summary()
        
        # 2. Demand Forecasts
        self.dashboard_data['forecasts'] = self._load_forecasts()
        
        # 3. Inventory Status
        self.dashboard_data['inventory'] = self._load_inventory()
        
        # 4. Pricing Strategies
        self.dashboard_data['pricing'] = self._load_pricing()
        
        # 5. Channel Performance
        self.dashboard_data['channels'] = self._load_channel_analytics()
        
        # 6. ABC-XYZ Matrix
        self.dashboard_data['abc_xyz'] = self._load_abc_xyz_matrix()
        
        # 7. Geographic Insights
        self.dashboard_data['geography'] = self._load_geographic_data()
        
        # 8. Weather Impact
        self.dashboard_data['weather'] = self._load_weather_impact()
        
        # 9. Market Basket
        self.dashboard_data['market_basket'] = self._load_market_basket()
        
        # 10. Product Recommendations
        self.dashboard_data['recommendations'] = self._load_recommendations()
        
        # 11. Customer Segments
        self.dashboard_data['customers'] = self._load_customer_segments()
        
        # 12. LLM Insights
        self.dashboard_data['insights'] = self._load_llm_insights()
        
        # Metadata
        self.dashboard_data['metadata'] = {
            'generated_at': datetime.now().isoformat(),
            'modules_loaded': len([k for k, v in self.dashboard_data.items() if v and k != 'metadata']),
            'total_modules': 11
        }
        
        print(f"\n✓ Aggregated {self.dashboard_data['metadata']['modules_loaded']}/11 modules")
        
        return self.dashboard_data
    
    def _create_summary(self) -> Dict:
        """Create executive summary KPIs."""
        summary = {
            'title': 'DataStorm BI Dashboard',
            'kpis': {}
        }
        
        # Load key metrics from various sources
        try:
            # Forecast accuracy
            forecasts = self._load_json('demand_forecasts.json')
            if forecasts:
                summary['kpis']['forecast_accuracy'] = {
                    'r2_score': forecasts.get('metadata', {}).get('r2_score', 0),
                    'smape': forecasts.get('metadata', {}).get('smape', 0),
                    'coverage': forecasts.get('metadata', {}).get('coverage', 0)
                }
            
            # Inventory health
            inventory = self._load_json('inventory_recommendations.json')
            if inventory:
                summary['kpis']['inventory_health'] = {
                    'total_skus': inventory.get('summary', {}).get('total_skus', 0),
                    'reorder_needed': inventory.get('summary', {}).get('reorder_needed', 0),
                    'stockout_risk': inventory.get('summary', {}).get('stockout_risk_count', 0)
                }
            
            # Channel performance
            channels = self._load_json('channel_analytics.json')
            if channels:
                top_channel = max(
                    channels.get('metrics', {}).items(),
                    key=lambda x: x[1].get('total_revenue', 0)
                )
                summary['kpis']['top_channel'] = {
                    'name': top_channel[0],
                    'revenue': top_channel[1].get('total_revenue', 0),
                    'share': top_channel[1].get('revenue_share_pct', 0)
                }
            
            # Customer segments
            rfm = self._load_json('rfm_segment_summary.json')
            if rfm:
                summary['kpis']['customer_segments'] = {
                    'total_segments': len(rfm),
                    'champions': rfm.get('Champions', {}).get('count', 0) if isinstance(rfm, dict) else 0
                }
        
        except Exception as e:
            print(f"Warning: Could not create summary KPIs: {e}")
        
        return summary
    
    def _load_forecasts(self) -> Dict:
        """Load demand forecasts."""
        forecasts = self._load_json('demand_forecasts.json')
        if not forecasts:
            return None
        
        # Transform for dashboard
        return {
            'metadata': forecasts.get('metadata', {}),
            'predictions': forecasts.get('predictions', [])[:100],  # Top 100 for dashboard
            'chart_data': self._prepare_forecast_chart(forecasts.get('predictions', []))
        }
    
    def _load_inventory(self) -> Dict:
        """Load inventory recommendations."""
        inventory = self._load_json('inventory_recommendations.json')
        if not inventory:
            return None
        
        return {
            'summary': inventory.get('summary', {}),
            'high_priority': [
                r for r in inventory.get('recommendations', [])
                if r.get('priority') == 'HIGH'
            ][:20],
            'risk_distribution': inventory.get('summary', {}).get('risk_distribution', {})
        }
    
    def _load_pricing(self) -> Dict:
        """Load pricing strategies."""
        pricing = self._load_json('pricing_recommendations.json')
        if not pricing:
            return None
        
        return {
            'summary': pricing.get('summary', {}),
            'strategies': pricing.get('pricing_strategies', [])[:50],
            'expected_impact': pricing.get('summary', {}).get('expected_revenue_impact', 0)
        }
    
    def _load_channel_analytics(self) -> Dict:
        """Load channel performance."""
        channels = self._load_json('channel_analytics.json')
        if not channels:
            return None
        
        # Prepare chart data
        chart_data = []
        for channel, metrics in channels.get('metrics', {}).items():
            chart_data.append({
                'channel': channel,
                'revenue': metrics.get('total_revenue', 0),
                'share': metrics.get('revenue_share_pct', 0),
                'margin': metrics.get('avg_margin_pct', 0),
                'growth': metrics.get('growth_rate_pct', 0)
            })
        
        return {
            'metrics': channels.get('metrics', {}),
            'summary': channels.get('summary', {}),
            'chart_data': chart_data
        }
    
    def _load_abc_xyz_matrix(self) -> Dict:
        """Load ABC-XYZ matrix."""
        try:
            matrix_df = pd.read_csv(self.data_dir / 'abc_xyz_matrix.csv')
            
            # Segment distribution
            segment_dist = matrix_df['abc_xyz_segment'].value_counts().to_dict()
            
            # Top items by segment
            top_by_segment = {}
            for segment in ['AX', 'AY', 'AZ', 'BX', 'BY', 'BZ']:
                segment_data = matrix_df[matrix_df['abc_xyz_segment'] == segment]
                if len(segment_data) > 0:
                    top_by_segment[segment] = segment_data.nlargest(5, 'total_value')[
                        ['sku_id', 'total_value', 'cv', 'safety_stock_multiplier']
                    ].to_dict('records')
            
            return {
                'segment_distribution': segment_dist,
                'top_by_segment': top_by_segment,
                'total_skus': len(matrix_df)
            }
        except Exception as e:
            print(f"Warning: Could not load ABC-XYZ matrix: {e}")
            return None
    
    def _load_geographic_data(self) -> Dict:
        """Load geographic clustering."""
        try:
            clusters_df = pd.read_csv(self.data_dir / 'geo_clusters.csv')
            regional_df = pd.read_csv(self.data_dir / 'regional_demand.csv')
            
            # Map data for visualization
            map_data = clusters_df[['city', 'latitude', 'longitude', 'geo_cluster_id']].to_dict('records')
            
            # Regional summary
            regional_summary = regional_df.to_dict('records')
            
            return {
                'map_data': map_data,
                'regional_summary': regional_summary,
                'total_clusters': clusters_df['geo_cluster_id'].nunique()
            }
        except Exception as e:
            print(f"Warning: Could not load geographic data: {e}")
            return None
    
    def _load_weather_impact(self) -> Dict:
        """Load weather impact analysis."""
        weather = self._load_json('weather_impact.json')
        if not weather:
            return None
        
        impact = weather.get('impact_analysis', {})
        
        # Category sensitivity chart
        sensitivity_data = []
        for category, data in impact.get('by_category', {}).items():
            sensitivity_data.append({
                'category': category,
                'temp_sensitivity': data.get('temp_sensitivity', 'None'),
                'rain_sensitivity': data.get('rain_sensitivity', 'None'),
                'temp_correlation': data.get('temp_correlation', 0)
            })
        
        return {
            'overall_correlation': impact.get('overall_correlation', {}),
            'category_sensitivity': sensitivity_data,
            'recommendations': weather.get('recommendations', [])
        }
    
    def _load_market_basket(self) -> Dict:
        """Load market basket analysis."""
        basket = self._load_json('market_basket_analysis.json')
        if not basket:
            return None
        
        return {
            'summary': basket.get('summary', {}),
            'top_rules': basket.get('top_rules', [])[:20],
            'bundles': basket.get('bundle_recommendations', [])[:10]
        }
    
    def _load_recommendations(self) -> Dict:
        """Load product recommendations."""
        recs = self._load_json('product_recommendations.json')
        if not recs:
            return None
        
        return {
            'model_info': recs.get('model_info', {}),
            'store_recommendations': recs.get('store_recommendations', {})
        }
    
    def _load_customer_segments(self) -> Dict:
        """Load customer segmentation."""
        try:
            segments_df = pd.read_csv(self.data_dir / 'customer_segmentation.csv')
            segment_summary = self._load_json('rfm_segment_summary.json')
            
            # Segment distribution chart
            segment_dist = segments_df['segment'].value_counts().to_dict()
            
            # CLV tiers
            clv_tiers = pd.cut(
                segments_df['clv_npv'],
                bins=3,
                labels=['Low', 'Medium', 'High']
            ).value_counts().to_dict()
            
            return {
                'segment_distribution': segment_dist,
                'clv_tiers': clv_tiers,
                'segment_summary': segment_summary,
                'total_customers': len(segments_df)
            }
        except Exception as e:
            print(f"Warning: Could not load customer segments: {e}")
            return None
    
    def _load_llm_insights(self) -> Dict:
        """Load LLM-generated insights."""
        insights = self._load_json('llm_insights.json')
        if not insights:
            return None
        
        return {
            'executive_summary': insights.get('executive_summary', ''),
            'key_findings': insights.get('key_findings', []),
            'risk_alerts': insights.get('risk_alerts', []),
            'opportunities': insights.get('opportunities', [])
        }
    
    def _load_json(self, filename: str) -> Dict:
        """Load JSON file."""
        filepath = self.data_dir / filename
        if not filepath.exists():
            return None
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"Warning: Could not load {filename}: {e}")
            return None
    
    def _prepare_forecast_chart(self, predictions: List[Dict]) -> List[Dict]:
        """Prepare forecast data for charts."""
        chart_data = []
        for pred in predictions[:50]:  # Top 50 for chart
            chart_data.append({
                'sku_id': pred.get('sku_id'),
                'date': pred.get('date'),
                'prediction': pred.get('prediction'),
                'lower_bound': pred.get('lower_bound'),
                'upper_bound': pred.get('upper_bound')
            })
        return chart_data
    
    def save_dashboard_data(self, output_path: str = "data/5_business/dashboard_data.json"):
        """Save aggregated data for dashboard."""
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(self.dashboard_data, f, indent=2, default=str, ensure_ascii=False)
        
        print(f"\n✓ Dashboard data saved to: {output_file}")
        print(f"  File size: {output_file.stat().st_size / 1024:.1f} KB")
        
        return output_file


def create_dashboard_data():
    """Main function to create dashboard data."""
    aggregator = DashboardDataAggregator()
    dashboard_data = aggregator.aggregate_all_modules()
    output_file = aggregator.save_dashboard_data()
    
    print("\n" + "="*80)
    print("DASHBOARD DATA READY!")
    print("="*80)
    print(f"Modules loaded: {dashboard_data['metadata']['modules_loaded']}/11")
    print(f"Output file: {output_file}")
    print("\nUse this file in your dashboard application (Streamlit, Plotly Dash, etc.)")
    print("="*80)
    
    return dashboard_data


if __name__ == "__main__":
    create_dashboard_data()
