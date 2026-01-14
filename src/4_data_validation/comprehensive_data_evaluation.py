#!/usr/bin/env python3
"""
Comprehensive Data Evaluation Framework for FMCG Sales Forecasting
==================================================================

Enterprise-grade data quality testing with 14 comprehensive test categories
covering all aspects of ML pipeline readiness.

Performance Levels:
- Excellent (Top 10): ≥90% tests pass
- Good (Competitive): ≥80% tests pass
- Minimum (Trainable): ≥70% tests pass
- Poor (Needs Work): <70% tests pass

Usage:
    python src/4_data_validation/comprehensive_data_evaluation.py
"""

import os
import sys

# Add parent directory to path for imports - ALWAYS run this, not just as script
# This enables both direct execution and import from pipeline.py
script_dir = os.path.dirname(os.path.abspath(__file__))
if script_dir not in sys.path:
    sys.path.insert(0, script_dir)
# Also add parent for proper package access
parent_dir = os.path.dirname(script_dir)
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

# Use try/except for both relative and absolute imports
try:
    from base import BaseTestCategory
    from evaluator import DataQualityEvaluator, main
    from registry import get_all_categories, register_test_category
except ImportError:
    from .base import BaseTestCategory
    from .evaluator import DataQualityEvaluator, main
    from .registry import get_all_categories, register_test_category

__all__ = [
    "DataQualityEvaluator",
    "BaseTestCategory",
    "register_test_category",
    "get_all_categories",
    "main",
]

if __name__ == "__main__":
    main()
