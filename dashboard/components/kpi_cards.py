"""
UI Components: KPI Cards
"""
import streamlit as st
import pandas as pd
from typing import Dict, Any


def render_kpi_cards(df: pd.DataFrame) -> None:
    """
    Render KPI cards row.

    Args:
        df: DataFrame with forecast/sales data
    """
    # Calculate KPIs
    kpis = calculate_kpis(df)

    # Render in columns
    cols = st.columns(4)

    with cols[0]:
        st.metric(label="📦 Total SKUs", value=f"{kpis['total_skus']:,}", delta=None)

    with cols[1]:
        st.metric(
            label="💰 Avg Daily Sales",
            value=f"{kpis['avg_sales']:.1f}",
            delta=f"{kpis['sales_trend']:+.1f}%" if kpis["sales_trend"] != 0 else None,
        )

    with cols[2]:
        st.metric(
            label="⚠️ Stock-out Risk",
            value=f"{kpis['stockout_risk']:.0f}%",
            delta=None,
            delta_color="inverse" if kpis["stockout_risk"] > 20 else "normal",
        )

    with cols[3]:
        st.metric(
            label="📈 Promo Active",
            value=f"{kpis['promo_count']}",
            delta=f"{kpis['promo_pct']:.0f}% of records",
        )


def calculate_kpis(df: pd.DataFrame) -> Dict[str, Any]:
    """Calculate KPI values from DataFrame."""
    kpis = {
        "total_skus": 0,
        "avg_sales": 0,
        "sales_trend": 0,
        "stockout_risk": 0,
        "promo_count": 0,
        "promo_pct": 0,
    }

    if df.empty:
        return kpis

    # Total unique SKUs
    if "sku_encoded" in df.columns:
        kpis["total_skus"] = df["sku_encoded"].nunique()

    # Average daily sales
    if "units_sold" in df.columns:
        kpis["avg_sales"] = df["units_sold"].mean()
        # Calculate trend (compare last 30 days vs previous 30 days if date available)
        if "date" in df.columns:
            df_sorted = df.sort_values("date")
            n = len(df_sorted)
            if n > 60:
                recent = df_sorted.tail(30)["units_sold"].mean()
                previous = df_sorted.iloc[-60:-30]["units_sold"].mean()
                if previous > 0:
                    kpis["sales_trend"] = ((recent - previous) / previous) * 100

    # Stock-out risk (records where forecast > inventory)
    if "forecast" in df.columns and "inventory_current" in df.columns:
        at_risk = (df["forecast"] > df["inventory_current"]).sum()
        kpis["stockout_risk"] = (at_risk / len(df)) * 100

    # Promotion stats
    if "is_promotion" in df.columns:
        kpis["promo_count"] = df["is_promotion"].sum()
        kpis["promo_pct"] = (kpis["promo_count"] / len(df)) * 100

    return kpis
