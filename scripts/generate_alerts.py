"""
Alert Generator

Monitors KPIs and generates business alerts from module outputs.
"""

import json
import pandas as pd
from pathlib import Path
from datetime import datetime
from typing import List, Dict


class AlertGenerator:
    """Generate business alerts from module outputs."""
    
    def __init__(self, data_dir: str = "data/5_business", output_dir: str = "reports/alerts"):
        """Initialize alert generator."""
        self.data_dir = Path(data_dir)
        self.output_dir = Path(output_dir)
        self.timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        self.alerts = []
    
    def generate_all_alerts(self) -> List[Dict]:
        """Generate all alerts."""
        print("="*80)
        print("ALERT GENERATION")
        print("="*80)
        
        # 1. Stockout Alerts
        self._check_stockout_risk()
        
        # 2. Demand Anomaly Alerts
        self._check_demand_anomalies()
        
        # 3. Pricing Alerts
        self._check_pricing_issues()
        
        # 4. Customer Churn Alerts
        self._check_customer_churn()
        
        # Save alerts
        self._save_alerts()
        
        print(f"\n✓ Generated {len(self.alerts)} alerts")
        print(f"  Output directory: {self.output_dir}")
        print("="*80)
        
        return self.alerts
    
    def _check_stockout_risk(self):
        """Check for stockout risks."""
        try:
            print("\n🚨 Checking stockout risks...")
            
            with open(self.data_dir / "inventory_recommendations.json") as f:
                data = json.load(f)
            
            recommendations = data.get('recommendations', [])
            
            # Find high-priority stockout risks
            stockout_risks = [
                r for r in recommendations
                if r.get('priority') == 'HIGH' and 'stockout' in r.get('issue', '').lower()
            ]
            
            for risk in stockout_risks[:10]:  # Top 10
                alert = {
                    'alert_id': f"STOCKOUT_{self.timestamp}_{len(self.alerts):03d}",
                    'type': 'STOCKOUT_RISK',
                    'severity': 'HIGH',
                    'sku_id': risk.get('sku_id'),
                    'message': risk.get('issue', 'Stockout risk detected'),
                    'recommended_action': risk.get('recommendation', 'Reorder immediately'),
                    'current_stock': risk.get('current_stock', 0),
                    'reorder_point': risk.get('reorder_point', 0),
                    'created_at': datetime.now().isoformat()
                }
                self.alerts.append(alert)
                
                # Save individual alert
                self._save_alert(alert, 'stockout')
            
            print(f"  ✓ Found {len(stockout_risks)} stockout risks")
            
        except Exception as e:
            print(f"  ⚠️ Could not check stockout risks: {e}")
    
    def _check_demand_anomalies(self):
        """Check for demand anomalies."""
        try:
            print("\n🚨 Checking demand anomalies...")
            
            with open(self.data_dir / "demand_forecasts.json") as f:
                data = json.load(f)
            
            predictions = data.get('predictions', [])
            
            # Find unusual predictions (high variance)
            anomalies = []
            for pred in predictions:
                lower = pred.get('lower_bound', 0)
                upper = pred.get('upper_bound', 0)
                prediction = pred.get('prediction', 0)
                
                # Check if interval is very wide (high uncertainty)
                if upper - lower > prediction * 2:  # Interval > 200% of prediction
                    anomalies.append(pred)
            
            for anomaly in anomalies[:5]:  # Top 5
                alert = {
                    'alert_id': f"DEMAND_ANOMALY_{self.timestamp}_{len(self.alerts):03d}",
                    'type': 'DEMAND_ANOMALY',
                    'severity': 'MEDIUM',
                    'sku_id': anomaly.get('sku_id'),
                    'message': f"High demand uncertainty detected for {anomaly.get('sku_id')}",
                    'recommended_action': 'Review demand drivers and adjust forecast',
                    'prediction': anomaly.get('prediction'),
                    'uncertainty': anomaly.get('upper_bound', 0) - anomaly.get('lower_bound', 0),
                    'created_at': datetime.now().isoformat()
                }
                self.alerts.append(alert)
                self._save_alert(alert, 'demand')
            
            print(f"  ✓ Found {len(anomalies)} demand anomalies")
            
        except Exception as e:
            print(f"  ⚠️ Could not check demand anomalies: {e}")
    
    def _check_pricing_issues(self):
        """Check for pricing issues."""
        try:
            print("\n🚨 Checking pricing issues...")
            
            with open(self.data_dir / "pricing_recommendations.json") as f:
                data = json.load(f)
            
            strategies = data.get('pricing_strategies', [])
            
            # Find aggressive price changes
            aggressive_changes = [
                s for s in strategies
                if abs(s.get('price_change_pct', 0)) > 15  # >15% change
            ]
            
            for change in aggressive_changes[:5]:  # Top 5
                alert = {
                    'alert_id': f"PRICING_{self.timestamp}_{len(self.alerts):03d}",
                    'type': 'PRICING_ALERT',
                    'severity': 'MEDIUM',
                    'sku_id': change.get('sku_id'),
                    'message': f"Aggressive price change recommended: {change.get('price_change_pct', 0):.1f}%",
                    'recommended_action': 'Review pricing strategy and competitor prices',
                    'current_price': change.get('current_price'),
                    'recommended_price': change.get('recommended_price'),
                    'price_change_pct': change.get('price_change_pct'),
                    'created_at': datetime.now().isoformat()
                }
                self.alerts.append(alert)
                self._save_alert(alert, 'pricing')
            
            print(f"  ✓ Found {len(aggressive_changes)} pricing alerts")
            
        except Exception as e:
            print(f"  ⚠️ Could not check pricing issues: {e}")
    
    def _check_customer_churn(self):
        """Check for customer churn risks."""
        try:
            print("\n🚨 Checking customer churn risks...")
            
            df = pd.read_csv(self.data_dir / "customer_segmentation.csv")
            
            # Find at-risk customers
            at_risk_segments = ['At Risk', 'Hibernating', 'Lost']
            at_risk = df[df['segment'].isin(at_risk_segments)]
            
            # High-value at-risk customers
            high_value_at_risk = at_risk.nlargest(5, 'clv_npv')
            
            for _, customer in high_value_at_risk.iterrows():
                alert = {
                    'alert_id': f"CHURN_{self.timestamp}_{len(self.alerts):03d}",
                    'type': 'CUSTOMER_CHURN',
                    'severity': 'HIGH',
                    'customer_id': customer.get('store_id'),
                    'segment': customer.get('segment'),
                    'message': f"High-value customer at risk: {customer.get('segment')}",
                    'recommended_action': 'Launch retention campaign immediately',
                    'clv': float(customer.get('clv_npv', 0)),
                    'rfm_score': float(customer.get('rfm_score', 0)),
                    'created_at': datetime.now().isoformat()
                }
                self.alerts.append(alert)
                self._save_alert(alert, 'customer')
            
            print(f"  ✓ Found {len(high_value_at_risk)} churn risks")
            
        except Exception as e:
            print(f"  ⚠️ Could not check customer churn: {e}")
    
    def _save_alert(self, alert: Dict, category: str):
        """Save individual alert to file."""
        output_path = self.output_dir / category / f"{alert['alert_id']}.json"
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w') as f:
            json.dump(alert, f, indent=2)
    
    def _save_alerts(self):
        """Save all alerts summary."""
        summary_path = self.output_dir / f"alerts_summary_{self.timestamp}.json"
        
        with open(summary_path, 'w') as f:
            json.dump({
                'generated_at': datetime.now().isoformat(),
                'total_alerts': len(self.alerts),
                'by_severity': {
                    'HIGH': len([a for a in self.alerts if a['severity'] == 'HIGH']),
                    'MEDIUM': len([a for a in self.alerts if a['severity'] == 'MEDIUM']),
                    'LOW': len([a for a in self.alerts if a['severity'] == 'LOW'])
                },
                'by_type': {
                    alert_type: len([a for a in self.alerts if a['type'] == alert_type])
                    for alert_type in set(a['type'] for a in self.alerts)
                },
                'alerts': self.alerts
            }, f, indent=2)
        
        print(f"\n  ✓ Saved summary: {summary_path.name}")


if __name__ == "__main__":
    generator = AlertGenerator()
    alerts = generator.generate_all_alerts()
    
    # Print summary
    print("\n" + "="*80)
    print("ALERT SUMMARY")
    print("="*80)
    for alert in alerts[:5]:  # Show first 5
        print(f"\n{alert['severity']:6} | {alert['type']:20} | {alert['message']}")
    print("="*80)
