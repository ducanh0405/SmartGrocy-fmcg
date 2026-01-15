"""
WS4: Uncertainty-Aware Feature Engineering

This module creates uncertainty-aware features to capture data quality,
prediction confidence, and reliability metrics for FMCG sales forecasting.

WORKSTREAM 4: Uncertainty-Aware Features
Expected output: 15-25 features
Time Complexity: O(N) - Single pass through data
Space Complexity: O(N) - Linear space for new feature columns
"""

import warnings
from datetime import datetime
from typing import Any, Dict, Optional

import numpy as np
import pandas as pd

try:
    from .core.base import BaseWorkstream, FeatureValidator
except ImportError:
    # Fallback for direct execution
    from core.base import BaseWorkstream, FeatureValidator

warnings.filterwarnings("ignore")


class UncertaintyAwareConfig:
    """Configuration for Uncertainty-Aware Features."""

    def __init__(self):
        self.confidence_intervals = [0.80, 0.90, 0.95]  # Confidence levels
        self.rolling_windows = [7, 14, 21]  # For uncertainty calculations
        self.missing_data_thresholds = [0.1, 0.25, 0.5]  # Missing data ratios
        self.outlier_z_threshold = 3.0  # Z-score for outlier detection
        self.data_quality_windows = [7, 14, 30]  # For quality metrics


class WS4_UncertaintyAware(BaseWorkstream):
    """
    WS4: Uncertainty-Aware Feature Engineering Workstream.

    Creates features that capture data uncertainty, quality metrics, and
    prediction confidence indicators for more robust forecasting.

    Features Created:
    - Data completeness indicators
    - Missing data patterns
    - Outlier detection and confidence
    - Rolling uncertainty metrics
    - Data quality scores
    - Prediction confidence proxies
    """

    def __init__(self, config: Optional[UncertaintyAwareConfig] = None):
        super().__init__(
            name="WS4_UncertaintyAware",
            priority=4,
            description="Creates uncertainty-aware features for robust forecasting",
        )
        self.config = config or UncertaintyAwareConfig()
        self._validate_config()

    def _validate_config(self) -> None:
        """Validate configuration parameters."""
        if not self.config.confidence_intervals:
            raise ValueError("confidence_intervals cannot be empty")
        if any(ci <= 0 or ci >= 1 for ci in self.config.confidence_intervals):
            raise ValueError("confidence_intervals must be between 0 and 1")

    def execute(self, df: pd.DataFrame) -> pd.DataFrame:
        """Execute uncertainty-aware feature engineering."""
        self.start_time = datetime.now()

        try:
            self._log("Starting WS4 uncertainty-aware feature engineering...")
            self._log(f"Input shape: {df.shape[0]:,} rows × {df.shape[1]} columns")

            # Validate input data
            required_cols = ["units_sold"]
            missing_cols = [col for col in required_cols if col not in df.columns]
            if missing_cols:
                raise ValueError(f"Missing required columns: {missing_cols}")

            # Ensure date column exists
            if "date" not in df.columns:
                self._log(
                    "No date column found, skipping time-based uncertainty features"
                )
                df_date = None
            else:
                df_date = pd.to_datetime(df["date"])

            # Create uncertainty-aware features
            df = self._create_data_completeness_features(df)
            df = self._create_missing_pattern_features(df)
            df = self._create_outlier_detection_features(df)
            df = self._create_rolling_uncertainty_features(df)
            df = self._create_data_quality_features(df)
            df = self._create_prediction_confidence_features(df)

            if df_date is not None:
                df = self._create_temporal_uncertainty_features(df, df_date)

            # Handle missing values
            df = self._handle_missing_values(df)

            self.execution_time = (datetime.now() - self.start_time).total_seconds()
            self._log(
                f"Created {len(self.created_features)} uncertainty-aware features"
            )
            self._log(f"Execution time: {self.execution_time:.2f} seconds")

        except Exception as e:
            self._log(f"Error in WS4 execution: {e}", level="ERROR")
            raise

        return df

    def _create_data_completeness_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create data completeness indicators."""
        self._log("Creating data completeness features...")

        features_created = []

        # Overall completeness score
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        completeness_scores = []

        for col in numeric_cols:
            if col != "units_sold":  # Don't include target
                completeness = (~df[col].isna()).astype(int)
                completeness_scores.append(completeness)

        if completeness_scores:
            # Average completeness across features
            df["data_completeness_avg"] = np.mean(completeness_scores, axis=0)
            features_created.append("data_completeness_avg")

            # Number of complete features per row
            df["data_completeness_count"] = np.sum(completeness_scores, axis=0)
            features_created.append("data_completeness_count")

        # Completeness by feature type
        if "price" in df.columns:
            df["price_data_available"] = (~df["price"].isna()).astype(int)
            features_created.append("price_data_available")

        if "cost" in df.columns:
            df["cost_data_available"] = (~df["cost"].isna()).astype(int)
            features_created.append("cost_data_available")

        self.created_features.extend(features_created)
        self._log(f"Created {len(features_created)} data completeness features")
        return df

    def _create_missing_pattern_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create features based on missing data patterns."""
        self._log("Creating missing pattern features...")

        features_created = []

        # Missing data streaks (consecutive missing values)
        if "price" in df.columns:
            # Identify missing price periods
            missing_price = df["price"].isna().astype(int)

            # Rolling sum of missing values (shows missing streaks)
            for window in [3, 7, 14]:
                df[f"price_missing_streak_{window}d"] = missing_price.rolling(
                    window, min_periods=1
                ).sum()
                features_created.append(f"price_missing_streak_{window}d")

        # Missing data correlation patterns
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        if len(numeric_cols) > 2:
            # Calculate missing data correlation
            missing_matrix = df[numeric_cols].isna().astype(int)

            # Simple missing pattern: are multiple features missing together?
            missing_count_per_row = missing_matrix.sum(axis=1)
            df["missing_features_count"] = missing_count_per_row
            features_created.append("missing_features_count")

            # Missing pattern diversity (coefficient of variation of missing indicators)
            if missing_count_per_row.std() > 0:
                df["missing_pattern_diversity"] = missing_count_per_row.std() / (
                    missing_count_per_row.mean() + 1e-8
                )
                features_created.append("missing_pattern_diversity")

        self.created_features.extend(features_created)
        self._log(f"Created {len(features_created)} missing pattern features")
        return df

    def _create_outlier_detection_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create outlier detection and confidence features."""
        self._log("Creating outlier detection features...")

        features_created = []
        target_col = "units_sold"

        # Z-score based outlier detection
        if len(df) > 10:  # Need minimum sample size
            # Rolling z-score for local outlier detection
            for window in self.config.rolling_windows:
                rolling_mean = df[target_col].rolling(window, min_periods=3).mean()
                rolling_std = df[target_col].rolling(window, min_periods=3).std()

                # Z-score: how many std devs from rolling mean
                z_score = (df[target_col] - rolling_mean) / (rolling_std + 1e-8)
                df[f"outlier_z_score_{window}d"] = z_score
                features_created.append(f"outlier_z_score_{window}d")

                # Outlier confidence (inverse of z-score magnitude)
                df[f"outlier_confidence_{window}d"] = 1.0 / (np.abs(z_score) + 1.0)
                features_created.append(f"outlier_confidence_{window}d")

                # Binary outlier flag
                df[f"is_outlier_{window}d"] = (
                    np.abs(z_score) > self.config.outlier_z_threshold
                ).astype(int)
                features_created.append(f"is_outlier_{window}d")

        # Global outlier detection
        if len(df) > 30:
            global_mean = df[target_col].mean()
            global_std = df[target_col].std()

            global_z_score = (df[target_col] - global_mean) / (global_std + 1e-8)
            df["global_outlier_z_score"] = global_z_score
            features_created.append("global_outlier_z_score")

            df["global_outlier_confidence"] = 1.0 / (np.abs(global_z_score) + 1.0)
            features_created.append("global_outlier_confidence")

        self.created_features.extend(features_created)
        self._log(f"Created {len(features_created)} outlier detection features")
        return df

    def _create_rolling_uncertainty_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create rolling uncertainty and volatility features."""
        self._log("Creating rolling uncertainty features...")

        features_created = []
        target_col = "units_sold"

        for window in self.config.rolling_windows:
            # Rolling coefficient of variation (uncertainty measure)
            rolling_mean = df[target_col].rolling(window, min_periods=3).mean()
            rolling_std = df[target_col].rolling(window, min_periods=3).std()

            cv = rolling_std / (rolling_mean + 1e-8)
            df[f"rolling_cv_{window}d"] = cv  # Coefficient of variation
            features_created.append(f"rolling_cv_{window}d")

            # Rolling range (variability measure)
            rolling_max = df[target_col].rolling(window, min_periods=3).max()
            rolling_min = df[target_col].rolling(window, min_periods=3).min()
            rolling_range = rolling_max - rolling_min

            df[f"rolling_range_{window}d"] = rolling_range
            features_created.append(f"rolling_range_{window}d")

            # Rolling range ratio (normalized variability)
            df[f"rolling_range_ratio_{window}d"] = rolling_range / (rolling_mean + 1e-8)
            features_created.append(f"rolling_range_ratio_{window}d")

        self.created_features.extend(features_created)
        self._log(f"Created {len(features_created)} rolling uncertainty features")
        return df

    def _create_data_quality_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create data quality assessment features."""
        self._log("Creating data quality features...")

        features_created = []

        # Data stability score (rolling consistency)
        target_col = "units_sold"
        for window in self.config.data_quality_windows:
            # Rolling autocorrelation (data consistency)
            if len(df) > window:
                rolling_corr = (
                    df[target_col].rolling(window).corr(df[target_col].shift(1))
                )
                df[f"data_stability_{window}d"] = rolling_corr.fillna(0)
                features_created.append(f"data_stability_{window}d")

        # Feature reliability score
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        reliability_scores = []

        for col in numeric_cols:
            if col != target_col:
                # Reliability based on completeness and variance
                completeness = (~df[col].isna()).mean()
                variance = df[col].var() if ~df[col].isna().all() else 0
                reliability = completeness * min(
                    variance, 1.0
                )  # Cap variance contribution
                reliability_scores.append(reliability)

        if reliability_scores:
            df["feature_reliability_avg"] = np.mean(reliability_scores)
            features_created.append("feature_reliability_avg")

            df["feature_reliability_std"] = (
                np.std(reliability_scores) if len(reliability_scores) > 1 else 0
            )
            features_created.append("feature_reliability_std")

        self.created_features.extend(features_created)
        self._log(f"Created {len(features_created)} data quality features")
        return df

    def _create_prediction_confidence_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create prediction confidence proxy features."""
        self._log("Creating prediction confidence features...")

        features_created = []
        target_col = "units_sold"

        # Historical prediction confidence proxies
        for window in self.config.rolling_windows:
            # Recent trend strength (confidence proxy)
            recent_trend = (
                df[target_col].pct_change().rolling(window, min_periods=3).std()
            )
            df[f"prediction_confidence_{window}d"] = 1.0 / (
                recent_trend + 1.0
            )  # Inverse volatility
            features_created.append(f"prediction_confidence_{window}d")

        # Seasonality confidence (how predictable the pattern is)
        if "month" in df.columns:
            # Monthly pattern consistency
            monthly_avg = df.groupby("month")[target_col].transform("mean")
            monthly_std = df.groupby("month")[target_col].transform("std")
            monthly_cv = monthly_std / (monthly_avg + 1e-8)

            df["seasonal_consistency"] = 1.0 / (monthly_cv + 1.0)  # Inverse CV
            features_created.append("seasonal_consistency")

        # Data recency confidence (newer data = higher confidence)
        if "date" in df.columns:
            df_date = pd.to_datetime(df["date"])
            max_date = df_date.max()
            days_old = (max_date - df_date).dt.days

            # Exponential decay confidence based on data age
            df["data_recency_confidence"] = np.exp(-days_old / 30.0)  # 30-day half-life
            features_created.append("data_recency_confidence")

        self.created_features.extend(features_created)
        self._log(f"Created {len(features_created)} prediction confidence features")
        return df

    def _create_temporal_uncertainty_features(
        self, df: pd.DataFrame, df_date: pd.Series
    ) -> pd.DataFrame:
        """Create temporal uncertainty features."""
        self._log("Creating temporal uncertainty features...")

        features_created = []

        # Weekend uncertainty (sales patterns less predictable on weekends)
        if "day_of_week" in df.columns:
            is_weekend = df["day_of_week"].isin([5, 6]).astype(int)
            df["weekend_uncertainty"] = is_weekend * 0.3  # 30% uncertainty boost
            features_created.append("weekend_uncertainty")

        # Holiday proximity uncertainty
        # Simplified holiday detection (could be enhanced with actual holiday data)
        holiday_months = [1, 2, 11, 12]  # Typical holiday months
        is_holiday_period = df_date.dt.month.isin(holiday_months).astype(int)
        df["holiday_period_uncertainty"] = (
            is_holiday_period * 0.4
        )  # 40% uncertainty boost
        features_created.append("holiday_period_uncertainty")

        # Day-of-month uncertainty (end-of-month effects)
        day_of_month = df_date.dt.day
        end_of_month_uncertainty = (day_of_month >= 25).astype(int) * 0.2
        df["end_of_month_uncertainty"] = end_of_month_uncertainty
        features_created.append("end_of_month_uncertainty")

        self.created_features.extend(features_created)
        self._log(f"Created {len(features_created)} temporal uncertainty features")
        return df

    def validate(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Validate created uncertainty-aware features.

        Args:
            df: Dataframe with created features

        Returns:
            Dictionary with validation results
        """
        self._log("Validating WS4 uncertainty-aware features...")

        validation_results = {}

        # Check feature creation
        created_count = len([f for f in self.created_features if f in df.columns])
        validation_results["features_created"] = created_count
        validation_results["expected_features"] = len(self.created_features)

        # Check missing values
        missing_check = FeatureValidator.check_missing_values(
            df, self.created_features, threshold=0.1
        )
        validation_results["missing_values_check"] = missing_check

        # Check variance
        variance_check = FeatureValidator.check_variance(df, self.created_features)
        validation_results["variance_check"] = variance_check

        # Check for infinite values
        infinite_count = df[self.created_features].isin([np.inf, -np.inf]).sum().sum()
        validation_results["infinite_values"] = int(infinite_count)

        # Overall validation status
        all_checks_pass = (
            missing_check["status"] == "pass"
            and variance_check["status"] == "pass"
            and infinite_count == 0
            and created_count == len(self.created_features)
        )

        validation_results["overall_status"] = "pass" if all_checks_pass else "fail"

        self.validation_results = validation_results
        return validation_results

    def _handle_missing_values(self, df: pd.DataFrame) -> pd.DataFrame:
        """Handle missing values in uncertainty features."""
        self._log("Handling missing values in uncertainty features...")

        for feature in self.created_features:
            if feature in df.columns:
                # Fill NaN with median for uncertainty features
                if df[feature].isna().any():
                    median_val = df[feature].median()
                    if pd.isna(median_val):
                        median_val = 0.0  # Ultimate fallback
                    df[feature] = df[feature].fillna(median_val)

        return df
