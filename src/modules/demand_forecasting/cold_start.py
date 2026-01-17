"""
Cold Start Estimator

Vectorized hierarchical fallback for new SKU prediction.
NO eval(), NO iterrows(), NO pickle - secure and performant.
"""

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import numpy as np
import pandas as pd

from src.core.utils.logging_config import setup_logger


class ColdStartEstimator:
    """
    Hierarchical Cold Start Estimator for demand forecasting.
    
    Uses a 3-level fallback strategy:
    - Level 1: Category + Brand (most specific)
    - Level 2: Category only
    - Level 3: Global mean (fallback)
    
    Key features:
    - Vectorized operations (O(1) lookup via pd.Series.map)
    - Secure serialization (string keys, no eval/pickle)
    - Robust handling of missing columns
    """

    def __init__(
        self,
        target_col: str = "units_sold",
        category_col: str = "category",
        brand_col: str = "brand",
        agg_method: str = "median",
        logger: Optional[logging.Logger] = None,
    ):
        """
        Initialize ColdStartEstimator.

        Args:
            target_col: Target column name for calculating priors
            category_col: Category column name
            brand_col: Brand column name
            agg_method: Aggregation method ('median' or 'mean')
            logger: Optional logger instance
        """
        self.target_col = target_col
        self.category_col = category_col
        self.brand_col = brand_col
        self.agg_method = agg_method
        self.logger = logger or setup_logger(__name__)

        # Priors storage
        self.priors: Dict[str, Dict[str, float]] = {
            "cat_brand": {},  # Category + Brand (Level 1)
            "category": {},   # Category only (Level 2)
        }
        self.global_prior: float = 0.0
        self.fitted: bool = False
        
        # Training SKUs (for detecting new SKUs)
        self.known_skus: set = set()

    def _create_cat_brand_key(self, category: str, brand: str) -> str:
        """Create a safe string key from category and brand."""
        # Use double underscore as separator (unlikely to appear in values)
        cat_safe = str(category).replace("__", "_")
        brand_safe = str(brand).replace("__", "_")
        return f"{cat_safe}__{brand_safe}"

    def fit(self, df: pd.DataFrame, sku_col: str = "sku_id") -> "ColdStartEstimator":
        """
        Fit priors on training data.

        Args:
            df: Training DataFrame
            sku_col: SKU column name

        Returns:
            self
        """
        self.logger.info("[ColdStartEstimator] Fitting on training data...")

        if self.target_col not in df.columns:
            raise ValueError(f"Target column '{self.target_col}' not found in DataFrame")

        # Store known SKUs
        if sku_col in df.columns:
            self.known_skus = set(df[sku_col].dropna().unique())
            self.logger.info(f"  Stored {len(self.known_skus)} known SKUs")

        # Calculate global prior
        if self.agg_method == "median":
            self.global_prior = float(df[self.target_col].median())
        else:
            self.global_prior = float(df[self.target_col].mean())
        self.logger.info(f"  Global prior: {self.global_prior:.2f}")

        # Level 2: Category priors
        if self.category_col in df.columns:
            if self.agg_method == "median":
                cat_priors = df.groupby(self.category_col)[self.target_col].median()
            else:
                cat_priors = df.groupby(self.category_col)[self.target_col].mean()
            
            # Convert to dict with string keys
            self.priors["category"] = {
                str(k): float(v) for k, v in cat_priors.items() if pd.notna(v)
            }
            self.logger.info(f"  Category priors: {len(self.priors['category'])} categories")
        else:
            self.logger.warning(f"  Column '{self.category_col}' not found, skipping Level 2")

        # Level 1: Category + Brand priors
        if self.category_col in df.columns and self.brand_col in df.columns:
            if self.agg_method == "median":
                cat_brand_priors = df.groupby(
                    [self.category_col, self.brand_col]
                )[self.target_col].median()
            else:
                cat_brand_priors = df.groupby(
                    [self.category_col, self.brand_col]
                )[self.target_col].mean()
            
            # Convert to dict with string keys
            self.priors["cat_brand"] = {}
            for (cat, brand), value in cat_brand_priors.items():
                if pd.notna(value):
                    key = self._create_cat_brand_key(cat, brand)
                    self.priors["cat_brand"][key] = float(value)
            
            self.logger.info(f"  Category+Brand priors: {len(self.priors['cat_brand'])} combinations")
        else:
            self.logger.warning(f"  Columns for Level 1 not found, skipping")

        self.fitted = True
        self.logger.info("[ColdStartEstimator] Fitting complete")
        return self

    def predict(self, df: pd.DataFrame) -> pd.Series:
        """
        Generate cold start predictions using hierarchical fallback.
        
        Vectorized implementation using pd.Series.map() for O(1) lookups.

        Args:
            df: DataFrame to predict

        Returns:
            Series with cold start predictions
        """
        if not self.fitted:
            raise ValueError("ColdStartEstimator not fitted. Call fit() first.")

        n_rows = len(df)
        predictions = pd.Series(index=df.index, dtype=float)
        
        # Track which rows still need predictions
        unfilled_mask = pd.Series(True, index=df.index)

        # Level 1: Category + Brand (most specific)
        if (
            self.category_col in df.columns
            and self.brand_col in df.columns
            and self.priors["cat_brand"]
        ):
            # Create vectorized key column
            cat_brand_keys = df[self.category_col].astype(str).str.replace("__", "_") + \
                            "__" + \
                            df[self.brand_col].astype(str).str.replace("__", "_")
            
            # Vectorized lookup
            level1_preds = cat_brand_keys.map(self.priors["cat_brand"])
            
            # Fill where we have matches
            filled_mask = level1_preds.notna()
            predictions.loc[filled_mask] = level1_preds.loc[filled_mask]
            unfilled_mask = unfilled_mask & ~filled_mask
            
            self.logger.debug(f"Level 1 filled: {filled_mask.sum()}/{n_rows}")

        # Level 2: Category only
        if self.category_col in df.columns and self.priors["category"] and unfilled_mask.any():
            # Vectorized lookup
            level2_preds = df.loc[unfilled_mask, self.category_col].astype(str).map(
                self.priors["category"]
            )
            
            # Fill where we have matches
            filled_mask = level2_preds.notna()
            filled_indices = unfilled_mask[unfilled_mask].index[filled_mask.values]
            predictions.loc[filled_indices] = level2_preds.loc[filled_mask].values
            unfilled_mask.loc[filled_indices] = False
            
            self.logger.debug(f"Level 2 filled: {filled_mask.sum()}")

        # Level 3: Global fallback
        if unfilled_mask.any():
            predictions.loc[unfilled_mask] = self.global_prior
            self.logger.debug(f"Level 3 (global) filled: {unfilled_mask.sum()}")

        # Ensure non-negative
        predictions = predictions.clip(lower=0)

        return predictions

    def is_new_sku(self, df: pd.DataFrame, sku_col: str = "sku_id") -> pd.Series:
        """
        Check which rows have SKUs not seen during training.

        Args:
            df: DataFrame to check
            sku_col: SKU column name

        Returns:
            Boolean Series indicating new SKUs
        """
        if sku_col not in df.columns:
            self.logger.warning(f"Column '{sku_col}' not found, assuming all are new")
            return pd.Series(True, index=df.index)

        if not self.known_skus:
            self.logger.warning("No known SKUs stored, assuming all are new")
            return pd.Series(True, index=df.index)

        return ~df[sku_col].isin(self.known_skus)

    def save(self, path: Union[str, Path]) -> None:
        """
        Save fitted estimator to JSON file.

        Args:
            path: Path to save file
        """
        if not self.fitted:
            raise ValueError("ColdStartEstimator not fitted. Call fit() first.")

        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)

        data = {
            "version": "2.0",
            "target_col": self.target_col,
            "category_col": self.category_col,
            "brand_col": self.brand_col,
            "agg_method": self.agg_method,
            "global_prior": self.global_prior,
            "priors": self.priors,
            "known_skus": list(self.known_skus),
        }

        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

        self.logger.info(f"[ColdStartEstimator] Saved to {path}")

    def load(self, path: Union[str, Path]) -> "ColdStartEstimator":
        """
        Load fitted estimator from JSON file.

        Args:
            path: Path to load from

        Returns:
            self
        """
        path = Path(path)

        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        self.target_col = data["target_col"]
        self.category_col = data["category_col"]
        self.brand_col = data["brand_col"]
        self.agg_method = data["agg_method"]
        self.global_prior = data["global_prior"]
        self.priors = data["priors"]
        self.known_skus = set(data.get("known_skus", []))
        self.fitted = True

        self.logger.info(f"[ColdStartEstimator] Loaded from {path}")
        return self

    def get_diagnostics(self) -> Dict[str, Any]:
        """Get diagnostic information about the estimator."""
        if not self.fitted:
            return {"fitted": False}

        return {
            "fitted": True,
            "global_prior": self.global_prior,
            "n_category_priors": len(self.priors.get("category", {})),
            "n_cat_brand_priors": len(self.priors.get("cat_brand", {})),
            "n_known_skus": len(self.known_skus),
            "agg_method": self.agg_method,
        }
