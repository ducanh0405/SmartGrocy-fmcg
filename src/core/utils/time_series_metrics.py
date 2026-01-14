"""
Time Series Evaluation Metrics for FMCG Sales Forecasting.

Provides robust evaluation metrics for time series forecasting that are less sensitive
to outliers and scale-independent, replacing problematic MAPE with sMAPE and MASE.
"""

from typing import Dict

import numpy as np
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score


class TimeSeriesMetrics:
    """
    Comprehensive time series evaluation metrics.

    Provides scale-independent and outlier-robust metrics for demand forecasting.
    """

    @staticmethod
    def calculate_all_metrics(
        y_true: np.ndarray, y_pred: np.ndarray, y_train: np.ndarray = None
    ) -> Dict[str, float]:
        """
        Calculate comprehensive set of time series evaluation metrics.

        Args:
            y_true: Actual values
            y_pred: Predicted values
            y_train: Training data for MASE calculation (optional)

        Returns:
            Dictionary of metric names and values
        """
        metrics = {}

        # Basic regression metrics
        metrics["MAE"] = mean_absolute_error(y_true, y_pred)
        metrics["RMSE"] = np.sqrt(mean_squared_error(y_true, y_pred))
        metrics["R2"] = r2_score(y_true, y_pred)

        # Time series specific metrics
        metrics["sMAPE"] = TimeSeriesMetrics.smape(y_true, y_pred)
        metrics["MASE"] = TimeSeriesMetrics.mase(y_true, y_pred, y_train)
        metrics["RMSSE"] = TimeSeriesMetrics.rmsse(y_true, y_pred, y_train)
        metrics["Mean_Absolute_Percentage_Error"] = TimeSeriesMetrics.mdape(
            y_true, y_pred
        )

        # Distribution-aware metrics
        metrics["Prediction_Interval_Coverage"] = (
            TimeSeriesMetrics.prediction_interval_coverage(y_true, y_pred)
        )

        # Business-relevant metrics
        metrics["Bias"] = np.mean(y_pred - y_true)  # Systematic over/under prediction
        metrics["Mean_Absolute_Scaled_Error"] = metrics["MASE"]  # Alias for clarity

        return metrics

    @staticmethod
    def smape(y_true: np.ndarray, y_pred: np.ndarray) -> float:
        """
        Symmetric Mean Absolute Percentage Error (sMAPE).

        More robust than MAPE for values near zero and outliers.
        Range: 0% to 200% (lower is better).

        Args:
            y_true: Actual values
            y_pred: Predicted values

        Returns:
            sMAPE as percentage
        """
        numerator = 2 * np.abs(y_pred - y_true)
        denominator = np.abs(y_true) + np.abs(y_pred)

        # Handle division by zero
        mask = denominator != 0
        smape_values = np.zeros_like(denominator)
        smape_values[mask] = numerator[mask] / denominator[mask]

        return np.mean(smape_values) * 100

    @staticmethod
    def mase(
        y_true: np.ndarray,
        y_pred: np.ndarray,
        y_train: np.ndarray = None,
        seasonality: int = 1,
    ) -> float:
        """
        Mean Absolute Scaled Error (MASE).

        Scale-independent metric that compares forecast accuracy against
        naive forecast (previous period). Values < 1 indicate better than naive.

        Args:
            y_true: Actual values
            y_pred: Predicted values
            y_train: Training data for naive forecast calculation
            seasonality: Seasonal period (default: 1 for non-seasonal)

        Returns:
            MASE value (lower is better)
        """
        if y_train is None:
            # Use first-order naive forecast from test data
            naive_forecast = np.roll(y_true, seasonality)
            naive_forecast[:seasonality] = y_true[0]  # Fill first values
        else:
            # Use training data for naive forecast
            naive_forecast = np.roll(y_train, seasonality)
            naive_forecast[:seasonality] = y_train[0]

        # Calculate errors
        forecast_errors = np.abs(y_true - y_pred)
        naive_errors = np.abs(y_true - naive_forecast[: len(y_true)])

        # MASE = mean(forecast_errors) / mean(naive_errors)
        return np.mean(forecast_errors) / (
            np.mean(naive_errors) + 1e-10
        )  # Avoid division by zero

    @staticmethod
    def rmsse(
        y_true: np.ndarray,
        y_pred: np.ndarray,
        y_train: np.ndarray = None,
        seasonality: int = 1,
    ) -> float:
        """
        Root Mean Squared Scaled Error (RMSSE).

        Similar to MASE but uses RMSE instead of MAE, more sensitive to large errors.

        Args:
            y_true: Actual values
            y_pred: Predicted values
            y_train: Training data for naive forecast calculation
            seasonality: Seasonal period

        Returns:
            RMSSE value (lower is better)
        """
        if y_train is None:
            naive_forecast = np.roll(y_true, seasonality)
            naive_forecast[:seasonality] = y_true[0]
        else:
            naive_forecast = np.roll(y_train, seasonality)
            naive_forecast[:seasonality] = y_train[0]

        # Calculate squared errors
        forecast_errors = (y_true - y_pred) ** 2
        naive_errors = (y_true - naive_forecast[: len(y_true)]) ** 2

        # RMSSE = sqrt(mean(forecast_errors)) / sqrt(mean(naive_errors))
        return np.sqrt(np.mean(forecast_errors)) / (
            np.sqrt(np.mean(naive_errors)) + 1e-10
        )

    @staticmethod
    def mdape(y_true: np.ndarray, y_pred: np.ndarray) -> float:
        """
        Median Absolute Percentage Error (MdAPE).

        More robust to outliers than MAPE. Uses median instead of mean.

        Args:
            y_true: Actual values
            y_pred: Predicted values

        Returns:
            MdAPE as percentage
        """
        percentage_errors = np.abs((y_true - y_pred) / (y_true + 1e-10)) * 100
        return np.median(percentage_errors)

    @staticmethod
    def prediction_interval_coverage(
        y_true: np.ndarray, y_pred: np.ndarray, confidence_level: float = 0.95
    ) -> float:
        """
        Calculate prediction interval coverage.

        Measures what percentage of actual values fall within predicted intervals.
        For point predictions, this approximates coverage based on residuals.

        Args:
            y_true: Actual values
            y_pred: Predicted values
            confidence_level: Target confidence level

        Returns:
            Coverage percentage
        """
        # For point predictions, use residual-based approximation
        residuals = y_true - y_pred
        residual_std = np.std(residuals)

        # Approximate prediction intervals
        z_score = 1.96  # 95% confidence for normal distribution
        lower_bound = y_pred - z_score * residual_std
        upper_bound = y_pred + z_score * residual_std

        # Calculate coverage
        coverage = np.mean((y_true >= lower_bound) & (y_true <= upper_bound))
        return coverage * 100

    @staticmethod
    def calculate_quantile_metrics(
        y_true: np.ndarray, quantiles_dict: Dict[float, np.ndarray]
    ) -> Dict[str, float]:
        """
        Calculate metrics for quantile predictions.

        Args:
            y_true: Actual values
            quantiles_dict: Dictionary of quantile levels to predictions

        Returns:
            Dictionary of quantile-specific metrics
        """
        metrics = {}

        for quantile, y_pred in quantiles_dict.items():
            quantile_name = f"q{int(quantile * 100)}"

            # Quantile-specific metrics
            metrics[f"{quantile_name}_MAE"] = mean_absolute_error(y_true, y_pred)
            metrics[f"{quantile_name}_sMAPE"] = TimeSeriesMetrics.smape(y_true, y_pred)

            # Quantile loss (pinball loss)
            metrics[f"{quantile_name}_Pinball_Loss"] = TimeSeriesMetrics.pinball_loss(
                y_true, y_pred, quantile
            )

        return metrics

    @staticmethod
    def pinball_loss(y_true: np.ndarray, y_pred: np.ndarray, quantile: float) -> float:
        """
        Pinball loss for quantile regression evaluation.

        Args:
            y_true: Actual values
            y_pred: Predicted quantile predictions
            quantile: Quantile level (0-1)

        Returns:
            Pinball loss value
        """
        errors = y_true - y_pred
        return np.mean(np.maximum(quantile * errors, (quantile - 1) * errors))

    @staticmethod
    def interpret_metrics(metrics: Dict[str, float]) -> Dict[str, str]:
        """
        Provide interpretation of metric values.

        Args:
            metrics: Dictionary of calculated metrics

        Returns:
            Dictionary of metric interpretations
        """
        interpretations = {}

        # sMAPE interpretation
        smape = metrics.get("sMAPE", 0)
        if smape < 10:
            interpretations["sMAPE"] = "Excellent (< 10%)"
        elif smape < 20:
            interpretations["sMAPE"] = "Good (10-20%)"
        elif smape < 30:
            interpretations["sMAPE"] = "Fair (20-30%)"
        else:
            interpretations["sMAPE"] = "Poor (> 30%)"

        # MASE interpretation
        mase = metrics.get("MASE", float("inf"))
        if mase < 0.5:
            interpretations["MASE"] = "Excellent (< 0.5)"
        elif mase < 1.0:
            interpretations["MASE"] = "Better than naive (0.5-1.0)"
        elif mase < 1.5:
            interpretations["MASE"] = "Comparable to naive (1.0-1.5)"
        else:
            interpretations["MASE"] = "Worse than naive (> 1.5)"

        # R² interpretation
        r2 = metrics.get("R2", 0)
        if r2 > 0.8:
            interpretations["R2"] = "Excellent (> 0.8)"
        elif r2 > 0.6:
            interpretations["R2"] = "Good (0.6-0.8)"
        elif r2 > 0.3:
            interpretations["R2"] = "Fair (0.3-0.6)"
        else:
            interpretations["R2"] = "Poor (< 0.3)"

        return interpretations
