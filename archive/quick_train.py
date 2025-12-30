"""Quick training script to test CQR optimizations."""
import pandas as pd
import numpy as np
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

# Load data
# Load data
print("Loading features...")
df = pd.read_parquet("data/3_features/final_selected_features.parquet")
# CRITICAL: Sort by date for time-based split
if 'date' in df.columns:
    df = df.sort_values('date').reset_index(drop=True)
    print("Sorted data by date.")

# SAMPLE DATA: Take last 20% for quick evaluation (approx 220k rows)
sample_size = int(len(df) * 0.20)
print(f"Sampling last {sample_size:,} rows for quick evaluation...")
df = df.iloc[-sample_size:].copy()
    
print(f"Loaded {len(df):,} rows, {len(df.columns)} columns")

# Prepare train/test split
from sklearn.model_selection import train_test_split

target_col = 'units_sold'
exclude_cols = ['date', 'store_id', 'sku_id', 'category', 'region', 'brand', target_col]
feature_cols = [c for c in df.columns if c not in exclude_cols and df[c].dtype in ['int64', 'float64', 'int32', 'float32']]

print(f"Features: {len(feature_cols)}")
print(f"Target: {target_col}")

X = df[feature_cols].copy()
y = df[target_col].copy()

# Fill any remaining NaN
X = X.fillna(0)

# Split
# Time-based split to prevent leakage
print("Performing Time-Based Split...")
# Assuming data is already sorted by date, but let's be safe if 'date' was in dataframe
# Since we excluded 'date' from X, we rely on index or reloading. 
# Best practice: Reload with date to sort, then split.
# BUT, quick fix: Use simple index split assuming temporal ordering in parquet (usually true for time series data pipelines)

split_point_1 = int(len(X) * 0.70)
split_point_2 = int(len(X) * 0.85)

X_train = X.iloc[:split_point_1]
y_train = y.iloc[:split_point_1]

X_val = X.iloc[split_point_1:split_point_2]
y_val = y.iloc[split_point_1:split_point_2]

X_test = X.iloc[split_point_2:]
y_test = y.iloc[split_point_2:]

print(f"Train: {len(X_train):,}, Val: {len(X_val):,}, Test: {len(X_test):,}")

# Train with new CQR config
# Import trainer using importlib to handle numeric folder name
import importlib.util
spec = importlib.util.spec_from_file_location(
    "xgboost_quantile_trainer",
    Path(__file__).parent / "src" / "5_model" / "xgboost_quantile_trainer.py"
)
trainer_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(trainer_module)
XGBoostQuantileTrainer = trainer_module.XGBoostQuantileTrainer
QuantileTrainerConfig = trainer_module.QuantileTrainerConfig

config = QuantileTrainerConfig(
    quantiles=[0.05, 0.25, 0.5, 0.75, 0.95],
    enable_cqr_calibration=True,
    cqr_target_coverage=0.90,
    cqr_calibration_size=0.15,
    num_boost_round=1000,  # Reduced for quick test - Explicit override
    early_stopping_rounds=100,
    n_jobs=12,
    # Override quantile_params to ensure 1000 iter limit is respected
    quantile_params={
        'extreme_low': {'max_depth': 12, 'learning_rate': 0.05, 'num_boost_round': 1000, 'early_stopping_rounds': 100},
        'low':         {'max_depth': 12, 'learning_rate': 0.05, 'num_boost_round': 1000, 'early_stopping_rounds': 100},
        'median':      {'max_depth': 12, 'learning_rate': 0.05, 'num_boost_round': 1000, 'early_stopping_rounds': 100},
        'high':        {'max_depth': 12, 'learning_rate': 0.05, 'num_boost_round': 1000, 'early_stopping_rounds': 100},
        'extreme_high':{'max_depth': 12, 'learning_rate': 0.05, 'num_boost_round': 1000, 'early_stopping_rounds': 100},
    }
)

print("\nTraining with CQR calibration...")
trainer = XGBoostQuantileTrainer(config=config)
models = trainer.train(X_train, y_train, X_val, y_val)

print("\nEvaluating...")
metrics = trainer.evaluate_models(models, X_test, y_test)

print("\n" + "="*60)
print("FINAL METRICS WITH CQR CALIBRATION")
print("="*60)
print(f"R²:         {metrics.get('median_r2', 0):.4f} (Target: ≥0.85)")
print(f"MAPE:       {metrics.get('median_mape', 0):.2f}% (Target: <30%)")
print(f"Coverage:   {metrics.get('coverage_90', 0):.1f}% (Target: ≥85%)")
print("="*60)

# Save metrics
import json
Path("data/4_predictions").mkdir(parents=True, exist_ok=True)
with open("data/4_predictions/evaluation_metrics.json", 'w') as f:
    json.dump(metrics, f, indent=2)
print(f"\nMetrics saved to data/4_predictions/evaluation_metrics.json")
