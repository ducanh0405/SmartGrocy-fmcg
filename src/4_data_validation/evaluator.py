"""
Data Quality Evaluator - Main orchestrator for comprehensive data evaluation.
"""

import sys
import os

# Support running as script
script_dir = os.path.dirname(os.path.abspath(__file__))
if script_dir not in sys.path:
    sys.path.insert(0, script_dir)

import time
import json
import pandas as pd
from pathlib import Path
from typing import Dict, Any, List

try:
    from registry import get_all_categories
    from base import BaseTestCategory
except ImportError:
    from .registry import get_all_categories
    from .base import BaseTestCategory


class DataQualityEvaluator:
    """
    Comprehensive data quality evaluator for FMCG sales forecasting.
    
    Tests 14 categories covering smoke tests, unit tests, integration tests,
    regression tests, and business logic validation.
    """
    
    def __init__(self):
        """Initialize evaluator with test tracking."""
        self.test_results = {}
        self.total_tests = 0
        self.passed_tests = 0
        self.failed_tests = 0
        self.overall_score = 0.0
        self.level = "Not Evaluated"
        
        # Data paths to try (prioritize FULL data first, then fallback to samples)
        self.data_paths = [
            "data/3_features/final_selected_features.parquet",  # Full data (1.1M rows, 81 cols)
            "data/3_features/production_master_table.parquet",
            "data/3_features/memory_optimized_features.parquet",
            "data/3_features/final_complete_dataset.parquet",
            "data/3_features/enhanced_complete_features.parquet",
            "data/3_features/final_selected_features_cleaned.parquet",  # Sample fallback (11k rows)
        ]
        
        self.df = None
        self._test_categories = None
    
    def _get_test_categories(self):
        """Load test categories lazily to avoid import issues."""
        if self._test_categories is None:
            try:
                from tests.smoke_tests import SmokeTests
                from tests.data_quality_tests import DataQualityTests
                from tests.feature_tests import FeatureTests
                from tests.model_tests import ModelTests
                from tests.business_tests import BusinessLogicTests
                from tests.integration_tests import IntegrationTests
            except ImportError:
                from .tests.smoke_tests import SmokeTests
                from .tests.data_quality_tests import DataQualityTests
                from .tests.feature_tests import FeatureTests
                from .tests.model_tests import ModelTests
                from .tests.business_tests import BusinessLogicTests
                from .tests.integration_tests import IntegrationTests
            
            self._test_categories = [
                ("🔥 SMOKE TESTS", SmokeTests),
                ("📊 DATA QUALITY TESTS", DataQualityTests),
                ("📦 FEATURE COMPLETENESS TESTS", FeatureTests),
                ("🎯 PREDICTIVE POWER TESTS", ModelTests),
                ("💼 BUSINESS LOGIC TESTS", BusinessLogicTests),
                ("🔧 INTEGRATION TESTS", IntegrationTests),
            ]
        return self._test_categories
    
    def run_all_tests(self) -> Dict[str, Any]:
        """
        Run all test categories.
        
        Returns:
            Comprehensive test results
        """
        print("🔬 COMPREHENSIVE DATA EVALUATION FRAMEWORK")
        print("=" * 60)
        start_time = time.time()
        
        try:
            # Load data first
            if not self._load_data():
                return self._create_error_result("Failed to load data")
            
            # Run all test categories
            for category_name, test_class in self._get_test_categories():
                print(f"\n{category_name}")
                print("-" * 50)
                try:
                    test_instance = test_class(self.df)
                    test_instance.run_tests()
                    
                    # Aggregate results
                    results = test_instance.get_results()
                    self.total_tests += results['total_tests']
                    self.passed_tests += results['passed_tests']
                    self.failed_tests += results['failed_tests']
                    self.test_results.update(results['test_results'])
                    
                    # Update df if it was optimized
                    if hasattr(test_instance, 'df') and test_instance.df is not None:
                        self.df = test_instance.df
                        
                except Exception as e:
                    print(f"❌ {category_name} failed with error: {e}")
                    self._record_test_failure(f"{category_name.lower().replace(' ', '_')}", str(e))
            
            # Calculate final results
            self._calculate_final_score()
            
            elapsed = time.time() - start_time
            print(f"\n⏱  Total evaluation time: {elapsed:.1f} seconds")
            
            return self._create_final_result()
            
        except Exception as e:
            return self._create_error_result(str(e))
    
    def _load_data(self) -> bool:
        """Load the best available data file."""
        for data_path in self.data_paths:
            try:
                if Path(data_path).exists():
                    print(f"Loading data from: {data_path}")
                    self.df = pd.read_parquet(data_path)
                    print(f"✅ Loaded {self.df.shape[0]:,} rows × {self.df.shape[1]} columns")
                    return True
            except Exception as e:
                print(f"❌ Failed to load {data_path}: {e}")
                continue
        
        print("❌ No valid data file found")
        return False
    
    def _record_test_failure(self, test_name: str, error: str) -> None:
        """Record test failure."""
        self.total_tests += 1
        self.failed_tests += 1
        
        self.test_results[test_name] = {
            'status': 'fail',
            'error': error
        }
    
    def _calculate_final_score(self) -> None:
        """Calculate overall score and performance level."""
        if self.total_tests == 0:
            self.overall_score = 0.0
            self.level = "No Tests Run"
            return
        
        self.overall_score = (self.passed_tests / self.total_tests) * 100
        
        if self.overall_score >= 90:
            self.level = "Excellent (Top 10)"
        elif self.overall_score >= 80:
            self.level = "Good (Competitive)"
        elif self.overall_score >= 70:
            self.level = "Minimum (Trainable)"
        else:
            self.level = "Poor (Needs Work)"
    
    def _create_final_result(self) -> Dict[str, Any]:
        """Create final comprehensive result."""
        return {
            'overall_score': self.overall_score,
            'level': self.level,
            'total_tests': self.total_tests,
            'passed_tests': self.passed_tests,
            'failed_tests': self.failed_tests,
            'test_results': self.test_results,
            'data_shape': self.df.shape if self.df is not None else None,
            'recommendations': self._generate_recommendations()
        }
    
    def _create_error_result(self, error: str) -> Dict[str, Any]:
        """Create error result."""
        return {
            'overall_score': 0.0,
            'level': 'Error',
            'error': error,
            'total_tests': 0,
            'passed_tests': 0,
            'failed_tests': 0
        }
    
    def _generate_recommendations(self) -> List[str]:
        """Generate actionable recommendations based on test results."""
        recommendations = []
        
        if self.overall_score < 70:
            recommendations.append("Major data quality issues detected - review data cleaning pipeline")
        
        if any(result.get('status') == 'fail' for result in self.test_results.values()):
            recommendations.append("Address failed tests before model training")
        
        if self.df is not None and self.df.shape[1] < 20:
            recommendations.append("Very few features - consider adding more feature engineering")
        
        return recommendations


def main():
    """Main execution function."""
    print("FMCG Sales Forecasting - Comprehensive Data Evaluation")
    print("=" * 60)
    
    evaluator = DataQualityEvaluator()
    results = evaluator.run_all_tests()
    
    print(f"\n🏆 FINAL SCORE: {results['overall_score']:.1f}% - {results['level']}")
    print(f"📋 Tests: {results['passed_tests']}/{results['total_tests']} passed")
    
    if results.get('recommendations'):
        print("\n💡 RECOMMENDATIONS:")
        for rec in results['recommendations']:
            print(f"   • {rec}")
    
    # Save results
    output_file = "data/3_features/comprehensive_evaluation_results.json"
    Path(output_file).parent.mkdir(exist_ok=True)
    
    with open(output_file, 'w') as f:
        json.dump(results, f, indent=2, default=str)
    
    print(f"\n📁 Results saved to: {output_file}")


if __name__ == "__main__":
    main()
