"""
Quantile Predictor

Generates predictions using loaded quantile models.
"""

import numpy as np
import pandas as pd
import xgboost as xgb
from typing import Dict, Optional
import logging
from sklearn.preprocessing import LabelEncoder


class QuantilePredictor:
    """Generate predictions from loaded quantile models."""
    
    def __init__(self, models: Dict[float, xgb.Booster], logger: Optional[logging.Logger] = None):
        """
        Initialize predictor.
        
        Args:
            models: Dictionary mapping quantile to trained model
            logger: Optional logger instance
        """
        self.models = models
        self.logger = logger or logging.getLogger(__name__)
        self._encoders: Dict[str, LabelEncoder] = {}
        
    def predict(self, X: pd.DataFrame, apply_inverse_transform: bool = True) -> pd.DataFrame:
        """
        Generate predictions for all quantiles.
        
        Args:
            X: Input features DataFrame
            apply_inverse_transform: Whether to apply expm1 to reverse log1p transformation
            
        Returns:
            DataFrame with quantile predictions
        """
        self.logger.info(f"Generating predictions for {len(X)} samples")
        
        # Get expected features from first model
        first_model = list(self.models.values())[0]
        expected_features = first_model.feature_names
        
        # Create a clean copy to avoid SettingWithCopyWarning
        X_work = X.copy()
        
        # Fill missing features with intelligent defaults
        missing_features = set(expected_features) - set(X_work.columns)
        if missing_features:
            self.logger.warning(f"Missing {len(missing_features)} features, filling with defaults...")
            for feat in missing_features:
                # Intelligent defaults based on feature name
                if 'promo' in feat.lower() or feat.startswith('is_'):
                    X_work[feat] = 0  # Binary features default to 0
                elif 'year' in feat.lower():
                    X_work[feat] = 2024  # Current year
                elif 'month' in feat.lower():
                    X_work[feat] = 1  # Default to January
                elif 'day' in feat.lower():
                    X_work[feat] = 1  # Default to day 1
                else:
                    X_work[feat] = 0  # Numeric features default to 0
        
        # Select only expected features in correct order
        X_filtered = X_work[expected_features].copy()
        
        # Encode categorical features
        X_encoded = self._encode_categorical_features(X_filtered)
        
        # Create DMatrix
        dtest = xgb.DMatrix(X_encoded.values, feature_names=list(X_encoded.columns))
        
        # Generate predictions for each quantile
        predictions = {}
        for quantile, model in sorted(self.models.items()):
            try:
                pred = model.predict(dtest)
                
                # Apply inverse transform if needed (expm1 to reverse log1p)
                if apply_inverse_transform:
                    # Clip to prevent overflow in expm1 (e^20 ≈ 485M is safe upper bound)
                    pred = np.clip(pred, -20, 20)
                    pred = np.expm1(pred)
                    
                    # Handle inf/NaN values before further processing
                    pred = np.nan_to_num(pred, nan=0.0, posinf=1000.0, neginf=0.0)
                    pred = np.maximum(pred, 0)  # Ensure non-negative
                    
                predictions[f'q_{int(quantile*100):02d}'] = pred
                self.logger.info(f"[OK] Generated predictions for quantile {quantile:.2f}")
            except Exception as e:
                self.logger.error(f"Prediction failed for quantile {quantile}: {e}")
                continue
        
        if not predictions:
            raise RuntimeError("All predictions failed")
            
        # Create DataFrame
        pred_df = pd.DataFrame(predictions, index=X.index)
        
        # Replace any remaining NaN/inf before rounding
        pred_df = pred_df.replace([np.inf, -np.inf], np.nan).fillna(0)
        
        # Round to integers (sales are discrete)
        pred_df = pred_df.round().astype(int)
        
        # Ensure quantile ordering (Q02 < Q05 < ... < Q98)
        pred_df = self._enforce_quantile_ordering(pred_df)
        
        self.logger.info(f"[OK] Generated {len(predictions)} quantile predictions")
        return pred_df
    
    def _encode_categorical_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Encode categorical features using LabelEncoder."""
        df_encoded = df.copy()
        
        # Drop date column if present (not needed for prediction)
        if 'date' in df_encoded.columns:
            df_encoded = df_encoded.drop(columns=['date'])
        
        # Select categorical columns (exclude datetime types)
        categorical_cols = df_encoded.select_dtypes(include=['category', 'object']).columns
        
        for col in categorical_cols:
            if col not in self._encoders:
                encoder = LabelEncoder()
                all_values = df[col].dropna().unique()
                encoder.fit(all_values)
                self._encoders[col] = encoder
            
            encoder = self._encoders[col]
            known_categories = set(encoder.classes_)
            df_encoded[col] = df[col].map(lambda x: encoder.transform([x])[0] if x in known_categories else -1)
        
        # Convert to float32, excluding any remaining datetime columns
        datetime_cols = df_encoded.select_dtypes(include=['datetime', 'datetime64']).columns
        if len(datetime_cols) > 0:
            df_encoded = df_encoded.drop(columns=datetime_cols)
        
        return df_encoded.astype(np.float32)
    
    def _enforce_quantile_ordering(self, predictions: pd.DataFrame) -> pd.DataFrame:
        """
        Enforce monotonic quantile ordering: Q02 <= Q05 <= ... <= Q98.
        
        Args:
            predictions: DataFrame with quantile predictions
            
        Returns:
            DataFrame with corrected quantile ordering
        """
        quantile_cols = sorted([col for col in predictions.columns if col.startswith('q_')])
        
        if len(quantile_cols) < 2:
            return predictions
        
        corrected = predictions.copy()
        
        # Forward pass: ensure each quantile >= previous
        for i in range(1, len(quantile_cols)):
            prev_col = quantile_cols[i-1]
            curr_col = quantile_cols[i]
            corrected[curr_col] = np.maximum(corrected[curr_col], corrected[prev_col])
        
        violations_fixed = (predictions != corrected).sum().sum()
        if violations_fixed > 0:
            self.logger.info(f"Fixed {violations_fixed} quantile ordering violations")
        
        return corrected
