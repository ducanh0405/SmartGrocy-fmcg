"""
Tests package initialization.
"""

import sys
import os

# Support running from different contexts
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

try:
    from tests.smoke_tests import SmokeTests
    from tests.data_quality_tests import DataQualityTests
    from tests.feature_tests import FeatureTests
    from tests.model_tests import ModelTests
    from tests.business_tests import BusinessLogicTests
    from tests.integration_tests import IntegrationTests
except ImportError:
    from .smoke_tests import SmokeTests
    from .data_quality_tests import DataQualityTests
    from .feature_tests import FeatureTests
    from .model_tests import ModelTests
    from .business_tests import BusinessLogicTests
    from .integration_tests import IntegrationTests

__all__ = [
    'SmokeTests',
    'DataQualityTests',
    'FeatureTests',
    'ModelTests',
    'BusinessLogicTests',
    'IntegrationTests',
]
