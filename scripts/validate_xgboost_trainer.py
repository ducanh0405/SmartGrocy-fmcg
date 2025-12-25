#!/usr/bin/env python3
"""
XGBoost Quantile Trainer Validation Script

Validates that the XGBoost trainer produces correct output format and behavior:
1. Output format matches expected (DataFrame with Q05-Q95 columns)
2. Quantile ordering preserved (Q05 ≤ Q25 ≤ Q50 ≤ Q75 ≤ Q95)
3. Save/load works correctly
4. Evaluation metrics are calculated properly
"""

import sys
import tempfile
from pathlib import Path
import numpy as np
import pandas as pd

# Add src to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'src' / '5_model'))

from xgboost_quantile_trainer import XGBoostQuantileTrainer, QuantileTrainerConfig, TrainingResult


def create_synthetic_data(n_samples=1000, n_features=10):
    """Create synthetic data for testing."""
    np.random.seed(42)
    
    X = pd.DataFrame(
        np.random.randn(n_samples, n_features),
        columns=[f'feature_{i}' for i in range(n_features)]
    )
    
    # Create target with some correlation to features
    y = pd.Series(
        X['feature_0'] * 2 + X['feature_1'] * 1.5 + np.random.randn(n_samples) * 0.5,
        name='target'
    )
    
    return X, y


def validate_output_format(predictions: pd.DataFrame) -> bool:
    """Validate output format matches expected structure."""
    expected_columns = ['q_05', 'q_25', 'q_50', 'q_75', 'q_95']
    
    if list(predictions.columns) != expected_columns:
        print(f"❌ FAIL: Column mismatch. Expected {expected_columns}, got {list(predictions.columns)}")
        return False
    
    print(f"✅ PASS: Output format correct with columns {expected_columns}")
    return True


def validate_quantile_ordering(predictions: pd.DataFrame) -> bool:
    """Validate quantile ordering is preserved."""
    violations = 0
    
    # Check Q05 <= Q25
    mask = predictions['q_05'] > predictions['q_25']
    if mask.any():
        violations += mask.sum()
        print(f"❌ Q05 > Q25 violations: {mask.sum()}")
    
    # Check Q25 <= Q50
    mask = predictions['q_25'] > predictions['q_50']
    if mask.any():
        violations += mask.sum()
        print(f"❌ Q25 > Q50 violations: {mask.sum()}")
    
    # Check Q50 <= Q75
    mask = predictions['q_50'] > predictions['q_75']
    if mask.any():
        violations += mask.sum()
        print(f"❌ Q50 > Q75 violations: {mask.sum()}")
    
    # Check Q75 <= Q95
    mask = predictions['q_75'] > predictions['q_95']
    if mask.any():
        violations += mask.sum()
        print(f"❌ Q75 > Q95 violations: {mask.sum()}")
    
    if violations == 0:
        print("✅ PASS: Quantile ordering preserved (Q05 ≤ Q25 ≤ Q50 ≤ Q75 ≤ Q95)")
        return True
    else:
        print(f"❌ FAIL: {violations} total ordering violations")
        return False


def validate_save_load(trainer: XGBoostQuantileTrainer, models: dict, X_test: pd.DataFrame) -> bool:
    """Validate save/load functionality."""
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)
        
        # Save models
        trainer.save_models(models, temp_path)
        
        # Check files exist
        expected_files = [
            'xgboost_quantile_q_05.json',
            'xgboost_quantile_q_25.json',
            'xgboost_quantile_q_50.json',
            'xgboost_quantile_q_75.json',
            'xgboost_quantile_q_95.json',
            'training_metadata.json'
        ]
        
        missing_files = []
        for f in expected_files:
            if not (temp_path / f).exists():
                missing_files.append(f)
        
        if missing_files:
            print(f"❌ FAIL: Missing files after save: {missing_files}")
            return False
        
        # Load models
        loaded_models = trainer.load_models(temp_path)
        
        if len(loaded_models) != 5:
            print(f"❌ FAIL: Expected 5 loaded models, got {len(loaded_models)}")
            return False
        
        # Create wrapped models for prediction (need to wrap in TrainingResult for predict)
        wrapped_models = {}
        for q, model in loaded_models.items():
            wrapped_models[q] = TrainingResult(
                model=model,
                quantile=q,
                training_time_seconds=0,
                best_iteration=0,
                best_score=0
            )
        
        # Get predictions from loaded models
        original_preds = trainer.predict(models, X_test)
        loaded_preds = trainer.predict(wrapped_models, X_test)
        
        # Check predictions match
        if not np.allclose(original_preds.values, loaded_preds.values, rtol=1e-5):
            print("❌ FAIL: Predictions from loaded models don't match original")
            return False
        
        print("✅ PASS: Save/load functionality works correctly")
        return True


def validate_evaluation_metrics(metrics: dict) -> bool:
    """Validate evaluation metrics are calculated properly."""
    required_metrics = ['median_r2', 'median_mape', 'mean_coverage', 'mean_mae']
    
    missing = [m for m in required_metrics if m not in metrics]
    if missing:
        print(f"❌ FAIL: Missing metrics: {missing}")
        return False
    
    # Check R² is reasonable
    r2 = metrics['median_r2']
    if not -1 <= r2 <= 1:
        print(f"❌ FAIL: R² out of range: {r2}")
        return False
    
    # Check MAPE is non-negative
    mape = metrics['median_mape']
    if mape < 0:
        print(f"❌ FAIL: MAPE is negative: {mape}")
        return False
    
    # Check coverage is between 0 and 1
    coverage = metrics['mean_coverage']
    if not 0 <= coverage <= 1:
        print(f"❌ FAIL: Coverage out of range: {coverage}")
        return False
    
    print(f"✅ PASS: Evaluation metrics calculated correctly")
    print(f"   R²: {r2:.4f}, MAPE: {mape:.2f}%, Coverage: {coverage:.2%}")
    return True


def main():
    """Run all validation tests."""
    print("=" * 60)
    print("XGBOOST QUANTILE TRAINER VALIDATION")
    print("=" * 60)
    
    # Create synthetic data
    print("\n📊 Creating synthetic data...")
    X, y = create_synthetic_data(n_samples=2000, n_features=10)
    
    # Split data
    split_idx = int(0.8 * len(X))
    X_train, X_test = X[:split_idx], X[split_idx:]
    y_train, y_test = y[:split_idx], y[split_idx:]
    
    print(f"   Train: {len(X_train)} samples, Test: {len(X_test)} samples")
    
    # Create trainer with fast config for testing
    print("\n🔧 Creating trainer...")
    config = QuantileTrainerConfig(
        quantiles=[0.05, 0.25, 0.5, 0.75, 0.95],
        num_boost_round=100,  # Reduced for fast testing
        early_stopping_rounds=10,
        quantile_params={
            'extreme': {'max_depth': 6, 'learning_rate': 0.2, 'num_boost_round': 100, 'early_stopping_rounds': 10},
            'middle': {'max_depth': 6, 'learning_rate': 0.2, 'num_boost_round': 100, 'early_stopping_rounds': 10},
            'median': {'max_depth': 6, 'learning_rate': 0.2, 'num_boost_round': 100, 'early_stopping_rounds': 10}
        }
    )
    trainer = XGBoostQuantileTrainer(config)
    
    # Train models
    print("\n🚀 Training models...")
    models = trainer.train(X_train, y_train, X_test, y_test)
    print(f"   Trained {len(models)} quantile models")
    
    # Generate predictions
    print("\n📈 Generating predictions...")
    predictions = trainer.predict(models, X_test)
    
    # Run validation tests
    print("\n" + "=" * 60)
    print("VALIDATION RESULTS")
    print("=" * 60)
    
    results = []
    
    # Test 1: Output format
    print("\n📋 Test 1: Output Format")
    results.append(validate_output_format(predictions))
    
    # Test 2: Quantile ordering
    print("\n📋 Test 2: Quantile Ordering")
    results.append(validate_quantile_ordering(predictions))
    
    # Test 3: Save/Load
    print("\n📋 Test 3: Save/Load Functionality")
    results.append(validate_save_load(trainer, models, X_test))
    
    # Test 4: Evaluation metrics
    print("\n📋 Test 4: Evaluation Metrics")
    metrics = trainer.evaluate_models(models, X_test, y_test)
    results.append(validate_evaluation_metrics(metrics))
    
    # Summary
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    
    passed = sum(results)
    total = len(results)
    
    if passed == total:
        print(f"\n✅ ALL TESTS PASSED ({passed}/{total})")
        print("\n🎉 XGBoost Quantile Trainer is ready for use!")
        return 0
    else:
        print(f"\n❌ SOME TESTS FAILED ({passed}/{total} passed)")
        return 1


if __name__ == "__main__":
    sys.exit(main())
