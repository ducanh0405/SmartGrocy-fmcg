---
description: Quy trình dự báo nhu cầu cấp Enterprise cho DataStorm
---

# Demand Forecasting Enterprise Workflow

Quy trình end-to-end cho dự báo nhu cầu FMCG với mô hình XGBoost Quantile.

## 1. Feature Engineering Pipeline

// turbo
```bash
python -c "from src.pipeline_steps import step3_feature_eng; step3_feature_eng.run()"
```

**Workstreams (WS):**
- **WS1**: Temporal features (day_of_week, month, quarter, is_weekend)
- **WS2**: Lag features (lag_1, lag_7, lag_14, lag_28)
- **WS3**: Rolling statistics (rolling_mean_7, rolling_std_14)
- **WS4**: Uncertainty-aware features
- **WS5**: Seasonal decomposition
- **WS6**: Feature selection (SelectKBest, RFE)
- **WS7**: Graph-based features (Neo4j)
- **WS8**: Advanced domain features

## 2. Model Training

// turbo
```bash
python -c "from src.pipeline_steps import step4_training; step4_training.run()"
```

**Model specifications:**
- **Algorithm**: XGBoost with Quantile Regression
- **Quantiles**: [0.05, 0.50, 0.95] → Prediction intervals
- **Hyperparameter tuning**: Optuna với 100+ trials
- **Validation**: Time-series cross-validation (5 folds)

## 3. Model Configuration

```python
from src.5_model.xgboost_quantile_trainer import (
    XGBoostQuantileTrainer, 
    QuantileTrainerConfig
)

config = QuantileTrainerConfig(
    quantiles=[0.05, 0.50, 0.95],
    n_estimators=500,
    learning_rate=0.05,
    max_depth=8,
    early_stopping_rounds=50,
    enable_leakage_detection=True,
    enable_optuna_tuning=True
)

trainer = XGBoostQuantileTrainer(config)
models, metrics = trainer.train(X_train, y_train, X_test, y_test)
```

## 4. Post-Processing

```python
from src.5_model.post_processing import ForecastPostProcessor

processor = ForecastPostProcessor()
predictions_rounded = processor.round_to_integer(predictions)
predictions_capped = processor.cap_negative_values(predictions_rounded)
```

**Rules:**
- Round predictions to integers (quantity)
- Cap negative values to 0
- Apply business constraints (min/max order quantities)

## 5. CQR Calibration (Optional)

```python
from src.5_model.cqr_calibrator import apply_cqr_calibration

calibrated_predictions = apply_cqr_calibration(
    y_train=y_train,
    predictions=predictions,
    alpha=0.1  # 90% coverage
)
```

## 6. Output Format

**File**: `data/4_predictions/demand_forecasts.json`

```json
{
  "metadata": {
    "model_version": "1.0.0",
    "timestamp": "2026-01-14T21:30:00",
    "horizon_days": 7
  },
  "predictions": [
    {
      "sku_id": "SKU001",
      "store_id": "STORE01",
      "date": "2026-01-15",
      "prediction": 150,
      "lower_bound": 120,
      "upper_bound": 180,
      "confidence_interval_width": 60
    }
  ]
}
```

## 7. Evaluation Metrics

| Metric | Target | Description |
|--------|--------|-------------|
| MAPE | < 15% | Mean Absolute Percentage Error |
| RMSE | Minimize | Root Mean Squared Error |
| R² | > 0.8 | Coefficient of determination |
| Coverage | > 90% | % predictions within PI |
| Interval Width | Minimize | Tighter intervals = better |

## 8. Multi-Step Forecasting

```python
from src.modules.demand_forecasting import MultiStepForecaster

forecaster = MultiStepForecaster(
    model_path="models/xgb_quantile",
    horizon=7
)
predictions = forecaster.predict(
    historical_data=df,
    store_ids=["STORE01", "STORE02"]
)
```
