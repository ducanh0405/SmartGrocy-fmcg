"""
Forecast Output Formatter

Formats predictions into standardized JSON output.
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
import pandas as pd
import numpy as np
import logging


class ForecastFormatter:
    """Format demand forecasts into standardized output format."""
    
    def __init__(self, logger: Optional[logging.Logger] = None):
        """
        Initialize formatter.
        
        Args:
            logger: Optional logger instance
        """
        self.logger = logger or logging.getLogger(__name__)
    
    def format_forecasts(
        self,
        predictions: pd.DataFrame,
        features: pd.DataFrame,
        metadata: Optional[Dict] = None
    ) -> Dict:
        """
        Format predictions into standardized JSON structure.
        
        Args:
            predictions: DataFrame with quantile predictions
            features: Original features DataFrame (for store_id, sku_id, date)
            metadata: Optional training metadata
            
        Returns:
            Formatted forecast dictionary
        """
        self.logger.info("Formatting forecasts...")
        
        # Extract quantile columns
        quantile_cols = sorted([col for col in predictions.columns if col.startswith('q_')])
        
        # Build forecast records
        forecast_records = []
        for idx in predictions.index:
            record = {
                "store_id": str(features.loc[idx, 'store_id']) if 'store_id' in features.columns else None,
                "sku_id": str(features.loc[idx, 'sku_id']) if 'sku_id' in features.columns else None,
                "date": str(features.loc[idx, 'date']) if 'date' in features.columns else None,
            }
            
            # Add quantile predictions
            for col in quantile_cols:
                record[col] = int(predictions.loc[idx, col])
            
            # Calculate confidence interval (Q05 to Q95)
            if 'q_05' in predictions.columns and 'q_95' in predictions.columns:
                record['confidence_interval'] = [
                    int(predictions.loc[idx, 'q_05']),
                    int(predictions.loc[idx, 'q_95'])
                ]
            
            # Expected demand (median)
            if 'q_50' in predictions.columns:
                record['expected_demand'] = int(predictions.loc[idx, 'q_50'])
            
            forecast_records.append(record)
        
        # Build metadata
        forecast_metadata = {
            "model_version": metadata.get("model_version", "1.0") if metadata else "1.0",
            "coverage": metadata.get("coverage", None) if metadata else None,
            "wmape": metadata.get("wmape", None) if metadata else None,
            "r2_score": metadata.get("r2_score", None) if metadata else None,
            "total_predictions": len(forecast_records),
            "quantiles_available": quantile_cols
        }
        
        # Build final output
        output = {
            "forecast_date": datetime.now().strftime("%Y-%m-%d"),
            "predictions": forecast_records,
            "metadata": forecast_metadata
        }
        
        self.logger.info(f"[OK] Formatted {len(forecast_records)} forecasts")
        return output
    
    def save_forecasts(self, forecasts: Dict, output_path: str) -> None:
        """
        Save forecasts to JSON file.
        
        Args:
            forecasts: Formatted forecasts dictionary
            output_path: Path to save JSON file
        """
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_file, 'w') as f:
            json.dump(forecasts, f, indent=2)
        
        self.logger.info(f"[OK] Saved forecasts to {output_file}")
    
    def get_summary_statistics(self, predictions: pd.DataFrame) -> Dict:
        """
        Calculate summary statistics for forecasts.
        
        Args:
            predictions: DataFrame with quantile predictions
            
        Returns:
            Dictionary with summary statistics
        """
        stats = {}
        
        # Overall statistics from median
        if 'q_50' in predictions.columns:
            stats['median_forecast'] = {
                'mean': float(predictions['q_50'].mean()),
                'std': float(predictions['q_50'].std()),
                'min': int(predictions['q_50'].min()),
                'max': int(predictions['q_50'].max()),
                'total_demand': int(predictions['q_50'].sum())
            }
        
        # Confidence interval width
        if 'q_05' in predictions.columns and 'q_95' in predictions.columns:
            interval_width = predictions['q_95'] - predictions['q_05']
            stats['confidence_interval'] = {
                'avg_width': float(interval_width.mean()),
                'min_width': int(interval_width.min()),
                'max_width': int(interval_width.max())
            }
        
        return stats
