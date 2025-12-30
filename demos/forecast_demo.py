"""
Demo: Multi-Step Forecasting (7 Days Ahead)

Shows how to use the MultiStepForecaster to predict 7 days into the future.
"""

import pandas as pd
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.modules.demand_forecasting.multi_step_forecaster import MultiStepForecaster


def demo_7day_forecast():
    """Demo: Forecast 7 days ahead for a specific SKU-Store."""
    
    print("="*70)
    print("MULTI-STEP FORECASTING DEMO: 7-Day Ahead Prediction")
    print("="*70)
    
    # Load historical data
    print("\n1. Loading historical data...")
    features_path = "data/3_features/final_selected_features.parquet"
    
    if not Path(features_path).exists():
        print(f"❌ Features file not found: {features_path}")
        print("Run: python pipeline.py full")
        return
    
    df = pd.read_parquet(features_path)
    print(f"✓ Loaded {len(df)} rows")
    
    # Select a SKU-Store pair with good history
    print("\n2. Selecting SKU-Store pair...")
    
    # Find a pair with at least 30 days of history
    sku_store_counts = df.groupby(['sku_id', 'store_id']).size().sort_values(ascending=False)
    
    if sku_store_counts.empty:
        print("❌ No SKU-Store pairs found")
        return
    
    sku_id, store_id = sku_store_counts.index[0]
    print(f"✓ Selected: SKU={sku_id}, Store={store_id}")
    print(f"  Historical data points: {sku_store_counts.iloc[0]}")
    
    # Initialize forecaster
    print("\n3. Initializing Multi-Step Forecaster...")
    forecaster = MultiStepForecaster(models_dir="models/xgboost_quantile")
    
    if not forecaster.initialize():
        print("❌ Failed to initialize forecaster")
        return
    
    # Forecast 7 days ahead
    print("\n4. Forecasting 7 days ahead...")
    print("-" * 70)
    
    forecast = forecaster.forecast_ahead(
        sku_id=sku_id,
        store_id=store_id,
        horizon_days=7,
        historical_data=df
    )
    
    # Display results
    print("\n" + "="*70)
    print("FORECAST RESULTS")
    print("="*70)
    print(f"SKU: {forecast['sku_id']}")
    print(f"Store: {forecast['store_id']}")
    print(f"Forecast Start: {forecast['forecast_start']}")
    print(f"Horizon: {forecast['horizon_days']} days")
    print("\nDaily Forecasts:")
    print("-" * 70)
    print(f"{'Date':<12} {'Q02':>6} {'Q05':>6} {'Q25':>6} {'Q50':>6} {'Q75':>6} {'Q95':>6} {'Q98':>6}")
    print("-" * 70)
    
    for day_forecast in forecast['forecasts']:
        print(f"{day_forecast['date']:<12} "
              f"{day_forecast['q_02']:>6} "
              f"{day_forecast['q_05']:>6} "
              f"{day_forecast['q_25']:>6} "
              f"{day_forecast['q_50']:>6} "
              f"{day_forecast['q_75']:>6} "
              f"{day_forecast['q_95']:>6} "
              f"{day_forecast['q_98']:>6}")
    
    print("-" * 70)
    
    # Calculate summary statistics
    q50_values = [f['q_50'] for f in forecast['forecasts']]
    print(f"\nSummary (Q50 - Median Forecast):")
    print(f"  Average daily sales: {sum(q50_values) / len(q50_values):.1f} units")
    print(f"  Total 7-day sales: {sum(q50_values)} units")
    print(f"  Min daily: {min(q50_values)} units")
    print(f"  Max daily: {max(q50_values)} units")
    
    # Save to file
    output_path = "data/5_business/multi_step_forecast_demo.json"
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    import json
    with open(output_path, 'w') as f:
        json.dump(forecast, f, indent=2)
    
    print(f"\n✓ Forecast saved to: {output_path}")
    print("="*70)


def demo_batch_forecast():
    """Demo: Batch forecast for top 10 SKU-Store pairs."""
    
    print("\n" + "="*70)
    print("BATCH FORECASTING DEMO: Top 10 SKU-Store Pairs")
    print("="*70)
    
    # Load data
    features_path = "data/3_features/final_selected_features.parquet"
    df = pd.read_parquet(features_path)
    
    # Get top 10 pairs by sales volume
    top_pairs = (
        df.groupby(['sku_id', 'store_id'])['units_sold']
        .sum()
        .sort_values(ascending=False)
        .head(10)
        .index
        .tolist()
    )
    
    print(f"\nForecasting for {len(top_pairs)} SKU-Store pairs...")
    
    # Initialize forecaster
    forecaster = MultiStepForecaster(models_dir="models/xgboost_quantile")
    forecaster.initialize()
    
    # Batch forecast
    results = forecaster.forecast_batch(
        sku_store_pairs=top_pairs,
        horizon_days=7,
        historical_data=df,
        output_path="data/5_business/batch_forecast_7day.json"
    )
    
    print(f"\n✓ Generated {len(results)} forecasts")
    print("✓ Saved to: data/5_business/batch_forecast_7day.json")
    print("="*70)


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Multi-Step Forecasting Demo")
    parser.add_argument(
        '--mode',
        choices=['single', 'batch'],
        default='single',
        help='Demo mode: single SKU or batch'
    )
    
    args = parser.parse_args()
    
    try:
        if args.mode == 'single':
            demo_7day_forecast()
        else:
            demo_batch_forecast()
    except Exception as e:
        print(f"\n❌ Demo failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
