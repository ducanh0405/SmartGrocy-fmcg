#!/usr/bin/env python3
"""
Feature Engineering Pipeline Orchestrator
==========================================

Orchestrates the execution of all feature engineering workstreams (WS1-WS6)
in the correct order with proper dependency management and error handling.

WORKSTREAM EXECUTION ORDER:
1. WS1: Temporal Features (Foundation - must run first)
2. WS2: Aggregated Features (Depends on temporal features)
3. WS3: Exogenous Features (Independent)
4. WS4: Promotional Features (Depends on temporal)
5. WS5: Interaction Features (Depends on all previous)
6. WS6: Feature Selection (Final validation and selection)

Usage:
    from src.3_feature_enrichment.pipeline_orchestrator import FeatureEngineeringPipeline
    pipeline = FeatureEngineeringPipeline()
    df_result = pipeline.run_complete_pipeline(df_input)
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
import time
import json
import warnings
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from src.core.advanced_parallel import AdvancedParallelProcessor, ParallelConfig, ParallelMode

warnings.filterwarnings('ignore')

# Add current directory to path for imports
current_dir = Path(__file__).parent
if str(current_dir) not in sys.path:
    sys.path.insert(0, str(current_dir))

# Import workstreams with fallback to direct import
workstream_modules = {}

# Try relative imports first
try:
    from .WS1 import TemporalWorkstream
    from .WS7_UncertaintyFeatures import UncertaintyFeaturesWorkstream
    workstream_modules['WS1'] = TemporalWorkstream
    workstream_modules['WS7'] = UncertaintyFeaturesWorkstream
except ImportError:
    try:
        # Fallback to direct import
        import WS1
        workstream_modules['WS1'] = WS1.TemporalWorkstream
    except ImportError as e:
        print(f"Warning: WS1 not available: {e}")
        workstream_modules['WS1'] = None

try:
    from .WS2 import AggregatedWorkstream as WS2AggregatedFeatures
    workstream_modules['WS2'] = WS2AggregatedFeatures
except ImportError:
    try:
        import WS2
        workstream_modules['WS2'] = WS2.AggregatedWorkstream
    except ImportError as e:
        print(f"Warning: WS2 not available: {e}")
        workstream_modules['WS2'] = None

try:
    from .WS3 import ExogenousWorkstream as WS3ExogenousFeatures
    workstream_modules['WS3'] = WS3ExogenousFeatures
except ImportError:
    try:
        import WS3
        workstream_modules['WS3'] = WS3.ExogenousWorkstream
    except ImportError as e:
        print(f"Warning: WS3 not available: {e}")
        workstream_modules['WS3'] = None

try:
    from .WS4 import PromotionalWorkstream as WS4PromotionalFeatures
    workstream_modules['WS4'] = WS4PromotionalFeatures
except ImportError:
    try:
        import WS4
        workstream_modules['WS4'] = WS4.PromotionalWorkstream
    except ImportError as e:
        print(f"Warning: WS4 not available: {e}")
        workstream_modules['WS4'] = None

try:
    from .WS5 import InteractionWorkstream as WS5InteractionFeatures
    workstream_modules['WS5'] = WS5InteractionFeatures
except ImportError:
    try:
        import WS5
        workstream_modules['WS5'] = WS5.InteractionWorkstream
    except ImportError as e:
        print(f"Warning: WS5 not available: {e}")
        workstream_modules['WS5'] = None

try:
    from .WS6 import SelectionWorkstream as WS6FeatureSelection
    workstream_modules['WS6'] = WS6FeatureSelection
except ImportError:
    try:
        import WS6
        workstream_modules['WS6'] = WS6.SelectionWorkstream
    except ImportError as e:
        print(f"Warning: WS6 not available: {e}")
        workstream_modules['WS6'] = None

# Assign to global variables for backward compatibility
TemporalWorkstream = workstream_modules['WS1']
WS2AggregatedFeatures = workstream_modules['WS2']
WS3ExogenousFeatures = workstream_modules['WS3']
WS4PromotionalFeatures = workstream_modules['WS4']
WS5InteractionFeatures = workstream_modules['WS5']
WS6FeatureSelection = workstream_modules['WS6']

# Import core components
try:
    from .core.base import BaseWorkstream
    from .core.logger import PipelineLogger
    from .core.validators import FeatureValidator
except ImportError:
    # Fallback to local imports
    try:
        from .WS1 import BaseWorkstream
        from .core.logger import PipelineLogger
        from .core.validators import FeatureValidator
    except ImportError:
        print("Warning: Core modules not available, using basic implementations")
        class BaseWorkstream:
            def __init__(self, name, priority, description):
                self.name = name
                self.priority = priority
                self.description = description
                self.created_features = []

        class PipelineLogger:
            def __init__(self, name="FeaturePipeline", **kwargs):
                self.name = name
            def info(self, msg): print(f"[INFO] {msg}")
            def warning(self, msg): print(f"[WARNING] {msg}")
            def error(self, msg): print(f"[ERROR] {msg}")

        class FeatureValidator:
            pass


class FeatureEngineeringPipeline:
    """
    Orchestrator for the complete feature engineering pipeline.

    Manages execution order, dependency handling, error recovery,
    and comprehensive validation of all workstreams.
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize the feature engineering pipeline.

        Args:
            config: Pipeline configuration dictionary
        """
        self.config = config or self._get_default_config()
        self.logger = PipelineLogger(name="FeatureEngineeringPipeline")
        self.execution_summary = {
            'start_time': None,
            'end_time': None,
            'total_time': 0.0,
            'workstreams_executed': [],
            'successful_workstreams': 0,
            'failed_workstreams': 0,
            'total_workstreams': 0,
            'features_created': 0,
            'features_selected': 0,
            'final_dataset_shape': None,
            'errors': [],
            'warnings': []
        }

        # Initialize workstreams
        self.workstreams = self._initialize_workstreams()
        self.execution_summary['total_workstreams'] = len(self.workstreams)

    def _get_default_config(self) -> Dict[str, Any]:
        """Get default pipeline configuration."""
        return {
            'save_intermediates': True,
            'validate_each_step': True,
            'error_recovery': True,
            'memory_efficient': True,
            'parallel_execution': True,  # Enable parallel execution
            'max_parallel_workers': 12,  # Maximum CPU cores for speed
            'chunk_size': 500000,  # Larger chunks for speed (was 200000)
            'feature_selection_target': 70,
            'output_dir': Path('data/3_features'),
            'intermediate_dir': Path('data/3_features/intermediates'),
            'target_column': 'units_sold'
        }

    def _initialize_workstreams(self) -> List[BaseWorkstream]:
        """Initialize all available workstreams in execution order."""
        workstreams = []

        # WS1: Temporal Features (Foundation - must run first)
        if workstream_modules.get('WS1'):
            workstreams.append(workstream_modules['WS1']())

        # WS2: Aggregated Features
        if workstream_modules.get('WS2'):
            workstreams.append(workstream_modules['WS2']())

        # WS3: Exogenous Features
        if workstream_modules.get('WS3'):
            workstreams.append(workstream_modules['WS3']())

        # WS4: Promotional Features
        if workstream_modules.get('WS4'):
            workstreams.append(workstream_modules['WS4']())

        # WS5: Interaction Features
        if workstream_modules.get('WS5'):
            workstreams.append(workstream_modules['WS5']())

        # WS7: Uncertainty Features (for quantile regression improvement)
        if workstream_modules.get('WS7'):
            workstreams.append(workstream_modules['WS7']())

        # WS6: Feature Selection
        if workstream_modules.get('WS6'):
            workstreams.append(workstream_modules['WS6']())

        return workstreams

    def _execute_parallel_stage(self, workstreams: List[BaseWorkstream], df: pd.DataFrame) -> pd.DataFrame:
        """
        Execute multiple workstreams in parallel using advanced parallel processing.

        Args:
            workstreams: List of workstreams to execute in parallel
            df: Input dataframe

        Returns:
            DataFrame with features from all workstreams
        """
        if not workstreams:
            return df

        # Create advanced parallel processor with optimal configuration
        parallel_config = ParallelConfig(
            mode=ParallelMode.PROCESS,  # CPU-intensive feature engineering
            max_workers=min(len(workstreams), self.config.get('max_parallel_workers', 12)),
            max_memory_gb=18.0,  # Leave 2GB buffer
            adaptive_batching=True,
            memory_monitoring=True,
            emergency_gc=True
        )

        processor = AdvancedParallelProcessor(parallel_config)

        self.logger.info(f" Executing {len(workstreams)} workstreams with advanced parallel processing")
        self.logger.info(f"Configuration: {parallel_config.max_workers} workers, {parallel_config.max_memory_gb}GB memory limit")

        # Create execution functions and data
        def execute_workstream(ws):
            """Execute a single workstream and return result."""
            try:
                self.logger.info(f"Starting execution: {ws.name}")
                start_time = time.time()

                # Execute workstream
                result_df = ws.execute(df.copy())

                execution_time = time.time() - start_time
                ws.execution_time = execution_time

                self.logger.info(f" {ws.name} completed in {execution_time:.2f}s")
                return {
                    'ws_name': ws.name,
                    'result_df': result_df,
                    'features': ws.created_features,
                    'execution_time': execution_time,
                    'error': None
                }

            except Exception as e:
                self.logger.error(f" {ws.name} failed: {e}")
                return {
                    'ws_name': ws.name,
                    'result_df': None,
                    'features': [],
                    'execution_time': 0.0,
                    'error': str(e)
                }

        # Prepare functions and data for parallel execution
        functions = [execute_workstream] * len(workstreams)
        data_chunks = workstreams

        # Execute in parallel
        start_time = time.time()
        results = processor.execute_parallel(functions, data_chunks, ParallelMode.PROCESS)
        total_parallel_time = time.time() - start_time

        # Get performance report
        perf_report = processor.get_performance_report()
        self.logger.info(f" Parallel execution completed in {total_parallel_time:.2f}s")
        self.logger.info(f" Performance: Peak memory {perf_report['resource_usage']['memory_used_gb']:.1f}GB, "
                        f"Avg CPU {perf_report['resource_usage']['cpu_percent']:.1f}%")

        # Process results and merge
        final_df = df.copy()
        total_features_created = 0
        failed_workstreams = []

        for result in results:
            if result is None:
                continue

            ws_name = result['ws_name']
            result_df = result['result_df']
            features = result['features']
            execution_time = result['execution_time']
            error = result['error']

            if error:
                if self.config.get('error_recovery', True):
                    self.logger.warning(f"Workstream {ws_name} failed, continuing with others: {error}")
                    failed_workstreams.append(ws_name)
                    continue
                else:
                    raise RuntimeError(f"Workstream {ws_name} failed: {error}")

            if result_df is not None:
                # Merge features from this workstream
                new_features = features
                for feature in new_features:
                    if feature in result_df.columns:
                        final_df[feature] = result_df[feature]

                total_features_created += len(new_features)
                self.logger.info(f" Merged {len(new_features)} features from {ws_name} ({execution_time:.2f}s)")

        if failed_workstreams:
            self.logger.warning(f" {len(failed_workstreams)} workstreams failed: {failed_workstreams}")

        self.logger.info(f" Parallel stage completed: {total_features_created} total features created")
        self.logger.info(f" Recommendations: {perf_report['recommendations']}")

        return final_df

    def run_complete_pipeline(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Execute the complete feature engineering pipeline with parallel processing support.

        Args:
            df: Input dataframe with cleaned data

        Returns:
            DataFrame with all engineered features
        """
        parallel_enabled = self.config.get('parallel_execution', False)
        mode = "PARALLEL" if parallel_enabled else "SEQUENTIAL"

        self.logger.info(f" Starting Complete Feature Engineering Pipeline ({mode} MODE)")
        self.logger.info(f"Input shape: {df.shape[0]:,} rows × {df.shape[1]} columns")
        self.execution_summary['start_time'] = datetime.now()

        try:
            # Pre-pipeline validation
            if not self._validate_input_data(df):
                raise ValueError("Input data validation failed")

            # Ensure essential columns are preserved for workstreams
            essential_columns = [
                'date', 'store_id', 'sku_id', 'units_sold',  # Core
                'category', 'stock_on_hand', 'list_price',   # Workstream requirements
                'brand', 'subcategory', 'supplier_id',       # Additional context
                'gross_sales', 'net_sales', 'discount_pct',  # Financial
                'promo_flag', 'stock_out_flag'               # Operational
            ]

            missing_essential = [col for col in essential_columns if col not in df.columns]
            if missing_essential:
                self.logger.warning(f"Missing essential columns: {missing_essential}")
                self.logger.info("Attempting to continue with available columns...")

            # Execute workstreams
            current_df = df.copy()
            initial_feature_count = df.shape[1]

            if parallel_enabled:
                # Execute in parallel stages
                current_df = self._execute_parallel_pipeline(current_df)
            else:
                # Execute sequentially
                current_df = self._execute_sequential_workstreams(self.workstreams, current_df)

            # Final validation and summary
            self._finalize_pipeline(current_df, initial_feature_count)

            self.logger.info(" Feature Engineering Pipeline completed successfully!")
            return current_df

        except Exception as e:
            self.logger.error(f" Pipeline failed: {str(e)}")
            raise

    def _validate_input_data(self, df: pd.DataFrame) -> bool:
        """Validate input data requirements."""
        required_columns = ['date', 'store_id', 'sku_id', self.config['target_column']]

        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            self.logger.error(f"Missing required columns: {missing_columns}")
            return False

        # Check for workstream-specific required columns
        workstream_requirements = {
            'category': 'WS2_Aggregated',
            'stock_on_hand': 'WS3_Exogenous',
            'list_price': 'WS4_Promotional'
        }

        missing_ws_columns = []
        for col, ws_name in workstream_requirements.items():
            if col not in df.columns:
                missing_ws_columns.append(f"{col} (required by {ws_name})")

        if missing_ws_columns:
            self.logger.warning(f"Missing workstream columns: {missing_ws_columns}")
            self.logger.warning("Some workstreams may not execute properly")

        if df.empty:
            self.logger.error("Input dataframe is empty")
            return False

        self.logger.info(" Input data validation passed")
        return True

    def _save_intermediate_results(self, df: pd.DataFrame, workstream_name: str):
        """Save intermediate results for debugging and recovery."""
        try:
            intermediate_dir = self.config['intermediate_dir']
            intermediate_dir.mkdir(parents=True, exist_ok=True)

            output_path = intermediate_dir / f"{workstream_name.lower()}_result.parquet"
            df.to_parquet(output_path, index=False)
            self.logger.debug(f"Saved intermediate: {output_path}")

        except Exception as e:
            self.logger.warning(f"Failed to save intermediate results: {e}")

    def _finalize_pipeline(self, df: pd.DataFrame, initial_feature_count: int):
        """Finalize pipeline execution and create summary."""
        # Update final statistics
        self.execution_summary['end_time'] = datetime.now()
        self.execution_summary['total_time'] = (
            self.execution_summary['end_time'] - self.execution_summary['start_time']
        ).total_seconds()
        self.execution_summary['final_dataset_shape'] = df.shape
        self.execution_summary['features_created'] = df.shape[1] - initial_feature_count

        # Save final results
        final_output = self.config['output_dir'] / "master_table_optimized.parquet"
        self.config['output_dir'].mkdir(parents=True, exist_ok=True)
        df.to_parquet(final_output, index=False)

        # Save execution summary
        summary_path = self.config['output_dir'] / "pipeline_execution_summary.json"
        with open(summary_path, 'w', encoding='utf-8') as f:
            json.dump(self.execution_summary, f, indent=2, default=str)

        # Log final summary
        self.logger.info(" PIPELINE EXECUTION SUMMARY:")
        self.logger.info(f"   Total time: {self.execution_summary['total_time']:.2f} seconds")
        self.logger.info(f"   Workstreams: {self.execution_summary['successful_workstreams']}/{self.execution_summary['total_workstreams']} successful")
        self.logger.info(f"   Features created: {self.execution_summary['features_created']}")
        self.logger.info(f"   Final shape: {df.shape[0]:,} × {df.shape[1]}")
        self.logger.info(f"   Results saved to: {final_output}")

    def get_execution_summary(self) -> Dict[str, Any]:
        """Get pipeline execution summary."""
        return self.execution_summary.copy()

    def get_available_workstreams(self) -> List[str]:
        """Get list of available workstreams."""
        return [ws.name for ws in self.workstreams]

    def _execute_parallel_pipeline(self, df: pd.DataFrame) -> pd.DataFrame:
        """Execute pipeline in parallel stages based on workstream dependencies."""
        current_df = df.copy()

        self.logger.info(" Executing pipeline in PARALLEL STAGES")

        # Group workstreams by execution stage
        stage1_workstreams = []  # Sequential: WS1 (Temporal - foundation)
        stage2_workstreams = []  # Parallel: WS2, WS3, WS4, WS5
        stage3_workstreams = []  # Sequential: WS6 (Feature Selection)

        for ws in self.workstreams:
            ws_class_name = ws.__class__.__name__
            ws_name = ws.name if hasattr(ws, 'name') else ws_class_name

            # Group by workstream name or class name
            if 'WS1' in ws_name or 'Temporal' in ws_class_name:
                stage1_workstreams.append(ws)
            elif any(x in ws_name or x in ws_class_name for x in ['WS2', 'WS3', 'WS4', 'WS5', 'Aggregated', 'Exogenous', 'Promotional', 'Interaction']):
                stage2_workstreams.append(ws)
            elif 'WS6' in ws_name or 'Selection' in ws_class_name:
                stage3_workstreams.append(ws)

        # Stage 1: Sequential execution (WS1 Temporal)
        if stage1_workstreams:
            self.logger.info(" Stage 1: Sequential Execution (Foundation)")
            current_df = self._execute_sequential_workstreams(stage1_workstreams, current_df)

        # Stage 2: Parallel execution (WS2, WS3, WS4, WS5)
        if stage2_workstreams:
            self.logger.info(" Stage 2: Parallel Execution (4 workstreams)")
            current_df = self._execute_parallel_stage(stage2_workstreams, current_df)

        # Stage 3: Sequential execution (WS6 Feature Selection)
        if stage3_workstreams:
            self.logger.info(" Stage 3: Sequential Execution (Final Selection)")
            current_df = self._execute_sequential_workstreams(stage3_workstreams, current_df)

        return current_df

    def _execute_sequential_workstreams(self, workstreams: List[BaseWorkstream], df: pd.DataFrame) -> pd.DataFrame:
        """Execute workstreams sequentially."""
        current_df = df.copy()

        for workstream in workstreams:
            try:
                self.logger.info(f"Executing {workstream.name}...")
                start_time = time.time()

                # Execute workstream
                current_df = workstream.execute(current_df)

                # Record execution
                execution_time = time.time() - start_time
                workstream.execution_time = execution_time

                # Validate if configured
                if self.config['validate_each_step']:
                    validation_result = workstream.validate(current_df)
                    if not validation_result.get('passed', True):
                        self.logger.warning(f"Validation warnings in {workstream.name}")

                # Update summary
                self.execution_summary['workstreams_executed'].append(workstream.name)
                self.execution_summary['successful_workstreams'] += 1
                self.execution_summary['features_created'] += len(workstream.created_features)

                self.logger.info(f" {workstream.name} completed in {execution_time:.2f}s")
                self.logger.info(f"   Created {len(workstream.created_features)} features")

            except Exception as e:
                self.logger.error(f" {workstream.name} failed: {e}")
                if not self.config.get('error_recovery', True):
                    raise
                self.logger.warning("Continuing with error recovery enabled")

        return current_df


# Command line interface
def main():
    """Command line interface for the feature engineering pipeline."""
    import argparse

    parser = argparse.ArgumentParser(description="Feature Engineering Pipeline Orchestrator")
    parser.add_argument('--input', '-i', default='data/2_cleaned/fmcg_sales_3years_1M_cleaned.parquet',
                       help='Input data path')
    parser.add_argument('--output', '-o', default='data/3_features',
                       help='Output directory')
    parser.add_argument('--target-features', '-n', type=int, default=50,
                       help='Target number of features for selection')
    parser.add_argument('--target-column', '-t', default='units_sold',
                       help='Target column name')
    parser.add_argument('--save-intermediates', action='store_true', default=True,
                       help='Save intermediate results')
    parser.add_argument('--no-validation', action='store_true',
                       help='Skip validation steps')

    args = parser.parse_args()

    # Load input data
    input_path = Path(args.input)
    if not input_path.exists():
        print(f" Input file not found: {input_path}")
        return 1

    print(f"Loading data from: {input_path}")
    df = pd.read_parquet(input_path)
    print(f"Input shape: {df.shape[0]:,} rows × {df.shape[1]} columns")

    # Configure pipeline
    config = {
        'save_intermediates': args.save_intermediates,
        'validate_each_step': not args.no_validation,
        'error_recovery': True,
        'feature_selection_target': args.target_features,
        'output_dir': Path(args.output),
        'target_column': args.target_column
    }

    # Run pipeline
    try:
        pipeline = FeatureEngineeringPipeline(config)
        result_df = pipeline.run_complete_pipeline(df)

        print("\n Pipeline completed successfully!")
        print(f"Final shape: {result_df.shape[0]:,} rows × {result_df.shape[1]} columns")
        return 0

    except Exception as e:
        print(f" Pipeline failed: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    exit(main())