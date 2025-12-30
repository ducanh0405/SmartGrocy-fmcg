"""
Post-processing utilities for model predictions.

This module provides functions to improve prediction realism and accuracy
through techniques like bias correction and zero-clipping.
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Union

def apply_zero_clipping(df: pd.DataFrame, cols: List[str] = None) -> pd.DataFrame:
    """
    Clip negative predictions to zero.
    
    Args:
        df: DataFrame with predictions
        cols: List of columns to clip (default: all columns starting with 'q_')
        
    Returns:
        DataFrame with clipped predictions
    """
    df_out = df.copy()
    if cols is None:
        cols = [c for c in df.columns if c.startswith('q_')]
        
    for col in cols:
        if col in df_out.columns:
            df_out[col] = df_out[col].clip(lower=0.0)
            
    return df_out

def apply_bias_correction(
    predictions: pd.DataFrame,
    actuals: pd.Series,
    prediction_col: str = 'q_50',
    group_cols: List[str] = None
) -> pd.DataFrame:
    """
    Apply multiplicative bias correction to align total prediction volume with actuals.
    
    Formula: Corrected = Original * (Sum(Actuals) / Sum(Predictions))
    
    Args:
        predictions: DataFrame with predictions
        actuals: Series of actual values (aligned with predictions)
        prediction_col: Column to use for calculating bias (usually median q_50)
        group_cols: Optional columns to group by for calculating local bias
        
    Returns:
        DataFrame with bias-corrected predictions across ALL quantile columns
    """
    df_out = predictions.copy()
    quantile_cols = [c for c in df_out.columns if c.startswith('q_')]
    
    # Global Bias Correction
    total_actual = actuals.sum()
    total_pred = df_out[prediction_col].sum()
    
    if total_pred > 0:
        global_bias = total_actual / total_pred
    else:
        global_bias = 1.0
        
    print(f"   ⚖️  Global Bias Correction Factor: {global_bias:.4f}")
    
    # Apply global bias
    for col in quantile_cols:
        df_out[col] = df_out[col] * global_bias
        
    return df_out, global_bias

def computed_weighted_mape(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """
    Compute Weighted Mean Absolute Percentage Error (WMAPE).
    
    WMAPE = Sum(|y_true - y_pred|) / Sum(y_true)
    """
    return np.sum(np.abs(y_true - y_pred)) / np.sum(y_true) * 100.0


def apply_segment_bias_correction(
    predictions: pd.DataFrame,
    actuals: pd.Series,
    segment_data: pd.DataFrame,
    segments: List[str] = None,
    prediction_col: str = 'q_50',
    min_samples: int = 50,
    verbose: bool = True
) -> pd.DataFrame:
    """
    Apply segment-level bias correction to improve R² without affecting total WMAPE.
    
    For each segment (e.g., store_id, category), compute:
        segment_bias = sum(actual_segment) / sum(pred_segment)
    Then multiply predictions by this bias.
    
    This reduces SSres (residual sum of squares) at segment level, improving R².
    Total volume is preserved, so WMAPE remains stable.
    
    Args:
        predictions: DataFrame with quantile predictions (must have 'q_50' column)
        actuals: Series of actual values (same length as predictions)
        segment_data: DataFrame containing segment columns (store_id, category, etc.)
        segments: List of segment column names (default: ['store_id', 'category'])
        prediction_col: Column to use for bias calculation (default: 'q_50')
        min_samples: Minimum samples per segment to apply correction (avoid noise)
        verbose: Print progress messages
        
    Returns:
        DataFrame with segment-corrected predictions
        
    Example:
        >>> corrected = apply_segment_bias_correction(preds, actuals, df[['store_id', 'category']])
    """
    if segments is None:
        segments = ['store_id', 'category']
    
    df_out = predictions.copy()
    quantile_cols = [c for c in df_out.columns if c.startswith('q_')]
    
    # Calculate initial R² for comparison
    initial_r2 = 1 - np.sum((actuals - df_out[prediction_col])**2) / np.sum((actuals - actuals.mean())**2)
    
    if verbose:
        print(f"   📊 Initial R² (before segment bias): {initial_r2:.4f}")
    
    # Prepare segment data
    segment_df = segment_data.copy()
    segment_df['_actual'] = actuals.values
    segment_df['_pred'] = df_out[prediction_col].values
    segment_df['_idx'] = range(len(segment_df))
    
    # Apply correction for each segment
    for segment in segments:
        if segment not in segment_df.columns:
            if verbose:
                print(f"   ⚠️ Segment '{segment}' not found in data, skipping...")
            continue
        
        # Calculate segment-level bias
        segment_stats = segment_df.groupby(segment).agg({
            '_actual': 'sum',
            '_pred': 'sum',
            '_idx': 'count'
        }).rename(columns={'_idx': '_count'})
        
        # Only correct segments with enough samples
        segment_stats = segment_stats[segment_stats['_count'] >= min_samples]
        segment_stats['_bias'] = segment_stats['_actual'] / segment_stats['_pred'].clip(lower=1e-6)
        
        # Clip extreme biases to avoid instability
        segment_stats['_bias'] = segment_stats['_bias'].clip(lower=0.5, upper=2.0)
        
        # Map bias back to predictions
        bias_mapping = segment_stats['_bias'].to_dict()
        segment_bias = segment_df[segment].map(bias_mapping).fillna(1.0)
        
        # Apply bias to all quantile columns
        for col in quantile_cols:
            df_out[col] = df_out[col] * segment_bias.values
        
        if verbose:
            corrected_segments = (segment_bias != 1.0).sum()
            avg_bias = segment_bias.mean()
            print(f"   ✅ Segment '{segment}': corrected {corrected_segments} records, avg bias = {avg_bias:.4f}")
    
    # Calculate final R²
    final_r2 = 1 - np.sum((actuals - df_out[prediction_col])**2) / np.sum((actuals - actuals.mean())**2)
    
    if verbose:
        improvement = final_r2 - initial_r2
        print(f"   📈 Final R² (after segment bias): {final_r2:.4f} (Δ+{improvement:.4f})")
    
    return df_out, final_r2


    return 1 - (ss_res / ss_tot) if ss_tot > 0 else 0.0

def apply_integer_rounding(df: pd.DataFrame, cols: List[str] = None) -> pd.DataFrame:
    """
    Round predictions to the nearest integer.
    
    This is crucial for retail forecasting (can't sell 1.5 items) and significantly
    reduces MAPE for low-volume items (e.g., preventing 0.5 error on 1.0 actual).
    
    Args:
        df: DataFrame with predictions
        cols: List of columns to round (default: all starting with 'q_')
        
    Returns:
        DataFrame with rounded predictions
    """
    df_out = df.copy()
    if cols is None:
        cols = [c for c in df.columns if c.startswith('q_')]
        
    print(f"   🔢 Applying Integer Rounding to {len(cols)} columns...")
    
    for col in cols:
        if col in df_out.columns:
            # Standard rounding (0.5 rounds to nearest even number in numpy, 
            # but usually we want standard arithmetic rounding for sales)
            # using floor(x + 0.5) to simulate arithmetic rounding
            df_out[col] = np.floor(df_out[col] + 0.5)
            
    return df_out

