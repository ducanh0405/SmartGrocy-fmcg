"""
Business Logic Modules for FMCG Demand Forecasting
==================================================

This package contains specialized optimization modules that transform raw
machine learning predictions into actionable business insights.

Modules:
- demand_optimizer: Optimizes forecasts based on business constraints
- inventory_manager: Calculates optimal inventory levels and risks
- metrics_validator: Validates forecast accuracy and business KPIs

All modules follow the project's coding standards with type hints,
comprehensive docstrings, and unit test coverage.
"""

from .demand_optimizer import DemandOptimizer
from .inventory_manager import InventoryManager, InventoryMetrics
from .metrics_validator import MetricsValidator

__all__ = [
    'DemandOptimizer',
    'InventoryManager',
    'InventoryMetrics',
    'MetricsValidator'
]