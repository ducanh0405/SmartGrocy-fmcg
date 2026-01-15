"""
Unit Tests for Step 4: Model Training

Tests the orchestration logic of the refactored step4_training.py module.
Uses mocking to avoid heavy computations and external dependencies.
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import numpy as np
import pandas as pd
import pytest

# Add project root to sys.path to ensure imports work
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.pipeline_steps import step4_training  # noqa: E402


@pytest.fixture
def mock_data():
    """Create mock train/test data."""
    X_train = pd.DataFrame(
        {"feature1": np.random.rand(100), "feature2": np.random.rand(100)}
    )
    y_train = pd.Series(np.random.rand(100), name="units_sold")

    X_test = pd.DataFrame(
        {"feature1": np.random.rand(20), "feature2": np.random.rand(20)}
    )
    y_test = pd.Series(np.random.rand(20), name="units_sold")

    return X_train, y_train, X_test, y_test


@pytest.fixture
def mock_modules():
    """Mock external modules that are dynamically imported."""

    # Mock FeatureValidator
    validator_mock = MagicMock()
    validator_mock.validate_and_align.side_effect = lambda xt, xe: (xt, xe)

    # Mock Validation Utils (Leakage Audit)
    leakage_result = MagicMock()
    leakage_result.is_clean = True
    leakage_module = MagicMock()
    leakage_module.audit_feature_leakage.return_value = leakage_result

    # Mock XGBoost Trainer
    trainer_instance = MagicMock()
    trainer_instance.train.return_value = {"0.5": "model_obj"}
    trainer_instance.predict.return_value = pd.DataFrame({"q_50": [10] * 20})
    trainer_instance.evaluate_models.return_value = {"median_mape": 25.0}

    trainer_module = MagicMock()
    trainer_module.XGBoostQuantileTrainer.return_value = trainer_instance
    trainer_module.QuantileTrainerConfig = MagicMock()

    # Mock Post Processing
    post_proc = MagicMock()
    post_proc.apply_zero_clipping.side_effect = lambda x: x
    post_proc.apply_bias_correction.return_value = (
        pd.DataFrame({"q_50": [10] * 20}),
        1.0,
    )
    post_proc.apply_integer_rounding.side_effect = lambda x: x
    post_proc.computed_weighted_mape.return_value = 15.0

    # Mock CQR Calibrator
    cqr_module = MagicMock()
    cqr_module.apply_cqr_calibration.return_value = (
        pd.DataFrame({"q_50": [10] * 20}),
        MagicMock(),
    )

    return {
        "validator": validator_mock,
        "leakage": leakage_module,
        "trainer": trainer_module,
        "post_proc": post_proc,
        "cqr": cqr_module,
    }


class TestStep4Training:
    @patch("src.pipeline_steps.step4_training.pd.read_parquet")
    @patch("src.pipeline_steps.step4_training.Path.exists")
    @patch("src.pipeline_steps.step4_training._import_src_module")
    @patch("src.core.utils.feature_validator.FeatureValidator")
    def test_run_model_training_success(
        self,
        mock_validator_cls,
        mock_import,
        mock_exists,
        mock_read_parquet,
        mock_data,
        mock_modules,
    ):
        """Test successful execution of run_model_training."""
        X_train, y_train, X_test, y_test = mock_data

        # Setup Mocks
        mock_exists.return_value = True  # All files exist

        # Mock read_parquet to return our mock data
        # Order: X_train, y_train, X_test, y_test
        mock_read_parquet.side_effect = [
            X_train,
            y_train.to_frame(),
            X_test,
            y_test.to_frame(),
        ]

        # Mock validator
        mock_validator_cls.return_value = mock_modules["validator"]

        # Mock dynamic imports
        def import_side_effect(name, path):
            if name == "_ds_validation_utils":
                return mock_modules["leakage"]
            if name == "_ds_xgb_quantile_trainer":
                return mock_modules["trainer"]
            if name == "_ds_post_proc":
                return mock_modules["post_proc"]
            if name == "_ds_cqr_calibrator":
                return mock_modules["cqr"]
            return MagicMock()

        mock_import.side_effect = import_side_effect

        # Run Function
        result = step4_training.run_model_training(sample_training=False)

        # Assertions
        assert result is True

        # verify steps were called
        mock_modules["validator"].validate_and_align.assert_called()
        mock_modules["leakage"].audit_feature_leakage.assert_called()
        mock_modules[
            "trainer"
        ].XGBoostQuantileTrainer.return_value.train.assert_called()
        mock_modules["post_proc"].apply_bias_correction.assert_called()

    @patch("src.pipeline_steps.step4_training._load_training_data")
    def test_run_model_training_data_load_error(self, mock_load):
        """Test failure when data loading fails."""
        mock_load.side_effect = FileNotFoundError("No data")

        result = step4_training.run_model_training()

        assert result is False

    @patch("src.pipeline_steps.step4_training.pd.read_parquet")
    @patch("src.pipeline_steps.step4_training.Path.exists")
    @patch("src.pipeline_steps.step4_training._import_src_module")
    @patch("src.core.utils.feature_validator.FeatureValidator")
    def test_run_model_training_leakage_detected(
        self,
        mock_validator_cls,
        mock_import,
        mock_exists,
        mock_read_parquet,
        mock_data,
        mock_modules,
    ):
        """Test leakage detection logic removes columns."""
        X_train, y_train, X_test, y_test = mock_data
        mock_exists.return_value = True
        mock_read_parquet.side_effect = [
            X_train,
            y_train.to_frame(),
            X_test,
            y_test.to_frame(),
        ]
        mock_validator_cls.return_value = mock_modules["validator"]

        # Simulate Leakage
        leakage_result = MagicMock()
        leakage_result.is_clean = False
        leakage_result.leaked_features = ["feature1"]  # feature1 is leaky
        mock_modules["leakage"].audit_feature_leakage.return_value = leakage_result

        # Configure imports
        def import_side_effect(name, path):
            if name == "_ds_validation_utils":
                return mock_modules["leakage"]
            if name == "_ds_xgb_quantile_trainer":
                return mock_modules["trainer"]
            # Allow others to return mocks
            return MagicMock()

        mock_import.side_effect = import_side_effect

        # Run
        step4_training.run_model_training()

        # Assertions
        # Trainer should receive data WITHOUT feature1
        # Get the call args to train()
        call_args = mock_modules[
            "trainer"
        ].XGBoostQuantileTrainer.return_value.train.call_args
        X_train_passed = call_args[0][0]

        assert "feature1" not in X_train_passed.columns
        assert "feature2" in X_train_passed.columns
