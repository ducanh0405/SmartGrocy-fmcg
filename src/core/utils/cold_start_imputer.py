"""
Cold Start Imputer Module

Handles cold start problem for new SKUs/Stores with insufficient history.
Uses hierarchical priors for intelligent NaN imputation.
"""

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import pandas as pd


class ColdStartImputer:
    """
    Imputer for handling cold start problem in demand forecasting.
    
    Uses hierarchical priors to fill NaN values caused by insufficient
    history for lag/rolling features. Priors are computed at multiple
    levels (store_sku, store_category, category, brand, global) and
    applied in cascade order.
    
    Key principles:
    - Leakage-safe: fit() only on training data
    - Hierarchical fallback: try specific priors first, then general
    - Diagnostic features: adds flags for model awareness
    """
    
    # Default hierarchy levels for cascade fallback
    DEFAULT_LEVELS = [
        "store_sku",      # Most specific: store + SKU
        "store_category", # Store + category
        "category",       # Category only
        "brand",          # Brand only
        "global"          # Global fallback
    ]
    
    def __init__(
        self,
        levels: Optional[List[str]] = None,
        agg_method: str = "median",
        min_history_days: int = 30,
        feature_prefixes: Optional[List[str]] = None,
        logger: Optional[logging.Logger] = None
    ):
        """
        Initialize ColdStartImputer.
        
        Args:
            levels: Hierarchy levels for prior calculation (default: DEFAULT_LEVELS)
            agg_method: Aggregation method ('median' or 'mean')
            min_history_days: Threshold to flag cold start SKUs
            feature_prefixes: Prefixes to identify lag/rolling features
            logger: Optional logger instance
        """
        self.levels = levels or self.DEFAULT_LEVELS
        self.agg_method = agg_method
        self.min_history_days = min_history_days
        self.feature_prefixes = feature_prefixes or [
            "lag_", "rolling_", "ewm_", "_lag", "_rolling"
        ]
        self.logger = logger or logging.getLogger(__name__)
        
        # Priors storage (computed during fit)
        self.priors: Dict[str, Dict[str, float]] = {}
        self.global_priors: Dict[str, float] = {}
        self.fitted = False
        
        # Column mappings
        self.store_col = "store_id"
        self.sku_col = "sku_id"
        self.category_col = "category"
        self.brand_col = "brand"
        self.date_col = "date"
    
    def _identify_cold_start_features(self, df: pd.DataFrame) -> List[str]:
        """Identify columns that are lag/rolling features."""
        cold_start_cols = []
        for col in df.columns:
            col_lower = col.lower()
            if any(prefix in col_lower for prefix in self.feature_prefixes):
                cold_start_cols.append(col)
        return cold_start_cols
    
    def fit(self, df: pd.DataFrame) -> "ColdStartImputer":
        """
        Fit priors on training data only (leakage-safe).
        
        Computes hierarchical priors for each lag/rolling feature
        at multiple aggregation levels.
        
        Args:
            df: Training DataFrame (must not include validation/test data)
            
        Returns:
            self
        """
        self.logger.info("[ColdStartImputer] Fitting priors on training data...")
        
        # Identify cold start features
        cold_start_cols = self._identify_cold_start_features(df)
        
        if not cold_start_cols:
            self.logger.warning("No cold start features found. Nothing to fit.")
            self.fitted = True
            return self
        
        self.logger.info(f"  Found {len(cold_start_cols)} cold start features")
        
        # Compute global priors (fallback)
        for col in cold_start_cols:
            if self.agg_method == "median":
                self.global_priors[col] = df[col].median()
            else:
                self.global_priors[col] = df[col].mean()
        
        # Compute hierarchical priors for each level
        for level in self.levels:
            if level == "global":
                continue
                
            group_cols = self._get_group_cols(level, df)
            if not group_cols:
                continue
            
            self.priors[level] = {}
            
            for col in cold_start_cols:
                if self.agg_method == "median":
                    level_priors = df.groupby(group_cols)[col].median()
                else:
                    level_priors = df.groupby(group_cols)[col].mean()
                
                # Store as dict for fast lookup
                self.priors[level][col] = level_priors.to_dict()
        
        self.cold_start_cols = cold_start_cols
        self.fitted = True
        
        self.logger.info(f"  Fitted priors for {len(self.levels)} levels")
        return self
    
    def _get_group_cols(self, level: str, df: pd.DataFrame) -> List[str]:
        """Get groupby columns for a given level."""
        level_mapping = {
            "store_sku": [self.store_col, self.sku_col],
            "store_category": [self.store_col, self.category_col],
            "category": [self.category_col],
            "brand": [self.brand_col],
        }
        
        cols = level_mapping.get(level, [])
        # Filter to only existing columns
        return [c for c in cols if c in df.columns]
    
    def transform(self, df: pd.DataFrame, add_diagnostics: bool = True) -> pd.DataFrame:
        """
        Transform DataFrame by imputing NaN values using fitted priors.
        
        Args:
            df: DataFrame to transform
            add_diagnostics: Whether to add diagnostic features
            
        Returns:
            Transformed DataFrame with NaN values imputed
        """
        if not self.fitted:
            raise ValueError("ColdStartImputer not fitted. Call fit() first.")
        
        df = df.copy()
        
        # Count NaN before
        nan_before = df[self.cold_start_cols].isnull().sum().sum()
        
        # Impute each feature using hierarchical priors
        for col in self.cold_start_cols:
            if col not in df.columns:
                continue
                
            nan_mask = df[col].isnull()
            if not nan_mask.any():
                continue
            
            # Try each level in cascade order
            for level in self.levels:
                if not nan_mask.any():
                    break
                    
                if level == "global":
                    # Global fallback
                    df.loc[nan_mask, col] = self.global_priors.get(col, 0)
                else:
                    # Hierarchical prior lookup
                    if level not in self.priors or col not in self.priors[level]:
                        continue
                    
                    group_cols = self._get_group_cols(level, df)
                    if not group_cols:
                        continue
                    
                    # Get indices where we have NaN
                    nan_indices = df.index[nan_mask]
                    
                    # Create lookup key for NaN rows
                    if len(group_cols) == 1:
                        keys = df.loc[nan_indices, group_cols[0]]
                    else:
                        keys = df.loc[nan_indices, group_cols].apply(tuple, axis=1)
                    
                    # Lookup and fill
                    level_priors = self.priors[level][col]
                    filled_values = keys.map(level_priors)
                    
                    # Only fill where we have priors
                    fill_mask = filled_values.notna()
                    if fill_mask.any():
                        indices_to_fill = nan_indices[fill_mask.values]
                        df.loc[indices_to_fill, col] = filled_values.loc[fill_mask].values
                        nan_mask = df[col].isnull()
        
        # Count NaN after
        nan_after = df[self.cold_start_cols].isnull().sum().sum()
        self.logger.info(f"  NaN reduced: {nan_before:,} → {nan_after:,}")
        
        # Add diagnostic features
        if add_diagnostics:
            df = self._add_diagnostic_features(df)
        
        return df
    
    def _add_diagnostic_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add diagnostic features for cold start awareness."""
        
        # 1. History length (days)
        if self.date_col in df.columns and self.sku_col in df.columns:
            df["history_len_days"] = df.groupby(self.sku_col)[self.date_col].transform(
                lambda x: (pd.to_datetime(x).max() - pd.to_datetime(x).min()).days
            )
        
        # 2. Cold start flag
        if "history_len_days" in df.columns:
            df["is_cold_start_sku"] = (
                df["history_len_days"] < self.min_history_days
            ).astype(int)
        
        # 3. Days since first sale
        if self.date_col in df.columns and self.sku_col in df.columns:
            df["days_since_first_sale"] = df.groupby(self.sku_col)[self.date_col].transform(
                lambda x: (pd.to_datetime(x) - pd.to_datetime(x).min()).dt.days
            )
        
        return df
    
    def fit_transform(
        self, df: pd.DataFrame, add_diagnostics: bool = True
    ) -> pd.DataFrame:
        """Fit and transform in one step."""
        return self.fit(df).transform(df, add_diagnostics=add_diagnostics)
    
    def save_priors(self, path: Union[str, Path]) -> None:
        """
        Save fitted priors to JSON file.
        
        Args:
            path: Path to save priors
        """
        if not self.fitted:
            raise ValueError("ColdStartImputer not fitted. Call fit() first.")
        
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        
        # Convert tuple keys to strings for JSON serialization
        serializable_priors = {}
        for level, level_priors in self.priors.items():
            serializable_priors[level] = {}
            for col, col_priors in level_priors.items():
                serializable_priors[level][col] = {
                    str(k): v for k, v in col_priors.items()
                    if pd.notna(v)
                }
        
        data = {
            "version": "1.0",
            "levels": self.levels,
            "agg_method": self.agg_method,
            "min_history_days": self.min_history_days,
            "cold_start_cols": self.cold_start_cols,
            "global_priors": {
                k: v for k, v in self.global_priors.items()
                if pd.notna(v)
            },
            "priors": serializable_priors
        }
        
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        self.logger.info(f"  Priors saved to {path}")
    
    def load_priors(self, path: Union[str, Path]) -> "ColdStartImputer":
        """
        Load priors from JSON file.
        
        Args:
            path: Path to load priors from
            
        Returns:
            self
        """
        path = Path(path)
        
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        self.levels = data["levels"]
        self.agg_method = data["agg_method"]
        self.min_history_days = data["min_history_days"]
        self.cold_start_cols = data["cold_start_cols"]
        self.global_priors = data["global_priors"]
        
        # Convert string keys back to tuples where needed
        self.priors = {}
        for level, level_priors in data["priors"].items():
            self.priors[level] = {}
            for col, col_priors in level_priors.items():
                self.priors[level][col] = {}
                for k, v in col_priors.items():
                    # Try to parse tuple keys
                    if k.startswith("(") and k.endswith(")"):
                        try:
                            key = eval(k)  # nosec B307
                        except (ValueError, SyntaxError):
                            key = k
                    else:
                        key = k
                    self.priors[level][col][key] = v
        
        self.fitted = True
        self.logger.info(f"  Priors loaded from {path}")
        return self
    
    def get_diagnostics(self) -> Dict[str, Any]:
        """Get diagnostic information about fitted priors."""
        if not self.fitted:
            return {"fitted": False}
        
        return {
            "fitted": True,
            "levels": self.levels,
            "n_features": len(self.cold_start_cols),
            "features": self.cold_start_cols,
            "agg_method": self.agg_method,
            "min_history_days": self.min_history_days
        }
