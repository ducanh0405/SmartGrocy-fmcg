"""
Demand Forecaster - Main Orchestrator

Coordinates model loading, prediction, and output formatting.
"""

from pathlib import Path
from typing import Dict, Optional
import pandas as pd
import logging

from .model_loader import ModelLoader
from .predictor import QuantilePredictor
from .output_formatter import ForecastFormatter


class DemandForecaster:
    """
    Main demand forecasting orchestrator.
    
    Coordinates the full forecasting pipeline:
    1. Load trained models
    2. Generate predictions
    3. Format and save outputs
    """
    
    def __init__(
        self,
        models_dir: str = "models/xgboost_quantile",
        output_dir: str = "data/5_business",
        logger: Optional[logging.Logger] = None
    ):
        """
        Initialize demand forecaster.
        
        Args:
            models_dir: Directory containing trained models
            output_dir: Directory to save forecasts
            logger: Optional logger instance
        """
        self.models_dir = Path(models_dir)
        self.output_dir = Path(output_dir)
        self.logger = logger or self._setup_logger()
        
        # Components
        self.model_loader = ModelLoader(str(models_dir), self.logger)
        self.predictor: Optional[QuantilePredictor] = None
        self.formatter = ForecastFormatter(self.logger)
        
        # State
        self.models = None
        self.metadata = None
    
    def _setup_logger(self) -> logging.Logger:
        """Setup default logger."""
        logger = logging.getLogger("DemandForecaster")
        logger.setLevel(logging.INFO)
        
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        
        return logger
    
    def initialize(self) -> None:
        """Load models and prepare for forecasting."""
        self.logger.info("="*60)
        self.logger.info("DEMAND FORECASTING MODULE - Initializing")
        self.logger.info("="*60)
        
        # Load models
        self.models = self.model_loader.load_all_models()
        self.metadata = self.model_loader.load_metadata()
        
        # Initialize predictor
        self.predictor = QuantilePredictor(self.models, self.logger)
        
        self.logger.info("[OK] Demand forecaster initialized successfully")
    
    def generate_forecasts(
        self,
        features: pd.DataFrame,
        output_path: Optional[str] = None
    ) -> Dict:
        """
        Generate demand forecasts.
        
        Args:
            features: Input features DataFrame
            output_path: Optional custom output path
            
        Returns:
            Formatted forecasts dictionary
        """
        # Ensure initialized
        if self.predictor is None:
            self.initialize()
        
        self.logger.info(f"Generating forecasts for {len(features)} samples...")
        
        # Generate predictions
        predictions = self.predictor.predict(features)
        
        # Format output
        forecasts = self.formatter.format_forecasts(
            predictions=predictions,
            features=features,
            metadata=self.metadata
        )
        
        # Calculate summary statistics
        summary = self.formatter.get_summary_statistics(predictions)
        forecasts['summary_statistics'] = summary
        
        # Save forecasts
        if output_path is None:
            output_path = self.output_dir / "demand_forecasts.json"
        
        self.formatter.save_forecasts(forecasts, str(output_path))
        
        self.logger.info("="*60)
        self.logger.info("DEMAND FORECASTING COMPLETE")
        self.logger.info(f"Total forecasts: {len(forecasts['predictions'])}")
        if 'median_forecast' in summary:
            self.logger.info(f"Total demand: {summary['median_forecast']['total_demand']:,}")
            self.logger.info(f"Avg demand: {summary['median_forecast']['mean']:.1f}")
        self.logger.info(f"Output: {output_path}")
        self.logger.info("="*60)
        
        return forecasts
    
    def get_model_info(self) -> Dict:
        """Get information about loaded models."""
        if self.models is None:
            self.initialize()
        
        return self.model_loader.get_model_info()
