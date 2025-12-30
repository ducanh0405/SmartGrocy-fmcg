"""
UI Components: Sidebar
"""
import streamlit as st
from typing import Tuple, Optional, List
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import SETTINGS


def render_sidebar(
    available_skus: List[str], default_top_n: int = 50
) -> Tuple[int, Optional[str]]:
    """
    Render sidebar with filters.

    Args:
        available_skus: List of available SKU codes
        default_top_n: Default number of top SKUs

    Returns:
        Tuple of (top_n selection, selected SKU or None)
    """
    st.sidebar.header("🔧 Filters")

    # View mode selector
    view_mode = st.sidebar.radio(
        "View Mode",
        ["Top SKUs", "Search SKU"],
        help="Choose to view top N SKUs or search for specific SKU",
    )

    selected_sku = None
    top_n = default_top_n

    if view_mode == "Top SKUs":
        top_n = st.sidebar.slider(
            "Number of SKUs",
            min_value=10,
            max_value=100,
            value=default_top_n,
            step=10,
            help="Select top N SKUs by variance",
        )
    else:
        # Search mode
        if available_skus:
            selected_sku = st.sidebar.selectbox(
                "Search SKU",
                options=[""] + available_skus,
                help="Type or select a specific SKU code",
            )
            if not selected_sku:
                selected_sku = None
        else:
            st.sidebar.info("📝 No SKUs available for search")

    st.sidebar.divider()

    # Data source info (dynamic based on config)
    st.sidebar.subheader("📊 Data Source")
    mode_text = "Database" if SETTINGS["data_mode"] == "database" else "Static Files"
    st.sidebar.info(
        f"**Mode:** {mode_text}\n\n"
        "Dashboard đang sử dụng dữ liệu đã xử lý, "
        "đảm bảo tốc độ nhanh và ổn định."
    )

    return top_n, selected_sku
