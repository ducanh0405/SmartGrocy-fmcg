"""
Business Impact Analysis Module
===============================

This module translates model performance metrics (MAPE, R2, Bias) into estimated 
financial business impact (Revenue, Cost Savings, ROI).
"""

from dataclasses import dataclass
from typing import Any, Dict, Optional


@dataclass
class BusinessImpactConfig:
    """Configuration for business impact calculations."""
    annual_revenue: float = 10_000_000.0  # Annual revenue baseline ($)
    gross_margin: float = 0.30  # 30% Gross Margin
    inventory_holding_cost: float = 0.20  # 20% annual holding cost
    stockout_cost_factor: float = 0.15  # Cost of lost sales (loss of profit + loyalty)
    baseline_mape: float = 0.40  # 40% Baseline Error (pre-model)
    baseline_bias: float = 0.05  # 5% Baseline Bias
    inventory_turnover: float = 4.0  # Turns per year

class BusinessImpactAnalyzer:
    """Analyzes financial impact of forecast improvements."""
    
    def __init__(self, config: Optional[BusinessImpactConfig] = None):
        self.config = config or BusinessImpactConfig()
    
    def calculate_impact(self, metrics: Dict[str, float]) -> Dict[str, Any]:
        """
        Calculate financial impact based on model metrics.
        
        Args:
            metrics: Dictionary of model metrics (must contain 'median_mape')
            
        Returns:
            Dictionary containing financial KPIs
        """
        current_mape = metrics.get("median_mape", self.config.baseline_mape) / 100.0
        baseline_mape = self.config.baseline_mape
        
        # 1. Forecast Accuracy Improvement
        mape_improvement = max(0, baseline_mape - current_mape)
        improvement_pct = (mape_improvement / baseline_mape) * 100 if baseline_mape > 0 else 0
        
        # 2. Inventory Optimization Savings
        # Improved forecast reduces safety stock requirements
        # Heuristic: 1% MAPE reduction ~= 0.5% Safety Stock reduction
        safety_stock_reduction_factor = mape_improvement * 0.5
        avg_inventory_value = self.config.annual_revenue / self.config.inventory_turnover
        inventory_reduction = avg_inventory_value * safety_stock_reduction_factor
        holding_cost_savings = inventory_reduction * self.config.inventory_holding_cost
        
        # 3. Lost Sales Reduction (Revenue Lift)
        # Improved forecast capture lost demand
        # Heuristic: 1% MAPE reduction ~= 0.2% Revenue lift (via less stockouts)
        revenue_lift_factor = mape_improvement * 0.2
        revenue_increase = self.config.annual_revenue * revenue_lift_factor
        profit_from_revenue = revenue_increase * self.config.gross_margin
        
        # 4. Total Financial Benefit
        total_benefit = holding_cost_savings + profit_from_revenue
        
        return {
            "baseline_mape_pct": baseline_mape * 100,
            "current_mape_pct": current_mape * 100,
            "mape_improvement_points": mape_improvement * 100,
            "estimated_inventory_reduction": inventory_reduction,
            "holding_cost_savings": holding_cost_savings,
            "revenue_increase": revenue_increase,
            "profit_increase": profit_from_revenue,
            "total_annual_benefit": total_benefit,
            "roi_multiple": total_benefit / 100_000  # Assuming 100k projected cost depending on scale
        }
