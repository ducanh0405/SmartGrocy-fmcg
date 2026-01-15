"""
WS7: Graph Analytics Features

Integrates graph-based features for enhanced predictive modeling.

WORKSTREAM 7: Graph Analytics Features
Expected output: 8-12 graph-based features

Features Created:
- Cross-sell opportunity scores
- Store similarity metrics
- Inventory transfer signals
- Product relationship strength
- Store clustering features
"""

import warnings
from datetime import datetime
from pathlib import Path
from typing import Any, Dict

import numpy as np
import pandas as pd

try:
    # Package import
    from .core.base import BaseWorkstream, FeatureValidator
except ImportError:
    # Fallback for direct execution / importlib loading
    from core.base import BaseWorkstream, FeatureValidator

warnings.filterwarnings("ignore")


class WS7GraphAnalytics(BaseWorkstream):
    """
    WS7: Graph Analytics Feature Engineering Workstream.

    Integrates graph-based insights to enhance predictive modeling
    with cross-sell opportunities, store similarity, and inventory transfer signals.

    Features Created:
    - Cross-sell strength scores for product pairs
    - Store similarity metrics and cluster memberships
    - Inventory transfer opportunity indicators
    - Product relationship network features

    Time Complexity: O(N) - Efficient dataframe merges and aggregations
    Space Complexity: O(N) - Additional feature columns
    """

    def __init__(self, neo4j_data_path: str = "data/4_analytics/neo4j_core"):
        super().__init__(
            name="WS7_GraphAnalytics",
            priority=7,
            description="Graph analytics features for enhanced predictions",
        )
        self.neo4j_data_path = Path(neo4j_data_path)
        self.graph_features_data = {}
        self._load_graph_data()

    def _load_graph_data(self) -> None:
        """Load Neo4j graph analytics data."""
        try:
            # Load cross-sell recommendations
            cross_sell_path = self.neo4j_data_path / "cross_sell_recommendations.csv"
            if cross_sell_path.exists():
                self.graph_features_data["cross_sell"] = pd.read_csv(cross_sell_path)
                self._log(
                    f"Loaded cross-sell data: {len(self.graph_features_data['cross_sell'])} relationships"
                )
            else:
                self._log("WARNING: Cross-sell data not found", "WARNING")

            # Load store similarity
            store_sim_path = self.neo4j_data_path / "store_similarity_clusters.csv"
            if store_sim_path.exists():
                self.graph_features_data["store_similarity"] = pd.read_csv(
                    store_sim_path
                )
                self._log(
                    f"Loaded store similarity data: {len(self.graph_features_data['store_similarity'])} pairs"
                )
            else:
                self._log("WARNING: Store similarity data not found", "WARNING")

            # Load inventory transfer opportunities
            transfer_path = (
                self.neo4j_data_path / "inventory_transfer_opportunities.csv"
            )
            if transfer_path.exists():
                self.graph_features_data["inventory_transfer"] = pd.read_csv(
                    transfer_path
                )
                self._log(
                    f"Loaded inventory transfer data: {len(self.graph_features_data['inventory_transfer'])} opportunities"
                )
            else:
                self._log("WARNING: Inventory transfer data not found", "WARNING")

        except Exception as e:
            self._log(f"Error loading graph data: {e}", "ERROR")
            self.graph_features_data = {}

    def execute(self, df: pd.DataFrame) -> pd.DataFrame:
        """Execute graph features integration pipeline.

        Args:
            df: Input dataframe with store_id and sku_id columns

        Returns:
            DataFrame with graph features added
        """
        self.start_time = datetime.now()

        try:
            self._log("Starting WS7 graph feature integration...")
            self._log(f"Input shape: {df.shape[0]:,} rows × {df.shape[1]} columns")

            # Validate input
            self._validate_input(df)

            # Create cross-sell features
            if "cross_sell" in self.graph_features_data:
                df = self._create_cross_sell_features(df)

            # Create store similarity features
            if "store_similarity" in self.graph_features_data:
                df = self._create_store_similarity_features(df)

            # Create inventory transfer features
            if "inventory_transfer" in self.graph_features_data:
                df = self._create_inventory_transfer_features(df)

            # Handle missing values
            self._handle_missing_values(df)

            # Calculate execution time
            self.execution_time = (datetime.now() - self.start_time).total_seconds()

            self._log(f"Created {len(self.created_features)} graph features")
            self._log(f"Final shape: {df.shape[0]:,} rows × {df.shape[1]} columns")
            self._log(f"Execution time: {self.execution_time:.2f} seconds")

            return df

        except Exception as e:
            self._log(f"Error in WS7 execution: {e}", "ERROR")
            raise

    def _validate_input(self, df: pd.DataFrame) -> None:
        """Validate input dataframe has required columns."""
        required_cols = ["store_id", "sku_id"]
        missing_cols = [col for col in required_cols if col not in df.columns]
        if missing_cols:
            raise ValueError(f"Missing required columns: {missing_cols}")

    def _create_cross_sell_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create cross-sell opportunity features."""
        self._log("Creating cross-sell features...")

        cross_sell_df = self.graph_features_data["cross_sell"].copy()

        # Normalize sku_id data types to string for consistent merging
        df["sku_id"] = df["sku_id"].astype(str)
        cross_sell_df["product1_sku"] = cross_sell_df["product1_sku"].astype(str)

        # Aggregate cross-sell strength by product
        product_cross_sell = (
            cross_sell_df.groupby("product1_sku")
            .agg(
                {"cross_sell_strength": ["mean", "max", "count"], "stores_both": "mean"}
            )
            .reset_index()
        )
        product_cross_sell.columns = [
            "sku_id",
            "cross_sell_mean_strength",
            "cross_sell_max_strength",
            "cross_sell_relationships",
            "cross_sell_avg_stores",
        ]

        # Merge with main dataframe
        df = df.merge(product_cross_sell, on="sku_id", how="left")

        # Fill missing values with 0 (no cross-sell relationships)
        cross_sell_cols = [
            "cross_sell_mean_strength",
            "cross_sell_max_strength",
            "cross_sell_relationships",
            "cross_sell_avg_stores",
        ]
        df[cross_sell_cols] = df[cross_sell_cols].fillna(0)

        self.created_features.extend(cross_sell_cols)
        self._log(f"Created {len(cross_sell_cols)} cross-sell features")

        return df

    def _create_store_similarity_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create store similarity and clustering features."""
        self._log("Creating store similarity features...")

        store_sim_df = self.graph_features_data["store_similarity"].copy()

        # Normalize store_id data types to string for consistent merging
        df["store_id"] = df["store_id"].astype(str)
        store_sim_df["store1_id"] = store_sim_df["store1_id"].astype(str)

        # Aggregate similarity metrics by store
        store_similarity_agg = (
            store_sim_df.groupby("store1_id")
            .agg(
                {
                    "similarity": ["mean", "max", "std", "count"],
                    "common_products": "mean",
                }
            )
            .reset_index()
        )
        store_similarity_agg.columns = [
            "store_id",
            "store_similarity_mean",
            "store_similarity_max",
            "store_similarity_std",
            "store_similarity_count",
            "store_avg_common_products",
        ]

        # Merge with main dataframe
        df = df.merge(store_similarity_agg, on="store_id", how="left")

        # Create store clustering features based on similarity thresholds
        df["store_high_similarity"] = (df["store_similarity_mean"] > 0.7).astype(
            np.int8
        )
        df["store_similarity_diversity"] = (df["store_similarity_std"] > 0.1).astype(
            np.int8
        )

        # Fill missing values
        similarity_cols = [
            "store_similarity_mean",
            "store_similarity_max",
            "store_similarity_std",
            "store_similarity_count",
            "store_avg_common_products",
            "store_high_similarity",
            "store_similarity_diversity",
        ]
        df[similarity_cols] = df[similarity_cols].fillna(0)

        self.created_features.extend(similarity_cols)
        self._log(f"Created {len(similarity_cols)} store similarity features")

        return df

    def _create_inventory_transfer_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create inventory transfer opportunity features."""
        self._log("Creating inventory transfer features...")

        transfer_df = self.graph_features_data["inventory_transfer"]

        # Features for stores with high demand (potential receivers)
        high_demand_stores = (
            transfer_df.groupby("high_demand_store")
            .agg({"sales_gap": "mean", "demand_ratio": "mean", "s1_sales": "mean"})
            .reset_index()
        )
        high_demand_stores.columns = [
            "store_id",
            "transfer_sales_gap",
            "transfer_demand_ratio",
            "transfer_high_sales",
        ]

        # Features for stores with low demand (potential senders)
        low_demand_stores = (
            transfer_df.groupby("low_demand_store")
            .agg(
                {
                    "sales_gap": "mean",
                    "demand_ratio": lambda x: 1 / x.mean(),  # Inverse ratio
                    "s2_sales": "mean",
                }
            )
            .reset_index()
        )
        low_demand_stores.columns = [
            "store_id",
            "transfer_supply_gap",
            "transfer_supply_ratio",
            "transfer_low_sales",
        ]

        # Merge both perspectives
        df = df.merge(high_demand_stores, on="store_id", how="left")
        df = df.merge(low_demand_stores, on="store_id", how="left")

        # Create transfer opportunity indicators
        df["transfer_opportunity_score"] = df["transfer_sales_gap"].fillna(0) * df[
            "transfer_demand_ratio"
        ].fillna(1)

        df["transfer_risk_indicator"] = (
            (df["transfer_supply_gap"] < 0) & (df["transfer_supply_ratio"] > 2)
        ).astype(np.int8)

        # Product-level transfer features
        product_transfer = (
            transfer_df.groupby("product_sku")
            .agg({"demand_ratio": "mean", "sales_gap": "mean"})
            .reset_index()
        )
        product_transfer.columns = [
            "sku_id",
            "product_transfer_ratio",
            "product_transfer_gap",
        ]

        df = df.merge(product_transfer, on="sku_id", how="left")

        # Fill missing values
        transfer_cols = [
            "transfer_sales_gap",
            "transfer_demand_ratio",
            "transfer_high_sales",
            "transfer_supply_gap",
            "transfer_supply_ratio",
            "transfer_low_sales",
            "transfer_opportunity_score",
            "transfer_risk_indicator",
            "product_transfer_ratio",
            "product_transfer_gap",
        ]

        df[transfer_cols] = df[transfer_cols].fillna(0)

        self.created_features.extend(transfer_cols)
        self._log(f"Created {len(transfer_cols)} inventory transfer features")

        return df

    def _handle_missing_values(self, df: pd.DataFrame) -> None:
        """Handle missing values in graph features."""
        graph_features = [col for col in self.created_features if col in df.columns]

        if graph_features:
            # For graph features, missing values indicate no relationships, so fill with 0
            df[graph_features] = df[graph_features].fillna(0)
            self._log(
                f"Handled missing values for {len(graph_features)} graph features"
            )

    def validate(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Validate created graph features comprehensively.

        Args:
            df: DataFrame with created features

        Returns:
            Validation results dictionary
        """
        self._log("Validating WS7 graph features...")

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

        # Missing values check
        missing_check = FeatureValidator.check_missing_values(
            df, self.created_features, threshold=0.1
        )
        validation_results["checks"]["missing_values"] = missing_check

        # Variance check (graph features might have low variance)
        variance_check = FeatureValidator.check_variance(
            df, self.created_features, min_variance=0.0001
        )
        validation_results["checks"]["variance"] = variance_check

        # Data type validation
        expected_types = {}
        for feature in self.created_features:
            if any(
                keyword in feature for keyword in ["is_", "high_", "diversity", "risk"]
            ):
                expected_types[feature] = "int8"
            else:
                expected_types[feature] = "float64"

        dtype_check = FeatureValidator.check_data_types(
            df, self.created_features, expected_types
        )
        validation_results["checks"]["data_types"] = dtype_check

        # Graph feature range validation
        graph_features = [
            f for f in self.created_features if "similarity" in f or "cross_sell" in f
        ]
        if graph_features:
            for feature in graph_features:
                if feature in df.columns:
                    min_val, max_val = (
                        float(df[feature].min()),
                        float(df[feature].max()),
                    )
                    validation_results[f"{feature}_range_check"] = {
                        "min": min_val,
                        "max": max_val,
                        "valid_range": 0 <= min_val <= max_val <= 1,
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
WS7Neo4jGraphFeatures = WS7GraphAnalytics
