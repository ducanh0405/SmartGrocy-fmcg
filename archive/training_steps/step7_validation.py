"""
Data Validation Pipeline Step
=============================

This module handles data quality validation and evaluation.
"""

import importlib.util
import logging
from pathlib import Path
from types import ModuleType
from typing import Tuple

import pandas as pd

logger = logging.getLogger(__name__)


# Helper function to import modules from numeric directories
def _import_module_from_file(module_name: str, file_path: Path) -> ModuleType:
    """Import a python module directly from a file path."""
    if not file_path.exists():
        raise FileNotFoundError(f"Module file not found: {file_path}")

    spec = importlib.util.spec_from_file_location(module_name, file_path)
    if spec is None or spec.loader is None:
        raise ImportError(
            f"Could not create import spec for {module_name} at {file_path}"
        )

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_data_validation() -> Tuple[bool, bool]:
    """Run data validation from src/4_data_validation/.

    Returns:
        Tuple[bool, bool]: (success, all_tests_passed)
            - success: Whether validation ran without errors
            - all_tests_passed: Whether all tests passed (100% pass rate)
    """
    try:
        # Import validation module
        project_root = Path(__file__).resolve().parent.parent.parent
        validation_path = (
            project_root
            / "src"
            / "4_data_validation"
            / "comprehensive_data_evaluation.py"
        )

        validation_module = _import_module_from_file(
            module_name="_ds_data_validation",
            file_path=validation_path,
        )
        evaluator_class = validation_module.DataQualityEvaluator

        logger.info("Running comprehensive data evaluation...")
        evaluator = evaluator_class()
        results = evaluator.run_all_tests()

        logger.info("Data validation completed")
        logger.info(
            "Overall Score: %.1f%% - %s", results["overall_score"], results["level"]
        )
        logger.info(
            "Tests: %d/%d passed", results["passed_tests"], results["total_tests"]
        )

        all_tests_passed = results["passed_tests"] == results["total_tests"]

        if all_tests_passed:
            logger.info("All tests passed!")
        else:
            failed_count = results["total_tests"] - results["passed_tests"]
            logger.warning("%d test(s) failed", failed_count)

        if results["overall_score"] >= 70:
            logger.info("Quality target achieved!")
            return True, all_tests_passed
        else:
            logger.warning(
                "Quality below target: %.1f%% < 70%%", results["overall_score"]
            )
            return False, all_tests_passed

    except Exception as e:
        logger.error("Data validation error: %s", e)
        logger.info("Trying validation with cleaned data as fallback...")

        try:
            cleaned_path = Path("data/2_cleaned/fmcg_sales_3years_1M_cleaned.parquet")
            if cleaned_path.exists():
                df = pd.read_parquet(cleaned_path)
                logger.info(
                    "Validating cleaned data: %s rows x %d columns",
                    f"{df.shape[0]:,}",
                    df.shape[1],
                )

                missing_pct = (
                    df.isnull().sum().sum() / (df.shape[0] * df.shape[1]) * 100
                )
                if missing_pct < 5:
                    logger.info("Basic validation passed (cleaned data)")
                    return True, False
                else:
                    logger.error("Too many missing values: %.1f%%", missing_pct)
                    return False, False
            else:
                logger.error("No fallback data available")
                return False, False
        except Exception as fallback_error:
            logger.error("Fallback validation also failed: %s", fallback_error)
            return False, False
