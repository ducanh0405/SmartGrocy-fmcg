"""
System Monitor for Production Pipeline
=====================================

Real-time system resource monitoring for production pipelines.
Tracks CPU, memory, disk usage with alerting capabilities.
"""

import logging
import platform
import threading
import time
from datetime import datetime
from typing import Any, Dict

import psutil

logger = logging.getLogger(__name__)


class SystemMonitor:
    """
    Production system resource monitor.

    Features:
    - Real-time CPU, memory, disk monitoring
    - Resource usage history
    - Alert thresholds
    - System information gathering
    """

    def __init__(
        self, memory_threshold_gb: float = 18.0, cpu_threshold_percent: float = 90.0
    ):
        self.memory_threshold_gb = memory_threshold_gb
        self.cpu_threshold_percent = cpu_threshold_percent

        # Monitoring history
        self.monitoring_active = False
        self.cpu_history = []
        self.memory_history = []
        self.disk_history = []

        # System info (cached)
        self._system_info = None

    def get_system_info(self) -> Dict[str, Any]:
        """Get comprehensive system information."""
        if self._system_info is None:
            self._system_info = self._collect_system_info()

        return self._system_info

    def get_metrics(self) -> Dict[str, Any]:
        """Get current system metrics."""
        return {
            "cpu_percent": psutil.cpu_percent(interval=1),
            "cpu_count": psutil.cpu_count(logical=True),
            "cpu_physical": psutil.cpu_count(logical=False),
            "memory_used_gb": psutil.virtual_memory().used / (1024**3),
            "memory_available_gb": psutil.virtual_memory().available / (1024**3),
            "memory_total_gb": psutil.virtual_memory().total / (1024**3),
            "memory_percent": psutil.virtual_memory().percent,
            "disk_used_gb": psutil.disk_usage("/").used / (1024**3),
            "disk_free_gb": psutil.disk_usage("/").free / (1024**3),
            "disk_total_gb": psutil.disk_usage("/").total / (1024**3),
            "disk_percent": psutil.disk_usage("/").percent,
            "timestamp": datetime.now().isoformat(),
        }

    def _collect_system_info(self) -> Dict[str, Any]:
        """Collect detailed system information."""
        try:
            info = {
                "platform": platform.platform(),
                "platform_system": platform.system(),
                "platform_release": platform.release(),
                "platform_version": platform.version(),
                "architecture": platform.architecture(),
                "processor": platform.processor(),
                "cpu_count": psutil.cpu_count(logical=True),
                "cpu_physical": psutil.cpu_count(logical=False),
                "memory_total_gb": psutil.virtual_memory().total / (1024**3),
                "memory_available_gb": psutil.virtual_memory().available / (1024**3),
                "disk_total_gb": psutil.disk_usage("/").total / (1024**3),
                "disk_free_gb": psutil.disk_usage("/").free / (1024**3),
                "python_version": platform.python_version(),
                "boot_time": datetime.fromtimestamp(psutil.boot_time()).isoformat(),
            }

            # Try to get CPU info
            try:
                import cpuinfo

                cpu_info = cpuinfo.get_cpu_info()
                info["cpu_brand"] = cpu_info.get("brand_raw", "Unknown")
                info["cpu_frequency"] = (
                    cpu_info.get("hz_actual", [0])[0] / 1e9
                    if cpu_info.get("hz_actual")
                    else 0
                )
            except ImportError:
                info["cpu_brand"] = platform.processor()
                info["cpu_frequency"] = 0.0

            return info

        except Exception as e:
            logger.warning(f"Could not collect system info: {e}")
            return {
                "platform": platform.platform(),
                "cpu_count": psutil.cpu_count(logical=True),
                "memory_total_gb": psutil.virtual_memory().total / (1024**3),
                "error": str(e),
            }

    def start_monitoring(self, interval_seconds: int = 10):
        """Start background monitoring."""
        if self.monitoring_active:
            return

        self.monitoring_active = True
        self.monitor_thread = threading.Thread(
            target=self._monitoring_loop, args=(interval_seconds,), daemon=True
        )
        self.monitor_thread.start()
        logger.info("System monitoring started")

    def stop_monitoring(self):
        """Stop background monitoring."""
        self.monitoring_active = False
        if hasattr(self, "monitor_thread"):
            self.monitor_thread.join(timeout=5)
        logger.info("System monitoring stopped")

    def _monitoring_loop(self, interval_seconds: int):
        """Background monitoring loop."""
        while self.monitoring_active:
            try:
                metrics = self.get_metrics()

                # Store in history
                self.cpu_history.append(metrics["cpu_percent"])
                self.memory_history.append(metrics["memory_used_gb"])
                self.disk_history.append(metrics["disk_percent"])

                # Keep only recent history (last 100 readings)
                max_history = 100
                if len(self.cpu_history) > max_history:
                    self.cpu_history = self.cpu_history[-max_history:]
                    self.memory_history = self.memory_history[-max_history:]
                    self.disk_history = self.disk_history[-max_history:]

                # Check thresholds and log warnings
                if metrics["memory_used_gb"] > self.memory_threshold_gb:
                    logger.warning(".2f")
                if metrics["cpu_percent"] > self.cpu_threshold_percent:
                    logger.warning(".1f")
            except Exception as e:
                logger.error(f"Monitoring error: {e}")

            time.sleep(interval_seconds)

    def get_monitoring_summary(self) -> Dict[str, Any]:
        """Get monitoring summary statistics."""
        if not self.cpu_history:
            return {"error": "No monitoring data available"}

        return {
            "cpu_avg": sum(self.cpu_history) / len(self.cpu_history),
            "cpu_max": max(self.cpu_history),
            "cpu_min": min(self.cpu_history),
            "memory_avg_gb": sum(self.memory_history) / len(self.memory_history),
            "memory_max_gb": max(self.memory_history),
            "memory_min_gb": min(self.memory_history),
            "disk_avg_percent": sum(self.disk_history) / len(self.disk_history),
            "disk_max_percent": max(self.disk_history),
            "monitoring_points": len(self.cpu_history),
            "last_updated": datetime.now().isoformat(),
        }

    def check_resource_health(self) -> Dict[str, str]:
        """Check overall resource health status."""
        metrics = self.get_metrics()

        health_status = {}

        # Memory health
        memory_ratio = metrics["memory_used_gb"] / metrics["memory_total_gb"]
        if memory_ratio > 0.9:
            health_status["memory"] = "critical"
        elif memory_ratio > 0.8:
            health_status["memory"] = "warning"
        else:
            health_status["memory"] = "healthy"

        # CPU health
        if metrics["cpu_percent"] > 95:
            health_status["cpu"] = "critical"
        elif metrics["cpu_percent"] > 85:
            health_status["cpu"] = "warning"
        else:
            health_status["cpu"] = "healthy"

        # Disk health
        if metrics["disk_percent"] > 95:
            health_status["disk"] = "critical"
        elif metrics["disk_percent"] > 90:
            health_status["disk"] = "warning"
        else:
            health_status["disk"] = "healthy"

        return health_status
