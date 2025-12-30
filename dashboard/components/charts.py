"""
UI Components: Charts
"""
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from typing import Optional

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import SETTINGS


def render_forecast_chart(df: pd.DataFrame, selected_sku: Optional[str] = None) -> None:
    """
    Render main forecast vs actuals chart.

    Args:
        df: DataFrame with date, units_sold, forecast columns
        selected_sku: Optional SKU to highlight
    """
    if df.empty:
        st.warning("📊 No data available for chart")
        return

    if "date" not in df.columns:
        st.warning("📊 Date column not found in data")
        return

    # Prepare data
    df = df.copy()
    df["date"] = pd.to_datetime(df["date"])

    if selected_sku and "sku_encoded" in df.columns:
        df = df[df["sku_encoded"] == selected_sku]
        title = f"📈 Forecast vs Actuals - {selected_sku}"
    else:
        # Aggregate by date if multiple SKUs
        if "sku_encoded" in df.columns and df["sku_encoded"].nunique() > 1:
            numeric_cols = df.select_dtypes(include=["number"]).columns
            df = df.groupby("date")[numeric_cols].mean().reset_index()
            title = "📈 Forecast vs Actuals (Aggregated)"
        else:
            title = "📈 Forecast vs Actuals"

    # Create figure
    fig = go.Figure()

    # Actuals line
    if "units_sold" in df.columns:
        fig.add_trace(
            go.Scatter(
                x=df["date"],
                y=df["units_sold"],
                mode="lines",
                name="Actual Sales",
                line=dict(color="#2196F3", width=2),
                fill="tozeroy",
                fillcolor="rgba(33, 150, 243, 0.1)",
            )
        )

    # Forecast line
    if "forecast" in df.columns:
        fig.add_trace(
            go.Scatter(
                x=df["date"],
                y=df["forecast"],
                mode="lines",
                name="Forecast",
                line=dict(color="#FF5722", width=2, dash="dash"),
            )
        )

    # Inventory line (if available)
    if "inventory_current" in df.columns:
        fig.add_trace(
            go.Scatter(
                x=df["date"],
                y=df["inventory_current"],
                mode="lines",
                name="Inventory",
                line=dict(color="#4CAF50", width=1.5),
                visible="legendonly",  # Hidden by default
            )
        )

    fig.update_layout(
        title=title,
        xaxis_title="Date",
        yaxis_title="Units",
        height=SETTINGS["chart_height"],
        hovermode="x unified",
        template="plotly_white",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )

    st.plotly_chart(fig, use_container_width=True)


def render_sku_comparison_chart(df: pd.DataFrame) -> None:
    """
    Render bar chart comparing SKUs.

    Args:
        df: DataFrame with SKU data
    """
    if df.empty or "sku_encoded" not in df.columns:
        return

    # Aggregate by SKU
    agg_cols = {}
    if "units_sold" in df.columns:
        agg_cols["units_sold"] = "sum"
    if "forecast" in df.columns:
        agg_cols["forecast"] = "sum"

    if not agg_cols:
        return

    sku_summary = df.groupby("sku_encoded").agg(agg_cols).reset_index()
    sku_summary = sku_summary.sort_values("units_sold", ascending=False).head(20)

    fig = px.bar(
        sku_summary,
        x="sku_encoded",
        y="units_sold",
        title="🏆 Top 20 SKUs by Total Sales",
        labels={"sku_encoded": "SKU", "units_sold": "Total Units Sold"},
        color="units_sold",
        color_continuous_scale="Blues",
    )

    fig.update_layout(height=350, template="plotly_white", showlegend=False)

    st.plotly_chart(fig, use_container_width=True)


def render_promotion_impact_chart(df: pd.DataFrame) -> None:
    """
    Render promotion impact analysis chart.

    Args:
        df: DataFrame with promotion data
    """
    if df.empty or "is_promotion" not in df.columns or "units_sold" not in df.columns:
        return

    promo_impact = (
        df.groupby("is_promotion")["units_sold"].agg(["mean", "count"]).reset_index()
    )
    promo_impact["is_promotion"] = promo_impact["is_promotion"].map(
        {0: "No Promo", 1: "Has Promo"}
    )

    fig = px.bar(
        promo_impact,
        x="is_promotion",
        y="mean",
        title="📣 Promotion Impact on Sales",
        labels={"is_promotion": "Promotion Status", "mean": "Avg Units Sold"},
        color="is_promotion",
        color_discrete_map={"No Promo": "#90CAF9", "Has Promo": "#FF7043"},
    )

    fig.update_layout(height=300, template="plotly_white", showlegend=False)

    st.plotly_chart(fig, use_container_width=True)
