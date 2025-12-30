
import pandas as pd
import numpy as np
import sys
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.core.config import FMCGConfig

def calculate_mape(y_true, y_pred, threshold=1.0):
    mask = y_true >= threshold
    if not np.any(mask):
        return 0.0
    return np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100

def verify_results():
    print("🔍 Verifying Integer Rounding and MAPE...")
    
    # 1. Load predictions
    pred_path = PROJECT_ROOT / "data/4_predictions/quantile_predictions.parquet"
    if not pred_path.exists():
        print(f"❌ Predictions file not found: {pred_path}")
        return

    preds = pd.read_parquet(pred_path)
    print(f"✅ Loaded {len(preds)} predictions")
    
    # 2. Check Integer Rounding
    q50 = preds['q_50']
    is_integer = np.all(np.equal(np.mod(q50, 1), 0))
    
    if is_integer:
        print("✅ Integer Rounding Verified: All q_50 predictions are integers.")
    else:
        non_int_count = np.sum(np.not_equal(np.mod(q50, 1), 0))
        print(f"❌ Integer Rounding FAILED: {non_int_count} values are not integers.")
        print("Example non-integers:", q50[np.not_equal(np.mod(q50, 1), 0)].head().values)

    # 3. Load Actuals (re-create test split logic simply or load from processed data)
    # Since loading exact test split might be complex without DataLoader, 
    # we can try to align by index if index is preserved, OR load y_test from somewhere.
    # The predictions file usually preserves the index.
    # Let's try to load the master table and join by index.
    
    try:
        # Load y_test directly from splits
        y_test_path = PROJECT_ROOT / "data/splits/y_test.parquet"
        y_test = pd.read_parquet(y_test_path)
        actuals = y_test['units_sold']
        
        print(f"✅ Loaded {len(actuals)} actuals from y_test.parquet")
        
        # Ensure alignment (predictions might be larger or same size)
        # Usually pipeline saves predictions for X_test
        if len(preds) != len(actuals):
            print(f"⚠️ Size mismatch: Preds {len(preds)} vs Actuals {len(actuals)}")
            # Try to match index
            common_idx = preds.index.intersection(actuals.index)
            print(f"   Matching on {len(common_idx)} common indices...")
            preds = preds.loc[common_idx]
            actuals = actuals.loc[common_idx]
        
        # 4. Calculate MAPE
        mape = calculate_mape(actuals.values, preds['q_50'].values)
        wmape = np.sum(np.abs(actuals.values - preds['q_50'].values)) / np.sum(actuals.values) * 100
        
        print(f"\n📊 MANUAL METRIC CALCULATION:")
        print(f"   MAPE (Threshold=1.0): {mape:.2f}%")
        print(f"   WMAPE: {wmape:.2f}%")
        
        if mape < 30.0:
            print("🎉 SUCCESS: MAPE < 30%")
        else:
            print(f"⚠️ FAIL: MAPE is still {mape:.2f}%")
            
    except Exception as e:
        print(f"⚠️ Could not load actuals: {e}")

if __name__ == "__main__":
    verify_results()
