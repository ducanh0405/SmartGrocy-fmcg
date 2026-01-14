"""
Pytest Shared Fixtures for DataStorm Tests

Contains reusable test fixtures (mock data) for unit and integration tests.
"""

import pytest
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from unittest.mock import MagicMock, patch


# =============================================================================
# FIXTURES: Mock Inventory Data
# =============================================================================


@pytest.fixture
def mock_inventory_data():
    """Create mock inventory data for EOQ/ABC tests."""
    return pd.DataFrame(
        {
            "sku_id": ["SKU001", "SKU002", "SKU003"],
            "annual_demand": [1000, 5000, 200],
            "unit_cost": [100000, 50000, 500000],  # VND
            "holding_cost_pct": [0.25, 0.25, 0.25],
            "ordering_cost": [50000, 50000, 50000],  # VND per order
        }
    )


@pytest.fixture
def mock_sales_data():
    """Create mock sales data for ABC analysis."""
    np.random.seed(42)
    return pd.DataFrame(
        {
            "sku_id": [f"SKU{i:03d}" for i in range(1, 101)],
            "gross_sales": np.random.exponential(
                1000000, 100
            ),  # Pareto-like distribution
        }
    )


# =============================================================================
# FIXTURES: Mock Forecast Data
# =============================================================================


@pytest.fixture
def mock_forecast_data():
    """Create mock forecast data for pricing tests."""
    return {
        "forecasts": [
            {
                "sku_id": "SKU001",
                "store_id": "S01",
                "expected_demand": 100,
                "confidence": 0.85,
            },
            {
                "sku_id": "SKU002",
                "store_id": "S01",
                "expected_demand": 250,
                "confidence": 0.90,
            },
        ],
        "generated_at": datetime.now().isoformat(),
    }


@pytest.fixture
def mock_inventory_recommendations():
    """Create mock inventory recommendations for pricing tests."""
    return {
        "recommendations": [
            {
                "sku_id": "SKU001",
                "store_id": "S01",
                "action": "reorder",
                "reorder_quantity": 150,
                "current_stock": 50,
                "days_of_supply": 5,
            },
            {
                "sku_id": "SKU002",
                "store_id": "S01",
                "action": "hold",
                "current_stock": 500,
                "days_of_supply": 20,
            },
        ]
    }


# =============================================================================
# FIXTURES: Mock Time Series Data (for Feature Engineering)
# =============================================================================


@pytest.fixture
def mock_timeseries_data():
    """Create mock time series data for temporal feature tests."""
    np.random.seed(42)
    dates = pd.date_range("2024-01-01", "2024-01-31", freq="D")

    data = []
    for store_id in ["S01", "S02"]:
        for sku_id in ["SKU001", "SKU002"]:
            for date in dates:
                data.append(
                    {
                        "date": date,
                        "store_id": store_id,
                        "sku_id": sku_id,
                        "units_sold": np.random.poisson(50),
                        "unit_price": np.random.uniform(10000, 50000),
                    }
                )

    return pd.DataFrame(data)


@pytest.fixture
def mock_simple_timeseries():
    """Create simple time series for lag feature leakage test."""
    return pd.DataFrame(
        {
            "date": pd.to_datetime(
                ["2024-01-01", "2024-01-02", "2024-01-03", "2024-01-04", "2024-01-05"]
            ),
            "store_id": ["S01"] * 5,
            "sku_id": ["SKU001"] * 5,
            "units_sold": [10, 20, 30, 40, 50],
        }
    )


# =============================================================================
# FIXTURES: Mock LLM Responses
# =============================================================================


@pytest.fixture
def mock_gemini_response():
    """Create mock Gemini API response."""
    mock_response = MagicMock()
    mock_response.text = """
    **Executive Summary**: High demand detected for SKU001.
    
    **Key Findings**:
    - Risk level: Medium
    - Recommended action: Increase stock by 20%
    
    **Recommendations**:
    1. Monitor closely over next 7 days
    2. Consider promotional pricing
    """
    return mock_response


# =============================================================================
# FIXTURES: Pytest Markers Configuration
# =============================================================================


def pytest_configure(config):
    """Configure custom pytest markers."""
    config.addinivalue_line("markers", "unit: marks tests as unit tests (fast)")
    config.addinivalue_line(
        "markers", "integration: marks tests as integration tests (slow)"
    )
    config.addinivalue_line("markers", "llm: marks tests that mock LLM calls")
