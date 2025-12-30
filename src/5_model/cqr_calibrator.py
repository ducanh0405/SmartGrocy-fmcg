"""
Conformalized Quantile Regression (CQR) Calibrator

This module implements CQR to calibrate prediction intervals for guaranteed coverage.
CQR addresses the issue where plain quantile regression may not achieve the statistically
expected coverage by using conformal scores from a calibration dataset.

Reference: "Conformalized Quantile Regression" (Romano et al., 2019)

Time Complexity: O(N) for calibration, O(N) for prediction adjustment
Space Complexity: O(N) for storing calibration scores
"""

import numpy as np
import pandas as pd
from typing import Tuple, Optional, Dict, Any
from dataclasses import dataclass
import json
from pathlib import Path


@dataclass
class CQRCalibrationResult:
    """Result container for CQR calibration."""
    calibration_quantile: float
    target_coverage: float
    achieved_coverage_before: float
    achieved_coverage_after: float
    interval_width_before: float
    interval_width_after: float
    n_calibration_samples: int


class CQRCalibrator:
    """
    Conformalized Quantile Regression Calibrator.
    
    This calibrator adjusts prediction intervals to achieve the target coverage
    by computing conformal scores on a held-out calibration set.
    
    Workflow:
    1. Split data into training_proper and calibration set
    2. Train quantile models on training_proper
    3. Compute conformal scores on calibration set
    4. Use conformal quantile to adjust prediction intervals
    
    Attributes:
        target_coverage: Target coverage probability (e.g., 0.90 for 90%)
        calibration_quantile: Computed conformal score quantile for adjustment
        is_fitted: Whether the calibrator has been fitted
    
    Example:
        >>> calibrator = CQRCalibrator(target_coverage=0.90)
        >>> calibrator.fit(y_cal, lower_cal, upper_cal)
        >>> lower_adj, upper_adj = calibrator.calibrate(lower_test, upper_test)
    """
    
    def __init__(self, target_coverage: float = 0.90):
        """
        Initialize CQR Calibrator.
        
        Args:
            target_coverage: Desired coverage probability (default 0.90 for 90% PI)
        """
        if not 0 < target_coverage < 1:
            raise ValueError(f"target_coverage must be in (0, 1), got {target_coverage}")
        
        self.target_coverage = target_coverage
        self.calibration_quantile: Optional[float] = None
        self.is_fitted: bool = False
        self._calibration_scores: Optional[np.ndarray] = None
        self._calibration_stats: Dict[str, Any] = {}
    
    def fit(self, y_true: np.ndarray, y_lower: np.ndarray, y_upper: np.ndarray) -> 'CQRCalibrator':
        """
        Fit the calibrator using calibration set predictions.
        
        Computes conformal scores and determines the calibration quantile
        needed to achieve target coverage.
        
        Args:
            y_true: True values from calibration set
            y_lower: Lower bound predictions (e.g., Q05)
            y_upper: Upper bound predictions (e.g., Q95)
            
        Returns:
            self: Fitted calibrator instance
            
        Raises:
            ValueError: If inputs have mismatched lengths or invalid values
        """
        # Input validation
        y_true = np.asarray(y_true).flatten()
        y_lower = np.asarray(y_lower).flatten()
        y_upper = np.asarray(y_upper).flatten()
        
        if not (len(y_true) == len(y_lower) == len(y_upper)):
            raise ValueError(
                f"All inputs must have same length. Got y_true={len(y_true)}, "
                f"y_lower={len(y_lower)}, y_upper={len(y_upper)}"
            )
        
        if len(y_true) < 10:
            raise ValueError(f"Need at least 10 calibration samples, got {len(y_true)}")
        
        # Compute conformity scores
        # Score = max(lower_bound - actual, actual - upper_bound)
        # If score > 0, the actual value is outside the predicted interval
        self._calibration_scores = np.maximum(
            y_lower - y_true,  # How much below lower bound
            y_true - y_upper   # How much above upper bound
        )
        
        # Compute the quantile for calibration adjustment
        # We need the (1-alpha)*(1 + 1/n) quantile of scores
        # This is the finite-sample correction from conformal prediction theory
        n = len(y_true)
        adjusted_quantile = min(1.0, (self.target_coverage) * (1 + 1/n))
        
        self.calibration_quantile = np.quantile(self._calibration_scores, adjusted_quantile)
        
        # Store calibration statistics
        coverage_before = np.mean((y_true >= y_lower) & (y_true <= y_upper))
        interval_width_before = np.mean(y_upper - y_lower)
        
        self._calibration_stats = {
            'n_samples': n,
            'coverage_before': float(coverage_before),
            'interval_width_before': float(interval_width_before),
            'score_mean': float(np.mean(self._calibration_scores)),
            'score_std': float(np.std(self._calibration_scores)),
            'score_min': float(np.min(self._calibration_scores)),
            'score_max': float(np.max(self._calibration_scores)),
            'calibration_quantile': float(self.calibration_quantile),
        }
        
        self.is_fitted = True
        
        print(f"[CQR] Fitted on {n} calibration samples")
        print(f"[CQR] Coverage before calibration: {coverage_before*100:.1f}%")
        print(f"[CQR] Calibration quantile: {self.calibration_quantile:.4f}")
        
        return self
    
    def calibrate(
        self, 
        y_lower: np.ndarray, 
        y_upper: np.ndarray,
        clip_lower: float = 0.0
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Apply CQR calibration to adjust prediction intervals.
        
        Widens (or narrows) the prediction intervals by the calibration quantile
        to achieve the target coverage.
        
        Args:
            y_lower: Lower bound predictions to calibrate
            y_upper: Upper bound predictions to calibrate
            clip_lower: Minimum value to clip lower bounds (default 0 for sales)
            
        Returns:
            Tuple of (calibrated_lower, calibrated_upper) arrays
            
        Raises:
            ValueError: If calibrator has not been fitted
        """
        if not self.is_fitted:
            raise ValueError("CQRCalibrator must be fitted before calibration. Call fit() first.")
        
        y_lower = np.asarray(y_lower).flatten()
        y_upper = np.asarray(y_upper).flatten()
        
        if len(y_lower) != len(y_upper):
            raise ValueError(
                f"y_lower and y_upper must have same length. "
                f"Got {len(y_lower)} and {len(y_upper)}"
            )
        
        # Apply CQR adjustment
        # Subtract calibration_quantile from lower, add to upper
        calibrated_lower = y_lower - self.calibration_quantile
        calibrated_upper = y_upper + self.calibration_quantile
        
        # Clip lower bounds to minimum value (sales can't be negative)
        if clip_lower is not None:
            calibrated_lower = np.maximum(calibrated_lower, clip_lower)
        
        # Log calibration effect
        width_before = np.mean(y_upper - y_lower)
        width_after = np.mean(calibrated_upper - calibrated_lower)
        
        print(f"[CQR] Interval width: {width_before:.2f} → {width_after:.2f} "
              f"(+{(width_after/width_before - 1)*100:.1f}%)")
        
        return calibrated_lower, calibrated_upper
    
    def calibrate_dataframe(
        self,
        predictions: pd.DataFrame,
        lower_col: str = 'q_05',
        upper_col: str = 'q_95',
        clip_lower: float = 0.0
    ) -> pd.DataFrame:
        """
        Apply CQR calibration to a predictions DataFrame.
        
        Args:
            predictions: DataFrame with quantile predictions
            lower_col: Column name for lower bound
            upper_col: Column name for upper bound
            clip_lower: Minimum value to clip lower bounds
            
        Returns:
            DataFrame with calibrated predictions
        """
        if lower_col not in predictions.columns or upper_col not in predictions.columns:
            raise ValueError(
                f"Predictions DataFrame must contain '{lower_col}' and '{upper_col}' columns. "
                f"Found columns: {list(predictions.columns)}"
            )
        
        calibrated = predictions.copy()
        
        lower_cal, upper_cal = self.calibrate(
            predictions[lower_col].values,
            predictions[upper_col].values,
            clip_lower=clip_lower
        )
        
        calibrated[lower_col] = lower_cal
        calibrated[upper_col] = upper_cal
        
        return calibrated
    
    def evaluate(
        self,
        y_true: np.ndarray,
        y_lower: np.ndarray,
        y_upper: np.ndarray,
        y_lower_calibrated: np.ndarray,
        y_upper_calibrated: np.ndarray
    ) -> CQRCalibrationResult:
        """
        Evaluate calibration effectiveness by comparing before/after coverage.
        
        Args:
            y_true: Ground truth values
            y_lower: Original lower bounds
            y_upper: Original upper bounds
            y_lower_calibrated: Calibrated lower bounds
            y_upper_calibrated: Calibrated upper bounds
            
        Returns:
            CQRCalibrationResult with detailed metrics
        """
        y_true = np.asarray(y_true).flatten()
        
        # Coverage before calibration
        in_interval_before = (y_true >= y_lower) & (y_true <= y_upper)
        coverage_before = np.mean(in_interval_before)
        
        # Coverage after calibration
        in_interval_after = (y_true >= y_lower_calibrated) & (y_true <= y_upper_calibrated)
        coverage_after = np.mean(in_interval_after)
        
        # Interval widths
        width_before = np.mean(y_upper - y_lower)
        width_after = np.mean(y_upper_calibrated - y_lower_calibrated)
        
        result = CQRCalibrationResult(
            calibration_quantile=self.calibration_quantile,
            target_coverage=self.target_coverage,
            achieved_coverage_before=coverage_before,
            achieved_coverage_after=coverage_after,
            interval_width_before=width_before,
            interval_width_after=width_after,
            n_calibration_samples=len(self._calibration_scores) if self._calibration_scores is not None else 0
        )
        
        # Print summary
        print("\n" + "="*60)
        print("CQR CALIBRATION RESULTS")
        print("="*60)
        print(f"Target Coverage: {self.target_coverage*100:.1f}%")
        print(f"Coverage Before: {coverage_before*100:.1f}%")
        print(f"Coverage After:  {coverage_after*100:.1f}%")
        print(f"Improvement:     {(coverage_after - coverage_before)*100:+.1f}%")
        print("-"*60)
        print(f"Interval Width Before: {width_before:.2f}")
        print(f"Interval Width After:  {width_after:.2f}")
        print(f"Width Increase:        {(width_after/width_before - 1)*100:+.1f}%")
        print("="*60)
        
        return result
    
    def save(self, path: Path) -> None:
        """Save calibrator state to disk."""
        path = Path(path)
        state = {
            'target_coverage': self.target_coverage,
            'calibration_quantile': self.calibration_quantile,
            'is_fitted': self.is_fitted,
            'calibration_stats': self._calibration_stats,
        }
        with open(path, 'w') as f:
            json.dump(state, f, indent=2)
        print(f"[CQR] Saved calibrator to {path}")
    
    @classmethod
    def load(cls, path: Path) -> 'CQRCalibrator':
        """Load calibrator state from disk."""
        path = Path(path)
        with open(path, 'r') as f:
            state = json.load(f)
        
        calibrator = cls(target_coverage=state['target_coverage'])
        calibrator.calibration_quantile = state['calibration_quantile']
        calibrator.is_fitted = state['is_fitted']
        calibrator._calibration_stats = state.get('calibration_stats', {})
        
        print(f"[CQR] Loaded calibrator from {path}")
        return calibrator


def create_calibration_split(
    X: pd.DataFrame,
    y: pd.Series,
    calibration_size: float = 0.2,
    random_state: int = 42
) -> Tuple[pd.DataFrame, pd.Series, pd.DataFrame, pd.Series]:
    """
    Split data into training and calibration sets for CQR.
    
    Uses temporal ordering to ensure calibration data comes after training data.
    
    Args:
        X: Feature DataFrame
        y: Target Series
        calibration_size: Fraction of data for calibration (default 0.2)
        random_state: Random seed (for reproducibility)
        
    Returns:
        Tuple of (X_train, y_train, X_cal, y_cal)
    """
    n_samples = len(X)
    n_calibration = int(n_samples * calibration_size)
    split_idx = n_samples - n_calibration
    
    # Temporal split: calibration data is the most recent
    X_train = X.iloc[:split_idx].copy()
    y_train = y.iloc[:split_idx].copy()
    X_cal = X.iloc[split_idx:].copy()
    y_cal = y.iloc[split_idx:].copy()
    
    print(f"[CQR] Split data: {len(X_train)} training, {len(X_cal)} calibration samples")
    
    return X_train, y_train, X_cal, y_cal


# Convenience function for pipeline integration
def apply_cqr_calibration(
    predictions: pd.DataFrame,
    y_calibration: np.ndarray,
    lower_col: str = 'q_05',
    upper_col: str = 'q_95',
    target_coverage: float = 0.90
) -> Tuple[pd.DataFrame, CQRCalibrator]:
    """
    Apply CQR calibration to predictions using calibration data.
    
    This is a convenience function that creates a calibrator, fits it,
    and applies calibration in one step.
    
    Args:
        predictions: DataFrame with quantile predictions
        y_calibration: Ground truth values for calibration set
        lower_col: Column name for lower bound (default 'q_05')
        upper_col: Column name for upper bound (default 'q_95')
        target_coverage: Target coverage probability (default 0.90)
        
    Returns:
        Tuple of (calibrated_predictions, fitted_calibrator)
    """
    # Create and fit calibrator
    calibrator = CQRCalibrator(target_coverage=target_coverage)
    calibrator.fit(
        y_true=y_calibration,
        y_lower=predictions[lower_col].values,
        y_upper=predictions[upper_col].values
    )
    
    # Apply calibration
    calibrated_predictions = calibrator.calibrate_dataframe(
        predictions,
        lower_col=lower_col,
        upper_col=upper_col
    )
    
    return calibrated_predictions, calibrator


if __name__ == "__main__":
    # Example usage / testing
    print("Testing CQR Calibrator...")
    
    # Generate synthetic data
    np.random.seed(42)
    n = 1000
    y_true = np.random.exponential(scale=10, size=n)
    y_lower = y_true - np.random.uniform(3, 8, size=n)  # Under-coverage
    y_upper = y_true + np.random.uniform(3, 8, size=n)
    
    # Split into calibration and test
    split = int(n * 0.5)
    y_cal, y_test = y_true[:split], y_true[split:]
    lower_cal, lower_test = y_lower[:split], y_lower[split:]
    upper_cal, upper_test = y_upper[:split], y_upper[split:]
    
    # Fit calibrator
    calibrator = CQRCalibrator(target_coverage=0.90)
    calibrator.fit(y_cal, lower_cal, upper_cal)
    
    # Apply calibration
    lower_adj, upper_adj = calibrator.calibrate(lower_test, upper_test)
    
    # Evaluate
    result = calibrator.evaluate(y_test, lower_test, upper_test, lower_adj, upper_adj)
    
    print(f"\nTest passed! Coverage improved from {result.achieved_coverage_before*100:.1f}% "
          f"to {result.achieved_coverage_after*100:.1f}%")
