"""
Centralized Configuration for FMCG Sales Forecasting Pipeline
===========================================================

This module provides centralized configuration management using Pydantic
for type safety and validation. All pipeline components should use these
configurations to ensure consistency across the project.
"""

import platform
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import psutil
import yaml
from pydantic import BaseModel, Field, ValidationInfo, field_validator

# Optional imports
try:
    import cpuinfo

    HAS_CPUINFO = True
except ImportError:
    HAS_CPUINFO = False


class Environment(str, Enum):
    """Environment enumeration."""

    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"


class DatabaseType(str, Enum):
    """Supported database types."""

    NEO4J = "neo4j"
    SQLITE = "sqlite"


class ModelType(str, Enum):
    """Supported ML model types."""

    RANDOM_FOREST = "random_forest"
    XGBOOST = "xgboost"
    LIGHTGBM = "lightgbm"
    LINEAR_REGRESSION = "linear_regression"


class DataPaths(BaseModel):
    """Configuration for data file paths."""

    # Raw data paths
    raw_data_dir: Path = Field(
        default=Path("data/0_raw"), description="Raw data directory"
    )
    raw_parquet_file: str = Field(
        default="data/0_raw/data/fmcg_sales_3years_1M_rows.parquet",
        description="Main raw data file",
    )
    csv_transactions: str = Field(
        default="transactions.csv", description="CSV transactions file"
    )

    # Processed data paths
    processed_dir: Path = Field(
        default=Path("data/1_parquet"), description="Processed data directory"
    )
    transactions_file: str = Field(
        default="transactions.parquet", description="Processed transactions file"
    )

    # Cleaned data paths
    cleaned_dir: Path = Field(
        default=Path("data/2_cleaned"), description="Cleaned data directory"
    )
    cleaned_file: str = Field(
        default="fmcg_sales_3years_1M_cleaned.parquet", description="Cleaned data file"
    )

    # Feature data paths
    features_dir: Path = Field(
        default=Path("data/3_features"), description="Features data directory"
    )
    master_table: str = Field(
        default="final_selected_features.parquet",
        description="Final selected features table after feature selection",
    )
    production_table: str = Field(
        default="final_selected_features.parquet",
        description="Production ready final features table",
    )
    sample_file: str = Field(
        default="master_table_sample.csv", description="Sample data for inspection"
    )

    # Model paths
    models_dir: Path = Field(default=Path("models"), description="Models directory")

    # Config paths
    config_dir: Path = Field(
        default=Path("configs"), description="Configuration directory"
    )


class DatabaseConfig(BaseModel):
    """Database connection configurations."""

    # Neo4j configuration
    neo4j_uri: str = Field(
        default="bolt://localhost:7687", description="Neo4j connection URI"
    )
    neo4j_host: str = Field(default="localhost", description="Neo4j host")
    neo4j_port: int = Field(default=7687, description="Neo4j port")
    neo4j_user: str = Field(default="neo4j", description="Neo4j username")
    neo4j_password: str = Field(default="password123", description="Neo4j password")
    neo4j_database: str = Field(default="neo4j", description="Neo4j database name")

    # PostgreSQL configuration (optional)
    postgres_host: str = Field(default="localhost", description="PostgreSQL host")
    postgres_port: int = Field(default=5432, description="PostgreSQL port")
    postgres_user: str = Field(default="postgres", description="PostgreSQL username")
    postgres_password: str = Field(default="", description="PostgreSQL password")
    postgres_database: str = Field(
        default="fmcg_sales", description="PostgreSQL database name"
    )

    # SQLite configuration (for development)
    sqlite_path: str = Field(
        default="data/fmcg_sales.db", description="SQLite database path"
    )

    @property
    def neo4j_auth(self) -> tuple:
        """Get Neo4j authentication tuple."""
        return (self.neo4j_user, self.neo4j_password)


class PipelineConfig(BaseModel):
    """Pipeline execution configuration."""

    # General settings
    environment: Environment = Field(
        default=Environment.DEVELOPMENT, description="Execution environment"
    )
    enable_caching: bool = Field(default=True, description="Enable pipeline caching")
    force_reprocess: bool = Field(
        default=False, description="Force reprocessing of all steps"
    )
    verbose_logging: bool = Field(default=True, description="Enable verbose logging")

    # Performance settings
    max_memory_gb: float = Field(default=20.0, description="Maximum memory usage in GB")
    n_jobs: int = Field(
        default=-1, description="Number of parallel jobs (-1 for all cores)"
    )
    chunk_size: int = Field(
        default=100000, description="Chunk size for large data processing"
    )

    # Quality thresholds
    min_data_quality_score: float = Field(
        default=90.0, description="Minimum data quality score"
    )
    max_missing_percentage: float = Field(
        default=5.0, description="Maximum allowed missing data percentage"
    )
    min_feature_variance: float = Field(
        default=0.01, description="Minimum feature variance threshold"
    )

    # Validation settings
    enable_comprehensive_validation: bool = Field(
        default=True, description="Enable comprehensive validation"
    )
    validation_timeout_seconds: int = Field(
        default=300, description="Validation timeout in seconds"
    )

    # ETL and database settings
    enable_etl: bool = Field(default=False, description="Enable ETL processing step")
    enable_neo4j_loading: bool = Field(
        default=False, description="Enable Neo4j data loading"
    )
    etl_chunk_size: int = Field(
        default=10000, description="Chunk size for ETL processing"
    )
    neo4j_batch_size: int = Field(
        default=5000, description="Batch size for Neo4j loading"
    )


class FeatureEngineeringConfig(BaseModel):
    """Feature engineering configuration."""

    # Temporal features
    temporal_lags: List[int] = Field(
        default=[1, 3, 7, 14, 30, 90, 180],
        description="Lag periods for temporal features",
    )
    rolling_windows: List[int] = Field(
        default=[7, 14, 30], description="Rolling window sizes"
    )
    rolling_stats: List[str] = Field(
        default=["mean", "std", "min", "max", "median"],
        description="Rolling statistics",
    )

    # Aggregated features
    enable_store_aggregation: bool = Field(
        default=True, description="Enable store-level aggregations"
    )
    enable_category_aggregation: bool = Field(
        default=True, description="Enable category-level aggregations"
    )
    enable_sku_aggregation: bool = Field(
        default=True, description="Enable SKU-level aggregations"
    )

    # Exogenous features
    include_weather_data: bool = Field(
        default=True, description="Include weather features"
    )
    include_holiday_data: bool = Field(
        default=True, description="Include holiday features"
    )
    include_seasonal_features: bool = Field(
        default=True, description="Include seasonal features"
    )

    # Promotional features
    promo_history_days: int = Field(
        default=90, description="Days of promotional history"
    )
    price_elasticity_bins: int = Field(
        default=5, description="Number of price elasticity bins"
    )

    # Feature selection
    correlation_threshold: float = Field(
        default=0.05, description="Minimum correlation for feature selection"
    )
    variance_threshold: float = Field(
        default=0.01, description="Minimum variance for feature selection"
    )
    max_features: int = Field(
        default=100, description="Maximum number of features to select"
    )

    # Quality control
    min_feature_validity: float = Field(
        default=0.6, description="Minimum feature validity percentage"
    )
    remove_constant_features: bool = Field(
        default=True, description="Remove constant features"
    )
    remove_highly_correlated: bool = Field(
        default=True, description="Remove highly correlated features"
    )


class ModelConfig(BaseModel):
    """Machine learning model configuration."""

    # Model selection - Optimized for high performance
    model_type: ModelType = Field(
        default=ModelType.XGBOOST,
        description="Primary model type - XGBoost for best performance",
    )
    ensemble_models: List[ModelType] = Field(
        default=[ModelType.XGBOOST, ModelType.LIGHTGBM, ModelType.RANDOM_FOREST],
        description="Models for ensemble - XGBoost first",
    )

    # Random Forest parameters
    rf_n_estimators: int = Field(
        default=200, description="Random Forest number of trees"
    )
    rf_max_depth: int = Field(default=15, description="Random Forest maximum depth")
    rf_min_samples_split: int = Field(
        default=50, description="Random Forest min samples split"
    )
    rf_min_samples_leaf: int = Field(
        default=20, description="Random Forest min samples leaf"
    )

    # XGBoost parameters - Optimized for 20GB RAM + 12 cores
    xgb_n_estimators: int = Field(
        default=1000, description="XGBoost number of trees - high capacity"
    )
    xgb_max_depth: int = Field(
        default=10, description="XGBoost maximum depth - deeper trees"
    )
    xgb_learning_rate: float = Field(
        default=0.05, description="XGBoost learning rate - conservative"
    )
    xgb_subsample: float = Field(
        default=0.8, description="XGBoost subsample ratio - regularization"
    )
    xgb_colsample_bytree: float = Field(
        default=0.8, description="XGBoost feature sampling ratio"
    )
    xgb_min_child_weight: int = Field(
        default=1, description="XGBoost minimum leaf weight"
    )
    xgb_gamma: float = Field(default=0.1, description="XGBoost minimum loss reduction")
    xgb_reg_alpha: float = Field(default=0.1, description="XGBoost L1 regularization")
    xgb_reg_lambda: float = Field(default=1.0, description="XGBoost L2 regularization")
    xgb_tree_method: str = Field(
        default="hist", description="XGBoost tree construction method"
    )
    xgb_max_bin: int = Field(default=256, description="XGBoost maximum binning")
    xgb_grow_policy: str = Field(
        default="depthwise", description="XGBoost tree growth policy"
    )
    xgb_n_jobs: int = Field(default=6, description="XGBoost parallel jobs - max cores")
    xgb_early_stopping_rounds: int = Field(
        default=50, description="XGBoost early stopping"
    )

    # LightGBM parameters - Optimized for 20GB RAM + 12 cores
    lgb_n_estimators: int = Field(
        default=800, description="LightGBM number of trees - high capacity"
    )
    lgb_max_depth: int = Field(
        default=12, description="LightGBM maximum depth - optimized"
    )
    lgb_learning_rate: float = Field(
        default=0.05, description="LightGBM learning rate - conservative"
    )
    lgb_num_leaves: int = Field(
        default=255, description="LightGBM number of leaves - more capacity"
    )
    lgb_subsample: float = Field(default=0.8, description="LightGBM subsample ratio")
    lgb_colsample_bytree: float = Field(
        default=0.8, description="LightGBM feature sampling"
    )
    lgb_min_child_samples: int = Field(
        default=20, description="LightGBM minimum samples per leaf"
    )
    lgb_reg_alpha: float = Field(default=0.1, description="LightGBM L1 regularization")
    lgb_reg_lambda: float = Field(default=1.0, description="LightGBM L2 regularization")
    lgb_n_jobs: int = Field(default=6, description="LightGBM parallel jobs - max cores")
    lgb_device: str = Field(
        default="cpu", description="LightGBM device - CPU optimized"
    )
    lgb_max_bin: int = Field(default=255, description="LightGBM maximum binning")
    lgb_early_stopping_round: int = Field(
        default=50, description="LightGBM early stopping"
    )

    # CatBoost parameters
    cb_iterations: int = Field(default=200, description="CatBoost number of iterations")
    cb_depth: int = Field(default=6, description="CatBoost tree depth")
    cb_learning_rate: float = Field(default=0.1, description="CatBoost learning rate")

    # Training parameters
    test_size: float = Field(default=0.2, description="Train-test split ratio")
    random_state: int = Field(
        default=42, description="Random state for reproducibility"
    )
    cv_folds: int = Field(default=5, description="Cross-validation folds")

    # Evaluation metrics
    primary_metric: str = Field(default="mape", description="Primary evaluation metric")
    secondary_metrics: List[str] = Field(
        default=["mae", "rmse", "r2"], description="Secondary evaluation metrics"
    )

    # Prediction constraints
    min_prediction: float = Field(default=0.0, description="Minimum allowed prediction")
    max_prediction: float = Field(
        default=500.0, description="Maximum allowed prediction"
    )


class ValidationConfig(BaseModel):
    """Data validation configuration."""

    # Test categories
    enable_smoke_tests: bool = Field(default=True, description="Enable smoke tests")
    enable_unit_tests: bool = Field(default=True, description="Enable unit tests")
    enable_integration_tests: bool = Field(
        default=True, description="Enable integration tests"
    )
    enable_regression_tests: bool = Field(
        default=True, description="Enable regression tests"
    )

    # Performance levels
    excellent_threshold: float = Field(
        default=90.0, description="Excellent performance threshold"
    )
    good_threshold: float = Field(
        default=80.0, description="Good performance threshold"
    )
    minimum_threshold: float = Field(
        default=70.0, description="Minimum performance threshold"
    )

    # Data quality checks
    check_missing_values: bool = Field(
        default=True, description="Check for missing values"
    )
    check_duplicates: bool = Field(default=True, description="Check for duplicate rows")
    check_data_types: bool = Field(default=True, description="Check data types")
    check_outliers: bool = Field(default=True, description="Check for outliers")

    # Business logic checks
    check_business_constraints: bool = Field(
        default=True, description="Check business constraints"
    )
    check_temporal_ordering: bool = Field(
        default=True, description="Check temporal ordering"
    )
    check_target_distribution: bool = Field(
        default=True, description="Check target distribution"
    )

    # Feature validation
    check_feature_importance: bool = Field(
        default=True, description="Check feature importance"
    )
    check_feature_correlation: bool = Field(
        default=True, description="Check feature correlations"
    )
    check_multicollinearity: bool = Field(
        default=True, description="Check multicollinearity"
    )


@dataclass
class SystemResources:
    """System resource information."""

    cpu_count: int
    cpu_count_logical: int
    memory_total_gb: float
    memory_available_gb: float
    disk_total_gb: float
    disk_free_gb: float
    platform: str
    cpu_brand: str = ""
    gpu_available: bool = False
    gpu_memory_gb: float = 0.0

    @property
    def memory_usage_percent(self) -> float:
        """Current memory usage percentage."""
        if self.memory_total_gb > 0:
            used = self.memory_total_gb - self.memory_available_gb
            return (used / self.memory_total_gb) * 100
        return 0.0

    @property
    def disk_usage_percent(self) -> float:
        """Current disk usage percentage."""
        if self.disk_total_gb > 0:
            used = self.disk_total_gb - self.disk_free_gb
            return (used / self.disk_total_gb) * 100
        return 0.0


@dataclass
class AdaptiveConfig:
    """Adaptive configuration based on system resources."""

    recommended_n_jobs: int
    recommended_chunk_size: int
    recommended_memory_limit_gb: float
    performance_tier: str  # 'low', 'medium', 'high', 'enterprise'
    can_use_parallel: bool
    max_concurrent_jobs: int
    recommended_cache_size_mb: int

    def __post_init__(self):
        """Validate configuration."""
        if self.recommended_n_jobs < 1:
            self.recommended_n_jobs = 1
        if self.recommended_memory_limit_gb < 1.0:
            self.recommended_memory_limit_gb = 1.0


class FMCGConfig(BaseModel):
    """Main configuration class combining all configs."""

    # Core configurations
    data_paths: DataPaths = Field(
        default_factory=DataPaths, description="Data file paths"
    )
    database: DatabaseConfig = Field(
        default_factory=DatabaseConfig, description="Database configurations"
    )
    pipeline: PipelineConfig = Field(
        default_factory=PipelineConfig, description="Pipeline settings"
    )
    features: FeatureEngineeringConfig = Field(
        default_factory=FeatureEngineeringConfig,
        description="Feature engineering settings",
    )
    model: ModelConfig = Field(
        default_factory=ModelConfig, description="Model training settings"
    )
    validation: ValidationConfig = Field(
        default_factory=ValidationConfig, description="Validation settings"
    )

    # Runtime configuration
    system_resources: Optional[SystemResources] = Field(
        default=None, description="Detected system resources"
    )
    adaptive_config: Optional[AdaptiveConfig] = Field(
        default=None, description="Adaptive configuration"
    )

    # Metadata
    version: str = Field(default="1.0.0", description="Configuration version")
    last_updated: str = Field(
        default_factory=lambda: __import__("datetime").datetime.now().isoformat(),
        description="Last update timestamp",
    )
    description: str = Field(
        default="FMCG Sales Forecasting Pipeline Configuration",
        description="Configuration description",
    )

    @field_validator("pipeline")
    @classmethod
    def validate_pipeline_config(cls, v, info: ValidationInfo):
        """Validate pipeline configuration consistency."""
        if v.force_reprocess and v.enable_caching:
            print(
                "Warning: force_reprocess is True but caching is enabled. Caching will be bypassed."
            )
        return v

    @field_validator("model")
    @classmethod
    def validate_model_config(cls, v, info: ValidationInfo):
        """Validate model configuration."""
        if v.test_size <= 0 or v.test_size >= 1:
            raise ValueError("test_size must be between 0 and 1")
        return v

    def detect_system_resources(self) -> SystemResources:
        """Detect and return system resource information."""
        # CPU information
        cpu_count = psutil.cpu_count(logical=False) or 1
        cpu_count_logical = psutil.cpu_count(logical=True) or cpu_count

        # Memory information
        memory = psutil.virtual_memory()
        memory_total_gb = memory.total / (1024**3)
        memory_available_gb = memory.available / (1024**3)

        # Fallback for systems where psutil reports 0 memory (Windows issue)
        if memory_total_gb <= 0:
            try:
                # Try to get memory from os.sysconf
                import os

                memory_total_gb = (
                    os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / (1024**3)
                )
                memory_available_gb = memory_total_gb * 0.8  # Estimate available
            except Exception:
                # Last resort: assume 8GB for modern systems
                memory_total_gb = 8.0
                memory_available_gb = 6.0

        # Disk information (use current working directory disk)
        try:
            disk = psutil.disk_usage(Path.cwd())
            disk_total_gb = disk.total / (1024**3)
            disk_free_gb = disk.free / (1024**3)
        except Exception:
            disk_total_gb = 100.0  # fallback
            disk_free_gb = 50.0

        # Platform info
        platform_info = platform.platform()

        # CPU brand
        cpu_brand = ""
        if HAS_CPUINFO:
            try:
                cpu_brand = cpuinfo.get_cpu_info()["brand_raw"]
            except Exception:
                pass

        # GPU detection (basic)
        gpu_available = False
        gpu_memory_gb = 0.0
        try:
            # Check for NVIDIA GPU
            import subprocess

            result = subprocess.run(
                [
                    "nvidia-smi",
                    "--query-gpu=memory.total",
                    "--format=csv,noheader,nounits",
                ],
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.returncode == 0:
                gpu_available = True
                # Parse memory (simplified)
                gpu_memory_gb = (
                    8.0  # Default assumption, could be parsed from nvidia-smi output
                )
        except Exception:
            pass

        self.system_resources = SystemResources(
            cpu_count=cpu_count,
            cpu_count_logical=cpu_count_logical,
            memory_total_gb=memory_total_gb,
            memory_available_gb=memory_available_gb,
            disk_total_gb=disk_total_gb,
            disk_free_gb=disk_free_gb,
            platform=platform_info,
            cpu_brand=cpu_brand,
            gpu_available=gpu_available,
            gpu_memory_gb=gpu_memory_gb,
        )

        return self.system_resources

    def generate_adaptive_config(self) -> AdaptiveConfig:
        """Generate adaptive configuration based on detected system resources."""
        if not self.system_resources:
            self.detect_system_resources()

        resources = self.system_resources

        # Determine performance tier
        if resources.memory_total_gb >= 32 and resources.cpu_count >= 8:
            tier = "enterprise"
            n_jobs = min(resources.cpu_count_logical, 16)
            chunk_size = 500000
            memory_limit = min(resources.memory_total_gb * 0.7, 16.0)
            max_concurrent = 4
        elif resources.memory_total_gb >= 16 and resources.cpu_count >= 4:
            tier = "high"
            n_jobs = min(resources.cpu_count_logical, 12)
            chunk_size = 200000
            memory_limit = min(resources.memory_total_gb * 0.6, 12.0)
            max_concurrent = 3
        elif resources.memory_total_gb >= 8 and resources.cpu_count >= 2:
            tier = "medium"
            n_jobs = min(resources.cpu_count_logical, 8)
            chunk_size = 100000
            memory_limit = min(resources.memory_total_gb * 0.5, 8.0)
            max_concurrent = 2
        else:
            tier = "low"
            n_jobs = max(resources.cpu_count_logical // 2, 1)
            chunk_size = 50000
            memory_limit = min(resources.memory_total_gb * 0.4, 4.0)
            max_concurrent = 1

        # Adjust for memory usage
        if resources.memory_usage_percent > 80:
            n_jobs = max(n_jobs // 2, 1)
            memory_limit *= 0.7
            max_concurrent = max(max_concurrent - 1, 1)

        # Calculate cache size
        cache_size_mb = min(
            int(resources.memory_total_gb * 1024 * 0.1), 2048
        )  # 10% of RAM, max 2GB

        self.adaptive_config = AdaptiveConfig(
            recommended_n_jobs=n_jobs,
            recommended_chunk_size=chunk_size,
            recommended_memory_limit_gb=memory_limit,
            performance_tier=tier,
            can_use_parallel=n_jobs > 1,
            max_concurrent_jobs=max_concurrent,
            recommended_cache_size_mb=cache_size_mb,
        )

        return self.adaptive_config

    def apply_adaptive_config(self, auto_adjust: bool = True) -> None:
        """Apply adaptive configuration to pipeline settings."""
        if not self.adaptive_config:
            self.generate_adaptive_config()

        if not auto_adjust:
            return

        adaptive = self.adaptive_config

        # Apply to pipeline config
        self.pipeline.n_jobs = adaptive.recommended_n_jobs
        self.pipeline.chunk_size = adaptive.recommended_chunk_size
        self.pipeline.max_memory_gb = adaptive.recommended_memory_limit_gb

        # Adjust model config based on tier
        if adaptive.performance_tier == "enterprise":
            self.model.rf_n_estimators = 300
            self.model.xgb_n_estimators = 300
            self.model.cv_folds = 10
        elif adaptive.performance_tier == "high":
            self.model.rf_n_estimators = 250
            self.model.xgb_n_estimators = 250
            self.model.cv_folds = 8
        elif adaptive.performance_tier == "medium":
            self.model.rf_n_estimators = 200
            self.model.xgb_n_estimators = 200
            self.model.cv_folds = 5
        else:  # low
            self.model.rf_n_estimators = 100
            self.model.xgb_n_estimators = 100
            self.model.cv_folds = 3

        print(f"Applied {adaptive.performance_tier} tier configuration")
        print(f"   CPU jobs: {adaptive.recommended_n_jobs}")
        print(f"   Memory limit: {adaptive.recommended_memory_limit_gb:.1f} GB")
        print(f"   Chunk size: {adaptive.recommended_chunk_size:,}")

    def optimize_for_environment(
        self, target_environment: Optional[Environment] = None
    ) -> None:
        """Optimize configuration for specific environment."""
        if target_environment:
            self.pipeline.environment = target_environment

        env = self.pipeline.environment

        if env == Environment.PRODUCTION:
            # Production optimizations
            self.pipeline.enable_caching = True
            self.pipeline.verbose_logging = False
            self.model.cv_folds = max(self.model.cv_folds, 5)
            self.pipeline.enable_comprehensive_validation = True
            print("Optimized for PRODUCTION environment")

        elif env == Environment.STAGING:
            # Staging balance
            self.pipeline.enable_caching = True
            self.pipeline.verbose_logging = True
            self.pipeline.enable_comprehensive_validation = True
            print("Optimized for STAGING environment")

        else:  # Development
            # Development flexibility
            self.pipeline.enable_caching = True
            self.pipeline.verbose_logging = True
            self.pipeline.enable_comprehensive_validation = False  # Faster iteration
            self.pipeline.enable_etl = True  # Enable ETL for development testing
            self.pipeline.enable_neo4j_loading = (
                False  # Disable Neo4j (requires running instance)
            )
            print("Optimized for DEVELOPMENT environment")

    def runtime_override(self, **overrides) -> None:
        """Apply runtime configuration overrides."""
        for key, value in overrides.items():
            if hasattr(self, key):
                setattr(self, key, value)
            elif hasattr(self.pipeline, key):
                setattr(self.pipeline, key, value)
            elif hasattr(self.model, key):
                setattr(self.model, key, value)
            elif hasattr(self.features, key):
                setattr(self.features, key, value)
            elif hasattr(self.validation, key):
                setattr(self.validation, key, value)
            else:
                print(f"Warning: Unknown configuration key: {key}")

    def get_performance_profile(self) -> Dict[str, Any]:
        """Get current performance profile."""
        if not self.system_resources:
            self.detect_system_resources()
        if not self.adaptive_config:
            self.generate_adaptive_config()

        return {
            "system": {
                "cpu_cores": self.system_resources.cpu_count,
                "logical_cores": self.system_resources.cpu_count_logical,
                "memory_gb": self.system_resources.memory_total_gb,
                "memory_available_gb": self.system_resources.memory_available_gb,
                "platform": self.system_resources.platform,
                "cpu_brand": self.system_resources.cpu_brand,
                "gpu_available": self.system_resources.gpu_available,
            },
            "adaptive": {
                "performance_tier": self.adaptive_config.performance_tier,
                "recommended_n_jobs": self.adaptive_config.recommended_n_jobs,
                "recommended_memory_limit_gb": self.adaptive_config.recommended_memory_limit_gb,
                "recommended_chunk_size": self.adaptive_config.recommended_chunk_size,
                "can_use_parallel": self.adaptive_config.can_use_parallel,
                "max_concurrent_jobs": self.adaptive_config.max_concurrent_jobs,
            },
            "full_config": self.model_dump(),
            "current": {
                "n_jobs": self.pipeline.n_jobs,
                "chunk_size": self.pipeline.chunk_size,
                "memory_limit_gb": self.pipeline.max_memory_gb,
                "cv_folds": self.model.cv_folds,
                "environment": self.pipeline.environment,
            },
        }

    def to_dict(self) -> Dict[str, Any]:
        """Convert config to dictionary."""
        return self.model_dump()

    def save_to_yaml(self, file_path: Union[str, Path]) -> None:
        """Save configuration to YAML file."""
        file_path = Path(file_path)
        file_path.parent.mkdir(exist_ok=True, parents=True)

        # Convert config to dict and handle Path objects
        config_dict = self.to_dict()

        # Convert Path objects and enums to strings
        def convert_values(obj):
            if isinstance(obj, dict):
                return {k: convert_values(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [convert_values(item) for item in obj]
            elif isinstance(obj, Path):
                return str(obj)
            elif hasattr(obj, "value"):  # Enum
                return obj.value
            else:
                return obj

        config_dict = convert_values(config_dict)

        with open(file_path, "w", encoding="utf-8") as f:
            yaml.dump(config_dict, f, default_flow_style=False, sort_keys=False)

        print(f"Configuration saved to: {file_path}")

    @classmethod
    def load_from_yaml(cls, file_path: Union[str, Path]) -> "FMCGConfig":
        """Load configuration from YAML file."""
        file_path = Path(file_path)

        if not file_path.exists():
            raise FileNotFoundError(f"Configuration file not found: {file_path}")

        with open(file_path, "r", encoding="utf-8") as f:
            config_dict = yaml.safe_load(f)

        return cls(**config_dict)


# Global configuration instance
_config_instance: Optional[FMCGConfig] = None


def get_config() -> FMCGConfig:
    """Get global configuration instance (singleton pattern)."""
    global _config_instance

    if _config_instance is None:
        _config_instance = FMCGConfig()

    return _config_instance


def load_config_from_file(file_path: Union[str, Path]) -> FMCGConfig:
    """Load configuration from file and set as global instance."""
    global _config_instance

    _config_instance = FMCGConfig.load_from_yaml(file_path)
    return _config_instance


def save_current_config(file_path: Union[str, Path]) -> None:
    """Save current global configuration to file."""
    config = get_config()
    config.save_to_yaml(file_path)


def get_neo4j_connection_params() -> tuple:
    """Get Neo4j connection parameters from config."""
    config = get_config()
    return config.database.neo4j_uri, config.database.neo4j_auth


# Utility functions for backward compatibility
def get_data_paths() -> DataPaths:
    """Get data paths configuration."""
    return get_config().data_paths


def get_pipeline_config() -> PipelineConfig:
    """Get pipeline configuration."""
    return get_config().pipeline


def get_model_config() -> ModelConfig:
    """Get model configuration."""
    return get_config().model


def get_feature_config() -> FeatureEngineeringConfig:
    """Get feature engineering configuration."""
    return get_config().features


def get_validation_config() -> ValidationConfig:
    """Get validation configuration."""
    return get_config().validation


# Advanced utility functions
def auto_configure_system() -> FMCGConfig:
    """Auto-configure system based on detected resources."""
    config = get_config()
    config.detect_system_resources()
    config.generate_adaptive_config()
    config.apply_adaptive_config()
    return config


def optimize_for_performance_tier(tier: str) -> FMCGConfig:
    """Optimize configuration for specific performance tier."""
    config = get_config()

    tier_configs = {
        "enterprise": {
            "n_jobs": 16,
            "memory_limit_gb": 16.0,
            "chunk_size": 500000,
            "rf_n_estimators": 300,
            "cv_folds": 10,
        },
        "high": {
            "n_jobs": 8,
            "memory_limit_gb": 12.0,
            "chunk_size": 200000,
            "rf_n_estimators": 250,
            "cv_folds": 8,
        },
        "medium": {
            "n_jobs": 4,
            "memory_limit_gb": 8.0,
            "chunk_size": 100000,
            "rf_n_estimators": 200,
            "cv_folds": 5,
        },
        "low": {
            "n_jobs": 2,
            "memory_limit_gb": 4.0,
            "chunk_size": 50000,
            "rf_n_estimators": 100,
            "cv_folds": 3,
        },
    }

    if tier in tier_configs:
        settings = tier_configs[tier]
        config.pipeline.n_jobs = settings["n_jobs"]
        config.pipeline.max_memory_gb = settings["memory_limit_gb"]
        config.pipeline.chunk_size = settings["chunk_size"]
        config.model.rf_n_estimators = settings["rf_n_estimators"]
        config.model.cv_folds = settings["cv_folds"]
        print(f"Optimized for {tier.upper()} performance tier")
    else:
        print(f"Warning: Unknown tier: {tier}. Use: enterprise, high, medium, low")

    return config


def set_runtime_limits(
    cpu_cores: Optional[int] = None,
    memory_gb: Optional[float] = None,
    max_time_minutes: Optional[int] = None,
) -> FMCGConfig:
    """Set runtime resource limits."""
    config = get_config()

    if cpu_cores is not None:
        config.pipeline.n_jobs = min(
            cpu_cores,
            config.system_resources.cpu_count_logical
            if config.system_resources
            else cpu_cores,
        )
        print(f"Set CPU cores limit: {config.pipeline.n_jobs}")

    if memory_gb is not None:
        config.pipeline.max_memory_gb = memory_gb
        print(f"Set memory limit: {memory_gb:.1f} GB")

    if max_time_minutes is not None:
        config.pipeline.validation_timeout_seconds = max_time_minutes * 60
        print(f"Set timeout: {max_time_minutes} minutes")

    return config


def create_production_config(
    output_path: Union[str, Path] = "configs/production_config.yaml",
    auto_detect: bool = True,
) -> FMCGConfig:
    """Create optimized production configuration."""
    config = FMCGConfig()

    # Set production environment
    config.pipeline.environment = Environment.PRODUCTION

    if auto_detect:
        # Auto-detect and apply optimal settings
        config.detect_system_resources()
        config.generate_adaptive_config()
        config.apply_adaptive_config(auto_adjust=True)

    # Apply user-specified production settings
    config.pipeline.n_jobs = 16
    config.pipeline.max_memory_gb = 32.0
    config.pipeline.chunk_size = 1000000
    config.pipeline.enable_caching = True
    config.pipeline.verbose_logging = False

    # Model settings for production
    config.model.rf_n_estimators = 300
    config.model.xgb_n_estimators = 300
    config.model.cv_folds = 10
    config.model.primary_metric = "mape"

    # Feature settings for production
    config.features.correlation_threshold = 0.05
    config.features.variance_threshold = 0.01
    config.features.max_features = 150

    # Production-specific settings
    config.pipeline.enable_comprehensive_validation = True
    config.model.test_size = 0.15  # More training data in production

    # Save to file
    config.save_to_yaml(output_path)

    print(f"Production configuration saved to: {output_path}")
    print(f"   CPU Jobs: {config.pipeline.n_jobs}")
    print(f"   Memory Limit: {config.pipeline.max_memory_gb} GB")
    print(f"   Chunk Size: {config.pipeline.chunk_size:,}")
    print(f"   RF Estimators: {config.model.rf_n_estimators}")
    print(f"   CV Folds: {config.model.cv_folds}")
    return config


def create_development_config(
    output_path: Union[str, Path] = "configs/development_config.yaml",
) -> FMCGConfig:
    """Create development-optimized configuration."""
    config = FMCGConfig()

    # Development settings
    config.pipeline.environment = Environment.DEVELOPMENT
    config.pipeline.enable_caching = True
    config.pipeline.verbose_logging = True
    config.pipeline.enable_comprehensive_validation = False  # Faster iteration
    config.pipeline.n_jobs = 2  # Conservative for development
    config.pipeline.chunk_size = 50000  # Smaller chunks for testing

    # Save to file
    config.save_to_yaml(output_path)

    print(f"Development configuration saved to: {output_path}")
    return config


def load_production_config() -> FMCGConfig:
    """Load production configuration from file."""
    config_path = Path("configs/production_config.yaml")
    if config_path.exists():
        config = FMCGConfig.load_from_yaml(config_path)
        print("Loaded production configuration from configs/production_config.yaml")
        return config
    else:
        print("Production config not found, creating new one...")
        return create_production_config()


def load_development_config() -> FMCGConfig:
    """Load development configuration from file."""
    config_path = Path("configs/development_config.yaml")
    if config_path.exists():
        config = FMCGConfig.load_from_yaml(config_path)
        print("Loaded development configuration from configs/development_config.yaml")
        return config
    else:
        print("Development config not found, creating new one...")
        return create_development_config()


def apply_config_to_global(config: FMCGConfig) -> None:
    """Apply configuration to global instance."""
    global _config_instance
    _config_instance = config


def benchmark_system() -> Dict[str, Any]:
    """Run system benchmark and return results."""
    config = get_config()
    config.detect_system_resources()

    # Simple benchmark
    import time

    print("Running system benchmark...")

    # CPU benchmark (simple)
    start = time.time()
    result = sum(i * i for i in range(1000000))
    cpu_time = time.time() - start

    # Memory benchmark
    import numpy as np

    start = time.time()
    arr = np.random.random((1000, 1000))
    result = np.linalg.inv(arr)
    memory_time = time.time() - start

    benchmark_results = {
        "cpu_benchmark_seconds": cpu_time,
        "memory_benchmark_seconds": memory_time,
        "system_info": config.system_resources.__dict__
        if config.system_resources
        else {},
        "performance_score": 1000 / (cpu_time + memory_time),  # Arbitrary score
    }

    print(".2f")
    print(".2f")
    print(".0f")
    return benchmark_results


# Default configuration for quick access
DEFAULT_CONFIG = FMCGConfig()

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="FMCG Configuration Manager")
    parser.add_argument(
        "--auto-configure",
        action="store_true",
        help="Auto-configure based on system resources",
    )
    parser.add_argument(
        "--create-production",
        action="store_true",
        help="Create production configuration",
    )
    parser.add_argument(
        "--create-development",
        action="store_true",
        help="Create development configuration",
    )
    parser.add_argument(
        "--load-production",
        action="store_true",
        help="Load and apply production configuration",
    )
    parser.add_argument(
        "--load-development",
        action="store_true",
        help="Load and apply development configuration",
    )
    parser.add_argument("--benchmark", action="store_true", help="Run system benchmark")
    parser.add_argument(
        "--optimize-tier",
        choices=["enterprise", "high", "medium", "low"],
        help="Optimize for performance tier",
    )
    parser.add_argument(
        "--set-limits",
        nargs=3,
        metavar=("CPU", "MEMORY_GB", "TIME_MIN"),
        help="Set runtime limits (CPU cores, memory GB, time minutes)",
    )
    parser.add_argument(
        "--show-profile", action="store_true", help="Show performance profile"
    )

    args = parser.parse_args()

    print("FMCG Sales Forecasting - Configuration Manager")
    print("=" * 60)

    config = get_config()

    if args.auto_configure:
        print(" Auto-configuring system...")
        config = auto_configure_system()

    elif args.create_production:
        create_production_config()

    elif args.create_development:
        create_development_config()

    elif args.load_production:
        config = load_production_config()
        apply_config_to_global(config)
        print("Production configuration loaded and applied globally")

    elif args.load_development:
        config = load_development_config()
        apply_config_to_global(config)
        print("Development configuration loaded and applied globally")

    elif args.benchmark:
        benchmark_system()

    elif args.optimize_tier:
        optimize_for_performance_tier(args.optimize_tier)

    elif args.set_limits:
        try:
            cpu, memory, time_min = map(float, args.set_limits)
            set_runtime_limits(int(cpu), memory, int(time_min))
        except ValueError:
            print(" Invalid limits format. Use: CPU MEMORY_GB TIME_MIN")

    elif args.show_profile:
        profile = config.get_performance_profile()
        print("\nSYSTEM RESOURCES:")
        sys_info = profile["system"]
        print(
            f"   CPU Cores: {sys_info['cpu_cores']} physical, {sys_info['logical_cores']} logical"
        )
        print(
            f"   Memory: {sys_info['memory_gb']:.1f} GB total, {sys_info['memory_available_gb']:.1f} GB available"
        )
        print(
            f"   Disk: {(sys_info.get('disk_total_gb', 0) - sys_info.get('disk_free_gb', 0)):.1f} GB used"
        )
        print(f"   Platform: {sys_info['platform'][:50]}...")
        if sys_info["cpu_brand"]:
            print(f"   CPU: {sys_info['cpu_brand'][:40]}...")

        print("\n ADAPTIVE CONFIG:")
        adapt_info = profile["adaptive"]
        print(f"   Performance Tier: {adapt_info['performance_tier'].upper()}")
        print(f"   Recommended CPU Jobs: {adapt_info['recommended_n_jobs']}")
        print(
            f"   Recommended Memory: {adapt_info['recommended_memory_limit_gb']:.1f} GB"
        )
        print(f"   Recommended Chunk Size: {adapt_info['recommended_chunk_size']:,}")

        print("\nCURRENT CONFIG:")
        curr_info = profile["current"]
        print(f"   Environment: {curr_info['environment']}")
        print(f"   CPU Jobs: {curr_info['n_jobs']}")
        print(f"   Memory Limit: {curr_info['memory_limit_gb']:.1f} GB")
        print(f"   Chunk Size: {curr_info['chunk_size']:,}")
        print(f"   CV Folds: {curr_info['cv_folds']}")

    else:
        # Default behavior - show basic info
        print(f"Environment: {config.pipeline.environment}")
        print(f"Model Type: {config.model.model_type}")
        print(f"Primary Metric: {config.model.primary_metric}")
        print(f"Data Quality Threshold: {config.pipeline.min_data_quality_score}%")

        # Show system detection
        if config.detect_system_resources():
            resources = config.system_resources
            print("\nDetected System:")
            print(
                f"   CPU: {resources.cpu_count} cores ({resources.cpu_count_logical} logical)"
            )
            print(f"   RAM: {resources.memory_total_gb:.1f} GB")
            print(f"   Platform: {resources.platform[:30]}...")

        print("\n Usage Examples:")
        print(
            "   python -m src.config --auto-configure          # Auto-configure system"
        )
        print(
            "   python -m src.config --load-production         # Load production config"
        )
        print(
            "   python -m src.config --load-development        # Load development config"
        )
        print(
            "   python -m src.config --create-production       # Create production config"
        )
        print(
            "   python -m src.config --optimize-tier high      # Optimize for high performance"
        )
        print(
            "   python -m src.config --set-limits 4 8.0 30     # Set CPU=4, RAM=8GB, Time=30min"
        )
        print(
            "   python -m src.config --show-profile             # Show detailed performance profile"
        )

    print("\nConfiguration module ready for use!")
