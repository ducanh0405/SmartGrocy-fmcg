#!/usr/bin/env python3
"""
MACHINE LEARNING MODEL TRAINER
==============================

Trains and evaluates ML models for FMCG sales forecasting.
Supports multiple algorithms with hyperparameter optimization.
"""

import pandas as pd
import numpy as np
from typing import Dict, Any, Optional, Tuple, List
from pathlib import Path
import joblib
import time
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import (
    mean_absolute_error,
    mean_absolute_percentage_error,
    mean_squared_error,
    r2_score
)

from src.core.utils.time_series_metrics import TimeSeriesMetrics


class ModelTrainer:
    """ML Model Trainer for FMCG Sales Forecasting."""

    def __init__(self, config=None):
        """Initialize trainer with configuration."""
        self.config = config
        self.model = None
        self.feature_names = None
        self.training_metadata = {}

    def create_model(self, model_type: str = None) -> object:
        """
        Create ML model based on configuration.

        Args:
            model_type: Type of model to create (optional, uses config default)

        Returns:
            Initialized model object
        """
        if model_type is None and self.config:
            model_type = self.config.model.model_type.value
        elif model_type is None:
            model_type = 'random_forest'

        print(f" Creating {model_type.upper()} model...")

        if model_type == 'random_forest':
            model = RandomForestRegressor(
                n_estimators=self.config.model.rf_n_estimators if self.config else 200,
                max_depth=self.config.model.rf_max_depth if self.config else 15,
                min_samples_split=self.config.model.rf_min_samples_split if self.config else 50,
                min_samples_leaf=self.config.model.rf_min_samples_leaf if self.config else 20,
                random_state=self.config.model.random_state if self.config else 42,
                n_jobs=self.config.pipeline.n_jobs if self.config else -1
            )

        elif model_type == 'xgboost':
            try:
                from xgboost import XGBRegressor
                model = XGBRegressor(
                    n_estimators=self.config.model.xgb_n_estimators if self.config else 200,
                    max_depth=self.config.model.xgb_max_depth if self.config else 6,
                    learning_rate=self.config.model.xgb_learning_rate if self.config else 0.1,
                    subsample=self.config.model.xgb_subsample if self.config else 0.8,
                    random_state=self.config.model.random_state if self.config else 42,
                    n_jobs=self.config.pipeline.n_jobs if self.config else -1
                )
            except ImportError:
                raise ImportError("XGBoost not installed. Install with: pip install xgboost")

        elif model_type == 'lightgbm':
            try:
                from lightgbm import LGBMRegressor
                model = LGBMRegressor(
                    n_estimators=self.config.model.lgb_n_estimators if self.config else 200,
                    max_depth=self.config.model.lgb_max_depth if self.config else 10,
                    learning_rate=self.config.model.lgb_learning_rate if self.config else 0.1,
                    random_state=self.config.model.random_state if self.config else 42,
                    n_jobs=self.config.pipeline.n_jobs if self.config else 1
                )
            except ImportError:
                raise ImportError("LightGBM not installed. Install with: pip install lightgbm")

        elif model_type == 'catboost':
            try:
                from catboost import CatBoostRegressor
                model = CatBoostRegressor(
                    iterations=self.config.model.cb_iterations if self.config else 200,
                    depth=self.config.model.cb_depth if self.config else 6,
                    learning_rate=self.config.model.cb_learning_rate if self.config else 0.1,
                    random_state=self.config.model.random_state if self.config else 42,
                    thread_count=self.config.pipeline.n_jobs if self.config else -1,
                    verbose=False  # Reduce output
                )
            except ImportError:
                raise ImportError("CatBoost not installed. Install with: pip install catboost")

        else:
            raise ValueError(f"Unsupported model type: {model_type}")

        return model

    def train_model(
        self,
        X_train: pd.DataFrame,
        y_train: pd.Series,
        X_test: pd.DataFrame = None,
        y_test: pd.Series = None,
        model_type: str = None
    ) -> Dict[str, Any]:
        """
        Train ML model and evaluate performance.

        Args:
            X_train: Training features
            y_train: Training target
            X_test: Test features (optional)
            y_test: Test target (optional)
            model_type: Type of model to train

        Returns:
            Training results and metadata
        """
        print(" STARTING MODEL TRAINING")
        print("=" * 50)

        start_time = time.time()

        # Create model
        self.model = self.create_model(model_type)
        self.feature_names = X_train.columns.tolist()

        # Train model
        print(f"Training on {len(X_train)} samples with {len(self.feature_names)} features...")
        self.model.fit(X_train, y_train)

        training_time = time.time() - start_time

        # Get training predictions
        train_pred = self.model.predict(X_train)

        # Calculate training metrics
        train_metrics = self._calculate_metrics(y_train, train_pred, "Training", y_train)

        results = {
            'model_type': model_type or 'random_forest',
            'training_time_seconds': training_time,
            'feature_count': len(self.feature_names),
            'training_samples': len(X_train),
            'feature_names': self.feature_names,
            'training_metrics': train_metrics,
            'test_metrics': None
        }

        # Evaluate on test set if provided
        if X_test is not None and y_test is not None:
            print("\n Evaluating on test set...")
            test_pred = self.model.predict(X_test)
            test_metrics = self._calculate_metrics(y_test, test_pred, "Test")
            results['test_metrics'] = test_metrics
            results['test_samples'] = len(X_test)

            # Calculate overfitting indicators
            overfitting = self._check_overfitting(train_metrics, test_metrics)
            results['overfitting_indicators'] = overfitting

        # Store metadata
        self.training_metadata = results

        print("\n MODEL TRAINING COMPLETED")
        print(".1f")
        if results['test_metrics']:
            print(".4f")
            print(".4f")
        return results

    def _calculate_metrics(self, y_true: pd.Series, y_pred: np.ndarray, dataset_name: str, y_train_for_mase: pd.Series = None) -> Dict[str, float]:
        """Calculate comprehensive evaluation metrics including time series metrics."""
        y_true_array = np.array(y_true)
        y_pred_array = np.array(y_pred)

        # Basic regression metrics
        mae = mean_absolute_error(y_true, y_pred)

        # Safe MAPE calculation to avoid division by zero and extreme values
        y_true_safe = np.where(y_true_array == 0, 1e-10, y_true_array)
        abs_pct_errors = np.abs((y_true_array - y_pred_array) / y_true_safe)
        abs_pct_errors = np.clip(abs_pct_errors, 0, 1.0)
        mape = np.mean(abs_pct_errors) * 100

        mse = mean_squared_error(y_true, y_pred)
        rmse = np.sqrt(mse)
        r2 = r2_score(y_true, y_pred)

        # Time Series Metrics
        # sMAPE (Symmetric Mean Absolute Percentage Error)
        denominator = np.abs(y_true_array) + np.abs(y_pred_array)
        safe_denominator = np.where(denominator == 0, 1e-10, denominator)
        smape = np.mean(2 * np.abs(y_true_array - y_pred_array) / safe_denominator) * 100

        # RMSLE (Root Mean Square Logarithmic Error) - avoid log(0)
        y_true_log = np.log1p(np.maximum(y_true_array, 0))  # log(1+x) to handle zeros
        y_pred_log = np.log1p(np.maximum(y_pred_array, 0))
        rmsle = np.sqrt(np.mean((y_true_log - y_pred_log) ** 2))

        # Directional Accuracy - percentage of times prediction direction matches actual
        y_true_diff = np.diff(y_true_array)
        y_pred_diff = np.diff(y_pred_array)
        directional_accuracy = np.mean((y_true_diff * y_pred_diff) > 0) * 100

        # MASE (Mean Absolute Scaled Error) - requires training data for naive forecast
        mase = None
        if y_train_for_mase is not None and len(y_train_for_mase) > 0:
            try:
                # Use proper MASE calculation from TimeSeriesMetrics
                y_train_array = np.array(y_train_for_mase)
                mase = TimeSeriesMetrics.mase(y_true_array, y_pred_array, y_train_array)
            except Exception as e:
                print(f"Warning: Could not calculate MASE: {e}")
                mase = None

        # Additional metrics for sales forecasting
        y_mean = y_true.mean()
        mae_scaled = mae / y_mean if y_mean != 0 else float('inf')
        rmse_scaled = rmse / y_mean if y_mean != 0 else float('inf')
        nrmse = rmse / (y_true.max() - y_true.min()) if (y_true.max() - y_true.min()) != 0 else float('inf')

        metrics = {
            # Regression metrics
            'mae': mae,
            'mape': mape,
            'mse': mse,
            'rmse': rmse,
            'r2': r2,
            'mae_scaled': mae_scaled,
            'rmse_scaled': rmse_scaled,
            'nrmse': nrmse,

            # Time series metrics
            'smape': smape,
            'mase': mase,
            'rmsle': rmsle,
            'directional_accuracy': directional_accuracy,
            'mase': mase,

            # Statistical metrics
            'mean_actual': float(y_true.mean()),
            'std_actual': float(y_true.std()),
            'mean_predicted': float(np.mean(y_pred)),
            'std_predicted': float(np.std(y_pred)),
            'min_actual': float(y_true.min()),
            'max_actual': float(y_true.max()),
        }

        print(f"{dataset_name} Metrics:")
        print(f"   MAE: {mae:.2f} ({mae_scaled:.1%} of mean)")
        print(f"   MAPE: {mape:.4f} ({mape:.2%})")
        print(f"   sMAPE: {smape:.4f} ({smape:.2%})")
        if mase is not None:
            print(f"   MASE: {mase:.4f} ({'Better than naive' if mase < 1 else 'Worse than naive'})")
        print(f"   RMSE: {rmse:.2f} ({rmse_scaled:.1%} of mean)")
        print(f"   R²: {r2:.4f}")
        print(f"   RMSLE: {rmsle:.4f}")
        print(f"   Directional Accuracy: {directional_accuracy:.1f}%")
        if mase is not None:
            print(f"   MASE: {mase:.4f}")

        return metrics

    def _check_overfitting(self, train_metrics: Dict, test_metrics: Dict) -> Dict[str, Any]:
        """Check for overfitting indicators."""
        overfitting = {}

        # Compare train vs test performance
        overfitting['train_test_mape_diff'] = train_metrics['mape'] - test_metrics['mape']
        overfitting['train_test_r2_diff'] = train_metrics['r2'] - test_metrics['r2']

        # Overfitting indicators
        overfitting['potential_overfitting'] = (
            train_metrics['r2'] > 0.95 and test_metrics['r2'] < 0.8
        ) or (
            abs(overfitting['train_test_mape_diff']) > 0.05
        )

        overfitting['severe_overfitting'] = (
            train_metrics['r2'] - test_metrics['r2'] > 0.3
        )

        return overfitting

    def save_model(self, output_path: Path = None) -> str:
        """Save trained model to disk."""
        if self.model is None:
            raise ValueError("No trained model to save")

        if output_path is None and self.config:
            # Create timestamped filename
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            model_name = f"{self.training_metadata.get('model_type', 'model')}_{timestamp}.pkl"
            output_path = self.config.data_paths.models_dir / model_name
        elif output_path is None:
            output_path = Path("models/trained_model.pkl")

        # Ensure directory exists
        output_path.parent.mkdir(exist_ok=True, parents=True)

        # Save model and metadata
        model_data = {
            'model': self.model,
            'feature_names': self.feature_names,
            'training_metadata': self.training_metadata,
            'config': self.config.__dict__ if self.config else None,
            'timestamp': datetime.now().isoformat()
        }

        joblib.dump(model_data, output_path)
        print(f" Model saved to: {output_path}")

        return str(output_path)

    def load_model(self, model_path: Path) -> None:
        """Load trained model from disk."""
        if not model_path.exists():
            raise FileNotFoundError(f"Model file not found: {model_path}")

        model_data = joblib.load(model_path)

        self.model = model_data['model']
        self.feature_names = model_data['feature_names']
        self.training_metadata = model_data.get('training_metadata', {})

        print(f" Model loaded from: {model_path}")
        print(f"   Model type: {self.training_metadata.get('model_type', 'unknown')}")
        print(f"   Features: {len(self.feature_names)}")
        print(f"   Training samples: {self.training_metadata.get('training_samples', 'unknown')}")

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """Make predictions with trained model."""
        if self.model is None:
            raise ValueError("No trained model available")

        # Ensure feature compatibility
        missing_features = set(self.feature_names) - set(X.columns)
        extra_features = set(X.columns) - set(self.feature_names)

        if missing_features:
            raise ValueError(f"Missing features in input: {missing_features}")

        if extra_features:
            print(f"  Ignoring extra features: {extra_features}")
            X = X[self.feature_names]

        # Make predictions
        predictions = self.model.predict(X)

        # Apply prediction constraints
        if self.config:
            min_pred = self.config.model.min_prediction
            max_pred = self.config.model.max_prediction
            predictions = np.clip(predictions, min_pred, max_pred)

        return predictions

    def get_feature_importance(self, top_n: int = 20) -> pd.DataFrame:
        """Get feature importance rankings."""
        if self.model is None:
            raise ValueError("No trained model available")

        if not hasattr(self.model, 'feature_importances_'):
            raise ValueError("Model does not support feature importance")

        importance_scores = self.model.feature_importances_

        feature_importance = pd.DataFrame({
            'feature': self.feature_names,
            'importance': importance_scores
        }).sort_values('importance', ascending=False)

        return feature_importance.head(top_n)

    def get_shap_importance(self, X_data: pd.DataFrame, max_evals: int = 100) -> pd.DataFrame:
        """
        Calculate SHAP feature importance.

        Args:
            X_data: Sample data for SHAP calculation
            max_evals: Maximum evaluations for SHAP

        Returns:
            DataFrame with SHAP feature importance
        """
        try:
            import shap

            # Use a sample for SHAP to avoid computation issues
            sample_size = min(100, len(X_data))
            X_sample = X_data.sample(n=sample_size, random_state=42)

            print(f"Calculating SHAP values on {sample_size} samples...")

            # Create appropriate explainer based on model type
            if hasattr(self.model, 'predict_proba'):
                explainer = shap.TreeExplainer(self.model)
            else:
                explainer = shap.Explainer(self.model)

            # Calculate SHAP values
            shap_values = explainer(X_sample, max_evals=max_evals)

            # Get mean absolute SHAP values for each feature
            if hasattr(shap_values, 'values'):
                if len(shap_values.values.shape) == 3:  # Multi-output
                    shap_importance = np.abs(shap_values.values).mean(axis=(0, 1))
                else:  # Single output
                    shap_importance = np.abs(shap_values.values).mean(axis=0)
            else:
                shap_importance = np.abs(shap_values).mean(axis=0)

            # Create importance dataframe
            shap_df = pd.DataFrame({
                'feature': X_sample.columns,
                'shap_importance': shap_importance
            }).sort_values('shap_importance', ascending=False)

            print(f" SHAP analysis completed for {len(shap_df)} features")
            return shap_df

        except ImportError:
            print(" SHAP not available. Install with: pip install shap")
            return self.get_feature_importance()  # Fallback to regular importance
        except Exception as e:
            print(f" SHAP calculation failed: {e}")
            return self.get_feature_importance()  # Fallback to regular importance

    def calculate_business_metrics(self, predictions: np.ndarray, actuals: pd.Series, unit_cost: float = 10.0, selling_price: float = 15.0) -> Dict[str, float]:
        """
        Calculate business impact metrics for FMCG sales forecasting.

        Args:
            predictions: Model predictions
            actuals: Actual values
            unit_cost: Cost per unit (default $10)
            selling_price: Selling price per unit (default $15)

        Returns:
            Dictionary with business metrics
        """
        pred_array = np.array(predictions)
        actual_array = np.array(actuals)

        # Revenue calculations
        actual_revenue = actual_array * selling_price
        predicted_revenue = pred_array * selling_price
        revenue_error = predicted_revenue - actual_revenue

        # Cost calculations
        actual_cost = actual_array * unit_cost
        predicted_cost = pred_array * unit_cost
        cost_error = predicted_cost - actual_cost

        # Profit calculations (revenue - cost)
        actual_profit = actual_revenue - actual_cost
        predicted_profit = predicted_revenue - predicted_cost
        profit_error = predicted_profit - actual_profit

        # Stockout analysis (predicted < actual demand = stockout)
        stockouts = np.sum(pred_array < actual_array)
        stockout_rate = stockouts / len(actual_array) * 100

        # Overstock analysis (predicted > actual demand)
        overstocks = np.sum(pred_array > actual_array)
        overstock_rate = overstocks / len(actual_array) * 100

        # Service level (ability to meet demand)
        service_level = np.sum(pred_array >= actual_array) / len(actual_array) * 100

        # Inventory turnover (rough estimate)
        avg_inventory = (pred_array + actual_array) / 2
        inventory_turnover = np.sum(actual_array) / np.mean(avg_inventory) if np.mean(avg_inventory) != 0 else float('inf')

        business_metrics = {
            # Revenue metrics
            'total_actual_revenue': float(np.sum(actual_revenue)),
            'total_predicted_revenue': float(np.sum(predicted_revenue)),
            'revenue_mae': float(mean_absolute_error(actual_revenue, predicted_revenue)),
            'revenue_mape': float(np.mean(np.abs(revenue_error / np.where(actual_revenue == 0, 1e-10, actual_revenue))) * 100),

            # Profit metrics
            'total_actual_profit': float(np.sum(actual_profit)),
            'total_predicted_profit': float(np.sum(predicted_profit)),
            'profit_mae': float(mean_absolute_error(actual_profit, predicted_profit)),
            'profit_impact_pct': float(np.sum(profit_error) / np.sum(actual_profit) * 100) if np.sum(actual_profit) != 0 else 0,

            # Inventory metrics
            'stockout_count': int(stockouts),
            'stockout_rate_pct': float(stockout_rate),
            'overstock_count': int(overstocks),
            'overstock_rate_pct': float(overstock_rate),
            'service_level_pct': float(service_level),
            'inventory_turnover': float(inventory_turnover),

            # Unit economics
            'unit_cost': unit_cost,
            'selling_price': selling_price,
            'gross_margin': (selling_price - unit_cost) / selling_price * 100,
        }

        print("Business Impact Metrics:")
        print(f"   Revenue MAE: ${business_metrics['revenue_mae']:,.0f}")
        print(f"   Profit Impact: {business_metrics['profit_impact_pct']:+.1f}%")
        print(f"   Stockout Rate: {business_metrics['stockout_rate_pct']:.1f}%")
        print(f"   Service Level: {business_metrics['service_level_pct']:.1f}%")

        return business_metrics

    def error_analysis_by_groups(self, predictions: np.ndarray, actuals: pd.Series, groups: pd.DataFrame) -> Dict[str, pd.DataFrame]:
        """
        Perform error analysis by different grouping variables.

        Args:
            predictions: Model predictions
            actuals: Actual values
            groups: DataFrame with grouping columns (store_id, category, etc.)

        Returns:
            Dictionary with error analysis by group
        """
        pred_array = np.array(predictions)
        actual_array = np.array(actuals)

        # Calculate errors
        abs_errors = np.abs(actual_array - pred_array)
        pct_errors = np.abs((actual_array - pred_array) / np.where(actual_array == 0, 1e-10, actual_array)) * 100

        # Create analysis dataframe
        analysis_df = pd.DataFrame({
            'actual': actual_array,
            'predicted': pred_array,
            'abs_error': abs_errors,
            'pct_error': pct_errors,
            'over_prediction': pred_array > actual_array,
            'under_prediction': pred_array < actual_array
        })

        # Add group columns
        for col in groups.columns:
            analysis_df[col] = groups[col].values

        error_analysis = {}

        # Analysis by each group
        for group_col in groups.columns:
            group_analysis = []

            for group_value, group_data in analysis_df.groupby(group_col):
                metrics = {
                    'group': group_value,
                    'count': len(group_data),
                    'mae': group_data['abs_error'].mean(),
                    'mape': group_data['pct_error'].mean(),
                    'rmse': np.sqrt((group_data['abs_error'] ** 2).mean()),
                    'r2': 1 - (group_data['abs_error'] ** 2).sum() / ((group_data['actual'] - group_data['actual'].mean()) ** 2).sum() if group_data['actual'].var() != 0 else 0,
                    'over_prediction_rate': group_data['over_prediction'].mean() * 100,
                    'under_prediction_rate': group_data['under_prediction'].mean() * 100,
                    'avg_actual': group_data['actual'].mean(),
                    'avg_predicted': group_data['predicted'].mean()
                }
                group_analysis.append(metrics)

            error_analysis[group_col] = pd.DataFrame(group_analysis).sort_values('mae', ascending=False)

        # Summary statistics
        print("\nError Analysis Summary:")
        for group_name, analysis in error_analysis.items():
            worst_group = analysis.iloc[0]
            print(f"   {group_name.title()} - Worst: {worst_group['group']} (MAE: {worst_group['mae']:.2f})")

        return error_analysis

    def time_series_cross_validation(self, X: pd.DataFrame, y: pd.Series, n_splits: int = 5, model_type: str = None) -> Dict[str, Any]:
        """
        Perform time series cross-validation for stability assessment.

        Args:
            X: Features
            y: Target
            n_splits: Number of CV folds
            model_type: Model type to use

        Returns:
            CV results with stability metrics
        """
        print(f" Performing {n_splits}-fold time series cross-validation...")

        # Sort by time if we have date column
        if 'date' in X.columns:
            sort_cols = ['date']
            if 'store_id' in X.columns:
                sort_cols.append('store_id')
            if 'sku_id' in X.columns:
                sort_cols.append('sku_id')

            combined = pd.concat([X, y], axis=1).sort_values(sort_cols).reset_index(drop=True)
            X_sorted = combined.drop(y.name, axis=1)
            y_sorted = combined[y.name]
        else:
            X_sorted, y_sorted = X, y

        n_samples = len(X_sorted)
        fold_size = n_samples // n_splits

        cv_scores = []
        fold_metrics = []

        for fold in range(n_splits):
            # Time series split: train on past, test on future
            test_start = (fold + 1) * fold_size
            test_end = min((fold + 2) * fold_size, n_samples) if fold < n_splits - 1 else n_samples

            train_idx = list(range(test_start))
            test_idx = list(range(test_start, test_end))

            if len(train_idx) == 0 or len(test_idx) == 0:
                continue

            X_train_fold = X_sorted.iloc[train_idx]
            y_train_fold = y_sorted.iloc[train_idx]
            X_test_fold = X_sorted.iloc[test_idx]
            y_test_fold = y_sorted.iloc[test_idx]

            # Remove date columns for training
            date_cols = [col for col in X_train_fold.columns if 'date' in col.lower()]
            if date_cols:
                X_train_fold = X_train_fold.drop(columns=date_cols)
                X_test_fold = X_test_fold.drop(columns=date_cols)

            # Train model
            fold_model = self.create_model(model_type)
            fold_model.fit(X_train_fold, y_train_fold)

            # Predict
            y_pred_fold = fold_model.predict(X_test_fold)

            # Calculate metrics
            fold_mae = mean_absolute_error(y_test_fold, y_pred_fold)
            fold_mape = np.mean(np.abs((y_test_fold - y_pred_fold) / np.where(y_test_fold == 0, 1e-10, y_test_fold))) * 100
            fold_rmse = np.sqrt(mean_squared_error(y_test_fold, y_pred_fold))
            fold_r2 = r2_score(y_test_fold, y_pred_fold)

            fold_result = {
                'fold': fold + 1,
                'mae': fold_mae,
                'mape': fold_mape,
                'rmse': fold_rmse,
                'r2': fold_r2,
                'train_samples': len(train_idx),
                'test_samples': len(test_idx)
            }

            fold_metrics.append(fold_result)
            cv_scores.append(fold_mape)  # Use MAPE as primary metric

        # Calculate stability metrics
        cv_mean = np.mean(cv_scores)
        cv_std = np.std(cv_scores)
        cv_cv = cv_std / cv_mean if cv_mean != 0 else float('inf')  # Coefficient of variation

        stability_assessment = {
            'mean_cv_score': cv_mean,
            'std_cv_score': cv_std,
            'coefficient_of_variation': cv_cv,
            'stability_rating': 'HIGH' if cv_cv < 0.05 else ('MEDIUM' if cv_cv < 0.10 else 'LOW'),
            'cv_folds_completed': len(cv_scores)
        }

        print(f" CV completed: {cv_mean:.2f}% ± {cv_std:.2f}% (CV = {cv_cv:.1%})")
        print(f"   Stability: {stability_assessment['stability_rating']}")

        return {
            'fold_results': fold_metrics,
            'stability_metrics': stability_assessment
        }

    def train_multiple_models_parallel(
        self,
        X_train: pd.DataFrame,
        y_train: pd.Series,
        X_test: pd.DataFrame = None,
        y_test: pd.Series = None,
        model_types: List[str] = None,
        max_workers: int = None
    ) -> Dict[str, Dict[str, Any]]:
        """
        Train multiple models in parallel for comparison.

        Args:
            X_train: Training features
            y_train: Training target
            X_test: Test features (optional)
            y_test: Test target (optional)
            model_types: List of model types to train
            max_workers: Maximum number of parallel workers

        Returns:
            Dictionary with results for each model
        """
        if model_types is None:
            model_types = ['random_forest', 'xgboost', 'lightgbm', 'catboost']

        if max_workers is None:
            max_workers = min(len(model_types), 4)  # Default to 4 or number of models

        print(f" TRAINING {len(model_types)} MODELS IN PARALLEL")
        print(f"   Models: {', '.join(model_types)}")
        print(f"   Workers: {max_workers}")
        print("=" * 60)

        results = {}

        def train_single_model(model_type):
            """Train a single model and return results."""
            try:
                print(f"Training {model_type.upper()}...")
                start_time = time.time()

                # Create and train model
                model = self.create_model(model_type)
                model.fit(X_train, y_train)

                training_time = time.time() - start_time

                # Get predictions
                train_pred = model.predict(X_train)

                # Calculate training metrics
                train_metrics = self._calculate_metrics(y_train, train_pred, f"{model_type.upper()} Training")

                model_results = {
                    'model_type': model_type,
                    'training_time_seconds': training_time,
                    'feature_count': len(X_train.columns),
                    'training_samples': len(X_train),
                    'training_metrics': train_metrics,
                    'test_metrics': None,
                    'status': 'success'
                }

                # Evaluate on test set if provided
                if X_test is not None and y_test is not None:
                    test_pred = model.predict(X_test)
                    test_metrics = self._calculate_metrics(y_test, test_pred, f"{model_type.upper()} Test")
                    model_results['test_metrics'] = test_metrics
                    model_results['test_samples'] = len(X_test)

                    # Check overfitting
                    overfitting = self._check_overfitting(train_metrics, test_metrics)
                    model_results['overfitting_indicators'] = overfitting

                return model_type, model_results, model

            except Exception as e:
                error_msg = f"Failed to train {model_type}: {str(e)}"
                print(f" {error_msg}")
                return model_type, {
                    'model_type': model_type,
                    'status': 'failed',
                    'error': str(e)
                }, None

        # Train models in parallel
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_model = {
                executor.submit(train_single_model, model_type): model_type
                for model_type in model_types
            }

            for future in as_completed(future_to_model):
                model_type, model_results, trained_model = future.result()
                results[model_type] = model_results

                if model_results['status'] == 'success':
                    print(f" {model_type.upper()} completed in {model_results['training_time_seconds']:.1f}s")
                else:
                    print(f" {model_type.upper()} failed: {model_results.get('error', 'Unknown error')}")

        print(f"\n MODEL COMPARISON COMPLETED")
        print(f"   Successfully trained: {sum(1 for r in results.values() if r['status'] == 'success')}/{len(model_types)} models")

        return results


def compare_models(results: Dict[str, Dict[str, Any]]) -> pd.DataFrame:
    """
    Create comparison dataframe from model results.

    Args:
        results: Results dictionary from train_multiple_models_parallel

    Returns:
        Comparison dataframe
    """
    comparison_data = []

    for model_type, result in results.items():
        if result['status'] != 'success':
            continue

        row = {
            'model': model_type.upper(),
            'training_time_seconds': result['training_time_seconds'],
            'status': result['status']
        }

        # Add training metrics
        if 'training_metrics' in result:
            for metric_name, value in result['training_metrics'].items():
                if isinstance(value, (int, float)) and not np.isinf(value):
                    row[f'train_{metric_name}'] = value

        # Add test metrics
        if 'test_metrics' in result and result['test_metrics']:
            for metric_name, value in result['test_metrics'].items():
                if isinstance(value, (int, float)) and not np.isinf(value):
                    row[f'test_{metric_name}'] = value

        # Add business metrics (only for best model)
        if 'business_metrics' in result and result['business_metrics']:
            for metric_name, value in result['business_metrics'].items():
                if isinstance(value, (int, float)) and not np.isinf(value):
                    row[f'business_{metric_name}'] = value

        # Add CV stability metrics (only for best model)
        if 'cv_results' in result and result['cv_results']:
            stability = result['cv_results']['stability_metrics']
            row['cv_mean_score'] = stability['mean_cv_score']
            row['cv_std_score'] = stability['std_cv_score']
            row['cv_coefficient_variation'] = stability['coefficient_of_variation']
            row['cv_stability_rating'] = stability['stability_rating']

        # Add overfitting indicators
        if 'overfitting_indicators' in result:
            for indicator_name, value in result['overfitting_indicators'].items():
                row[f'overfitting_{indicator_name}'] = value

        comparison_data.append(row)

    df = pd.DataFrame(comparison_data)

    # Sort by test MAPE (ascending - lower is better)
    if 'test_mape' in df.columns:
        df = df.sort_values('test_mape', ascending=True)

    return df


if __name__ == "__main__":
    # Test the trainer
    from ..config import load_production_config

    config = load_production_config()
    trainer = ModelTrainer(config)

    # Create a simple test model
    model = trainer.create_model('random_forest')
    print(f" Created {type(model).__name__} model")

    # Test with dummy data
    np.random.seed(42)
    X_dummy = pd.DataFrame(np.random.randn(100, 10), columns=[f'feature_{i}' for i in range(10)])
    y_dummy = pd.Series(np.random.randn(100) * 10 + 50)

    results = trainer.train_model(X_dummy, y_dummy)
    print(f" Training completed - MAPE: {results['training_metrics']['mape']:.4f}")
