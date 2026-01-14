"""
Channel Analytics Module

Analyzes performance across distribution channels (MT, TT, Wholesale, E-commerce).
"""

import logging
from typing import Dict, List, Optional

import pandas as pd


class ChannelAnalyzer:
    """Analyze distribution channel performance."""

    def __init__(self, logger: Optional[logging.Logger] = None):
        """Initialize Channel Analyzer."""
        self.logger = logger or logging.getLogger(__name__)

    def analyze_channel_performance(
        self,
        sales_data: pd.DataFrame,
        date_col: str = "date",
        channel_col: str = "channel",
        revenue_col: str = "gross_sales",
        units_col: str = "units_sold",
    ) -> Dict:
        """
        Comprehensive channel performance analysis.

        Args:
            sales_data: Transaction data
            date_col: Date column name
            channel_col: Channel column name
            revenue_col: Revenue column name
            units_col: Units sold column name

        Returns:
            Dictionary with channel metrics
        """
        self.logger.info("Analyzing channel performance...")

        # Overall metrics by channel
        channel_metrics = (
            sales_data.groupby(channel_col)
            .agg(
                {
                    revenue_col: ["sum", "mean"],
                    units_col: ["sum", "mean"],
                    "sku_id": "nunique",
                    "store_id": "nunique",
                }
            )
            .round(2)
        )

        channel_metrics.columns = [
            "total_revenue",
            "avg_revenue_per_transaction",
            "total_units",
            "avg_units_per_transaction",
            "unique_skus",
            "unique_stores",
        ]

        # Calculate shares
        total_revenue = channel_metrics["total_revenue"].sum()
        channel_metrics["revenue_share_pct"] = (
            channel_metrics["total_revenue"] / total_revenue * 100
        ).round(1)

        # Growth rate (if date available)
        if date_col in sales_data.columns:
            growth_rates = self._calculate_growth_rates(
                sales_data, channel_col, date_col, revenue_col
            )
            channel_metrics["growth_rate_pct"] = growth_rates

        # Margin analysis (calculate from price and cost)
        if "list_price" in sales_data.columns and "purchase_cost" in sales_data.columns:
            # Calculate actual margin per transaction
            sales_data_copy = sales_data.copy()
            sales_data_copy["calculated_margin"] = (
                (sales_data_copy["list_price"] - sales_data_copy["purchase_cost"])
                / sales_data_copy["list_price"]
                * 100
            )
            margins = sales_data_copy.groupby(channel_col)["calculated_margin"].mean()
            channel_metrics["avg_margin_pct"] = margins.round(1)
        elif "margin_pct" in sales_data.columns:
            # Fallback to existing margin column
            margins = sales_data.groupby(channel_col)["margin_pct"].mean()
            channel_metrics["avg_margin_pct"] = (margins * 100).round(
                1
            )  # Convert to percentage

        self.logger.info(f"[OK] Analyzed {len(channel_metrics)} channels")

        return {
            "metrics": channel_metrics.to_dict("index"),
            "summary": self._generate_summary(channel_metrics),
        }

    def _calculate_growth_rates(
        self, df: pd.DataFrame, channel_col: str, date_col: str, revenue_col: str
    ) -> pd.Series:
        """Calculate YoY growth rate by channel."""

        df = df.copy()
        df[date_col] = pd.to_datetime(df[date_col])
        df["year"] = df[date_col].dt.year

        # Yearly revenue by channel
        yearly = (
            df.groupby([channel_col, "year"])[revenue_col].sum().unstack(fill_value=0)
        )

        # Calculate growth (latest year vs previous)
        if len(yearly.columns) >= 2:
            latest = yearly.iloc[:, -1]
            previous = yearly.iloc[:, -2]
            growth = ((latest - previous) / previous * 100).round(1)
            return growth
        else:
            return pd.Series(0, index=yearly.index)

    def _generate_summary(self, metrics_df: pd.DataFrame) -> Dict:
        """Generate executive summary."""

        # Top channel by revenue
        top_channel = metrics_df["total_revenue"].idxmax()
        top_revenue = metrics_df.loc[top_channel, "total_revenue"]

        # Fastest growing
        if "growth_rate_pct" in metrics_df.columns:
            fastest_growing = metrics_df["growth_rate_pct"].idxmax()
            growth_rate = metrics_df.loc[fastest_growing, "growth_rate_pct"]
        else:
            fastest_growing = None
            growth_rate = None

        # Highest margin
        if "avg_margin_pct" in metrics_df.columns:
            highest_margin = metrics_df["avg_margin_pct"].idxmax()
            margin = metrics_df.loc[highest_margin, "avg_margin_pct"]
        else:
            highest_margin = None
            margin = None

        return {
            "top_channel_by_revenue": {
                "channel": top_channel,
                "revenue": float(top_revenue),
            },
            "fastest_growing": {
                "channel": fastest_growing,
                "growth_rate_pct": float(growth_rate) if growth_rate else None,
            },
            "highest_margin": {
                "channel": highest_margin,
                "margin_pct": float(margin) if margin else None,
            },
        }

    def compare_channels(
        self, sales_data: pd.DataFrame, metrics: List[str] = None
    ) -> pd.DataFrame:
        """
        Side-by-side channel comparison.

        Args:
            sales_data: Transaction data
            metrics: List of metrics to compare

        Returns:
            Comparison DataFrame
        """
        if metrics is None:
            metrics = ["gross_sales", "units_sold", "margin_pct"]

        comparison = sales_data.groupby("channel")[metrics].agg(["mean", "sum", "std"])

        return comparison

    def identify_channel_opportunities(
        self,
        sales_data: pd.DataFrame,
        min_growth_threshold: float = 10.0,
        min_margin_threshold: float = 20.0,
    ) -> List[Dict]:
        """
        Identify growth opportunities by channel.

        Args:
            sales_data: Transaction data
            min_growth_threshold: Minimum growth rate to flag
            min_margin_threshold: Minimum margin to flag

        Returns:
            List of opportunities
        """
        analysis = self.analyze_channel_performance(sales_data)
        metrics = analysis["metrics"]

        opportunities = []

        for channel, data in metrics.items():
            # High growth opportunity
            if data.get("growth_rate_pct", 0) >= min_growth_threshold:
                opportunities.append(
                    {
                        "type": "HIGH_GROWTH",
                        "channel": channel,
                        "growth_rate": data["growth_rate_pct"],
                        "recommendation": f"Invest in {channel} - showing {data['growth_rate_pct']:.1f}% growth",
                        "priority": "HIGH",
                    }
                )

            # High margin opportunity
            if data.get("avg_margin_pct", 0) >= min_margin_threshold:
                opportunities.append(
                    {
                        "type": "HIGH_MARGIN",
                        "channel": channel,
                        "margin": data["avg_margin_pct"],
                        "recommendation": f"Expand {channel} - {data['avg_margin_pct']:.1f}% margin",
                        "priority": "MEDIUM",
                    }
                )

            # Low performance warning
            if (
                data.get("revenue_share_pct", 0) < 10
                and data.get("growth_rate_pct", 0) < 5
            ):
                opportunities.append(
                    {
                        "type": "UNDERPERFORMING",
                        "channel": channel,
                        "revenue_share": data["revenue_share_pct"],
                        "recommendation": f"Review {channel} strategy - low share and growth",
                        "priority": "LOW",
                    }
                )

        return sorted(
            opportunities,
            key=lambda x: {"HIGH": 3, "MEDIUM": 2, "LOW": 1}[x["priority"]],
            reverse=True,
        )

    def get_channel_mix_recommendations(self, sales_data: pd.DataFrame) -> Dict:
        """
        Recommend optimal channel mix.

        Args:
            sales_data: Transaction data

        Returns:
            Channel mix recommendations
        """
        analysis = self.analyze_channel_performance(sales_data)
        metrics = analysis["metrics"]

        # Calculate weighted score (revenue * margin * growth)
        scores = {}
        for channel, data in metrics.items():
            revenue_score = data.get("revenue_share_pct", 0) / 100
            margin_score = data.get("avg_margin_pct", 20) / 100
            growth_score = max(0, data.get("growth_rate_pct", 0)) / 100

            # Weighted score
            scores[channel] = (
                revenue_score * 0.4 + margin_score * 0.3 + growth_score * 0.3
            )

        # Rank channels
        ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)

        return {
            "channel_scores": scores,
            "recommended_priority": [ch for ch, _ in ranked],
            "top_3_channels": ranked[:3],
            "investment_allocation": {
                ranked[0][0]: 40,  # Top channel gets 40%
                ranked[1][0]: 30,  # Second gets 30%
                ranked[2][0]: 20,  # Third gets 20%
                "Others": 10,
            },
        }
