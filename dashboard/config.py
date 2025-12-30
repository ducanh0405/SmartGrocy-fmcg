"""
DataStorm Dashboard Configuration - Enhanced Version

Supports:
- Static file mode (default for demo)
- Database mode (Neo4j + PostgreSQL)
- Environment variable configuration
"""
from pathlib import Path
import os
from typing import Optional

try:
    from dotenv import load_dotenv

    # Load .env from project root
    PROJECT_ROOT = Path(__file__).parent.parent
    load_dotenv(PROJECT_ROOT / ".env")
except ImportError:
    pass

# ============================================================================
# PATH CONFIGURATION
# ============================================================================
PROJECT_ROOT = Path(__file__).parent.parent
DATA_ROOT = PROJECT_ROOT / "data"
MODELS_ROOT = PROJECT_ROOT / "models"

# Data paths
PATHS = {
    "features": DATA_ROOT / "3_features" / "final_selected_features.parquet",
    "analytics_dir": DATA_ROOT / "4_analytics" / "neo4j_core",
    "cross_sell": DATA_ROOT
    / "4_analytics"
    / "neo4j_core"
    / "cross_sell_recommendations.csv",
    "store_similarity": DATA_ROOT
    / "4_analytics"
    / "neo4j_core"
    / "store_similarity_clusters.csv",
    "inventory_transfer": DATA_ROOT
    / "4_analytics"
    / "neo4j_core"
    / "inventory_transfer_opportunities.csv",
    "location_summary": DATA_ROOT
    / "4_analytics"
    / "neo4j_core"
    / "location_inventory_summary.csv",
    "shap_values": MODELS_ROOT / "shap_importance.parquet",
    "model_artifacts": MODELS_ROOT,
}

# ============================================================================
# DATABASE CONFIGURATION
# ============================================================================
DATABASE_CONFIG = {
    # Neo4j
    "neo4j_uri": os.getenv("NEO4J_URI", "bolt://localhost:7687"),
    "neo4j_user": os.getenv("NEO4J_USER", "neo4j"),
    "neo4j_password": os.getenv("NEO4J_PASSWORD", ""),
    "neo4j_database": os.getenv("NEO4J_DATABASE", "neo4j"),
    # PostgreSQL (optional)
    "postgres_host": os.getenv("POSTGRES_HOST", "localhost"),
    "postgres_port": int(os.getenv("POSTGRES_PORT", "5432")),
    "postgres_user": os.getenv("POSTGRES_USER", "postgres"),
    "postgres_password": os.getenv("POSTGRES_PASSWORD", ""),
    "postgres_database": os.getenv("POSTGRES_DATABASE", "fmcg_sales"),
}

# ============================================================================
# DASHBOARD SETTINGS
# ============================================================================
SETTINGS = {
    "page_title": "🚀 DataStorm Supply Chain Dashboard",
    "page_icon": "📊",
    "layout": "wide",
    "default_top_n": 50,
    "chart_height": 400,
    "cache_ttl": 3600,  # 1 hour
    # Data source mode: "static" or "database"
    "data_mode": os.getenv("DASHBOARD_DATA_MODE", "static"),
    # Enable SHAP-based explainability if available
    "enable_shap_explainability": True,
}

# ============================================================================
# EXPLAINABILITY THRESHOLDS (Business Rules)
# ============================================================================
THRESHOLDS = {
    "stockout_warning_ratio": 1.2,  # forecast > 1.2 * inventory
    "high_variance_cv": 0.5,  # coefficient of variation > 50%
    "promotion_boost_pct": 20,  # expected boost from promotion
    "demand_surge_threshold": 1.5,  # 50% increase indicates surge
    "low_stock_days": 7,  # days of inventory remaining warning
    "cross_sell_min_confidence": 0.3,  # minimum confidence for cross-sell
}

# ============================================================================
# SHAP EXPLAINABILITY CONFIG
# ============================================================================
SHAP_CONFIG = {
    # Top features to show in explanations
    "top_features_to_explain": 5,
    # Feature name mappings for Vietnamese translation
    "feature_translations": {
        "units_sold_lag_7": "Doanh số 7 ngày trước",
        "units_sold_lag_14": "Doanh số 14 ngày trước",
        "units_sold_rolling_mean_7": "TB trượt 7 ngày",
        "units_sold_rolling_mean_14": "TB trượt 14 ngày",
        "units_sold_rolling_std_7": "Độ lệch chuẩn 7 ngày",
        "is_weekend": "Cuối tuần",
        "is_holiday": "Ngày lễ",
        "is_promotion": "Đang khuyến mãi",
        "discount_pct": "Phần trăm giảm giá",
        "price": "Giá bán",
        "day_of_week": "Ngày trong tuần",
        "month": "Tháng",
        "temperature": "Nhiệt độ",
        "inventory_level": "Mức tồn kho",
        "category_avg_sales": "TB ngành hàng",
        "store_avg_sales": "TB cửa hàng",
    },
}


def get_database_connection_string() -> Optional[str]:
    """Get database connection string if credentials available."""
    if not DATABASE_CONFIG["neo4j_password"]:
        return None
    return f"{DATABASE_CONFIG['neo4j_uri']}"


def is_database_mode() -> bool:
    """Check if database mode is enabled and credentials available."""
    return (
        SETTINGS["data_mode"] == "database" and DATABASE_CONFIG["neo4j_password"] != ""
    )
