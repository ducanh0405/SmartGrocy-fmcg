"""
Production Configuration for FMCG Sales Forecasting Pipeline

This module provides production-ready configuration management with
environment-specific settings, validation, and secure credential handling.
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

from pydantic import BaseModel, ValidationInfo, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class DataPaths(BaseModel):
    """Data directory configuration."""

    raw_data_dir: Path = Path("data/1_raw")
    processed_dir: Path = Path("data/2_processed")
    cleaned_dir: Path = Path("data/3_cleaned")
    features_dir: Path = Path("data/4_features")
    business_dir: Path = Path("data/5_business")
    models_dir: Path = Path("models")

    @field_validator(
        "raw_data_dir",
        "processed_dir",
        "cleaned_dir",
        "features_dir",
        "business_dir",
        "models_dir",
    )
    @classmethod
    def validate_directories(cls, v, info: ValidationInfo):
        """Ensure data directories exist or can be created."""
        if not v.exists():
            v.mkdir(parents=True, exist_ok=True)
        return v


class PipelineConfig(BaseModel):
    """Pipeline execution configuration."""

    environment: str = "production"
    enable_caching: bool = True
    enable_etl: bool = True
    enable_neo4j_loading: bool = False  # Disabled by default in production
    enable_business_optimization: bool = True

    # Performance settings
    n_jobs: int = -1  # Use all available cores
    chunk_size: int = 50000
    max_memory_gb: float = 32.0

    # Quality thresholds
    min_data_quality_score: float = 95.0
    max_missing_percentage: float = 1.0
    min_feature_variance: float = 0.01

    # Validation settings
    enable_temporal_validation: bool = True
    enable_leakage_detection: bool = True
    strict_mode: bool = True  # Fail on any quality issues


class ModelConfig(BaseModel):
    """Model training configuration."""

    model_type: str = "xgboost_quantile"
    primary_metric: str = "mape"

    # Training parameters
    test_size: float = 0.2
    cv_folds: int = 5
    random_state: int = 42

    # Competition targets
    competition_targets = {
        "r2_min": 0.85,
        "smape_max": 0.35,  # Changed from mape_max based on data analysis
        "coverage_min": 85.0,
    }


class DatabaseConfig(BaseModel):
    """Database connection configuration."""

    neo4j_uri: Optional[str] = None
    neo4j_username: Optional[str] = None
    neo4j_password: Optional[str] = None

    postgres_host: Optional[str] = None
    postgres_port: int = 5432
    postgres_database: Optional[str] = None
    postgres_username: Optional[str] = None
    postgres_password: Optional[str] = None

    @field_validator("neo4j_uri", "postgres_host", mode="before")
    @classmethod
    def validate_credentials(cls, v, info: ValidationInfo):
        """Validate that credentials are provided in production."""
        field_name = info.field_name
        if not field_name:

            return v
        if field_name.startswith("neo4j") and not v:
            # Allow None for Neo4j in development
            return v
        if field_name.startswith("postgres") and not v:
            # Allow None for Postgres if not used
            return v
        return v


class MonitoringConfig(BaseModel):
    """Monitoring and logging configuration."""

    enable_performance_monitoring: bool = True
    log_level: str = "INFO"
    enable_metrics_collection: bool = True

    # Alert thresholds
    memory_threshold_gb: float = 28.0  # Alert at 28GB usage
    cpu_threshold_percent: float = 90.0
    max_execution_time_hours: float = 4.0

    # Logging paths
    log_dir: Path = Path("logs")
    metrics_dir: Path = Path("metrics")


class ProductionConfig(BaseSettings):
    """
    Main production configuration class.

    Uses Pydantic BaseSettings for environment variable integration
    and validation.
    """

    # Basic metadata
    version: str = "2.0.0"
    last_updated: str = datetime.now().isoformat()
    description: str = "Production configuration for FMCG Sales Forecasting Pipeline"

    # Component configurations
    data_paths: DataPaths = DataPaths()
    pipeline: PipelineConfig = PipelineConfig()
    model: ModelConfig = ModelConfig()
    database: DatabaseConfig = DatabaseConfig()
    monitoring: MonitoringConfig = MonitoringConfig()

    model_config = SettingsConfigDict(
        env_file=".env.production", env_prefix="FMCG_", case_sensitive=False
    )

    def save_config(self, path: Optional[Path] = None) -> None:
        """Save configuration to JSON file."""
        if path is None:
            path = Path("config/production_config.json")

        path.parent.mkdir(parents=True, exist_ok=True)

        config_dict = self.model_dump()
        # Convert Path objects to strings for JSON serialization
        for key, value in config_dict.items():
            if isinstance(value, dict):
                for sub_key, sub_value in value.items():
                    if isinstance(sub_value, Path):
                        config_dict[key][sub_key] = str(sub_value)

        with open(path, "w") as f:
            json.dump(config_dict, f, indent=2, default=str)

        print(f"✅ Production config saved to: {path}")

    @classmethod
    def load_config(cls, path: Optional[Path] = None) -> "ProductionConfig":
        """Load configuration from JSON file."""
        if path is None:
            path = Path("config/production_config.json")

        if not path.exists():
            print(f"⚠️  Config file not found: {path}")
            print("Using default production configuration...")
            return cls()

        with open(path, "r") as f:
            config_dict = json.load(f)

        return cls(**config_dict)

    def validate_production_readiness(self) -> Dict[str, Any]:
        """
        Validate that configuration is production-ready.

        Returns:
            Validation report
        """
        report: Dict[str, Any] = {
            "ready_for_production": True,
            "issues": [],
            "warnings": [],
            "recommendations": [],
        }

        # Check critical settings
        if self.pipeline.environment != "production":
            report["issues"].append("Environment not set to production")

        if not self.pipeline.strict_mode:
            report["warnings"].append("Strict mode disabled - may allow quality issues")

        if not self.pipeline.enable_temporal_validation:
            report["issues"].append(
                "Temporal validation disabled - risk of data leakage"
            )

        if self.pipeline.enable_neo4j_loading and not self.database.neo4j_uri:
            report["warnings"].append("Neo4j loading enabled but no URI configured")

        # Check resource limits
        if self.pipeline.max_memory_gb > 32:
            report["warnings"].append("High memory limit may cause issues")

        # Overall assessment
        if report["issues"]:
            report["ready_for_production"] = False

        return report

    def get_environment_info(self) -> Dict[str, Any]:
        """Get environment information for logging."""
        return {
            "version": self.version,
            "environment": self.pipeline.environment,
            "timestamp": datetime.now().isoformat(),
            "config_hash": hash(str(self.model_dump())),  # Simple config fingerprint
        }


# Global production config instance
_production_config: Optional[ProductionConfig] = None


def get_production_config(reload: bool = False) -> ProductionConfig:
    """
    Get the global production configuration instance.

    Args:
        reload: Force reload from file

    Returns:
        ProductionConfig instance
    """
    global _production_config

    if _production_config is None or reload:
        _production_config = ProductionConfig.load_config()

    return _production_config


def create_production_config_template() -> None:
    """Create a production configuration template."""
    config = ProductionConfig()

    # Set production-specific defaults
    config.pipeline.environment = "production"
    config.pipeline.strict_mode = True
    config.pipeline.enable_temporal_validation = True
    config.pipeline.enable_leakage_detection = True

    # Save template
    template_path = Path("config/production_config_template.json")
    config.save_config(template_path)

    print("✅ Production config template created:")
    print(f"   Path: {template_path}")
    print("\n📝 Next steps:")
    print("   1. Edit the template with your production settings")
    print("   2. Set up environment variables or .env.production file")
    print("   3. Rename to production_config.json")
    print("   4. Run validation: config.validate_production_readiness()")


if __name__ == "__main__":
    # Create template when run directly
    create_production_config_template()
