"""
Multi-Step Forecaster

Enables forecasting multiple days ahead with recursive prediction.
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
import logging
import json

from .model_loader import ModelLoader
from .predictor import QuantilePredictor
from .feature_generator import TemporalFeatureGenerator


class MultiStepForecaster:
    """
    Multi-step ahead forecaster with recursive prediction.
    
    Forecasts 1-N days ahead by:
    1. Generating features for T+1
    2. Predicting T+1
    3. Using T+1 prediction to generate features for T+2
    4. Repeating until T+N
    """
    
    def __init__(
        self,
        models_dir: str = "models/xgboost_quantile",
        logger: Optional[logging.Logger] = None
    ):
        """
        Initialize multi-step forecaster.
        
        Args:
            models_dir: Directory containing trained models
            logger: Optional logger instance
        """
        self.models_dir = Path(models_dir)
        self.logger = logger or logging.getLogger(__name__)
        
        self.model_loader = None
        self.predictor = None
        self.feature_generator = TemporalFeatureGenerator(logger=self.logger)
        self.models = None
        
    def initialize(self) -> bool:
        """
        Load models and initialize predictor.
        
        Returns:
            True if successful
        """
        self.logger.info("="*60)
        self.logger.info("MULTI-STEP FORECASTER - Initializing")
        self.logger.info("="*60)
        
        try:
            # Load models
            self.model_loader = ModelLoader(
                models_dir=str(self.models_dir),
                logger=self.logger
            )
            self.models = self.model_loader.load_all_models()
            
            if not self.models:
                self.logger.error("No models loaded")
                return False
            
            # Initialize predictor
            self.predictor = QuantilePredictor(
                models=self.models,
                logger=self.logger
            )
            
            self.logger.info("[OK] Multi-step forecaster initialized successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Initialization failed: {e}")
            return False
    
    def forecast_ahead(
        self,
        sku_id: str,
        store_id: str,
        horizon_days: int,
        historical_data: pd.DataFrame,
        start_date: Optional[pd.Timestamp] = None,
        future_promotions: Optional[pd.DataFrame] = None
    ) -> Dict:
        """
        Forecast N days ahead for a specific SKU-Store combination.
        
        Args:
            sku_id: SKU identifier
            store_id: Store identifier
            horizon_days: Number of days to forecast (1-30)
            historical_data: Historical data (last 30+ days recommended)
            start_date: Start date for forecast (default: last date in historical_data + 1)
            future_promotions: Optional future promotion schedule
            
        Returns:
            Dictionary with forecasts
        """
        if not self.models or not self.predictor:
            raise RuntimeError("Forecaster not initialized. Call initialize() first.")
        
        if horizon_days < 1 or horizon_days > 30:
            raise ValueError("horizon_days must be between 1 and 30")
        
        self.logger.info(f"Forecasting {horizon_days} days ahead for SKU={sku_id}, Store={store_id}")
        
        # Filter historical data for this SKU-Store
        hist_data = historical_data[
            (historical_data['sku_id'] == sku_id) & 
            (historical_data['store_id'] == store_id)
        ].copy()
        
        if hist_data.empty:
            self.logger.warning(f"No historical data for SKU={sku_id}, Store={store_id}")
            return self._generate_empty_forecast(sku_id, store_id, horizon_days)
        
        # Sort by date
        hist_data = hist_data.sort_values('date')
        
        # Determine start date
        if start_date is None:
            start_date = hist_data['date'].max() + timedelta(days=1)
        
        # Recursive forecasting
        forecasts = []
        predictions_dict = {'q_02': [], 'q_05': [], 'q_25': [], 'q_50': [], 'q_75': [], 'q_95': [], 'q_98': []}
        
        for day in range(horizon_days):
            forecast_date = start_date + timedelta(days=day)
            
            # Generate features for this day
            features_df = self.feature_generator.generate_future_features(
                last_date=start_date - timedelta(days=1) + timedelta(days=day),
                horizon_days=1,
                sku_id=sku_id,
                store_id=store_id,
                historical_data=hist_data,
                predictions=predictions_dict if day > 0 else None
            )
            
            # Predict
            try:
                pred_df = self.predictor.predict(features_df, apply_inverse_transform=True)
                
                # Store predictions for next iteration
                for col in pred_df.columns:
                    if col in predictions_dict:
                        predictions_dict[col].append(float(pred_df[col].iloc[0]))
                
                # Create forecast entry
                forecast_entry = {
                    'date': forecast_date.strftime('%Y-%m-%d'),
                    'sku_id': sku_id,
                    'store_id': store_id
                }
                
                # Add quantile predictions
                for col in pred_df.columns:
                    forecast_entry[col] = int(pred_df[col].iloc[0])
                
                forecasts.append(forecast_entry)
                
                self.logger.info(f"  Day {day+1}/{horizon_days}: {forecast_date.date()} - Q50={forecast_entry['q_50']}")
                
            except Exception as e:
                self.logger.error(f"Prediction failed for day {day+1}: {e}")
                # Use fallback (median of historical data)
                fallback_value = int(hist_data['units_sold'].median()) if 'units_sold' in hist_data.columns else 0
                forecast_entry = {
                    'date': forecast_date.strftime('%Y-%m-%d'),
                    'sku_id': sku_id,
                    'store_id': store_id,
                    'q_02': fallback_value,
                    'q_05': fallback_value,
                    'q_25': fallback_value,
                    'q_50': fallback_value,
                    'q_75': fallback_value,
                    'q_95': fallback_value,
                    'q_98': fallback_value
                }
                forecasts.append(forecast_entry)
        
        result = {
            'sku_id': sku_id,
            'store_id': store_id,
            'forecast_start': start_date.strftime('%Y-%m-%d'),
            'horizon_days': horizon_days,
            'forecasts': forecasts,
            'metadata': {
                'generated_at': datetime.now().isoformat(),
                'historical_data_points': len(hist_data),
                'model_version': '1.0'
            }
        }
        
        self.logger.info(f"[OK] Generated {len(forecasts)} forecasts")
        return result
    
    def forecast_batch(
        self,
        sku_store_pairs: List[Tuple[str, str]],
        horizon_days: int,
        historical_data: pd.DataFrame,
        output_path: Optional[str] = None
    ) -> List[Dict]:
        """
        Forecast for multiple SKU-Store pairs.
        
        Args:
            sku_store_pairs: List of (sku_id, store_id) tuples
            horizon_days: Number of days to forecast
            historical_data: Historical data for all pairs
            output_path: Optional path to save results
            
        Returns:
            List of forecast dictionaries
        """
        self.logger.info(f"Batch forecasting for {len(sku_store_pairs)} SKU-Store pairs")
        
        results = []
        for i, (sku_id, store_id) in enumerate(sku_store_pairs):
            self.logger.info(f"Processing {i+1}/{len(sku_store_pairs)}: SKU={sku_id}, Store={store_id}")
            
            try:
                forecast = self.forecast_ahead(
                    sku_id=sku_id,
                    store_id=store_id,
                    horizon_days=horizon_days,
                    historical_data=historical_data
                )
                results.append(forecast)
            except Exception as e:
                self.logger.error(f"Failed to forecast for SKU={sku_id}, Store={store_id}: {e}")
                continue
        
        # Save if output path provided
        if output_path:
            output_file = Path(output_path)
            output_file.parent.mkdir(parents=True, exist_ok=True)
            
            with open(output_file, 'w') as f:
                json.dump(results, f, indent=2)
            
            self.logger.info(f"[OK] Saved batch forecasts to {output_path}")
        
        return results
    
    def _generate_empty_forecast(self, sku_id: str, store_id: str, horizon_days: int) -> Dict:
        """Generate empty forecast when no historical data available."""
        return {
            'sku_id': sku_id,
            'store_id': store_id,
            'forecast_start': datetime.now().strftime('%Y-%m-%d'),
            'horizon_days': horizon_days,
            'forecasts': [],
            'metadata': {
                'generated_at': datetime.now().isoformat(),
                'historical_data_points': 0,
                'error': 'No historical data available'
            }
        }
