"""
Data Ingestion Module

This module provides comprehensive data ingestion and statistical analysis
capabilities for FMCG sales data.
"""

from .statistical_analyzer import (
    FMCGStatisticalAnalyzer,
    BasicStatisticalAnalyzer,
    HierarchicalAnalyzer,
    TimeSeriesAnalyzer,
    OutlierAnalyzer,
    ExogenousFactorAnalyzer,
    run_comprehensive_statistical_analysis
)
from .data_explorer import (
    check_neo4j_schema,
    get_graph_summary,
    analyze_graph_structure,
    analyze_node_properties,
    analyze_sales_patterns,
    run_complete_data_exploration
)
from .ingest import (
    DataConfig,
    optimize_data_types,
    convert_csv_to_parquet,
    default_paths
)
from .example_usage import (
    load_sample_data,
    main as run_example_analysis
)

__all__ = [
    # Statistical Analysis
    'FMCGStatisticalAnalyzer',
    'BasicStatisticalAnalyzer',
    'HierarchicalAnalyzer',
    'TimeSeriesAnalyzer',
    'OutlierAnalyzer',
    'ExogenousFactorAnalyzer',
    'run_comprehensive_statistical_analysis',

    # Neo4j Graph Exploration
    'check_neo4j_schema',
    'get_graph_summary',
    'analyze_graph_structure',
    'analyze_node_properties',
    'analyze_sales_patterns',
    'run_complete_data_exploration',

    # Data Ingestion
    'DataConfig',
    'optimize_data_types',
    'convert_csv_to_parquet',
    'default_paths',

    # Example Usage
    'load_sample_data',
    'run_example_analysis'
]
