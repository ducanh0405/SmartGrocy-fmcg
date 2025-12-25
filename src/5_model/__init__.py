"""
FMCG Sales Forecasting - Modeling Module
========================================

This module handles machine learning model training, evaluation,
and prediction for FMCG sales forecasting.
"""

from .train_test_split import prepare_train_test_data
from .model_trainer import ModelTrainer
from .model_comparison import ModelComparison

__all__ = [
    'prepare_train_test_data',
    'ModelTrainer',
    'ModelComparison'
]

