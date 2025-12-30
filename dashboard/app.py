"""
🚀 DataStorm Supply Chain Dashboard MVP
=========================================

Main Streamlit application for visualizing FMCG demand forecasting
with AI-powered insights and graph analytics.

Supports:
- Static file mode (default for demo)
- Database mode (Neo4j for production)
- SHAP-based explainability

Usage:
    cd c:\\Users\\ADMIN\\datastorm\\dashboard
    streamlit run app.py
"""
import streamlit as st
import pandas as pd
from pathlib import Path
import sys

# Add dashboard to path
sys.path.insert(0, str(Path(__file__).parent))

from config import SETTINGS, PATHS
from data.repository import get_repository
from explainability.engine import ExplanationGenerator
from components.sidebar import render_sidebar
from components.kpi_cards import render_kpi_cards
from components.charts import (
    render_forecast_chart,
    render_sku_comparison_chart,
    render_promotion_impact_chart,
)
from graph.visualizer import render_cross_sell_graph, render_store_clusters


# ============================================================================
# PAGE CONFIG
# ============================================================================
st.set_page_config(
    page_title=SETTINGS["page_title"],
    page_icon=SETTINGS["page_icon"],
    layout=SETTINGS["layout"],
    initial_sidebar_state="expanded",
)


# ============================================================================
# CUSTOM CSS
# ============================================================================
st.markdown(
    """
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: 700;
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.5rem;
    }
    .sub-header {
        color: #6c757d;
        font-size: 1.1rem;
        margin-bottom: 2rem;
    }
    .stMetric {
        background: linear-gradient(135deg, #f5f7fa 0%, #e4e8ec 100%);
        padding: 1rem;
        border-radius: 12px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.05);
    }
    .explanation-box {
        background: #fff3e0;
        padding: 1rem;
        border-radius: 8px;
        border-left: 4px solid #ff9800;
        margin: 1rem 0;
    }
</style>
""",
    unsafe_allow_html=True,
)


# ============================================================================
# MAIN APP
# ============================================================================
def main():
    """Main application entry point."""

    # Header
    st.markdown(
        '<p class="main-header">🚀 DataStorm Supply Chain Dashboard</p>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<p class="sub-header">AI-powered Demand Forecasting & Analytics for FMCG</p>',
        unsafe_allow_html=True,
    )

    # Initialize repository (auto-detect mode based on config)
    repo = get_repository()  # Auto: database if credentials available, else static
    data_source = repo.get_data_source_info()

    # Show data source indicator
    if data_source["mode"] == "database":
        st.success(f"🔗 Connected to Neo4j Database")
    else:
        st.info(
            "📁 Using Static Files (set DASHBOARD_DATA_MODE=database for live data)"
        )

    # Render sidebar and get filters
    available_skus = repo.get_available_skus()
    top_n, selected_sku = render_sidebar(available_skus, SETTINGS["default_top_n"])

    # Pre-load shared data (avoid duplicate loading in tabs)
    cross_sell_df = repo.get_cross_sell_data()
    similarity_df = repo.get_store_similarity()
    shap_df = repo.get_shap_values()

    # Load data based on filters
    if selected_sku:
        df = repo.get_sales_forecast(top_n=99999, sku_filter=selected_sku)
        st.info(f"🔍 Viewing: **{selected_sku}**")
    else:
        df = repo.get_sales_forecast(top_n=top_n)
        st.info(f"📊 Showing Top **{top_n}** SKUs by variance")

    if df.empty:
        st.warning("⚠️ No data available. Please check data sources.")
        return

    # Create tabs
    tab1, tab2, tab3 = st.tabs(["📊 Dashboard", "🔗 Graph Analytics", "💡 AI Insights"])

    # =========================================================================
    # TAB 1: MAIN DASHBOARD
    # =========================================================================
    with tab1:
        # KPI Cards
        render_kpi_cards(df)

        st.divider()

        # Main forecast chart
        render_forecast_chart(df, selected_sku)

        # Two column layout
        col1, col2 = st.columns(2)

        with col1:
            render_sku_comparison_chart(df)

        with col2:
            render_promotion_impact_chart(df)

    # =========================================================================
    # TAB 2: GRAPH ANALYTICS
    # =========================================================================
    with tab2:
        st.subheader("🌐 Supply Chain Network Visualization")

        # Load graph data (already pre-loaded)
        # cross_sell_df and similarity_df are loaded at top of main()

        if cross_sell_df.empty and similarity_df.empty:
            st.info(
                "📊 Graph data not available. "
                "Run `python scripts/analytics/generate_mock_analytics.py` to generate sample data."
            )
        else:
            col1, col2 = st.columns(2)

            with col1:
                render_cross_sell_graph(cross_sell_df)

            with col2:
                render_store_clusters(similarity_df)

    # =========================================================================
    # TAB 3: AI INSIGHTS (EXPLAINABILITY)
    # =========================================================================
    with tab3:
        st.subheader("💡 AI-Powered Recommendations")

        # Initialize explainability engine with pre-loaded data
        # cross_sell_df and shap_df are loaded at top of main()
        explainer = ExplanationGenerator(cross_sell_df, shap_df)

        # Show explanation summary
        summary = explainer.get_explanation_summary(df)
        st.markdown("### 📊 Insights Summary")

        sum_cols = st.columns(5)
        with sum_cols[0]:
            st.metric("⚠️ Stock Warnings", summary["stockout_warnings"])
        with sum_cols[1]:
            st.metric("📈 Promotions", summary["promotions_active"])
        with sum_cols[2]:
            st.metric("🔗 Cross-sell", summary["cross_sell_opportunities"])
        with sum_cols[3]:
            st.metric("📊 High Variance", summary["high_variance_items"])
        with sum_cols[4]:
            st.metric("✅ Normal", summary["normal"])

        st.divider()

        # Show top risks
        st.markdown("### 🔴 Top Risks")
        top_risks = explainer.get_top_risks(df, top_n=10)
        if not top_risks.empty:
            st.dataframe(top_risks, use_container_width=True)
        else:
            st.success("✅ No high-risk items detected!")

        st.divider()

        # Show sample explanations
        st.markdown("### 📋 Sample AI Explanations")

        # Generate explanations for display
        df_with_explanations = explainer.generate_batch(df)

        # Get unique SKUs for display
        if "sku_encoded" in df_with_explanations.columns:
            sample_skus = df_with_explanations["sku_encoded"].unique()[:10]

            for sku in sample_skus:
                sku_rows = df_with_explanations[
                    df_with_explanations["sku_encoded"] == sku
                ]
                # Defensive check: skip if no data for this SKU
                if sku_rows.empty:
                    continue
                sku_data = sku_rows.iloc[0]

                with st.expander(f"📦 {sku}", expanded=False):
                    st.markdown(
                        f"**Explanation:** {sku_data.get('explanation', 'N/A')}"
                    )

                    # Show key metrics
                    cols = st.columns(4)
                    with cols[0]:
                        st.metric("Forecast", f"{sku_data.get('forecast', 0):.1f}")
                    with cols[1]:
                        st.metric(
                            "Inventory", f"{sku_data.get('inventory_current', 0):.1f}"
                        )
                    with cols[2]:
                        st.metric("Units Sold", f"{sku_data.get('units_sold', 0):.1f}")
                    with cols[3]:
                        promo_status = (
                            "Yes" if sku_data.get("is_promotion", 0) else "No"
                        )
                        st.metric("Promo Active", promo_status)

        st.divider()

        # Data table with explanations
        st.markdown("### 📊 Full Data View")
        display_cols = [
            "sku_encoded",
            "date",
            "units_sold",
            "forecast",
            "inventory_current",
            "is_promotion",
            "explanation",
        ]
        display_cols = [c for c in display_cols if c in df_with_explanations.columns]
        st.dataframe(
            df_with_explanations[display_cols].head(100),
            use_container_width=True,
            height=400,
        )

    # =========================================================================
    # FOOTER
    # =========================================================================
    st.divider()
    data_mode_text = (
        "Database (Neo4j)" if data_source["mode"] == "database" else "Static Files"
    )
    st.markdown(
        f"""
        <div style="text-align: center; color: #888; padding: 1rem;">
            <small>
                🚀 DataStorm 2025 | Supply Chain Forecasting Dashboard<br>
                Data Mode: <strong>{data_mode_text}</strong> | SHAP Explainability: <strong>Enabled</strong>
            </small>
        </div>
        """,
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
