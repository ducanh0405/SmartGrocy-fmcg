"""
Business Logic Modules for FMCG Business Intelligence Platform
===============================================================

This package contains specialized business analytics modules.

Submodules:
- demand_forecasting: Multi-step forecasting with quantile predictions
- inventory_management: ABC Analysis + EOQ Optimization
- dynamic_pricing: Price optimization strategies
- llm_insights: AI-powered actionable insights
- market_basket: Product affinity analysis
- recommendations: Collaborative filtering
- customer_segmentation: RFM Analysis + CLV

All modules follow the project's coding standards with type hints,
comprehensive docstrings, and unit test coverage.
"""

# Note: Submodules are imported directly when needed
# Example: from src.modules.demand_forecasting.forecaster import DemandForecaster

__all__ = [
    "demand_forecasting",
    "inventory_management",
    "dynamic_pricing",
    "llm_insights",
    "market_basket",
    "recommendations",
    "customer_segmentation",
]
