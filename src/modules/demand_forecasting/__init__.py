"""
Demand Forecasting Module

This module provides demand forecasting capabilities using trained XGBoost quantile models.
It loads pre-trained models and generates standardized forecasting outputs.
"""

from .cold_start import ColdStartEstimator
from .forecaster import DemandForecaster
from .model_loader import ModelLoader
from .output_formatter import ForecastFormatter
from .predictor import QuantilePredictor

__all__ = [
    "ColdStartEstimator",
    "DemandForecaster",
    "ModelLoader",
    "QuantilePredictor",
    "ForecastFormatter",
]

__version__ = "1.1.0"

