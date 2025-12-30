"""
Model Loader for XGBoost Quantile Models

Loads trained quantile regression models from disk.
"""

import json
from pathlib import Path
from typing import Dict, List, Optional
import xgboost as xgb
import logging


class ModelLoader:
    """Load trained XGBoost quantile models from disk."""
    
    def __init__(self, models_dir: str = "models/xgboost_quantile", logger: Optional[logging.Logger] = None):
        """
        Initialize model loader.
        
        Args:
            models_dir: Directory containing trained models
            logger: Optional logger instance
        """
        self.models_dir = Path(models_dir)
        self.logger = logger or logging.getLogger(__name__)
        self.models: Dict[float, xgb.Booster] = {}
        self.metadata: Optional[Dict] = None
        
    def load_all_models(self, quantiles: List[float] = None) -> Dict[float, xgb.Booster]:
        """
        Load all quantile models.
        
        Args:
            quantiles: List of quantiles to load. If None, loads all available.
            
        Returns:
            Dictionary mapping quantile to model
        """
        if quantiles is None:
            # Default quantiles from training
            quantiles = [0.02, 0.05, 0.25, 0.50, 0.75, 0.95, 0.98]
        
        self.logger.info(f"Loading {len(quantiles)} quantile models from {self.models_dir}")
        
        for quantile in quantiles:
            model_path = self.models_dir / f"xgboost_quantile_q_{int(quantile*100):02d}.json"
            
            if not model_path.exists():
                self.logger.warning(f"Model file not found: {model_path}")
                continue
                
            try:
                model = xgb.Booster()
                model.load_model(str(model_path))
                self.models[quantile] = model
                self.logger.info(f"[OK] Loaded quantile {quantile:.2f} from {model_path.name}")
            except Exception as e:
                self.logger.error(f"Failed to load model for quantile {quantile}: {e}")
                
        if not self.models:
            raise RuntimeError("No models could be loaded")
            
        self.logger.info(f"Successfully loaded {len(self.models)} quantile models")
        return self.models
    
    def load_metadata(self) -> Dict:
        """
        Load training metadata.
        
        Returns:
            Training metadata dictionary
        """
        metadata_path = self.models_dir / "training_metadata.json"
        
        if not metadata_path.exists():
            self.logger.warning(f"Metadata file not found: {metadata_path}")
            return {}
            
        try:
            with open(metadata_path, 'r') as f:
                self.metadata = json.load(f)
            self.logger.info("[OK] Loaded training metadata")
            return self.metadata
        except Exception as e:
            self.logger.error(f"Failed to load metadata: {e}")
            return {}
    
    def get_model_info(self) -> Dict:
        """
        Get information about loaded models.
        
        Returns:
            Dictionary with model information
        """
        return {
            "models_loaded": len(self.models),
            "quantiles": sorted(list(self.models.keys())),
            "models_dir": str(self.models_dir),
            "metadata": self.metadata
        }
