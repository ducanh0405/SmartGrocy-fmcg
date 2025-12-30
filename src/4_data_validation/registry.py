"""
Test category registry for dynamic test registration.
"""

import sys
import os

# Support running from different contexts
script_dir = os.path.dirname(os.path.abspath(__file__))
if script_dir not in sys.path:
    sys.path.insert(0, script_dir)

from typing import Dict, Type, List

try:
    from base import BaseTestCategory
except ImportError:
    from .base import BaseTestCategory

# Global registry for test categories
_TEST_CATEGORIES: Dict[str, Type[BaseTestCategory]] = {}


def register_test_category(name: str):
    """
    Decorator to register a test category.
    
    Args:
        name: Display name for the test category
        
    Example:
        @register_test_category("🔥 SMOKE TESTS")
        class SmokeTests(BaseTestCategory):
            ...
    """
    def decorator(cls: Type[BaseTestCategory]):
        _TEST_CATEGORIES[name] = cls
        return cls
    return decorator


def get_all_categories() -> Dict[str, Type[BaseTestCategory]]:
    """
    Get all registered test categories.
    
    Returns:
        Dictionary mapping category names to category classes
    """
    return _TEST_CATEGORIES.copy()


def get_category_names() -> List[str]:
    """
    Get list of registered category names.
    
    Returns:
        List of category names in registration order
    """
    return list(_TEST_CATEGORIES.keys())
