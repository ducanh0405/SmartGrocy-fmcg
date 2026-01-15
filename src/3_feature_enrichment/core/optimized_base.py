#!/usr/bin/env python3
"""
OPTIMIZED BASE WORKSTREAM - PRODUCTION READY
===========================================

Base class with 12-core parallel processing, 20GB RAM optimization,
GPU acceleration, memory monitoring, and adaptive chunking.

PERFORMANCE FEATURES:
- 12-core parallel processing from production config
- 20GB RAM optimization with memory monitoring
- GPU acceleration for compatible operations
- Adaptive chunking for large datasets
- System resource auto-detection
- Comprehensive performance logging
"""

import gc
import time
import warnings
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd
import psutil

warnings.filterwarnings("ignore")


class OptimizedBaseWorkstream:
    """
    Optimized base workstream with production-ready performance features.

    PERFORMANCE CONFIGURATION:
    - 12-core parallel processing (from production config)
    - 20GB RAM optimization with monitoring
    - GPU acceleration for compatible operations
    - Adaptive chunking for memory efficiency
    - System resource auto-detection
    """

    def __init__(
        self,
        name: str,
        priority: int,
        description: str,
        config: Optional[Dict[str, Any]] = None,
    ):
        """
        Initialize optimized workstream with performance configuration.

        Args:
            name: Workstream name
            priority: Execution priority
            description: Workstream description
            config: Pipeline configuration (auto-loaded if None)
        """
        self.name = name
        self.priority = priority
        self.description = description
        self.created_features: List[str] = []
        self.execution_time = 0.0
        self.start_time: Optional[datetime] = None

        # Load and apply performance configuration
        self.config = config or self._load_config()
        self._init_performance_config()
        self._detect_system_resources()
        self._init_gpu_support()

        # Performance monitoring
        self.performance_metrics = {
            "cpu_usage": [],
            "memory_usage": [],
            "execution_phases": [],
            "chunking_used": False,
            "parallel_jobs_used": 0,
        }

    def _load_config(self) -> Dict[str, Any]:
        """Load configuration for optimized performance."""
        # If config is already a FMCGConfig object, don't reload
        if hasattr(self.config, "pipeline"):
            self._log("Using provided FMCGConfig object")
            return self.config

        try:
            # Try production config first
            import yaml

            config_paths = [
                "configs/production_config.yaml",
                "configs/pipeline_config.yaml",
                "configs/development_config.yaml",
            ]

            for path in config_paths:
                if Path(path).exists():
                    with open(path, "r") as f:
                        config = yaml.safe_load(f)
                    self._log(f"Loaded production config from {path}")
                    return config
        except Exception as e:
            self._log(f"Warning: Could not load config, using defaults: {e}", "WARNING")

        # Default production config
        return {
            "pipeline": {
                "n_jobs": 12,  # Production 12-core config
                "max_memory_gb": 20.0,  # Production 20GB RAM
                "chunk_size": 1000000,
                "environment": "production",
            },
            "features": {
                "max_features": 150,
                "correlation_threshold": 0.05,
                "variance_threshold": 0.01,
            },
            "model": {"random_state": 42},
        }

    def _init_performance_config(self) -> None:
        """Initialize performance configuration from loaded config."""
        # Handle both dict and FMCGConfig objects
        if hasattr(self.config, "pipeline"):
            # FMCGConfig object
            pipeline_config = self.config.pipeline
            # features_config not used but available if needed: getattr(self.config, "features", None)
            model_config = getattr(self.config, "model", None)
        else:
            # Dict config
            # features_config = self.config.get("features", {})
            pipeline_config = self.config.get("pipeline", {})
            model_config = self.config.get("model", {})

        # Handle both FMCGConfig and dict objects
        if hasattr(pipeline_config, "n_jobs"):
            # FMCGConfig pipeline object
            n_jobs = getattr(pipeline_config, "n_jobs", 12)
            max_memory_gb = getattr(pipeline_config, "max_memory_gb", 20.0)
            chunk_size = getattr(pipeline_config, "chunk_size", 1000000)
            environment = getattr(pipeline_config, "environment", "production")
            random_state = (
                getattr(model_config, "random_state", 42) if model_config else 42
            )
        else:
            # Dict pipeline config
            n_jobs = pipeline_config.get("n_jobs", 12)
            max_memory_gb = pipeline_config.get("max_memory_gb", 20.0)
            chunk_size = pipeline_config.get("chunk_size", 1000000)
            environment = pipeline_config.get("environment", "production")
            random_state = (
                model_config.get("random_state", 42)
                if isinstance(model_config, dict)
                else 42
            )

        self.performance_config = {
            "n_jobs": n_jobs,  # Production 12 cores
            "max_memory_gb": max_memory_gb,  # Production 20GB
            "chunk_size": chunk_size,
            "random_state": random_state,
            "environment": environment,
            "use_gpu": False,  # Will be updated by GPU detection
            "memory_efficient_mode": max_memory_gb < 16.0,
        }

        self._log(
            f" Performance config initialized: {self.performance_config['n_jobs']} cores, "
            f"{self.performance_config['max_memory_gb']:.1f}GB RAM, "
            f"{'GPU-enabled' if self.performance_config['use_gpu'] else 'CPU-only'}"
        )

    def _detect_system_resources(self) -> None:
        """Detect and optimize for available system resources."""
        try:
            # CPU detection and optimization
            cpu_count = psutil.cpu_count(logical=True)
            physical_cpu_count = psutil.cpu_count(logical=False)
            total_memory_gb = psutil.virtual_memory().total / (1024**3)

            # Adjust n_jobs based on system capabilities and config
            config_n_jobs = self.performance_config["n_jobs"]
            if config_n_jobs == -1:
                # Use 80% of available CPUs for production workload
                self.performance_config["n_jobs"] = max(
                    1, int(physical_cpu_count * 0.8)
                )
            else:
                # Respect config but don't exceed physical cores
                self.performance_config["n_jobs"] = min(
                    config_n_jobs, physical_cpu_count
                )

            # Memory optimization
            config_memory = self.performance_config["max_memory_gb"]
            self.performance_config["max_memory_gb"] = min(
                config_memory, total_memory_gb * 0.85
            )

            # Adaptive chunking based on memory
            if total_memory_gb < 16.0:
                self.performance_config["chunk_size"] = (
                    500000  # Smaller chunks for low memory
                )
                self.performance_config["memory_efficient_mode"] = True

            self._log(
                f" System Resources: {physical_cpu_count} physical CPUs, "
                f"{total_memory_gb:.1f}GB RAM total"
            )
            self._log(
                f"  Optimized config: {self.performance_config['n_jobs']} parallel jobs, "
                f"{self.performance_config['max_memory_gb']:.1f}GB RAM limit"
            )

        except Exception as e:
            self._log(f"Warning: Could not detect system resources: {e}", "WARNING")
            # Fallback to conservative defaults
            self.performance_config.update(
                {
                    "n_jobs": min(4, self.performance_config["n_jobs"]),
                    "max_memory_gb": 8.0,
                    "memory_efficient_mode": True,
                }
            )

    def _init_gpu_support(self) -> None:
        """Initialize GPU support for accelerated computing."""
        try:
            # Check for CUDA
            import subprocess

            result = subprocess.run(
                ["nvidia-smi"], capture_output=True, text=True, timeout=5
            )
            if result.returncode == 0:
                self.performance_config["use_gpu"] = True
                self._log(" NVIDIA GPU detected - CUDA available")
                return
        except (
            subprocess.SubprocessError,
            FileNotFoundError,
            subprocess.TimeoutExpired,
        ):
            pass

        try:
            # Check for LightGBM GPU support
            import lightgbm as lgb

            # Test GPU initialization (lightweight)
            test_model = lgb.LGBMRegressor(device="gpu", n_estimators=1, verbosity=-1)
            test_model.fit([[1, 2], [3, 4]], [1, 2])
            self.performance_config["use_gpu"] = True
            self._log(" LightGBM GPU support confirmed")
            return
        except Exception:
            pass

        try:
            # Check for Intel GPU (integrated graphics)
            import subprocess

            result = subprocess.run(
                ["dxdiag", "/t", "dxdiag_output.txt"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            if "Intel" in result.stdout and "Graphics" in result.stdout:
                self.performance_config["use_gpu"] = True
                self._log(" Intel integrated GPU detected")
                return
        except:
            pass

        self.performance_config["use_gpu"] = False
        self._log(" Using CPU-only processing (GPU not available or not supported)")

    def _log(self, message: str, level: str = "INFO") -> None:
        """Enhanced logging with performance metrics."""
        timestamp = datetime.now().strftime("%H:%M:%S")

        # Add performance info for key operations
        if "completed" in message.lower() or "started" in message.lower():
            memory_info = self._get_memory_info()
            message += (
                f" [RAM: {memory_info['used_gb']:.1f}/{memory_info['total_gb']:.1f}GB]"
            )

        print(f"[{timestamp}] {self.name} [{level}] {message}")

    def _get_memory_info(self) -> Dict[str, float]:
        """Get current memory usage information."""
        try:
            memory = psutil.virtual_memory()
            return {
                "total_gb": memory.total / (1024**3),
                "used_gb": memory.used / (1024**3),
                "available_gb": memory.available / (1024**3),
                "percent_used": memory.percent,
            }
        except Exception:
            return {"total_gb": 0, "used_gb": 0, "available_gb": 0, "percent_used": 0}

    def _should_use_chunking(
        self, df: pd.DataFrame, operation_memory_multiplier: float = 2.0
    ) -> bool:
        """Determine if chunked processing should be used."""
        if len(df) < self.performance_config["chunk_size"] // 2:
            return False

        # Estimate memory usage for the operation
        estimated_memory_mb = (
            df.shape[0] * df.shape[1] * 8 * operation_memory_multiplier
        ) / (1024 * 1024)
        max_memory_mb = (
            self.performance_config["max_memory_gb"] * 1024 * 0.7
        )  # 70% threshold

        should_chunk = estimated_memory_mb > max_memory_mb
        if should_chunk:
            self.performance_metrics["chunking_used"] = True
            self._log(
                f" Chunking enabled: estimated {estimated_memory_mb:.1f}MB > {max_memory_mb:.1f}MB limit"
            )

        return should_chunk

    def _process_in_chunks(
        self, df: pd.DataFrame, process_func, chunk_size: Optional[int] = None, **kwargs
    ) -> pd.DataFrame:
        """Process dataframe in chunks for memory efficiency."""
        if chunk_size is None:
            chunk_size = self.performance_config["chunk_size"]

        self._log(f" Processing in chunks of {chunk_size:,} rows")
        chunks = []

        for i in range(0, len(df), chunk_size):
            end_idx = min(i + chunk_size, len(df))
            chunk_df = df.iloc[i:end_idx].copy()

            self._log(
                f"Processing chunk {i // chunk_size + 1}/{(len(df) + chunk_size - 1) // chunk_size}: "
                f"rows {i:,}-{end_idx:,}"
            )

            # Process chunk
            processed_chunk = process_func(chunk_df, **kwargs)
            chunks.append(processed_chunk)

            # Memory cleanup
            gc.collect()

        # Combine results
        result_df = pd.concat(chunks, ignore_index=True)
        self._log(f" Combined {len(chunks)} chunks into final result")

        return result_df

    def _parallel_process(
        self,
        items: List[Any],
        process_func,
        max_workers: Optional[int] = None,
        desc: str = "Processing",
    ) -> List[Any]:
        """Execute function in parallel using thread pool."""
        if max_workers is None:
            max_workers = self.performance_config["n_jobs"]

        self.performance_metrics["parallel_jobs_used"] = max_workers

        if max_workers <= 1 or len(items) <= 1:
            # Sequential processing
            results = []
            for i, item in enumerate(items):
                self._log(f"{desc}: {i + 1}/{len(items)}")
                results.append(process_func(item))
            return results

        # Parallel processing
        self._log(f" {desc} with {max_workers} parallel workers")

        results = []
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_item = {
                executor.submit(process_func, item): item for item in items
            }

            for i, future in enumerate(as_completed(future_to_item)):
                try:
                    result = future.result()
                    results.append(result)
                    self._log(f"{desc}: {i + 1}/{len(items)} completed")
                except Exception as exc:
                    self._log(f" {desc} failed: {exc}", "ERROR")
                    raise

        return results

    def _monitor_performance(self, phase_name: str) -> None:
        """Monitor and record performance metrics for a phase."""
        memory_info = self._get_memory_info()
        cpu_percent = psutil.cpu_percent(interval=0.1)

        phase_metric = {
            "phase": phase_name,
            "timestamp": datetime.now().isoformat(),
            "memory_used_gb": memory_info["used_gb"],
            "memory_percent": memory_info["percent_used"],
            "cpu_percent": cpu_percent,
        }

        self.performance_metrics["execution_phases"].append(phase_metric)
        self.performance_metrics["memory_usage"].append(memory_info["used_gb"])
        self.performance_metrics["cpu_usage"].append(cpu_percent)

    def execute_optimized(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Execute workstream with full performance optimization.

        This is the main entry point that should be implemented by subclasses.
        """
        self.start_time = datetime.now()
        self._monitor_performance("start")

        self._log(f" Starting optimized {self.name} execution")
        self._log(f"Input: {df.shape[0]:,} rows × {df.shape[1]} columns")

        try:
            # Main processing logic (to be implemented by subclasses)
            result_df = self._execute_core(df)

            self.execution_time = (datetime.now() - self.start_time).total_seconds()
            self._monitor_performance("end")

            self._log(f" {self.name} completed successfully")
            self._log(f"⏱  Total execution time: {self.execution_time:.2f} seconds")
            self._log(f" Created {len(self.created_features)} features")
            self._log(
                f" Output: {result_df.shape[0]:,} rows × {result_df.shape[1]} columns"
            )

            return result_df

        except Exception as e:
            self._log(f" {self.name} failed: {e}", "ERROR")
            raise

    def _execute_core(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Core execution logic to be implemented by subclasses.

        Args:
            df: Input dataframe

        Returns:
            Processed dataframe with new features
        """
        raise NotImplementedError("Subclasses must implement _execute_core method")

    def validate_optimized(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Enhanced validation with performance metrics."""
        self._log(" Running optimized validation...")

        validation_start = time.time()
        validation_result = self.validate(df)
        validation_time = time.time() - validation_start

        # Add performance info to validation result
        validation_result["performance_metrics"] = {
            "validation_time_seconds": validation_time,
            "features_created": len(self.created_features),
            "execution_time_seconds": self.execution_time,
            "performance_config": self.performance_config,
            "system_resources": self._get_memory_info(),
        }

        status = validation_result.get("overall_status", "unknown")
        status_emoji = "" if status == "pass" else "" if status == "warning" else ""

        self._log(f"{status_emoji} Validation completed: {status}")

        return validation_result

    def validate(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Validate created features - to be implemented by subclasses."""
        raise NotImplementedError("Subclasses must implement validate method")

    def get_performance_report(self) -> Dict[str, Any]:
        """Generate comprehensive performance report."""
        return {
            "workstream_name": self.name,
            "execution_time_seconds": self.execution_time,
            "performance_config": self.performance_config,
            "performance_metrics": self.performance_metrics,
            "system_info": {
                "cpu_count": psutil.cpu_count(logical=True),
                "cpu_physical": psutil.cpu_count(logical=False),
                "memory_total_gb": psutil.virtual_memory().total / (1024**3),
                "memory_available_gb": psutil.virtual_memory().available / (1024**3),
            },
            "features_created": len(self.created_features),
            "created_features_list": self.created_features,
            "timestamp": datetime.now().isoformat(),
        }
