"""
Production-Ready FMCG Sales Forecasting Pipeline
================================================

Enterprise-grade pipeline with:
- Comprehensive error handling and recovery
- Advanced monitoring and alerting
- Production logging and metrics
- Scalable parallel processing
- Configuration-driven execution
- Business KPI validation

Usage:
    from src.production_pipeline import ProductionPipeline

    pipeline = ProductionPipeline()
    results = pipeline.execute_production_run()
"""

import os
import sys
import time
import json
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import traceback

# Core imports
from .core.config import FMCGConfig, load_production_config
from .core.advanced_parallel import AdvancedParallelProcessor, ParallelConfig
from .monitoring.performance_monitor import PerformanceMonitor

# Pipeline components
from .pipeline.data_ingestion_pipeline import DataIngestionPipeline
from .pipeline.feature_engineering_pipeline import FeatureEngineeringPipeline
from .pipeline.model_training_pipeline import ModelTrainingPipeline
from .pipeline.business_analytics_pipeline import BusinessAnalyticsPipeline

# Validation and monitoring
from .modules.metrics_validator import MetricsValidator
from .monitoring.system_monitor import SystemMonitor


@dataclass
class PipelineMetrics:
    """Production pipeline metrics and KPIs."""
    execution_time_seconds: float = 0.0
    cpu_utilization_avg: float = 0.0
    memory_utilization_avg: float = 0.0
    data_processed_rows: int = 0
    features_created: int = 0
    models_trained: int = 0
    business_kpis_calculated: int = 0
    errors_count: int = 0
    warnings_count: int = 0
    quality_score: float = 0.0
    prediction_accuracy_r2: float = 0.0
    prediction_coverage_pct: float = 0.0


@dataclass
class PipelineResults:
    """Comprehensive pipeline execution results."""
    success: bool = False
    metrics: PipelineMetrics = field(default_factory=PipelineMetrics)
    artifacts: Dict[str, str] = field(default_factory=dict)
    validation_results: Dict[str, Any] = field(default_factory=dict)
    error_details: List[str] = field(default_factory=list)
    execution_log: List[str] = field(default_factory=list)


class ProductionPipeline:
    """
    Production-ready FMCG sales forecasting pipeline.

    Features:
    - Comprehensive error handling and recovery
    - Advanced monitoring and alerting
    - Production logging and metrics
    - Scalable parallel processing
    - Configuration-driven execution
    - Business KPI validation
    """

    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize production pipeline.

        Args:
            config_path: Path to configuration file (optional)
        """
        self.start_time = datetime.now()
        self.config = self._load_configuration(config_path)
        self.logger = self._setup_logging()
        self.monitor = PerformanceMonitor()
        self.system_monitor = SystemMonitor()

        # Initialize pipeline components
        self.components = self._initialize_components()

        # Results tracking
        self.results = PipelineResults()
        self.execution_log = []

        self.logger.info("Production Pipeline initialized")
        self._log_system_info()

    def execute_production_run(self) -> PipelineResults:
        """
        Execute complete production pipeline run.

        Returns:
            Comprehensive execution results
        """
        try:
            self.logger.info(" Starting production pipeline execution")

            # Pre-execution validation
            if not self._validate_pre_execution():
                self.results.success = False
                return self.results

            # Execute pipeline stages
            self._execute_stage_data_ingestion()
            self._execute_stage_feature_engineering()
            self._execute_stage_model_training()
            self._execute_stage_business_analytics()

            # Post-execution validation
            self._validate_post_execution()

            # Calculate final metrics
            self._calculate_final_metrics()

            self.results.success = True
            self.logger.info(" Production pipeline completed successfully")

        except Exception as e:
            self._handle_execution_error(e)
            self.results.success = False

        finally:
            # Cleanup and finalization
            self._finalize_execution()

        return self.results

    def _load_configuration(self, config_path: Optional[str]) -> FMCGConfig:
        """Load and validate pipeline configuration."""
        try:
            if config_path:
                config = FMCGConfig.load_from_yaml(config_path)
            else:
                config = load_production_config()

            # Basic configuration validation
            if not hasattr(config, 'model') or not config.model:
                raise ValueError("Model configuration missing")
            if not hasattr(config, 'system_resources') or not config.system_resources:
                raise ValueError("System resources configuration missing")

            return config

        except Exception as e:
            raise RuntimeError(f"Configuration loading failed: {e}")

    def _setup_logging(self) -> logging.Logger:
        """Setup production-grade logging."""
        logger = logging.getLogger('ProductionPipeline')
        logger.setLevel(logging.INFO)

        # Create logs directory
        log_dir = Path('logs')
        log_dir.mkdir(exist_ok=True)

        # File handler for production logs
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        log_file = log_dir / f'production_pipeline_{timestamp}.log'

        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(logging.INFO)

        # Console handler for real-time monitoring
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)

        # Formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)

        logger.addHandler(file_handler)
        logger.addHandler(console_handler)

        return logger

    def _initialize_components(self) -> Dict[str, Any]:
        """Initialize all pipeline components."""
        components = {}

        try:
            # Data ingestion
            components['data_ingestion'] = DataIngestionPipeline(self.config)

            # Feature engineering with advanced parallel processing
            parallel_config = ParallelConfig(
                max_workers=self.config.system_resources.cpu_count,
                max_memory_gb=self.config.system_resources.memory_total_gb * 0.8,
                adaptive_batching=True,
                memory_monitoring=True
            )
            components['parallel_processor'] = AdvancedParallelProcessor(parallel_config)
            components['feature_engineering'] = FeatureEngineeringPipeline(
                self.config,
                parallel_processor=components['parallel_processor']
            )

            # Model training
            components['model_training'] = ModelTrainingPipeline(self.config)

            # Business analytics
            components['business_analytics'] = BusinessAnalyticsPipeline(self.config)

            self.logger.info(" All pipeline components initialized")

        except Exception as e:
            self.logger.error(f"Component initialization failed: {e}")
            raise

        return components

    def _validate_pre_execution(self) -> bool:
        """Validate system and data readiness before execution."""
        self.logger.info(" Pre-execution validation")

        validations = []

        # System resource validation
        system_ok = self._validate_system_resources()
        validations.append(("System Resources", system_ok))

        # Data availability validation
        data_ok = self._validate_data_availability()
        validations.append(("Data Availability", data_ok))

        # Configuration validation
        config_ok = self._validate_configuration_integrity()
        validations.append(("Configuration", config_ok))

        # Log validation results
        all_passed = True
        for check_name, passed in validations:
            status = " PASS" if passed else " FAIL"
            self.logger.info(f"  {check_name}: {status}")
            if not passed:
                all_passed = False

        if not all_passed:
            self.logger.error(" Pre-execution validation failed")
            return False

        self.logger.info(" Pre-execution validation passed")
        return True

    def _execute_stage_data_ingestion(self):
        """Execute data ingestion stage."""
        self.logger.info(" Stage 1: Data Ingestion")

        start_time = time.time()
        try:
            component = self.components['data_ingestion']
            result = component.execute()

            execution_time = time.time() - start_time
            self.results.metrics.execution_time_seconds += execution_time
            self.results.metrics.data_processed_rows = result.get('rows_processed', 0)

            self.logger.info(".2f")
        except Exception as e:
            self._handle_stage_error("Data Ingestion", e)
            raise

    def _execute_stage_feature_engineering(self):
        """Execute feature engineering stage."""
        self.logger.info(" Stage 2: Feature Engineering")

        start_time = time.time()
        try:
            component = self.components['feature_engineering']
            result = component.execute()

            execution_time = time.time() - start_time
            self.results.metrics.execution_time_seconds += execution_time
            self.results.metrics.features_created = result.get('features_created', 0)

            # Update artifacts
            if 'feature_file' in result:
                self.results.artifacts['feature_data'] = result['feature_file']

            self.logger.info(".2f")
        except Exception as e:
            self._handle_stage_error("Feature Engineering", e)
            raise

    def _execute_stage_model_training(self):
        """Execute model training stage."""
        self.logger.info(" Stage 3: Model Training")

        start_time = time.time()
        try:
            component = self.components['model_training']
            result = component.execute()

            execution_time = time.time() - start_time
            self.results.metrics.execution_time_seconds += execution_time
            self.results.metrics.models_trained = result.get('models_trained', 0)
            self.results.metrics.prediction_accuracy_r2 = result.get('r2_score', 0.0)
            self.results.metrics.prediction_coverage_pct = result.get('coverage_pct', 0.0)

            # Update artifacts
            if 'model_files' in result:
                self.results.artifacts.update(result['model_files'])

            self.logger.info(".2f")
        except Exception as e:
            self._handle_stage_error("Model Training", e)
            raise

    def _execute_stage_business_analytics(self):
        """Execute business analytics stage."""
        self.logger.info(" Stage 4: Business Analytics")

        start_time = time.time()
        try:
            component = self.components['business_analytics']
            result = component.execute()

            execution_time = time.time() - start_time
            self.results.metrics.execution_time_seconds += execution_time
            self.results.metrics.business_kpis_calculated = result.get('kpis_calculated', 0)

            # Update artifacts
            if 'analytics_files' in result:
                self.results.artifacts.update(result['analytics_files'])

            self.logger.info(".2f")
        except Exception as e:
            self._handle_stage_error("Business Analytics", e)
            raise

    def _validate_post_execution(self):
        """Validate results and quality after execution."""
        self.logger.info(" Post-execution validation")

        validator = MetricsValidator()

        # Validate model metrics
        if self.results.metrics.prediction_accuracy_r2 > 0:
            model_validation = {
                'r2_score': self.results.metrics.prediction_accuracy_r2,
                'coverage': self.results.metrics.prediction_coverage_pct / 100.0,  # Convert to fraction
                'competition_targets': {
                    'r2_min': 0.85,
                    'coverage_min': 0.85
                }
            }

            is_valid, metrics, issues = validator.validate_forecast_metrics(
                y_true=None,  # We don't have actuals in summary
                y_pred=None,
                y_lower=None,
                y_upper=None,
                metrics_summary=model_validation
            )

            self.results.validation_results['model_metrics'] = {
                'valid': is_valid,
                'metrics': metrics,
                'issues': issues
            }

            if is_valid:
                self.logger.info(" Model validation passed")
            else:
                self.logger.warning(f" Model validation issues: {issues}")

    def _calculate_final_metrics(self):
        """Calculate final pipeline metrics."""
        # System resource metrics
        system_metrics = self.system_monitor.get_metrics()
        self.results.metrics.cpu_utilization_avg = system_metrics.get('cpu_avg', 0.0)
        self.results.metrics.memory_utilization_avg = system_metrics.get('memory_avg', 0.0)

        # Quality score based on multiple factors
        quality_components = [
            min(1.0, self.results.metrics.prediction_accuracy_r2 / 0.85),  # R² target
            min(1.0, self.results.metrics.prediction_coverage_pct / 85.0),  # Coverage target
            1.0 if self.results.metrics.errors_count == 0 else 0.5,  # Error-free bonus
            min(1.0, self.results.metrics.cpu_utilization_avg / 80.0),  # CPU efficiency
        ]

        self.results.metrics.quality_score = sum(quality_components) / len(quality_components)

    def _validate_system_resources(self) -> bool:
        """Validate system has adequate resources."""
        try:
            system_info = self.system_monitor.get_system_info()

            # Check CPU cores
            cpu_cores = system_info.get('cpu_count', 0)
            if cpu_cores < 4:
                self.logger.warning(f"Low CPU cores: {cpu_cores} (recommended: 8+)")
                return False

            # Check memory
            memory_gb = system_info.get('memory_gb', 0)
            if memory_gb < 8:
                self.logger.warning(f"Low memory: {memory_gb}GB (recommended: 16GB+)")
                return False

            # Check disk space
            disk_free_gb = system_info.get('disk_free_gb', 0)
            if disk_free_gb < 50:
                self.logger.warning(f"Low disk space: {disk_free_gb}GB free (recommended: 100GB+)")
                return False

            return True

        except Exception as e:
            self.logger.error(f"System resource validation failed: {e}")
            return False

    def _validate_data_availability(self) -> bool:
        """Validate required data files are available."""
        required_files = [
            self.config.data_paths.raw_parquet_file,
            # Add other required files as needed
        ]

        for file_path in required_files:
            if not Path(file_path).exists():
                self.logger.error(f"Required data file not found: {file_path}")
                return False

        return True

    def _validate_configuration_integrity(self) -> bool:
        """Validate configuration integrity."""
        try:
            # Basic configuration checks
            if not hasattr(self.config, 'model') or not self.config.model:
                self.logger.error("Model configuration missing")
                return False

            if not hasattr(self.config, 'system_resources') or not self.config.system_resources:
                self.logger.error("System resources configuration missing")
                return False

            return True

        except Exception as e:
            self.logger.error(f"Configuration validation failed: {e}")
            return False

    def _handle_stage_error(self, stage_name: str, error: Exception):
        """Handle stage execution errors."""
        error_msg = f"Stage '{stage_name}' failed: {str(error)}"
        self.logger.error(f" {error_msg}")
        self.logger.error(f"Traceback: {traceback.format_exc()}")

        self.results.metrics.errors_count += 1
        self.results.error_details.append(error_msg)
        self.execution_log.append(f"ERROR: {error_msg}")

    def _handle_execution_error(self, error: Exception):
        """Handle general execution errors."""
        error_msg = f"Pipeline execution failed: {str(error)}"
        self.logger.error(f" {error_msg}")
        self.logger.error(f"Full traceback: {traceback.format_exc()}")

        self.results.metrics.errors_count += 1
        self.results.error_details.append(error_msg)
        self.execution_log.extend([
            f"CRITICAL ERROR: {error_msg}",
            f"Traceback: {traceback.format_exc()}"
        ])

    def _finalize_execution(self):
        """Finalize pipeline execution."""
        end_time = datetime.now()
        total_time = (end_time - self.start_time).total_seconds()

        self.results.metrics.execution_time_seconds = total_time

        # Save execution results
        self._save_execution_results()

        # Generate final report
        self._generate_final_report()

        self.logger.info(".2f")
    def _save_execution_results(self):
        """Save execution results to disk."""
        try:
            results_dir = Path('results')
            results_dir.mkdir(exist_ok=True)

            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            results_file = results_dir / f'pipeline_results_{timestamp}.json'

            results_dict = {
                'timestamp': datetime.now().isoformat(),
                'success': self.results.success,
                'metrics': {
                    'execution_time_seconds': self.results.metrics.execution_time_seconds,
                    'cpu_utilization_avg': self.results.metrics.cpu_utilization_avg,
                    'memory_utilization_avg': self.results.metrics.memory_utilization_avg,
                    'data_processed_rows': self.results.metrics.data_processed_rows,
                    'features_created': self.results.metrics.features_created,
                    'models_trained': self.results.metrics.models_trained,
                    'business_kpis_calculated': self.results.metrics.business_kpis_calculated,
                    'errors_count': self.results.metrics.errors_count,
                    'warnings_count': self.results.metrics.warnings_count,
                    'quality_score': self.results.metrics.quality_score,
                    'prediction_accuracy_r2': self.results.metrics.prediction_accuracy_r2,
                    'prediction_coverage_pct': self.results.metrics.prediction_coverage_pct
                },
                'artifacts': self.results.artifacts,
                'validation_results': self.results.validation_results,
                'error_details': self.results.error_details,
                'execution_log': self.execution_log
            }

            with open(results_file, 'w') as f:
                json.dump(results_dict, f, indent=2, default=str)

            self.logger.info(f" Execution results saved to: {results_file}")

        except Exception as e:
            self.logger.error(f"Failed to save execution results: {e}")

    def _generate_final_report(self):
        """Generate comprehensive final report."""
        try:
            reports_dir = Path('reports')
            reports_dir.mkdir(exist_ok=True)

            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            report_file = reports_dir / f'production_report_{timestamp}.md'

            report_content = f"""# FMCG Sales Forecasting - Production Pipeline Report

**Execution Date:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
**Status:** {' SUCCESS' if self.results.success else ' FAILED'}
**Total Execution Time:** {self.results.metrics.execution_time_seconds:.2f} seconds

## Performance Metrics

### System Resources
- **CPU Utilization:** {self.results.metrics.cpu_utilization_avg:.1f}%
- **Memory Utilization:** {self.results.metrics.memory_utilization_avg:.1f}%
- **Quality Score:** {self.results.metrics.quality_score:.3f}/1.000

### Data Processing
- **Rows Processed:** {self.results.metrics.data_processed_rows:,}
- **Features Created:** {self.results.metrics.features_created}
- **Models Trained:** {self.results.metrics.models_trained}
- **Business KPIs:** {self.results.metrics.business_kpis_calculated}

### Model Performance
- **R² Score:** {self.results.metrics.prediction_accuracy_r2:.4f}
- **Coverage:** {self.results.metrics.prediction_coverage_pct:.1f}%

## Validation Results

{self._format_validation_results()}

## Artifacts Generated

{self._format_artifacts()}

## Issues & Errors

{self._format_errors()}

## Recommendations

{self._generate_recommendations()}

---
*Production Pipeline v1.0 - Enterprise FMCG Forecasting*
"""

            with open(report_file, 'w') as f:
                f.write(report_content)

            self.logger.info(f" Final report generated: {report_file}")

        except Exception as e:
            self.logger.error(f"Failed to generate final report: {e}")

    def _format_validation_results(self) -> str:
        """Format validation results for report."""
        if not self.results.validation_results:
            return "*No validation results available*"

        lines = []
        for check_name, results in self.results.validation_results.items():
            status = " PASS" if results.get('valid', False) else " FAIL"
            lines.append(f"- **{check_name}:** {status}")
            if not results.get('valid', False) and 'issues' in results:
                for issue in results['issues']:
                    lines.append(f"  - {issue}")

        return "\n".join(lines)

    def _format_artifacts(self) -> str:
        """Format artifacts for report."""
        if not self.results.artifacts:
            return "*No artifacts generated*"

        lines = []
        for artifact_name, path in self.results.artifacts.items():
            lines.append(f"- **{artifact_name}:** `{path}`")

        return "\n".join(lines)

    def _format_errors(self) -> str:
        """Format errors for report."""
        if not self.results.error_details:
            return "*No errors encountered*"

        lines = []
        for error in self.results.error_details:
            lines.append(f"- {error}")

        return "\n".join(lines)

    def _generate_recommendations(self) -> str:
        """Generate recommendations based on results."""
        recommendations = []

        # Performance recommendations
        if self.results.metrics.cpu_utilization_avg < 60:
            recommendations.append("Consider increasing parallel processing workers")
        if self.results.metrics.memory_utilization_avg > 80:
            recommendations.append("Consider increasing memory limits or reducing batch sizes")

        # Model performance recommendations
        if self.results.metrics.prediction_accuracy_r2 < 0.85:
            recommendations.append("Focus on feature engineering and hyperparameter tuning")
        if self.results.metrics.prediction_coverage_pct < 85:
            recommendations.append("Implement uncertainty quantification improvements")

        # Quality recommendations
        if self.results.metrics.quality_score < 0.8:
            recommendations.append("Review data quality and preprocessing steps")
        if self.results.metrics.errors_count > 0:
            recommendations.append("Implement additional error handling and recovery mechanisms")

        if not recommendations:
            recommendations.append("System performing optimally - continue monitoring")

        return "\n".join(f"- {rec}" for rec in recommendations)

    def _log_system_info(self):
        """Log system information for debugging."""
        try:
            system_info = self.system_monitor.get_system_info()
            self.logger.info(" System Information:")
            self.logger.info(f"  OS: {system_info.get('platform', 'Unknown')}")
            self.logger.info(f"  CPU Cores: {system_info.get('cpu_count', 'Unknown')}")
            self.logger.info(".1f")
            self.logger.info(".1f")
        except Exception as e:
            self.logger.warning(f"Could not retrieve system info: {e}")


def main():
    """Main entry point for production pipeline."""
    import argparse

    parser = argparse.ArgumentParser(description='FMCG Sales Forecasting Production Pipeline')
    parser.add_argument('--config', help='Path to configuration file')
    parser.add_argument('--dry-run', action='store_true', help='Validate without executing')

    args = parser.parse_args()

    try:
        pipeline = ProductionPipeline(args.config)

        if args.dry_run:
            print(" Dry run - validating configuration and system readiness")
            success = pipeline._validate_pre_execution()
            print(f"Validation: {' PASSED' if success else ' FAILED'}")
            return

        results = pipeline.execute_production_run()

        if results.success:
            print(" Production pipeline completed successfully!")
            print(".2f")
            print(f"Quality Score: {results.metrics.quality_score:.3f}/1.000")
        else:
            print(" Production pipeline failed!")
            for error in results.error_details[-3:]:  # Show last 3 errors
                print(f"  - {error}")
            sys.exit(1)

    except Exception as e:
        print(f" Critical error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()