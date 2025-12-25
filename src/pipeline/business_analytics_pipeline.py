"""
Business Analytics Pipeline Component
===================================

Production business analytics with inventory optimization and KPI calculation.
Provides actionable business insights for FMCG forecasting.
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, Any, Optional, List
import logging
from datetime import datetime
import json

from ..core.config import FMCGConfig
from ..modules.demand_optimizer import DemandOptimizer
from ..modules.inventory_manager import InventoryManager


logger = logging.getLogger(__name__)


class BusinessAnalyticsPipeline:
    """
    Production business analytics pipeline.

    Features:
    - Demand optimization
    - Inventory management
    - Business KPI calculation
    - Actionable insights generation
    """

    def __init__(self, config: FMCGConfig):
        self.config = config
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")

    def execute(self) -> Dict[str, Any]:
        """
        Execute business analytics pipeline.

        Returns:
            Dictionary with analytics results and metadata
        """
        self.logger.info(" Starting business analytics pipeline")

        start_time = datetime.now()
        results = {
            'success': False,
            'kpis_calculated': 0,
            'execution_time': 0.0,
            'analytics_files': {},
            'business_insights': {}
        }

        try:
            # Load predictions
            predictions_df = self._load_predictions()

            # Execute demand optimization
            demand_results = self._execute_demand_optimization(predictions_df)

            # Execute inventory management
            inventory_results = self._execute_inventory_management(predictions_df)

            # Generate business insights
            insights = self._generate_business_insights(demand_results, inventory_results)

            # Save results
            analytics_files = self._save_analytics_results(demand_results, inventory_results, insights)

            results.update({
                'success': True,
                'kpis_calculated': len(insights.get('kpis', {})),
                'analytics_files': analytics_files,
                'business_insights': insights
            })

            execution_time = (datetime.now() - start_time).total_seconds()
            results['execution_time'] = execution_time

            self.logger.info(" Business analytics completed successfully")
            self.logger.info(f"   Calculated {results['kpis_calculated']} business KPIs")
            self.logger.info(".2f")
        except Exception as e:
            self.logger.error(f" Business analytics failed: {e}")
            results['error'] = str(e)
            raise

        return results

    def _load_predictions(self) -> pd.DataFrame:
        """Load quantile predictions for analytics."""
        self.logger.info(" Loading quantile predictions")

        predictions_file = Path('data/4_predictions/quantile_predictions.parquet')

        if not predictions_file.exists():
            raise FileNotFoundError(f"Predictions file not found: {predictions_file}")

        df = pd.read_parquet(predictions_file)

        self.logger.info(f" Loaded {len(df):,} predictions")
        return df

    def _execute_demand_optimization(self, predictions_df: pd.DataFrame) -> Dict[str, Any]:
        """Execute demand optimization analytics."""
        self.logger.info(" Executing demand optimization")

        optimizer = DemandOptimizer(self.config)

        # Calculate optimal forecasts based on quantiles
        optimized_forecasts = optimizer.optimize_demand(predictions_df)

        self.logger.info(" Demand optimization completed")
        return {
            'optimized_forecasts': optimized_forecasts,
            'metrics': optimizer.calculate_demand_metrics(optimized_forecasts)
        }

    def _execute_inventory_management(self, predictions_df: pd.DataFrame) -> Dict[str, Any]:
        """Execute inventory management analytics."""
        self.logger.info(" Executing inventory management")

        manager = InventoryManager(self.config)

        # Calculate inventory recommendations
        inventory_recommendations = manager.calculate_inventory_recommendations(predictions_df)

        self.logger.info(" Inventory management completed")
        return {
            'inventory_recommendations': inventory_recommendations,
            'metrics': manager.calculate_inventory_metrics(inventory_recommendations)
        }

    def _generate_business_insights(self, demand_results: Dict, inventory_results: Dict) -> Dict[str, Any]:
        """Generate comprehensive business insights."""
        self.logger.info(" Generating business insights")

        insights = {
            'timestamp': datetime.now().isoformat(),
            'kpis': {},
            'recommendations': [],
            'risk_assessment': {},
            'opportunity_analysis': {}
        }

        # Calculate key business KPIs
        demand_metrics = demand_results.get('metrics', {})
        inventory_metrics = inventory_results.get('metrics', {})

        insights['kpis'].update({
            'total_forecasted_demand': demand_metrics.get('total_demand', 0),
            'high_risk_products': inventory_metrics.get('high_risk_count', 0),
            'inventory_turnover_ratio': inventory_metrics.get('avg_turnover', 0),
            'service_level_target': 0.95,  # Target service level
            'estimated_savings': self._calculate_potential_savings(demand_metrics, inventory_metrics)
        })

        # Generate recommendations
        insights['recommendations'] = self._generate_recommendations(demand_metrics, inventory_metrics)

        # Risk assessment
        insights['risk_assessment'] = {
            'stockout_risk': inventory_metrics.get('stockout_risk_level', 'medium'),
            'demand_volatility': demand_metrics.get('volatility_index', 0.5),
            'supply_chain_risk': self._assess_supply_chain_risk(inventory_metrics)
        }

        self.logger.info(" Business insights generated")
        return insights

    def _calculate_potential_savings(self, demand_metrics: Dict, inventory_metrics: Dict) -> float:
        """Calculate potential cost savings from optimization."""
        # Simplified calculation based on inventory metrics
        high_risk_count = inventory_metrics.get('high_risk_count', 0)
        avg_inventory_value = inventory_metrics.get('avg_inventory_value', 1000)

        # Assume 20% savings per high-risk product through better forecasting
        savings_per_product = avg_inventory_value * 0.20
        total_savings = high_risk_count * savings_per_product

        return total_savings

    def _generate_recommendations(self, demand_metrics: Dict, inventory_metrics: Dict) -> List[str]:
        """Generate actionable business recommendations."""
        recommendations = []

        high_risk_count = inventory_metrics.get('high_risk_count', 0)
        if high_risk_count > 100:
            recommendations.append(f"Focus on {high_risk_count} high-risk products with optimized inventory policies")

        volatility = demand_metrics.get('volatility_index', 0.5)
        if volatility > 0.7:
            recommendations.append("Implement demand smoothing strategies for high-volatility products")

        turnover_ratio = inventory_metrics.get('avg_turnover', 0)
        if turnover_ratio < 4:
            recommendations.append("Review slow-moving inventory and consider promotional strategies")

        return recommendations

    def _assess_supply_chain_risk(self, inventory_metrics: Dict) -> str:
        """Assess overall supply chain risk level."""
        risk_score = 0

        # Stockout risk
        if inventory_metrics.get('stockout_risk_level') == 'high':
            risk_score += 3
        elif inventory_metrics.get('stockout_risk_level') == 'medium':
            risk_score += 2

        # Inventory efficiency
        turnover = inventory_metrics.get('avg_turnover', 6)
        if turnover < 4:
            risk_score += 2
        elif turnover < 6:
            risk_score += 1

        # Determine risk level
        if risk_score >= 4:
            return "high"
        elif risk_score >= 2:
            return "medium"
        else:
            return "low"

    def _save_analytics_results(self, demand_results: Dict, inventory_results: Dict, insights: Dict) -> Dict[str, str]:
        """Save analytics results to disk."""
        self.logger.info(" Saving analytics results")

        results_dir = Path('data/5_business')
        results_dir.mkdir(parents=True, exist_ok=True)

        analytics_files = {}

        # Save optimized forecasts
        if 'optimized_forecasts' in demand_results:
            forecast_file = results_dir / 'optimized_forecasts.parquet'
            demand_results['optimized_forecasts'].to_parquet(forecast_file, index=False)
            analytics_files['optimized_forecasts'] = str(forecast_file)

        # Save inventory recommendations
        if 'inventory_recommendations' in inventory_results:
            inventory_file = results_dir / 'inventory_recommendations.json'
            with open(inventory_file, 'w') as f:
                json.dump(inventory_results['inventory_recommendations'], f, indent=2, default=str)
            analytics_files['inventory_recommendations'] = str(inventory_file)

        # Save business insights
        insights_file = results_dir / 'business_insights.json'
        with open(insights_file, 'w') as f:
            json.dump(insights, f, indent=2, default=str)
        analytics_files['business_insights'] = str(insights_file)

        # Generate human-readable reports
        self._generate_business_reports(insights, results_dir)

        self.logger.info(f" Analytics results saved to: {results_dir}")
        return analytics_files

    def _generate_business_reports(self, insights: Dict, output_dir: Path):
        """Generate human-readable business reports."""
        # CSV summary
        csv_file = Path('reports') / 'business_insights.csv'
        csv_file.parent.mkdir(exist_ok=True)

        kpis = insights.get('kpis', {})
        csv_data = []
        for kpi_name, value in kpis.items():
            csv_data.append({'KPI': kpi_name, 'Value': value, 'Unit': self._get_kpi_unit(kpi_name)})

        pd.DataFrame(csv_data).to_csv(csv_file, index=False)

        # Markdown report
        md_file = Path('reports') / 'business_insights.md'

        md_content = f"""# FMCG Business Insights Report

**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## Key Performance Indicators

| KPI | Value | Unit |
|-----|-------|------|
"""

        for kpi_name, value in kpis.items():
            unit = self._get_kpi_unit(kpi_name)
            if isinstance(value, float):
                md_content += f"| {kpi_name.replace('_', ' ').title()} | {value:,.2f} | {unit} |\n"
            else:
                md_content += f"| {kpi_name.replace('_', ' ').title()} | {value:,} | {unit} |\n"

        md_content += "\n## Risk Assessment\n\n"
        risk = insights.get('risk_assessment', {})
        for risk_type, level in risk.items():
            md_content += f"- **{risk_type.replace('_', ' ').title()}:** {level.title()}\n"

        md_content += "\n## Recommendations\n\n"
        for rec in insights.get('recommendations', []):
            md_content += f"- {rec}\n"

        with open(md_file, 'w') as f:
            f.write(md_content)

    def _get_kpi_unit(self, kpi_name: str) -> str:
        """Get appropriate unit for KPI."""
        unit_map = {
            'total_forecasted_demand': 'units',
            'high_risk_products': 'products',
            'inventory_turnover_ratio': 'ratio',
            'service_level_target': 'percentage',
            'estimated_savings': 'USD'
        }
        return unit_map.get(kpi_name, '')