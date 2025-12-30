
import sys
import os
import pandas as pd
import json
from pathlib import Path
import importlib.util

# Dynamic import for module with digit in name
spec = importlib.util.spec_from_file_location("xgboost_quantile_trainer", 
                                             os.path.join(os.getcwd(), "src", "5_model", "xgboost_quantile_trainer.py"))
xgboost_module = importlib.util.module_from_spec(spec)
sys.modules["xgboost_quantile_trainer"] = xgboost_module
spec.loader.exec_module(xgboost_module)

XGBoostQuantileTrainer = xgboost_module.XGBoostQuantileTrainer
QuantileTrainerConfig = xgboost_module.QuantileTrainerConfig

def verify_coverage():
    print("Starting Coverage Validation...")
    
    # Load test data
    try:
        X_test = pd.read_parquet('data/splits/X_test.parquet')
        y_test = pd.read_parquet('data/splits/y_test.parquet')['units_sold']
        print(f"Loaded test data: {X_test.shape}")
        
        # Load feature alignment metadata to ensure correct columns
        try:
            with open('reports/feature_alignment_metadata.json', 'r') as f:
                meta = json.load(f)
                features = meta.get('common_features', [])
                if features:
                    print(f"Aligning to {len(features)} features from metadata")
                    X_test = X_test[features]
        except:
            print("Warning: feature_alignment_metadata.json not found, using all columns")

    except Exception as e:
        print(f"Error loading data: {e}")
        return

    # Initialize Trainer
    config = QuantileTrainerConfig()
    config.enable_calibration = True
    trainer = XGBoostQuantileTrainer(config)
    
    # Load models once
    models = trainer.load_models('models/xgboost_quantile')
    if not models:
        print("No models found!")
        return
        
    print(f"Loaded {len(models)} models. Starting Factor Analysis...")

    # Test multiple factors
    for factor in [2.0, 5.0]:
        print(f"\nTesting Calibration Factor: {factor}")
        config.calibration_factor = factor
        
        # We need to manually call predict and calibrate because evaluate_models doesn't expose interim steps clearly for debug
        # But we can just call evaluate_models as it prints logs
        metrics = trainer.evaluate_models(models, X_test, y_test)
        
        print(f"90% Coverage: {metrics.get('coverage_90', 0):.2f}%")
        print(f"Q95 Coverage: {metrics.get('q_95_coverage', 0)*100:.2f}%")
        
        # Manual Debug of Values
        predictions = trainer.predict(models, X_test)
        calibrated = trainer._calibrate_predictions(predictions)
        
        debug_df = pd.DataFrame({
            'actual': y_test.values,
            'q_50': calibrated['q_50'],
            'q_95': calibrated['q_95'],
            'q_95_raw': predictions['q_95']
        })
        
        # Check misses (Actual > Q95)
        misses = debug_df[debug_df['actual'] > debug_df['q_95']]
        print(f"Misses count: {len(misses)} / {len(debug_df)}")
        if not misses.empty:
            print("Sample Misses (Actual vs Q95_Calibrated vs Q95_Raw):")
            print(misses[['actual', 'q_95', 'q_95_raw', 'q_50']].head(5).to_string())
            print("Average Miss Magnitude:", (misses['actual'] - misses['q_95']).mean())
            
        # Check if Q95 is collapsed
        raw_width = (debug_df['q_95_raw'] - debug_df['q_50']).mean()
        cal_width = (debug_df['q_95'] - debug_df['q_50']).mean()
        print(f"Avg Q95-Q50 Width: Raw={raw_width:.2f}, Calibrated={cal_width:.2f}")
        
    # Save results
    with open('data/4_predictions/calibrated_metrics.json', 'w') as f:
        json.dump(metrics, f, indent=2)
    print("Saved metrics to data/4_predictions/calibrated_metrics.json")

if __name__ == "__main__":
    verify_coverage()
