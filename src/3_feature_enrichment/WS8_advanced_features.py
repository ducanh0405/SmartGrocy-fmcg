"""
WS8: Advanced Features Workstream

Combines external data integration and ensemble modeling for top-tier performance.

WORKSTREAM 8: Advanced Features
Expected output: 25-35 advanced features

Features Created:
- Weather features (temperature, precipitation, humidity)
- Holiday/event indicators and impacts
- Economic indicators and cycles
- External factor interactions
- Ensemble predictions from multiple models
- Multi-feature-set model combinations

Time Complexity: O(N log N) - Ensemble training + external data processing
Space Complexity: O(N) - Model storage + external features
"""

import warnings
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import joblib
import numpy as np
import pandas as pd
from pydantic import BaseModel, Field
from sklearn.ensemble import (
    GradientBoostingRegressor,
    RandomForestRegressor,
    StackingRegressor,
)
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

try:
    from .core.base import BaseWorkstream, FeatureValidator
except ImportError:
    # Fallback for direct execution (e.g., loaded via importlib in pipeline_orchestrator.py)
    from core.base import BaseWorkstream

# Import demand segmentation for Phase 1 optimization
try:
    from .demand_segmentation import add_demand_segmentation_features
except ImportError:
    try:
        from demand_segmentation import add_demand_segmentation_features
    except ImportError:
        add_demand_segmentation_features = None

warnings.filterwarnings("ignore")


class WS8Config(BaseModel):
    """Configuration schema for WS8 Advanced Features.

    Notes:
        - External datasets should be provided as Parquet to avoid CSV intermediates.
        - Ensemble training inside feature engineering is disabled by default to
          prevent leakage and heavy computation in the pipeline.

    Attributes:
        external_data_path: Directory containing external datasets
        weather_parquet: Parquet file name for weather data (must include 'date' column)
        holidays_parquet: Parquet file name for holidays data (must include 'date' column)
        economic_parquet: Parquet file name for economic indicators (must include 'date' column)
        vn_holidays_yaml: YAML file (optional) containing Vietnam holiday calendar mappings
        enable_ensemble_features: Whether to train ensemble models and create prediction features
        synthetic_external_deterministic: Whether synthetic external features are deterministic (recommended)
        tet_window_days: Window around Tết date for "season" features when calendar is available
    """

    external_data_path: str = Field(default="data/external")
    weather_parquet: str = Field(default="weather_data.parquet")
    holidays_parquet: str = Field(default="holidays_events.parquet")
    economic_parquet: str = Field(default="economic_indicators.parquet")
    vn_holidays_yaml: str = Field(default="configs/vn_holidays.yaml")
    enable_ensemble_features: bool = Field(default=False)
    synthetic_external_deterministic: bool = Field(default=True)
    tet_window_days: int = Field(default=30)


class _VNHolidayCalendar:
    """Vietnam holiday calendar helper (optional, file-driven).

    Supports loading a curated holiday calendar from YAML. If not present,
    falls back to a fixed-date set of Vietnam-relevant holidays (no lunar conversion).
    """

    def __init__(self, yaml_path: Path):
        self.yaml_path = yaml_path
        self._calendar_df: Optional[pd.DataFrame] = None

    def load(self) -> Optional[pd.DataFrame]:
        """Load holiday calendar from YAML into a DataFrame.

        Returns:
            DataFrame with columns: date, holiday_name, holiday_type (optional),
            or None if YAML not found / not readable.
        """
        if not self.yaml_path.exists():
            return None

        try:
            import yaml  # type: ignore
        except Exception:
            # PyYAML may not be installed; treat as optional.
            return None

        try:
            raw = yaml.safe_load(self.yaml_path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                return None

            rows: list[dict[str, Any]] = []
            # Expected format:
            # years:
            #   "2024":
            #     - { date: "2024-02-10", name: "Tet" }
            years = raw.get("years", {})
            if not isinstance(years, dict):
                return None

            for year_str, items in years.items():
                if not isinstance(items, list):
                    continue
                for item in items:
                    if not isinstance(item, dict):
                        continue
                    date_str = item.get("date")
                    name = item.get("name", "holiday")
                    htype = item.get("type", "vn")
                    if not date_str:
                        continue
                    rows.append(
                        {"date": date_str, "holiday_name": name, "holiday_type": htype}
                    )

            if not rows:
                return None

            df = pd.DataFrame(rows)
            df["date"] = pd.to_datetime(df["date"])
            df = df.dropna(subset=["date"]).sort_values("date").reset_index(drop=True)
            self._calendar_df = df
            return df
        except Exception:
            return None

    @staticmethod
    def fixed_date_holidays(dates: pd.Series) -> pd.DataFrame:
        """Create a fixed-date Vietnam-relevant holiday table for the year range in dates."""
        years = pd.Index(dates.dt.year.unique()).sort_values()
        rows: list[dict[str, Any]] = []
        fixed = [
            (1, 1, "NewYear", "global"),
            (4, 30, "ReunificationDay", "vn"),
            (5, 1, "LaborDay", "global"),
            (9, 2, "NationalDay", "vn"),
            (3, 8, "WomensDay", "global"),
            (12, 25, "Christmas", "global"),
            (10, 20, "VietnameseWomensDay", "vn"),
        ]
        for y in years.tolist():
            for m, d, name, htype in fixed:
                rows.append(
                    {
                        "date": pd.Timestamp(int(y), m, d),
                        "holiday_name": name,
                        "holiday_type": htype,
                    }
                )
        return pd.DataFrame(rows).sort_values("date").reset_index(drop=True)


class WS8AdvancedFeatures(BaseWorkstream):
    """
    WS8: Advanced Features Workstream.

    Combines external data integration and ensemble modeling for top-tier predictive performance.
    Includes weather patterns, holiday effects, economic indicators, and multi-model ensembles.

    Features Created:
    - Weather-based demand patterns (temperature, precipitation, humidity)
    - Holiday and event impacts with timing features
    - Economic cycles and consumer confidence indicators
    - External factor interactions (weather × sales, holiday × price)
    - Ensemble predictions from multiple model types and feature sets
    - Stacking ensemble for final predictions

    Time Complexity: O(N log N) - Ensemble training and external data processing
    Space Complexity: O(N) - Model storage and external feature columns
    """

    def __init__(
        self,
        config: Optional[WS8Config] = None,
        model_save_path: str = "models/ensemble",
    ):
        super().__init__(
            name="WS8_AdvancedFeatures",
            priority=8,
            description="Advanced features combining external data and ensemble modeling",
        )
        self.config = config or WS8Config()
        self.external_data_path = Path(self.config.external_data_path)
        self.model_save_path = Path(model_save_path)
        self.model_save_path.mkdir(parents=True, exist_ok=True)

        # External data
        self.external_datasets = {}
        self.vn_calendar = _VNHolidayCalendar(Path(self.config.vn_holidays_yaml))
        self._load_external_data()

        # Ensemble modeling
        self.ensemble_models = {}
        self.scalers = {}

        # Ensemble configuration
        self.ensemble_config = {
            "temporal_features": ["lag", "ewm", "rolling", "cyclical"],
            "promotional_features": ["discount", "promo", "price_"],
            "graph_features": ["cross_sell", "similarity", "transfer"],
            "external_features": ["weather", "holiday", "temperature", "rain"],
            "base_models": ["rf", "gbm", "linear"],
            "meta_model": "linear",
        }

    def _load_external_data(self) -> None:
        """Load available external datasets."""
        try:
            # Prefer Parquet to avoid CSV intermediates. CSV remains as a legacy fallback.
            weather_parquet = self.external_data_path / self.config.weather_parquet
            weather_csv = self.external_data_path / "weather_data.csv"
            if weather_parquet.exists():
                self.external_datasets["weather"] = pd.read_parquet(weather_parquet)
                self._log(
                    f"Loaded weather data (parquet): {len(self.external_datasets['weather'])} records"
                )
            elif weather_csv.exists():
                self.external_datasets["weather"] = pd.read_csv(weather_csv)
                self._log(
                    f"Loaded weather data (csv fallback): {len(self.external_datasets['weather'])} records"
                )
            else:
                self._log(
                    "Weather data not found - will create synthetic weather features",
                    "WARNING",
                )

            holidays_parquet = self.external_data_path / self.config.holidays_parquet
            holidays_csv = self.external_data_path / "holidays_events.csv"
            if holidays_parquet.exists():
                self.external_datasets["holidays"] = pd.read_parquet(holidays_parquet)
                self._log(
                    f"Loaded holidays data (parquet): {len(self.external_datasets['holidays'])} records"
                )
            elif holidays_csv.exists():
                self.external_datasets["holidays"] = pd.read_csv(holidays_csv)
                self._log(
                    f"Loaded holidays data (csv fallback): {len(self.external_datasets['holidays'])} records"
                )
            else:
                self._log(
                    "Holidays data not found - will use Vietnam + basic holiday features",
                    "WARNING",
                )

            economic_parquet = self.external_data_path / self.config.economic_parquet
            economic_csv = self.external_data_path / "economic_indicators.csv"
            if economic_parquet.exists():
                self.external_datasets["economic"] = pd.read_parquet(economic_parquet)
                self._log(
                    f"Loaded economic data (parquet): {len(self.external_datasets['economic'])} records"
                )
            elif economic_csv.exists():
                self.external_datasets["economic"] = pd.read_csv(economic_csv)
                self._log(
                    f"Loaded economic data (csv fallback): {len(self.external_datasets['economic'])} records"
                )
            else:
                self._log(
                    "Economic data not found - will create synthetic economic features",
                    "WARNING",
                )

        except Exception as e:
            self._log(f"Error loading external data: {e}", "ERROR")
            self.external_datasets = {}

    def execute(self, df: pd.DataFrame) -> pd.DataFrame:
        """Execute advanced features pipeline combining external data and ensemble modeling.

        Args:
            df: Input dataframe with required columns

        Returns:
            DataFrame with advanced features added
        """
        self.start_time = datetime.now()

        try:
            self._log("Starting WS8 advanced features integration...")
            self._log(f"Input shape: {df.shape[0]:,} rows × {df.shape[1]} columns")

            # Validate input
            self._validate_input(df)

            # Create external data features
            df = self._create_weather_features(df)
            df = self._create_holiday_features(df)
            df = self._create_economic_features(df)
            df = self._create_external_interactions(df)

            # Create ensemble modeling features (optional)
            if self.config.enable_ensemble_features:
                df = self._create_ensemble_features(df)

            # Create demand segmentation features (Phase 1 optimization)
            if add_demand_segmentation_features is not None:
                try:
                    # Map units_sold to quantity_sold for segmentation
                    if "quantity_sold" not in df.columns and "units_sold" in df.columns:
                        df["quantity_sold"] = df["units_sold"]
                    df = add_demand_segmentation_features(df)
                    self._log("Added demand segmentation features")
                except Exception as e:
                    self._log(
                        f"Demand segmentation failed (non-critical): {e}", "WARNING"
                    )

            # Handle missing values
            self._handle_missing_values(df)

            # Calculate execution time
            self.execution_time = (datetime.now() - self.start_time).total_seconds()

            self._log(f"Created {len(self.created_features)} advanced features")
            self._log(f"Final shape: {df.shape[0]:,} rows × {df.shape[1]} columns")
            self._log(f"Execution time: {self.execution_time:.2f} seconds")

            return df

        except Exception as e:
            self._log(f"Error in WS8 execution: {e}", "ERROR")
            raise

    def _validate_input(self, df: pd.DataFrame) -> None:
        """Validate input dataframe."""
        if "date" not in df.columns:
            raise ValueError("Date column required for advanced features")
        if "units_sold" not in df.columns:
            raise ValueError("units_sold column required for ensemble modeling")

    def _create_weather_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create weather-based features."""
        self._log("Creating weather-based features...")

        if "weather" in self.external_datasets:
            # Real weather data integration
            weather_df = self.external_datasets["weather"].copy()
            weather_df["date"] = pd.to_datetime(weather_df["date"])
            df["date"] = pd.to_datetime(df["date"])

            weather_cols = [col for col in weather_df.columns if col != "date"]
            df = df.merge(weather_df, on="date", how="left")
            self.created_features.extend(weather_cols)
        else:
            # Synthetic weather features
            day_of_year = df["date"].dt.dayofyear
            # Deterministic seasonal patterns by default (avoid randomness)
            df["temperature"] = 20 + 10 * np.sin(2 * np.pi * (day_of_year - 80) / 365)
            df["temperature_rolling_3d"] = df.groupby(["store_id", "sku_id"])[
                "temperature"
            ].transform(lambda x: x.rolling(3, min_periods=1).mean())
            df["temperature_change"] = (
                df.groupby(["store_id", "sku_id"])["temperature"].diff().fillna(0)
            )

            df["precipitation_mm"] = np.maximum(
                0, 5 + 8 * np.sin(2 * np.pi * (day_of_year - 180) / 365)
            )
            df["precipitation_mm"] = df["precipitation_mm"].fillna(0.0)
            df["is_rainy_day"] = (df["precipitation_mm"] > 5).astype(np.int8)
            # Use nullable-safe bins: labels=False gives 0..n-1; fill NA with 0 then int8
            df["rain_intensity"] = (
                pd.cut(
                    df["precipitation_mm"],
                    bins=[0, 1, 5, 10, 50],
                    labels=False,
                    include_lowest=True,
                )
                .fillna(0)
                .astype(np.int8)
            )

            base_humidity = 60 + 20 * np.sin(2 * np.pi * day_of_year / 365)
            df["humidity_pct"] = np.clip(
                base_humidity + df["precipitation_mm"] * 2, 0, 100
            )

            df["weather_discomfort_index"] = (
                df["temperature"]
                * (df["humidity_pct"] / 100)
                * (1 + df["is_rainy_day"])
            )
            df["weather_sales_modifier"] = (
                -0.1 * df["is_rainy_day"]
                + 0.05 * (df["temperature"] > 25).astype(int)
                + -0.03 * (df["temperature"] < 10).astype(int)
            )

            weather_features = [
                "temperature",
                "temperature_rolling_3d",
                "temperature_change",
                "precipitation_mm",
                "is_rainy_day",
                "rain_intensity",
                "humidity_pct",
                "weather_discomfort_index",
                "weather_sales_modifier",
            ]
            self.created_features.extend(weather_features)

        self._log(
            f"Created weather features: {len([f for f in self.created_features if 'weather' in f or 'temp' in f or 'rain' in f or 'humid' in f])}"
        )
        return df

    def _create_holiday_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create holiday and event-based features."""
        self._log("Creating holiday and event features...")

        if "holidays" in self.external_datasets:
            # Real holiday data integration
            holidays_df = self.external_datasets["holidays"].copy()
            holidays_df["date"] = pd.to_datetime(holidays_df["date"])
            df["date"] = pd.to_datetime(df["date"])

            holiday_cols = [col for col in holidays_df.columns if col != "date"]
            df = df.merge(holidays_df, on="date", how="left")
            self.created_features.extend(holiday_cols)
        else:
            # Vietnam-aware holiday features:
            # 1) Load curated lunar/floating holidays from YAML when available
            df["date"] = pd.to_datetime(df["date"])
            vn_calendar_df = self.vn_calendar.load()
            if vn_calendar_df is None:
                vn_calendar_df = _VNHolidayCalendar.fixed_date_holidays(df["date"])

            vn_calendar_df = vn_calendar_df.copy()
            vn_calendar_df["date"] = pd.to_datetime(vn_calendar_df["date"])
            vn_calendar_df = vn_calendar_df.dropna(subset=["date"]).sort_values("date")

            holiday_dates = (
                vn_calendar_df["date"].drop_duplicates().sort_values().to_numpy()
            )
            date_values = df["date"].to_numpy()

            # Core flags
            df["is_vn_holiday"] = np.isin(date_values, holiday_dates).astype(np.int8)
            df["is_holiday_weekend"] = (
                (df["is_vn_holiday"] == 1) | (df["date"].dt.dayofweek >= 5)
            ).astype(np.int8)

            # Days to next / since last holiday (vectorized via searchsorted)
            idx_next = np.searchsorted(holiday_dates, date_values, side="left")
            next_dates = np.where(
                idx_next < len(holiday_dates),
                holiday_dates[idx_next],
                np.datetime64("NaT"),
            )
            prev_idx = np.clip(idx_next - 1, 0, len(holiday_dates) - 1)
            prev_dates = holiday_dates[prev_idx]

            days_to = (
                (next_dates - date_values).astype("timedelta64[D]").astype(np.int32)
            )
            days_since = (
                (date_values - prev_dates).astype("timedelta64[D]").astype(np.int32)
            )

            # Clamp to a reasonable window for modeling stability
            df["days_to_holiday"] = np.clip(days_to, 0, 60)
            df["days_since_holiday"] = np.clip(days_since, 0, 60)

            # Tết season features if Tet is present in calendar
            tet_mask = (
                vn_calendar_df["holiday_name"]
                .astype(str)
                .str.lower()
                .str.contains("tet")
            )
            tet_dates = (
                vn_calendar_df.loc[tet_mask, "date"]
                .drop_duplicates()
                .sort_values()
                .to_numpy()
            )
            if len(tet_dates) > 0:
                idx_tet = np.searchsorted(tet_dates, date_values, side="left")
                next_tet = np.where(
                    idx_tet < len(tet_dates), tet_dates[idx_tet], np.datetime64("NaT")
                )
                prev_tet = tet_dates[np.clip(idx_tet - 1, 0, len(tet_dates) - 1)]
                df["days_to_tet"] = np.clip(
                    (next_tet - date_values).astype("timedelta64[D]").astype(np.int32),
                    0,
                    365,
                )
                df["days_since_tet"] = np.clip(
                    (date_values - prev_tet).astype("timedelta64[D]").astype(np.int32),
                    0,
                    365,
                )
                df["is_tet_window"] = (
                    (df["days_to_tet"] <= self.config.tet_window_days)
                    | (df["days_since_tet"] <= 7)
                ).astype(np.int8)
            else:
                df["days_to_tet"] = 365
                df["days_since_tet"] = 365
                df["is_tet_window"] = 0

            # Impact level: prioritize holiday day, then near-holiday window, then weekend
            df["holiday_impact_level"] = (
                3 * (df["is_vn_holiday"] == 1).astype(np.int8)
                + 2
                * ((df["days_to_holiday"] <= 3) & (df["days_to_holiday"] > 0)).astype(
                    np.int8
                )
                + 1
                * (
                    (df["days_since_holiday"] <= 3) & (df["days_since_holiday"] > 0)
                ).astype(np.int8)
                + 1 * (df["is_tet_window"] == 1).astype(np.int8)
            )

            holiday_features = [
                "is_vn_holiday",
                "is_holiday_weekend",
                "days_to_holiday",
                "days_since_holiday",
                "holiday_impact_level",
                "days_to_tet",
                "days_since_tet",
                "is_tet_window",
            ]
            self.created_features.extend(holiday_features)

        self._log(
            f"Created holiday features: {len([f for f in self.created_features if 'holiday' in f])}"
        )
        return df

    def _create_economic_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create economic indicator features."""
        self._log("Creating economic indicator features...")

        if "economic" in self.external_datasets:
            # Real economic data integration
            economic_df = self.external_datasets["economic"].copy()
            economic_df["date"] = pd.to_datetime(economic_df["date"])
            df["date"] = pd.to_datetime(df["date"])

            economic_cols = [col for col in economic_df.columns if col != "date"]
            df = df.merge(economic_df, on="date", how="left")
            self.created_features.extend(economic_cols)

        else:
            # Synthetic economic indicators
            df["month"] = df["date"].dt.month
            df["year"] = df["date"].dt.year

            # Deterministic seasonal economic proxy
            df["economic_cycle_index"] = 100 + 5 * np.sin(2 * np.pi * df["month"] / 12)
            months_since_start = (df["year"] - df["year"].min()) * 12 + df["month"]
            df["inflation_proxy"] = 100 * (1 + months_since_start * 0.002)
            df["consumer_confidence"] = 75 + 10 * np.sin(
                2 * np.pi * (df["month"] - 6) / 12
            )

            economic_features = [
                "economic_cycle_index",
                "inflation_proxy",
                "consumer_confidence",
            ]
            self.created_features.extend(economic_features)

        self._log(
            f"Created economic features: {len([f for f in self.created_features if 'economic' in f or 'inflation' in f or 'consumer' in f])}"
        )
        return df

    def _create_external_interactions(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create interactions between external factors and sales."""
        self._log("Creating external factor interactions...")

        interaction_features = []

        # Weather × Product interactions
        if "temperature" in df.columns and "category" in df.columns:
            df["weather_category_interaction"] = (
                df["temperature"] * df["category"].astype("category").cat.codes
            )
            interaction_features.append("weather_category_interaction")

        # Holiday × Price interactions
        if "is_holiday" in df.columns and "list_price" in df.columns:
            df["holiday_price_premium"] = df["is_holiday"] * df["list_price"]
            interaction_features.append("holiday_price_premium")

        # Economic × Demand interactions
        if "economic_cycle_index" in df.columns and "units_sold" in df.columns:
            df["economic_demand_interaction"] = df["economic_cycle_index"] * np.log1p(
                df["units_sold"]
            )
            interaction_features.append("economic_demand_interaction")

        # Weather × Promotion interactions
        if "weather_discomfort_index" in df.columns and "discount_depth" in df.columns:
            df["weather_promo_effectiveness"] = (
                df["weather_discomfort_index"] * df["discount_depth"]
            )
            interaction_features.append("weather_promo_effectiveness")

        self.created_features.extend(interaction_features)
        self._log(f"Created external interactions: {len(interaction_features)}")

        return df

    def _create_ensemble_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create ensemble modeling features."""
        self._log("Creating ensemble modeling features...")

        # Create feature sets for ensemble
        feature_sets = self._create_feature_sets(df)

        # Train base models on different feature sets
        self._train_base_models(df, feature_sets)

        # Create stacking ensemble
        self._create_stacking_ensemble(df, feature_sets)

        # Generate ensemble predictions
        df = self._generate_ensemble_predictions(df)

        return df

    def _create_feature_sets(self, df: pd.DataFrame) -> Dict[str, List[str]]:
        """Create diverse feature sets for ensemble."""
        feature_sets = {}

        # Temporal feature set
        temporal_features = [
            col
            for col in df.columns
            if any(
                keyword in col for keyword in self.ensemble_config["temporal_features"]
            )
        ]
        feature_sets["temporal"] = temporal_features[:50]

        # Promotional feature set
        promo_features = [
            col
            for col in df.columns
            if any(
                keyword in col
                for keyword in self.ensemble_config["promotional_features"]
            )
        ]
        feature_sets["promotional"] = promo_features[:50]

        # Graph features (if available)
        graph_features = [
            col
            for col in df.columns
            if any(keyword in col for keyword in self.ensemble_config["graph_features"])
        ]
        if graph_features:
            feature_sets["graph"] = graph_features[:30]

        # External features
        external_features = [
            col
            for col in df.columns
            if any(
                keyword in col for keyword in self.ensemble_config["external_features"]
            )
        ]
        if external_features:
            feature_sets["external"] = external_features[:30]

        # Combined feature set
        all_features = []
        for feature_list in feature_sets.values():
            all_features.extend(feature_list)
        feature_sets["combined"] = list(set(all_features))[:80]

        return feature_sets

    def _train_base_models(
        self, df: pd.DataFrame, feature_sets: Dict[str, List[str]]
    ) -> None:
        """Train base models on different feature sets."""
        target = "units_sold"
        df_clean = df.dropna(subset=[target])

        for feature_set_name, features in feature_sets.items():
            if not features or f"{feature_set_name}_models" in self.ensemble_models:
                continue

            X = df_clean[features].fillna(0)
            y = df_clean[target]

            if len(X) < 100:  # Skip if insufficient data
                continue

            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=0.2, random_state=42
            )

            scaler = StandardScaler()
            X_train_scaled = scaler.fit_transform(X_train)
            X_test_scaled = scaler.transform(X_test)

            models = {}

            # Random Forest
            rf = RandomForestRegressor(
                n_estimators=30, max_depth=8, random_state=42, n_jobs=-1
            )
            rf.fit(X_train_scaled, y_train)
            models["rf"] = rf

            # Gradient Boosting
            gbm = GradientBoostingRegressor(
                n_estimators=30, max_depth=6, random_state=42
            )
            gbm.fit(X_train_scaled, y_train)
            models["gbm"] = gbm

            # Linear Regression
            lr = LinearRegression()
            lr.fit(X_train_scaled, y_train)
            models["linear"] = lr

            self.ensemble_models[f"{feature_set_name}_models"] = models
            self.scalers[feature_set_name] = scaler

    def _create_stacking_ensemble(
        self, df: pd.DataFrame, feature_sets: Dict[str, List[str]]
    ) -> None:
        """Create stacking ensemble using base model predictions."""
        target = "units_sold"
        df_clean = df.dropna(subset=[target])

        # Generate base model predictions for stacking
        stacking_features = []
        stacking_targets = df_clean[target]

        for feature_set_name, features in feature_sets.items():
            if not features or f"{feature_set_name}_models" not in self.ensemble_models:
                continue

            X = df_clean[features].fillna(0)
            scaler = self.scalers[feature_set_name]
            X_scaled = scaler.transform(X)

            models = self.ensemble_models[f"{feature_set_name}_models"]

            for model_name, model in models.items():
                pred_col = f"{feature_set_name}_{model_name}_pred"
                predictions = model.predict(X_scaled)
                df[pred_col] = model.predict(scaler.transform(df[features].fillna(0)))
                stacking_features.append(pred_col)
                self.created_features.append(pred_col)

        # Create stacking ensemble if we have predictions
        if stacking_features and len(df_clean) > 100:
            stacking_X = df[stacking_features].fillna(0)
            stacking_y = df[target]

            valid_mask = stacking_y.notna()
            stacking_X_clean = stacking_X[valid_mask]
            stacking_y_clean = stacking_y[valid_mask]

            X_train, X_test, y_train, y_test = train_test_split(
                stacking_X_clean, stacking_y_clean, test_size=0.2, random_state=42
            )

            base_estimators = [
                ("rf_meta", RandomForestRegressor(n_estimators=20, random_state=42)),
                (
                    "gbm_meta",
                    GradientBoostingRegressor(n_estimators=20, random_state=42),
                ),
            ]

            stacking_regressor = StackingRegressor(
                estimators=base_estimators, final_estimator=LinearRegression(), cv=3
            )

            stacking_regressor.fit(X_train, y_train)
            ensemble_pred = stacking_regressor.predict(stacking_X)

            df["ensemble_prediction"] = ensemble_pred
            self.created_features.append("ensemble_prediction")
            self.ensemble_models["stacking_ensemble"] = stacking_regressor

    def _generate_ensemble_predictions(self, df: pd.DataFrame) -> pd.DataFrame:
        """Generate ensemble predictions for all data."""
        prediction_cols = [col for col in self.created_features if "pred" in col]

        if prediction_cols:
            df["simple_ensemble_avg"] = df[prediction_cols].mean(axis=1)
            self.created_features.append("simple_ensemble_avg")

            # Weighted ensemble
            weights = {
                "temporal": 0.3,
                "promotional": 0.3,
                "graph": 0.2,
                "external": 0.2,
            }
            weighted_predictions = []

            for col in prediction_cols:
                feature_set = col.split("_")[0]
                weight = weights.get(feature_set, 0.25)
                weighted_predictions.append(df[col] * weight)

            if weighted_predictions:
                df["weighted_ensemble"] = sum(weighted_predictions) / sum(
                    weights.values()
                )
                self.created_features.append("weighted_ensemble")

        return df

    def _identify_holidays(self, dates: pd.Series) -> pd.Series:
        """Identify holidays from date series."""
        holiday_dates = [
            dates.dt.month.eq(1) & dates.dt.day.eq(1),  # New Year
            dates.dt.month.eq(2) & dates.dt.day.between(8, 15),  # Tet
            dates.dt.month.eq(3) & dates.dt.day.eq(8),  # Women's Day
            dates.dt.month.eq(5) & dates.dt.day.eq(1),  # Labor Day
            dates.dt.month.eq(9) & dates.dt.day.eq(2),  # National Day
            dates.dt.month.eq(12) & dates.dt.day.eq(25),  # Christmas
        ]

        is_holiday = pd.Series(False, index=dates.index)
        for holiday_condition in holiday_dates:
            is_holiday = is_holiday | holiday_condition

        return is_holiday.astype(int)

    def _calculate_days_to_holiday(self, dates: pd.Series) -> pd.Series:
        """Calculate days until next holiday."""
        days_to_holiday = pd.Series(30, index=dates.index)

        for holiday_month, holiday_day in [
            (1, 1),
            (2, 10),
            (3, 8),
            (5, 1),
            (9, 2),
            (12, 25),
        ]:
            holiday_date = pd.Timestamp(
                dates.dt.year.iloc[0], holiday_month, holiday_day
            )
            days_diff = (holiday_date - dates).dt.days
            future_mask = (days_diff > 0) & (days_diff <= 30)
            days_to_holiday = pd.concat([days_to_holiday, days_diff], axis=1).min(
                axis=1
            )

        return days_to_holiday

    def _calculate_days_since_holiday(self, dates: pd.Series) -> pd.Series:
        """Calculate days since last holiday."""
        days_since_holiday = pd.Series(30, index=dates.index)

        for holiday_month, holiday_day in [
            (1, 1),
            (2, 10),
            (3, 8),
            (5, 1),
            (9, 2),
            (12, 25),
        ]:
            holiday_date = pd.Timestamp(
                dates.dt.year.iloc[0], holiday_month, holiday_day
            )
            days_diff = (dates - holiday_date).dt.days
            past_mask = (days_diff >= 0) & (days_diff <= 30)
            days_since_holiday = pd.concat([days_since_holiday, days_diff], axis=1).min(
                axis=1
            )

        return days_since_holiday

    def _handle_missing_values(self, df: pd.DataFrame) -> None:
        """Handle missing values in advanced features."""
        advanced_features = [col for col in self.created_features if col in df.columns]

        if advanced_features:
            df[advanced_features] = df[advanced_features].fillna(0)
            self._log(
                f"Handled missing values for {len(advanced_features)} advanced features"
            )

    def save_models(self) -> None:
        """Save trained ensemble models."""
        try:
            for model_name, model in self.ensemble_models.items():
                model_path = self.model_save_path / f"{model_name}.pkl"
                joblib.dump(model, model_path)
                self._log(f"Saved model: {model_path}")

            for scaler_name, scaler in self.scalers.items():
                scaler_path = self.model_save_path / f"{scaler_name}_scaler.pkl"
                joblib.dump(scaler, scaler_path)
                self._log(f"Saved scaler: {scaler_path}")

        except Exception as e:
            self._log(f"Error saving models: {e}", "ERROR")

    def validate(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Validate created advanced features.

        Args:
            df: DataFrame with created features

        Returns:
            Validation results dictionary
        """
        self._log("Validating WS8 advanced features...")

        validation_results = {
            "workstream": self.name,
            "feature_count": len(self.created_features),
            "execution_time_seconds": self.execution_time,
            "checks": {},
        }

        # Check feature existence
        missing_features = [f for f in self.created_features if f not in df.columns]
        validation_results["checks"]["feature_existence"] = {
            "status": "pass" if not missing_features else "fail",
            "missing_features": missing_features,
        }

        # Check ensemble predictions
        prediction_features = [
            f for f in self.created_features if "pred" in f or "ensemble" in f
        ]
        if prediction_features:
            validation_results["checks"]["ensemble_predictions"] = {
                "status": "pass",
                "prediction_features": len(prediction_features),
            }

        # Overall status
        check_statuses = [
            check.get("status", "pass")
            for check in validation_results["checks"].values()
            if isinstance(check, dict)
        ]
        validation_results["overall_status"] = (
            "pass" if all(s == "pass" for s in check_statuses) else "warning"
        )

        self.validation_results = validation_results
        self._log(f"Validation completed: {validation_results['overall_status']}")

        return validation_results


# Alias for backward compatibility
WS8ExternalDataFeatures = WS8AdvancedFeatures
WS9EnsembleModeling = WS8AdvancedFeatures
