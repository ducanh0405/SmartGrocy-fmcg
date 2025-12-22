"""Feature Scaling and Standardization Module

Implements feature scaling for different model types.
Tree-based models: unscaled
Linear models: RobustScaler (handles outliers better)
"""

import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler, RobustScaler
import joblib
import json
from typing import Dict, List, Tuple
import warnings
warnings.filterwarnings('ignore')


class FeatureScaler:
    """Handle feature scaling for different model types."""
    
    def __init__(self):
        """
        Initialize feature scaler with scalers for different feature groups.
        """
        self.scaler_linear = RobustScaler()
        self.scaler_standard = StandardScaler()
        self.feature_groups = {
            'tree_features': [],      # Unscaled: lags, rolling, aggregates
            'linear_features': [],    # Scaled: temporal, interaction, exogenous
            'scaling_method': 'RobustScaler',
            'target_scaling': 'none'
        }
        self.is_fitted = False
    
    def identify_feature_groups(self, df: pd.DataFrame) -> Dict[str, List[str]]:
        """
        Identify feature groups based on column names.
        
        Args:
            df: Input dataframe
            
        Returns:
            Dictionary with feature groups
        """
        print("[SCALING] Identifying feature groups...")
        
        tree_keywords = ['lag', 'rolling', 'aggregate', 'cumulative', 'expanding']
        linear_keywords = ['temporal', 'interaction', 'exogenous', 'promo', 'discount', 'price', 'trend']
        
        tree_features = []
        linear_features = []
        other_features = []
        
        for col in df.columns:
            if col in ['date', 'store_id', 'sku_id', 'units_sold', 'gross_sales', 'net_sales']:
                continue
            
            col_lower = col.lower()
            
            if any(keyword in col_lower for keyword in tree_keywords):
                tree_features.append(col)
            elif any(keyword in col_lower for keyword in linear_keywords):
                linear_features.append(col)
            else:
                other_features.append(col)
        
        # Add other features to linear for safety
        linear_features.extend(other_features)
        
        self.feature_groups['tree_features'] = tree_features
        self.feature_groups['linear_features'] = linear_features
        
        print(f"[SCALING] Tree features (unscaled): {len(tree_features)}")
        print(f"[SCALING] Linear features (to be scaled): {len(linear_features)}")
        print(f"[SCALING] Other features: {len(other_features)}")
        
        return self.feature_groups
    
    def fit(self, df: pd.DataFrame, linear_feature_cols: List[str] = None) -> 'FeatureScaler':
        """
        Fit scalers on training data.
        
        Args:
            df: Training dataframe
            linear_feature_cols: Columns to scale
            
        Returns:
            Self for chaining
        """
        if linear_feature_cols is None:
            if not self.feature_groups['linear_features']:
                self.identify_feature_groups(df)
            linear_feature_cols = self.feature_groups['linear_features']
        
        print(f"[SCALING] Fitting RobustScaler on {len(linear_feature_cols)} features...")
        
        # Filter to only existing columns
        linear_feature_cols = [col for col in linear_feature_cols if col in df.columns]
        
        if linear_feature_cols:
            X_linear = df[linear_feature_cols].fillna(df[linear_feature_cols].mean())
            self.scaler_linear.fit(X_linear)
            print(f"[SCALING] ✅ RobustScaler fitted on {len(linear_feature_cols)} features")
        
        self.is_fitted = True
        return self
    
    def transform(self, df: pd.DataFrame, linear_feature_cols: List[str] = None) -> pd.DataFrame:
        """
        Transform features using fitted scalers.
        
        Args:
            df: Dataframe to transform
            linear_feature_cols: Columns to scale
            
        Returns:
            Transformed dataframe
        """
        if not self.is_fitted:
            raise ValueError("Scaler not fitted yet. Call fit() first.")
        
        df = df.copy()
        
        if linear_feature_cols is None:
            linear_feature_cols = self.feature_groups['linear_features']
        
        # Filter to only existing columns
        linear_feature_cols = [col for col in linear_feature_cols if col in df.columns]
        
        if linear_feature_cols:
            print(f"[SCALING] Transforming {len(linear_feature_cols)} linear features...")
            
            # Fill NaN with mean
            X_linear = df[linear_feature_cols].fillna(df[linear_feature_cols].mean())
            X_linear_scaled = self.scaler_linear.transform(X_linear)
            
            # Update dataframe with scaled values
            df[linear_feature_cols] = X_linear_scaled
            
            print(f"[SCALING] ✅ Scaled {len(linear_feature_cols)} features")
        
        return df
    
    def fit_transform(self, df: pd.DataFrame, linear_feature_cols: List[str] = None) -> pd.DataFrame:
        """
        Fit and transform in one step.
        
        Args:
            df: Dataframe to fit and transform
            linear_feature_cols: Columns to scale
            
        Returns:
            Transformed dataframe
        """
        return self.fit(df, linear_feature_cols).transform(df, linear_feature_cols)
    
    def validate_scaling(self, df: pd.DataFrame, linear_feature_cols: List[str] = None) -> Dict:
        """
        Validate scaling results.
        
        Args:
            df: Scaled dataframe
            linear_feature_cols: Columns that were scaled
            
        Returns:
            Dictionary with validation metrics
        """
        if linear_feature_cols is None:
            linear_feature_cols = self.feature_groups['linear_features']
        
        linear_feature_cols = [col for col in linear_feature_cols if col in df.columns]
        
        if not linear_feature_cols:
            return {'status': 'no_features_to_validate'}
        
        scaled_df = df[linear_feature_cols]
        
        validation = {
            'mean_absolute': np.abs(scaled_df.mean()).max(),
            'std_mean': scaled_df.std().mean(),
            'min_std': scaled_df.std().min(),
            'max_std': scaled_df.std().max(),
            'mean_acceptable': np.abs(scaled_df.mean()).max() < 0.1,
            'std_acceptable': 0.8 < scaled_df.std().mean() < 1.2
        }
        
        print("[SCALING] Validation Results:")
        print(f"  Mean (should be ~0): {validation['mean_absolute']:.6f}")
        print(f"  Std (should be ~1): {validation['std_mean']:.4f}")
        print(f"  Status: {'✓ PASSED' if validation['mean_acceptable'] and validation['std_acceptable'] else '✗ FAILED'}")
        
        return validation
    
    def save(self, output_dir: str):
        """
        Save scaler and configuration.
        
        Args:
            output_dir: Directory to save files
        """
        if not self.is_fitted:
            print("[SCALING] Warning: Scaler not fitted yet")
            return
        
        print(f"[SCALING] Saving scaler to {output_dir}...")
        
        # Save scaler
        joblib.dump(self.scaler_linear, f"{output_dir}/scaler_linear_robust.pkl")
        
        # Save configuration
        with open(f"{output_dir}/feature_scaling_config.json", 'w') as f:
            json.dump(self.feature_groups, f, indent=2)
        
        print(f"[SCALING] ✅ Scaler and config saved")
    
    @staticmethod
    def load(scaler_path: str, config_path: str) -> 'FeatureScaler':
        """
        Load scaler and configuration.
        
        Args:
            scaler_path: Path to scaler pickle file
            config_path: Path to config JSON file
            
        Returns:
            Loaded FeatureScaler instance
        """
        scaler = FeatureScaler()
        scaler.scaler_linear = joblib.load(scaler_path)
        
        with open(config_path, 'r') as f:
            scaler.feature_groups = json.load(f)
        
        scaler.is_fitted = True
        print(f"[SCALING] ✅ Scaler and config loaded")
        
        return scaler


if __name__ == '__main__':
    print("[SCALING] Feature Scaling Module loaded successfully")
    print("[SCALING] Scaler type: RobustScaler (outlier-resistant)")
    print("[SCALING] Tree features: Unscaled")
    print("[SCALING] Linear features: Scaled (mean~0, std~1)")
