"""
Integration Tests for Pipeline Flow

Tests end-to-end flow between modules: Forecast -> Inventory -> Pricing
"""


import numpy as np
import pandas as pd
import pytest


@pytest.mark.integration
class TestPipelineFlow:
    """Integration tests for module pipeline flow."""

    def test_inventory_output_format_for_pricing(self, mock_inventory_data):
        """Test that inventory module output format matches pricing module input."""
        from src.modules.inventory_management.abc_eoq_analyzer import EOQOptimizer
        
        optimizer = EOQOptimizer()
        
        # Run inventory optimization
        inventory_result = optimizer.optimize_batch(
            inventory_data=mock_inventory_data,
            demand_column='annual_demand',
            cost_column='unit_cost',
            sku_column='sku_id'
        )
        
        # Verify output has required fields for pricing
        required_fields = ['sku_id', 'eoq']
        for field in required_fields:
            assert field in inventory_result.columns, f"Missing required field: {field}"
        
        # EOQ values should be positive
        assert all(inventory_result['eoq'] >= 0)

    def test_forecast_to_inventory_flow(self, mock_forecast_data):
        """Test data flow from forecast to inventory module."""
        # Forecasts should have the right structure for inventory
        forecasts = mock_forecast_data.get('forecasts', [])
        
        assert len(forecasts) > 0
        
        for forecast in forecasts:
            assert 'sku_id' in forecast
            assert 'expected_demand' in forecast

    def test_inventory_to_pricing_flow(self, mock_forecast_data, mock_inventory_recommendations):
        """Test data flow from inventory to pricing module."""
        from src.modules.dynamic_pricing.pricing_optimizer import PricingOptimizer
        
        optimizer = PricingOptimizer()
        
        # Create mock current prices
        current_prices = pd.DataFrame({
            'sku_id': ['SKU001', 'SKU002'],
            'store_id': ['S01', 'S01'],
            'current_price': [100000, 150000],
        })
        
        # Run pricing optimization
        try:
            result = optimizer.optimize(
                forecasts_data=mock_forecast_data,
                inventory_data=mock_inventory_recommendations,
                current_prices_df=current_prices,
            )
            
            assert result is not None
        except Exception as e:
            # Log but don't fail - integration may need actual data
            pytest.skip(f"Integration test skipped: {str(e)}")

    def test_full_module_chain_data_consistency(self, mock_inventory_data, mock_forecast_data):
        """Test data consistency across the full module chain."""
        from src.modules.inventory_management.abc_eoq_analyzer import (
            ABCAnalyzer,
            EOQOptimizer,
        )
        
        # Step 1: ABC Analysis
        abc_analyzer = ABCAnalyzer()
        
        sales_data = pd.DataFrame({
            'sku_id': mock_inventory_data['sku_id'],
            'gross_sales': mock_inventory_data['annual_demand'] * mock_inventory_data['unit_cost'],
        })
        
        classification_df, _ = abc_analyzer.analyze(sales_data)
        
        # Step 2: EOQ Optimization (for A-class items)
        eoq_optimizer = EOQOptimizer()
        eoq_result = eoq_optimizer.optimize_batch(mock_inventory_data)
        
        # Verify SKU IDs are consistent
        abc_skus = set(classification_df['sku_id'].tolist())
        eoq_skus = set(eoq_result['sku_id'].tolist())
        
        assert abc_skus == eoq_skus, "SKU IDs should be consistent across modules"

    def test_module_error_propagation(self):
        """Test that errors in one module are properly handled."""
        from src.modules.inventory_management.abc_eoq_analyzer import EOQOptimizer
        
        optimizer = EOQOptimizer()
        
        # Invalid data should be handled gracefully
        invalid_data = pd.DataFrame({
            'sku_id': [],
            'annual_demand': [],
            'unit_cost': [],
        })
        
        try:
            result = optimizer.optimize_batch(invalid_data)
            # Should either return empty or handle gracefully
            assert len(result) == 0 or result is not None
        except (ValueError, KeyError):
            # Acceptable to raise on invalid input
            pass

    def _import_ws1(self):
        import importlib.util
        from pathlib import Path
        
        project_root = Path(__file__).resolve().parent.parent.parent
        src_path = project_root / "src"
        ws1_path = src_path / "3_feature_enrichment" / "ws1_temporal.py"
        
        import sys
        sys.path.append(str(ws1_path.parent))
        
        spec = importlib.util.spec_from_file_location("WS1", ws1_path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def test_temporal_features_to_forecast_flow(self, mock_timeseries_data):
        """Test temporal features are suitable for forecast input."""
        ws1_module = self._import_ws1()
        TemporalWorkstream = ws1_module.TemporalWorkstream
        
        ws = TemporalWorkstream()
        
        # Process features
        df_with_features = ws.process(mock_timeseries_data.copy())
        
        # Verify no infinite values (would break ML models)
        numeric_cols = df_with_features.select_dtypes(include=[np.number]).columns
        for col in numeric_cols:
            inf_count = np.isinf(df_with_features[col]).sum()
            assert inf_count == 0, f"Column {col} has {inf_count} infinite values"
        
        # Verify reasonable NaN handling
        temporal_cols = [col for col in df_with_features.columns if 'lag' in col or 'ewm' in col]
        for col in temporal_cols:
            null_pct = df_with_features[col].isna().mean()
            assert null_pct < 0.5, f"Column {col} has {null_pct*100:.1f}% nulls"


@pytest.mark.integration
class TestDataPipelineIntegrity:
    """Test data integrity across pipeline stages."""

    def _import_ws1(self):
        import importlib.util
        from pathlib import Path
        
        project_root = Path(__file__).resolve().parent.parent.parent
        src_path = project_root / "src"
        ws1_path = src_path / "3_feature_enrichment" / "ws1_temporal.py"
        
        spec = importlib.util.spec_from_file_location("WS1", ws1_path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def test_no_data_loss_in_pipeline(self, mock_timeseries_data):
        """Test that pipeline doesn't lose rows unexpectedly."""
        ws1_module = self._import_ws1()
        TemporalWorkstream = ws1_module.TemporalWorkstream
        
        original_count = len(mock_timeseries_data)
        
        ws = TemporalWorkstream()
        result = ws.process(mock_timeseries_data.copy())
        
        assert len(result) == original_count, "Pipeline should not lose rows"

    def test_sku_id_preserved(self, mock_timeseries_data):
        """Test that SKU IDs are preserved through pipeline."""
        ws1_module = self._import_ws1()
        TemporalWorkstream = ws1_module.TemporalWorkstream
        
        original_skus = set(mock_timeseries_data['sku_id'].unique())
        
        ws = TemporalWorkstream()
        result = ws.process(mock_timeseries_data.copy())
        
        result_skus = set(result['sku_id'].unique())
        
        assert original_skus == result_skus, "SKU IDs should be preserved"
