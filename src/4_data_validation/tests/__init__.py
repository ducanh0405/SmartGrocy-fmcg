"""
Tests package initialization.
"""

import os
import sys

# Support running from different contexts
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

try:
    from tests.business_tests import BusinessLogicTests
    from tests.data_quality_tests import DataQualityTests
    from tests.feature_tests import FeatureTests
    from tests.integration_tests import IntegrationTests
    from tests.model_tests import ModelTests
    from tests.smoke_tests import SmokeTests
except ImportError:
    from .business_tests import BusinessLogicTests
    from .data_quality_tests import DataQualityTests
    from .feature_tests import FeatureTests
    from .integration_tests import IntegrationTests
    from .model_tests import ModelTests
    from .smoke_tests import SmokeTests

__all__ = [
    "SmokeTests",
    "DataQualityTests",
    "FeatureTests",
    "ModelTests",
    "BusinessLogicTests",
    "IntegrationTests",
]
