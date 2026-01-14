"""
Advanced Parallel Processing System
====================================

High-performance parallel processing system optimized for 20GB RAM and 12 CPU cores.
Provides intelligent resource management, adaptive batching, and memory monitoring.

Features:
- Intelligent CPU core allocation
- Adaptive memory management
- Process-based parallelism for CPU-intensive tasks
- Thread-based parallelism for I/O tasks
- Resource monitoring and auto-scaling
- Emergency memory cleanup
- Performance profiling

Usage:
    from src.core.advanced_parallel import AdvancedParallelProcessor

    processor = AdvancedParallelProcessor(max_memory_gb=18.0, max_cores=12)
    results = processor.execute_parallel(functions, data_chunks)
"""

import gc
import logging
import threading
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from enum import Enum
from typing import Any, Callable, Dict, List, Optional

import numpy as np
import pandas as pd
import psutil

logger = logging.getLogger(__name__)


class ParallelMode(Enum):
    """Parallel execution modes."""

    PROCESS = "process"  # CPU-intensive tasks
    THREAD = "thread"  # I/O-intensive tasks
    AUTO = "auto"  # Automatic selection


class ResourceMonitor:
    """Real-time resource monitoring."""

    def __init__(
        self, memory_threshold_gb: float = 18.0, cpu_threshold_percent: float = 90.0
    ):
        self.memory_threshold_gb = memory_threshold_gb
        self.cpu_threshold_percent = cpu_threshold_percent
        self.monitoring_active = False
        self.monitor_thread = None
        self.memory_usage_history = []
        self.cpu_usage_history = []

    def start_monitoring(self):
        """Start resource monitoring thread."""
        self.monitoring_active = True
        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()
        logger.info("Resource monitoring started")

    def stop_monitoring(self):
        """Stop resource monitoring."""
        self.monitoring_active = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=1.0)
        logger.info("Resource monitoring stopped")

    def _monitor_loop(self):
        """Continuous monitoring loop."""
        while self.monitoring_active:
            try:
                memory = psutil.virtual_memory()
                memory_used_gb = (memory.total - memory.available) / (1024**3)
                cpu_percent = psutil.cpu_percent(interval=1)

                self.memory_usage_history.append(memory_used_gb)
                self.cpu_usage_history.append(cpu_percent)

                # Emergency memory cleanup if threshold exceeded
                if memory_used_gb > self.memory_threshold_gb:
                    logger.warning(".2f")
                    gc.collect()

                # Keep only recent history
                if len(self.memory_usage_history) > 100:
                    self.memory_usage_history = self.memory_usage_history[-50:]
                    self.cpu_usage_history = self.cpu_usage_history[-50:]

            except Exception as e:
                logger.error(f"Monitoring error: {e}")

            time.sleep(2)  # Monitor every 2 seconds

    def get_resource_status(self) -> Dict[str, Any]:
        """Get current resource status."""
        memory = psutil.virtual_memory()
        return {
            "memory_used_gb": (memory.total - memory.available) / (1024**3),
            "memory_available_gb": memory.available / (1024**3),
            "memory_percent": memory.percent,
            "cpu_percent": psutil.cpu_percent(interval=0.1),
            "cpu_count": psutil.cpu_count(logical=True),
            "cpu_physical": psutil.cpu_count(logical=False),
        }


@dataclass
class ParallelConfig:
    """Configuration for parallel processing."""

    mode: ParallelMode = ParallelMode.AUTO
    max_workers: int = 12
    max_memory_gb: float = 18.0
    chunk_size: int = 100000
    adaptive_batching: bool = True
    memory_monitoring: bool = True
    emergency_gc: bool = True
    timeout_seconds: int = 3600
    retry_failed: bool = True
    max_retries: int = 3


class AdvancedParallelProcessor:
    """
    Advanced parallel processing system with intelligent resource management.

    Optimized for 20GB RAM and 12 CPU cores with adaptive batching and
    real-time resource monitoring.
    """

    def __init__(self, config: Optional[ParallelConfig] = None):
        self.config = config or ParallelConfig()
        self.resource_monitor = ResourceMonitor(
            memory_threshold_gb=self.config.max_memory_gb,
            cpu_threshold_percent=85.0,  # Conservative threshold
        )
        self.performance_stats = {
            "total_tasks": 0,
            "successful_tasks": 0,
            "failed_tasks": 0,
            "total_time": 0.0,
            "avg_task_time": 0.0,
            "memory_peak_gb": 0.0,
            "cpu_avg_percent": 0.0,
        }

        # Start monitoring
        if self.config.memory_monitoring:
            self.resource_monitor.start_monitoring()

    def __del__(self):
        """Cleanup on destruction."""
        if hasattr(self, "resource_monitor"):
            self.resource_monitor.stop_monitoring()

    def execute_parallel(
        self,
        functions: List[Callable],
        data_chunks: List[Any],
        mode: Optional[ParallelMode] = None,
    ) -> List[Any]:
        """
        Execute functions in parallel with intelligent resource management.

        Args:
            functions: List of functions to execute
            data_chunks: List of data chunks for each function
            mode: Parallel execution mode (auto-detect if None)

        Returns:
            List of results in original order
        """
        if len(functions) != len(data_chunks):
            raise ValueError("Functions and data_chunks must have same length")

        if not functions:
            return []

        # Auto-detect execution mode
        execution_mode = mode or self._detect_optimal_mode(functions[0])

        # Adaptive worker count based on resource availability
        optimal_workers = self._calculate_optimal_workers(execution_mode)

        logger.info(
            f" Executing {len(functions)} tasks in {execution_mode.value} mode with {optimal_workers} workers"
        )

        start_time = time.time()
        results = [None] * len(functions)
        task_futures = {}

        try:
            # Create appropriate executor
            executor_class = (
                ProcessPoolExecutor
                if execution_mode == ParallelMode.PROCESS
                else ThreadPoolExecutor
            )

            with executor_class(max_workers=optimal_workers) as executor:
                # Submit all tasks
                for i, (func, data) in enumerate(zip(functions, data_chunks, strict=False)):
                    future = executor.submit(
                        self._execute_task_with_retry, func, data, i
                    )
                    task_futures[future] = i

                # Collect results as they complete
                for future in as_completed(task_futures):
                    task_idx = task_futures[future]
                    try:
                        result = future.result(timeout=self.config.timeout_seconds)
                        results[task_idx] = result
                        self.performance_stats["successful_tasks"] += 1
                    except Exception as e:
                        logger.error(f"Task {task_idx} failed: {e}")
                        results[task_idx] = None
                        self.performance_stats["failed_tasks"] += 1

        except Exception as e:
            logger.error(f"Parallel execution failed: {e}")
            raise

        # Update performance stats
        total_time = time.time() - start_time
        self.performance_stats["total_tasks"] = len(functions)
        self.performance_stats["total_time"] = total_time
        self.performance_stats["avg_task_time"] = total_time / len(functions)

        # Resource usage stats
        if self.resource_monitor.memory_usage_history:
            self.performance_stats["memory_peak_gb"] = max(
                self.resource_monitor.memory_usage_history
            )
        if self.resource_monitor.cpu_usage_history:
            self.performance_stats["cpu_avg_percent"] = np.mean(
                self.resource_monitor.cpu_usage_history
            )

        logger.info(f" Parallel execution completed in {total_time:.2f}s")
        logger.info(
            f" Performance: {self.performance_stats['successful_tasks']}/{self.performance_stats['total_tasks']} tasks successful"
        )

        return results

    def _execute_task_with_retry(self, func: Callable, data: Any, task_id: int) -> Any:
        """Execute task with retry logic."""
        last_exception = None

        for attempt in range(self.config.max_retries + 1):
            try:
                # Memory check before execution
                if self.config.emergency_gc:
                    status = self.resource_monitor.get_resource_status()
                    if status["memory_used_gb"] > self.config.max_memory_gb * 0.9:
                        gc.collect()

                result = func(data)
                return result

            except Exception as e:
                last_exception = e
                if attempt < self.config.max_retries:
                    logger.warning(
                        f"Task {task_id} attempt {attempt + 1} failed, retrying: {e}"
                    )
                    time.sleep(1 * (attempt + 1))  # Exponential backoff
                else:
                    logger.error(
                        f"Task {task_id} failed after {self.config.max_retries + 1} attempts: {e}"
                    )

        raise last_exception

    def _detect_optimal_mode(self, sample_function: Callable) -> ParallelMode:
        """Auto-detect optimal execution mode based on function characteristics."""
        # Simple heuristic: if function likely does CPU-intensive work, use processes
        func_name = getattr(sample_function, "__name__", str(sample_function))
        func_module = getattr(sample_function, "__module__", "")

        # CPU-intensive indicators
        cpu_indicators = ["numpy", "pandas", "sklearn", "math", "scipy", "numba"]
        io_indicators = ["requests", "urllib", "http", "file", "path", "os", "shutil"]

        if any(
            indicator in func_module.lower() or indicator in func_name.lower()
            for indicator in cpu_indicators
        ):
            return ParallelMode.PROCESS
        elif any(
            indicator in func_module.lower() or indicator in func_name.lower()
            for indicator in io_indicators
        ):
            return ParallelMode.THREAD
        else:
            # Default to process for computational tasks
            return ParallelMode.PROCESS

    def _calculate_optimal_workers(self, mode: ParallelMode) -> int:
        """Calculate optimal number of workers based on resources and mode with advanced heuristics."""
        status = self.resource_monitor.get_resource_status()

        # Base calculation on CPU cores - prioritize physical cores for CPU-intensive tasks
        if mode == ParallelMode.PROCESS:
            base_workers = status["cpu_physical"] or (status["cpu_count"] // 2)
        else:
            base_workers = status["cpu_count"]  # Threads can use hyper-threading

        # Memory-based scaling with safety margins
        memory_available_ratio = (
            status["memory_available_gb"] / self.config.max_memory_gb
        )
        if memory_available_ratio > 0.9:
            memory_factor = 1.0  # Full capacity
        elif memory_available_ratio > 0.7:
            memory_factor = 0.8  # Good capacity
        elif memory_available_ratio > 0.5:
            memory_factor = 0.6  # Moderate capacity
        else:
            memory_factor = 0.4  # Low capacity

        # CPU-based scaling with utilization awareness
        current_cpu_usage = status["cpu_percent"]
        if current_cpu_usage < 30:
            cpu_factor = 1.2  # Under-utilized, can increase
        elif current_cpu_usage < 60:
            cpu_factor = 1.0  # Normal utilization
        elif current_cpu_usage < 80:
            cpu_factor = 0.8  # Moderate utilization
        else:
            cpu_factor = 0.5  # High utilization, reduce load

        # Mode-specific optimizations for MAXIMUM SPEED
        if mode == ParallelMode.PROCESS:
            # CPU-intensive processes: MAXIMIZE CPU utilization for speed
            optimal_workers = int(base_workers * cpu_factor * min(memory_factor, 0.9))
            # Target 80-90% CPU utilization for maximum throughput
            min_workers = max(1, int(base_workers * 0.8))  # Increased from 0.5
            optimal_workers = max(min_workers, optimal_workers)
            # Cap at base_workers to prevent over-subscription
            optimal_workers = min(optimal_workers, base_workers)
        else:
            # I/O-intensive threads: maximize parallelism
            optimal_workers = int(base_workers * cpu_factor * memory_factor * 1.5)

        # Apply hard limits and constraints
        optimal_workers = max(1, min(optimal_workers, self.config.max_workers))

        # Additional constraint: don't exceed 90% of available memory per worker estimate
        estimated_memory_per_worker = 0.5  # GB per worker estimate
        max_workers_by_memory = int(
            status["memory_available_gb"] / estimated_memory_per_worker * 0.9
        )
        optimal_workers = min(optimal_workers, max_workers_by_memory)

        return optimal_workers

    def get_performance_report(self) -> Dict[str, Any]:
        """Get comprehensive performance report."""
        status = self.resource_monitor.get_resource_status()

        return {
            "execution_stats": self.performance_stats.copy(),
            "resource_usage": status,
            "configuration": {
                "max_workers": self.config.max_workers,
                "max_memory_gb": self.config.max_memory_gb,
                "adaptive_batching": self.config.adaptive_batching,
                "memory_monitoring": self.config.memory_monitoring,
            },
            "recommendations": self._generate_recommendations(),
        }

    def _generate_recommendations(self) -> List[str]:
        """Generate performance optimization recommendations."""
        recommendations = []
        status = self.resource_monitor.get_resource_status()

        # Memory recommendations
        if status["memory_used_gb"] > self.config.max_memory_gb * 0.9:
            recommendations.append(
                "Consider reducing batch sizes or enabling chunked processing"
            )
        elif status["memory_used_gb"] < self.config.max_memory_gb * 0.5:
            recommendations.append(
                "Memory usage is low - consider increasing batch sizes for better performance"
            )

        # CPU recommendations
        if status["cpu_percent"] > 90:
            recommendations.append(
                "High CPU usage - consider reducing worker count or using I/O bound tasks"
            )
        elif status["cpu_percent"] < 50:
            recommendations.append(
                "CPU utilization is low - consider increasing parallel workers"
            )

        # Task performance
        if self.performance_stats["total_tasks"] > 0:
            success_rate = (
                self.performance_stats["successful_tasks"]
                / self.performance_stats["total_tasks"]
            )
            if success_rate < 0.9:
                recommendations.append(
                    "High task failure rate - review error handling and resource allocation"
                )
            elif success_rate > 0.99:
                recommendations.append(
                    "Excellent task success rate - system performing optimally"
                )

        return recommendations if recommendations else ["System performing optimally"]


def parallel_map_dataframe(
    df: pd.DataFrame,
    func: Callable,
    chunk_size: int = 100000,
    max_workers: int = 12,
    mode: ParallelMode = ParallelMode.AUTO,
) -> pd.DataFrame:
    """
    Apply function to DataFrame in parallel chunks.

    Args:
        df: Input DataFrame
        func: Function to apply to each chunk
        chunk_size: Size of each chunk
        max_workers: Maximum parallel workers
        mode: Parallel execution mode

    Returns:
        Processed DataFrame
    """
    if len(df) <= chunk_size:
        return func(df)

    # Split DataFrame into chunks
    chunks = []
    for i in range(0, len(df), chunk_size):
        chunks.append(df.iloc[i : i + chunk_size])

    # Create function list (same function for all chunks)
    functions = [func] * len(chunks)

    # Execute in parallel
    processor = AdvancedParallelProcessor(
        ParallelConfig(max_workers=max_workers, chunk_size=chunk_size)
    )

    results = processor.execute_parallel(functions, chunks, mode)

    # Combine results
    processed_chunks = [r for r in results if r is not None]
    if not processed_chunks:
        raise RuntimeError("All parallel processing tasks failed")

    return pd.concat(processed_chunks, ignore_index=True)


def parallel_apply_groupby(
    df: pd.DataFrame, groupby_cols: List[str], func: Callable, max_workers: int = 12
) -> pd.DataFrame:
    """
    Apply function to grouped DataFrame in parallel.

    Args:
        df: Input DataFrame
        groupby_cols: Columns to group by
        func: Function to apply to each group
        max_workers: Maximum parallel workers

    Returns:
        Processed DataFrame
    """
    # Get unique group combinations
    group_keys = df.groupby(groupby_cols).size().index.tolist()

    # Split groups into chunks for parallel processing
    chunk_size = max(1, len(group_keys) // max_workers)
    group_chunks = []

    for i in range(0, len(group_keys), chunk_size):
        chunk_keys = group_keys[i : i + chunk_size]
        # Filter dataframe for this chunk of groups
        mask = (
            df[groupby_cols]
            .apply(tuple, axis=1)
            .isin(set(tuple(k) for k in chunk_keys))
        )
        chunk_df = df[mask].copy()
        group_chunks.append(chunk_df)

    # Create processing functions
    def process_chunk(chunk_df):
        return chunk_df.groupby(groupby_cols).apply(func).reset_index()

    functions = [process_chunk] * len(group_chunks)

    # Execute in parallel
    processor = AdvancedParallelProcessor(
        ParallelConfig(max_workers=min(max_workers, len(group_chunks)))
    )

    results = processor.execute_parallel(functions, group_chunks)

    # Combine results
    processed_chunks = [r for r in results if r is not None]
    if not processed_chunks:
        raise RuntimeError("All parallel groupby tasks failed")

    return pd.concat(processed_chunks, ignore_index=True)
