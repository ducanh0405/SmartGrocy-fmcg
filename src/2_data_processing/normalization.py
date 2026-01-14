"""
Data Normalization Module for FMCG Sales Data

This module provides data transformation and normalization functionality:
- Feature engineering
- Data scaling/normalization
- Baseline modeling for quality assessment

Author: Senior Data Quality Engineer
"""

import warnings
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import polars as pl

warnings.filterwarnings("ignore")


import lightgbm as lgb
from sklearn.dummy import DummyRegressor
from sklearn.metrics import mean_squared_error, r2_score
from sklearn.model_selection import train_test_split

# Import with fallback for different execution contexts
try:
    from .outlier_handling import OutlierTreatmentEngine
except ImportError:
    try:
        from outlier_handling import OutlierTreatmentEngine
    except ImportError:
        print("Warning: Could not import OutlierTreatmentEngine")
        OutlierTreatmentEngine = None


class DataNormalizer:
    """Data transformation and normalization for FMCG sales data."""

    def __init__(self, clean_df: pl.DataFrame = None):
        """Initialize with cleaned dataframe."""
        self.clean_df = clean_df
        self.normalized_df = None
        self.baseline_results = {}
        self.outlier_treatment_results = {}

    def apply_outlier_treatment(self) -> pl.DataFrame:
        """Apply advanced outlier treatment using OutlierTreatmentEngine."""
        print("\n APPLYING OUTLIER TREATMENT")
        print("-" * 40)

        if self.clean_df is None:
            print(" No cleaned data to process")
            return None

        # Initialize the outlier treatment engine
        outlier_engine = OutlierTreatmentEngine(self.clean_df)

        # Run comprehensive outlier treatment
        df = outlier_engine.run_comprehensive_outlier_treatment()

        # Store treatment results
        self.outlier_treatment_results = {
            "engine_log": outlier_engine.outlier_log,
            "treatment_summary": outlier_engine.treatment_summary,
        }

        print("\n Outlier Treatment Summary:")
        for log_entry in outlier_engine.outlier_log:
            print(f"   {log_entry}")

        self.normalized_df = df
        return df

    def run_baseline_modeling(self) -> dict:
        """Run baseline modeling to prove data quality."""
        print("\n RUNNING BASELINE MODELING")
        print("-" * 50)

        if self.normalized_df is None:
            print(" No normalized data for modeling")
            return {}

        # Convert to pandas for sklearn
        df_pd = self.normalized_df.to_pandas()

        # Prepare features and target
        print("   Preparing modeling data...")

        # Select numeric features only for baseline
        numeric_cols = df_pd.select_dtypes(include=[np.number]).columns.tolist()
        if "units_sold" not in numeric_cols:
            print(" Target column 'units_sold' not found or not numeric")
            return {}

        # Remove target from features
        feature_cols = [col for col in numeric_cols if col != "units_sold"]
        print(f"   Features: {len(feature_cols)} numeric columns")
        print("   Target: units_sold")

        # Prepare X and y
        X = df_pd[feature_cols].fillna(0)  # Simple imputation for baseline
        y = df_pd["units_sold"]

        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42
        )
        print(f"   Train shape: {X_train.shape}, Test shape: {X_test.shape}")

        baseline_results = {}

        # 1. Dummy Baseline (predict mean)
        print("\n   Running Dummy Baseline...")
        dummy_model = DummyRegressor(strategy="mean")
        dummy_model.fit(X_train, y_train)
        dummy_pred = dummy_model.predict(X_test)

        dummy_rmse = np.sqrt(mean_squared_error(y_test, dummy_pred))
        dummy_r2 = r2_score(y_test, dummy_pred)

        baseline_results["dummy"] = {
            "rmse": dummy_rmse,
            "r2": dummy_r2,
            "predictions": dummy_pred[:10].tolist(),  # Sample predictions
        }

        print(f"   RMSE: {dummy_rmse:.2f}, R²: {dummy_r2:.4f}")
        # 2. Simple ML Baseline (LightGBM)
        print("   Running LightGBM Baseline...")
        train_data = lgb.Dataset(X_train, label=y_train)
        test_data = lgb.Dataset(X_test, label=y_test, reference=train_data)

        params = {
            "objective": "regression",
            "metric": "rmse",
            "boosting_type": "gbdt",
            "num_leaves": 31,
            "learning_rate": 0.1,
            "feature_fraction": 0.9,
            "verbose": -1,
        }

        lgb_model = lgb.train(
            params,
            train_data,
            num_boost_round=100,
            valid_sets=[test_data],
            callbacks=[lgb.early_stopping(10), lgb.log_evaluation(0)],
        )

        lgb_pred = lgb_model.predict(X_test, num_iteration=lgb_model.best_iteration)

        lgb_rmse = np.sqrt(mean_squared_error(y_test, lgb_pred))
        lgb_r2 = r2_score(y_test, lgb_pred)

        baseline_results["lightgbm"] = {
            "rmse": lgb_rmse,
            "r2": lgb_r2,
            "best_iteration": lgb_model.best_iteration,
            "predictions": lgb_pred[:10].tolist(),
        }

        print(f"   RMSE: {lgb_rmse:.2f}, R²: {lgb_r2:.4f}")
        # 3. Quality Assessment
        print("\n Data Quality Assessment:")
        improvement = (dummy_rmse - lgb_rmse) / dummy_rmse
        if improvement > 0.1:  # 10% improvement
            print(" EXCELLENT: Data shows strong predictive signal")
            quality_assessment = "EXCELLENT"
        elif improvement > 0:
            print(" GOOD: Data has some signal but may need more features")
            quality_assessment = "GOOD"
        else:
            print(" POOR: Data has very low signal or quality issues")
            quality_assessment = "POOR"

        baseline_results["quality_assessment"] = {
            "improvement_over_dummy": improvement,
            "assessment": quality_assessment,
            "recommendation": self._get_quality_recommendation(improvement),
        }

        self.baseline_results = baseline_results
        return baseline_results

    def _get_quality_recommendation(self, improvement: float) -> str:
        """Get quality recommendation based on improvement."""
        if improvement < 0.05:
            return " CRITICAL: Data has very low signal. Check data collection and feature engineering."
        elif improvement < 0.2:
            return " WARNING: Data has limited signal. Consider feature engineering and outlier removal."
        else:
            return " GOOD: Data shows strong signal. Proceed with advanced modeling."

    def apply_feature_scaling(self, target_col: str = "units_sold") -> pl.DataFrame:
        """Apply feature standardization (mean~0, std~1) to numeric features."""
        print("\n APPLYING FEATURE STANDARDIZATION")
        print("-" * 40)

        if self.normalized_df is None:
            if self.clean_df is None:
                print(" No data to scale")
                return None
            self.normalized_df = self.clean_df.clone()

        df = self.normalized_df

        # Get numeric columns (exclude target and date columns)
        numeric_cols = []
        for col in df.columns:
            if (
                df[col].dtype in [pl.Float32, pl.Float64, pl.Int32, pl.Int64]
                and col != target_col
                and not col.lower().startswith(("date", "year", "month", "day", "hour"))
            ):
                numeric_cols.append(col)

        if not numeric_cols:
            print("  No numeric columns found for scaling")
            return df

        print(f"   Found {len(numeric_cols)} numeric features to scale")

        # Convert to pandas for sklearn scaling
        df_pd = df.to_pandas()
        feature_data = df_pd[numeric_cols]

        # Apply StandardScaler
        from sklearn.preprocessing import StandardScaler

        scaler = StandardScaler()

        # Fit and transform
        scaled_features = scaler.fit_transform(feature_data)

        # Create new column names for scaled features
        scaled_cols = [f"{col}_scaled" for col in numeric_cols]

        # Create scaled dataframe
        scaled_df = pd.DataFrame(
            scaled_features, columns=scaled_cols, index=df_pd.index
        )

        # Add scaled columns to original dataframe
        for orig_col, scaled_col in zip(numeric_cols, scaled_cols, strict=False):
            df_pd[scaled_col] = scaled_df[scaled_col]

        # Convert back to polars
        df_scaled = pl.from_pandas(df_pd)

        # Verify scaling worked
        print("    Feature scaling applied")
        print(f"   Original features: {len(numeric_cols)}")
        print(f"   Scaled features: {len(scaled_cols)}")

        # Quick verification of scaling
        sample_scaled_col = scaled_cols[0]
        scaled_mean = float(df_scaled[sample_scaled_col].mean())
        scaled_std = float(df_scaled[sample_scaled_col].std())

        print(f"   Sample scaled column '{sample_scaled_col}':")
        print(f"   Mean: {scaled_mean:.3f}, Std: {scaled_std:.3f}")
        if abs(scaled_mean) < 0.1 and abs(scaled_std - 1.0) < 0.2:
            print("    Scaling verification passed")
        else:
            print("     Scaling may not be optimal")

        self.normalized_df = df_scaled
        return df_scaled

    def create_normalization_report(self) -> dict:
        """Create comprehensive normalization report."""
        print("\n CREATING NORMALIZATION REPORT")
        print("-" * 40)

        report = {
            "timestamp": datetime.now().isoformat(),
            "original_shape": self.clean_df.shape
            if self.clean_df is not None
            else None,
            "normalized_shape": self.normalized_df.shape
            if self.normalized_df is not None
            else None,
            "outlier_treatment": self.outlier_treatment_results,
            "baseline_modeling": self.baseline_results,
            "transformations_applied": [],
            "quality_metrics": {},
        }

        # Calculate shape changes
        if self.clean_df is not None and self.normalized_df is not None:
            records_removed = self.clean_df.shape[0] - self.normalized_df.shape[0]
            report["records_removed"] = records_removed
            report["removal_percentage"] = (
                records_removed / self.clean_df.shape[0]
            ) * 100

        # Extract quality metrics from baseline results
        if self.baseline_results:
            dummy_rmse = self.baseline_results.get("dummy", {}).get("rmse", 0)
            lgb_rmse = self.baseline_results.get("lightgbm", {}).get("rmse", 0)

            report["quality_metrics"] = {
                "dummy_rmse": dummy_rmse,
                "lightgbm_rmse": lgb_rmse,
                "improvement": (dummy_rmse - lgb_rmse) / dummy_rmse
                if dummy_rmse > 0
                else 0,
                "assessment": self.baseline_results.get("quality_assessment", {}).get(
                    "assessment", "UNKNOWN"
                ),
            }

        # List transformations applied
        transformations = []

        if self.outlier_treatment_results.get("engine_log"):
            transformations.extend(self.outlier_treatment_results["engine_log"])

        if self.baseline_results:
            transformations.append("Applied baseline modeling for quality assessment")

        report["transformations_applied"] = transformations

        # Print summary
        print(" Normalization Report Summary:")
        print(f"   Original shape: {report['original_shape']}")
        print(f"   Normalized shape: {report['normalized_shape']}")
        print(f"   Records removed: {report.get('records_removed', 0)}")
        print(f"   Transformations: {len(transformations)}")

        if report["quality_metrics"]:
            metrics = report["quality_metrics"]
            print(f"   Improvement: {metrics['improvement']:.1%}")
            print(f"   Assessment: {metrics['assessment']}")

        return report

    def get_feature_importance(self) -> dict:
        """Get feature importance from baseline model."""
        print("\n ANALYZING FEATURE IMPORTANCE")
        print("-" * 35)

        if not self.baseline_results or "lightgbm" not in self.baseline_results:
            print(" No baseline model available for feature importance")
            return {}

        # This would require storing the model - for now return placeholder
        feature_importance = {
            "note": "Feature importance analysis requires model persistence",
            "recommendation": "Implement model saving for detailed feature analysis",
        }

        print("   Feature importance analysis requires model persistence")
        return feature_importance

    def save_normalized_data(self, output_path: str = None) -> bool:
        """Save normalized data to file."""
        if self.normalized_df is None:
            print(" No normalized data to save")
            return False

        if output_path is None:
            output_path = "data/2_cleaned/fmcg_sales_normalized.parquet"

        try:
            Path(output_path).parent.mkdir(parents=True, exist_ok=True)
            self.normalized_df.write_parquet(output_path)
            print(f" Normalized data saved to: {output_path}")
            print(f"   Shape: {self.normalized_df.shape}")
            return True
        except Exception as e:
            print(f" Error saving normalized data: {e}")
            return False


class QualityAssessor:
    """Quality assessment utilities for normalized data."""

    def __init__(self, df: pl.DataFrame):
        """Initialize with dataframe to assess."""
        self.df = df

    def assess_data_quality(self) -> dict:
        """Comprehensive data quality assessment."""
        assessment = {
            "completeness": self._assess_completeness(),
            "consistency": self._assess_consistency(),
            "accuracy": self._assess_accuracy(),
            "overall_score": 0,
        }

        # Calculate overall score (0-100)
        scores = []
        for category, metrics in assessment.items():
            if category != "overall_score" and isinstance(metrics, dict):
                category_score = metrics.get("score", 0)
                scores.append(category_score)

        assessment["overall_score"] = sum(scores) / len(scores) if scores else 0

        return assessment

    def _assess_completeness(self) -> dict:
        """Assess data completeness."""
        total_cells = self.df.shape[0] * self.df.shape[1]
        null_cells = sum(self.df[col].null_count() for col in self.df.columns)
        completeness_rate = (total_cells - null_cells) / total_cells

        score = completeness_rate * 100  # Convert to percentage

        return {
            "null_rate": (null_cells / total_cells),
            "completeness_rate": completeness_rate,
            "score": score,
            "assessment": "GOOD" if score > 95 else "FAIR" if score > 85 else "POOR",
        }

    def _assess_consistency(self) -> dict:
        """Assess data consistency."""
        consistency_checks = []

        # Check logical relationships
        if (
            "gross_sales" in self.df.columns
            and "units_sold" in self.df.columns
            and "list_price" in self.df.columns
        ):
            expected_gross = self.df["units_sold"] * self.df["list_price"]
            gross_diff = (self.df["gross_sales"] - expected_gross).abs()
            gross_consistent = (gross_diff <= 0.01).sum() / len(self.df)
            consistency_checks.append(gross_consistent)

        if (
            "net_sales" in self.df.columns
            and "gross_sales" in self.df.columns
            and "discount_pct" in self.df.columns
        ):
            expected_net = self.df["gross_sales"] * (1 - self.df["discount_pct"])
            net_diff = (self.df["net_sales"] - expected_net).abs()
            net_consistent = (net_diff <= 0.01).sum() / len(self.df)
            consistency_checks.append(net_consistent)

        avg_consistency = (
            sum(consistency_checks) / len(consistency_checks)
            if consistency_checks
            else 0
        )
        score = avg_consistency * 100

        return {
            "logical_consistency_rate": avg_consistency,
            "checks_performed": len(consistency_checks),
            "score": score,
            "assessment": "GOOD" if score > 95 else "FAIR" if score > 85 else "POOR",
        }

    def _assess_accuracy(self) -> dict:
        """Assess data accuracy."""
        accuracy_checks = []

        # Check for negative values where they shouldn't exist
        if "stock_on_hand" in self.df.columns:
            negative_stock = (self.df["stock_on_hand"] < 0).sum()
            stock_accuracy = 1 - (negative_stock / len(self.df))
            accuracy_checks.append(stock_accuracy)

        # Check margin_pct range
        if "margin_pct" in self.df.columns:
            reasonable_margin = (
                (self.df["margin_pct"] >= -1) & (self.df["margin_pct"] <= 2)
            ).sum()
            margin_accuracy = reasonable_margin / len(self.df)
            accuracy_checks.append(margin_accuracy)

        avg_accuracy = (
            sum(accuracy_checks) / len(accuracy_checks) if accuracy_checks else 0
        )
        score = avg_accuracy * 100

        return {
            "accuracy_rate": avg_accuracy,
            "checks_performed": len(accuracy_checks),
            "score": score,
            "assessment": "GOOD" if score > 95 else "FAIR" if score > 85 else "POOR",
        }


def test_normalization():
    """Test the normalization functionality."""
    print(" TESTING DATA NORMALIZATION")
    print("=" * 50)

    # Load cleaned data
    clean_data_path = "data/sample/sample_fmcg_sales_cleaned_1percent_timebased.parquet"
    try:
        clean_df = pl.read_parquet(clean_data_path)
        print(
            f" Loaded cleaned data: {clean_df.shape[0]:,} rows × {clean_df.shape[1]} columns"
        )

        # Initialize normalizer
        normalizer = DataNormalizer(clean_df)

        # Apply outlier treatment
        normalized_df = normalizer.apply_outlier_treatment()

        if normalized_df is not None:
            print(f"\n Outlier treatment completed. Shape: {normalized_df.shape}")

            # Run baseline modeling
            baseline_results = normalizer.run_baseline_modeling()

            if baseline_results:
                print("\n Baseline modeling completed")

                # Create normalization report
                report = normalizer.create_normalization_report()
                print("\n Normalization report created")

                # Quality assessment
                assessor = QualityAssessor(normalized_df)
                quality = assessor.assess_data_quality()

                print("\n Quality Assessment:")
                print(f"   Overall Score: {quality['overall_score']:.1f}")
                print(f"   Completeness: {quality['completeness']['assessment']}")
                print(f"   Consistency: {quality['consistency']['assessment']}")
                print(f"   Accuracy: {quality['accuracy']['assessment']}")

            return normalized_df

    except Exception as e:
        print(f" Error in normalization test: {e}")

    return None


if __name__ == "__main__":
    test_normalization()
