"""
Base classes for data quality test categories.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
import pandas as pd


class BaseTestCategory(ABC):
    """
    Abstract base class for test categories.
    
    Each test category should inherit from this class and implement
    the run_tests() method to execute all tests in that category.
    """
    
    def __init__(self, df: pd.DataFrame):
        """
        Initialize test category with DataFrame.
        
        Args:
            df: DataFrame to test
        """
        self.df = df
        self.test_results: Dict[str, Dict[str, Any]] = {}
        self.total_tests = 0
        self.passed_tests = 0
        self.failed_tests = 0
    
    @property
    @abstractmethod
    def category_name(self) -> str:
        """Name of this test category."""
        pass
    
    @abstractmethod
    def run_tests(self) -> None:
        """Run all tests in this category."""
        pass
    
    def _record_test_result(self, test_name: str, success: bool, 
                            actual: str, expected: str) -> None:
        """
        Record individual test result.
        
        Args:
            test_name: Name of the test
            success: Whether test passed
            actual: Actual value/result
            expected: Expected value/criteria
        """
        self.total_tests += 1
        if success:
            self.passed_tests += 1
            status = "✅ PASS"
        else:
            self.failed_tests += 1
            status = "❌ FAIL"
        
        self.test_results[test_name] = {
            'status': 'pass' if success else 'fail',
            'actual': actual,
            'expected': expected
        }
        
        print(f"  {status} {test_name}: {actual} ({expected})")
    
    def _record_test_failure(self, test_name: str, error: str) -> None:
        """
        Record test failure due to error.
        
        Args:
            test_name: Name of the test
            error: Error message
        """
        self.total_tests += 1
        self.failed_tests += 1
        
        self.test_results[test_name] = {
            'status': 'fail',
            'error': error
        }
        
        print(f"  ❌ FAIL {test_name}: {error}")
    
    def get_results(self) -> Dict[str, Any]:
        """
        Get results for this test category.
        
        Returns:
            Dictionary with test results and statistics
        """
        return {
            'category': self.category_name,
            'total_tests': self.total_tests,
            'passed_tests': self.passed_tests,
            'failed_tests': self.failed_tests,
            'test_results': self.test_results
        }
