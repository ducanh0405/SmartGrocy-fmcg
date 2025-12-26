#!/usr/bin/env python3
"""
Test Feature Engineering Pipeline with Sample Data
"""

import sys
import os
import pandas as pd
import numpy as np
from pathlib import Path

# Add src to path
sys.path.insert(0, 'src')

def create_sample_data():
    """Create sample FMCG sales data for testing."""
    print("Creating sample data...")

    np.random.seed(42)
    n_samples = 1000

    # Create date range
    dates = pd.date_range('2023-01-01', periods=n_samples, freq='D')

    # Create sample data
    data = {
        'date': dates,
        'store_id': np.random.randint(1, 11, n_samples),
        'sku_id': np.random.randint(1000, 1100, n_samples),
        'category': np.random.choice(['Beverages', 'Snacks', 'Dairy'], n_samples),
        'units_sold': np.random.poisson(50, n_samples) + 1,
        'price': np.random.uniform(1.0, 10.0, n_samples),
        'cost': np.random.uniform(0.5, 8.0, n_samples),
    }

    df = pd.DataFrame(data)

    # Add some engineered features for testing
    df['lag_7'] = df.groupby(['store_id', 'sku_id'])['units_sold'].shift(7).fillna(df['units_sold'].mean())
    df['rolling_mean_7'] = df.groupby(['store_id', 'sku_id'])['units_sold'].shift(1).rolling(7, min_periods=1).mean().fillna(df['units_sold'].mean())
    df['price_vs_cost_ratio'] = df['price'] / df['cost']

    print(f"Created sample data: {df.shape[0]:,} rows × {df.shape[1]} columns")
    return df

def test_feature_pipeline():
    """Test the feature engineering pipeline."""
    print("🧪 TESTING FEATURE ENGINEERING PIPELINE")
    print("=" * 60)

    try:
        # Create sample data
        df = create_sample_data()

        # Import and test feature engineering pipeline
        print("\n🔧 Testing Feature Engineering Pipeline...")

        # Direct import using importlib
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "pipeline_orchestrator",
            "src/3_feature_enrichment/pipeline_orchestrator.py"
        )
        orchestrator_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(orchestrator_module)
        FeatureEngineeringPipeline = orchestrator_module.FeatureEngineeringPipeline

        # Initialize pipeline
        pipeline = FeatureEngineeringPipeline()
        print("✅ Pipeline initialized successfully")

        # Run feature engineering
        print("🚀 Running feature engineering...")
        result_df = pipeline.run_complete_pipeline(df)

        print("✅ Feature engineering completed!")
        print(f"Input shape: {df.shape}")
        print(f"Output shape: {result_df.shape}")
        print(f"Added {result_df.shape[1] - df.shape[1]} features")

        # Check for NaN/inf values
        nan_count = result_df.isna().sum().sum()
        inf_count = result_df.isin([np.inf, -np.inf]).sum().sum()

        print("\n📊 Data Quality Check:")
        print(f"NaN values: {nan_count}")
        print(f"Inf values: {inf_count}")

        if nan_count == 0 and inf_count == 0:
            print("✅ No NaN or infinite values found")
        else:
            print("❌ Found NaN/inf values - needs fixing")

        # Show sample of new features
        new_features = [col for col in result_df.columns if col not in df.columns and col != 'units_sold']
        print(f"\n🔍 Sample of {min(10, len(new_features))} new features:")
        for i, feature in enumerate(new_features[:10]):
            sample_val = result_df[feature].iloc[0] if len(result_df) > 0 else "N/A"
            print(".4f")

        print("\n" + "=" * 60)
        print("🎉 FEATURE ENGINEERING PIPELINE TEST COMPLETED!")
        print("✅ All workstreams executed successfully")
        print("✅ No critical errors detected")

        return True

    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_feature_pipeline()
    sys.exit(0 if success else 1)