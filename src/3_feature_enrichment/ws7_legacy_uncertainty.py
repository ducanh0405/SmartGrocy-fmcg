"""
Workstream 7: Uncertainty-Aware Features
=========================================

Creates features specifically designed to improve quantile regression performance
and uncertainty estimation for better coverage metrics.

Features created:
- Volatility-based features (rolling std, CV)
- Confidence interval features
- Probabilistic features
- Risk-adjusted features

Time Complexity: O(N) - Linear in dataset size
Space Complexity: O(N) - New feature columns
"""

from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

# Import with fallback for different contexts
try:
    from ..core.base import BaseWorkstream
    from ..core.logger import PipelineLogger
except ImportError:
    # Fallback for direct execution
    try:
        from core.base import BaseWorkstream
        from core.logger import PipelineLogger
    except ImportError:
        # Basic fallback implementations
        class BaseWorkstream:
            def __init__(self, name, priority=1, description=""):
                self.name = name
                self.priority = priority
                self.description = description
                self.created_features = []

        class PipelineLogger:
            def __init__(self, name="WS7", **kwargs):
                self.name = name

            def info(self, msg):
                print(f"[INFO] {msg}")

            def warning(self, msg):
                print(f"[WARNING] {msg}")

            def error(self, msg):
                print(f"[ERROR] {msg}")


class UncertaintyFeaturesWorkstream(BaseWorkstream):
    """
    WS7: Creates uncertainty-aware features for improved quantile regression.

    Focuses on volatility, risk, and probabilistic features that help models
    better estimate prediction intervals and uncertainty bounds.

    Time Complexity: O(N) - Single pass operations with rolling windows
    Space Complexity: O(N) - Creates ~15-20 new features
    """

    def __init__(self, input_cols: List[str], config: Optional[Dict[str, Any]] = None):
        """
        Initialize uncertainty features workstream.

        Args:
            input_cols: List of input column names
            config: Configuration dictionary with uncertainty parameters
        """
        super().__init__(name="WS7_UncertaintyFeatures", input_cols=input_cols)

        # Default configuration optimized for quantile regression
        default_config = {
            "volatility_windows": [7, 14, 21, 30],  # Rolling windows for volatility
            "confidence_levels": [0.8, 0.9, 0.95],  # Confidence levels for intervals
            "risk_windows": [7, 14, 28],  # Risk-adjusted feature windows
            "probabilistic_features": True,  # Enable probabilistic transformations
            "scale_features": True,  # Scale features for stability
            "target_column": "units_sold",
        }

        self.config = {**default_config, **(config or {})}
        self.logger = PipelineLogger(self.name)
        self.created_features: List[str] = []

    def _process_impl(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Create uncertainty-aware features for quantile regression improvement.

        Args:
            df: Input dataframe with sales and feature data

        Returns:
            DataFrame with additional uncertainty features
        """
        self.logger.info(
            " Creating uncertainty-aware features for quantile regression..."
        )

        # Validate input
        if self.config["target_column"] not in df.columns:
            raise ValueError(
                f"Target column '{self.config['target_column']}' not found in dataframe"
            )

        result_df = df.copy()
        target_col = self.config["target_column"]

        # 1. Volatility Features - Measure prediction uncertainty
        result_df = self._create_volatility_features(result_df, target_col)

        # 2. Confidence Interval Features - Historical prediction bounds
        result_df = self._create_confidence_features(result_df, target_col)

        # 3. Risk-Adjusted Features - Volatility-normalized metrics
        result_df = self._create_risk_features(result_df, target_col)

        # 4. Probabilistic Features - Distribution-aware transformations
        if self.config["probabilistic_features"]:
            result_df = self._create_probabilistic_features(result_df, target_col)

        # 5. Scale features for numerical stability
        if self.config["scale_features"]:
            result_df = self._scale_uncertainty_features(result_df)

        self.logger.info(
            f" Created {len(self.created_features)} uncertainty features: {self.created_features}"
        )

        return result_df

    def _create_volatility_features(
        self, df: pd.DataFrame, target_col: str
    ) -> pd.DataFrame:
        """Create volatility-based features that indicate prediction uncertainty."""
        self.logger.info(" Creating volatility features...")

        for window in self.config["volatility_windows"]:
            # Rolling volatility (coefficient of variation)
            rolling_mean = df[target_col].rolling(
                window=window, min_periods=max(3, window // 3)
            )
            rolling_std = df[target_col].rolling(
                window=window, min_periods=max(3, window // 3)
            )

            # Coefficient of variation (CV)
            cv = (rolling_std.std() / (rolling_mean.mean() + 1e-8)).fillna(0)
            feature_name = f"{target_col}_cv_{window}d"
            df[feature_name] = cv
            self.created_features.append(feature_name)

            # Volatility ratio (current vs historical)
            hist_vol = rolling_std.std().shift(window)
            curr_vol = df[target_col].rolling(window=window // 2, min_periods=2).std()
            vol_ratio = (curr_vol / (hist_vol + 1e-8)).fillna(1.0)
            feature_name = f"{target_col}_vol_ratio_{window}d"
            df[feature_name] = vol_ratio
            self.created_features.append(feature_name)

            # Volatility trend (slope of volatility)
            vol_trend = (
                rolling_std.std().diff(window // 2).rolling(window=window // 2).mean()
            )
            feature_name = f"{target_col}_vol_trend_{window}d"
            df[feature_name] = vol_trend.fillna(0)
            self.created_features.append(feature_name)

        return df

    def _create_confidence_features(
        self, df: pd.DataFrame, target_col: str
    ) -> pd.DataFrame:
        """Create confidence interval features based on historical distributions."""
        self.logger.info(" Creating confidence interval features...")

        for conf_level in self.config["confidence_levels"]:
            for window in [14, 28]:  # Use reasonable windows for confidence intervals
                # Rolling quantiles for confidence bounds
                lower_quantile = (1 - conf_level) / 2
                upper_quantile = 1 - lower_quantile

                rolling_lower = (
                    df[target_col]
                    .rolling(window=window, min_periods=max(5, window // 4))
                    .quantile(lower_quantile)
                )
                rolling_upper = (
                    df[target_col]
                    .rolling(window=window, min_periods=max(5, window // 4))
                    .quantile(upper_quantile)
                )
                rolling_median = (
                    df[target_col]
                    .rolling(window=window, min_periods=max(5, window // 4))
                    .median()
                )

                # Confidence interval width (uncertainty measure)
                ci_width = rolling_upper - rolling_lower
                feature_name = (
                    f"{target_col}_ci_width_{int(conf_level * 100)}pct_{window}d"
                )
                df[feature_name] = ci_width.fillna(ci_width.mean())
                self.created_features.append(feature_name)

                # Position within confidence interval (0-1 scale)
                ci_position = (
                    (df[target_col] - rolling_lower) / (ci_width + 1e-8)
                ).clip(0, 1)
                feature_name = (
                    f"{target_col}_ci_position_{int(conf_level * 100)}pct_{window}d"
                )
                df[feature_name] = ci_position.fillna(0.5)
                self.created_features.append(feature_name)

                # Distance from median (central tendency measure)
                dist_from_median = abs(df[target_col] - rolling_median) / (
                    rolling_median + 1e-8
                )
                feature_name = (
                    f"{target_col}_dist_median_{int(conf_level * 100)}pct_{window}d"
                )
                df[feature_name] = dist_from_median.fillna(0)
                self.created_features.append(feature_name)

        return df

    def _create_risk_features(self, df: pd.DataFrame, target_col: str) -> pd.DataFrame:
        """Create risk-adjusted features normalized by volatility."""
        self.logger.info(" Creating risk-adjusted features...")

        for window in self.config["risk_windows"]:
            # Sharpe-like ratio (return / volatility)
            returns = df[target_col].pct_change().fillna(0)
            volatility = (
                returns.rolling(window=window, min_periods=max(3, window // 3))
                .std()
                .fillna(0)
            )

            sharpe_ratio = returns / (volatility + 1e-8)
            feature_name = f"{target_col}_sharpe_{window}d"
            df[feature_name] = sharpe_ratio
            self.created_features.append(feature_name)

            # Value at Risk (VaR) - historical simulation
            rolling_returns = (
                df[target_col]
                .pct_change()
                .rolling(window=window, min_periods=max(5, window // 4))
            )
            var_95 = rolling_returns.quantile(0.05).fillna(0)  # 95% VaR
            var_99 = rolling_returns.quantile(0.01).fillna(0)  # 99% VaR

            feature_name = f"{target_col}_var_95_{window}d"
            df[feature_name] = var_95
            self.created_features.append(feature_name)

            feature_name = f"{target_col}_var_99_{window}d"
            df[feature_name] = var_99
            self.created_features.append(feature_name)

            # Expected Shortfall (CVaR) - average of losses beyond VaR
            def calculate_cvar(returns_series, var_threshold):
                losses = returns_series[returns_series <= var_threshold]
                return losses.mean() if len(losses) > 0 else 0

            cvar_95 = rolling_returns.apply(
                lambda x, v=var_95: calculate_cvar(x, v.loc[x.index[-1]])
            )
            feature_name = f"{target_col}_cvar_95_{window}d"
            df[feature_name] = cvar_95.fillna(0)
            self.created_features.append(feature_name)

        return df

    def _create_probabilistic_features(
        self, df: pd.DataFrame, target_col: str
    ) -> pd.DataFrame:
        """Create probabilistic features for distribution awareness."""
        self.logger.info(" Creating probabilistic features...")

        # Log-normal transformation (if positive values)
        if (df[target_col] > 0).any():
            log_transform = np.log(df[target_col] + 1e-8)
            feature_name = f"{target_col}_log_transform"
            df[feature_name] = log_transform
            self.created_features.append(feature_name)

        # Box-Cox transformation attempt (simplified)
        box_cox = np.sign(df[target_col]) * np.sqrt(np.abs(df[target_col]) + 1)
        feature_name = f"{target_col}_box_cox_like"
        df[feature_name] = box_cox
        self.created_features.append(feature_name)

        # Z-score transformation
        rolling_mean = df[target_col].rolling(window=30, min_periods=7).mean()
        rolling_std = df[target_col].rolling(window=30, min_periods=7).std()
        z_score = (df[target_col] - rolling_mean) / (rolling_std + 1e-8)
        feature_name = f"{target_col}_zscore_30d"
        df[feature_name] = z_score.fillna(0)
        self.created_features.append(feature_name)

        # Skewness and kurtosis features
        for window in [14, 28]:
            rolling_skew = (
                df[target_col]
                .rolling(window=window, min_periods=max(5, window // 3))
                .skew()
            )
            rolling_kurt = (
                df[target_col]
                .rolling(window=window, min_periods=max(5, window // 3))
                .kurt()
            )

            feature_name = f"{target_col}_skewness_{window}d"
            df[feature_name] = rolling_skew.fillna(0)
            self.created_features.append(feature_name)

            feature_name = f"{target_col}_kurtosis_{window}d"
            df[feature_name] = rolling_kurt.fillna(0)
            self.created_features.append(feature_name)

        return df

    def _scale_uncertainty_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Scale uncertainty features for numerical stability."""
        self.logger.info(" Scaling uncertainty features...")

        # Identify uncertainty features (those we just created)
        uncertainty_features = [
            col
            for col in df.columns
            if any(
                prefix in col
                for prefix in [
                    "_cv_",
                    "_vol_",
                    "_ci_",
                    "_dist_",
                    "_sharpe_",
                    "_var_",
                    "_cvar_",
                    "_log_",
                    "_box_cox_",
                    "_zscore_",
                    "_skewness_",
                    "_kurtosis_",
                ]
            )
        ]

        for feature in uncertainty_features:
            if feature in df.columns:
                # Robust scaling (median and IQR)
                median_val = df[feature].median()
                q75, q25 = df[feature].quantile([0.75, 0.25])
                iqr = q75 - q25

                if iqr > 0:
                    scaled_feature = (df[feature] - median_val) / iqr
                    # Clip extreme values
                    scaled_feature = scaled_feature.clip(-5, 5)
                    df[feature] = scaled_feature

        self.logger.info(f" Scaled {len(uncertainty_features)} uncertainty features")
        return df

    def validate(self, df: pd.DataFrame) -> bool:
        """
        Validate uncertainty features quality.

        Args:
            df: DataFrame with uncertainty features

        Returns:
            True if validation passes
        """
        self.logger.info(" Validating uncertainty features...")

        # Check for NaN values
        uncertainty_cols = [col for col in df.columns if col in self.created_features]
        nan_counts = df[uncertainty_cols].isnull().sum()

        if nan_counts.sum() > 0:
            self.logger.warning(
                f" Found NaN values in uncertainty features: {nan_counts[nan_counts > 0].to_dict()}"
            )
            return False

        # Check for infinite values
        inf_counts = np.isinf(df[uncertainty_cols]).sum()

        if inf_counts.sum() > 0:
            self.logger.warning(
                f" Found infinite values in uncertainty features: {inf_counts[inf_counts > 0].to_dict()}"
            )
            return False

        # Check feature ranges are reasonable
        for col in uncertainty_cols:
            if df[col].std() > 100:  # Arbitrary threshold for "reasonable" variance
                self.logger.warning(f" High variance in {col}: std={df[col].std():.2f}")

        self.logger.info(" Uncertainty features validation passed")
        return True
