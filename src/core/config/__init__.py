"""
Core Configuration Module
=========================

Provides configuration and schema classes for the FMCG forecasting pipeline.

Imports:
    - DataSchema: Configurable column name mapping
    - get_schema: Get cached schema instance
    - get_config: Get pipeline configuration (from parent config.py)
"""

from .schema import DataSchema, get_schema, reset_schema_cache

# Re-export from parent config.py (src/core/config.py)
# This resolves the naming conflict between config.py and config/ directory
import importlib.util
from pathlib import Path

# Load the parent config.py directly
_parent_config_path = Path(__file__).parent.parent / "config.py"
_spec = importlib.util.spec_from_file_location("_core_config", _parent_config_path)
_config_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_config_module)

# Re-export key items
get_config = _config_module.get_config
FMCGConfig = _config_module.FMCGConfig
load_production_config = _config_module.load_production_config
load_development_config = _config_module.load_development_config

__all__ = [
    "DataSchema",
    "get_schema",
    "reset_schema_cache",
    "get_config",
    "FMCGConfig",
    "load_production_config",
    "load_development_config",
]
