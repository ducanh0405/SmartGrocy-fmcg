"""
Temporal Feature Generator

Generates temporal features for future dates to enable multi-step forecasting.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import logging


class TemporalFeatureGenerator:
    """Generate temporal features for future dates."""
    
    def __init__(self, logger: Optional[logging.Logger] = None):
        """
        Initialize feature generator.
        
        Args:
            logger: Optional logger instance
        """
        self.logger = logger or logging.getLogger(__name__)
    
    def generate_future_features(
        self,
        last_date: pd.Timestamp,
        horizon_days: int,
        sku_id: str,
        store_id: str,
        historical_data: pd.DataFrame,
        predictions: Optional[Dict[str, List[float]]] = None
    ) -> pd.DataFrame:
        """
        Generate features for future dates (T+1 to T+horizon).
        
        Args:
            last_date: Last known date in historical data
            horizon_days: Number of days to forecast ahead
            sku_id: SKU identifier
            store_id: Store identifier
            historical_data: Historical data for this SKU-Store
            predictions: Optional dict of previous predictions for lag features
            
        Returns:
            DataFrame with features for future dates
        """
        self.logger.info(f"Generating features for {horizon_days} days ahead from {last_date.date()}")
        
        future_dates = [last_date + timedelta(days=i+1) for i in range(horizon_days)]
        features_list = []
        
        for i, future_date in enumerate(future_dates):
            features = {}
            
            # Basic identifiers
            features['date'] = future_date
            features['sku_id'] = sku_id
            features['store_id'] = store_id
            
            # Calendar features
            features.update(self._generate_calendar_features(future_date))
            
            # Lag features (using predictions if available)
            features.update(self._generate_lag_features(
                future_date, 
                historical_data, 
                predictions, 
                i
            ))
            
            # Rolling features
            features.update(self._generate_rolling_features(
                future_date,
                historical_data,
                predictions,
                i
            ))
            
            features_list.append(features)
        
        future_df = pd.DataFrame(features_list)
        self.logger.info(f"[OK] Generated {len(future_df)} rows with {len(future_df.columns)} features")
        
        return future_df
    
    def _generate_calendar_features(self, date: pd.Timestamp) -> Dict:
        """Generate calendar-based features."""
        features = {}
        
        # Basic time features
        features['year'] = date.year
        features['month'] = date.month
        features['day'] = date.day
        features['day_of_week'] = date.dayofweek
        features['day_of_year'] = date.dayofyear
        features['week_of_year'] = date.isocalendar()[1]
        features['quarter'] = date.quarter
        
        # Cyclical encoding
        features['month_sin'] = np.sin(2 * np.pi * date.month / 12)
        features['month_cos'] = np.cos(2 * np.pi * date.month / 12)
        features['day_of_week_sin'] = np.sin(2 * np.pi * date.dayofweek / 7)
        features['day_of_week_cos'] = np.cos(2 * np.pi * date.dayofweek / 7)
        features['week_of_year_sin'] = np.sin(2 * np.pi * date.isocalendar()[1] / 52)
        features['week_of_year_cos'] = np.cos(2 * np.pi * date.isocalendar()[1] / 52)
        
        # Binary indicators
        features['is_weekend'] = 1 if date.dayofweek >= 5 else 0
        features['is_month_start'] = 1 if date.day <= 7 else 0
        features['is_month_end'] = 1 if date.day >= 24 else 0
        features['is_quarter_start'] = 1 if date.month in [1, 4, 7, 10] and date.day <= 7 else 0
        features['is_quarter_end'] = 1 if date.month in [3, 6, 9, 12] and date.day >= 24 else 0
        
        # Season
        features['is_summer'] = 1 if date.month in [6, 7, 8] else 0
        features['is_winter'] = 1 if date.month in [12, 1, 2] else 0
        
        # Vietnam holidays (simplified)
        features['is_vn_tet'] = 1 if date.month in [1, 2] else 0
        features['is_vn_independence'] = 1 if (date.month == 9 and date.day == 2) else 0
        
        return features
    
    def _generate_lag_features(
        self,
        future_date: pd.Timestamp,
        historical_data: pd.DataFrame,
        predictions: Optional[Dict[str, List[float]]],
        step: int
    ) -> Dict:
        """Generate lag features using historical data and predictions."""
        features = {}
        
        # Lag periods to generate
        lag_periods = [1, 7, 14, 28]
        
        for lag in lag_periods:
            lag_date = future_date - timedelta(days=lag)
            
            # Check if lag_date is in predictions (for recent lags)
            if predictions and step >= lag:
                # Use predicted value
                pred_idx = step - lag
                if pred_idx < len(predictions.get('q_50', [])):
                    lag_value = predictions['q_50'][pred_idx]
                else:
                    lag_value = 0
            else:
                # Use historical value
                hist_row = historical_data[historical_data['date'] == lag_date]
                if not hist_row.empty and 'units_sold' in hist_row.columns:
                    lag_value = hist_row['units_sold'].iloc[0]
                else:
                    lag_value = 0
            
            features[f'units_sold_lag_{lag}'] = lag_value
            features[f'units_sold_lag_{lag}_scaled'] = lag_value / 100.0  # Simple scaling
        
        return features
    
    def _generate_rolling_features(
        self,
        future_date: pd.Timestamp,
        historical_data: pd.DataFrame,
        predictions: Optional[Dict[str, List[float]]],
        step: int
    ) -> Dict:
        """Generate rolling window features."""
        features = {}
        
        # Windows to compute
        windows = [7, 14, 30]
        
        for window in windows:
            # Collect values for rolling window
            values = []
            for i in range(window):
                lag_date = future_date - timedelta(days=i+1)
                
                # Check predictions first
                if predictions and step > i:
                    pred_idx = step - i - 1
                    if pred_idx < len(predictions.get('q_50', [])):
                        values.append(predictions['q_50'][pred_idx])
                        continue
                
                # Fall back to historical
                hist_row = historical_data[historical_data['date'] == lag_date]
                if not hist_row.empty and 'units_sold' in hist_row.columns:
                    values.append(hist_row['units_sold'].iloc[0])
            
            if values:
                features[f'rolling_mean_{window}d'] = np.mean(values)
                features[f'rolling_std_{window}d'] = np.std(values)
                features[f'rolling_min_{window}d'] = np.min(values)
                features[f'rolling_max_{window}d'] = np.max(values)
                features[f'rolling_range_{window}d'] = np.max(values) - np.min(values)
                
                # Scaled versions
                features[f'rolling_mean_{window}d_scaled'] = np.mean(values) / 100.0
                features[f'rolling_std_{window}d_scaled'] = np.std(values) / 100.0
                features[f'rolling_range_{window}d_scaled'] = (np.max(values) - np.min(values)) / 100.0
            else:
                # Default values if no data
                for stat in ['mean', 'std', 'min', 'max', 'range']:
                    features[f'rolling_{stat}_{window}d'] = 0
                    features[f'rolling_{stat}_{window}d_scaled'] = 0
        
        return features
