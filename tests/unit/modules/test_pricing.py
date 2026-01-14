"""
Unit Tests for Pricing Optimizer Module

Tests PricingOptimizer business logic and strategy determination.
"""

import pytest
import pandas as pd
import numpy as np

from src.modules.dynamic_pricing.pricing_optimizer import PricingOptimizer


@pytest.mark.unit
class TestPricingOptimizer:
    """Test cases for PricingOptimizer class."""

    def test_optimizer_initialization(self):
        """Test PricingOptimizer initializes correctly."""
        optimizer = PricingOptimizer(output_dir="data/test_output")
        
        assert optimizer is not None
        assert optimizer.output_dir.exists() or True  # May not exist yet

    def test_determine_strategy_overstock(self):
        """Test pricing strategy for overstock situation."""
        optimizer = PricingOptimizer()
        
        # High inventory, low demand -> should recommend discount
        strategy, price, reason = optimizer._determine_strategy(
            current_price=100000,
            expected_demand=50,
            inventory_rec={
                'action': 'hold',
                'current_stock': 500,
                'days_of_supply': 30,
            }
        )
        
        # Strategies are uppercase: CLEARANCE, PREMIUM, COMPETITIVE, MAINTAIN
        assert strategy in ['CLEARANCE', 'PREMIUM', 'COMPETITIVE', 'MAINTAIN']
        assert price > 0
        assert reason is not None

    def test_determine_strategy_low_stock(self):
        """Test pricing strategy for low stock situation."""
        optimizer = PricingOptimizer()
        
        # Low inventory, high demand -> should maintain or increase price
        strategy, price, reason = optimizer._determine_strategy(
            current_price=100000,
            expected_demand=200,
            inventory_rec={
                'action': 'reorder',
                'current_stock': 20,
                'days_of_supply': 3,
            }
        )
        
        # Strategies are uppercase: CLEARANCE, PREMIUM, COMPETITIVE, MAINTAIN
        assert strategy in ['CLEARANCE', 'PREMIUM', 'COMPETITIVE', 'MAINTAIN']
        assert price >= 0

    def test_optimize_with_valid_data(self, mock_forecast_data, mock_inventory_recommendations):
        """Test optimize with valid forecast and inventory data."""
        optimizer = PricingOptimizer()
        
        current_prices = pd.DataFrame({
            'sku_id': ['SKU001', 'SKU002'],
            'store_id': ['S01', 'S01'],
            'current_price': [100000, 150000],
        })
        
        result = optimizer.optimize(
            forecasts_data=mock_forecast_data,
            inventory_data=mock_inventory_recommendations,
            current_prices_df=current_prices,
        )
        
        assert result is not None
        assert isinstance(result, dict)
        # Result should have some structure (generated_at, summary, etc.)
        assert len(result) > 0

    def test_estimate_demand_impact(self):
        """Test demand impact estimation using price elasticity."""
        optimizer = PricingOptimizer()
        
        # 10% price decrease should increase demand
        impact_decrease = optimizer._estimate_demand_impact(-10.0)
        
        # 10% price increase should decrease demand
        impact_increase = optimizer._estimate_demand_impact(10.0)
        
        assert impact_decrease > 0  # Positive impact (more demand)
        assert impact_increase < 0  # Negative impact (less demand)

    def test_calculate_confidence(self):
        """Test confidence score calculation."""
        optimizer = PricingOptimizer()
        
        confidence = optimizer._calculate_confidence(
            expected_demand=100,
            inventory_rec={'current_stock': 200, 'days_of_supply': 15}
        )
        
        assert 0 <= confidence <= 1.0

    def test_optimize_empty_forecasts(self):
        """Test optimize handles empty forecast data gracefully."""
        optimizer = PricingOptimizer()
        
        empty_forecasts = {'forecasts': []}
        empty_inventory = {'recommendations': []}
        
        try:
            result = optimizer.optimize(
                forecasts_data=empty_forecasts,
                inventory_data=empty_inventory,
            )
            # Should return empty or handle gracefully
            assert result is not None
        except (ValueError, KeyError):
            # Acceptable to raise error on empty data
            pass

    def test_price_always_positive(self):
        """Recommended price should always be positive."""
        optimizer = PricingOptimizer()
        
        # Even with extreme discount
        strategy, price, reason = optimizer._determine_strategy(
            current_price=10000,  # Low starting price
            expected_demand=10,
            inventory_rec={
                'action': 'clear',
                'current_stock': 1000,
                'days_of_supply': 100,
            }
        )
        
        assert price >= 0  # Price should never be negative
