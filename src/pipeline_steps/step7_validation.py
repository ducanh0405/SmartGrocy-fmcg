"""
Data Validation Pipeline Step
=============================

This module handles data quality validation and evaluation.
"""

import pandas as pd
from pathlib import Path
from typing import Tuple
import importlib.util
from types import ModuleType


# Helper function to import modules from numeric directories
def _import_module_from_file(module_name: str, file_path: Path) -> ModuleType:
    """Import a python module directly from a file path."""
    if not file_path.exists():
        raise FileNotFoundError(f"Module file not found: {file_path}")

    spec = importlib.util.spec_from_file_location(module_name, file_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not create import spec for {module_name} at {file_path}")

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_data_validation() -> Tuple[bool, bool]:
    """
    Run data validation from src/4_data_validation/

    Returns:
        Tuple[bool, bool]: (success, all_tests_passed) 
            - success: Whether validation ran without errors
            - all_tests_passed: Whether all tests passed (100% pass rate)
    """
    try:
        # Import validation module
        project_root = Path(__file__).resolve().parent.parent.parent
        validation_path = project_root / "src" / "4_data_validation" / "comprehensive_data_evaluation.py"
        
        validation_module = _import_module_from_file(
            module_name="_ds_data_validation",
            file_path=validation_path,
        )
        DataQualityEvaluator = getattr(validation_module, "DataQualityEvaluator")

        print("Running comprehensive data evaluation...")
        evaluator = DataQualityEvaluator()
        results = evaluator.run_all_tests()

        print("\nData validation completed")
        print(f"   Overall Score: {results['overall_score']:.1f}% - {results['level']}")
        print(f"   Tests: {results['passed_tests']}/{results['total_tests']} passed")

        all_tests_passed = results['passed_tests'] == results['total_tests']
        
        if all_tests_passed:
            print("   ✅ All tests passed!")
        else:
            failed_count = results['total_tests'] - results['passed_tests']
            print(f"   ⚠️  {failed_count} test(s) failed")

        if results['overall_score'] >= 70:
            print("   🎯 Quality target achieved!")
            return True, all_tests_passed
        else:
            print(f"   Warning: Quality below target: {results['overall_score']:.1f}% < 70%")
            return False, all_tests_passed

    except Exception as e:
        print(f"❌ Data validation error: {e}")
        print("   Trying validation with cleaned data as fallback...")
        
        try:
            cleaned_path = Path("data/2_cleaned/fmcg_sales_3years_1M_cleaned.parquet")
            if cleaned_path.exists():
                df = pd.read_parquet(cleaned_path)
                print(f"   Validating cleaned data: {df.shape[0]:,} rows × {df.shape[1]} columns")

                missing_pct = df.isnull().sum().sum() / (df.shape[0] * df.shape[1]) * 100
                if missing_pct < 5:
                    print("   Basic validation passed (cleaned data)")
                    return True, False
                else:
                    print(f"   ❌ Too many missing values: {missing_pct:.1f}%")
                    return False, False
            else:
                print("   ❌ No fallback data available")
                return False, False
        except Exception as fallback_error:
            print(f"   ❌ Fallback validation also failed: {fallback_error}")
            return False, False
