"""
Quantile Predictor

Generates predictions using loaded quantile models.
Includes hybrid cold start handling for new SKUs.
"""

import logging
from pathlib import Path
from typing import Dict, List, Optional, Union

import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.preprocessing import LabelEncoder

from .cold_start import ColdStartEstimator


class QuantilePredictor:
    """
    Generate predictions from loaded quantile models.
    
    Features:
    - Multi-quantile prediction (Q02, Q05, ..., Q98)
    - Hybrid cold start handling (XGBoost + fallback for new SKUs)
    - Automatic quantile ordering enforcement
    """

    def __init__(
        self,
        models: Dict[float, xgb.Booster],
        cold_start_estimator: Optional[ColdStartEstimator] = None,
        logger: Optional[logging.Logger] = None,
    ):
        """
        Initialize predictor.

        Args:
            models: Dictionary mapping quantile to trained model
            cold_start_estimator: Optional pre-fitted ColdStartEstimator
            logger: Optional logger instance
        """
        self.models = models
        self.cold_start_estimator = cold_start_estimator
        self.logger = logger or logging.getLogger(__name__)
        self._encoders: Dict[str, LabelEncoder] = {}

    def fit_cold_start(
        self,
        train_df: pd.DataFrame,
        target_col: str = "units_sold",
        sku_col: str = "sku_id",
        category_col: str = "category",
        brand_col: str = "brand",
    ) -> "QuantilePredictor":
        """
        Fit the cold start estimator on training data.
        
        Call this BEFORE training XGBoost models (leakage-safe).

        Args:
            train_df: Training DataFrame
            target_col: Target column name
            sku_col: SKU identifier column
            category_col: Category column name
            brand_col: Brand column name

        Returns:
            self
        """
        self.logger.info("[QuantilePredictor] Fitting cold start estimator...")
        
        self.cold_start_estimator = ColdStartEstimator(
            target_col=target_col,
            category_col=category_col,
            brand_col=brand_col,
            agg_method="median",
            logger=self.logger,
        )
        self.cold_start_estimator.fit(train_df, sku_col=sku_col)
        
        return self

    def predict(
        self,
        X: pd.DataFrame,
        apply_inverse_transform: bool = True,
        use_cold_start: bool = True,
        sku_col: str = "sku_id",
    ) -> pd.DataFrame:
        """
        Generate predictions for all quantiles with cold start handling.

        Args:
            X: Input features DataFrame
            apply_inverse_transform: Whether to apply expm1 to reverse log1p transformation
            use_cold_start: Whether to use cold start fallback for new SKUs
            sku_col: SKU column name for detecting new SKUs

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
            self.logger.warning(
                f"Missing {len(missing_features)} features, filling with defaults..."
            )
            for feat in missing_features:
                # Intelligent defaults based on feature name
                if "promo" in feat.lower() or feat.startswith("is_"):
                    X_work[feat] = 0  # Binary features default to 0
                elif "year" in feat.lower():
                    X_work[feat] = 2024  # Current year
                elif "month" in feat.lower():
                    X_work[feat] = 1  # Default to January
                elif "day" in feat.lower():
                    X_work[feat] = 1  # Default to day 1
                else:
                    X_work[feat] = 0  # Numeric features default to 0

        # Select only expected features in correct order
        X_filtered = X_work[expected_features].copy()

        # Encode categorical features
        X_encoded = self._encode_categorical_features(X_filtered)

        # Create DMatrix
        dtest = xgb.DMatrix(X_encoded.values, feature_names=list(X_encoded.columns))

        # Generate XGBoost predictions for each quantile
        xgb_predictions = {}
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

                xgb_predictions[f"q_{int(quantile * 100):02d}"] = pred
                self.logger.info(
                    f"[OK] Generated predictions for quantile {quantile:.2f}"
                )
            except Exception as e:
                self.logger.error(f"Prediction failed for quantile {quantile}: {e}")
                continue

        if not xgb_predictions:
            raise RuntimeError("All predictions failed")

        # Create DataFrame with XGBoost predictions
        pred_df = pd.DataFrame(xgb_predictions, index=X.index)

        # Apply cold start handling if available and enabled
        if use_cold_start and self.cold_start_estimator is not None:
            pred_df = self._apply_cold_start_fallback(
                pred_df, X, sku_col
            )

        # Replace any remaining NaN/inf before rounding
        pred_df = pred_df.replace([np.inf, -np.inf], np.nan).fillna(0)

        # Round to integers (sales are discrete)
        pred_df = pred_df.round().astype(int)

        # Ensure quantile ordering (Q02 < Q05 < ... < Q98)
        pred_df = self._enforce_quantile_ordering(pred_df)

        self.logger.info(f"[OK] Generated {len(xgb_predictions)} quantile predictions")
        return pred_df

    def _apply_cold_start_fallback(
        self,
        pred_df: pd.DataFrame,
        X: pd.DataFrame,
        sku_col: str,
    ) -> pd.DataFrame:
        """
        Apply cold start fallback for new SKUs.

        Args:
            pred_df: DataFrame with XGBoost predictions
            X: Original input DataFrame
            sku_col: SKU column name

        Returns:
            DataFrame with hybrid predictions
        """
        # Identify new SKUs
        new_sku_mask = self.cold_start_estimator.is_new_sku(X, sku_col=sku_col)
        n_new_skus = new_sku_mask.sum()

        if n_new_skus == 0:
            self.logger.info("[ColdStart] No new SKUs detected, using XGBoost predictions")
            return pred_df

        self.logger.info(f"[ColdStart] Detected {n_new_skus} new SKUs, applying fallback...")

        # Generate cold start predictions (single value per row)
        cold_start_preds = self.cold_start_estimator.predict(X)

        # Apply cold start predictions to all quantile columns for new SKUs
        # Use different scaling for different quantiles
        quantile_cols = [col for col in pred_df.columns if col.startswith("q_")]
        
        for col in quantile_cols:
            # Extract quantile value (e.g., "q_50" -> 0.50)
            quantile_value = int(col.split("_")[1]) / 100
            
            # Scale cold start prediction based on quantile
            # Lower quantiles get smaller values, higher get larger
            if quantile_value <= 0.5:
                # For Q02-Q50: scale down based on how far from median
                scale = 0.5 + quantile_value  # 0.52 to 1.0
            else:
                # For Q51-Q98: scale up based on how far from median
                scale = 1.0 + (quantile_value - 0.5)  # 1.0 to 1.48
            
            scaled_pred = cold_start_preds * scale
            
            # Apply to new SKUs only
            pred_df.loc[new_sku_mask, col] = scaled_pred.loc[new_sku_mask]

        self.logger.info(f"[ColdStart] Applied fallback to {n_new_skus} rows")
        return pred_df

    def _encode_categorical_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Encode categorical features using LabelEncoder."""
        df_encoded = df.copy()

        # Drop date column if present (not needed for prediction)
        if "date" in df_encoded.columns:
            df_encoded = df_encoded.drop(columns=["date"])

        # Select categorical columns (exclude datetime types)
        categorical_cols = df_encoded.select_dtypes(
            include=["category", "object"]
        ).columns

        for col in categorical_cols:
            if col not in self._encoders:
                encoder = LabelEncoder()
                all_values = df[col].dropna().unique()
                encoder.fit(all_values)
                self._encoders[col] = encoder

            encoder = self._encoders[col]
            known_categories = set(encoder.classes_)
            df_encoded[col] = df[col].map(
                lambda x, enc=encoder, cats=known_categories: enc.transform([x])[0]
                if x in cats
                else -1
            )

        # Convert to float32, excluding any remaining datetime columns
        datetime_cols = df_encoded.select_dtypes(
            include=["datetime", "datetime64"]
        ).columns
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
        quantile_cols = sorted(
            [col for col in predictions.columns if col.startswith("q_")]
        )

        if len(quantile_cols) < 2:
            return predictions

        corrected = predictions.copy()

        # Forward pass: ensure each quantile >= previous
        for i in range(1, len(quantile_cols)):
            prev_col = quantile_cols[i - 1]
            curr_col = quantile_cols[i]
            corrected[curr_col] = np.maximum(corrected[curr_col], corrected[prev_col])

        violations_fixed = (predictions != corrected).sum().sum()
        if violations_fixed > 0:
            self.logger.info(f"Fixed {violations_fixed} quantile ordering violations")

        return corrected

    def save_cold_start(self, path: Union[str, Path]) -> None:
        """
        Save cold start estimator to file.

        Args:
            path: Path to save file
        """
        if self.cold_start_estimator is None:
            raise ValueError("No cold start estimator fitted")
        
        self.cold_start_estimator.save(path)

    def load_cold_start(self, path: Union[str, Path]) -> "QuantilePredictor":
        """
        Load cold start estimator from file.

        Args:
            path: Path to load from

        Returns:
            self
        """
        self.cold_start_estimator = ColdStartEstimator(logger=self.logger)
        self.cold_start_estimator.load(path)
        return self

