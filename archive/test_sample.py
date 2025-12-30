#!/usr/bin/env python3
"""Quick test script for sample data evaluation"""
import sys
sys.path.insert(0, '.')
import pandas as pd
import time
import gc

# Load sample data
print('Loading sample data...')
df = pd.read_parquet('data/0_raw/data/sample_11k.parquet')
print(f'Sample: {df.shape[0]:,} rows x {df.shape[1]} columns')
print(f'Memory: {df.memory_usage(deep=True).sum() / 1024 / 1024:.1f} MB')

# Test feature engineering with sample
print('\nTesting feature engineering...')
start = time.time()

from src.core.utils.memory_optimizer import MemoryOptimizer

# Import using importlib for numeric directory names
import importlib.util
spec = importlib.util.spec_from_file_location(
    "pipeline_orchestrator",
    "src/3_feature_enrichment/pipeline_orchestrator.py"
)
pipeline_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pipeline_module)
FeatureEngineeringPipeline = pipeline_module.FeatureEngineeringPipeline

# Ensure date is datetime
df['date'] = pd.to_datetime(df['date'])

pipeline = FeatureEngineeringPipeline()
result = pipeline.run_complete_pipeline(df)

elapsed = time.time() - start
print(f'\nFeature engineering completed in {elapsed:.1f}s')
print(f'Output: {result.shape[0]:,} rows x {result.shape[1]} columns')
print(f'Memory: {result.memory_usage(deep=True).sum() / 1024 / 1024:.1f} MB')

# Check features_selected
summary = pipeline.get_execution_summary()
print(f'\nExecution Summary:')
print(f"  Features created: {summary['features_created']}")
print(f"  Features selected: {summary['features_selected']}")
print(f"  Workstreams: {summary['successful_workstreams']}/{summary['total_workstreams']}")
print(f"  Total time: {summary['total_time']:.1f}s")
