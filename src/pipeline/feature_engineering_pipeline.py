"""
Feature Engineering Pipeline Component
=====================================

Production-ready feature engineering with advanced parallel processing.
Integrates all workstreams (WS1-WS7) with intelligent resource management.
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, Any, Optional, List
import logging
from datetime import datetime
import gc

from ..core.config import FMCGConfig
from ..core.advanced_parallel import AdvancedParallelProcessor
import sys
from pathlib import Path
current_dir = Path(__file__).parent.parent
feature_dir = current_dir / "3_feature_enrichment"
if str(feature_dir) not in sys.path:
    sys.path.insert(0, str(feature_dir))
from pipeline_orchestrator import FeatureEngineeringPipeline as BasePipeline


logger = logging.getLogger(__name__)


class FeatureEngineeringPipeline:
    """
    Production feature engineering pipeline with advanced parallel processing.

    Features:
    - Intelligent parallel execution
    - Memory monitoring and optimization
    - Comprehensive feature validation
    - Production-grade error handling
    """

    def __init__(self, config: FMCGConfig, parallel_processor: Optional[AdvancedParallelProcessor] = None):
        self.config = config
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")

        # Initialize parallel processor
        if parallel_processor:
            self.parallel_processor = parallel_processor
        else:
            from ..core.advanced_parallel import ParallelConfig
            parallel_config = ParallelConfig(
                max_workers=config.system_resources.cpu_count,
                max_memory_gb=config.system_resources.memory_total_gb * 0.8,
                adaptive_batching=True,
                memory_monitoring=True
            )
            self.parallel_processor = AdvancedParallelProcessor(parallel_config)

        # Initialize base pipeline
        self.base_pipeline = BasePipeline(self._get_pipeline_config())

    def execute(self) -> Dict[str, Any]:
        """
        Execute feature engineering pipeline.

        Returns:
            Dictionary with engineering results and metadata
        """
        self.logger.info(" Starting feature engineering pipeline")

        start_time = datetime.now()
        results = {
            'success': False,
            'features_created': 0,
            'feature_file': None,
            'execution_time': 0.0,
            'workstreams_executed': 0,
            'quality_metrics': {},
            'performance_stats': {}
        }

        try:
            # Load input data
            df = self._load_input_data()

            # Execute feature engineering
            feature_df = self.base_pipeline.run_complete_pipeline(df)

            # Validate features
            validation_results = self._validate_features(feature_df)
            results['quality_metrics'] = validation_results

            # Save features
            output_file = self._save_features(feature_df)
            results['feature_file'] = str(output_file)

            results['features_created'] = len(feature_df.columns) - len(df.columns)
            results['workstreams_executed'] = len(self.base_pipeline.workstreams)
            results['success'] = True

            # Get performance stats from parallel processor
            perf_report = self.parallel_processor.get_performance_report()
            results['performance_stats'] = perf_report

            execution_time = (datetime.now() - start_time).total_seconds()
            results['execution_time'] = execution_time

            self.logger.info(" Feature engineering completed successfully")
            self.logger.info(f"   Created {results['features_created']} features")
            self.logger.info(f"   Executed {results['workstreams_executed']} workstreams")
            self.logger.info(".2f")
        except Exception as e:
            self.logger.error(f" Feature engineering failed: {e}")
            results['error'] = str(e)
            raise

        return results

    def _get_pipeline_config(self) -> Dict[str, Any]:
        """Convert FMCGConfig to pipeline configuration format."""
        return {
            'parallel_execution': True,
            'max_parallel_workers': self.config.system_resources.cpu_count,
            'memory_efficient': True,
            'validate_each_step': True,
            'error_recovery': True,
            'save_intermediates': False,  # Production mode
            'feature_selection_target': 100,  # Keep more features in production
            'output_dir': Path('data/3_features'),
            'target_column': 'units_sold'
        }

    def _load_input_data(self) -> pd.DataFrame:
        """Load processed data for feature engineering."""
        self.logger.info(" Loading processed data for feature engineering")

        input_file = Path(self.config.data_paths.processed_dir) / self.config.data_paths.transactions_file

        if not input_file.exists():
            raise FileNotFoundError(f"Processed data file not found: {input_file}")

        df = pd.read_parquet(input_file)

        self.logger.info(f" Loaded {len(df):,} rows × {len(df.columns)} columns")
        return df

    def _validate_features(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Validate engineered features quality."""
        self.logger.info(" Validating engineered features")

        validation_results = {}

        # Check for NaN values
        nan_counts = df.isnull().sum()
        nan_cols = nan_counts[nan_counts > 0]
        validation_results['nan_columns'] = len(nan_cols)
        validation_results['nan_details'] = nan_cols.to_dict()

        # Check for infinite values
        inf_counts = np.isinf(df.select_dtypes(include=[np.number])).sum().sum()
        validation_results['infinite_values'] = int(inf_counts)

        # Check feature variance
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        variances = df[numeric_cols].var()
        low_variance_cols = variances[variances < 0.01]  # Very low variance
        validation_results['low_variance_features'] = len(low_variance_cols)

        # Check correlation issues
        if len(numeric_cols) > 1:
            corr_matrix = df[numeric_cols].corr()
            high_corr_pairs = []
            for i in range(len(corr_matrix.columns)):
                for j in range(i+1, len(corr_matrix.columns)):
                    if abs(corr_matrix.iloc[i, j]) > 0.95:  # Very high correlation
                        high_corr_pairs.append((corr_matrix.columns[i], corr_matrix.columns[j]))

            validation_results['high_correlation_pairs'] = len(high_corr_pairs)

        # Overall quality score
        quality_score = 1.0
        if validation_results['nan_columns'] > 0:
            quality_score -= 0.2
        if validation_results['infinite_values'] > 0:
            quality_score -= 0.1
        if validation_results['low_variance_features'] > len(numeric_cols) * 0.1:
            quality_score -= 0.1

        validation_results['overall_quality_score'] = max(0.0, quality_score)

        quality_level = "excellent" if quality_score > 0.9 else "good" if quality_score > 0.7 else "needs_attention"
        validation_results['quality_level'] = quality_level

        self.logger.info(f" Feature validation completed - Quality: {quality_level} (score: {quality_score:.3f})")

        return validation_results

    def _save_features(self, df: pd.DataFrame) -> Path:
        """Save engineered features to disk."""
        self.logger.info(" Saving engineered features")

        output_dir = Path(self.config.data_paths.features_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        output_file = output_dir / self.config.data_paths.master_table

        # Save with optimal compression
        df.to_parquet(output_file, compression='snappy', index=False)

        # Force garbage collection
        gc.collect()

        self.logger.info(f" Features saved to: {output_file}")
        self.logger.info(".1f")
        return output_file