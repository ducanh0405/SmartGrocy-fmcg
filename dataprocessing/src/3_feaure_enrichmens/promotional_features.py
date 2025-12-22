"""Promotional Features Engineering Module

Comprehensive promotional and pricing feature engineering for demand forecasting.
Includes discount analysis, price elasticity, promotional timing, and bundle detection.
"""

import pandas as pd
import numpy as np
from typing import List
import warnings
warnings.filterwarnings('ignore')


class PromotionalFeatureEngineer:
    """Engineer promotional and pricing features for demand forecasting."""
    
    def __init__(self, promo_windows: List[int] = None):
        """
        Initialize promotional feature engineer.
        
        Args:
            promo_windows: List of promotional frequency windows [7, 14, 28, 90]
        """
        self.promo_windows = promo_windows or [7, 14, 28, 90]
        self.created_features = []
    
    def engineer_promotional_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Create comprehensive promotional and pricing features.
        
        Args:
            df: Input dataframe with discount_pct, price columns
            
        Returns:
            DataFrame with promotional features added
        """
        df = df.copy()
        self.created_features = []
        
        # Basic promotional flags
        print("[PROMO FEATURES] Creating basic discount flags...")
        df['has_discount'] = (df['discount_pct'] > 0).astype(int)
        self.created_features.append('has_discount')
        
        df['discount_depth'] = df['discount_pct'] / 100.0  # Normalized 0-1
        self.created_features.append('discount_depth')
        
        # Discount intensity categories
        df['discount_intensity'] = pd.cut(
            df['discount_depth'],
            bins=[0, 0.1, 0.25, 0.5, 1.0],
            labels=['none', 'light', 'moderate', 'heavy']
        ).cat.codes  # Convert to numeric
        self.created_features.append('discount_intensity')
        
        # Price metrics
        print("[PROMO FEATURES] Creating price metrics...")
        if 'price' in df.columns:
            df['price_vs_category_avg'] = (
                df['price'] / 
                df.groupby('category')['price'].transform('mean')
            )
            self.created_features.append('price_vs_category_avg')
            
            df['price_vs_store_avg'] = (
                df['price'] / 
                df.groupby('store_id')['price'].transform('mean')
            )
            self.created_features.append('price_vs_store_avg')
            
            # Price change percentage (elasticity proxy)
            df['price_change_pct'] = df.groupby(['store_id', 'sku_id'])['price'].pct_change() * 100
            df['price_change_pct'] = df['price_change_pct'].fillna(0)
            self.created_features.append('price_change_pct')
        
        # Demand elasticity proxy
        print("[PROMO FEATURES] Creating elasticity proxies...")
        if 'units_sold' in df.columns and 'price' in df.columns:
            df['demand_price_ratio'] = df['units_sold'] / (df['price'] + 1e-6)
            self.created_features.append('demand_price_ratio')
        
        # Promotional history and frequency
        print("[PROMO FEATURES] Creating promotional history...")
        for window in self.promo_windows:
            feature_name = f'promo_frequency_{window}d'
            df[feature_name] = (
                df.groupby(['store_id', 'sku_id'])['has_discount']
                .rolling(window=window, min_periods=1)
                .sum()
                .reset_index(drop=True)
            )
            self.created_features.append(feature_name)
        
        # Days since last promotion
        print("[PROMO FEATURES] Creating days since promo...")
        def days_since_event(series):
            """Calculate days since last discount event."""
            days = []
            count = 0
            for val in series:
                if val == 0:  # No discount
                    count += 1
                else:  # Discount happened
                    count = 0
                days.append(count)
            return days
        
        df['days_since_promo'] = df.groupby(['store_id', 'sku_id'])['has_discount'].transform(days_since_event)
        self.created_features.append('days_since_promo')
        
        # Promotional momentum
        print("[PROMO FEATURES] Creating promotional momentum...")
        for window in [7, 14]:
            if f'promo_frequency_{window}d' in df.columns and f'promo_frequency_{window*2}d' in df.columns:
                feature_name = f'promo_trend_{window}d'
                df[feature_name] = (
                    df[f'promo_frequency_{window}d'] / 
                    (df[f'promo_frequency_{window*2}d'] + 1e-6)
                )
                self.created_features.append(feature_name)
        
        # Category-level promotional context
        print("[PROMO FEATURES] Creating category context...")
        if 'date' in df.columns and 'category' in df.columns:
            df['category_discount_rate'] = (
                df.groupby(['date', 'category'])['has_discount']
                .transform('mean')
            )
            self.created_features.append('category_discount_rate')
        
        if 'date' in df.columns and 'store_id' in df.columns:
            df['store_active_promos'] = (
                df.groupby(['date', 'store_id'])['has_discount']
                .transform('sum')
            )
            self.created_features.append('store_active_promos')
        
        # Seasonal discount patterns
        print("[PROMO FEATURES] Creating seasonal patterns...")
        if 'month' in df.columns:
            df['seasonal_discount_flag'] = (
                (df['month'].isin([11, 12])) |  # Holiday season
                (df['month'].isin([1])) |        # New Year
                (df['month'].isin([7, 8]))       # Summer sale
            ).astype(int)
            self.created_features.append('seasonal_discount_flag')
        
        # Interaction features
        print("[PROMO FEATURES] Creating interaction features...")
        if 'units_sold' in df.columns:
            df['discount_volume_interaction'] = (
                df['discount_depth'] * 
                (df['units_sold'] / (df['units_sold'].mean() + 1e-6))
            )
            self.created_features.append('discount_volume_interaction')
        
        if 'price_change_pct' in df.columns and 'demand_price_ratio' in df.columns:
            df['price_elasticity'] = (
                df['price_change_pct'] * df['demand_price_ratio']
            )
            self.created_features.append('price_elasticity')
        
        print(f"[PROMO FEATURES] ✅ Created {len(self.created_features)} promotional features")
        return df
    
    def validate_promo_features(self, df: pd.DataFrame) -> dict:
        """
        Validate created promotional features.
        
        Args:
            df: Dataframe with promotional features
            
        Returns:
            Dictionary with validation results
        """
        promo_features = [col for col in df.columns if 'promo' in col.lower() or 'discount' in col.lower()]
        
        validation_results = {
            'total_promo_features': len(promo_features),
            'max_missing_pct': df[promo_features].isnull().sum().max() / len(df) * 100 if promo_features else 0,
            'feature_list': promo_features
        }
        
        # Check correlation with target if available
        if 'units_sold' in df.columns:
            correlations = df[promo_features + ['units_sold']].corr()['units_sold'].drop('units_sold').sort_values(ascending=False)
            validation_results['top_correlations'] = correlations.head(7).to_dict()
            validation_results['avg_correlation'] = correlations.mean()
        
        return validation_results


def engineer_promotional_features_simple(df: pd.DataFrame) -> pd.DataFrame:
    """
    Simple function to engineer promotional features (backward compatible).
    
    Args:
        df: Input dataframe
        
    Returns:
        DataFrame with promotional features added
    """
    engineer = PromotionalFeatureEngineer()
    return engineer.engineer_promotional_features(df)


if __name__ == '__main__':
    print("[PROMO FEATURES] Module loaded successfully")
    print(f"Promotional windows: [7, 14, 28, 90]")
    print(f"Total features created: ~15-20 promotional features")
