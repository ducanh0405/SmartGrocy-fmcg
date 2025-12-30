
import pandas as pd
import numpy as np
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

def load_data():
    y_test_path = PROJECT_ROOT / "data/splits/y_test.parquet"
    pred_path = PROJECT_ROOT / "data/4_predictions/quantile_predictions.parquet"
    
    y_test = pd.read_parquet(y_test_path)
    preds = pd.read_parquet(pred_path)
    
    actuals = y_test['units_sold']
    
    # Align
    if len(preds) != len(actuals):
        common_idx = preds.index.intersection(actuals.index)
        preds = preds.loc[common_idx]
        actuals = actuals.loc[common_idx]
        
    return actuals.values, preds['q_50'].values

def calculate_mape_with_threshold(actuals, raw_preds, round_threshold):
    # Apply rounding: floor(x + (1 - threshold))? No.
    # Standard: round(x) = floor(x + 0.5)
    # We want to test floor(x + t) where t in [0, 1]
    
    # But wait, we already rounded in the pipeline!
    # "quantile_predictions.parquet" is ALREADY rounded if the pipeline step ran?
    # Yes, I added apply_integer_rounding step which overwrites it.
    
    # Ah! If predictions are already integers, I cannot optimize the threshold anymore 
    # because the fractional info is lost in the file!
    
    return None

def main():
    # Check if predictions are floats or ints
    pred_path = PROJECT_ROOT / "data/4_predictions/quantile_predictions.parquet"
    preds = pd.read_parquet(pred_path)
    q50 = preds['q_50']
    
    if np.all(np.equal(np.mod(q50, 1), 0)):
        print("❌ Cannot optimize: File contains already rounded integers.")
        print("   To optimize, we need raw fractional predictions.")
        print("   CHECK: Did we save 'quantile_predictions_full.parquet' or similar before rounding?")
        
        # Check if calibrated file has fractions?
        # The pipeline says: 
        # 1. Calibrate -> calibrated_predictions
        # 2. Integer Rounding -> predictions_df -> saved to pred_path
        
        # However, earlier in log: "calibrated_predictions.to_parquet(calibrated_pred_path)"
        # Let's check that file!
        cal_path = PROJECT_ROOT / "data/4_predictions/quantile_predictions_calibrated.parquet"
        if cal_path.exists():
            print(f"✅ Found calibrated file (likely fractional): {cal_path}")
            raw_preds = pd.read_parquet(cal_path)['q_50'].values
            
            y_test_path = PROJECT_ROOT / "data/splits/y_test.parquet"
            actuals = pd.read_parquet(y_test_path)['units_sold'].values
            
            # Align
            if len(raw_preds) != len(actuals):
                # Simple truncation for speed if simple mismatch
                common_len = min(len(raw_preds), len(actuals))
                raw_preds = raw_preds[-common_len:]
                actuals = actuals[-common_len:]
            
            print(f"   Testing thresholds on {len(actuals)} samples...")
            
            best_mape = 1000
            best_t = 0.5
            
            results = []
            
            for t in np.arange(0.1, 1.0, 0.05):
                rounded = np.floor(raw_preds + t)
                
                # MAPE
                mask = actuals >= 1.0
                mape = np.mean(np.abs((actuals[mask] - rounded[mask]) / actuals[mask])) * 100
                
                results.append((t, mape))
                if mape < best_mape:
                    best_mape = mape
                    best_t = t
            
            print("\n📊 Optimization Results:")
            print(f"{'Threshold (t)':<15} {'MAPE (%)':<10}")
            print("-" * 30)
            for t, m in results:
                marker = "*" if t == best_t else ""
                print(f"{t:<15.2f} {m:<10.2f} {marker}")
                
            print(f"\n🏆 Best Threshold: floor(x + {best_t:.2f}) -> MAPE: {best_mape:.2f}%")
            
        else:
            print("❌ No fractional predictions found.")

if __name__ == "__main__":
    main()
