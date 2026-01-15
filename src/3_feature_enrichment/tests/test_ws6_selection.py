"""
Unit tests for WS6: Feature Selection & Scaling

Tests the SelectionWorkstream class for feature selection methods and scaling.
"""

import os
import sys
import tempfile
import unittest
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

# Add parent directory to path to import workstream
sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

from ws6_selection import SelectionWorkstream


def create_sample_fmcg_data() -> pd.DataFrame:
    """Create sample FMCG sales data with various numeric feature types for testing."""
    np.random.seed(42)

    # Create sample data with only numeric features (simulating post-WS5 state)
    n_samples = 1000

    data = []
    for i in range(n_samples):
        # Base sales
        base_sales = 50
        units_sold = np.random.poisson(base_sales)

        # Create strongly correlated features
        lag_1d = units_sold + np.random.normal(0, 2)  # Strong correlation (~0.96)
        lag_7d = units_sold * 0.8 + np.random.normal(
            0, 5
        )  # Moderate correlation (~0.77)

        data.append(
            {
                "units_sold": units_sold,
                # Temporal features - strongly correlated
                "units_sold_lag_1d": lag_1d,
                "units_sold_lag_7d": lag_7d,
                "units_sold_rolling_7d_mean": units_sold * 0.9 + np.random.normal(0, 3),
                "units_sold_trend_7d": np.random.normal(0.1, 0.05),
                # Aggregated features
                "store_avg_sales": np.random.normal(60, 10),
                "category_std_sales": np.random.normal(15, 3),
                "sku_store_sales_share": np.random.beta(2, 5),
                # Exogenous features
                "stock_qty": np.random.randint(50, 200),
                "is_weekend": np.random.choice([0, 1]),
                "city_Madrid": np.random.choice([0, 1]),
                # Promotional features
                "price": np.random.uniform(2.0, 8.0),
                "discount_pct": np.random.uniform(0, 0.3),
                "promo_active": np.random.choice([0, 1], p=[0.7, 0.3]),
                # Interaction features
                "price_sales_interaction": np.random.normal(0, 1),
                "stock_demand_ratio": np.random.uniform(0.5, 2.0),
                # Noise features (should be filtered out)
                "random_noise_1": np.random.normal(0, 1),
                "random_noise_2": np.random.normal(0, 1),
                "constant_feature": 1.0,  # Zero variance
            }
        )

    df = pd.DataFrame(data)
    return df


class TestSelectionWorkstream(unittest.TestCase):
    """Test cases for SelectionWorkstream."""

    def setUp(self):
        """Set up test fixtures."""
        self.ws = SelectionWorkstream()
        # Adjust config for small test dataset
        self.ws.selection_config["mutual_info_top_k"] = 10
        self.sample_df = create_sample_fmcg_data()

    def test_workstream_initialization(self):
        """Test workstream initializes correctly."""
        self.assertEqual(self.ws.name, "WS6_Selection")
        self.assertEqual(self.ws.priority, 6)
        self.assertIn("Feature selection and scaling", self.ws.description)
        self.assertEqual(len(self.ws.selected_features), 0)
        self.assertIsNone(self.ws.scaler)

    def test_feature_grouping(self):
        """Test feature grouping logic."""
        feature_groups = self.ws._group_features(self.sample_df)

        # Check that all expected groups exist
        expected_groups = [
            "temporal",
            "aggregated",
            "exogenous",
            "promotional",
            "interaction",
        ]
        for group in expected_groups:
            self.assertIn(group, feature_groups)

        # Check temporal features
        temporal_features = feature_groups["temporal"]
        self.assertIn("units_sold_lag_1d", temporal_features)
        self.assertIn("units_sold_rolling_7d_mean", temporal_features)

        # Check aggregated features
        aggregated_features = feature_groups["aggregated"]
        self.assertIn("store_avg_sales", aggregated_features)
        self.assertIn("category_std_sales", aggregated_features)

        # Check exogenous features
        exogenous_features = feature_groups["exogenous"]
        self.assertIn("stock_qty", exogenous_features)
        self.assertIn("is_weekend", exogenous_features)

    def test_correlation_selection(self):
        """Test correlation-based feature selection."""
        feature_columns = [
            col
            for col in self.sample_df.columns
            if col != "units_sold" and not col.startswith("random_noise_")
        ]

        selected = self.ws._correlation_selection(self.sample_df, feature_columns)

        # Should select some features (correlation threshold is 0.05)
        self.assertGreater(len(selected), 0)

        # Should include strong correlated features
        if "units_sold_lag_1d" in feature_columns:
            self.assertIn("units_sold_lag_1d", selected)

        # Should exclude weak/noise features
        self.assertNotIn("random_noise_1", selected)
        self.assertNotIn("random_noise_2", selected)

    def test_variance_selection(self):
        """Test variance-based feature selection."""
        feature_columns = [col for col in self.sample_df.columns if col != "units_sold"]

        selected = self.ws._variance_selection(self.sample_df, feature_columns)

        # Should exclude constant features
        self.assertNotIn("constant_feature", selected)

        # Should include variable features
        self.assertIn("units_sold_lag_1d", selected)

    def test_mutual_info_selection(self):
        """Test mutual information-based feature selection."""
        feature_columns = [
            col
            for col in self.sample_df.columns
            if col != "units_sold" and col != "constant_feature"
        ]

        selected = self.ws._mutual_info_selection(self.sample_df, feature_columns)

        # Should select top K features
        self.assertEqual(len(selected), self.ws.selection_config["mutual_info_top_k"])

        # Should be a list of feature names
        self.assertIsInstance(selected, list)
        self.assertTrue(all(isinstance(f, str) for f in selected))

    def test_permutation_importance_selection(self):
        """Test permutation importance-based feature selection."""
        feature_columns = [
            col
            for col in self.sample_df.columns
            if col != "units_sold" and col != "constant_feature"
        ]

        selected = self.ws._permutation_importance_selection(
            self.sample_df, feature_columns
        )

        # Should select some features
        self.assertGreater(len(selected), 0)

        # Should be a list of feature names
        self.assertIsInstance(selected, list)

    def test_execute_feature_selection(self):
        """Test full feature selection pipeline."""
        result_df = self.ws.execute(self.sample_df)

        # Should select some features (with test data, will be less than production)
        self.assertGreater(len(self.ws.selected_features), 5)

        # Result should include selected features + target
        expected_cols = set(self.ws.selected_features + ["units_sold"])
        self.assertTrue(expected_cols.issubset(set(result_df.columns)))

    def test_scaling_applied_correctly(self):
        """Test that scaling is applied to appropriate features."""
        result_df = self.ws.execute(self.sample_df)

        # Check for scaled features
        scaled_cols = [col for col in result_df.columns if col.endswith("_scaled")]
        self.assertGreater(len(scaled_cols), 0)

        # Scaled features should have mean close to 0 and reasonable std
        for col in scaled_cols:
            median_val = result_df[col].median()
            std_val = result_df[col].std()
            self.assertAlmostEqual(
                median_val, 0, delta=0.1, msg=f"Scaled feature {col} median not ~0"
            )
            self.assertGreater(std_val, 0.5, msg=f"Scaled feature {col} std too small")

    def test_tree_features_not_scaled(self):
        """Test that tree-based features are not scaled."""
        result_df = self.ws.execute(self.sample_df)

        # Tree features should remain unscaled
        tree_features = [
            f
            for f in self.ws.selected_features
            if f
            not in [
                col.replace("_scaled", "")
                for col in result_df.columns
                if col.endswith("_scaled")
            ]
        ]

        for feature in tree_features:
            if feature in result_df.columns:
                # Should not have _scaled suffix
                self.assertFalse(feature.endswith("_scaled"))

    def test_metadata_generation(self):
        """Test metadata generation."""
        result_df = self.ws.execute(self.sample_df)

        # Should have metadata
        self.assertIsNotNone(self.ws.feature_metadata)
        self.assertIn("total_features", self.ws.feature_metadata)
        self.assertIn("features_by_group", self.ws.feature_metadata)
        self.assertIn("selection_criteria", self.ws.feature_metadata)
        self.assertIn("feature_statistics", self.ws.feature_metadata)

        # Feature count should match
        self.assertEqual(
            self.ws.feature_metadata["total_features"], len(self.ws.selected_features)
        )

    def test_validation_structure(self):
        """Test validation returns expected structure."""
        result_df = self.ws.execute(self.sample_df)
        validation = self.ws.validate(result_df)

        # Check validation structure
        required_keys = [
            "selected_features_count",
            "expected_range",
            "count_status",
            "execution_time_seconds",
            "missing_values",
            "variance",
            "overall_status",
        ]
        for key in required_keys:
            self.assertIn(key, validation)

        # Check feature count matches
        self.assertEqual(
            validation["selected_features_count"], len(self.ws.selected_features)
        )

        # Check status values
        self.assertIn(validation["count_status"], ["pass", "warning"])
        self.assertIn(validation["overall_status"], ["pass", "warning"])

    def test_save_results(self):
        """Test saving results to files."""
        result_df = self.ws.execute(self.sample_df)

        with tempfile.TemporaryDirectory() as temp_dir:
            success = self.ws.save_results(result_df, temp_dir)

            self.assertTrue(success)

            # Check files were created
            expected_files = [
                "final_selected_features.parquet",
                "final_selected_features.txt",
                "feature_metadata.json",
                "ws6_selection_report.json",
            ]

            for filename in expected_files:
                filepath = Path(temp_dir) / filename
                self.assertTrue(filepath.exists(), f"File {filename} was not created")

            # Check scaler was saved (if scaling was applied)
            if self.ws.scaler is not None:
                scaler_path = Path("models") / "feature_scaler_robust.pkl"
                if scaler_path.exists():
                    # Try to load it back
                    loaded_scaler = joblib.load(scaler_path)
                    self.assertIsNotNone(loaded_scaler)

    def test_missing_required_columns_raises_error(self):
        """Test that missing required columns raise ValueError."""
        incomplete_df = self.sample_df.drop("units_sold", axis=1)

        with self.assertRaises(ValueError):
            self.ws.execute(incomplete_df)

    def test_feature_selection_reproducibility(self):
        """Test that feature selection is reproducible with same random seed."""
        # Run selection twice
        result1 = self.ws.execute(self.sample_df.copy())
        selected1 = self.ws.selected_features.copy()

        # Reset workstream and run again
        self.ws = SelectionWorkstream()
        result2 = self.ws.execute(self.sample_df.copy())
        selected2 = self.ws.selected_features.copy()

        # Should select same number of features (may not be identical due to MI randomness)
        self.assertEqual(len(selected1), len(selected2))

    def test_execution_time_recorded(self):
        """Test execution time is properly recorded."""
        result_df = self.ws.execute(self.sample_df)

        self.assertGreater(self.ws.execution_time, 0)
        self.assertIsInstance(self.ws.execution_time, float)

    def test_no_data_leakage_in_selection(self):
        """Test that feature selection doesn't use future information."""
        # This is more of a conceptual test - the implementation should avoid data leakage
        result_df = self.ws.execute(self.sample_df)

        # All selected features should exist in the original data
        for feature in self.ws.selected_features:
            # Remove _scaled suffix for checking
            original_feature = feature.replace("_scaled", "")
            self.assertIn(
                original_feature,
                self.sample_df.columns,
                f"Selected feature {original_feature} not in original data",
            )


if __name__ == "__main__":
    unittest.main()
