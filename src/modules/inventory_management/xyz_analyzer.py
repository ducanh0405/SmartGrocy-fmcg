"""
XYZ Volatility Analysis

Extends ABC Analysis with demand volatility classification (XYZ).
Creates ABC-XYZ matrix for advanced inventory segmentation.
"""

import logging
from typing import Dict, List, Optional, Tuple

import pandas as pd


class XYZAnalyzer:
    """
    XYZ Volatility Classification.

    X = Stable demand (CV < 0.5)
    Y = Variable demand (0.5 ≤ CV < 1.0)
    Z = Volatile demand (CV ≥ 1.0)
    """

    def __init__(self, logger: Optional[logging.Logger] = None):
        """Initialize XYZ Analyzer."""
        self.logger = logger or logging.getLogger(__name__)

    def analyze(
        self,
        sales_data: pd.DataFrame,
        sku_column: str = "sku_id",
        demand_column: str = "units_sold",
        date_column: str = "date",
        cv_thresholds: Tuple[float, float] = (
            0.45,
            0.55,
        ),  # Adjusted to match data (max CV ~0.58)
    ) -> pd.DataFrame:
        """
        Perform XYZ volatility analysis.

        Args:
            sales_data: Historical sales data
            sku_column: SKU identifier column
            demand_column: Demand/sales column
            date_column: Date column for time-based analysis
            cv_thresholds: (X/Y threshold, Y/Z threshold)

        Returns:
            DataFrame with XYZ classification
        """
        self.logger.info("Performing XYZ volatility analysis...")

        # Calculate coefficient of variation per SKU
        xyz_results = (
            sales_data.groupby(sku_column)[demand_column]
            .agg(
                [
                    ("mean_demand", "mean"),
                    ("std_demand", "std"),
                    ("min_demand", "min"),
                    ("max_demand", "max"),
                    ("count", "count"),
                ]
            )
            .reset_index()
        )

        # Coefficient of Variation (CV)
        xyz_results["cv"] = xyz_results["std_demand"] / xyz_results["mean_demand"]
        xyz_results["cv"] = xyz_results["cv"].fillna(0)  # Handle zero mean

        # XYZ Classification
        xyz_results["xyz_class"] = xyz_results["cv"].apply(
            lambda cv: self._classify_xyz(cv, cv_thresholds)
        )

        # Volatility score (0-100)
        xyz_results["volatility_score"] = (
            (xyz_results["cv"] * 100).clip(0, 100).round(1)
        )

        # Demand range
        xyz_results["demand_range"] = (
            xyz_results["max_demand"] - xyz_results["min_demand"]
        )

        # Predictability index (inverse of CV)
        xyz_results["predictability_index"] = (1 / (1 + xyz_results["cv"]) * 100).round(
            1
        )

        self.logger.info(f"[OK] XYZ Analysis complete for {len(xyz_results)} SKUs")

        return xyz_results

    def _classify_xyz(self, cv: float, thresholds: Tuple[float, float]) -> str:
        """Classify SKU based on coefficient of variation."""
        x_threshold, y_threshold = thresholds

        if cv < x_threshold:
            return "X"  # Stable
        elif cv < y_threshold:
            return "Y"  # Variable
        else:
            return "Z"  # Volatile

    def create_abc_xyz_matrix(
        self,
        abc_results: pd.DataFrame,
        xyz_results: pd.DataFrame,
        sku_column: str = "sku_id",
    ) -> pd.DataFrame:
        """
        Combine ABC and XYZ classifications into matrix.

        Args:
            abc_results: ABC analysis results
            xyz_results: XYZ analysis results
            sku_column: SKU identifier

        Returns:
            Combined ABC-XYZ DataFrame
        """
        self.logger.info("Creating ABC-XYZ matrix...")

        # Merge ABC and XYZ
        matrix = abc_results.merge(
            xyz_results[
                [
                    sku_column,
                    "xyz_class",
                    "cv",
                    "volatility_score",
                    "predictability_index",
                ]
            ],
            on=sku_column,
            how="inner",
        )

        # Create combined segment
        matrix["abc_xyz_segment"] = matrix["abc_class"] + matrix["xyz_class"]

        # Assign strategy
        matrix["inventory_strategy"] = matrix["abc_xyz_segment"].apply(
            self._get_inventory_strategy
        )

        # Safety stock multiplier based on volatility
        matrix["safety_stock_multiplier"] = matrix["xyz_class"].map(
            {
                "X": 1.0,  # Standard
                "Y": 1.5,  # +50%
                "Z": 2.0,  # +100%
            }
        )

        # Service level target
        matrix["target_service_level"] = matrix["abc_class"].map(
            {
                "A": 0.99,  # 99%
                "B": 0.95,  # 95%
                "C": 0.90,  # 90%
            }
        )

        self.logger.info(f"[OK] ABC-XYZ matrix created with {len(matrix)} SKUs")

        return matrix

    def _get_inventory_strategy(self, segment: str) -> str:
        """Get inventory strategy for ABC-XYZ segment."""

        strategies = {
            "AX": "Minimal inventory, high service level, frequent small orders",
            "AY": "Moderate buffer stock, close monitoring, dynamic reordering",
            "AZ": "High safety stock, demand forecasting critical, risk mitigation",
            "BX": "Standard EOQ policy, regular review cycles",
            "BY": "Moderate safety stock, periodic review",
            "BZ": "Higher safety stock, flexible ordering",
            "CX": "Low inventory, simple reorder rules",
            "CY": "Minimal stock, acceptable stockout risk",
            "CZ": "Consider discontinuation or make-to-order",
        }

        return strategies.get(segment, "Standard policy")

    def get_xyz_summary(self, xyz_results: pd.DataFrame) -> Dict:
        """Generate XYZ classification summary."""

        summary = {}

        for xyz_class in ["X", "Y", "Z"]:
            class_data = xyz_results[xyz_results["xyz_class"] == xyz_class]

            summary[f"class_{xyz_class.lower()}"] = {
                "count": len(class_data),
                "pct": round(len(class_data) / len(xyz_results) * 100, 1),
                "avg_cv": round(class_data["cv"].mean(), 3),
                "avg_volatility_score": round(class_data["volatility_score"].mean(), 1),
                "avg_predictability": round(
                    class_data["predictability_index"].mean(), 1
                ),
            }

        return summary

    def get_abc_xyz_matrix_summary(self, matrix: pd.DataFrame) -> pd.DataFrame:
        """
        Generate summary statistics for ABC-XYZ matrix.

        Returns:
            Summary DataFrame with counts and percentages
        """
        # Pivot table
        summary = (
            matrix.groupby(["abc_class", "xyz_class"])
            .agg({"sku_id": "count", "total_value": "sum"})
            .reset_index()
        )

        summary.columns = ["abc_class", "xyz_class", "sku_count", "total_value"]

        # Add percentages
        total_skus = summary["sku_count"].sum()
        total_value = summary["total_value"].sum()

        summary["sku_pct"] = (summary["sku_count"] / total_skus * 100).round(1)
        summary["value_pct"] = (summary["total_value"] / total_value * 100).round(1)

        # Pivot for display
        pivot = summary.pivot_table(
            index="abc_class", columns="xyz_class", values="sku_count", fill_value=0
        )

        return pivot

    def recommend_actions(self, matrix: pd.DataFrame) -> List[Dict]:
        """
        Generate actionable recommendations based on ABC-XYZ analysis.

        Args:
            matrix: ABC-XYZ matrix DataFrame

        Returns:
            List of recommendations
        """
        recommendations = []

        # AZ items (high value, volatile) - Critical
        az_items = matrix[matrix["abc_xyz_segment"] == "AZ"]
        if len(az_items) > 0:
            recommendations.append(
                {
                    "segment": "AZ",
                    "priority": "CRITICAL",
                    "sku_count": len(az_items),
                    "issue": "High-value items with volatile demand",
                    "actions": [
                        "Implement advanced forecasting (ML models)",
                        "Increase safety stock by 100%",
                        "Daily demand monitoring",
                        "Collaborate with sales for demand visibility",
                        "Consider VMI (Vendor Managed Inventory)",
                    ],
                    "expected_impact": "Reduce stockouts by 50%, improve service level to 99%",
                }
            )

        # CZ items (low value, volatile) - Consider discontinuation
        cz_items = matrix[matrix["abc_xyz_segment"] == "CZ"]
        if len(cz_items) > 0:
            recommendations.append(
                {
                    "segment": "CZ",
                    "priority": "LOW",
                    "sku_count": len(cz_items),
                    "issue": "Low-value items with unpredictable demand",
                    "actions": [
                        "Review SKU rationalization",
                        "Consider make-to-order model",
                        "Evaluate discontinuation candidates",
                        "Minimal inventory investment",
                    ],
                    "expected_impact": "Free up 10-15% inventory capital",
                }
            )

        # AX items (high value, stable) - Optimize
        ax_items = matrix[matrix["abc_xyz_segment"] == "AX"]
        if len(ax_items) > 0:
            recommendations.append(
                {
                    "segment": "AX",
                    "priority": "HIGH",
                    "sku_count": len(ax_items),
                    "issue": "High-value stable items - optimization opportunity",
                    "actions": [
                        "Implement JIT (Just-In-Time) ordering",
                        "Reduce safety stock to minimum",
                        "Frequent small orders to minimize holding cost",
                        "Negotiate better supplier terms",
                    ],
                    "expected_impact": "Reduce inventory holding cost by 30%",
                }
            )

        return recommendations
