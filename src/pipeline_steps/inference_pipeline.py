#!/usr/bin/env python3
"""
Inference Pipeline
==================

Production inference/prediction pipeline for generating forecasts.

Uses trained models to:
1. Load and preprocess new data
2. Apply same feature engineering as training
3. Generate quantile predictions
4. Post-process predictions (bias correction, calibration)
"""

import pandas as pd
import numpy as np
from pathlib import Path
from dataclasses import dataclass
from typing import Optional, Dict, Any, List, Union
import json

# Import configuration and schema
from src.core.config import get_config
from src.core.config.schema import DataSchema, get_schema


@dataclass
class InferenceResult:
    """Result container for inference pipeline."""
    success: bool
    predictions: Optional[pd.DataFrame] = None
    quantiles: List[float] = None
    elapsed_time: float = 0.0
    error_message: Optional[str] = None


class InferencePipeline:
    """
    Production inference pipeline for generating predictions.
    
    Applies the same preprocessing and feature engineering as training,
    then uses trained models to generate quantile predictions.
    """
    
    DEFAULT_MODEL_PATH = Path("models/xgboost_quantile")
    
    def __init__(
        self, 
        config=None, 
        schema: DataSchema = None,
        model_path: Union[str, Path] = None
    ):
        """
        Initialize inference pipeline.
        
        Args:
            config: Pipeline configuration
            schema: Data schema mapping
            model_path: Path to trained models directory
        """
        self.config = config or get_config()
        self.schema = schema or get_schema(self.config)
        self.model_path = Path(model_path) if model_path else self.DEFAULT_MODEL_PATH
        
        # Lazy-load models
        self._models = None
        self._calibrator = None
    
    def load_models(self) -> Dict[float, Any]:
        """
        Load trained XGBoost quantile models.
        
        Returns:
            Dictionary mapping quantile -> model
        """
        if self._models is not None:
            return self._models
        
        import xgboost as xgb
        
        models = {}
        model_files = list(self.model_path.glob("xgboost_quantile_q_*.json"))
        
        if not model_files:
            raise FileNotFoundError(f"No model files found in {self.model_path}")
        
        for model_file in model_files:
            # Parse quantile from filename: xgboost_quantile_q_05.json -> 0.05
            quantile_str = model_file.stem.split("_q_")[-1]
            quantile = int(quantile_str) / 100.0
            
            model = xgb.Booster()
            model.load_model(str(model_file))
            models[quantile] = model
            
        print(f"✅ Loaded {len(models)} quantile models from {self.model_path}")
        self._models = models
        return models
    
    def load_calibrator(self):
        """Load CQR calibrator if available."""
        calibrator_path = self.model_path / "cqr_calibrator.json"
        if calibrator_path.exists():
            try:
                # Dynamic import for numeric directory (5_model)
                import importlib.util
                cqr_path = Path(__file__).parent.parent / "5_model" / "cqr_calibrator.py"
                if cqr_path.exists():
                    spec = importlib.util.spec_from_file_location("cqr_module", cqr_path)
                    cqr_module = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(cqr_module)
                    CQRCalibrator = cqr_module.CQRCalibrator
                    self._calibrator = CQRCalibrator.load(calibrator_path)
                    print(f"✅ Loaded CQR calibrator from {calibrator_path}")
            except Exception as e:
                print(f"⚠️  Could not load calibrator: {e}")
        return self._calibrator
    
    def preprocess(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Preprocess input data for inference.
        
        Args:
            df: Raw input DataFrame
            
        Returns:
            Preprocessed DataFrame
        """
        # Ensure date column is datetime
        if self.schema.date_column in df.columns:
            if not pd.api.types.is_datetime64_any_dtype(df[self.schema.date_column]):
                df[self.schema.date_column] = pd.to_datetime(df[self.schema.date_column])
        
        # Sort by temporal order
        key_cols = [
            self.schema.store_id_column,
            self.schema.sku_id_column,
            self.schema.date_column
        ]
        existing_keys = [c for c in key_cols if c in df.columns]
        if existing_keys:
            df = df.sort_values(existing_keys).reset_index(drop=True)
        
        return df
    
    def engineer_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Apply feature engineering to input data.
        
        Args:
            df: Preprocessed DataFrame
            
        Returns:
            DataFrame with engineered features
        """
        try:
            # Import feature engineering pipeline
            import sys
            import importlib.util
            from pathlib import Path as PathLib
            
            src_root = PathLib(__file__).parent.parent
            fe_path = src_root / "3_feature_enrichment" / "pipeline_orchestrator.py"
            
            if fe_path.exists():
                spec = importlib.util.spec_from_file_location("fe_module", fe_path)
                fe_module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(fe_module)
                
                pipeline = fe_module.FeatureEngineeringPipeline()
                df = pipeline.run_complete_pipeline(df)
                print(f"✅ Feature engineering complete: {df.shape[1]} features")
            else:
                print("⚠️  Feature engineering module not found, using raw features")
                
        except Exception as e:
            print(f"⚠️  Feature engineering failed: {e}")
            
        return df
    
    def predict(
        self, 
        input_data: Union[pd.DataFrame, str, Path],
        apply_calibration: bool = True,
        apply_integer_rounding: bool = True
    ) -> InferenceResult:
        """
        Generate predictions for input data.
        
        Args:
            input_data: DataFrame, CSV path, or Parquet path
            apply_calibration: Whether to apply CQR calibration
            apply_integer_rounding: Whether to round predictions to integers
            
        Returns:
            InferenceResult with predictions DataFrame
        """
        import time
        start_time = time.time()
        
        try:
            # Load data if path provided
            if isinstance(input_data, (str, Path)):
                path = Path(input_data)
                if path.suffix == '.csv':
                    df = pd.read_csv(path)
                elif path.suffix == '.parquet':
                    df = pd.read_parquet(path)
                else:
                    raise ValueError(f"Unsupported file format: {path.suffix}")
                print(f"📥 Loaded data: {df.shape[0]:,} rows × {df.shape[1]} columns")
            else:
                df = input_data.copy()
            
            # Load models
            models = self.load_models()
            quantiles = sorted(models.keys())
            
            # Preprocess
            print("🧹 Preprocessing data...")
            df = self.preprocess(df)
            
            # Feature engineering
            print("🔧 Engineering features...")
            df_features = self.engineer_features(df)
            
            # Remove non-feature columns
            exclude_cols = [
                self.schema.date_column,
                self.schema.store_id_column,
                self.schema.sku_id_column,
                self.schema.target_column,
            ]
            feature_cols = [c for c in df_features.columns if c not in exclude_cols]
            X = df_features[feature_cols]
            
            # Generate predictions
            print("🔮 Generating predictions...")
            import xgboost as xgb
            dmatrix = xgb.DMatrix(X)
            
            predictions = {}
            for quantile, model in models.items():
                preds = model.predict(dmatrix)
                predictions[f"q_{int(quantile*100):02d}"] = preds
            
            pred_df = pd.DataFrame(predictions)
            
            # Add key columns back
            for col in [self.schema.store_id_column, self.schema.sku_id_column, self.schema.date_column]:
                if col in df.columns:
                    pred_df[col] = df[col].values[:len(pred_df)]
            
            # Apply calibration if requested
            if apply_calibration and self._calibrator is None:
                self.load_calibrator()
                
            if apply_calibration and self._calibrator is not None:
                print("🎯 Applying CQR calibration...")
                pred_df = self._calibrator.calibrate(pred_df)
            
            # Apply integer rounding if requested
            if apply_integer_rounding:
                print("🔢 Applying integer rounding...")
                for col in pred_df.columns:
                    if col.startswith("q_"):
                        pred_df[col] = pred_df[col].clip(lower=0).round().astype(int)
            
            elapsed = time.time() - start_time
            
            print(f"\n✅ Inference complete!")
            print(f"   Predictions: {pred_df.shape[0]:,} rows")
            print(f"   Quantiles: {quantiles}")
            print(f"   Time: {elapsed:.1f}s")
            
            return InferenceResult(
                success=True,
                predictions=pred_df,
                quantiles=quantiles,
                elapsed_time=elapsed
            )
            
        except Exception as e:
            elapsed = time.time() - start_time
            import traceback
            traceback.print_exc()
            
            return InferenceResult(
                success=False,
                elapsed_time=elapsed,
                error_message=str(e)
            )
    
    def predict_and_save(
        self,
        input_data: Union[pd.DataFrame, str, Path],
        output_path: Union[str, Path],
        **kwargs
    ) -> InferenceResult:
        """
        Generate predictions and save to file.
        
        Args:
            input_data: Input data
            output_path: Path to save predictions (CSV or Parquet)
            **kwargs: Additional arguments for predict()
            
        Returns:
            InferenceResult
        """
        result = self.predict(input_data, **kwargs)
        
        if result.success and result.predictions is not None:
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            if output_path.suffix == '.csv':
                result.predictions.to_csv(output_path, index=False)
            else:
                result.predictions.to_parquet(output_path, index=False)
                
            print(f"💾 Predictions saved to: {output_path}")
        
        return result


def run_inference(
    input_path: str,
    output_path: str = None,
    model_path: str = None
) -> InferenceResult:
    """
    Convenience function to run inference pipeline.
    
    Args:
        input_path: Path to input data
        output_path: Optional path to save predictions
        model_path: Optional custom model path
        
    Returns:
        InferenceResult
    """
    pipeline = InferencePipeline(model_path=model_path)
    
    if output_path:
        return pipeline.predict_and_save(input_path, output_path)
    else:
        return pipeline.predict(input_path)
