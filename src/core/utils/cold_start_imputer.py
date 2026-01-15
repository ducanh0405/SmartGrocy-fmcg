"""
Cold Start Imputer - Leakage-Safe Hierarchical Prior Imputation
================================================================

Solves cold start problem for forecasting with insufficient history.

APPROACH:
1. Fit hierarchical priors on TRAINING data only (leakage-safe)
2. Fallback cascade: (store,sku) → (store,category) → (category) → global
3. Add diagnostic features: history_len_days, is_cold_start, days_since_first_sale

USAGE:
    # Training
    imputer = ColdStartImputer()
    imputer.fit(df_train, lag_features=["units_sold_lag_7d", ...])
    df_train_imputed = imputer.transform(df_train)
    imputer.save_priors("models/cold_start_priors.json")
    
    # Inference
    imputer = ColdStartImputer.load_priors("models/cold_start_priors.json")
    df_test_imputed = imputer.transform(df_test)

GUARANTEES:
- No future data leakage (priors computed on train period only)
- Handles unseen SKUs/stores gracefully
- Preserves non-NaN values
"""

import json
import logging
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional, Any

import numpy as np
import pandas as pd
from pydantic import BaseModel, Field


class HierarchyLevel(str, Enum):
    """Standardized hierarchy levels for cold start fallback."""
    STORE_SKU = "store_sku"  # (store_id, sku_id)
    STORE_CATEGORY = "store_category"  # (store_id, category)
    CATEGORY = "category"  # (category)
    BRAND = "brand"  # (brand)
    GLOBAL = "global"  # global fallback


class ColdStartConfig(BaseModel):
    """Configuration for cold start handling."""
    
    # Hierarchy levels for fallback (standardized enum)
    hierarchy_levels: List[HierarchyLevel] = Field(
        default=[
            HierarchyLevel.STORE_SKU,
            HierarchyLevel.STORE_CATEGORY,
            HierarchyLevel.CATEGORY,
            HierarchyLevel.BRAND,
            HierarchyLevel.GLOBAL,
        ],
        description="Ordered list of hierarchy levels for fallback"
    )
    
    # Minimum history threshold
    min_history_days: int = Field(
        default=7,
        description="Minimum days of history to not be considered cold start"
    )
    
    # Aggregation method for priors
    agg_method: str = Field(
        default="median",
        description="Aggregation method: median, mean, or percentile"
    )
    
    # Percentile if agg_method='percentile'
    percentile: float = Field(
        default=0.5,
        description="Percentile value (0-1) if using percentile aggregation"
    )


class ColdStartImputer:
    """
    Hierarchical prior-based imputation for cold start SKUs/stores.
    
    Prevents data leakage by computing priors only on training data.
    """
    
    def __init__(self, config: Optional[ColdStartConfig] = None):
        self.config = config or ColdStartConfig()
        self.logger = logging.getLogger(__name__)
        
        # Priors: {feature_name: {group_key: value}}
        self.priors: Dict[str, Dict[str, float]] = {}
        
        # Global fallback: {feature_name: value}
        self.global_priors: Dict[str, float] = {}
        
        # Feature list
        self.lag_features: List[str] = []
        
        # Fitted flag
        self.is_fitted = False
    
    def fit(
        self,
        df: pd.DataFrame,
        lag_features: Optional[List[str]] = None,
        target_col: str = "units_sold",
    ) -> "ColdStartImputer":
        """
        Fit hierarchical priors on training data.
        
        Args:
            df: Training dataframe
            lag_features: List of lag/rolling feature columns to impute
            target_col: Target column name (for fallback if lag_features not provided)
        
        Returns:
            self (fitted)
        """
        self.logger.info("Fitting ColdStartImputer...")
        
        # Auto-detect lag features if not provided
        if lag_features is None:
            lag_features = [
                c for c in df.columns
                if any(x in c for x in ["lag_", "rolling_", "ewm_"])
            ]
        
        self.lag_features = lag_features
        self.logger.info(f"Imputing {len(self.lag_features)} lag/rolling features")
        
        # Compute priors for each feature
        for feature in self.lag_features:
            self._fit_feature_priors(df, feature)
        
        self.is_fitted = True
        self.logger.info("✅ ColdStartImputer fitted successfully")
        return self
    
    def _fit_feature_priors(self, df: pd.DataFrame, feature: str) -> None:
        """Fit hierarchical priors for one feature."""
        agg_func = self._get_agg_func()
        
        # Initialize priors dict for this feature
        self.priors[feature] = {}
        
        # Level 1: (store_id, sku_id)
        if "store_id" in df.columns and "sku_id" in df.columns:
            level1 = (
                df.groupby(["store_id", "sku_id"])[feature]
                .agg(agg_func)
                .dropna()
            )
            for (store, sku), val in level1.items():
                key = f"store_{store}__sku_{sku}"
                self.priors[feature][key] = float(val)
        
        # Level 2: (store_id, category) if category exists
        if "store_id" in df.columns and "category" in df.columns:
            level2 = (
                df.groupby(["store_id", "category"])[feature]
                .agg(agg_func)
                .dropna()
            )
            for (store, cat), val in level2.items():
                key = f"store_{store}__category_{cat}"
                self.priors[feature][key] = float(val)
        
        # Level 3: (category) if exists
        if "category" in df.columns:
            level3 = df.groupby("category")[feature].agg(agg_func).dropna()
            for cat, val in level3.items():
                key = f"category_{cat}"
                self.priors[feature][key] = float(val)
        
        # Level 4: (brand) if exists
        if "brand" in df.columns:
            level4 = df.groupby("brand")[feature].agg(agg_func).dropna()
            for brand, val in level4.items():
                key = f"brand_{brand}"
                self.priors[feature][key] = float(val)
        
        # Global fallback
        global_val = df[feature].agg(agg_func)
        if not pd.isna(global_val):
            self.global_priors[feature] = float(global_val)
        else:
            # Ultimate fallback: 0
            self.global_priors[feature] = 0.0
    
    def _get_agg_func(self):
        """Get aggregation function based on config."""
        if self.config.agg_method == "median":
            return "median"
        elif self.config.agg_method == "mean":
            return "mean"
        elif self.config.agg_method == "percentile":
            return lambda x: x.quantile(self.config.percentile)
        else:
            return "median"
    
    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Transform dataframe by imputing NaN with hierarchical priors.
        
        Args:
            df: Dataframe to impute
        
        Returns:
            Dataframe with imputed values + diagnostic features
        """
        if not self.is_fitted:
            raise ValueError("ColdStartImputer must be fitted before transform")
        
        df_imputed = df.copy()
        
        # Add diagnostic features FIRST (before imputation)
        df_imputed = self._add_diagnostic_features(df_imputed)
        
        # Impute each lag feature
        for feature in self.lag_features:
            if feature not in df_imputed.columns:
                self.logger.warning(f"Feature {feature} not found in dataframe, skipping")
                continue
            
            df_imputed = self._impute_feature(df_imputed, feature)
        
        return df_imputed
    
    def _impute_feature(self, df: pd.DataFrame, feature: str) -> pd.DataFrame:
        """Impute one feature using hierarchical fallback.
        
        Args:
            df: Dataframe to impute
            feature: Feature column name
        
        Returns:
            Dataframe with imputed feature
        """
        # Find rows with NaN
        nan_mask = df[feature].isna()
        n_nan = nan_mask.sum()
        
        if n_nan == 0:
            return df  # No NaN, nothing to impute
        
        self.logger.debug(f"Imputing {n_nan} NaN values in {feature}")
        
        # Prepare imputed values
        imputed_values = df[feature].copy()
        
        # Try hierarchical fallback for each NaN row
        for idx in df[nan_mask].index:
            row = df.loc[idx]
            
            # Iterate through configured hierarchy levels
            imputed = False
            for level in self.config.hierarchy_levels:
                if level == HierarchyLevel.STORE_SKU:
                    if "store_id" in row and "sku_id" in row:
                        key = f"store_{row['store_id']}__sku_{row['sku_id']}"
                        if key in self.priors[feature]:
                            imputed_values.loc[idx] = self.priors[feature][key]
                            imputed = True
                            break
                
                elif level == HierarchyLevel.STORE_CATEGORY:
                    if "store_id" in row and "category" in row:
                        key = f"store_{row['store_id']}__category_{row['category']}"
                        if key in self.priors[feature]:
                            imputed_values.loc[idx] = self.priors[feature][key]
                            imputed = True
                            break
                
                elif level == HierarchyLevel.CATEGORY:
                    if "category" in row:
                        key = f"category_{row['category']}"
                        if key in self.priors[feature]:
                            imputed_values.loc[idx] = self.priors[feature][key]
                            imputed = True
                            break
                
                elif level == HierarchyLevel.BRAND:
                    if "brand" in row:
                        key = f"brand_{row['brand']}"
                        if key in self.priors[feature]:
                            imputed_values.loc[idx] = self.priors[feature][key]
                            imputed = True
                            break
                
                elif level == HierarchyLevel.GLOBAL:
                    imputed_values.loc[idx] = self.global_priors[feature]
                    imputed = True
                    break
            
            # If still not imputed, use global fallback
            if not imputed:
                imputed_values.loc[idx] = self.global_priors[feature]
        
        df[feature] = imputed_values
        return df
    
    def _add_diagnostic_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add diagnostic features for cold start detection."""
        if "date" in df.columns and "sku_id" in df.columns:
            # history_len_days: number of days of history per SKU
            df["history_len_days"] = df.groupby("sku_id")["date"].transform(
                lambda x: (x.max() - x.min()).days + 1
            )
            
            # days_since_first_sale: days since first appearance
            df["days_since_first_sale"] = df.groupby("sku_id")["date"].transform(
                lambda x: (x - x.min()).dt.days
            )
            
            # is_cold_start: binary flag
            df["is_cold_start_sku"] = (
                df["history_len_days"] < self.config.min_history_days
            ).astype(int)
        
        if "date" in df.columns and "store_id" in df.columns:
            # Same for stores
            df["store_history_len_days"] = df.groupby("store_id")["date"].transform(
                lambda x: (x.max() - x.min()).days + 1
            )
            
            df["is_cold_start_store"] = (
                df["store_history_len_days"] < self.config.min_history_days
            ).astype(int)
        
        return df
    
    def save_priors(self, filepath: str, train_rows: Optional[int] = None) -> None:
        """Save fitted priors to JSON file with metadata.
        
        Args:
            filepath: Path to save JSON file
            train_rows: Number of training rows used to fit (for metadata)
        """
        if not self.is_fitted:
            raise ValueError("Cannot save priors before fitting")
        
        # Build metadata
        metadata = {
            "created_at": datetime.now(timezone.utc).isoformat(),
            "train_rows": train_rows,
            "features_count": len(self.lag_features),
            "config_snapshot": {
                "min_history_days": self.config.min_history_days,
                "hierarchy_levels": [level.value for level in self.config.hierarchy_levels],
                "agg_method": self.config.agg_method,
            },
        }
        
        output = {
            "metadata": metadata,
            "config": self.config.model_dump(),  # Use model_dump() instead of .dict()
            "lag_features": self.lag_features,
            "priors": self.priors,
            "global_priors": self.global_priors,
        }
        
        Path(filepath).parent.mkdir(parents=True, exist_ok=True)
        with open(filepath, "w") as f:
            json.dump(output, f, indent=2)
        
        self.logger.info(f"Priors saved to {filepath}")
        self.logger.info(f"Metadata: {metadata}")
    
    @classmethod
    def load_priors(cls, filepath: str) -> "ColdStartImputer":
        """Load fitted priors from JSON file.
        
        Returns:
            Fitted ColdStartImputer instance
        """
        with open(filepath, "r") as f:
            data = json.load(f)
        
        # Log metadata if available
        logger = logging.getLogger(__name__)
        if "metadata" in data:
            metadata = data["metadata"]
            logger.info(f"[COLD START] Loading priors with metadata:")
            logger.info(f"  - Created at: {metadata.get('created_at', 'N/A')}")
            logger.info(f"  - Train rows: {metadata.get('train_rows', 'N/A')}")
            logger.info(f"  - Features count: {metadata.get('features_count', 'N/A')}")
            logger.info(f"  - Config snapshot: {metadata.get('config_snapshot', {})}")
        
        config = ColdStartConfig(**data["config"])
        imputer = cls(config)
        imputer.lag_features = data["lag_features"]
        imputer.priors = data["priors"]
        imputer.global_priors = data["global_priors"]
        imputer.is_fitted = True
        
        return imputer
