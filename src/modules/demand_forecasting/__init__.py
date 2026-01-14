"""
Demand Forecasting Module

This module provides demand forecasting capabilities using trained XGBoost quantile models.
It loads pre-trained models and generates standardized forecasting outputs.
"""

from .forecaster import DemandForecaster
from .model_loader import ModelLoader
from .output_formatter import ForecastFormatter
from .predictor import QuantilePredictor

__all__ = [
    "DemandForecaster",
    "ModelLoader",
    "QuantilePredictor",
    "ForecastFormatter",
]

__version__ = "1.0.0"
