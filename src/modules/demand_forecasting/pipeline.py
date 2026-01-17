"""
Demand Forecasting Pipeline

Closed-loop integration with Dynamic Pricing module.
Adjusts demand forecasts based on price changes using elasticity.
"""

from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import pandas as pd

from src.core.utils.logging_config import setup_logger
from src.modules.demand_forecasting.cold_start import ColdStartEstimator

logger = setup_logger(__name__)

# Category-specific price elasticities (same as PricingOptimizer)
CATEGORY_ELASTICITY = {
    "beverages": -1.8,
    "snacks": -1.6,
    "dairy": -1.2,
    "fresh_produce": -0.8,
    "staples": -0.5,
    "household": -1.3,
    "personal_care": -1.4,
    "default": -1.5,
}


def run_forecasting(
    price_updates: Dict[str, Dict[str, float]],
    job_id: str,
    data_path: Optional[Union[str, Path]] = None,
    model_path: Optional[Union[str, Path]] = None,
) -> Dict[str, Any]:
    """
    Run Demand Forecasting with price-adjusted features.
    
    Implements Closed-Loop Feedback:
    1. Receive price updates from Pricing module
    2. Inject new prices into feature DataFrame
    3. Adjust base forecast using Price Elasticity of Demand (PED)
    
    Args:
        price_updates: Output from pricing step.
            Format: {sku_id: {"old_price": X, "new_price": Y, "strategy": "CLEARANCE"}}
        job_id: Unique job identifier.
        data_path: Path to feature data (optional, uses default if not provided).
        model_path: Path to trained models (optional).
        
    Returns:
        Dict with forecast results including elasticity adjustments.
    """
    logger.info(f"[{job_id}] Starting Demand Forecasting with Price Integration...")
    
    # Convert price_updates to DataFrame for vectorized operations
    price_df = _parse_price_updates(price_updates)
    
    if price_df is not None and len(price_df) > 0:
        logger.info(f"[{job_id}] Received {len(price_df)} price updates from Pricing module")
        
        # Calculate price change percentages
        price_df["price_change_pct"] = (
            (price_df["new_price"] - price_df["old_price"]) / price_df["old_price"]
        ) * 100
        
        logger.info(f"[{job_id}] Average price change: {price_df['price_change_pct'].mean():.1f}%")
    else:
        logger.warning(f"[{job_id}] No price updates received, using current prices")
        price_df = pd.DataFrame()
    
    # Load feature data (or use mock for now)
    features_df = _load_feature_data(data_path)
    
    # STEP 1: Inject new prices into features
    if len(price_df) > 0 and "price" in features_df.columns:
        features_df = _inject_price_features(features_df, price_df)
        logger.info(f"[{job_id}] Injected new prices into {len(price_df)} SKU features")
    
    # STEP 2: Generate base forecasts
    # Try to use real predictor, fallback to mock if models not available
    try:
        base_forecasts = _run_predictor(features_df, model_path)
        logger.info(f"[{job_id}] Generated base forecasts using trained model")
    except Exception as e:
        logger.warning(f"[{job_id}] Model not available ({e}), using cold start fallback")
        base_forecasts = _generate_cold_start_forecasts(features_df)
    
    # STEP 3: Apply elasticity adjustments for price changes
    if len(price_df) > 0:
        adjusted_forecasts = _apply_elasticity_adjustment(
            base_forecasts, price_df, features_df
        )
        logger.info(f"[{job_id}] Applied elasticity adjustments to forecasts")
    else:
        adjusted_forecasts = base_forecasts
    
    # Build output
    forecast_results = _build_output(adjusted_forecasts, price_df, job_id)
    
    logger.info(
        f"[{job_id}] Demand Forecasting complete. "
        f"Forecasted {len(forecast_results['forecasts'])} SKUs."
    )
    
    return forecast_results


def _parse_price_updates(
    price_updates: Dict[str, Dict[str, float]]
) -> Optional[pd.DataFrame]:
    """Parse price updates dict to DataFrame."""
    if not price_updates:
        return None
    
    records = []
    for sku_id, prices in price_updates.items():
        records.append({
            "sku_id": sku_id,
            "old_price": prices.get("old_price", prices.get("current_price", 0)),
            "new_price": prices.get("new_price", prices.get("recommended_price", 0)),
            "strategy": prices.get("strategy", "MAINTAIN"),
            "category": prices.get("category", "default"),
        })
    
    return pd.DataFrame(records)


def _load_feature_data(data_path: Optional[Union[str, Path]] = None) -> pd.DataFrame:
    """Load feature data or generate mock."""
    if data_path and Path(data_path).exists():
        return pd.read_parquet(data_path)
    
    # Mock data for testing
    logger.debug("Using mock feature data")
    return pd.DataFrame({
        "sku_id": ["SKU001", "SKU002", "SKU003"],
        "store_id": ["S01", "S01", "S02"],
        "category": ["beverages", "snacks", "dairy"],
        "brand": ["CocaCola", "Lays", "Vinamilk"],
        "price": [10.0, 20.0, 15.0],
        "units_sold_last_7d": [100, 50, 80],
        "is_promo": [0, 0, 0],
    })


def _inject_price_features(
    features_df: pd.DataFrame,
    price_df: pd.DataFrame
) -> pd.DataFrame:
    """
    Inject new prices from Pricing module into feature DataFrame.
    
    This is the CRITICAL connection between Pricing and Forecasting!
    """
    features_df = features_df.copy()
    
    # Create price lookup
    price_lookup = price_df.set_index("sku_id")["new_price"].to_dict()
    
    # Store original price for reference
    if "price" in features_df.columns:
        features_df["price_original"] = features_df["price"]
        
        # Update price with new values (keep original if not in updates)
        features_df["price"] = features_df["sku_id"].map(price_lookup).fillna(
            features_df["price"]
        )
        
        # Calculate price change for each row
        features_df["price_change_pct"] = (
            (features_df["price"] - features_df["price_original"]) 
            / features_df["price_original"]
        ) * 100
        features_df["price_change_pct"] = features_df["price_change_pct"].fillna(0)
    
    return features_df


def _run_predictor(
    features_df: pd.DataFrame,
    model_path: Optional[Union[str, Path]] = None
) -> pd.DataFrame:
    """Run actual XGBoost predictor if available."""
    from src.modules.demand_forecasting.model_loader import ModelLoader
    from src.modules.demand_forecasting.predictor import QuantilePredictor
    
    # Load models
    model_dir = Path(model_path) if model_path else Path("models/xgboost")
    loader = ModelLoader(models_dir=str(model_dir))  # Fixed: models_dir not model_dir
    models = loader.load_all_models()
    
    if not models:
        raise FileNotFoundError("No trained models found")
    
    # Initialize predictor and run
    predictor = QuantilePredictor(models=models)
    predictions = predictor.predict(features_df)
    
    # Combine with identifiers
    result = features_df[["sku_id", "store_id"]].copy()
    result = pd.concat([result, predictions], axis=1)
    
    return result


def _generate_cold_start_forecasts(features_df: pd.DataFrame) -> pd.DataFrame:
    """Generate forecasts using cold start estimator when models unavailable."""
    estimator = ColdStartEstimator(
        target_col="units_sold_last_7d",
        category_col="category",
        brand_col="brand",
    )
    
    # Fit on available data (self-fit for fallback)
    if "units_sold_last_7d" in features_df.columns:
        estimator.fit(features_df)
        base_pred = estimator.predict(features_df)
    else:
        # Use median of 50 as global fallback
        base_pred = pd.Series(50, index=features_df.index)
    
    # Create quantile predictions with scaling
    result = features_df[["sku_id"]].copy()
    if "store_id" in features_df.columns:
        result["store_id"] = features_df["store_id"]
    
    # Generate quantiles with variance
    for q in [0.02, 0.05, 0.10, 0.25, 0.50, 0.75, 0.90, 0.95, 0.98]:
        col_name = f"q_{int(q * 100):02d}"
        if q <= 0.5:
            scale = 0.5 + q
        else:
            scale = 1.0 + (q - 0.5)
        result[col_name] = (base_pred * scale).round().astype(int)
    
    return result


def _apply_elasticity_adjustment(
    forecasts: pd.DataFrame,
    price_df: pd.DataFrame,
    features_df: pd.DataFrame
) -> pd.DataFrame:
    """
    Apply Price Elasticity of Demand adjustment to forecasts.
    
    Formula: Demand Change % = Elasticity × Price Change %
    
    Example: If price drops 10% and elasticity is -1.5:
        Demand Change = -1.5 × (-10%) = +15% demand increase
    """
    forecasts = forecasts.copy()
    
    # Build lookup for price changes and categories
    price_change_lookup = price_df.set_index("sku_id")["price_change_pct"].to_dict()
    category_lookup = price_df.set_index("sku_id")["category"].to_dict()
    
    # If category not in price_df, try features_df
    if "category" in features_df.columns:
        cat_from_features = features_df.set_index("sku_id")["category"].to_dict()
        for sku in price_change_lookup:
            if sku not in category_lookup or pd.isna(category_lookup.get(sku)):
                category_lookup[sku] = cat_from_features.get(sku, "default")
    
    # Get quantile columns
    quantile_cols = [col for col in forecasts.columns if col.startswith("q_")]
    
    for idx, row in forecasts.iterrows():
        sku_id = row.get("sku_id")
        if sku_id not in price_change_lookup:
            continue
        
        price_change = price_change_lookup[sku_id]
        if abs(price_change) < 0.1:  # Skip negligible changes
            continue
        
        # Get category-specific elasticity
        category = category_lookup.get(sku_id, "default")
        if category:
            category_lower = str(category).lower().replace(" ", "_")
            elasticity = CATEGORY_ELASTICITY.get(
                category_lower, CATEGORY_ELASTICITY["default"]
            )
        else:
            elasticity = CATEGORY_ELASTICITY["default"]
        
        # Calculate demand adjustment
        # Elasticity is negative, price_change is negative for discounts
        # So: -1.5 × (-10) = +15% demand increase
        demand_change_pct = elasticity * price_change
        adjustment_factor = 1 + (demand_change_pct / 100)
        
        # Apply adjustment to all quantiles
        for col in quantile_cols:
            original_value = forecasts.loc[idx, col]
            adjusted_value = int(round(original_value * adjustment_factor))
            forecasts.loc[idx, col] = max(0, adjusted_value)  # Ensure non-negative
    
    return forecasts


def _build_output(
    forecasts: pd.DataFrame,
    price_df: pd.DataFrame,
    job_id: str
) -> Dict[str, Any]:
    """Build standardized output dictionary."""
    # Get quantile columns
    quantile_cols = [col for col in forecasts.columns if col.startswith("q_")]
    
    # Build forecast list
    forecast_list = []
    for idx, row in forecasts.iterrows():
        forecast_item = {
            "sku_id": row.get("sku_id"),
            "store_id": row.get("store_id", "ALL"),
        }
        
        # Add quantile values
        for col in quantile_cols:
            forecast_item[col] = int(row[col])
        
        # Add median as primary forecast
        if "q_50" in row:
            forecast_item["forecast"] = int(row["q_50"])
        
        forecast_list.append(forecast_item)
    
    # Build output
    output = {
        "job_id": job_id,
        "forecasts": forecast_list,
        "summary": {
            "total_skus": len(forecast_list),
            "price_adjusted_skus": len(price_df) if price_df is not None else 0,
            "avg_forecast": forecasts["q_50"].mean() if "q_50" in forecasts.columns else 0,
        },
        "predictions": forecast_list,  # Alias for compatibility with inventory module
    }
    
    return output

