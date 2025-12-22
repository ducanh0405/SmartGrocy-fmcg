"""
Configuration Management Module

Centralized configuration management for database connections and application settings.
Loads credentials from YAML config files and provides consistent access across the project.
"""

import os
import yaml
from pathlib import Path
from typing import Dict, Any


class ConfigManager:
    """Centralized configuration manager."""

    def __init__(self, config_dir: str = "configs"):
        self.config_dir = Path(__file__).parent.parent.parent / config_dir
        self._configs = {}

    def load_config(self, config_name: str) -> Dict[str, Any]:
        """Load configuration from YAML file."""
        if config_name in self._configs:
            return self._configs[config_name]

        config_path = self.config_dir / f"{config_name}.yaml"
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
                self._configs[config_name] = config
                return config
        except FileNotFoundError:
            raise FileNotFoundError(f"Configuration file not found: {config_path}")
        except yaml.YAMLError as e:
            raise ValueError(f"Error parsing YAML config {config_name}: {e}")

    def get_neo4j_config(self) -> Dict[str, Any]:
        """Get Neo4j database configuration."""
        creds = self.load_config('credentials')
        return creds.get('neo4j', {})

    def get_data_config(self) -> Dict[str, Any]:
        """Get data processing configuration."""
        return self.load_config('data_config')

    def get_feature_config(self) -> Dict[str, Any]:
        """Get feature engineering configuration."""
        return self.load_config('feature_config')


# Global config manager instance
config_manager = ConfigManager()


def get_neo4j_connection_params() -> tuple:
    """Get Neo4j connection parameters."""
    config = config_manager.get_neo4j_config()
    return config['uri'], (config['user'], config['password'])
