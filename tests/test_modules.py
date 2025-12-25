"""
Unit Tests for Business Logic Modules
=====================================

Comprehensive test suite for demand optimizer, inventory manager, and metrics validator.
Tests cover core functionality, edge cases, and integration scenarios.

Run tests:
    python -m pytest tests/test_modules.py -v
    python -m pytest tests/test_modules.py -v --cov=src.modules --cov-report=html
"""

import pytest
import numpy as np
import pandas as pd
import json
from pathlib import Path
from unittest.mock import Mock, patch

# Import modules under test
from src.modules.demand_optimizer import DemandOptimizer, OptimizationResult
from src.modules.inventory_manager import InventoryManager, InventoryMetrics, RiskLevel
from src.modules.metrics_validator import MetricsValidator


class TestDemandOptimizer:
    """Test cases for DemandOptimizer class."""

    @pytest.fixture
    def optimizer(self):
        """Create a DemandOptimizer instance for testing."""
        return DemandOptimizer(max_inventory_days=7, min_order_quantity=10)

    def test_initialization(self, optimizer):
        """Test optimizer initialization with custom parameters."""
        assert optimizer.constraints.max_inventory_days == 7
        assert optimizer.constraints.min_order_quantity == 10
        assert optimizer.constraints.safety_stock_multiplier == 1.5

    def test_extract_forecast_values_dataframe(self, optimizer):
        """Test forecast value extraction from DataFrame."""
        df = pd.DataFrame({'prediction': [100, 110, 95], 'other_col': [1, 2, 3]})
        values = optimizer._extract_forecast_values(df)
        np.testing.assert_array_equal(values, [100, 110, 95])

    def test_extract_forecast_values_dict(self, optimizer):
        """Test forecast value extraction from dictionary."""
        forecast_dict = {'predictions': [100, 110, 95]}
        values = optimizer._extract_forecast_values(forecast_dict)
        np.testing.assert_array_equal(values, [100, 110, 95])

    def test_calculate_confidence_high(self, optimizer):
        """Test confidence calculation with stable forecasts."""
        forecasts = {'predictions': [100, 101, 99, 100, 100]}
        confidence = optimizer._calculate_confidence(forecasts)
        assert confidence > 0.8  # High confidence for stable predictions

    def test_calculate_confidence_low(self, optimizer):
        """Test confidence calculation with volatile forecasts."""
        forecasts = {'predictions': [50, 150, 75, 125, 100]}
        confidence = optimizer._calculate_confidence(forecasts)
        assert confidence < 0.7  # Lower confidence for volatile predictions

    def test_calculate_risk_low_inventory(self, optimizer):
        """Test risk calculation with low inventory levels."""
        forecast_values = np.array([100, 100, 100])
        current_inventory = {'current_stock': 20}  # Low inventory
        risk = optimizer._calculate_risk(forecast_values, current_inventory, None)
        assert risk > 0.3  # Should indicate moderate to high risk

    def test_calculate_order_quantity_basic(self, optimizer):
        """Test basic order quantity calculation."""
        avg_demand = 100
        constraints = optimizer.constraints
        order_qty = optimizer._calculate_order_quantity(avg_demand, None, constraints)
        expected = avg_demand * constraints.max_inventory_days
        assert order_qty == expected

    def test_calculate_order_quantity_with_inventory(self, optimizer):
        """Test order quantity with current inventory consideration."""
        avg_demand = 100
        current_inventory = {'current_stock': 300}
        constraints = optimizer.constraints
        order_qty = optimizer._calculate_order_quantity(avg_demand, current_inventory, constraints)
        # Should account for current inventory
        assert order_qty >= constraints.min_order_quantity

    def test_determine_status_approved(self, optimizer):
        """Test status determination for approved optimization."""
        confidence = 0.9
        risk_score = 0.2
        order_quantity = 500
        constraints = optimizer.constraints

        status, recommendations = optimizer._determine_status_and_recommendations(
            confidence, risk_score, order_quantity, constraints
        )

        assert status == "APPROVED"
        assert len(recommendations) > 0

    def test_determine_status_review_needed(self, optimizer):
        """Test status determination requiring review."""
        confidence = 0.5  # Low confidence
        risk_score = 0.8  # High risk
        order_quantity = 500
        constraints = optimizer.constraints

        status, recommendations = optimizer._determine_status_and_recommendations(
            confidence, risk_score, order_quantity, constraints
        )

        assert status == "REVIEW_NEEDED"
        assert any("confidence" in rec.lower() for rec in recommendations)

    def test_optimize_complete_workflow(self, optimizer):
        """Test complete optimization workflow."""
        forecasts = pd.DataFrame({
            'prediction': [100, 105, 95],
            'y_lower': [90, 95, 85],
            'y_upper': [110, 115, 105]
        })

        result = optimizer.optimize(forecasts)

        assert isinstance(result, OptimizationResult)
        assert isinstance(result.optimized_demand, (int, float))
        assert isinstance(result.order_quantity, (int, float))
        assert 0 <= result.confidence_level <= 1
        assert 0 <= result.risk_score <= 1
        assert result.status in ["APPROVED", "REVIEW_NEEDED"]
        assert isinstance(result.recommendations, list)

    def test_batch_optimize(self, optimizer):
        """Test batch optimization across multiple products."""
        forecast_data = pd.DataFrame({
            'store_id': ['S1', 'S1', 'S2', 'S2'],
            'sku_id': ['P1', 'P2', 'P1', 'P2'],
            'prediction': [100, 150, 80, 120]
        })

        result_df = optimizer.batch_optimize(forecast_data)

        assert len(result_df) == 4  # One row per unique group
        assert 'optimized_demand' in result_df.columns
        assert 'order_quantity' in result_df.columns
        assert 'confidence_level' in result_df.columns
        assert 'status' in result_df.columns


class TestInventoryManager:
    """Test cases for InventoryManager class."""

    @pytest.fixture
    def manager(self):
        """Create an InventoryManager instance for testing."""
        return InventoryManager(
            lead_time_days=7,
            holding_cost_pct=0.15,
            shortage_cost_pct=0.30
        )

    def test_initialization(self, manager):
        """Test manager initialization with parameters."""
        assert manager.lead_time_days == 7
        assert manager.holding_cost_pct == 0.15
        assert manager.shortage_cost_pct == 0.30

    def test_calculate_reorder_point(self, manager):
        """Test reorder point calculation."""
        avg_demand = 100
        demand_std = 20

        reorder_point = manager._calculate_reorder_point(avg_demand, demand_std)

        # Should be lead time demand + safety stock
        lead_time_demand = avg_demand * manager.lead_time_days
        expected_min = lead_time_demand  # At least lead time demand
        assert reorder_point >= expected_min
        assert reorder_point > 0

    def test_calculate_safety_stock(self, manager):
        """Test safety stock calculation."""
        avg_demand = 100
        demand_std = 20

        safety_stock = manager._calculate_safety_stock(avg_demand, demand_std)

        # Should be positive and reasonable
        assert safety_stock > 0
        assert safety_stock < avg_demand * manager.lead_time_days  # Sanity check

    def test_calculate_eoq(self, manager):
        """Test Economic Order Quantity calculation."""
        annual_demand = 365 * 100  # 100 units per day
        unit_cost = 5.0

        eoq = manager._calculate_eoq(annual_demand, unit_cost)

        assert eoq > 0
        # EOQ formula: sqrt(2 * annual_demand * ordering_cost / holding_cost)
        ordering_cost = manager.ordering_cost_per_order
        holding_cost = unit_cost * manager.holding_cost_pct
        expected_eoq = np.sqrt((2 * annual_demand * ordering_cost) / holding_cost)
        assert abs(eoq - expected_eoq) < 0.01

    def test_calculate_stockout_risk_high(self, manager):
        """Test stockout risk with low inventory."""
        current_inventory = 50
        reorder_point = 200
        avg_demand = 100

        risk = manager._calculate_stockout_risk(current_inventory, reorder_point, avg_demand)
        assert risk > 0.5  # High risk when inventory < reorder point

    def test_calculate_stockout_risk_low(self, manager):
        """Test stockout risk with adequate inventory."""
        current_inventory = 300
        reorder_point = 200
        avg_demand = 100

        risk = manager._calculate_stockout_risk(current_inventory, reorder_point, avg_demand)
        assert risk < 0.5  # Lower risk when inventory > reorder point

    def test_calculate_overstock_risk(self, manager):
        """Test overstock risk calculation."""
        current_inventory = 1500
        eoq = 500

        risk = manager._calculate_overstock_risk(current_inventory, eoq, 100)
        assert risk > 0  # Should have some overstock risk

    def test_estimate_spoilage_risk(self, manager):
        """Test spoilage risk estimation."""
        days_stock = 25
        shelf_life_days = 30

        risk = manager._estimate_spoilage_risk(days_stock, shelf_life_days)
        assert 0 <= risk <= 1

        # High risk when approaching shelf life
        assert risk > 0.1

    def test_classify_risk_level_critical(self, manager):
        """Test risk level classification for critical risk."""
        stockout_risk = 0.9
        overstock_risk = 0.1
        spoilage_risk = 0.1

        risk_level = manager._classify_risk_level(stockout_risk, overstock_risk, spoilage_risk)
        assert risk_level == RiskLevel.CRITICAL

    def test_classify_risk_level_low(self, manager):
        """Test risk level classification for low risk."""
        stockout_risk = 0.1
        overstock_risk = 0.1
        spoilage_risk = 0.1

        risk_level = manager._classify_risk_level(stockout_risk, overstock_risk, spoilage_risk)
        assert risk_level == RiskLevel.LOW

    def test_calculate_metrics_complete(self, manager):
        """Test complete metrics calculation."""
        metrics = manager.calculate_metrics(
            demand_forecast=100,
            current_inventory=500,
            unit_cost=5.0,
            shelf_life_days=30
        )

        assert isinstance(metrics, InventoryMetrics)
        assert metrics.reorder_point > 0
        assert metrics.safety_stock > 0
        assert metrics.eoq > 0
        assert metrics.inventory_turnover > 0
        assert 0 <= metrics.stockout_risk <= 1
        assert 0 <= metrics.overstock_risk <= 1
        assert 0 <= metrics.spoilage_risk <= 1
        assert metrics.total_inventory_cost > 0
        assert isinstance(metrics.risk_level, RiskLevel)

    def test_recommend_action_critical_stockout(self, manager):
        """Test action recommendations for critical stockout risk."""
        metrics = InventoryMetrics(
            reorder_point=200,
            safety_stock=50,
            eoq=500,
            inventory_turnover=6.0,
            days_inventory_outstanding=60,
            stockout_risk=0.9,  # Critical
            overstock_risk=0.1,
            spoilage_risk=0.1,
            total_inventory_cost=10000,
            holding_cost=7500,
            ordering_cost=2500,
            risk_level=RiskLevel.CRITICAL,
            metadata={}
        )

        recommendations = manager.recommend_action(metrics)

        assert len(recommendations) > 0
        assert any(rec['priority'] == 'CRITICAL' for rec in recommendations)
        assert any('stockout' in rec['action'].lower() for rec in recommendations)

    def test_batch_calculate_metrics(self, manager):
        """Test batch metrics calculation."""
        forecast_data = pd.DataFrame({
            'store_id': ['S1', 'S1'],
            'sku_id': ['P1', 'P2'],
            'demand_forecast': [100, 150]
        })

        inventory_data = pd.DataFrame({
            'store_id': ['S1', 'S1'],
            'sku_id': ['P1', 'P2'],
            'current_inventory': [500, 300]
        })

        result_df = manager.batch_calculate_metrics(forecast_data, inventory_data)

        assert len(result_df) == 2
        assert 'reorder_point' in result_df.columns
        assert 'eoq' in result_df.columns
        assert 'risk_level' in result_df.columns


class TestMetricsValidator:
    """Test cases for MetricsValidator class."""

    @pytest.fixture
    def validator(self):
        """Create a MetricsValidator instance for testing."""
        return MetricsValidator()

    def test_initialization(self, validator):
        """Test validator initialization with thresholds."""
        assert validator.FORECAST_R2_THRESHOLD == 0.85
        assert validator.FORECAST_MAPE_THRESHOLD == 0.30
        assert validator.COVERAGE_90_THRESHOLD == 0.85

    def test_validate_forecast_metrics_pass(self, validator):
        """Test forecast validation with passing metrics."""
        y_true = [100, 110, 95, 105, 98]
        y_pred = [102, 108, 97, 103, 99]  # Good predictions

        is_valid, metrics, issues = validator.validate_forecast_metrics(y_true, y_pred)

        assert is_valid is True
        assert len(issues) == 0
        assert 'r2' in metrics
        assert 'mape' in metrics
        assert metrics['r2'] > validator.FORECAST_R2_THRESHOLD
        assert metrics['mape'] < validator.FORECAST_MAPE_THRESHOLD

    def test_validate_forecast_metrics_fail_r2(self, validator):
        """Test forecast validation failure due to low R²."""
        y_true = [100, 110, 95, 105, 98]
        y_pred = [80, 120, 70, 130, 85]  # Poor predictions

        is_valid, metrics, issues = validator.validate_forecast_metrics(y_true, y_pred)

        assert is_valid is False
        assert len(issues) > 0
        assert any('R²' in issue for issue in issues)

    def test_validate_forecast_metrics_fail_mape(self, validator):
        """Test forecast validation failure due to high MAPE."""
        y_true = [100, 100, 100, 100, 100]
        y_pred = [140, 140, 140, 140, 140]  # 40% error

        is_valid, metrics, issues = validator.validate_forecast_metrics(y_true, y_pred)

        assert is_valid is False
        assert len(issues) > 0
        assert any('MAPE' in issue for issue in issues)

    def test_validate_inventory_metrics_pass(self, validator):
        """Test inventory validation with passing metrics."""
        stockout_rate = 0.03  # 3% - below threshold
        spoilage_rate = 0.02  # 2% - below threshold

        is_valid, metrics, issues = validator.validate_inventory_metrics(stockout_rate, spoilage_rate)

        assert is_valid is True
        assert len(issues) == 0
        assert metrics['stockout_rate'] == stockout_rate
        assert metrics['spoilage_rate'] == spoilage_rate

    def test_validate_inventory_metrics_fail_stockout(self, validator):
        """Test inventory validation failure due to high stockout rate."""
        stockout_rate = 0.10  # 10% - above threshold
        spoilage_rate = 0.02

        is_valid, metrics, issues = validator.validate_inventory_metrics(stockout_rate, spoilage_rate)

        assert is_valid is False
        assert len(issues) > 0
        assert any('stockout' in issue.lower() for issue in issues)

    def test_validate_inventory_metrics_fail_spoilage(self, validator):
        """Test inventory validation failure due to high spoilage rate."""
        stockout_rate = 0.03
        spoilage_rate = 0.08  # 8% - above threshold

        is_valid, metrics, issues = validator.validate_inventory_metrics(stockout_rate, spoilage_rate)

        assert is_valid is False
        assert len(issues) > 0
        assert any('spoilage' in issue.lower() for issue in issues)

    def test_generate_validation_report_pass(self, validator):
        """Test validation report generation with passing metrics."""
        validation_data = {
            'forecast': {
                'y_true': [100, 110, 95, 105, 98],
                'y_pred': [102, 108, 97, 103, 99]
            },
            'inventory': {
                'stockout_rate': 0.03,
                'spoilage_rate': 0.02
            }
        }

        report = validator.generate_validation_report(validation_data)

        assert report['overall_status'] == 'PASS'
        assert report['forecast_status'] == 'PASS'
        assert report['inventory_status'] == 'PASS'
        assert len(report['issues']) == 0
        assert 'recommendations' in report

    def test_generate_validation_report_fail(self, validator):
        """Test validation report generation with failing metrics."""
        validation_data = {
            'forecast': {
                'y_true': [100, 100, 100],
                'y_pred': [140, 140, 140]  # High error
            },
            'inventory': {
                'stockout_rate': 0.10,  # High stockout
                'spoilage_rate': 0.02
            }
        }

        report = validator.generate_validation_report(validation_data)

        assert report['overall_status'] == 'FAIL'
        assert report['forecast_status'] == 'FAIL'
        assert report['inventory_status'] == 'FAIL'
        assert len(report['issues']) > 0
        assert len(report['recommendations']) > 0

    def test_batch_validate_forecasts(self, validator):
        """Test batch forecast validation."""
        forecast_results = pd.DataFrame({
            'store_id': ['S1', 'S1', 'S2'],
            'sku_id': ['P1', 'P2', 'P1'],
            'actual': [100, 110, 95],
            'prediction': [102, 108, 97],
            'y_lower': [95, 100, 90],
            'y_upper': [110, 115, 105]
        })

        result_df = validator.batch_validate_forecasts(forecast_results)

        assert len(result_df) == 3
        assert 'forecast_valid' in result_df.columns
        assert 'r2_score' in result_df.columns
        assert 'mape_score' in result_df.columns

    def test_calculate_business_impact(self, validator):
        """Test business impact calculation."""
        validation_results = {
            'overall_status': 'FAIL',
            'forecast_status': 'FAIL',
            'inventory_status': 'PASS',
            'issues': ['Forecast: R² below threshold', 'Forecast: MAPE above threshold']
        }

        impact = validator.calculate_business_impact(validation_results)

        assert 'forecast_accuracy_impact' in impact
        assert 'estimated_cost_savings' in impact
        assert 'priority_actions' in impact
        assert impact['forecast_accuracy_impact'] in ['HIGH_NEGATIVE', 'MODERATE_NEGATIVE', 'POSITIVE']


class TestIntegration:
    """Integration tests for module interactions."""

    def test_demand_optimizer_inventory_manager_integration(self):
        """Test integration between demand optimizer and inventory manager."""
        from src.modules.demand_optimizer import DemandOptimizer
        from src.modules.inventory_manager import InventoryManager

        # Create instances
        optimizer = DemandOptimizer()
        manager = InventoryManager()

        # Generate optimized demand
        forecasts = pd.DataFrame({'prediction': [100, 105, 95]})
        opt_result = optimizer.optimize(forecasts)

        # Use optimized demand for inventory calculation
        inv_metrics = manager.calculate_metrics(
            demand_forecast=opt_result.optimized_demand,
            current_inventory=200,
            unit_cost=5.0
        )

        # Verify integration
        assert inv_metrics.reorder_point > 0
        assert inv_metrics.eoq > 0
        assert isinstance(inv_metrics.risk_level, RiskLevel)

    def test_full_business_workflow(self):
        """Test complete business optimization workflow."""
        from src.modules.demand_optimizer import DemandOptimizer
        from src.modules.inventory_manager import InventoryManager
        from src.modules.metrics_validator import MetricsValidator

        # Setup test data
        forecast_data = pd.DataFrame({
            'store_id': ['S1', 'S2'],
            'sku_id': ['P1', 'P1'],
            'prediction': [100, 120],
            'actual': [98, 125]  # For validation
        })

        # Step 1: Demand optimization
        optimizer = DemandOptimizer()
        opt_result = optimizer.optimize({'predictions': [100, 120]})

        # Step 2: Inventory management
        manager = InventoryManager()
        inv_metrics = manager.calculate_metrics(
            demand_forecast=opt_result.optimized_demand,
            current_inventory=150,
            unit_cost=5.0
        )

        # Step 3: Metrics validation
        validator = MetricsValidator()
        forecast_valid, forecast_metrics, forecast_issues = validator.validate_forecast_metrics(
            y_true=forecast_data['actual'].values,
            y_pred=forecast_data['prediction'].values
        )

        inventory_valid, inventory_metrics, inventory_issues = validator.validate_inventory_metrics(
            stockout_rate=0.03,
            spoilage_rate=0.02
        )

        # Verify complete workflow
        assert isinstance(opt_result, OptimizationResult)
        assert isinstance(inv_metrics, InventoryMetrics)
        assert isinstance(forecast_valid, bool)
        assert isinstance(inventory_valid, bool)

    def test_error_handling(self):
        """Test error handling across modules."""
        from src.modules.demand_optimizer import DemandOptimizer
        from src.modules.inventory_manager import InventoryManager
        from src.modules.metrics_validator import MetricsValidator

        optimizer = DemandOptimizer()
        manager = InventoryManager()
        validator = MetricsValidator()

        # Test graceful error handling - methods should return error indicators, not raise exceptions
        is_valid, metrics, issues = validator.validate_forecast_metrics([], [])
        assert is_valid is False
        assert len(issues) > 0
        assert "Empty input arrays" in issues[0]

        # Test demand optimizer with empty dict (should work with defaults)
        result = optimizer.optimize({})
        assert result is not None
        assert result.status in ["APPROVED", "REVIEW_NEEDED"]

        # Test inventory manager with edge cases (should handle gracefully)
        metrics = manager.calculate_metrics(0, 100, 5.0)
        assert metrics is not None
        assert metrics.eoq == 0  # Should handle zero demand gracefully


if __name__ == "__main__":
    pytest.main([__file__, "-v"])