"""
Chart Generator

Generates visualizations from module outputs for dashboard and reports.
"""

import json
import warnings
from datetime import datetime
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

warnings.filterwarnings("ignore")

# Set style
sns.set_style("whitegrid")
plt.rcParams["figure.figsize"] = (12, 6)
plt.rcParams["font.size"] = 10


class ChartGenerator:
    """Generate charts from module outputs."""

    def __init__(
        self, data_dir: str = "data/5_business", output_dir: str = "reports/charts"
    ):
        """Initialize chart generator."""
        self.data_dir = Path(data_dir)
        self.output_dir = Path(output_dir)
        self.timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        # Try to load aggregated results
        self.aggregated_data = None
        aggregated_path = self.data_dir / "advanced_analytics_results.json"
        if aggregated_path.exists():
            with open(aggregated_path) as f:
                self.aggregated_data = json.load(f)
            print(f"✓ Loaded aggregated data from {aggregated_path.name}")

    def _load_data(self, filename: str, key: str = None):
        """Load data from file or aggregated results."""
        filepath = self.data_dir / filename

        # Try individual file first
        if filepath.exists():
            if filename.endswith(".csv"):
                return pd.read_csv(filepath)
            else:
                with open(filepath) as f:
                    return json.load(f)

        # Fallback to aggregated data
        if self.aggregated_data and key:
            return self.aggregated_data.get(key)

        return None

    def generate_all_charts(self):
        """Generate all charts."""
        print("=" * 80)
        print("CHART GENERATION")
        print("=" * 80)

        charts_created = 0

        # 1. Channel Performance
        if self._create_channel_charts():
            charts_created += 1

        # 2. ABC-XYZ Matrix
        if self._create_abc_xyz_heatmap():
            charts_created += 1

        # 3. Geographic Distribution
        if self._create_geographic_charts():
            charts_created += 1

        # 4. Customer Segmentation
        if self._create_customer_charts():
            charts_created += 1

        # 5. Inventory Status
        if self._create_inventory_charts():
            charts_created += 1

        # 6. Market Basket
        if self._create_market_basket_charts():
            charts_created += 1

        print(f"\n✓ Generated {charts_created} chart sets")
        print(f"  Output directory: {self.output_dir}")
        print("=" * 80)

    def _create_channel_charts(self) -> bool:
        """Create channel performance charts."""
        try:
            print("\n📊 Creating channel performance charts...")

            data = self._load_data("channel_analytics.json", "channel_analytics")
            if not data:
                print("  ⚠️ No channel data available")
                return False

            metrics = data.get("metrics", {})
            if not metrics:
                print("  ⚠️ No channel metrics found")
                return False

            # Prepare data
            channels = list(metrics.keys())
            revenues = [metrics[ch]["total_revenue"] for ch in channels]
            margins = [metrics[ch].get("avg_margin_pct", 0) for ch in channels]

            # Create figure with subplots
            fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))

            # Revenue bar chart
            ax1.bar(channels, revenues, color="steelblue", alpha=0.8)
            ax1.set_title("Revenue by Channel", fontsize=14, fontweight="bold")
            ax1.set_ylabel("Revenue (VND)")
            ax1.tick_params(axis="x", rotation=45)

            # Margin comparison
            ax2.bar(channels, margins, color="coral", alpha=0.8)
            ax2.set_title("Margin by Channel", fontsize=14, fontweight="bold")
            ax2.set_ylabel("Margin (%)")
            ax2.tick_params(axis="x", rotation=45)

            plt.tight_layout()
            output_path = (
                self.output_dir
                / "channels"
                / f"channel_performance_{self.timestamp}.png"
            )
            output_path.parent.mkdir(parents=True, exist_ok=True)
            plt.savefig(output_path, dpi=300, bbox_inches="tight")
            plt.close()

            print(f"  ✓ Saved: {output_path.name}")
            return True

        except Exception as e:
            print(f"  ⚠️ Could not create channel charts: {e}")
            return False

    def _create_abc_xyz_heatmap(self) -> bool:
        """Create ABC-XYZ matrix heatmap."""
        try:
            print("\n📊 Creating ABC-XYZ matrix heatmap...")

            df = self._load_data("abc_xyz_matrix.csv")
            if df is None:
                print("  ⚠️ No ABC-XYZ matrix data available")
                return False

            # Create pivot table
            pivot = df.pivot_table(
                index="abc_class",
                columns="xyz_class",
                values="sku_id",
                aggfunc="count",
                fill_value=0,
            )

            # Create heatmap
            plt.figure(figsize=(10, 8))
            sns.heatmap(
                pivot,
                annot=True,
                fmt="d",
                cmap="YlOrRd",
                cbar_kws={"label": "SKU Count"},
            )
            plt.title("ABC-XYZ Inventory Matrix", fontsize=16, fontweight="bold")
            plt.xlabel("XYZ Class (Volatility)", fontsize=12)
            plt.ylabel("ABC Class (Value)", fontsize=12)

            output_path = (
                self.output_dir / "inventory" / f"abc_xyz_matrix_{self.timestamp}.png"
            )
            output_path.parent.mkdir(parents=True, exist_ok=True)
            plt.savefig(output_path, dpi=300, bbox_inches="tight")
            plt.close()

            print(f"  ✓ Saved: {output_path.name}")
            return True

        except Exception as e:
            print(f"  ⚠️ Could not create ABC-XYZ heatmap: {e}")
            return False

    def _create_geographic_charts(self) -> bool:
        """Create geographic distribution charts."""
        try:
            print("\n📊 Creating geographic charts...")

            regional_df = pd.read_csv(self.data_dir / "regional_demand.csv")

            # Regional demand bar chart
            plt.figure(figsize=(12, 6))
            colors = [
                "green"
                if t == "High Demand"
                else "red"
                if t == "Low Demand"
                else "gray"
                for t in regional_df["region_type"]
            ]

            plt.bar(
                range(len(regional_df)),
                regional_df["demand_index"],
                color=colors,
                alpha=0.7,
            )
            plt.axhline(
                y=100, color="black", linestyle="--", alpha=0.5, label="Average"
            )
            plt.title(
                "Regional Demand Index by Cluster", fontsize=14, fontweight="bold"
            )
            plt.xlabel("Cluster ID")
            plt.ylabel("Demand Index (100 = average)")
            plt.legend()

            output_path = (
                self.output_dir / "geography" / f"regional_demand_{self.timestamp}.png"
            )
            output_path.parent.mkdir(parents=True, exist_ok=True)
            plt.savefig(output_path, dpi=300, bbox_inches="tight")
            plt.close()

            print(f"  ✓ Saved: {output_path.name}")
            return True

        except Exception as e:
            print(f"  ⚠️ Could not create geographic charts: {e}")
            return False

    def _create_customer_charts(self) -> bool:
        """Create customer segmentation charts."""
        try:
            print("\n📊 Creating customer segmentation charts...")

            df = pd.read_csv(self.data_dir / "customer_segmentation.csv")

            # Segment distribution pie chart
            fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))

            segment_counts = df["segment"].value_counts()
            ax1.pie(
                segment_counts.values,
                labels=segment_counts.index,
                autopct="%1.1f%%",
                startangle=90,
            )
            ax1.set_title(
                "Customer Segment Distribution", fontsize=14, fontweight="bold"
            )

            # CLV distribution
            ax2.hist(
                df["clv_npv"], bins=30, color="skyblue", edgecolor="black", alpha=0.7
            )
            ax2.set_title(
                "Customer Lifetime Value Distribution", fontsize=14, fontweight="bold"
            )
            ax2.set_xlabel("CLV (NPV)")
            ax2.set_ylabel("Frequency")

            plt.tight_layout()
            output_path = (
                self.output_dir
                / "customers"
                / f"customer_segments_{self.timestamp}.png"
            )
            output_path.parent.mkdir(parents=True, exist_ok=True)
            plt.savefig(output_path, dpi=300, bbox_inches="tight")
            plt.close()

            print(f"  ✓ Saved: {output_path.name}")
            return True

        except Exception as e:
            print(f"  ⚠️ Could not create customer charts: {e}")
            return False

    def _create_inventory_charts(self) -> bool:
        """Create inventory status charts."""
        try:
            print("\n📊 Creating inventory charts...")

            with open(self.data_dir / "inventory_recommendations.json") as f:
                data = json.load(f)

            summary = data.get("summary", {})

            # Risk distribution
            risk_dist = summary.get("risk_distribution", {})
            if risk_dist:
                plt.figure(figsize=(10, 6))
                risks = list(risk_dist.keys())
                counts = list(risk_dist.values())
                colors = [
                    "red" if "HIGH" in r else "orange" if "MEDIUM" in r else "green"
                    for r in risks
                ]

                plt.bar(risks, counts, color=colors, alpha=0.7)
                plt.title("Inventory Risk Distribution", fontsize=14, fontweight="bold")
                plt.xlabel("Risk Level")
                plt.ylabel("Number of SKUs")
                plt.xticks(rotation=45)

                output_path = (
                    self.output_dir
                    / "inventory"
                    / f"inventory_risk_{self.timestamp}.png"
                )
                output_path.parent.mkdir(parents=True, exist_ok=True)
                plt.savefig(output_path, dpi=300, bbox_inches="tight")
                plt.close()

                print(f"  ✓ Saved: {output_path.name}")
                return True

        except Exception as e:
            print(f"  ⚠️ Could not create inventory charts: {e}")
            return False

    def _create_market_basket_charts(self) -> bool:
        """Create market basket analysis charts."""
        try:
            print("\n📊 Creating market basket charts...")

            with open(self.data_dir / "market_basket_analysis.json") as f:
                data = json.load(f)

            rules = data.get("top_rules", [])[:15]  # Top 15 rules

            if rules:
                # Extract metrics
                lifts = [r["lift"] for r in rules]
                confidences = [r["confidence"] * 100 for r in rules]
                labels = [
                    f"{r['antecedents']} → {r['consequents']}"[:30] for r in rules
                ]

                # Create scatter plot
                plt.figure(figsize=(12, 8))
                scatter = plt.scatter(
                    confidences, lifts, s=100, alpha=0.6, c=lifts, cmap="viridis"
                )
                plt.colorbar(scatter, label="Lift")
                plt.title(
                    "Top Association Rules (Confidence vs Lift)",
                    fontsize=14,
                    fontweight="bold",
                )
                plt.xlabel("Confidence (%)")
                plt.ylabel("Lift")
                plt.grid(True, alpha=0.3)

                output_path = (
                    self.output_dir
                    / "market_basket"
                    / f"association_rules_{self.timestamp}.png"
                )
                output_path.parent.mkdir(parents=True, exist_ok=True)
                plt.savefig(output_path, dpi=300, bbox_inches="tight")
                plt.close()

                print(f"  ✓ Saved: {output_path.name}")
                return True

        except Exception as e:
            print(f"  ⚠️ Could not create market basket charts: {e}")
            return False


if __name__ == "__main__":
    generator = ChartGenerator()
    generator.generate_all_charts()
