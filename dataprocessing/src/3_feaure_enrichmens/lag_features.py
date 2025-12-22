"""Lag Features Engineering Module

Comprehensive lag feature engineering for demand forecasting.
Creates single lags, rolling statistics, year-over-year, week-over-week, and month-over-month features.
"""

import pandas as pd
import numpy as np
from typing import List, Tuple
import warnings
warnings.filterwarnings('ignore')


class LagFeatureEngineer:
    """Engineer lag-based features for time series forecasting."""
    
    def __init__(self, lag_windows: List[int] = None, rolling_windows: List[int] = None):
        """
        Initialize lag feature engineer.
        
        Args:
            lag_windows: List of lag days [1, 3, 7, 14, 28, 60, 90]
            rolling_windows: List of rolling window days [7, 14, 28, 60]
        """
        self.lag_windows = lag_windows or [1, 3, 7, 14, 28, 60, 90]
        self.rolling_windows = rolling_windows or [7, 14, 28, 60]
        self.created_features = []
    
    def engineer_lag_features(self, df: pd.DataFrame, 
                             target_col: str = 'units_sold',
                             group_cols: List[str] = None) -> pd.DataFrame:
        """
        Create comprehensive lag features.
        
        Args:
            df: Input dataframe
            target_col: Target column name
            group_cols: Columns to group by (e.g., ['store_id', 'sku_id'])
            
        Returns:
            DataFrame with lag features added
        """
        if group_cols is None:
            group_cols = ['store_id', 'sku_id']
        
        df = df.copy()
        self.created_features = []
        
        print("[LAG FEATURES] Creating single lags...")
        # Single lags for target
        for lag in self.lag_windows:
            feature_name = f'{target_col}_lag_{lag}d'
            df[feature_name] = df.groupby(group_cols)[target_col].shift(lag)
            self.created_features.append(feature_name)
        
        # Single lags for price
        print("[LAG FEATURES] Creating price lags...")
        for lag in self.lag_windows:
            feature_name = f'price_lag_{lag}d'
            if 'price' in df.columns:
                df[feature_name] = df.groupby(group_cols)['price'].shift(lag)
                self.created_features.append(feature_name)
        
        # Rolling statistics on lags
        print("[LAG FEATURES] Creating rolling statistics...")
        for window in self.rolling_windows:
            # Mean
            feature_name = f'{target_col}_lag_{window}d_mean'
            df[feature_name] = (
                df.groupby(group_cols)[target_col]
                .shift(1)
                .rolling(window=window, min_periods=1)
                .mean()
                .reset_index(drop=True)
            )
            self.created_features.append(feature_name)
            
            # Standard deviation
            feature_name = f'{target_col}_lag_{window}d_std'
            df[feature_name] = (
                df.groupby(group_cols)[target_col]
                .shift(1)
                .rolling(window=window, min_periods=1)
                .std()
                .reset_index(drop=True)
            )
            self.created_features.append(feature_name)
            
            # Median
            feature_name = f'{target_col}_lag_{window}d_median'
            df[feature_name] = (
                df.groupby(group_cols)[target_col]
                .shift(1)
                .rolling(window=window, min_periods=1)
                .median()
                .reset_index(drop=True)
            )
            self.created_features.append(feature_name)
        
        # Year-over-year, week-over-week, month-over-month
        print("[LAG FEATURES] Creating seasonal lags (YoY, WoW, MoM)...")
        seasonal_lags = {'yoy_lag': 365, 'wow_lag': 7, 'mom_lag': 28}
        for feature_name, lag_days in seasonal_lags.items():
            df[feature_name] = df.groupby(group_cols)[target_col].shift(lag_days)
            self.created_features.append(feature_name)
        
        # Cross-lag features (competitive effects)
        print("[LAG FEATURES] Creating cross-lag features...")
        if 'category' in df.columns:
            feature_name = 'category_competitive_lag'
            df[feature_name] = df.groupby('category')[target_col].shift(1)
            self.created_features.append(feature_name)
        
        if 'store_id' in df.columns and 'category' in df.columns:
            feature_name = 'store_category_lag'
            df[feature_name] = df.groupby(['store_id', 'category'])[target_col].shift(1)
            self.created_features.append(feature_name)
        
        # Lag momentum features
        print("[LAG FEATURES] Creating lag momentum...")
        for window in [7, 14]:
            feature_name = f'{target_col}_lag_{window}d_momentum'
            df[feature_name] = (
                (df[f'{target_col}_lag_1d'] - df[f'{target_col}_lag_{window}d_mean']) / 
                (df[f'{target_col}_lag_{window}d_mean'] + 1e-6)
            )
            self.created_features.append(feature_name)
        
        print(f"[LAG FEATURES] ✅ Created {len(self.created_features)} lag features")
        return df
    
    def validate_lag_features(self, df: pd.DataFrame, target_col: str = 'units_sold') -> dict:
        """
        Validate created lag features.
        
        Args:
            df: Dataframe with lag features
            target_col: Target column name
            
        Returns:
            Dictionary with validation results
        """
        lag_features = [col for col in df.columns if 'lag' in col.lower()]
        
        validation_results = {
            'total_lag_features': len(lag_features),
            'max_missing_pct': df[lag_features].isnull().sum().max() / len(df) * 100,
            'min_missing_pct': df[lag_features].isnull().sum().min() / len(df) * 100,
            'feature_list': lag_features
        }
        
        # Check correlation with target
        if target_col in df.columns:
            correlations = df[lag_features + [target_col]].corr()[target_col].drop(target_col).sort_values(ascending=False)
            validation_results['top_5_correlations'] = correlations.head(5).to_dict()
            validation_results['avg_correlation'] = correlations.mean()
        
        return validation_results


def engineer_lag_features_simple(df: pd.DataFrame, 
                                target_col: str = 'units_sold',
                                group_cols: List[str] = None) -> pd.DataFrame:
    """
    Simple function to engineer lag features (backward compatible).
    
    Args:
        df: Input dataframe
        target_col: Target column name
        group_cols: Columns to group by
        
    Returns:
        DataFrame with lag features added
    """
    engineer = LagFeatureEngineer()
    return engineer.engineer_lag_features(df, target_col, group_cols)


if __name__ == '__main__':
    # Test module
    print("[LAG FEATURES] Module loaded successfully")
    print(f"Lag windows: [1, 3, 7, 14, 28, 60, 90]")
    print(f"Rolling windows: [7, 14, 28, 60]")
    print(f"Seasonal lags: [YoY=365, WoW=7, MoM=28]")
