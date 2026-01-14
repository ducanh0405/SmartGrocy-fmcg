"""
Customer Segmentation Module

RFM Analysis + Behavioral Clustering for customer segmentation.
"""

import logging
from datetime import datetime
from typing import Dict, List, Optional

import numpy as np
import pandas as pd


class RFMAnalyzer:
    """
    RFM (Recency, Frequency, Monetary) Analysis for customer segmentation.

    Segments:
    - Champions: R↑F↑M↑ (best customers)
    - Loyal Customers: R↑F↑M↓
    - Potential Loyalists: R↑F↓M↑
    - At Risk: R↓F↑M↑
    - Can't Lose Them: R↓F↑M↑ (high value but slipping)
    - Lost: R↓F↓M↓
    """

    def __init__(
        self,
        recency_weight: float = 0.33,
        frequency_weight: float = 0.33,
        monetary_weight: float = 0.34,
        logger: Optional[logging.Logger] = None,
    ):
        """
        Initialize RFM Analyzer.

        Args:
            recency_weight: Weight for recency score
            frequency_weight: Weight for frequency score
            monetary_weight: Weight for monetary score
            logger: Optional logger instance
        """
        self.recency_weight = recency_weight
        self.frequency_weight = frequency_weight
        self.monetary_weight = monetary_weight
        self.logger = logger or logging.getLogger(__name__)

    def analyze(
        self,
        transactions_df: pd.DataFrame,
        customer_col: str = "store_id",
        date_col: str = "date",
        value_col: str = "gross_sales",
        reference_date: Optional[datetime] = None,
    ) -> pd.DataFrame:
        """
        Perform RFM analysis on transaction data.

        Args:
            transactions_df: Transaction history
            customer_col: Column for customer/store ID
            date_col: Column for transaction date
            value_col: Column for transaction value
            reference_date: Reference date for recency (default: max date)

        Returns:
            DataFrame with RFM scores and segments
        """
        self.logger.info("Performing RFM Analysis...")

        # Set reference date
        if reference_date is None:
            reference_date = pd.to_datetime(transactions_df[date_col]).max()

        # Calculate RFM metrics
        rfm = transactions_df.groupby(customer_col, as_index=False).agg(
            {
                date_col: lambda x: (
                    reference_date - pd.to_datetime(x).max()
                ).days,  # Recency
                value_col: ["count", "sum"],  # Frequency and Monetary
            }
        )

        # Flatten multi-level columns
        rfm.columns = [customer_col, "recency_days", "frequency", "monetary"]

        # Calculate RFM scores (1-5 scale, 5 is best)
        # For recency: lower days = higher score (recent is better)
        try:
            rfm["r_score"] = pd.qcut(
                rfm["recency_days"], q=5, labels=False, duplicates="drop"
            )
            # Reverse: 0 becomes 5, 4 becomes 1
            rfm["r_score"] = 5 - rfm["r_score"]
        except ValueError:
            # If qcut fails, use simple ranking
            rfm["r_score"] = pd.cut(
                rfm["recency_days"], bins=5, labels=False, duplicates="drop"
            )
            rfm["r_score"] = 5 - rfm["r_score"]

        # For frequency and monetary: higher = better
        try:
            rfm["f_score"] = (
                pd.qcut(rfm["frequency"], q=5, labels=False, duplicates="drop") + 1
            )
        except ValueError:
            rfm["f_score"] = (
                pd.cut(rfm["frequency"], bins=5, labels=False, duplicates="drop") + 1
            )

        try:
            rfm["m_score"] = (
                pd.qcut(rfm["monetary"], q=5, labels=False, duplicates="drop") + 1
            )
        except ValueError:
            rfm["m_score"] = (
                pd.cut(rfm["monetary"], bins=5, labels=False, duplicates="drop") + 1
            )

        # Fill NaN values (edge cases where binning failed)
        rfm["r_score"] = rfm["r_score"].fillna(3)  # Default to middle score
        rfm["f_score"] = rfm["f_score"].fillna(3)
        rfm["m_score"] = rfm["m_score"].fillna(3)

        # Combined RFM score (weighted)
        rfm["rfm_score"] = (
            rfm["r_score"] * self.recency_weight
            + rfm["f_score"] * self.frequency_weight
            + rfm["m_score"] * self.monetary_weight
        )

        # Assign segments
        rfm["segment"] = rfm.apply(self._assign_segment, axis=1)

        # Calculate CLV estimate (simple)
        rfm["estimated_clv"] = rfm["monetary"] * (
            rfm["frequency"] / (rfm["recency_days"] / 365 + 1)
        )

        # Rank customers (handle NaN in rfm_score)
        rfm["rank"] = (
            rfm["rfm_score"].fillna(0).rank(method="dense", ascending=False).astype(int)
        )

        self.logger.info(f"[OK] RFM Analysis complete for {len(rfm)} customers")

        return rfm.sort_values("rfm_score", ascending=False)

    def _assign_segment(self, row: pd.Series) -> str:
        """Assign customer segment based on RFM scores."""
        r, f, m = row["r_score"], row["f_score"], row["m_score"]

        # Champions: Best customers (high on all)
        if r >= 4 and f >= 4 and m >= 4:
            return "Champions"

        # Loyal Customers: Frequent buyers
        elif r >= 3 and f >= 4:
            return "Loyal Customers"

        # Potential Loyalists: Recent buyers with good spend
        elif r >= 4 and m >= 3:
            return "Potential Loyalists"

        # Recent Customers: Just started
        elif r >= 4 and f <= 2:
            return "Recent Customers"

        # Promising: Good potential
        elif r >= 3 and f >= 2 and m >= 3:
            return "Promising"

        # Need Attention: Declining
        elif r >= 3 and f <= 2:
            return "Need Attention"

        # At Risk: Was frequent, now fading
        elif r <= 2 and f >= 3 and m >= 3:
            return "At Risk"

        # Can't Lose Them: High value but slipping
        elif r <= 2 and f >= 4 and m >= 4:
            return "Can't Lose Them"

        # Hibernating: Low recent activity
        elif r <= 2 and f <= 2:
            return "Hibernating"

        # Lost: Very low on all
        elif r == 1 and f <= 2 and m <= 2:
            return "Lost"

        else:
            return "Others"

    def get_segment_summary(self, rfm_df: pd.DataFrame) -> pd.DataFrame:
        """Get summary statistics per segment."""

        summary = (
            rfm_df.groupby("segment")
            .agg(
                {
                    "store_id": "count",
                    "recency_days": "mean",
                    "frequency": "mean",
                    "monetary": ["mean", "sum"],
                    "estimated_clv": "mean",
                    "rfm_score": "mean",
                }
            )
            .round(2)
        )

        summary.columns = [
            "customer_count",
            "avg_recency_days",
            "avg_frequency",
            "avg_monetary",
            "total_revenue",
            "avg_clv",
            "avg_rfm_score",
        ]

        # Calculate percentage
        summary["pct_customers"] = (
            summary["customer_count"] / summary["customer_count"].sum() * 100
        ).round(1)
        summary["pct_revenue"] = (
            summary["total_revenue"] / summary["total_revenue"].sum() * 100
        ).round(1)

        return summary.sort_values("total_revenue", ascending=False)

    def get_segment_recommendations(
        self, segment_summary: pd.DataFrame
    ) -> Dict[str, List[str]]:
        """Generate marketing recommendations per segment."""

        recommendations = {
            "Champions": [
                "🎯 VIP treatment with exclusive perks",
                "💎 Early access to new products",
                "🎁 Loyalty rewards (2x points)",
                "📧 Personalized thank-you messages",
                "🤝 Request referrals and testimonials",
            ],
            "Loyal Customers": [
                "🎁 Loyalty program enrollment",
                "📱 Exclusive app-only deals",
                "💌 Birthday/anniversary offers",
                "📊 Product recommendation emails",
                "🌟 VIP event invitations",
            ],
            "Potential Loyalists": [
                "🎯 Targeted product recommendations",
                "💰 Membership program offers",
                "📦 Bundle deals to increase basket",
                "🔔 Timely re-engagement campaigns",
                "⭐ Positive reinforcement for repeat purchases",
            ],
            "Recent Customers": [
                "👋 Welcome series (onboarding)",
                "🎁 First purchase discount follow-up",
                "📚 Educational content about products",
                "💌 Thank you note + next steps",
                "🎯 Category-specific recommendations",
            ],
            "Promising": [
                "🎯 Cross-sell recommendations",
                "💰 Limited-time offers",
                "📧 Engagement campaigns",
                "🎁 Small incentives for next purchase",
                "⭐ Build relationship gradually",
            ],
            "Need Attention": [
                "[WARNING] Re-engagement campaign",
                "💰 Special discount (15-20%)",
                "📱 Multi-channel outreach",
                "🎁 Surprise gift with purchase",
                "📊 Survey to understand needs",
            ],
            "At Risk": [
                "🚨 Win-back campaign (urgent)",
                "💰 Aggressive discount (25-30%)",
                "📞 Personal outreach (phone/email)",
                "🎁 Exclusive comeback offer",
                "💬 Feedback survey + incentive",
            ],
            "Can't Lose Them": [
                "🚨 CRITICAL: Immediate intervention",
                "👤 Personal account manager",
                "💰 Premium win-back offer (30%+)",
                "🎁 VIP gift package",
                "📞 Executive-level outreach",
                "💬 Deep-dive feedback session",
            ],
            "Hibernating": [
                "💤 Gentle re-engagement",
                '📧 "We miss you" campaign',
                "🎁 Comeback incentive",
                "📊 Relevance check (product fit)",
                "🔔 New product announcements",
            ],
            "Lost": [
                "📊 Analyze why they left",
                "💰 Last-chance offer",
                "📧 Win-back email sequence",
                "⚖️ Consider cost vs benefit",
                "🗑️ Sunset after 3 attempts",
            ],
        }

        return recommendations

    def calculate_churn_risk(self, rfm_df: pd.DataFrame) -> pd.DataFrame:
        """Calculate churn risk score for each customer."""

        # Simple churn risk based on recency
        rfm_df = rfm_df.copy()

        def _churn_risk(row):
            r_score = row["r_score"]
            f_score = row["f_score"]
            m_score = row["m_score"]

            # High value customers with low recency = high risk
            if r_score <= 2 and m_score >= 4:
                return "HIGH"
            elif r_score <= 2:
                return "MEDIUM"
            elif r_score == 3:
                return "LOW"
            else:
                return "VERY_LOW"

        rfm_df["churn_risk"] = rfm_df.apply(_churn_risk, axis=1)

        return rfm_df


class CustomerLifetimeValue:
    """Calculate and predict Customer Lifetime Value (CLV)."""

    @staticmethod
    def calculate_clv(
        rfm_df: pd.DataFrame,
        avg_lifespan_years: float = 3.0,
        discount_rate: float = 0.10,
    ) -> pd.DataFrame:
        """
        Calculate CLV using historical RFM data.

        Formula: CLV = (Avg Purchase Value) × (Purchase Frequency) × (Customer Lifespan)

        Args:
            rfm_df: RFM analysis results
            avg_lifespan_years: Average customer lifespan
            discount_rate: Annual discount rate for NPV

        Returns:
            DataFrame with CLV calculations
        """
        rfm_with_clv = rfm_df.copy()

        # Average purchase value
        rfm_with_clv["avg_purchase_value"] = (
            rfm_with_clv["monetary"] / rfm_with_clv["frequency"]
        )

        # Annual purchase frequency (extrapolate from recency)
        days_active = np.maximum(rfm_with_clv["recency_days"], 1)
        rfm_with_clv["annual_frequency"] = (
            rfm_with_clv["frequency"] / days_active
        ) * 365

        # Simple CLV (without discount)
        rfm_with_clv["clv_simple"] = (
            rfm_with_clv["avg_purchase_value"]
            * rfm_with_clv["annual_frequency"]
            * avg_lifespan_years
        )

        # CLV with discount (NPV)
        rfm_with_clv["clv_npv"] = rfm_with_clv["clv_simple"] / (
            (1 + discount_rate) ** avg_lifespan_years
        )

        return rfm_with_clv

    @staticmethod
    def segment_by_clv(clv_df: pd.DataFrame, tiers: int = 4) -> pd.DataFrame:
        """Segment customers by CLV into tiers."""

        clv_df = clv_df.copy()

        # CLV tiers
        clv_df["clv_tier"] = pd.qcut(
            clv_df["clv_npv"],
            q=tiers,
            labels=[
                f"Tier_{i}" for i in range(tiers, 0, -1)
            ],  # Tier_4 (highest) to Tier_1
        )

        return clv_df
