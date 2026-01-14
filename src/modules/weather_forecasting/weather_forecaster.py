"""
Weather-Enhanced Forecasting Module

Integrates weather data (temperature, rainfall) into demand forecasting.
"""

import logging
from typing import Dict, List, Optional

import numpy as np
import pandas as pd


class WeatherForecaster:
    """Weather-enhanced demand forecasting."""

    def __init__(self, logger: Optional[logging.Logger] = None):
        """Initialize Weather Forecaster."""
        self.logger = logger or logging.getLogger(__name__)
        self.weather_impact_models = {}

    def analyze_weather_impact(
        self,
        sales_data: pd.DataFrame,
        demand_col: str = "units_sold",
        temp_col: str = "temperature",
        rain_col: str = "rain_mm",
        category_col: str = "category",
    ) -> Dict:
        """
        Analyze impact of weather on demand by category.

        Args:
            sales_data: Sales data with weather information
            demand_col: Demand column
            temp_col: Temperature column
            rain_col: Rainfall column
            category_col: Product category column

        Returns:
            Weather impact analysis
        """
        self.logger.info("Analyzing weather impact on demand...")

        impact_analysis = {}

        # Overall correlation
        overall_corr = {
            "temperature": sales_data[[temp_col, demand_col]].corr().iloc[0, 1],
            "rainfall": sales_data[[rain_col, demand_col]].corr().iloc[0, 1],
        }

        impact_analysis["overall_correlation"] = overall_corr

        # Category-specific analysis
        category_impact = {}

        for category in sales_data[category_col].unique():
            cat_data = sales_data[sales_data[category_col] == category]

            # Temperature bins
            temp_bins = pd.cut(
                cat_data[temp_col],
                bins=5,
                labels=["Very Cold", "Cold", "Moderate", "Warm", "Hot"],
            )
            temp_demand = cat_data.groupby(temp_bins)[demand_col].mean()

            # Rain impact
            rain_bins = pd.cut(
                cat_data[rain_col],
                bins=[0, 1, 5, 10, 100],
                labels=["No Rain", "Light", "Moderate", "Heavy"],
            )
            rain_demand = cat_data.groupby(rain_bins)[demand_col].mean()

            category_impact[category] = {
                "temp_correlation": cat_data[[temp_col, demand_col]].corr().iloc[0, 1],
                "rain_correlation": cat_data[[rain_col, demand_col]].corr().iloc[0, 1],
                "temp_sensitivity": self._classify_sensitivity(
                    cat_data[[temp_col, demand_col]].corr().iloc[0, 1]
                ),
                "rain_sensitivity": self._classify_sensitivity(
                    cat_data[[rain_col, demand_col]].corr().iloc[0, 1]
                ),
                "optimal_temp_range": self._find_optimal_range(temp_demand),
                "rain_impact": rain_demand.to_dict(),
            }

        impact_analysis["by_category"] = category_impact

        self.logger.info(
            f"[OK] Weather impact analyzed for {len(category_impact)} categories"
        )

        return impact_analysis

    def _classify_sensitivity(self, correlation: float) -> str:
        """Classify weather sensitivity based on correlation."""
        abs_corr = abs(correlation)

        if abs_corr > 0.3:
            return "High"
        elif abs_corr > 0.15:
            return "Medium"
        elif abs_corr > 0.05:  # Lowered from 0.1
            return "Low"
        else:
            return "None"

    def _find_optimal_range(self, temp_demand: pd.Series) -> str:
        """Find optimal temperature range for demand."""
        if len(temp_demand) == 0:
            return "Unknown"

        max_demand_temp = temp_demand.idxmax()
        return str(max_demand_temp)

    def create_weather_features(
        self, df: pd.DataFrame, temp_col: str = "temperature", rain_col: str = "rain_mm"
    ) -> pd.DataFrame:
        """
        Create weather-based features for forecasting.

        Args:
            df: Input DataFrame
            temp_col: Temperature column
            rain_col: Rainfall column

        Returns:
            DataFrame with weather features
        """
        self.logger.info("Creating weather features...")

        df = df.copy()

        # Temperature features
        df["temp_category"] = pd.cut(
            df[temp_col],
            bins=[-np.inf, 10, 20, 30, np.inf],
            labels=["Cold", "Cool", "Warm", "Hot"],
        )

        df["is_extreme_temp"] = ((df[temp_col] < 10) | (df[temp_col] > 35)).astype(int)

        # Rolling temperature
        df["temp_7d_avg"] = df.groupby("sku_id")[temp_col].transform(
            lambda x: x.rolling(7, min_periods=1).mean()
        )

        # Rain features
        df["is_rainy"] = (df[rain_col] > 1).astype(int)
        df["rain_category"] = pd.cut(
            df[rain_col],
            bins=[0, 1, 5, 10, np.inf],
            labels=["No Rain", "Light", "Moderate", "Heavy"],
        )

        # Weather change indicators
        df["temp_change"] = df.groupby("sku_id")[temp_col].diff()
        df["rain_change"] = df.groupby("sku_id")[rain_col].diff()

        self.logger.info("[OK] Created weather features")

        return df

    def get_weather_recommendations(
        self, impact_analysis: Dict, forecast_weather: Optional[Dict] = None
    ) -> List[Dict]:
        """
        Generate recommendations based on weather impact.

        Args:
            impact_analysis: Weather impact analysis results
            forecast_weather: Forecasted weather (optional)

        Returns:
            List of recommendations
        """
        recommendations = []

        # High sensitivity categories
        for category, data in impact_analysis["by_category"].items():
            if data["temp_sensitivity"] == "High":
                recommendations.append(
                    {
                        "category": category,
                        "type": "TEMPERATURE_SENSITIVE",
                        "sensitivity": data["temp_correlation"],
                        "recommendation": f"Monitor temperature forecasts for {category} - high correlation ({data['temp_correlation']:.2f})",
                        "action": "Adjust inventory based on 7-day weather forecast",
                    }
                )

            if data["rain_sensitivity"] == "High":
                recommendations.append(
                    {
                        "category": category,
                        "type": "RAIN_SENSITIVE",
                        "sensitivity": data["rain_correlation"],
                        "recommendation": f"Rain significantly impacts {category} demand ({data['rain_correlation']:.2f})",
                        "action": "Stock up before rainy season, reduce during dry periods",
                    }
                )

        return recommendations
