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
7. WS7: Graph Features (Optional - depends on graph data)
8. WS8: Advanced Features (Optional - external data + ensemble modeling)

Usage:
    from src.3_feature_enrichment.pipeline_orchestrator import FeatureEngineeringPipeline
    pipeline = FeatureEngineeringPipeline()
    df_result = pipeline.run_complete_pipeline(df_input)
"""

import gc
import json
import sys
import time
import warnings
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

# Temporarily disable advanced parallel processor due to pickling issues
# from src.core.advanced_parallel import AdvancedParallelProcessor, ParallelConfig, ParallelMode

warnings.filterwarnings("ignore")

# Add current directory to path for imports
current_dir = Path(__file__).parent
if str(current_dir) not in sys.path:
    sys.path.insert(0, str(current_dir))

# Import workstreams with fallback to direct import
workstream_modules = {}

# Try relative imports first
# WS1: Temporal Features (No change needed as it was already correct or referenced elsewhere, but based on prev context WS1 was renamed to ws1_temporal.py. Let's check lines 52-64 in previous view. 
# Wait, I viewed pipeline_orchestrator.py and it had:
# from .WS1 import TemporalWorkstream
# So WS1 might have been renamed earlier but imports not updated?
# The user said "I have already renamed WS1-WS4 (promotional) to snake_case" in the TaskSummary of step 994.
# But `pipeline_orchestrator.py` still has `from .WS1`.
# I should check if `WS1.py` still exists or if it is `ws1_temporal.py`.
# List dir showed `ws1_temporal.py` existing. so `WS1.py` is likely gone or I need to fix that import too.
# Let's fix ALL imports in this file.

try:
    from .ws1_temporal import TemporalWorkstream
    workstream_modules["WS1"] = TemporalWorkstream
except ImportError:
    try:
        import ws1_temporal
        workstream_modules["WS1"] = ws1_temporal.TemporalWorkstream
    except ImportError as e:
        print(f"Warning: WS1 not available: {e}")
        workstream_modules["WS1"] = None

try:
    from .ws7_graph import WS7GraphAnalytics
    workstream_modules["WS7"] = WS7GraphAnalytics
except ImportError:
    try:
        import ws7_graph
        workstream_modules["WS7"] = ws7_graph.WS7GraphAnalytics
    except ImportError as e:
        # WS7 is optional
        print(f"Note: WS7 not available (optional): {e}")
        workstream_modules["WS7"] = None

try:
    from .ws8_advanced_features import WS8AdvancedFeatures
    workstream_modules["WS8"] = WS8AdvancedFeatures
except ImportError:
    try:
        import ws8_advanced_features
        workstream_modules["WS8"] = ws8_advanced_features.WS8AdvancedFeatures
    except ImportError as e:
        print(f"Warning: WS8 not available: {e}")
        workstream_modules["WS8"] = None

try:
    from .ws2_aggregated import AggregatedWorkstream as WS2AggregatedFeatures
    workstream_modules["WS2"] = WS2AggregatedFeatures
except ImportError:
    try:
        import ws2_aggregated
        workstream_modules["WS2"] = ws2_aggregated.AggregatedWorkstream
    except ImportError as e:
        print(f"Warning: WS2 not available: {e}")
        workstream_modules["WS2"] = None

try:
    from .ws3_time_series import WS3TimeSeriesFeatures
    workstream_modules["WS3"] = WS3TimeSeriesFeatures
except ImportError:
    try:
        import ws3_time_series
        workstream_modules["WS3"] = ws3_time_series.WS3TimeSeriesFeatures
    except ImportError as e:
        print(f"Warning: WS3 not available: {e}")
        workstream_modules["WS3"] = None

try:
    from .ws4_uncertainty import WS4_UncertaintyAware
    workstream_modules["WS4"] = WS4_UncertaintyAware
except ImportError:
    try:
        # Try both new and old class names if needed, but file is definitely renamed
        try:
            from .ws4_uncertainty import WS4_UncertaintyAware
        except ImportError:
             import ws4_uncertainty
             WS4_UncertaintyAware = ws4_uncertainty.WS4_UncertaintyAware
        
        workstream_modules["WS4"] = WS4_UncertaintyAware
    except ImportError as e:
        print(f"Warning: WS4 not available: {e}")
        workstream_modules["WS4"] = None

try:
    from .ws5_interaction import InteractionWorkstream as WS5InteractionFeatures
    workstream_modules["WS5"] = WS5InteractionFeatures
except ImportError:
    try:
        import ws5_interaction
        workstream_modules["WS5"] = ws5_interaction.InteractionWorkstream
    except ImportError as e:
        print(f"Warning: WS5 not available: {e}")
        workstream_modules["WS5"] = None

try:
    from .ws6_selection import SelectionWorkstream as WS8FeatureSelection
    workstream_modules["WS6"] = WS8FeatureSelection
except ImportError:
    try:
        import ws6_selection
        workstream_modules["WS6"] = ws6_selection.SelectionWorkstream
    except ImportError as e:
        print(f"Warning: WS6 not available: {e}")
        workstream_modules["WS6"] = None

# Assign to global variables for backward compatibility
TemporalWorkstream = workstream_modules["WS1"]
WS2AggregatedFeatures = workstream_modules["WS2"]
WS3TimeSeriesFeatures = workstream_modules["WS3"]
WS4PromotionalFeatures = workstream_modules["WS4"]
WS5InteractionFeatures = workstream_modules["WS5"]
WS6FeatureSelection = workstream_modules["WS6"]

# Import core components
try:
    from .core.base import BaseWorkstream
    from .core.logger import PipelineLogger
    from .core.validators import FeatureValidator
except ImportError:
    # Fallback for direct execution / script-style import (sys.path contains current_dir)
    try:
        from core.base import BaseWorkstream
        from core.logger import PipelineLogger
        from core.validators import FeatureValidator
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

            def info(self, msg):
                print(f"[INFO] {msg}")

            def warning(self, msg):
                print(f"[WARNING] {msg}")

            def error(self, msg):
                print(f"[ERROR] {msg}")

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
            "start_time": None,
            "end_time": None,
            "total_time": 0.0,
            "workstreams_executed": [],
            "successful_workstreams": 0,
            "failed_workstreams": 0,
            "total_workstreams": 0,
            "features_created": 0,
            "features_selected": 0,
            "final_dataset_shape": None,
            "errors": [],
            "warnings": [],
        }

        # Initialize workstreams
        self.workstreams = self._initialize_workstreams()
        self.execution_summary["total_workstreams"] = len(self.workstreams)

    def _get_default_config(self) -> Dict[str, Any]:
        """Get default pipeline configuration."""
        return {
            "save_intermediates": True,
            "validate_each_step": True,
            "error_recovery": True,
            "memory_efficient": True,
            "parallel_execution": True,  # Enable parallel execution
            "max_parallel_workers": 18,  # Maximum CPU cores for i5 14600K (18/20 threads)
            "chunk_size": 1000000,  # Larger chunks for speed (was 500000, now 1M)
            "feature_selection_target": 70,
            "output_dir": Path("data/3_features"),
            "intermediate_dir": Path("data/3_features/intermediates"),
            "target_column": "units_sold",
        }

    def _initialize_workstreams(self) -> List[BaseWorkstream]:
        """Initialize all available workstreams in execution order."""
        workstreams = []

        # WS1: Temporal Features (Foundation - must run first)
        if workstream_modules.get("WS1"):
            workstreams.append(workstream_modules["WS1"]())

        # WS2: Aggregated Features
        if workstream_modules.get("WS2"):
            workstreams.append(workstream_modules["WS2"]())

        # WS3: Exogenous Features
        if workstream_modules.get("WS3"):
            workstreams.append(workstream_modules["WS3"]())

        # WS4: Promotional Features
        if workstream_modules.get("WS4"):
            workstreams.append(workstream_modules["WS4"]())

        # WS5: Interaction Features
        if workstream_modules.get("WS5"):
            workstreams.append(workstream_modules["WS5"]())

        # WS7: Graph Features (Optional - depends on graph data)
        if workstream_modules.get("WS7"):
            try:
                workstreams.append(workstream_modules["WS7"]())
            except Exception as e:
                self.logger.warning(f"Failed to initialize WS7: {e}")

        # WS8: Advanced Features (Optional - external data + ensemble modeling)
        # NOTE: must run BEFORE WS6 so WS6 can select/prune advanced features and avoid collinearity/NaNs in final output
        if workstream_modules.get("WS8"):
            try:
                workstreams.append(workstream_modules["WS8"]())
            except Exception as e:
                self.logger.warning(f"Failed to initialize WS8: {e}")

        # WS6: Feature Selection
        if workstream_modules.get("WS6"):
            workstreams.append(workstream_modules["WS6"]())

        return workstreams

    def _execute_parallel_stage(
        self, workstreams: List[BaseWorkstream], df: pd.DataFrame
    ) -> pd.DataFrame:
        """
        Execute multiple workstreams in parallel using ThreadPoolExecutor to avoid pickling issues.

        Args:
            workstreams: List of workstreams to execute in parallel
            df: Input dataframe

        Returns:
            DataFrame with features from all workstreams
        """
        if not workstreams:
            return df

        max_workers = min(len(workstreams), self.config.get("max_parallel_workers", 4))
        self.logger.info(
            f" Executing {len(workstreams)} workstreams with ThreadPoolExecutor"
        )
        self.logger.info(f"Using {max_workers} threads")

        # Create execution function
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
                    "ws_name": ws.name,
                    "result_df": result_df,
                    "features": ws.created_features,
                    "execution_time": execution_time,
                    "error": None,
                }

            except Exception as e:
                self.logger.error(f" {ws.name} failed: {e}")
                import traceback

                traceback.print_exc()
                return {
                    "ws_name": ws.name,
                    "result_df": None,
                    "features": [],
                    "execution_time": 0.0,
                    "error": str(e),
                }

        # Execute in parallel using ThreadPoolExecutor with timeout protection
        start_time = time.time()
        # Adaptive timeout: 30 minutes for large datasets, 10 minutes for small
        # WS3 can take 15-20 minutes with full dataset, so increase timeout
        dataset_size = len(df)
        if dataset_size > 500000:
            timeout_seconds = 1800  # 30 minutes for large datasets
        elif dataset_size > 100000:
            timeout_seconds = 900  # 15 minutes for medium datasets
        else:
            timeout_seconds = 600  # 10 minutes for small datasets
        self.logger.info(
            f"Timeout set to {timeout_seconds}s ({timeout_seconds / 60:.1f} minutes) for dataset size {dataset_size:,}"
        )

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # Submit all tasks
            future_to_ws = {
                executor.submit(execute_workstream, ws): ws for ws in workstreams
            }

            # Collect results with timeout handling
            results = []
            completed_futures = set()

            try:
                for future in as_completed(future_to_ws, timeout=timeout_seconds):
                    try:
                        result = future.result(
                            timeout=300
                        )  # 5 minute result timeout per workstream
                        results.append(result)
                        completed_futures.add(future)
                    except TimeoutError:
                        ws = future_to_ws[future]
                        self.logger.error(
                            f"Timeout in {ws.name} - cancelling execution"
                        )
                        future.cancel()
                        results.append(
                            {
                                "ws_name": ws.name,
                                "result_df": None,
                                "features": [],
                                "execution_time": 0.0,
                                "error": f"Timeout after {timeout_seconds}s",
                            }
                        )
                        completed_futures.add(future)
            except Exception as e:
                ws = future_to_ws[future]
                self.logger.error(f"Exception in {ws.name}: {e}")
                results.append(
                    {
                        "ws_name": ws.name,
                        "result_df": None,
                        "features": [],
                        "execution_time": 0.0,
                        "error": str(e),
                    }
                )
                completed_futures.add(future)
            except TimeoutError:
                # Handle overall timeout - check which futures are still running
                self.logger.warning(
                    f"Overall timeout ({timeout_seconds}s) reached - checking remaining workstreams..."
                )
                for future, ws in future_to_ws.items():
                    if future not in completed_futures:
                        if future.running():
                            self.logger.warning(
                                f"{ws.name} still running - will wait for completion or cancel"
                            )
                            try:
                                result = future.result(timeout=60)  # Give 1 more minute
                                results.append(result)
                                completed_futures.add(future)
                            except Exception:  # noqa: E722
                                future.cancel()
                                results.append(
                                    {
                                        "ws_name": ws.name,
                                        "result_df": None,
                                        "features": [],
                                        "execution_time": 0.0,
                                        "error": f"Timeout after {timeout_seconds}s",
                                    }
                                )
                        elif future.done():
                            try:
                                result = future.result(timeout=10)
                                results.append(result)
                                completed_futures.add(future)
                            except Exception as e:
                                results.append(
                                    {
                                        "ws_name": ws.name,
                                        "result_df": None,
                                        "features": [],
                                        "execution_time": 0.0,
                                        "error": str(e),
                                    }
                                )

        total_parallel_time = time.time() - start_time
        self.logger.info(f" Parallel execution completed in {total_parallel_time:.2f}s")

        # Force garbage collection to free memory after parallel execution
        gc.collect()

        # Process results and merge
        final_df = df.copy()
        total_features_created = 0
        failed_workstreams = []

        for result in results:
            ws_name = result["ws_name"]
            result_df = result["result_df"]
            features = result["features"]
            execution_time = result["execution_time"]
            error = result["error"]

            if error:
                if self.config.get("error_recovery", True):
                    self.logger.warning(
                        f"Workstream {ws_name} failed, continuing with others: {error}"
                    )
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
                # Update execution summary for successful workstreams
                self.execution_summary["workstreams_executed"].append(ws_name)
                self.execution_summary["successful_workstreams"] += 1
                self.execution_summary["features_created"] += len(new_features)
                self.logger.info(
                    f" Merged {len(new_features)} features from {ws_name} ({execution_time:.2f}s)"
                )

        if failed_workstreams:
            self.logger.warning(
                f" {len(failed_workstreams)} workstreams failed: {failed_workstreams}"
            )
            self.logger.warning(
                f" Continuing with {len(workstreams) - len(failed_workstreams)} successful workstreams"
            )

        self.logger.info(
            f" Parallel stage completed: {total_features_created} total features created"
        )
        self.logger.info(
            f" Final dataframe shape: {final_df.shape[0]:,} rows × {final_df.shape[1]} columns"
        )

        # Ensure we have at least the original dataframe even if all workstreams failed
        if final_df.shape[1] == df.shape[1] and total_features_created == 0:
            self.logger.warning(
                " No features were created - returning original dataframe"
            )

        return final_df

    def run_complete_pipeline(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Execute the complete feature engineering pipeline with parallel processing support.

        Args:
            df: Input dataframe with cleaned data

        Returns:
            DataFrame with all engineered features
        """
        parallel_enabled = self.config.get("parallel_execution", False)
        mode = "PARALLEL" if parallel_enabled else "SEQUENTIAL"

        self.logger.info(
            f" Starting Complete Feature Engineering Pipeline ({mode} MODE)"
        )
        self.logger.info(f"Input shape: {df.shape[0]:,} rows × {df.shape[1]} columns")
        self.execution_summary["start_time"] = datetime.now()

        try:
            # Pre-pipeline validation
            if not self._validate_input_data(df):
                raise ValueError("Input data validation failed")

            # Ensure essential columns are preserved for workstreams
            essential_columns = [
                "date",
                "store_id",
                "sku_id",
                "units_sold",  # Core
                "category",
                "stock_on_hand",
                "list_price",  # Workstream requirements
                "brand",
                "subcategory",
                "supplier_id",  # Additional context
                "gross_sales",
                "net_sales",
                "discount_pct",  # Financial
                "promo_flag",
                "stock_out_flag",  # Operational
            ]

            missing_essential = [
                col for col in essential_columns if col not in df.columns
            ]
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
                current_df = self._execute_sequential_workstreams(
                    self.workstreams, current_df
                )

            # Final validation and summary
            self._finalize_pipeline(current_df, initial_feature_count)

            self.logger.info(" Feature Engineering Pipeline completed successfully!")
            return current_df

        except Exception as e:
            self.logger.error(f" Pipeline failed: {str(e)}")
            # Save partial results even if pipeline failed
            try:
                self.logger.warning(" Attempting to save partial results...")
                self._finalize_pipeline(current_df, initial_feature_count)
                self.logger.info(" Partial results saved successfully")
            except Exception as save_error:
                self.logger.error(f" Failed to save partial results: {save_error}")

            # Re-raise original error
            raise

    def _validate_input_data(self, df: pd.DataFrame) -> bool:
        """Validate input data requirements."""
        required_columns = ["date", "store_id", "sku_id", self.config["target_column"]]

        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            self.logger.error(f"Missing required columns: {missing_columns}")
            return False

        # Check for workstream-specific required columns
        workstream_requirements = {
            "category": "WS2_Aggregated",
            "stock_on_hand": "WS3_Exogenous",
            "list_price": "WS4_Promotional",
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
            intermediate_dir = self.config["intermediate_dir"]
            intermediate_dir.mkdir(parents=True, exist_ok=True)

            output_path = intermediate_dir / f"{workstream_name.lower()}_result.parquet"
            df.to_parquet(output_path, index=False)
            self.logger.debug(f"Saved intermediate: {output_path}")

        except Exception as e:
            self.logger.warning(f"Failed to save intermediate results: {e}")

    def _finalize_pipeline(self, df: pd.DataFrame, initial_feature_count: int):
        """Finalize pipeline execution and create summary."""
        # Update final statistics
        if self.execution_summary["end_time"] is None:
            self.execution_summary["end_time"] = datetime.now()

        if self.execution_summary["start_time"]:
            self.execution_summary["total_time"] = (
                self.execution_summary["end_time"]
                - self.execution_summary["start_time"]
            ).total_seconds()

        self.execution_summary["final_dataset_shape"] = df.shape
        self.execution_summary["features_created"] = df.shape[1] - initial_feature_count

        # Count actual selected features (excluding ID columns)
        id_columns = [
            "date",
            "store_id",
            "sku_id",
            "category",
            "brand",
            "subcategory",
            "supplier_id",
        ]
        self.execution_summary["features_selected"] = len(
            [col for col in df.columns if col not in id_columns and col != "units_sold"]
        )

        # Save final results - ensure directory exists
        final_output = self.config["output_dir"] / "final_selected_features.parquet"
        self.config["output_dir"].mkdir(parents=True, exist_ok=True)

        try:
            df.to_parquet(final_output, index=False)
            self.logger.info(f" Successfully saved final features to: {final_output}")
        except Exception as e:
            self.logger.error(f" Failed to save final features: {e}")
            # Try saving to alternative location
            alt_output = (
                self.config["output_dir"]
                / f"final_selected_features_backup_{int(time.time())}.parquet"
            )
            try:
                df.to_parquet(alt_output, index=False)
                self.logger.warning(f" Saved to backup location: {alt_output}")
            except Exception as backup_error:
                self.logger.error(f" Backup save also failed: {backup_error}")
                raise

        # Save execution summary
        summary_path = self.config["output_dir"] / "pipeline_execution_summary.json"
        with open(summary_path, "w", encoding="utf-8") as f:
            json.dump(self.execution_summary, f, indent=2, default=str)

        # Log final summary
        self.logger.info(" PIPELINE EXECUTION SUMMARY:")
        self.logger.info(
            f"   Total time: {self.execution_summary['total_time']:.2f} seconds"
        )
        self.logger.info(
            f"   Workstreams: {self.execution_summary['successful_workstreams']}/{self.execution_summary['total_workstreams']} successful"
        )
        self.logger.info(
            f"   Features created: {self.execution_summary['features_created']}"
        )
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
        stage2_workstreams = []  # Parallel: WS2, WS3, WS4, WS5, WS7
        stage3_workstreams = []  # Sequential: WS6 (Feature Selection)

        for ws in self.workstreams:
            ws_class_name = ws.__class__.__name__
            ws_name = ws.name if hasattr(ws, "name") else ws_class_name

            # Group by workstream name or class name
            if "WS1" in ws_name or "Temporal" in ws_class_name:
                stage1_workstreams.append(ws)
            elif any(
                x in ws_name or x in ws_class_name
                for x in [
                    "WS2",
                    "WS3",
                    "WS4",
                    "WS5",
                    "WS7",
                    "WS8",
                    "Aggregated",
                    "Exogenous",
                    "Promotional",
                    "Interaction",
                    "Uncertainty",
                    "Advanced",
                ]
            ):
                stage2_workstreams.append(ws)
            elif "WS6" in ws_name or "Selection" in ws_class_name:
                stage3_workstreams.append(ws)

        # Stage 1: Sequential execution (WS1 Temporal)
        if stage1_workstreams:
            self.logger.info(" Stage 1: Sequential Execution (Foundation)")
            current_df = self._execute_sequential_workstreams(
                stage1_workstreams, current_df
            )
            gc.collect()  # Free memory after Stage 1

        # Stage 2: Parallel execution (WS2, WS3, WS4, WS5)
        if stage2_workstreams:
            self.logger.info(" Stage 2: Parallel Execution (4 workstreams)")
            current_df = self._execute_parallel_stage(stage2_workstreams, current_df)
            gc.collect()  # Free memory after Stage 2

        # Stage 3: Sequential execution (WS6 Feature Selection)
        if stage3_workstreams:
            self.logger.info(" Stage 3: Sequential Execution (Final Selection)")
            current_df = self._execute_sequential_workstreams(
                stage3_workstreams, current_df
            )
            gc.collect()  # Free memory after Stage 3

        return current_df

    def _execute_sequential_workstreams(
        self, workstreams: List[BaseWorkstream], df: pd.DataFrame
    ) -> pd.DataFrame:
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
                if self.config["validate_each_step"]:
                    validation_result = workstream.validate(current_df)
                    if not validation_result.get("passed", True):
                        self.logger.warning(f"Validation warnings in {workstream.name}")

                # Update summary
                self.execution_summary["workstreams_executed"].append(workstream.name)
                self.execution_summary["successful_workstreams"] += 1
                self.execution_summary["features_created"] += len(
                    workstream.created_features
                )

                self.logger.info(
                    f" {workstream.name} completed in {execution_time:.2f}s"
                )
                self.logger.info(
                    f"   Created {len(workstream.created_features)} features"
                )

            except Exception as e:
                self.logger.error(f" {workstream.name} failed: {e}")
                if not self.config.get("error_recovery", True):
                    raise
                self.logger.warning("Continuing with error recovery enabled")

        return current_df


# Command line interface
def main():
    """Command line interface for the feature engineering pipeline."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Feature Engineering Pipeline Orchestrator"
    )
    parser.add_argument(
        "--input",
        "-i",
        default="data/2_cleaned/fmcg_sales_3years_1M_cleaned.parquet",
        help="Input data path",
    )
    parser.add_argument(
        "--output", "-o", default="data/3_features", help="Output directory"
    )
    parser.add_argument(
        "--target-features",
        "-n",
        type=int,
        default=50,
        help="Target number of features for selection",
    )
    parser.add_argument(
        "--target-column", "-t", default="units_sold", help="Target column name"
    )
    parser.add_argument(
        "--save-intermediates",
        action="store_true",
        default=True,
        help="Save intermediate results",
    )
    parser.add_argument(
        "--no-validation", action="store_true", help="Skip validation steps"
    )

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
        "save_intermediates": args.save_intermediates,
        "validate_each_step": not args.no_validation,
        "error_recovery": True,
        "feature_selection_target": args.target_features,
        "output_dir": Path(args.output),
        "target_column": args.target_column,
    }

    # Run pipeline
    try:
        pipeline = FeatureEngineeringPipeline(config)
        result_df = pipeline.run_complete_pipeline(df)

        print("\n Pipeline completed successfully!")
        print(
            f"Final shape: {result_df.shape[0]:,} rows × {result_df.shape[1]} columns"
        )
        return 0

    except Exception as e:
        print(f" Pipeline failed: {e}")
        import traceback

        traceback.print_exc()
        return 1


if __name__ == "__main__":
    exit(main())
