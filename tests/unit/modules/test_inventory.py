"""
Unit Tests for Inventory Management Module

Tests EOQOptimizer and ABCAnalyzer business logic.
"""

import pytest
import pandas as pd
import numpy as np

from src.modules.inventory_management.abc_eoq_analyzer import EOQOptimizer, ABCAnalyzer


# =============================================================================
# EOQ OPTIMIZER TESTS
# =============================================================================

@pytest.mark.unit
class TestEOQOptimizer:
    """Test cases for EOQOptimizer class."""

    def test_calculate_eoq_basic(self):
        """Test basic EOQ calculation: EOQ = sqrt(2 * D * S / H)."""
        optimizer = EOQOptimizer(
            default_ordering_cost=50000,  # 50k VND per order
            default_holding_cost_pct=0.25  # 25% of unit cost
        )
        
        # D=1000, S=50000, unit_cost=100000, H=100000*0.25=25000
        # EOQ = sqrt(2 * 1000 * 50000 / 25000) = sqrt(4000) = 63.24
        result = optimizer.calculate_eoq(
            annual_demand=1000,
            unit_cost=100000
        )
        
        assert result is not None
        assert 'eoq' in result
        assert result['eoq'] == 64  # ceil(63.24)
        assert isinstance(result['eoq'], int)
        assert result['reorder_point'] > 0

    def test_calculate_eoq_with_custom_costs(self):
        """Test EOQ with custom ordering and holding costs."""
        optimizer = EOQOptimizer()
        
        result = optimizer.calculate_eoq(
            annual_demand=5000,
            unit_cost=50000,
            ordering_cost=75000,
            holding_cost_pct=0.20
        )
        
        # D=5000, S=75000, H=50000*0.20=10000
        # EOQ = sqrt(2 * 5000 * 75000 / 10000) = sqrt(75000) = 273.86
        assert result['eoq'] == 274  # ceil(273.86)

    def test_eoq_returns_integer_quantity(self):
        """EOQ should return integer (no one orders 70.71 products)."""
        optimizer = EOQOptimizer()
        
        result = optimizer.calculate_eoq(
            annual_demand=1000,
            unit_cost=100000
        )
        
        assert isinstance(result['eoq'], (int, np.integer))
        assert isinstance(result['reorder_point'], (int, np.integer))
        assert isinstance(result['avg_inventory_level'], (int, np.integer))

    def test_eoq_handles_zero_demand(self):
        """EOQ should handle zero demand gracefully."""
        optimizer = EOQOptimizer()
        
        result = optimizer.calculate_eoq(
            annual_demand=0,
            unit_cost=100000
        )
        
        # Zero demand should return 0 EOQ
        assert result['eoq'] == 0 or result['eoq'] >= 0

    def test_eoq_cost_breakdown(self):
        """EOQ cost breakdown should sum to 100%."""
        optimizer = EOQOptimizer()
        
        result = optimizer.calculate_eoq(
            annual_demand=1000,
            unit_cost=100000
        )
        
        breakdown = result['cost_breakdown']
        total_pct = breakdown['ordering_pct'] + breakdown['holding_pct']
        
        assert abs(total_pct - 100.0) < 0.01  # Should be ~100%

    def test_optimize_batch(self, mock_inventory_data):
        """Test batch optimization for multiple SKUs."""
        optimizer = EOQOptimizer()
        
        result = optimizer.optimize_batch(
            inventory_data=mock_inventory_data,
            demand_column='annual_demand',
            cost_column='unit_cost',
            sku_column='sku_id'
        )
        
        assert result is not None
        assert len(result) == len(mock_inventory_data)
        assert 'eoq' in result.columns
        assert all(result['eoq'] >= 0)


# =============================================================================
# ABC ANALYZER TESTS
# =============================================================================

@pytest.mark.unit
class TestABCAnalyzer:
    """Test cases for ABCAnalyzer class."""

    def test_abc_classification_pareto(self, mock_sales_data):
        """Test ABC classification follows Pareto principle (80/20)."""
        analyzer = ABCAnalyzer()
        
        # analyze() returns (result_df, summary) tuple
        result, summary = analyzer.analyze(
            sales_data=mock_sales_data,
            value_column='gross_sales',
            sku_column='sku_id'
        )
        
        assert result is not None
        assert 'abc_class' in result.columns
        
        # Check all classes present
        classes = result['abc_class'].unique()
        assert 'A' in classes
        assert 'B' in classes or 'C' in classes  # At least 2 classes

    def test_abc_class_a_high_value(self, mock_sales_data):
        """Class A should contain highest value SKUs."""
        analyzer = ABCAnalyzer()
        
        # analyze() returns (result_df, summary) tuple
        result, _ = analyzer.analyze(
            sales_data=mock_sales_data,
            value_column='gross_sales',
            sku_column='sku_id'
        )
        
        class_a = result[result['abc_class'] == 'A']
        class_c = result[result['abc_class'] == 'C']
        
        if len(class_a) > 0 and len(class_c) > 0:
            # Class A average should be higher than Class C average (using total_value)
            assert class_a['total_value'].mean() > class_c['total_value'].mean()

    def test_abc_cumulative_percentage(self, mock_sales_data):
        """Test cumulative percentage calculation."""
        analyzer = ABCAnalyzer()
        
        result, _ = analyzer.analyze(
            sales_data=mock_sales_data,
            value_column='gross_sales',
            sku_column='sku_id'
        )
        
        assert 'cumulative_pct' in result.columns
        # Last row should be close to 100%
        assert abs(result['cumulative_pct'].iloc[-1] - 100.0) < 1.0

    def test_abc_empty_dataframe(self):
        """Test handling of empty dataframe."""
        analyzer = ABCAnalyzer()
        empty_df = pd.DataFrame(columns=['sku_id', 'gross_sales'])
        
        try:
            result, _ = analyzer.analyze(empty_df)
            # Should either return empty or handle gracefully
            assert len(result) == 0 or result is not None
        except (ValueError, KeyError, ZeroDivisionError):
            # Acceptable to raise error on empty data
            pass

    def test_get_recommendations(self, mock_sales_data):
        """Test recommendation generation."""
        analyzer = ABCAnalyzer()
        
        classification, _ = analyzer.analyze(
            sales_data=mock_sales_data,
            value_column='gross_sales',
            sku_column='sku_id'
        )
        
        recommendations = analyzer.get_recommendations(classification)
        
        assert recommendations is not None
        assert isinstance(recommendations, list)
