"""
Geographic Analytics Module

Clusters cities/stores by demand patterns using lat/long coordinates.
"""

import logging
from math import atan2, cos, radians, sin, sqrt
from typing import Dict, Optional

import pandas as pd
from sklearn.cluster import KMeans


class GeoClusterer:
    """Geographic clustering for regional demand analysis."""

    def __init__(self, n_clusters: int = 8, logger: Optional[logging.Logger] = None):
        """
        Initialize Geographic Clusterer.

        Args:
            n_clusters: Number of geographic clusters
            logger: Optional logger
        """
        self.n_clusters = n_clusters
        self.logger = logger or logging.getLogger(__name__)
        self.kmeans = None
        self.cluster_centers = None

    def cluster_locations(
        self,
        locations_df: pd.DataFrame,
        lat_col: str = "latitude",
        lon_col: str = "longitude",
        location_id_col: str = "city",
    ) -> pd.DataFrame:
        """
        Cluster locations using K-means.

        Args:
            locations_df: DataFrame with location coordinates
            lat_col: Latitude column name
            lon_col: Longitude column name
            location_id_col: Location identifier column

        Returns:
            DataFrame with cluster assignments
        """
        self.logger.info(
            f"Clustering {len(locations_df)} locations into {self.n_clusters} clusters..."
        )

        # Extract coordinates
        coords = locations_df[[lat_col, lon_col]].values

        # K-means clustering
        self.kmeans = KMeans(n_clusters=self.n_clusters, random_state=42, n_init=10)
        clusters = self.kmeans.fit_predict(coords)

        # Store cluster centers
        self.cluster_centers = self.kmeans.cluster_centers_

        # Add cluster assignments
        result = locations_df.copy()
        result["geo_cluster_id"] = clusters

        # Calculate distance to cluster center
        result["distance_to_center_km"] = result.apply(
            lambda row: self.haversine_distance(
                row[lat_col],
                row[lon_col],
                self.cluster_centers[row["geo_cluster_id"]][0],
                self.cluster_centers[row["geo_cluster_id"]][1],
            ),
            axis=1,
        )

        self.logger.info("[OK] Clustering complete")

        return result

    @staticmethod
    def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """
        Calculate distance between two points using Haversine formula.

        Args:
            lat1, lon1: First point coordinates
            lat2, lon2: Second point coordinates

        Returns:
            Distance in kilometers
        """
        R = 6371  # Earth radius in kilometers

        lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])

        dlat = lat2 - lat1
        dlon = lon2 - lon1

        a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
        c = 2 * atan2(sqrt(a), sqrt(1 - a))

        return R * c

    def analyze_regional_demand(
        self,
        sales_data: pd.DataFrame,
        cluster_col: str = "geo_cluster_id",
        demand_col: str = "units_sold",
    ) -> pd.DataFrame:
        """
        Analyze demand patterns by geographic cluster.

        Args:
            sales_data: Sales data with cluster assignments
            cluster_col: Cluster ID column
            demand_col: Demand column

        Returns:
            Regional demand analysis
        """
        self.logger.info("Analyzing regional demand patterns...")

        regional_stats = (
            sales_data.groupby(cluster_col)
            .agg(
                {
                    demand_col: ["sum", "mean", "std"],
                    "sku_id": "nunique",
                    "store_id": "nunique",
                }
            )
            .round(2)
        )

        regional_stats.columns = [
            "total_demand",
            "avg_demand",
            "std_demand",
            "unique_skus",
            "unique_stores",
        ]

        # Calculate regional demand index (vs global average)
        global_avg = sales_data[demand_col].mean()
        regional_stats["demand_index"] = (
            regional_stats["avg_demand"] / global_avg * 100
        ).round(1)

        # Classify regions (tighter thresholds for current data range)
        regional_stats["region_type"] = regional_stats["demand_index"].apply(
            lambda x: "High Demand"
            if x > 110
            else ("Low Demand" if x < 90 else "Medium Demand")
        )

        return regional_stats.reset_index()

    def get_cluster_characteristics(
        self, sales_data: pd.DataFrame, cluster_col: str = "geo_cluster_id"
    ) -> Dict:
        """
        Get detailed characteristics of each cluster.

        Returns:
            Dictionary with cluster profiles
        """
        characteristics = {}

        for cluster_id in sorted(sales_data[cluster_col].unique()):
            cluster_data = sales_data[sales_data[cluster_col] == cluster_id]

            characteristics[f"Cluster_{cluster_id}"] = {
                "location_count": cluster_data["city"].nunique()
                if "city" in cluster_data.columns
                else cluster_data["store_id"].nunique(),
                "total_revenue": float(cluster_data["gross_sales"].sum())
                if "gross_sales" in cluster_data.columns
                else 0,
                "avg_demand": float(cluster_data["units_sold"].mean()),
                "top_categories": cluster_data.groupby("category")["units_sold"]
                .sum()
                .nlargest(3)
                .to_dict()
                if "category" in cluster_data.columns
                else {},
                "center_coords": self.cluster_centers[cluster_id].tolist()
                if self.cluster_centers is not None
                else None,
            }

        return characteristics
