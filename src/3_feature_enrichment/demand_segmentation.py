"""
Demand Segmentation Features Module

This module creates demand velocity segmentation features to improve model performance.
Segments products into high/medium/low velocity based on sales volume and frequency.

Features Created:
- demand_segment: Product velocity category (high/medium/low)
- segment_avg_sales: Average sales for the segment
- segment_sales_std: Sales std for segment variability
- segment_trend: Trend coefficient for segment
- relative_to_segment_mean: Product performance vs segment mean
- segment_x_store_interaction: Segment and store cluster interaction

Time Complexity: O(N log N) for groupby operations
Space Complexity: O(N) for temporary aggregations
"""

from pathlib import Path
from typing import Dict, List, Optional, Tuple
import numpy as np
import pandas as pd
from dataclasses import dataclass


@dataclass
class SegmentationConfig:
    """Configuration for demand segmentation."""
    high_velocity_threshold: float = 0.7  # Top 30% by sales volume
    low_velocity_threshold: float = 0.3   # Bottom 30% by sales volume
    segment_window_days: int = 30         # Rolling window for segment stats
    min_observations: int = 5             # Minimum observations per segment


class DemandSegmentation:
    """
    Creates demand segmentation features based on product velocity.
    
    Products are segmented into:
    - High velocity: Fast-moving items (top 30% by sales)
    - Medium velocity: Normal items (middle 40%)
    - Low velocity: Slow-moving items (bottom 30%)
    
    This helps the model learn different patterns for different product types.
    """
    
    def __init__(self, config: Optional[SegmentationConfig] = None):
        self.config = config or SegmentationConfig()
        self._segment_stats: Dict[str, Dict] = {}
        
    def create_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Create demand segmentation features.
        
        Args:
            df: DataFrame with required columns (sku_id, store_id, date, quantity_sold)
            
        Returns:
            DataFrame with segmentation features added
        """
        print("[DemandSegmentation] Creating demand segmentation features...")
        
        # Validate required columns
        required_cols = ['sku_id', 'date', 'quantity_sold']
        missing = [c for c in required_cols if c not in df.columns]
        if missing:
            print(f"[DemandSegmentation] Warning: Missing columns {missing}, using available columns")
            
        df = df.copy()
        
        # Step 1: Calculate product velocity metrics
        df = self._calculate_velocity_metrics(df)
        
        # Step 2: Assign demand segments
        df = self._assign_segments(df)
        
        # Step 3: Create segment-based features
        df = self._create_segment_features(df)
        
        # Step 4: Create interaction features
        df = self._create_interaction_features(df)
        
        print(f"[DemandSegmentation] Created {self._count_new_features()} segmentation features")
        return df
    
    def _calculate_velocity_metrics(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate product velocity metrics."""
        if 'sku_id' not in df.columns or 'quantity_sold' not in df.columns:
            return df
            
        # Calculate average daily sales per SKU
        sku_stats = df.groupby('sku_id')['quantity_sold'].agg([
            ('sku_avg_daily_sales', 'mean'),
            ('sku_total_sales', 'sum'),
            ('sku_sales_std', 'std'),
            ('sku_sales_count', 'count')
        ]).reset_index()
        
        # Fill NaN std with 0
        sku_stats['sku_sales_std'] = sku_stats['sku_sales_std'].fillna(0)
        
        # Merge back
        df = df.merge(sku_stats, on='sku_id', how='left')
        
        return df
    
    def _assign_segments(self, df: pd.DataFrame) -> pd.DataFrame:
        """Assign demand velocity segments to products."""
        if 'sku_avg_daily_sales' not in df.columns:
            df['demand_segment'] = 1  # Default to medium
            df['demand_segment_name'] = 'medium'
            return df
            
        # Calculate quantiles for segmentation
        q_low = df['sku_avg_daily_sales'].quantile(self.config.low_velocity_threshold)
        q_high = df['sku_avg_daily_sales'].quantile(self.config.high_velocity_threshold)
        
        # Assign segments: 0=low, 1=medium, 2=high
        df['demand_segment'] = np.select(
            [
                df['sku_avg_daily_sales'] <= q_low,
                df['sku_avg_daily_sales'] >= q_high
            ],
            [0, 2],
            default=1
        )
        
        # Segment names for interpretability
        segment_map = {0: 'low', 1: 'medium', 2: 'high'}
        df['demand_segment_name'] = df['demand_segment'].map(segment_map)
        
        # Store segment boundaries
        self._segment_stats['boundaries'] = {
            'low_threshold': q_low,
            'high_threshold': q_high
        }
        
        return df
    
    def _create_segment_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create features based on segment membership."""
        if 'demand_segment' not in df.columns:
            return df
            
        # Calculate segment-level statistics
        segment_stats = df.groupby('demand_segment')['quantity_sold'].agg([
            ('segment_avg_sales', 'mean'),
            ('segment_median_sales', 'median'),
            ('segment_sales_std', 'std'),
            ('segment_sales_min', 'min'),
            ('segment_sales_max', 'max')
        ]).reset_index()
        
        # Merge segment stats
        df = df.merge(segment_stats, on='demand_segment', how='left')
        
        # Relative performance within segment
        df['relative_to_segment_mean'] = (
            df['quantity_sold'] / df['segment_avg_sales'].replace(0, 1)
        ).clip(-10, 10)
        
        df['relative_to_segment_median'] = (
            df['quantity_sold'] / df['segment_median_sales'].replace(0, 1)
        ).clip(-10, 10)
        
        # Segment volatility coefficient (CV = std/mean)
        df['segment_cv'] = (
            df['segment_sales_std'] / df['segment_avg_sales'].replace(0, 1)
        ).fillna(0)
        
        return df
    
    def _create_interaction_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create interaction features between segment and other dimensions."""
        if 'demand_segment' not in df.columns:
            return df
            
        # Segment x Store interaction (if store_id exists)
        if 'store_id' in df.columns:
            # Create segment-store combination
            df['segment_store_id'] = (
                df['demand_segment'].astype(str) + '_' + df['store_id'].astype(str)
            )
            
            # Simple encoding for XGBoost compatibility
            segment_store_stats = df.groupby('segment_store_id')['quantity_sold'].agg([
                ('segment_store_avg', 'mean'),
                ('segment_store_std', 'std')
            ]).reset_index()
            segment_store_stats['segment_store_std'] = segment_store_stats['segment_store_std'].fillna(0)
            
            df = df.merge(segment_store_stats, on='segment_store_id', how='left')
            
            # Drop temporary column
            df.drop(columns=['segment_store_id'], inplace=True, errors='ignore')
        
        # Segment x Day of week interaction (if date exists)
        if 'day_of_week' in df.columns:
            df['segment_x_dow'] = df['demand_segment'] * 10 + df['day_of_week']
        elif 'date' in df.columns:
            try:
                df['temp_dow'] = pd.to_datetime(df['date']).dt.dayofweek
                df['segment_x_dow'] = df['demand_segment'] * 10 + df['temp_dow']
                df.drop(columns=['temp_dow'], inplace=True, errors='ignore')
            except Exception:
                pass
                
        return df
    
    def _count_new_features(self) -> int:
        """Count number of new features created."""
        return 12  # Approximate count of new features
    
    def get_feature_names(self) -> List[str]:
        """Return list of feature names created by this module."""
        return [
            'sku_avg_daily_sales',
            'sku_total_sales',
            'sku_sales_std',
            'sku_sales_count',
            'demand_segment',
            'demand_segment_name',
            'segment_avg_sales',
            'segment_median_sales',
            'segment_sales_std',
            'segment_sales_min',
            'segment_sales_max',
            'relative_to_segment_mean',
            'relative_to_segment_median',
            'segment_cv',
            'segment_store_avg',
            'segment_store_std',
            'segment_x_dow'
        ]


def add_demand_segmentation_features(df: pd.DataFrame, config: Optional[SegmentationConfig] = None) -> pd.DataFrame:
    """
    Convenience function to add demand segmentation features.
    
    Args:
        df: Input DataFrame
        config: Optional segmentation configuration
        
    Returns:
        DataFrame with segmentation features
    """
    segmenter = DemandSegmentation(config)
    return segmenter.create_features(df)
