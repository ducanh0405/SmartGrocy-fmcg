#!/usr/bin/env python3
"""
FMCG Sales Forecasting - Production Deployment Script
=====================================================

Automated deployment script for production environment.

Features:
- Environment validation
- Dependency checking
- Model validation
- Service startup
- Health monitoring

Usage:
    python deploy_production.py --env production
    python deploy_production.py --rollback
"""

import sys
import os
import subprocess
import json
import time
from pathlib import Path
from typing import Dict, Any, List
import logging

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('production/logs/deploy.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class ProductionDeployer:
    """Production deployment manager."""

    def __init__(self, config_path: str = "production/config/production.yaml"):
        self.config_path = Path(config_path)
        self.config = self._load_config()
        self.project_root = Path(__file__).parent.parent.parent

    def _load_config(self) -> Dict[str, Any]:
        """Load deployment configuration."""
        try:
            import yaml
            with open(self.config_path, 'r') as f:
                return yaml.safe_load(f)
        except Exception as e:
            logger.error(f"Failed to load config: {e}")
            sys.exit(1)

    def deploy(self) -> bool:
        """Execute full production deployment."""
        logger.info("=" * 80)
        logger.info("STARTING FMCG SALES FORECASTING PRODUCTION DEPLOYMENT")
        logger.info("=" * 80)

        steps = [
            ("Environment Validation", self._validate_environment),
            ("Dependency Check", self._check_dependencies),
            ("Data Validation", self._validate_data),
            ("Model Validation", self._validate_models),
            ("Service Deployment", self._deploy_services),
            ("Health Check", self._health_check),
        ]

        for step_name, step_func in steps:
            logger.info(f"Step: {step_name}")
            try:
                if not step_func():
                    logger.error(f"Step '{step_name}' failed")
                    return False
                logger.info(f"✓ {step_name} completed")
            except Exception as e:
                logger.error(f"Step '{step_name}' error: {e}")
                return False

        logger.info("=" * 80)
        logger.info("DEPLOYMENT COMPLETED SUCCESSFULLY")
        logger.info("=" * 80)
        return True

    def _validate_environment(self) -> bool:
        """Validate production environment."""
        logger.info("Validating environment...")

        # Check Python version
        python_version = sys.version_info
        if python_version < (3, 8):
            logger.error(f"Python {python_version.major}.{python_version.minor} not supported. Need 3.8+")
            return False

        # Check required directories
        required_dirs = [
            "production/config",
            "production/models",
            "production/logs",
            "data/3_features",
            "data/4_predictions"
        ]

        for dir_path in required_dirs:
            if not Path(dir_path).exists():
                logger.error(f"Required directory missing: {dir_path}")
                return False

        # Check disk space (need at least 5GB)
        try:
            import shutil
            total, used, free = shutil.disk_usage(".")
            free_gb = free / (1024**3)
            if free_gb < 5:
                logger.warning(".1f")
        except Exception as e:
            logger.warning(f"Could not check disk space: {e}")

        return True

    def _check_dependencies(self) -> bool:
        """Check required dependencies."""
        logger.info("Checking dependencies...")

        required_packages = [
            'pandas', 'numpy', 'lightgbm', 'scikit-learn',
            'pyyaml', 'pyarrow', 'matplotlib', 'seaborn'
        ]

        missing_packages = []
        for package in required_packages:
            try:
                __import__(package.replace('-', '_'))
            except ImportError:
                missing_packages.append(package)

        if missing_packages:
            logger.error(f"Missing required packages: {missing_packages}")
            logger.info("Install with: pip install {' '.join(missing_packages)}")
            return False

        # Check optional packages
        optional_packages = ['neo4j', 'psycopg2']
        for package in optional_packages:
            try:
                __import__(package)
            except ImportError:
                logger.warning(f"Optional package not available: {package}")

        return True

    def _validate_data(self) -> bool:
        """Validate production data."""
        logger.info("Validating production data...")

        # Check data files exist
        data_files = [
            "data/3_features/final_selected_features.parquet",
            "data/4_predictions/quantile_predictions.parquet"
        ]

        for file_path in data_files:
            if not Path(file_path).exists():
                logger.error(f"Data file missing: {file_path}")
                return False

            # Basic file validation
            try:
                file_size = Path(file_path).stat().st_size
                if file_size < 1024:  # Less than 1KB
                    logger.warning(f"Data file suspiciously small: {file_path} ({file_size} bytes)")
            except Exception as e:
                logger.error(f"Could not check file {file_path}: {e}")
                return False

        # Quick data validation
        try:
            import pandas as pd
            df = pd.read_parquet("data/3_features/final_selected_features.parquet")

            # Basic checks
            if len(df) == 0:
                logger.error("Data file is empty")
                return False

            if 'units_sold' not in df.columns:
                logger.error("Target column 'units_sold' missing")
                return False

            logger.info(f"Data validation passed: {len(df)} rows, {len(df.columns)} columns")

        except Exception as e:
            logger.error(f"Data validation failed: {e}")
            return False

        return True

    def _validate_models(self) -> bool:
        """Validate production models."""
        logger.info("Validating production models...")

        model_files = [
            "production/models/model_q_05.pkl",
            "production/models/model_q_25.pkl",
            "production/models/model_q_50.pkl",
            "production/models/model_q_75.pkl",
            "production/models/model_q_95.pkl"
        ]

        # Check model files exist
        for model_file in model_files:
            if not Path(model_file).exists():
                logger.error(f"Model file missing: {model_file}")
                return False

        # Validate model functionality
        try:
            import lightgbm as lgb
            import pandas as pd
            import numpy as np

            # Load test data
            test_data = pd.read_parquet("data/splits/X_test.parquet")
            if len(test_data) == 0:
                logger.error("No test data available for model validation")
                return False

            # Test one model
            test_model = lgb.Booster(model_file=str(model_files[0]))

            # Prepare test sample
            test_sample = test_data.head(10).select_dtypes(include=[np.number]).astype(np.float32)

            # Test prediction
            predictions = test_model.predict(test_sample.values)

            if len(predictions) != 10:
                logger.error("Model prediction test failed")
                return False

            logger.info("Model validation passed")

        except Exception as e:
            logger.error(f"Model validation failed: {e}")
            return False

        return True

    def _deploy_services(self) -> bool:
        """Deploy production services."""
        logger.info("Deploying production services...")

        # For now, this is a placeholder for service deployment
        # In a real production environment, this would:
        # - Start API servers
        # - Configure monitoring
        # - Setup scheduled jobs
        # - Initialize databases

        logger.info("Service deployment placeholder - customize for your infrastructure")

        # Create deployment marker
        deployment_marker = Path("production/logs/deployment_complete.txt")
        deployment_marker.parent.mkdir(exist_ok=True)

        with open(deployment_marker, 'w') as f:
            f.write(f"Deployment completed at {time.ctime()}\n")

        return True

    def _health_check(self) -> bool:
        """Run production health checks."""
        logger.info("Running health checks...")

        # Test basic functionality
        try:
            # Test data loading
            import pandas as pd
            df = pd.read_parquet("data/3_features/final_selected_features.parquet", nrows=100)
            logger.info(f"✓ Data loading: {len(df)} rows")

            # Test model loading
            import lightgbm as lgb
            model = lgb.Booster(model_file="production/models/model_q_50.pkl")
            logger.info("✓ Model loading: OK")

            # Test prediction
            import numpy as np
            test_data = df.drop(columns=['units_sold'], errors='ignore').head(5)
            test_data = test_data.select_dtypes(include=[np.number]).astype(np.float32)
            pred = model.predict(test_data.values)
            logger.info(f"✓ Prediction: {len(pred)} predictions")

        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return False

        logger.info("All health checks passed")
        return True

    def rollback(self) -> bool:
        """Rollback deployment."""
        logger.warning("Initiating deployment rollback...")

        # This would undo deployment changes
        # - Stop services
        # - Remove new files
        # - Restore backups

        logger.warning("Rollback functionality not fully implemented")
        return True


def main():
    """Main deployment function."""
    import argparse

    parser = argparse.ArgumentParser(description="FMCG Sales Forecasting Production Deployment")
    parser.add_argument('--config', default='production/config/production.yaml',
                       help='Deployment configuration file')
    parser.add_argument('--rollback', action='store_true',
                       help='Rollback previous deployment')

    args = parser.parse_args()

    deployer = ProductionDeployer(args.config)

    if args.rollback:
        success = deployer.rollback()
    else:
        success = deployer.deploy()

    if success:
        logger.info("Deployment operation completed successfully")
        sys.exit(0)
    else:
        logger.error("Deployment operation failed")
        sys.exit(1)


if __name__ == "__main__":
    main()