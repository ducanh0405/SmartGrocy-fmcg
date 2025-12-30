"""
Graph Visualization Module

Provides network visualization of supply chain relationships
using streamlit-agraph.
"""
import streamlit as st
import pandas as pd
from typing import Optional

try:
    from streamlit_agraph import agraph, Node, Edge, Config

    AGRAPH_AVAILABLE = True
except ImportError:
    AGRAPH_AVAILABLE = False


def render_cross_sell_graph(cross_sell_df: pd.DataFrame, max_nodes: int = 30) -> None:
    """
    Render cross-sell relationship graph.

    Args:
        cross_sell_df: DataFrame with cross-sell data
        max_nodes: Maximum nodes to display
    """
    if not AGRAPH_AVAILABLE:
        st.warning(
            "⚠️ Graph visualization requires `streamlit-agraph`. "
            "Install with: `pip install streamlit-agraph`"
        )
        _render_fallback_table(cross_sell_df, "Cross-Sell Recommendations")
        return

    if cross_sell_df.empty:
        st.info("📊 No cross-sell data available")
        return

    # Convert DataFrame to nodes and edges
    nodes, edges = _df_to_graph(cross_sell_df, max_nodes)

    if not nodes:
        st.info("📊 No relationships to display")
        return

    # Configure graph
    config = Config(
        width=700,
        height=500,
        directed=False,
        physics=True,
        hierarchical=False,
        nodeHighlightBehavior=True,
        highlightColor="#F7A7A6",
        collapsible=True,
        node={"labelProperty": "label"},
        link={"labelProperty": "label", "renderLabel": True},
    )

    st.subheader("🔗 Cross-Sell Network")
    agraph(nodes=nodes, edges=edges, config=config)


def render_store_clusters(similarity_df: pd.DataFrame, max_nodes: int = 25) -> None:
    """
    Render store similarity cluster graph.

    Args:
        similarity_df: DataFrame with store similarity data
        max_nodes: Maximum nodes to display
    """
    if not AGRAPH_AVAILABLE:
        _render_fallback_table(similarity_df, "Store Similarity")
        return

    if similarity_df.empty:
        st.info("📊 No store similarity data available")
        return

    nodes = []
    edges = []
    seen_stores = set()

    for _, row in similarity_df.head(max_nodes // 2).iterrows():
        store1 = row.get("store1_id", "")
        store2 = row.get("store2_id", "")
        similarity = row.get("similarity", 0.5)

        if store1 and store1 not in seen_stores:
            nodes.append(Node(id=store1, label=store1, size=25, color="#4CAF50"))
            seen_stores.add(store1)

        if store2 and store2 not in seen_stores:
            nodes.append(Node(id=store2, label=store2, size=25, color="#4CAF50"))
            seen_stores.add(store2)

        if store1 and store2:
            edges.append(
                Edge(
                    source=store1,
                    target=store2,
                    label=f"{similarity:.0%}",
                    width=similarity * 3,
                )
            )

    if not nodes:
        st.info("📊 No store clusters to display")
        return

    config = Config(
        width=700, height=400, directed=False, physics=True, hierarchical=False
    )

    st.subheader("🏪 Store Similarity Clusters")
    agraph(nodes=nodes, edges=edges, config=config)


def _df_to_graph(df: pd.DataFrame, max_nodes: int) -> tuple:
    """Convert cross-sell DataFrame to nodes and edges."""
    nodes = []
    edges = []
    seen_products = set()

    for _, row in df.head(max_nodes).iterrows():
        prod1 = row.get("product1_sku", "")
        prod1_name = row.get("product1_name", prod1)
        prod2 = row.get("product2_sku", "")
        prod2_name = row.get("product2_name", prod2)
        strength = row.get("cross_sell_strength", 0.5)

        if prod1 and prod1 not in seen_products:
            nodes.append(
                Node(
                    id=prod1,
                    label=prod1_name[:20],  # Truncate long names
                    size=20 + strength * 30,
                    color="#2196F3",
                )
            )
            seen_products.add(prod1)

        if prod2 and prod2 not in seen_products:
            nodes.append(
                Node(
                    id=prod2,
                    label=prod2_name[:20],
                    size=20 + strength * 30,
                    color="#2196F3",
                )
            )
            seen_products.add(prod2)

        if prod1 and prod2:
            edges.append(
                Edge(
                    source=prod1,
                    target=prod2,
                    label=f"{strength:.0%}",
                    width=strength * 5,
                )
            )

    return nodes, edges


def _render_fallback_table(df: pd.DataFrame, title: str) -> None:
    """Render table as fallback when agraph not available."""
    st.subheader(f"📋 {title} (Table View)")
    if not df.empty:
        st.dataframe(df.head(20), use_container_width=True)
    else:
        st.info("No data available")
