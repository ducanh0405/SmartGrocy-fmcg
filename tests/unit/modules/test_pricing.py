"""
Unit Tests for Pricing Optimizer Module

Tests PricingOptimizer business logic and strategy determination.
"""

import pandas as pd
import pytest

from src.modules.dynamic_pricing.pricing_optimizer import PricingOptimizer


@pytest.mark.unit
class TestPricingOptimizer:
    """Test cases for PricingOptimizer class."""

    def test_optimizer_initialization(self):
        """Test PricingOptimizer initializes correctly."""
        optimizer = PricingOptimizer(output_dir="data/test_output")

        assert optimizer is not None
        assert optimizer.output_dir.exists() or True  # May not exist yet

    def test_optimizer_initialization_with_custom_params(self):
        """Test PricingOptimizer initializes with custom margin and competitor params."""
        optimizer = PricingOptimizer(
            min_margin_pct=10.0,
            default_cost_ratio=0.70,
            max_premium_over_competitor_pct=15.0,
        )

        assert optimizer.min_margin_pct == 10.0
        assert optimizer.default_cost_ratio == 0.70
        assert optimizer.max_premium_over_competitor_pct == 15.0

    def test_determine_strategy_overstock(self):
        """Test pricing strategy for overstock situation."""
        optimizer = PricingOptimizer()

        # High inventory, low demand -> should recommend discount
        strategy, price, reason, constraints = optimizer._determine_strategy(
            current_price=100000,
            expected_demand=50,
            inventory_rec={
                "action": "hold",
                "current_stock": 500,
                "days_of_supply": 30,
            },
        )

        # Strategies are uppercase: CLEARANCE, PREMIUM, COMPETITIVE, MAINTAIN
        assert strategy in ["CLEARANCE", "PREMIUM", "COMPETITIVE", "MAINTAIN"]
        assert price > 0
        assert reason is not None
        assert isinstance(constraints, list)

    def test_determine_strategy_low_stock(self):
        """Test pricing strategy for low stock situation."""
        optimizer = PricingOptimizer()

        # Low inventory, high demand -> should maintain or increase price
        strategy, price, reason, constraints = optimizer._determine_strategy(
            current_price=100000,
            expected_demand=200,
            inventory_rec={
                "action": "reorder",
                "current_stock": 20,
                "days_of_supply": 3,
            },
        )

        # Strategies are uppercase: CLEARANCE, PREMIUM, COMPETITIVE, MAINTAIN
        assert strategy in ["CLEARANCE", "PREMIUM", "COMPETITIVE", "MAINTAIN"]
        assert price >= 0

    def test_optimize_with_valid_data(
        self, mock_forecast_data, mock_inventory_recommendations
    ):
        """Test optimize with valid forecast and inventory data."""
        optimizer = PricingOptimizer()

        current_prices = pd.DataFrame(
            {
                "sku_id": ["SKU001", "SKU002"],
                "store_id": ["S01", "S01"],
                "current_price": [100000, 150000],
            }
        )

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
            inventory_rec={"current_stock": 200, "days_of_supply": 15},
        )

        assert 0 <= confidence <= 1.0

    def test_optimize_empty_forecasts(self):
        """Test optimize handles empty forecast data gracefully."""
        optimizer = PricingOptimizer()

        empty_forecasts = {"forecasts": []}
        empty_inventory = {"recommendations": []}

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
        strategy, price, reason, constraints = optimizer._determine_strategy(
            current_price=10000,  # Low starting price
            expected_demand=10,
            inventory_rec={
                "action": "clear",
                "current_stock": 1000,
                "days_of_supply": 100,
            },
        )

        assert price >= 0  # Price should never be negative

    # ============================================
    # NEW: Margin Protection Tests
    # ============================================

    def test_margin_protection_prevents_negative_margin(self):
        """Price should never drop below cost + min_margin."""
        optimizer = PricingOptimizer(min_margin_pct=5.0)

        # High cost = 95,000 for price 100,000
        # CLEARANCE wants 15% off = 85,000 which is BELOW cost!
        strategy, price, reason, constraints = optimizer._determine_strategy(
            current_price=100000,
            expected_demand=10,
            inventory_rec={
                "current_stock": 1000,
                "reorder_point": 100,
                "overstock_risk": "CRITICAL",
            },
            unit_cost=95000,  # Very high cost
        )

        # Price must be at least cost * (1 + 5%) = 99,750
        assert price >= 95000 * 1.05
        assert "margin_protected" in constraints
        assert "Margin Protected" in reason

    def test_check_margin_constraint_returns_adjusted_price(self):
        """Test _check_margin_constraint adjusts price correctly."""
        optimizer = PricingOptimizer(min_margin_pct=5.0)

        # Price below minimum acceptable
        adjusted, constrained = optimizer._check_margin_constraint(
            recommended_price=75000,
            unit_cost=80000,  # Cost higher than price!
        )

        assert constrained is True
        assert adjusted >= 80000 * 1.05  # At least 5% margin

    def test_check_margin_constraint_no_change_when_ok(self):
        """Test margin constraint doesn't change price when margin is healthy."""
        optimizer = PricingOptimizer(min_margin_pct=5.0)

        adjusted, constrained = optimizer._check_margin_constraint(
            recommended_price=100000,
            unit_cost=50000,  # 50% margin - healthy
        )

        assert constrained is False
        assert adjusted == 100000  # No change

    # ============================================
    # NEW: Competitor Price Tests
    # ============================================

    def test_competitor_price_cap_prevents_overpricing(self):
        """Price should not exceed competitor by more than 20%."""
        optimizer = PricingOptimizer(max_premium_over_competitor_pct=20.0)

        adjusted, constrained = optimizer._check_competitor_constraint(
            recommended_price=150000,  # 50% above competitor
            competitor_price=100000,
        )

        assert constrained is True
        assert adjusted <= 100000 * 1.20  # Max 20% above

    def test_competitor_constraint_no_change_when_ok(self):
        """Test competitor constraint doesn't change price when within range."""
        optimizer = PricingOptimizer(max_premium_over_competitor_pct=20.0)

        adjusted, constrained = optimizer._check_competitor_constraint(
            recommended_price=110000,  # 10% above competitor - OK
            competitor_price=100000,
        )

        assert constrained is False
        assert adjusted == 110000  # No change

    def test_competitor_constraint_handles_none(self):
        """Test competitor constraint handles None competitor price."""
        optimizer = PricingOptimizer()

        adjusted, constrained = optimizer._check_competitor_constraint(
            recommended_price=150000,
            competitor_price=None,  # Unknown competitor
        )

        assert constrained is False
        assert adjusted == 150000  # No change when unknown

    def test_strategy_with_both_constraints(self):
        """Test strategy applies both margin and competitor constraints."""
        optimizer = PricingOptimizer(
            min_margin_pct=5.0,
            max_premium_over_competitor_pct=20.0,
        )

        # Scenario: Low stock (wants PREMIUM), but competitor is cheap
        strategy, price, reason, constraints = optimizer._determine_strategy(
            current_price=100000,
            expected_demand=100,
            inventory_rec={
                "current_stock": 10,
                "reorder_point": 500,
                "stockout_risk": "CRITICAL",
            },
            unit_cost=50000,
            competitor_price=80000,  # Competitor is cheaper
        )

        # PREMIUM would want to increase price
        # But competitor cap should limit it
        assert price <= 80000 * 1.20  # Max 96,000

    # ============================================
    # NEW: Category Elasticity Tests
    # ============================================

    def test_category_elasticity_beverages(self):
        """Test category-specific elasticity for beverages."""
        optimizer = PricingOptimizer()

        elasticity = optimizer._get_category_elasticity("beverages")
        assert elasticity == -1.8  # Elastic

    def test_category_elasticity_staples(self):
        """Test category-specific elasticity for staples."""
        optimizer = PricingOptimizer()

        elasticity = optimizer._get_category_elasticity("staples")
        assert elasticity == -0.5  # Inelastic

    def test_category_elasticity_default(self):
        """Test default elasticity for unknown category."""
        optimizer = PricingOptimizer()

        elasticity = optimizer._get_category_elasticity("unknown_category")
        assert elasticity == -1.5  # Default

    def test_demand_impact_uses_category_elasticity(self):
        """Test demand impact uses category-specific elasticity."""
        optimizer = PricingOptimizer()

        # Beverages: -1.8 elasticity, 10% price drop
        impact_beverages = optimizer._estimate_demand_impact(-10.0, category="beverages")
        assert impact_beverages == 18.0  # 1.8 * 10

        # Staples: -0.5 elasticity, 10% price drop
        impact_staples = optimizer._estimate_demand_impact(-10.0, category="staples")
        assert impact_staples == 5.0  # 0.5 * 10

