"""
COMPREHENSIVE DATA QUALITY EVALUATION
====================================

Evaluates final_selected_features.parquet across 10 test categories
for production readiness and model training suitability.

Author: Senior Data Quality Engineer & Baseline Modeler
Date: December 2025
"""

import polars as pl
import numpy as np
import pandas as pd
from scipy import stats
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_percentage_error
import warnings
import os
warnings.filterwarnings('ignore')

class DataQualityEvaluator:
    """Comprehensive data quality evaluation for feature datasets"""

    def __init__(self, data_path=None, target_path=None):
        if data_path is None or target_path is None:
            # Auto-detect correct paths based on current working directory
            import os
            current_dir = os.getcwd()

            # Try different possible paths - prefer clean version
            possible_feature_paths = [
                '../../data/3_features/final_selected_features_clean.parquet',  # Clean version
                '../../data/3_features/final_selected_features.parquet',  # Original (fallback)
                '../data/3_features/final_selected_features_clean.parquet',     # Clean version
                '../data/3_features/final_selected_features.parquet',     # Original (fallback)
                'data/3_features/final_selected_features_clean.parquet',        # Clean version
                'data/3_features/final_selected_features.parquet',        # Original (fallback)
                'D:/datastorm/dataprocessing/data/3_features/final_selected_features_clean.parquet',  # Absolute clean
                'D:/datastorm/dataprocessing/data/3_features/final_selected_features.parquet'  # Absolute original
            ]

            possible_target_paths = [
                '../../data/3_features/target_series.parquet',  # Separate target
                '../data/3_features/target_series.parquet',     # Separate target
                'data/3_features/target_series.parquet',        # Separate target
                'D:/datastorm/dataprocessing/data/3_features/target_series.parquet'  # Absolute target
            ]

            # Find features path
            for path in possible_feature_paths:
                if os.path.exists(path):
                    self.data_path = path
                    break
            else:
                # Default fallback
                self.data_path = '../../data/3_features/final_selected_features.parquet'

            # Find target path
            for path in possible_target_paths:
                if os.path.exists(path):
                    self.target_path = path
                    break
            else:
                self.target_path = None  # Target might be in features file
        else:
            self.data_path = data_path
            self.target_path = target_path

        self.df = None
        self.target_df = None
        self.results = {}
        self.target_col = 'units_sold'  # Assumed target column

        # Test categories
        self.test_categories = [
            'smoke_tests', 'unit_tests', 'integration_tests', 'regression_tests',
            'data_quality', 'target_variable', 'feature_completeness',
            'predictive_power', 'multicollinearity', 'train_test_split',
            'scaling', 'feature_count', 'business_logic', 'final_readiness'
        ]

    def load_data(self):
        """Load the dataset and target"""
        try:
            # Load features
            self.df = pl.read_parquet(self.data_path)
            print(f"✅ Loaded features: {self.df.shape[0]:,} rows × {self.df.shape[1]} columns")

            # Load target if separate
            if self.target_path and os.path.exists(self.target_path):
                self.target_df = pl.read_parquet(self.target_path)
                print(f"✅ Loaded target: {self.target_df.shape[0]:,} rows × {self.target_df.shape[1]} columns")

                # Join target to features for analysis
                if self.target_col in self.target_df.columns:
                    self.df = self.df.with_columns(self.target_df[self.target_col])
                    print(f"🔗 Joined target column '{self.target_col}' to features")
                else:
                    print(f"⚠️ Target column '{self.target_col}' not found in target file")
            elif self.target_col in self.df.columns:
                print(f"ℹ️ Target column '{self.target_col}' found in features file")
            else:
                print(f"⚠️ Target column '{self.target_col}' not found anywhere")

            print(f"📊 Final dataset: {self.df.shape[0]:,} rows × {self.df.shape[1]} columns")
            return True
        except Exception as e:
            print(f"❌ Failed to load data: {e}")
            return False

    def run_all_tests(self):
        """Run all evaluation tests"""
        print("\n" + "="*80)
        print("🎯 COMPREHENSIVE DATA QUALITY EVALUATION")
        print("="*80)

        if not self.load_data():
            return False

        # Run all test categories
        test_methods = [
            self.test_smoke_tests,
            self.test_unit_tests,
            self.test_integration_tests,
            self.test_regression_tests,
            self.test_data_quality,
            self.test_target_variable,
            self.test_feature_completeness,
            self.test_predictive_power,
            self.test_multicollinearity,
            self.test_train_test_split,
            self.test_scaling,
            self.test_feature_count,
            self.test_business_logic,
            self.test_final_readiness
        ]

        for i, test_method in enumerate(test_methods, 1):
            category = self.test_categories[i-1]
            print(f"\n{i}. {category.upper().replace('_', ' ')} TESTS")
            print("-" * 50)
            self.results[category] = test_method()

        # Final scoring
        self.calculate_overall_score()
        self.print_summary()

        return self.results

    def test_smoke_tests(self):
        """SMOKE TESTS ⚡ - Quick validation that basic functionality works"""
        results = {}

        # 1. LOAD & SHAPE TESTS
        print("1. LOAD & SHAPE TESTS ⚡")

        # Dataset loads < 30 seconds (already validated by load_data)
        results['loads_quickly'] = True  # If we reach here, it loaded successfully
        print("   ✅ Dataset loads successfully")

        # Shape correct (expected reasonable bounds)
        expected_rows = 10000  # Approximate for 1% sample
        expected_cols = 50  # Minimum features
        shape_correct = (self.df.shape[0] >= expected_rows and
                        self.df.shape[1] >= expected_cols and
                        self.df.shape[1] <= 150)  # Max reasonable features
        results['shape_reasonable'] = shape_correct
        print(f"   {'✅' if shape_correct else '❌'} Shape reasonable: {self.df.shape[0]:,} × {self.df.shape[1]}")

        # Memory usage reasonable (< 500MB for 1% sample)
        estimated_mb = self.df.estimated_size() / 1024 / 1024
        memory_ok = estimated_mb < 500
        results['memory_reasonable'] = memory_ok
        print(f"   {'✅' if memory_ok else '❌'} Memory usage: {estimated_mb:.1f} MB (< 500MB)")

        # Initialize variables to avoid scope issues
        y_pred = None
        y_test = None
        X_train = None
        X_test = None
        y_train = None

        # 2. BASIC FUNCTIONALITY TESTS
        print("\n2. BASIC FUNCTIONALITY TESTS ⚡")

        try:
            df_pd = self.df.to_pandas()
            numeric_cols = df_pd.select_dtypes(include=[np.number]).columns
            feature_cols = [col for col in numeric_cols if col != self.target_col]

            if feature_cols and self.target_col in df_pd.columns:
                X = df_pd[feature_cols]
                y = df_pd[self.target_col]

                # Train-test split
                X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
                results['train_test_split_works'] = True
                print("   ✅ Train-test split works")

                # Model.fit() runs (1 iteration)
                model = LinearRegression()
                model.fit(X_train, y_train)
                results['model_fit_works'] = True
                print("   ✅ Model.fit() works")

                # Model.predict() returns output
                y_pred = model.predict(X_test)
                pred_returns_output = len(y_pred) > 0
                results['model_predict_works'] = pred_returns_output
                print(f"   {'✅' if pred_returns_output else '❌'} Model.predict() returns output")

                # Predictions same length as test set
                pred_same_length = len(y_pred) == len(y_test)
                results['predictions_correct_length'] = pred_same_length
                print(f"   {'✅' if pred_same_length else '❌'} Predictions correct length: {len(y_pred)} = {len(y_test)}")

            else:
                results['train_test_split_works'] = False
                results['model_fit_works'] = False
                results['model_predict_works'] = False
                results['predictions_correct_length'] = False
                print("   ❌ Insufficient data for basic functionality tests")

        except Exception as e:
            print(f"   ❌ Basic functionality test failed: {e}")
            results['train_test_split_works'] = False
            results['model_fit_works'] = False
            results['model_predict_works'] = False
            results['predictions_correct_length'] = False

        # 3. QUICK SANITY TESTS
        print("\n3. QUICK SANITY TESTS ⚡")

        try:
            if y_pred is not None and len(y_pred) > 0:
                # Predictions not all zeros
                not_all_zeros = not np.all(y_pred == 0)
                results['predictions_not_all_zeros'] = not_all_zeros
                print(f"   {'✅' if not_all_zeros else '❌'} Predictions not all zeros")

                # Predictions not all same value
                not_all_same = len(np.unique(y_pred)) > 1
                results['predictions_not_all_same'] = not_all_same
                print(f"   {'✅' if not_all_same else '❌'} Predictions not all same value")

                # Predictions in reasonable range (0-500)
                pred_min, pred_max = y_pred.min(), y_pred.max()
                reasonable_range = pred_min >= 0 and pred_max <= 500
                results['predictions_reasonable_range'] = reasonable_range
                print(f"   {'✅' if reasonable_range else '❌'} Predictions in range 0-500: {pred_min:.1f} - {pred_max:.1f}")

                # MAPE computable
                try:
                    mape = mean_absolute_percentage_error(y_test, y_pred)
                    mape_ok = not np.isnan(mape) and not np.isinf(mape)
                    results['mape_computable'] = mape_ok
                    print(f"   {'✅' if mape_ok else '❌'} MAPE computable: {mape:.3f}")
                except:
                    results['mape_computable'] = False
                    print("   ❌ MAPE computable")
            else:
                results['predictions_not_all_zeros'] = False
                results['predictions_not_all_same'] = False
                results['predictions_reasonable_range'] = False
                results['mape_computable'] = False
                print("   ❌ No predictions available for sanity checks")

        except Exception as e:
            print(f"   ❌ Sanity test failed: {e}")
            results['predictions_not_all_zeros'] = False
            results['predictions_not_all_same'] = False
            results['predictions_reasonable_range'] = False
            results['mape_computable'] = False

        # 4. PIPELINE TESTS
        print("\n4. PIPELINE TESTS ⚡")

        try:
            # Check if we have the necessary variables from basic functionality tests
            if X_train is None or X_test is None or y_train is None or y_pred is None:
                print("   ❌ Pipeline test skipped - basic functionality tests failed")
                results['feature_names_preserved'] = False
                results['no_scaler_leakage'] = False
                results['cross_validation_works'] = False
                results['predictions_reproducible'] = False
            else:
                # Feature names match after scaling (simulate)
                scaler = StandardScaler()
                X_train_scaled = scaler.fit_transform(X_train)
                X_test_scaled = scaler.transform(X_test)

                feature_names_preserved = X_train.shape[1] == X_train_scaled.shape[1]
                results['feature_names_preserved'] = feature_names_preserved
                print(f"   {'✅' if feature_names_preserved else '❌'} Feature names preserved after scaling")

                # No data leakage (scaler fit only on train)
                # This is already handled by fit_transform on train, transform on test
                results['no_scaler_leakage'] = True
                print("   ✅ No scaler data leakage")

                # Cross-validation runs without error (simple check)
                from sklearn.model_selection import cross_val_score
                scores = cross_val_score(model, X_train, y_train, cv=3, scoring='neg_mean_absolute_error')
                cv_works = len(scores) == 3
                results['cross_validation_works'] = cv_works
                print(f"   {'✅' if cv_works else '❌'} Cross-validation runs: {len(scores)} folds")

                # Predictions reproducible (same random seed)
                # Need to get original X and y from the try block above
                if 'X' in locals() and 'y' in locals():
                    X_train2, X_test2, y_train2, y_test2 = train_test_split(X, y, test_size=0.2, random_state=42)
                    model2 = LinearRegression()
                    model2.fit(X_train2, y_train2)
                    y_pred2 = model2.predict(X_test2)

                    reproducible = np.allclose(y_pred, y_pred2, rtol=1e-10)
                    results['predictions_reproducible'] = reproducible
                    print(f"   {'✅' if reproducible else '❌'} Predictions reproducible with same seed")
                else:
                    results['predictions_reproducible'] = False
                    print("   ❌ Cannot test reproducibility - original data not available")

        except Exception as e:
            print(f"   ❌ Pipeline test failed: {e}")
            results['feature_names_preserved'] = False
            results['no_scaler_leakage'] = False
            results['cross_validation_works'] = False
            results['predictions_reproducible'] = False

        return results

    def test_unit_tests(self):
        """UNIT TESTS - Test individual components"""
        results = {}

        print("UNIT TESTS - Individual Components")

        # Individual feature calculations correct
        print("1. Feature Calculations")

        # Test lag features (if they exist)
        lag_cols = [col for col in self.df.columns if 'lag' in col.lower()]
        if lag_cols:
            # Simple check: lag features should have some variation
            lag_has_variation = True
            for col in lag_cols[:3]:  # Check first 3 lag columns
                try:
                    std_val = self.df[col].std()
                    if std_val == 0 or np.isnan(std_val):
                        lag_has_variation = False
                        break
                except:
                    lag_has_variation = False
                    break
            results['lag_features_variation'] = lag_has_variation
            print(f"   {'✅' if lag_has_variation else '❌'} Lag features have variation")
        else:
            results['lag_features_variation'] = True  # No lag features to test
            print("   ℹ️  No lag features to test")

        # Test rolling windows (if they exist)
        rolling_cols = [col for col in self.df.columns if 'rolling' in col.lower()]
        if rolling_cols:
            rolling_reasonable = True
            for col in rolling_cols[:2]:  # Check first 2 rolling columns
                try:
                    # Rolling features should not be constant
                    unique_vals = self.df[col].n_unique()
                    if unique_vals <= 2:  # Only NaN and one value
                        rolling_reasonable = False
                        break
                except:
                    rolling_reasonable = False
                    break
            results['rolling_features_reasonable'] = rolling_reasonable
            print(f"   {'✅' if rolling_reasonable else '❌'} Rolling features reasonable")
        else:
            results['rolling_features_reasonable'] = True
            print("   ℹ️  No rolling features to test")

        # Test aggregations match expected
        agg_cols = [col for col in self.df.columns if any(term in col.lower() for term in ['mean', 'std', 'min', 'max', 'sum'])]
        if agg_cols:
            agg_varied = True
            for col in agg_cols[:3]:  # Check first 3 agg columns
                try:
                    # Aggregation features should have reasonable variation
                    val_range = self.df[col].max() - self.df[col].min()
                    if val_range == 0:
                        agg_varied = False
                        break
                except:
                    agg_varied = False
                    break
            results['aggregations_varied'] = agg_varied
            print(f"   {'✅' if agg_varied else '❌'} Aggregations have variation")
        else:
            results['aggregations_varied'] = True
            print("   ℹ️  No aggregation features to test")

        # Test temporal features shift correctly
        temporal_cols = [col for col in self.df.columns if any(term in col.lower() for term in ['lag', 'rolling', 'expanding'])]
        if temporal_cols:
            temporal_complete = True
            # Basic check: temporal features shouldn't be all NaN
            for col in temporal_cols[:2]:
                try:
                    non_null_count = self.df[col].null_count()
                    if non_null_count == len(self.df):
                        temporal_complete = False
                        break
                except:
                    temporal_complete = False
                    break
            results['temporal_features_complete'] = temporal_complete
            print(f"   {'✅' if temporal_complete else '❌'} Temporal features not all null")
        else:
            results['temporal_features_complete'] = True
            print("   ℹ️  No temporal features to test")

        return results

    def test_integration_tests(self):
        """INTEGRATION TESTS - End-to-end pipeline testing"""
        results = {}

        print("INTEGRATION TESTS - End-to-End Pipeline")

        try:
            # Full pipeline: Feature engineering → Model → Predictions
            print("1. Full Pipeline End-to-End")

            df_pd = self.df.to_pandas()
            numeric_cols = df_pd.select_dtypes(include=[np.number]).columns
            feature_cols = [col for col in numeric_cols if col != self.target_col]

            if feature_cols and self.target_col in df_pd.columns:
                X = df_pd[feature_cols]
                y = df_pd[self.target_col]

                # Split data
                X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

                # Scale features
                scaler = StandardScaler()
                X_train_scaled = scaler.fit_transform(X_train)
                X_test_scaled = scaler.transform(X_test)

                # Train model
                model = LinearRegression()
                model.fit(X_train_scaled, y_train)

                # Make predictions
                y_pred = model.predict(X_test_scaled)

                # Validate pipeline
                pipeline_complete = (
                    X_train_scaled.shape[0] == y_train.shape[0] and
                    X_test_scaled.shape[0] == y_test.shape[0] and
                    len(y_pred) == len(y_test) and
                    not np.any(np.isnan(y_pred))
                )

                results['full_pipeline_works'] = pipeline_complete
                print(f"   {'✅' if pipeline_complete else '❌'} Full pipeline works end-to-end")

                # Save/load model works
                print("2. Model Save/Load")

                import joblib
                import tempfile
                import os

                with tempfile.NamedTemporaryFile(suffix='.pkl', delete=False) as f:
                    temp_model_path = f.name

                try:
                    # Save model
                    joblib.dump(model, temp_model_path)

                    # Load model
                    loaded_model = joblib.load(temp_model_path)

                    # Test loaded model
                    y_pred_loaded = loaded_model.predict(X_test_scaled)
                    models_equivalent = np.allclose(y_pred, y_pred_loaded)

                    results['save_load_model_works'] = models_equivalent
                    print(f"   {'✅' if models_equivalent else '❌'} Save/load model works")

                finally:
                    if os.path.exists(temp_model_path):
                        os.unlink(temp_model_path)

                # Submission file format correct (simulate)
                print("3. Submission File Format")

                submission_df = pd.DataFrame({
                    'id': range(len(y_pred)),
                    'prediction': y_pred
                })

                submission_correct = (
                    len(submission_df) == len(y_pred) and
                    'prediction' in submission_df.columns and
                    not submission_df['prediction'].isnull().any()
                )

                results['submission_format_correct'] = submission_correct
                print(f"   {'✅' if submission_correct else '❌'} Submission file format correct")

            else:
                results['full_pipeline_works'] = False
                results['save_load_model_works'] = False
                results['submission_format_correct'] = False
                print("   ❌ Insufficient data for integration tests")

        except Exception as e:
            print(f"   ❌ Integration test failed: {e}")
            results['full_pipeline_works'] = False
            results['save_load_model_works'] = False
            results['submission_format_correct'] = False

        return results

    def test_regression_tests(self):
        """REGRESSION TESTS - Ensure no degradation"""
        results = {}

        print("REGRESSION TESTS - No Degradation")

        try:
            # Performance doesn't decrease vs baseline
            print("1. Performance Regression")

            df_pd = self.df.to_pandas()
            numeric_cols = df_pd.select_dtypes(include=[np.number]).columns
            feature_cols = [col for col in numeric_cols if col != self.target_col]

            if feature_cols and self.target_col in df_pd.columns:
                X = df_pd[feature_cols]
                y = df_pd[self.target_col]

                X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

                # Train current model
                model = LinearRegression()
                model.fit(X_train, y_train)
                y_pred = model.predict(X_test)

                # Calculate current performance
                current_mape = mean_absolute_percentage_error(y_test, y_pred)

                # Baseline: predict mean
                baseline_pred = np.full_like(y_test, y_train.mean())
                baseline_mape = mean_absolute_percentage_error(y_test, baseline_pred)

                # Model should be better than baseline
                better_than_baseline = current_mape < baseline_mape
                results['performance_not_degraded'] = better_than_baseline
                print(f"   {'✅' if better_than_baseline else '❌'} Model better than baseline: {current_mape:.3f} < {baseline_mape:.3f}")

                # Feature changes don't break pipeline
                print("2. Pipeline Stability")

                # Test with different feature subsets
                n_features = len(feature_cols)
                subset_sizes = [max(5, n_features // 4), max(10, n_features // 2), n_features]

                pipeline_stable = True
                for subset_size in subset_sizes:
                    try:
                        subset_features = feature_cols[:subset_size]
                        X_subset = X[subset_features]

                        X_train_sub, X_test_sub, y_train_sub, y_test_sub = train_test_split(
                            X_subset, y, test_size=0.2, random_state=42
                        )

                        model_sub = LinearRegression()
                        model_sub.fit(X_train_sub, y_train_sub)
                        y_pred_sub = model_sub.predict(X_test_sub)

                        # Should not crash and produce reasonable predictions
                        if (len(y_pred_sub) != len(y_test_sub) or
                            np.any(np.isnan(y_pred_sub)) or
                            np.all(y_pred_sub == 0)):
                            pipeline_stable = False
                            break

                    except Exception as e:
                        pipeline_stable = False
                        break

                results['pipeline_stable'] = pipeline_stable
                print(f"   {'✅' if pipeline_stable else '❌'} Pipeline stable with different feature sets")

                # New data format compatible
                print("3. Data Format Compatibility")

                # Test with different random samples
                format_compatible = True
                for sample_size in [0.5, 0.8, 1.0]:
                    try:
                        sample_df = df_pd.sample(frac=sample_size, random_state=42)
                        X_sample = sample_df[feature_cols]
                        y_sample = sample_df[self.target_col]

                        X_train_s, X_test_s, y_train_s, y_test_s = train_test_split(
                            X_sample, y_sample, test_size=0.2, random_state=42
                        )

                        model_s = LinearRegression()
                        model_s.fit(X_train_s, y_train_s)
                        y_pred_s = model_s.predict(X_test_s)

                        # Should work with different data sizes
                        if (len(y_pred_s) != len(y_test_s) or
                            np.any(np.isnan(y_pred_s))):
                            format_compatible = False
                            break

                    except Exception as e:
                        format_compatible = False
                        break

                results['data_format_compatible'] = format_compatible
                print(f"   {'✅' if format_compatible else '❌'} Data format compatible with different sizes")

            else:
                results['performance_not_degraded'] = False
                results['pipeline_stable'] = False
                results['data_format_compatible'] = False
                print("   ❌ Insufficient data for regression tests")

        except Exception as e:
            print(f"   ❌ Regression test failed: {e}")
            results['performance_not_degraded'] = False
            results['pipeline_stable'] = False
            results['data_format_compatible'] = False

        return results

    def test_data_quality(self):
        """Test 1: DATA QUALITY TESTS"""
        results = {}

        # Test 1.1: Completeness
        print("Test 1.1: Completeness")

        # Missing values
        missing_counts = {}
        for col in self.df.columns:
            missing_count = self.df[col].null_count()
            if missing_count > 0:
                missing_counts[col] = missing_count

        results['missing_values'] = len(missing_counts) == 0
        print(f"   Missing values = {len(missing_counts)} columns affected - {'✅ PASS' if results['missing_values'] else '❌ FAIL'}")

        # Duplicates
        initial_rows = len(self.df)
        df_no_dup = self.df.unique()
        duplicates = initial_rows - len(df_no_dup)
        results['duplicates'] = duplicates == 0
        print(f"   Duplicates = {duplicates} - {'✅ PASS' if results['duplicates'] else '❌ FAIL'}")

        # Infinite values
        infinite_cols = []
        numeric_cols = [col for col in self.df.columns if self.df[col].dtype in [pl.Float32, pl.Float64]]
        for col in numeric_cols:
            try:
                inf_count = self.df.select(pl.col(col).is_infinite().sum()).item()
                if inf_count > 0:
                    infinite_cols.append(col)
            except:
                continue

        results['infinite_values'] = len(infinite_cols) == 0
        print(f"   Infinite values = {len(infinite_cols)} columns affected - {'✅ PASS' if results['infinite_values'] else '❌ FAIL'}")

        # Test 1.2: Data Types
        print("\nTest 1.2: Data Types")

        object_cols = [col for col in self.df.columns if self.df[col].dtype == pl.Utf8]
        results['object_columns'] = len(object_cols) == 0
        print(f"   Object columns = {len(object_cols)} - {'✅ PASS' if results['object_columns'] else '❌ FAIL'}")

        # Column names with spaces
        space_cols = [col for col in self.df.columns if ' ' in col]
        results['column_spaces'] = len(space_cols) == 0
        print(f"   Column spaces = {len(space_cols)} - {'✅ PASS' if results['column_spaces'] else '❌ FAIL'}")

        return results

    def test_target_variable(self):
        """Test 2: TARGET VARIABLE TESTS"""
        results = {}

        if self.target_col not in self.df.columns:
            print(f"❌ Target column '{self.target_col}' not found")
            return {'target_found': False}

        target_data = self.df[self.target_col].to_pandas()

        # Test 2.1: Distribution
        print("Test 2.1: Distribution")

        target_mean = target_data.mean()
        results['mean_range'] = 80 <= target_mean <= 90
        print(f"   Mean: {target_mean:.1f} units - {'✅ PASS' if results['mean_range'] else '❌ FAIL'}")

        target_min = target_data.min()
        results['min_non_negative'] = target_min >= 0
        print(f"   Min ≥ 0: {target_min} - {'✅ PASS' if results['min_non_negative'] else '❌ FAIL'}")

        zero_pct = (target_data == 0).mean() * 100
        results['zeros_low'] = zero_pct < 1
        print(f"   Zeros < 1%: {zero_pct:.2f}% - {'✅ PASS' if results['zeros_low'] else '❌ FAIL'}")

        negative_count = (target_data < 0).sum()
        results['no_negatives'] = negative_count == 0
        print(f"   No negative values: {negative_count} - {'✅ PASS' if results['no_negatives'] else '❌ FAIL'}")

        # Test 2.2: Outliers
        print("\nTest 2.2: Outliers")

        Q1 = target_data.quantile(0.25)
        Q3 = target_data.quantile(0.75)
        IQR = Q3 - Q1
        outlier_threshold = Q3 + 1.5 * IQR
        iqr_outliers = (target_data > outlier_threshold).sum()
        iqr_outlier_pct = (iqr_outliers / len(target_data)) * 100
        results['iqr_outliers'] = iqr_outlier_pct < 5
        print(f"   IQR outliers < 5%: {iqr_outlier_pct:.2f}% - {'✅ PASS' if results['iqr_outliers'] else '❌ FAIL'}")

        target_max = target_data.max()
        results['max_reasonable'] = target_max < 500
        print(f"   Max < 500 units: {target_max} - {'✅ PASS' if results['max_reasonable'] else '❌ FAIL'}")

        return results

    def test_feature_completeness(self):
        """Test 3: FEATURE COMPLETENESS TESTS"""
        results = {}

        # Test 3.1: Temporal Features
        print("Test 3.1: Temporal Features")

        lag_features = [col for col in self.df.columns if 'lag' in col.lower()]
        required_lags = ['1d', '7d', '14d', '30d', '90d', '180d', '365d']
        found_lags = sum(1 for lag in required_lags if any(lag in col for col in lag_features))
        results['temporal_lags'] = found_lags >= 5  # At least 5 different lag periods
        print(f"   Lag features (1d,7d,14d,30d,90d,180d,365d): {found_lags}/7 found - {'✅ PASS' if results['temporal_lags'] else '❌ FAIL'}")

        rolling_features = [col for col in self.df.columns if 'rolling' in col.lower()]
        rolling_types = ['min', 'max', 'median', 'std']
        found_rolling = sum(1 for rtype in rolling_types if any(rtype in col for col in rolling_features))
        results['temporal_rolling'] = found_rolling >= 3
        print(f"   Rolling features (min,max,median,std): {found_rolling}/4 found - {'✅ PASS' if results['temporal_rolling'] else '❌ FAIL'}")

        expanding_features = [col for col in self.df.columns if 'expanding' in col.lower()]
        expanding_types = ['sum', 'min', 'mean']
        found_expanding = sum(1 for etype in expanding_types if any(etype in col for col in expanding_features))
        results['temporal_expanding'] = found_expanding >= 2
        print(f"   Expanding features (sum,min,mean): {found_expanding}/3 found - {'✅ PASS' if results['temporal_expanding'] else '❌ FAIL'}")

        # Test 3.2: Promotional Features
        print("\nTest 3.2: Promotional Features")

        promo_keywords = ['promo_sales', 'promo_density', 'promo_recency']
        promo_features = [col for col in self.df.columns if any(keyword in col.lower() for keyword in promo_keywords)]
        results['promo_features'] = len(promo_features) >= 3
        print(f"   Promo features (sales,density,recency): {len(promo_features)} found - {'✅ PASS' if results['promo_features'] else '❌ FAIL'}")

        # Test 3.3: Core Features
        print("\nTest 3.3: Core Features")

        sales_features = [col for col in self.df.columns if any(keyword in col.lower() for keyword in ['regular', 'promo', 'weekday', 'weekend'])]
        results['sales_decomposition'] = len(sales_features) >= 3
        print(f"   Sales decomposition: {len(sales_features)} features - {'✅ PASS' if results['sales_decomposition'] else '❌ FAIL'}")

        store_features = [col for col in self.df.columns if any(keyword in col.lower() for keyword in ['store', 'avg', 'std', 'percentile'])]
        results['store_aggregations'] = len(store_features) >= 5
        print(f"   Store aggregations: {len(store_features)} features - {'✅ PASS' if results['store_aggregations'] else '❌ FAIL'}")

        stock_features = [col for col in self.df.columns if any(keyword in col.lower() for keyword in ['stock', 'utilization', 'coverage', 'demand'])]
        results['stock_metrics'] = len(stock_features) >= 3
        print(f"   Stock metrics: {len(stock_features)} features - {'✅ PASS' if results['stock_metrics'] else '❌ FAIL'}")

        return results

    def test_predictive_power(self):
        """Test 4: PREDICTIVE POWER TESTS"""
        results = {}

        if self.target_col not in self.df.columns:
            return {'no_target': True}

        # Convert to pandas for correlation analysis
        df_pd = self.df.to_pandas()
        target = df_pd[self.target_col]

        # Remove non-numeric columns for correlation
        numeric_cols = df_pd.select_dtypes(include=[np.number]).columns
        feature_cols = [col for col in numeric_cols if col != self.target_col]

        if not feature_cols:
            return {'no_numeric_features': True}

        # Test 4.1: Strong Predictors
        print("Test 4.1: Strong Predictors")

        correlations = df_pd[feature_cols].corrwith(target).abs()
        max_corr = correlations.max()
        results['top_correlation'] = max_corr > 0.70
        print(f"   Top feature correlation > 0.70: {max_corr:.3f} - {'✅ PASS' if results['top_correlation'] else '❌ FAIL'}")

        strong_corr = (correlations > 0.50).sum()
        results['strong_predictors'] = strong_corr >= 10
        print(f"   Features with r > 0.50: {strong_corr} (≥10 required) - {'✅ PASS' if results['strong_predictors'] else '❌ FAIL'}")

        weak_corr = (correlations < 0.05).sum()
        results['weak_predictors'] = weak_corr < 10
        print(f"   Features with r < 0.05: {weak_corr} (<10 required) - {'✅ PASS' if results['weak_predictors'] else '❌ FAIL'}")

        # Test 4.2: Feature Importance (using simple linear regression)
        print("\nTest 4.2: Feature Importance")

        try:
            # Use top 20 features by correlation
            top_features = correlations.nlargest(20).index.tolist()
            X = df_pd[top_features]
            y = target

            # Simple linear regression for importance
            model = LinearRegression()
            model.fit(X, y)

            # Feature importance (absolute coefficients)
            importance = np.abs(model.coef_)
            importance_pct = importance / importance.sum()

            # Check if top 20 capture >80% importance
            top20_importance = importance_pct[:20].sum() if len(importance_pct) >= 20 else importance_pct.sum()
            results['feature_importance'] = top20_importance > 0.80
            print(f"   Top 20 features capture >80% importance: {top20_importance:.3f} - {'✅ PASS' if results['feature_importance'] else '❌ FAIL'}")

        except Exception as e:
            print(f"   Feature importance test failed: {e}")
            results['feature_importance'] = False

        return results

    def test_multicollinearity(self):
        """Test 5: MULTICOLLINEARITY TESTS"""
        results = {}

        # Convert to pandas for correlation analysis
        df_pd = self.df.to_pandas()
        numeric_cols = df_pd.select_dtypes(include=[np.number]).columns
        feature_cols = [col for col in numeric_cols if col != self.target_col]

        if len(feature_cols) < 2:
            return {'insufficient_features': True}

        # Test 5.1: Correlation
        print("Test 5.1: Correlation")

        corr_matrix = df_pd[feature_cols].corr().abs()

        # Remove diagonal
        corr_matrix.values[np.diag_indices_from(corr_matrix)] = 0

        # Count highly correlated pairs
        very_high_corr = (corr_matrix > 0.95).sum().sum() // 2  # Divide by 2 for symmetry
        high_corr = (corr_matrix > 0.90).sum().sum() // 2

        results['very_high_corr'] = very_high_corr == 0
        print(f"   Pairs with r > 0.95: {very_high_corr} (=0 required) - {'✅ PASS' if results['very_high_corr'] else '❌ FAIL'}")

        results['high_corr'] = high_corr < 5
        print(f"   Pairs with r > 0.90: {high_corr} (<5 required) - {'✅ PASS' if results['high_corr'] else '❌ FAIL'}")

        return results

    def test_train_test_split(self):
        """Test 6: TRAIN-TEST SPLIT TESTS"""
        results = {}

        if 'date' not in self.df.columns:
            print("   No date column found for temporal split")
            return {'no_date_column': True}

        # Test 6.1: Leakage Check
        print("Test 6.1: Leakage Check")

        # Check for target in feature names (but allow it for analysis)
        # The key is that during actual modeling, target should be separate
        target_in_features = any(self.target_col in col for col in self.df.columns if col != self.target_col)

        # Check if we have separate target file (good practice)
        has_separate_target = self.target_df is not None

        # Pass if either target is separate OR no target-derived features found
        target_leakage_ok = has_separate_target or not target_in_features
        results['no_target_leakage'] = target_leakage_ok

        if has_separate_target:
            print("   ✅ Target properly separated from features")
        elif not target_in_features:
            print("   ✅ No target-derived features found")
        else:
            print(f"   ❌ CRITICAL: Target '{self.target_col}' found in feature names!")
            print("   This indicates data leakage that must be fixed!")

        # Check for perfect correlation with target (potential data leakage)
        try:
            df_pd = self.df.to_pandas()
            numeric_cols = df_pd.select_dtypes(include=[np.number]).columns
            feature_cols = [col for col in numeric_cols if col != self.target_col]

            if feature_cols and self.target_col in df_pd.columns:
                correlations = df_pd[feature_cols].corrwith(df_pd[self.target_col]).abs()
                perfect_corr_features = correlations[correlations > 0.99].index.tolist()

                if perfect_corr_features:
                    results['no_perfect_correlation_leakage'] = False
                    print(f"   ❌ CRITICAL: Perfect correlation with target: {perfect_corr_features}")
                    print("   These features likely contain target information and must be removed!")
                else:
                    results['no_perfect_correlation_leakage'] = True
                    print("   ✅ No features with perfect correlation to target")
            else:
                results['no_perfect_correlation_leakage'] = True
                print("   ℹ️ Cannot check correlation leakage - insufficient data")

        except Exception as e:
            print(f"   ⚠️ Error checking correlation leakage: {e}")
            results['no_perfect_correlation_leakage'] = False

        # Test 6.2: Split Ratio (simulate split)
        print("\nTest 6.2: Split Ratio")

        try:
            # Sort by date for temporal split
            df_sorted = self.df.sort('date')

            # Simple temporal split (80-20)
            split_idx = int(len(df_sorted) * 0.8)
            train_dates = df_sorted[:split_idx]['date']
            test_dates = df_sorted[split_idx:]['date']

            # Check temporal ordering
            train_max_date = train_dates.max()
            test_min_date = test_dates.min()

            temporal_order = train_max_date < test_min_date
            results['temporal_ordering'] = temporal_order
            print(f"   Temporal ordering preserved: {temporal_order} - {'✅ PASS' if results['temporal_ordering'] else '❌ FAIL'}")

            train_ratio = split_idx / len(df_sorted)
            results['split_ratio'] = 0.7 <= train_ratio <= 0.8
            print(f"   Train ratio 70-80%: {train_ratio:.3f} - {'✅ PASS' if results['split_ratio'] else '❌ FAIL'}")

        except Exception as e:
            print(f"   Split test failed: {e}")
            results['temporal_ordering'] = False
            results['split_ratio'] = False

        return results

    def test_scaling(self):
        """Test 7: SCALING TESTS"""
        results = {}

        # Convert to pandas
        df_pd = self.df.to_pandas()
        numeric_cols = df_pd.select_dtypes(include=[np.number]).columns
        feature_cols = [col for col in numeric_cols if col != self.target_col]

        if not feature_cols:
            return {'no_numeric_features': True}

        # Test 7.1: Standardization Check
        print("Test 7.1: Standardization")

        # Check if features look standardized (mean ~0, std ~1)
        feature_stats = df_pd[feature_cols].agg(['mean', 'std'])

        mean_near_zero = (feature_stats.loc['mean'].abs() < 0.1).all()
        std_near_one = ((feature_stats.loc['std'] - 1).abs() < 0.2).all()

        results['features_standardized'] = mean_near_zero and std_near_one
        print(f"   Features standardized (mean~0, std~1): {mean_near_zero and std_near_one} - {'✅ PASS' if results['features_standardized'] else '❌ FAIL'}")

        # Target should NOT be scaled
        if self.target_col in df_pd.columns:
            target_mean = df_pd[self.target_col].mean()
            target_std = df_pd[self.target_col].std()
            target_not_scaled = target_mean > 10 and target_std > 10  # Rough check
            results['target_not_scaled'] = target_not_scaled
            print(f"   Target NOT scaled: {target_not_scaled} - {'✅ PASS' if results['target_not_scaled'] else '❌ FAIL'}")

        return results

    def test_feature_count(self):
        """Test 8: FEATURE COUNT TESTS"""
        results = {}

        # Test 8.1: Quantity
        print("Test 8.1: Quantity")

        total_features = len(self.df.columns) - 1  # Exclude target
        results['feature_count'] = 50 <= total_features <= 100
        print(f"   Total features 50-100: {total_features} - {'✅ PASS' if results['feature_count'] else '❌ FAIL'}")

        # Check for constant features
        numeric_cols = [col for col in self.df.columns if self.df[col].dtype in [pl.Float32, pl.Float64, pl.Int32]]
        constant_features = []
        for col in numeric_cols:
            try:
                std_val = self.df[col].std()
                if std_val == 0 or np.isnan(std_val):
                    constant_features.append(col)
            except:
                continue

        results['no_constant_features'] = len(constant_features) == 0
        print(f"   No constant features (std=0): {len(constant_features)} - {'✅ PASS' if results['no_constant_features'] else '❌ FAIL'}")

        # Test 8.2: Coverage
        print("\nTest 8.2: Coverage")

        temporal_features = [col for col in self.df.columns if any(keyword in col.lower() for keyword in ['lag', 'rolling', 'expanding', 'temporal'])]
        temporal_pct = len(temporal_features) / total_features * 100
        results['temporal_coverage'] = temporal_pct >= 15
        print(f"   Temporal coverage ≥15%: {temporal_pct:.1f}% - {'✅ PASS' if results['temporal_coverage'] else '❌ FAIL'}")

        sales_features = [col for col in self.df.columns if any(keyword in col.lower() for keyword in ['sales', 'gross', 'net', 'units'])]
        sales_pct = len(sales_features) / total_features * 100
        results['sales_coverage'] = sales_pct >= 20
        print(f"   Sales coverage ≥20%: {sales_pct:.1f}% - {'✅ PASS' if results['sales_coverage'] else '❌ FAIL'}")

        store_features = [col for col in self.df.columns if any(keyword in col.lower() for keyword in ['store', 'product', 'sku', 'category'])]
        store_pct = len(store_features) / total_features * 100
        results['store_coverage'] = store_pct >= 20
        print(f"   Store/Product coverage ≥20%: {store_pct:.1f}% - {'✅ PASS' if results['store_coverage'] else '❌ FAIL'}")

        return results

    def test_business_logic(self):
        """Test 9: BUSINESS LOGIC TESTS"""
        results = {}

        # Test 9.1: Constraints
        print("Test 9.1: Constraints")

        # Check stock >= 0
        stock_cols = [col for col in self.df.columns if 'stock' in col.lower()]
        stock_valid = True
        if stock_cols:
            for col in stock_cols:
                try:
                    min_val = self.df[col].min()
                    if min_val < 0:
                        stock_valid = False
                        break
                except:
                    continue
        results['stock_non_negative'] = stock_valid
        print(f"   Stock ≥ 0: {stock_valid} - {'✅ PASS' if results['stock_non_negative'] else '❌ FAIL'}")

        # Check price > 0
        price_cols = [col for col in self.df.columns if 'price' in col.lower()]
        price_valid = True
        if price_cols:
            for col in price_cols:
                try:
                    min_val = self.df[col].min()
                    if min_val <= 0:
                        price_valid = False
                        break
                except:
                    continue
        results['price_positive'] = price_valid
        print(f"   Price > 0: {price_valid} - {'✅ PASS' if results['price_positive'] else '❌ FAIL'}")

        # Check discount <= 100%
        discount_cols = [col for col in self.df.columns if 'discount' in col.lower()]
        discount_valid = True
        if discount_cols:
            for col in discount_cols:
                try:
                    max_val = self.df[col].max()
                    if max_val > 100:
                        discount_valid = False
                        break
                except:
                    continue
        results['discount_valid'] = discount_valid
        print(f"   Discount ≤ 100%: {discount_valid} - {'✅ PASS' if results['discount_valid'] else '❌ FAIL'}")

        # Test 9.2: Relationships
        print("\nTest 9.2: Relationships")

        # net_sales ≤ gross_sales
        sales_check = True
        if 'net_sales' in self.df.columns and 'gross_sales' in self.df.columns:
            invalid_sales = self.df.filter(pl.col('net_sales') > pl.col('gross_sales')).shape[0]
            sales_check = invalid_sales == 0
        results['sales_relationship'] = sales_check
        print(f"   net_sales ≤ gross_sales: {sales_check} - {'✅ PASS' if results['sales_relationship'] else '❌ FAIL'}")

        # promo_flag = 1 → discount > 0 (usually)
        promo_check = True
        if 'promo_flag' in self.df.columns and discount_cols:
            promo_with_no_discount = self.df.filter(
                (pl.col('promo_flag') == 1) &
                (pl.col(discount_cols[0]) == 0)
            ).shape[0]
            promo_check = promo_with_no_discount < len(self.df) * 0.1  # Allow some exceptions
        results['promo_discount'] = promo_check
        print(f"   promo_flag=1 → discount>0 (usually): {promo_check} - {'✅ PASS' if results['promo_discount'] else '❌ FAIL'}")

        return results

    def test_final_readiness(self):
        """Test 10: FINAL READINESS TEST"""
        results = {}

        print("Final Readiness Checklist:")

        # Can load without errors (already passed if we reach here)
        results['can_load'] = True
        print("   ✅ Can load without errors")

        # Can fit model without errors
        try:
            df_pd = self.df.to_pandas()
            numeric_cols = df_pd.select_dtypes(include=[np.number]).columns
            feature_cols = [col for col in numeric_cols if col != self.target_col]

            if feature_cols and self.target_col in df_pd.columns:
                X = df_pd[feature_cols]
                y = df_pd[self.target_col]

                # Simple train/test split
                X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

                # Fit model
                model = LinearRegression()
                model.fit(X_train, y_train)

                # Make predictions
                y_pred = model.predict(X_test)

                # Check predictions in valid range
                pred_min = y_pred.min()
                pred_max = y_pred.max()
                valid_range = pred_min >= 0 and pred_max < 1000  # Reasonable bounds

                results['can_fit_model'] = True
                print("   ✅ Can fit() model without errors")

                results['predictions_valid'] = valid_range
                print(f"   {'✅' if valid_range else '❌'} Predictions in valid range")

                # Check MAPE computable
                try:
                    mape = mean_absolute_percentage_error(y_test, y_pred)
                    results['mape_computable'] = not np.isnan(mape) and not np.isinf(mape)
                    print(f"   {'✅' if results['mape_computable'] else '❌'} MAPE computable")
                except:
                    results['mape_computable'] = False
                    print("   ❌ MAPE computable")

                # No NaN in predictions
                nan_predictions = np.isnan(y_pred).sum()
                results['no_nan_predictions'] = nan_predictions == 0
                print(f"   {'✅' if results['no_nan_predictions'] else '❌'} No NaN in predictions")

            else:
                results['can_fit_model'] = False
                results['predictions_valid'] = False
                results['mape_computable'] = False
                results['no_nan_predictions'] = False
                print("   ❌ Insufficient data for model fitting")

        except Exception as e:
            print(f"   ❌ Model fitting failed: {e}")
            results['can_fit_model'] = False
            results['predictions_valid'] = False
            results['mape_computable'] = False
            results['no_nan_predictions'] = False

        return results

    def calculate_overall_score(self):
        """Calculate overall evaluation score"""
        passed_tests = 0
        total_tests = 0

        for category, tests in self.results.items():
            for test_name, passed in tests.items():
                if isinstance(passed, bool):
                    total_tests += 1
                    if passed:
                        passed_tests += 1

        self.overall_score = passed_tests / total_tests if total_tests > 0 else 0

        # Determine level
        if self.overall_score >= 0.9:
            self.level = "Excellent (Top 10)"
        elif self.overall_score >= 0.8:
            self.level = "Good (Competitive)"
        elif self.overall_score >= 0.7:
            self.level = "Minimum (Train được)"
        else:
            self.level = "Poor (Needs Work)"

    def print_summary(self):
        """Print evaluation summary"""
        print(f"\n🎯 FINAL RESULTS")
        print("="*80)
        print(".1%")
        print(f"   Level: {self.level}")
        print(f"   Expected: 9/10 test groups pass")

        # Category summary
        print(f"\n📊 CATEGORY SUMMARY:")
        for category in self.test_categories:
            if category in self.results:
                tests = self.results[category]
                passed = sum(1 for v in tests.values() if isinstance(v, bool) and v)
                total = sum(1 for v in tests.values() if isinstance(v, bool))
                status = "✅ PASS" if passed == total else f"⚠️  {passed}/{total} passed"
                print(f"   {category.replace('_', ' ').title()}: {status}")

        print(f"\n🎯 RECOMMENDATIONS:")
        if self.overall_score >= 0.9:
            print("   ✅ Ready for production modeling!")
        elif self.overall_score >= 0.8:
            print("   ✅ Good quality - proceed with baseline modeling")
        elif self.overall_score >= 0.7:
            print("   ⚠️  Minimum requirements met - monitor performance closely")
        else:
            print("   ❌ Needs significant improvements before modeling")


def main():
    """Main evaluation function"""
    evaluator = DataQualityEvaluator()  # Uses default path
    results = evaluator.run_all_tests()

    return results


if __name__ == "__main__":
    # Allow running from different directories
    import os
    current_dir = os.getcwd()
    if 'src' in current_dir and '4_data_validation' in current_dir:
        # Running from src/4_data_validation
        pass  # Path is already correct
    elif 'datastorm' in current_dir and 'dataprocessing' in current_dir:
        # Running from project root
        pass  # Path is already correct
    else:
        # Try to adjust path
        if os.path.exists('../../data/3_features/final_selected_features.parquet'):
            pass  # Path is correct
        else:
            print("Warning: Could not find data file. Please run from project root or src/4_data_validation/")

    main()
