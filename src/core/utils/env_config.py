"""
Environment-Aware Configuration Loader

Resolves environment variables in YAML config files.
Supports syntax: ${VAR_NAME} or ${VAR_NAME:-default_value}

Usage:
    from src.core.utils.env_config import load_config_with_env
    config = load_config_with_env("configs/development_config.yaml")
"""
import os
import re
import yaml
from pathlib import Path
from typing import Any, Dict, Union
from dotenv import load_dotenv

# Load .env file from project root
PROJECT_ROOT = Path(__file__).parent.parent.parent.parent
load_dotenv(PROJECT_ROOT / ".env")


def resolve_env_vars(value: Any) -> Any:
    """
    Recursively resolve environment variables in config values.

    Supports:
    - ${VAR_NAME} - required env var
    - ${VAR_NAME:-default} - env var with default value
    """
    if isinstance(value, dict):
        return {k: resolve_env_vars(v) for k, v in value.items()}
    elif isinstance(value, list):
        return [resolve_env_vars(item) for item in value]
    elif isinstance(value, str):
        # Pattern: ${VAR_NAME} or ${VAR_NAME:-default_value}
        pattern = r"\$\{([^}:]+)(?::-([^}]*))?\}"

        def replacer(match):
            var_name = match.group(1)
            default_value = match.group(2) if match.group(2) is not None else ""
            env_value = os.getenv(var_name)

            if env_value is not None:
                return env_value
            elif default_value:
                return default_value
            else:
                # Return empty string for unset variables without defaults
                return ""

        result = re.sub(pattern, replacer, value)

        # Try to convert to appropriate type
        if result.isdigit():
            return int(result)
        try:
            return float(result)
        except ValueError:
            pass
        if result.lower() in ("true", "false"):
            return result.lower() == "true"

        return result
    else:
        return value


def load_config_with_env(config_path: Union[str, Path]) -> Dict[str, Any]:
    """
    Load YAML config file and resolve all environment variables.

    Args:
        config_path: Path to YAML config file

    Returns:
        Config dictionary with resolved environment variables
    """
    config_path = Path(config_path)

    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")

    with open(config_path, "r", encoding="utf-8") as f:
        raw_config = yaml.safe_load(f)

    # Resolve environment variables
    resolved_config = resolve_env_vars(raw_config)

    return resolved_config


def get_database_config(config_path: Union[str, Path] = None) -> Dict[str, Any]:
    """
    Get database configuration with resolved credentials.

    Args:
        config_path: Path to config file (optional, defaults to development_config.yaml)

    Returns:
        Database config dictionary
    """
    if config_path is None:
        config_path = PROJECT_ROOT / "configs" / "development_config.yaml"

    config = load_config_with_env(config_path)
    return config.get("database", {})


def validate_env_vars():
    """
    Validate that all required environment variables are set.

    Returns:
        Tuple of (is_valid, missing_vars)
    """
    required_vars = [
        "NEO4J_PASSWORD",
    ]

    optional_vars = [
        "NEO4J_URI",
        "NEO4J_USER",
        "NEO4J_HOST",
        "NEO4J_PORT",
        "POSTGRES_PASSWORD",
    ]

    missing = []
    for var in required_vars:
        if not os.getenv(var):
            missing.append(var)

    warnings = []
    for var in optional_vars:
        if not os.getenv(var):
            warnings.append(var)

    return len(missing) == 0, missing, warnings


if __name__ == "__main__":
    # Test the loader
    print("Testing Environment-Aware Config Loader")
    print("=" * 50)

    # Check environment
    is_valid, missing, warnings = validate_env_vars()

    if missing:
        print(f"❌ Missing required env vars: {missing}")
    else:
        print("✅ All required env vars are set")

    if warnings:
        print(f"⚠️ Optional env vars not set: {warnings}")

    # Load config
    try:
        config = load_config_with_env(
            PROJECT_ROOT / "configs" / "development_config.yaml"
        )
        db_config = config.get("database", {})

        print("\nDatabase Configuration:")
        print(f"  Neo4j URI: {db_config.get('neo4j_uri', 'N/A')}")
        print(f"  Neo4j User: {db_config.get('neo4j_user', 'N/A')}")
        print(
            f"  Neo4j Password: {'***' if db_config.get('neo4j_password') else 'NOT SET'}"
        )
        print("\n✅ Config loader working correctly!")
    except Exception as e:
        print(f"❌ Error: {e}")
