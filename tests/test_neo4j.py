#!/usr/bin/env python3
"""
Unit Tests for Neo4j Graph Database Integration
===============================================

Tests for the FMCG demand forecasting Neo4j integration components.
"""

import pytest
import pandas as pd
import numpy as np
from unittest.mock import Mock, patch, MagicMock
import sys
from pathlib import Path

# Add src to path for testing
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'src'))

from database.neo4j_manager import Neo4jManager
from database.neo4j_queries import Neo4jQueries, get_query_templates, validate_query_parameters


class TestNeo4jManager:
    """Test cases for Neo4jManager class."""

    @pytest.fixture
    def mock_neo4j_driver(self):
        """Mock Neo4j driver for testing."""
        mock_driver = Mock()
        mock_session = Mock()
        mock_result = Mock()

        # Configure mock session
        mock_driver.session.return_value = mock_session
        mock_driver.verify_connectivity.return_value = True

        # Configure mock result
        mock_result.consume.return_value = Mock(counters=Mock(nodes_created=5, relationships_created=10))
        mock_session.execute_write.return_value = mock_result
        mock_session.execute_read.return_value = mock_result

        return mock_driver

    @pytest.fixture
    def neo4j_manager(self, mock_neo4j_driver):
        """Create Neo4jManager instance with mocked driver."""
        with patch('database.neo4j_manager.GraphDatabase') as mock_graph_db:
            mock_graph_db.driver.return_value = mock_neo4j_driver

            manager = Neo4jManager(
                uri="bolt://localhost:7687",
                username="neo4j",
                password="test",
                max_retry_attempts=1  # Reduce for testing
            )
            return manager

    def test_initialization(self, neo4j_manager):
        """Test Neo4jManager initialization."""
        assert neo4j_manager.uri == "bolt://localhost:7687"
        assert neo4j_manager.username == "neo4j"
        assert neo4j_manager.password == "test"
        assert neo4j_manager.is_connected == True

    def test_verify_connectivity_success(self, neo4j_manager):
        """Test successful connectivity verification."""
        result = neo4j_manager.verify_connectivity()
        assert result == True

    def test_verify_connectivity_failure(self, neo4j_manager):
        """Test failed connectivity verification."""
        neo4j_manager._execute_with_retry = Mock(return_value=Mock(single=Mock(return_value={'test': 0})))
        result = neo4j_manager.verify_connectivity()
        assert result == False

    def test_create_schema(self, neo4j_manager):
        """Test schema creation."""
        result = neo4j_manager.create_schema()
        # Should not raise exception
        assert result is None  # create_schema returns None on success

    def test_load_products(self, neo4j_manager):
        """Test product loading."""
        products_df = pd.DataFrame({
            'product_id': ['P1', 'P2'],
            'category': ['Cat1', 'Cat2'],
            'price': [10.0, 20.0]
        })

        result = neo4j_manager.load_products(products_df)
        assert isinstance(result, int)
        assert result >= 0

    def test_load_stores(self, neo4j_manager):
        """Test store loading."""
        stores_df = pd.DataFrame({
            'store_id': ['S1', 'S2'],
            'location': ['Loc1', 'Loc2'],
            'region': ['Reg1', 'Reg2']
        })

        result = neo4j_manager.load_stores(stores_df)
        assert isinstance(result, int)
        assert result >= 0

    def test_load_transactions(self, neo4j_manager):
        """Test transaction loading."""
        transactions_df = pd.DataFrame({
            'date': ['2023-01-01', '2023-01-02'],
            'store_id': ['S1', 'S1'],
            'product_id': ['P1', 'P2'],
            'units_sold': [10, 20],
            'price': [10.0, 20.0],
            'discount_pct': [0.0, 5.0],
            'promo_flag': [False, True]
        })

        result = neo4j_manager.load_transactions(transactions_df)
        assert isinstance(result, int)
        assert result >= 0

    def test_create_product_relationships(self, neo4j_manager):
        """Test product relationship creation."""
        result = neo4j_manager.create_product_relationships()
        assert isinstance(result, dict)
        assert 'complements' in result
        assert 'substitutes' in result

    def test_create_store_relationships(self, neo4j_manager):
        """Test store relationship creation."""
        result = neo4j_manager.create_store_relationships()
        assert isinstance(result, dict)
        assert 'nearby' in result
        assert 'in_region' in result

    def test_get_product_recommendations(self, neo4j_manager):
        """Test product recommendations retrieval."""
        # Mock the execute_with_retry to return empty results
        neo4j_manager._execute_with_retry = Mock(return_value=[])

        result = neo4j_manager.get_product_recommendations('P1')
        assert isinstance(result, list)

    def test_get_store_network(self, neo4j_manager):
        """Test store network retrieval."""
        neo4j_manager._execute_with_retry = Mock(return_value=[])

        result = neo4j_manager.get_store_network('S1')
        assert isinstance(result, list)

    def test_analyze_demand_propagation(self, neo4j_manager):
        """Test demand propagation analysis."""
        neo4j_manager._execute_with_retry = Mock(return_value=[])

        result = neo4j_manager.analyze_demand_propagation('P1')
        assert isinstance(result, dict)
        assert 'source_product' in result
        assert 'affected_products' in result

    def test_get_database_stats(self, neo4j_manager):
        """Test database statistics retrieval."""
        # Mock the execute_with_retry to return empty results
        neo4j_manager._execute_with_retry = Mock(return_value=[])

        result = neo4j_manager.get_database_stats()
        assert isinstance(result, dict)
        assert 'total_nodes' in result
        assert 'total_relationships' in result

    def test_clear_database(self, neo4j_manager):
        """Test database clearing."""
        neo4j_manager._execute_with_retry = Mock(return_value=None)

        result = neo4j_manager.clear_database()
        assert isinstance(result, bool)

    @patch('database.neo4j_manager.GraphDatabase')
    def test_connection_retry_logic(self, mock_graph_db):
        """Test connection retry logic on failure."""
        # Make first connection attempt fail, second succeed
        mock_driver = Mock()
        mock_driver.verify_connectivity.side_effect = [Exception("Connection failed"), True]
        mock_graph_db.driver.return_value = mock_driver

        manager = Neo4jManager(
            uri="bolt://localhost:7687",
            username="neo4j",
            password="test",
            max_retry_attempts=2,
            retry_delay=0.1  # Fast for testing
        )

        assert manager.is_connected == True
        assert mock_driver.verify_connectivity.call_count == 2


class TestNeo4jQueries:
    """Test cases for Neo4jQueries class."""

    def test_get_complementary_products(self):
        """Test complementary products query generation."""
        query = Neo4jQueries.get_complementary_products("P1")
        assert isinstance(query, str)
        assert "product_id: $product_id" in query
        assert "COMPLEMENTS" in query

    def test_get_substitute_products(self):
        """Test substitute products query generation."""
        query = Neo4jQueries.get_substitute_products("P1")
        assert isinstance(query, str)
        assert "SUBSTITUTES" in query

    def test_get_store_network(self):
        """Test store network query generation."""
        query = Neo4jQueries.get_store_network("S1")
        assert isinstance(query, str)
        assert "NEARBY" in query
        assert "store_id: $store_id" in query

    def test_analyze_category_performance(self):
        """Test category performance analysis query."""
        query = Neo4jQueries.analyze_category_performance()
        assert isinstance(query, str)
        assert "CATEGORY" in query.upper()
        assert "SOLD_AT" in query

    def test_find_demand_propagation_chains(self):
        """Test demand propagation chains query."""
        query = Neo4jQueries.find_demand_propagation_chains("P1")
        assert isinstance(query, str)
        assert "COMPLEMENTS" in query

    def test_get_seasonal_demand_patterns(self):
        """Test seasonal demand patterns query."""
        query = Neo4jQueries.get_seasonal_demand_patterns()
        assert isinstance(query, str)
        assert "month" in query.lower()

    def test_analyze_price_elasticity(self):
        """Test price elasticity analysis query."""
        query = Neo4jQueries.analyze_price_elasticity()
        assert isinstance(query, str)
        assert "price" in query.lower()

    def test_get_promotional_impact_analysis(self):
        """Test promotional impact analysis query."""
        query = Neo4jQueries.get_promotional_impact_analysis()
        assert isinstance(query, str)
        assert "promo_flag" in query

    def test_find_high_demand_stores(self):
        """Test high demand stores query."""
        query = Neo4jQueries.find_high_demand_stores("P1")
        assert isinstance(query, str)
        assert "store_id" in query

    def test_analyze_supply_chain_efficiency(self):
        """Test supply chain efficiency analysis query."""
        query = Neo4jQueries.analyze_supply_chain_efficiency()
        assert isinstance(query, str)
        assert "SUPPLIED_BY" in query

    def test_get_regional_demand_comparison(self):
        """Test regional demand comparison query."""
        query = Neo4jQueries.get_regional_demand_comparison()
        assert isinstance(query, str)
        assert "region" in query.lower()

    def test_find_product_clusters_by_demand_pattern(self):
        """Test product clustering by demand pattern query."""
        query = Neo4jQueries.find_product_clusters_by_demand_pattern()
        assert isinstance(query, str)
        assert "demand" in query.lower()

    def test_analyze_store_performance_comparison(self):
        """Test store performance comparison query."""
        query = Neo4jQueries.analyze_store_performance_comparison()
        assert isinstance(query, str)
        assert "store_id" in query

    def test_get_demand_forecast_accuracy_baseline(self):
        """Test demand forecast accuracy baseline query."""
        query = Neo4jQueries.get_demand_forecast_accuracy_baseline()
        assert isinstance(query, str)
        assert "forecast" in query.lower()

    def test_get_optimal_inventory_levels(self):
        """Test optimal inventory levels query."""
        query = Neo4jQueries.get_optimal_inventory_levels()
        assert isinstance(query, str)
        assert "inventory" in query.lower()


class TestQueryUtilities:
    """Test cases for query utility functions."""

    def test_get_query_templates(self):
        """Test getting query templates."""
        templates = get_query_templates()
        assert isinstance(templates, dict)
        assert len(templates) > 0

        # Check structure of first template
        first_template = next(iter(templates.values()))
        assert 'description' in first_template
        assert 'function' in first_template
        assert 'parameters' in first_template
        assert 'returns' in first_template

    def test_validate_query_parameters_valid(self):
        """Test parameter validation with valid parameters."""
        errors = validate_query_parameters('complementary_products', product_id='P1')
        assert len(errors) == 0

    def test_validate_query_parameters_invalid_query(self):
        """Test parameter validation with invalid query name."""
        errors = validate_query_parameters('nonexistent_query')
        assert len(errors) > 0
        assert 'Unknown query template' in errors[0]

    def test_validate_query_parameters_missing_param(self):
        """Test parameter validation with missing required parameter."""
        errors = validate_query_parameters('complementary_products')
        assert len(errors) > 0
        assert 'Missing required parameter' in errors[0]


class TestETLIntegration:
    """Integration tests for ETL functionality."""

    @pytest.fixture
    def sample_fmcg_data(self):
        """Create sample FMCG data for testing."""
        np.random.seed(42)

        data = {
            'date': pd.date_range('2023-01-01', periods=100, freq='D'),
            'store_id': np.random.choice(['S1', 'S2', 'S3'], 100),
            'sku_id': np.random.choice(['P1', 'P2', 'P3', 'P4'], 100),
            'category': np.random.choice(['Beverages', 'Snacks', 'Dairy'], 100),
            'brand': np.random.choice(['BrandA', 'BrandB', 'BrandC'], 100),
            'units_sold': np.random.poisson(10, 100),
            'list_price': np.random.uniform(1.0, 20.0, 100),
            'discount_pct': np.random.uniform(0, 0.3, 100),
            'promo_flag': np.random.choice([True, False], 100)
        }

        return pd.DataFrame(data)

    def test_data_validation_and_cleaning(self, sample_fmcg_data):
        """Test data validation and cleaning logic."""
        from scripts.etl.load_to_neo4j import FMCGNeo4jLoader

        # Create a mock loader just to test the cleaning logic
        loader = FMCGNeo4jLoader.__new__(FMCGNeo4jLoader)  # Create without __init__

        # Test data cleaning
        cleaned_df = loader._clean_and_validate_data(sample_fmcg_data)

        # Check required columns exist
        required_cols = ['date', 'store_id', 'sku_id', 'units_sold']
        for col in required_cols:
            assert col in cleaned_df.columns

        # Check data types
        assert pd.api.types.is_datetime64_any_dtype(cleaned_df['date'])
        assert cleaned_df['store_id'].dtype == 'object'
        assert cleaned_df['sku_id'].dtype == 'object'
        assert cleaned_df['units_sold'].dtype == 'int64'


# Integration test that requires Neo4j to be running
@pytest.mark.integration
class TestNeo4jIntegration:
    """Integration tests that require a running Neo4j instance."""

    @pytest.fixture(scope="class")
    def neo4j_manager(self):
        """Real Neo4j manager for integration testing."""
        manager = Neo4jManager()
        yield manager
        manager.close()

    @pytest.mark.skipif(not pytest.config.getoption("--run-integration"),
                       reason="Integration tests require --run-integration flag")
    def test_full_etl_pipeline(self, neo4j_manager):
        """Test the complete ETL pipeline with real Neo4j."""
        # This would be a full integration test
        # For now, just test connectivity
        assert neo4j_manager.verify_connectivity() == True


if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v"])