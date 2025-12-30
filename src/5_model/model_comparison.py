#!/usr/bin/env python3
"""
Model Comparison Script for FMCG Sales Forecasting.
Compares multiple ML models on sample data and generates comparison report.
"""

import pandas as pd
import numpy as np
from pathlib import Path
import time
from datetime import datetime
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from src.config import load_production_config
from src.utils.temporal_split import create_temporal_train_test_split
from src.core.utils.time_series_metrics import TimeSeriesMetrics
from model_trainer import ModelTrainer, compare_models


def run_model_comparison():
    """Run comprehensive model comparison."""

    print(" FMCG SALES FORECASTING - MODEL COMPARISON")
    print("=" * 60)

    start_time = time.time()

    # Load configuration
    config = load_production_config()
    print("Using production configuration")

    # Load sample data
    sample_path = config.data_paths.features_dir / "sample_1_percent.parquet"
    if not sample_path.exists():
        raise FileNotFoundError(f"Sample data not found: {sample_path}")

    print(f"Loading sample data: {sample_path}")
    df = pd.read_parquet(sample_path)
    print(f"Sample data: {df.shape[0]:,} rows × {df.shape[1]} columns")

    # Prepare features and target
    target_col = "units_sold"
    identifier_cols = ["date", "store_id", "sku_id", "category_name"]

    # Separate features and target
    feature_cols = [
        col for col in df.columns if col not in identifier_cols + [target_col]
    ]
    X = df[feature_cols]
    y = df[target_col]

    print(f"Features: {len(feature_cols)} columns")
    print(f"Target: {target_col}")
    print(f"Target range: {y.min()} - {y.max()} (mean: {y.mean():.1f})")

    # Create temporal train/test split (80/20)
    print("\n⏰ Creating temporal train/test split...")
    if "date" in df.columns:
        X_train, X_test, y_train, y_test = create_temporal_train_test_split(
            X,
            y,
            test_size=0.2,
            date_column="date",
            random_state=config.model.random_state,
        )
    else:
        # Fallback to random split if no date column
        from sklearn.model_selection import train_test_split

        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=config.model.random_state
        )
        print(" No date column found, using random split")

        print(f"Train set: {len(X_train):,} samples")
        print(f"Test set: {len(X_test):,} samples")

    # Initialize trainer
    trainer = ModelTrainer(config)

    # Define models to compare
    model_types = ["random_forest", "xgboost", "lightgbm", "catboost"]
    print(f"\n Training {len(model_types)} models: {', '.join(model_types)}")

    # Determine optimal workers based on available resources
    max_workers = min(len(model_types), config.pipeline.n_jobs or 4)
    print(f"Using {max_workers} parallel workers")

    # Train models in parallel
    results = trainer.train_multiple_models_parallel(
        X_train,
        y_train,
        X_test,
        y_test,
        model_types=model_types,
        max_workers=max_workers,
    )

    # Additional analysis for best model
    best_model_key = None
    best_mape = float("inf")

    for model_key, result in results.items():
        if result["status"] == "success" and "test_metrics" in result:
            test_mape = result["test_metrics"].get("mape", float("inf"))
            if test_mape < best_mape:
                best_mape = test_mape
                best_model_key = model_key

    print(f"\n Best Model: {best_model_key.upper()} (Test MAPE: {best_mape:.4f})")

    # Advanced analysis for best model
    if best_model_key and results[best_model_key]["status"] == "success":
        print("\n ADVANCED ANALYSIS FOR BEST MODEL")
        print("=" * 50)

        best_result = results[best_model_key]

        # SHAP Feature Importance
        print("\n SHAP Feature Importance Analysis:")
        try:
            shap_df = trainer.get_shap_importance(X_test, max_evals=50)
            top_shap = shap_df.head(10)
            print("Top 10 features by SHAP importance:")
            for i, (_, row) in enumerate(top_shap.iterrows(), 1):
                print(f"  {i}. {row['feature']}: {row['shap_importance']:.4f}")

            results[best_model_key]["shap_importance"] = shap_df.to_dict("records")
        except Exception as e:
            print(f"SHAP analysis failed: {e}")

        # Time Series Cross-Validation for Stability
        print("\n Time Series Cross-Validation:")
        try:
            cv_results = trainer.time_series_cross_validation(
                df[feature_cols], df[target_col], n_splits=5, model_type=best_model_key
            )

            stability = cv_results["stability_metrics"]
            print(
                f"CV Stability: {stability['stability_rating']} (SD: {stability['std_cv_score']:.2f}%)"
            )

            results[best_model_key]["cv_results"] = cv_results
        except Exception as e:
            print(f"CV analysis failed: {e}")

        # Business Impact Analysis
        print("\n Business Impact Analysis:")
        try:
            business_metrics = trainer.calculate_business_metrics(
                test_predictions, y_test, unit_cost=10.0, selling_price=15.0
            )
            results[best_model_key]["business_metrics"] = business_metrics
        except Exception:
            pass  # Already calculated earlier

        # Get test predictions (need to retrain best model to get predictions)
        best_model = trainer.create_model(best_model_key)
        best_model.fit(X_train, y_train)
        test_predictions = best_model.predict(X_test)

        # Business metrics
        business_metrics = trainer.calculate_business_metrics(
            test_predictions, y_test, unit_cost=10.0, selling_price=15.0
        )

        # Error analysis by groups (if we have group data)
        if (
            "date" in df.columns
            or "store_id" in df.columns
            or "sku_id" in df.columns
            or "category_name" in df.columns
        ):
            # Get group columns from test data
            test_indices = X_test.index
            group_cols = []

            if "date" in df.columns:
                group_cols.append("date")
            if "store_id" in df.columns:
                group_cols.append("store_id")
            if "category_name" in df.columns:
                group_cols.append("category_name")

            if group_cols:
                groups_df = df.loc[test_indices, group_cols]
                error_analysis = trainer.error_analysis_by_groups(
                    test_predictions, y_test, groups_df
                )

                # Add business and error analysis to results
                results[best_model_key]["business_metrics"] = business_metrics
                results[best_model_key]["error_analysis"] = error_analysis

    # Create comparison dataframe
    comparison_df = compare_models(results)
    print("\n MODEL COMPARISON RESULTS:")
    print(comparison_df.to_string(index=False, float_format="%.4f"))

    # Save results
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    # Create reports directory
    reports_dir = Path("reports")
    reports_dir.mkdir(exist_ok=True)

    # Save comparison CSV
    csv_path = reports_dir / f"model_comparison_{timestamp}.csv"
    comparison_df.to_csv(csv_path, index=False)
    print(f"\n Comparison report saved: {csv_path}")

    # Save detailed results JSON
    import json

    json_path = reports_dir / f"model_comparison_detailed_{timestamp}.json"
    with open(json_path, "w") as f:
        # Convert numpy types to native Python types for JSON serialization
        json_results = {}
        for model, result in results.items():
            json_results[model] = {}
            for key, value in result.items():
                if isinstance(value, np.ndarray):
                    json_results[model][key] = value.tolist()
                elif isinstance(value, (np.integer, np.floating)):
                    json_results[model][key] = value.item()
                elif isinstance(value, dict):
                    json_results[model][key] = {}
                    for sub_key, sub_value in value.items():
                        if isinstance(sub_value, np.ndarray):
                            json_results[model][key][sub_key] = sub_value.tolist()
                        elif isinstance(sub_value, (np.integer, np.floating)):
                            json_results[model][key][sub_key] = sub_value.item()
                        else:
                            json_results[model][key][sub_key] = sub_value
                else:
                    json_results[model][key] = value

        # Add advanced analysis for best model
        if best_model_key:
            # Business metrics
            if "business_metrics" in results[best_model_key]:
                json_results[best_model_key]["business_metrics"] = results[
                    best_model_key
                ]["business_metrics"]

            # Error analysis
            if "error_analysis" in results[best_model_key]:
                error_analysis_dict = {}
                for group_name, analysis_df in results[best_model_key][
                    "error_analysis"
                ].items():
                    error_analysis_dict[group_name] = analysis_df.to_dict("records")
                json_results[best_model_key]["error_analysis"] = error_analysis_dict

            # SHAP importance
            if "shap_importance" in results[best_model_key]:
                json_results[best_model_key]["shap_importance"] = results[
                    best_model_key
                ]["shap_importance"]

            # CV results
            if "cv_results" in results[best_model_key]:
                json_results[best_model_key]["cv_results"] = results[best_model_key][
                    "cv_results"
                ]

        json.dump(json_results, f, indent=2, default=str)

    print(f" Detailed results saved: {json_path}")

    # Print summary
    total_time = time.time() - start_time
    successful_models = sum(1 for r in results.values() if r["status"] == "success")

    print("\n COMPARISON SUMMARY:")
    print(f"   Total time: {total_time:.1f} seconds")
    print(f"   Models trained: {successful_models}/{len(model_types)}")
    print(
        f"   Best model (lowest test MAPE): {comparison_df.iloc[0]['model'] if len(comparison_df) > 0 else 'N/A'}"
    )

    if len(comparison_df) > 0 and "test_mape" in comparison_df.columns:
        best_mape = comparison_df.iloc[0]["test_mape"]
        print(f"   Best MAPE: {best_mape:.4f}")
    return comparison_df, results


def main():
    """Main function."""
    try:
        comparison_df, results = run_model_comparison()

        # Print top 3 recommendations
        if len(comparison_df) >= 3:
            print("\n TOP 3 MODEL RECOMMENDATIONS:")
            for i, (_, row) in enumerate(comparison_df.head(3).iterrows()):
                model = row["model"]
                mape = row.get("test_mape", "N/A")
                time_taken = row.get("training_time_seconds", "N/A")
                print(f"   {i+1}. {model} - MAPE: {mape}, Time: {time_taken:.1f}s")

        print("\n Model comparison completed successfully!")

    except Exception as e:
        print(f" Model comparison failed: {e}")
        import traceback

        traceback.print_exc()
        return False

    return True


if __name__ == "__main__":
    main()
