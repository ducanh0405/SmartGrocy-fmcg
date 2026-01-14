#!/usr/bin/env python3
"""
PRODUCTION MONITORING AND ALERTING SYSTEM
==========================================

Comprehensive monitoring system for the FMCG forecasting pipeline.
Provides real-time performance tracking, alerting, and health checks.
"""

import threading
import time
import warnings
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Callable, Dict, List, Optional

import psutil

from .logging_config import get_logger

warnings.filterwarnings("ignore")


class AlertLevel(Enum):
    """Alert severity levels."""

    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class AlertType(Enum):
    """Types of alerts that can be triggered."""

    PERFORMANCE_DEGRADATION = "performance_degradation"
    MEMORY_USAGE_HIGH = "memory_usage_high"
    DATA_QUALITY_ISSUE = "data_quality_issue"
    MODEL_PERFORMANCE_DROP = "model_performance_drop"
    SYSTEM_RESOURCE_LOW = "system_resource_low"
    PIPELINE_FAILURE = "pipeline_failure"


@dataclass
class Alert:
    """Alert data structure."""

    alert_id: str
    alert_type: AlertType
    level: AlertLevel
    message: str
    timestamp: datetime
    context: Dict[str, Any] = field(default_factory=dict)
    resolved: bool = False
    resolved_at: Optional[datetime] = None


@dataclass
class PerformanceMetrics:
    """Performance metrics container."""

    timestamp: datetime
    cpu_usage: float
    memory_usage_mb: float
    memory_usage_percent: float
    disk_usage_percent: float
    network_io: Dict[str, int]
    pipeline_metrics: Dict[str, Any] = field(default_factory=dict)


class AlertManager:
    """
    Manages alerts and notifications for the pipeline.

    Provides alerting for performance issues, data quality problems,
    and system health monitoring.
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.logger = get_logger("alert_manager")
        self.config = config or {}
        self.alerts: List[Alert] = []
        self.alert_handlers: List[Callable[[Alert], None]] = []

        # Alert thresholds
        self.thresholds = {
            "max_memory_percent": self.config.get("max_memory_percent", 90.0),
            "max_cpu_percent": self.config.get("max_cpu_percent", 95.0),
            "min_disk_space_gb": self.config.get("min_disk_space_gb", 10.0),
            "performance_degradation_threshold": self.config.get(
                "performance_degradation_threshold", 0.2
            ),
            "model_performance_drop_threshold": self.config.get(
                "model_performance_drop_threshold", 0.1
            ),
        }

    def add_alert_handler(self, handler: Callable[[Alert], None]) -> None:
        """Add an alert handler (e.g., email, Slack, etc.)."""
        self.alert_handlers.append(handler)

    def create_alert(
        self,
        alert_type: AlertType,
        level: AlertLevel,
        message: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> Alert:
        """Create and dispatch an alert."""
        alert = Alert(
            alert_id=f"{alert_type.value}_{int(time.time())}",
            alert_type=alert_type,
            level=level,
            message=message,
            timestamp=datetime.now(),
            context=context or {},
        )

        self.alerts.append(alert)
        self._dispatch_alert(alert)

        self.logger.warning(
            f"Alert created: {alert.alert_type.value} - {alert.message}",
            extra={"alert_id": alert.alert_id, "alert_level": alert.level.value},
        )

        return alert

    def resolve_alert(self, alert_id: str) -> bool:
        """Mark an alert as resolved."""
        for alert in self.alerts:
            if alert.alert_id == alert_id and not alert.resolved:
                alert.resolved = True
                alert.resolved_at = datetime.now()
                self.logger.info(f"Alert resolved: {alert_id}")
                return True
        return False

    def get_active_alerts(self) -> List[Alert]:
        """Get all unresolved alerts."""
        return [alert for alert in self.alerts if not alert.resolved]

    def _dispatch_alert(self, alert: Alert) -> None:
        """Dispatch alert to all registered handlers."""
        for handler in self.alert_handlers:
            try:
                handler(alert)
            except Exception as e:
                self.logger.error(f"Alert handler failed: {e}")

    def check_system_health(self) -> Dict[str, Any]:
        """Perform comprehensive system health check."""
        health_status = {
            "timestamp": datetime.now(),
            "overall_status": "healthy",
            "checks": {},
            "alerts_triggered": [],
        }

        # Memory check
        memory = psutil.virtual_memory()
        health_status["checks"]["memory"] = {
            "usage_percent": memory.percent,
            "available_gb": memory.available / (1024**3),
        }

        if memory.percent > self.thresholds["max_memory_percent"]:
            alert = self.create_alert(
                AlertType.MEMORY_USAGE_HIGH,
                AlertLevel.WARNING,
                f"High memory usage: {memory.percent:.1f}%",
                {
                    "memory_percent": memory.percent,
                    "available_gb": memory.available / (1024**3),
                },
            )
            health_status["alerts_triggered"].append(alert.alert_id)
            health_status["overall_status"] = "warning"

        # CPU check
        cpu_percent = psutil.cpu_percent(interval=1)
        health_status["checks"]["cpu"] = {"usage_percent": cpu_percent}

        if cpu_percent > self.thresholds["max_cpu_percent"]:
            alert = self.create_alert(
                AlertType.SYSTEM_RESOURCE_LOW,
                AlertLevel.ERROR,
                f"High CPU usage: {cpu_percent:.1f}%",
                {"cpu_percent": cpu_percent},
            )
            health_status["alerts_triggered"].append(alert.alert_id)
            health_status["overall_status"] = "error"

        # Disk check
        disk = psutil.disk_usage("/")
        health_status["checks"]["disk"] = {
            "usage_percent": disk.percent,
            "free_gb": disk.free / (1024**3),
        }

        if disk.free / (1024**3) < self.thresholds["min_disk_space_gb"]:
            alert = self.create_alert(
                AlertType.SYSTEM_RESOURCE_LOW,
                AlertLevel.CRITICAL,
                f"Low disk space: {disk.free / (1024**3):.1f} GB free",
                {"free_gb": disk.free / (1024**3)},
            )
            health_status["alerts_triggered"].append(alert.alert_id)
            health_status["overall_status"] = "critical"

        return health_status


class PerformanceMonitor:
    """
    Real-time performance monitoring for the pipeline.

    Tracks CPU, memory, I/O, and custom pipeline metrics.
    Provides historical performance analysis and alerting.
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.logger = get_logger("performance_monitor")
        self.config = config or {}
        self.metrics_history: List[PerformanceMetrics] = []
        self.monitoring_active = False
        self.monitor_thread: Optional[threading.Thread] = None

        # Monitoring configuration
        self.monitoring_interval = self.config.get("monitoring_interval_seconds", 30)
        self.max_history_size = self.config.get("max_history_size", 1000)

        # Alert manager integration
        self.alert_manager = AlertManager(self.config.get("alerting", {}))

    def start_monitoring(self) -> None:
        """Start background performance monitoring."""
        if self.monitoring_active:
            return

        self.monitoring_active = True
        self.monitor_thread = threading.Thread(
            target=self._monitoring_loop, daemon=True
        )
        self.monitor_thread.start()

        self.logger.info(
            "Performance monitoring started",
            extra={"monitoring_interval": self.monitoring_interval},
        )

    def stop_monitoring(self) -> None:
        """Stop performance monitoring."""
        self.monitoring_active = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=5)

        self.logger.info("Performance monitoring stopped")

    def record_pipeline_metrics(self, operation: str, metrics: Dict[str, Any]) -> None:
        """Record custom pipeline performance metrics."""
        # Get current system metrics
        current_metrics = self._collect_system_metrics()
        current_metrics.pipeline_metrics = {
            "operation": operation,
            "custom_metrics": metrics,
        }

        self._add_metrics(current_metrics)

        # Check for performance degradation
        self._check_performance_alerts(operation, metrics)

    def get_performance_summary(self, hours: int = 1) -> Dict[str, Any]:
        """Get performance summary for the last N hours."""
        cutoff_time = datetime.now() - timedelta(hours=hours)

        recent_metrics = [m for m in self.metrics_history if m.timestamp > cutoff_time]

        if not recent_metrics:
            return {"error": "No metrics available for the specified time period"}

        summary = {
            "time_period_hours": hours,
            "sample_count": len(recent_metrics),
            "cpu_usage": {
                "mean": sum(m.cpu_usage for m in recent_metrics) / len(recent_metrics),
                "max": max(m.cpu_usage for m in recent_metrics),
                "min": min(m.cpu_usage for m in recent_metrics),
            },
            "memory_usage_mb": {
                "mean": sum(m.memory_usage_mb for m in recent_metrics)
                / len(recent_metrics),
                "max": max(m.memory_usage_mb for m in recent_metrics),
                "min": min(m.memory_usage_mb for m in recent_metrics),
            },
            "memory_usage_percent": {
                "mean": sum(m.memory_usage_percent for m in recent_metrics)
                / len(recent_metrics),
                "max": max(m.memory_usage_percent for m in recent_metrics),
            },
        }

        return summary

    def _monitoring_loop(self) -> None:
        """Background monitoring loop."""
        while self.monitoring_active:
            try:
                metrics = self._collect_system_metrics()
                self._add_metrics(metrics)

                # Perform health checks
                health_status = self.alert_manager.check_system_health()
                if health_status["overall_status"] != "healthy":
                    self.logger.warning(
                        f"System health check failed: {health_status['overall_status']}"
                    )

            except Exception as e:
                self.logger.error(f"Monitoring error: {e}")

            time.sleep(self.monitoring_interval)

    def _collect_system_metrics(self) -> PerformanceMetrics:
        """Collect current system performance metrics."""
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage("/")
        network = psutil.net_io_counters()

        return PerformanceMetrics(
            timestamp=datetime.now(),
            cpu_usage=psutil.cpu_percent(),
            memory_usage_mb=psutil.Process().memory_info().rss / (1024 * 1024),
            memory_usage_percent=memory.percent,
            disk_usage_percent=disk.percent,
            network_io={
                "bytes_sent": network.bytes_sent,
                "bytes_recv": network.bytes_recv,
            },
        )

    def _add_metrics(self, metrics: PerformanceMetrics) -> None:
        """Add metrics to history with size management."""
        self.metrics_history.append(metrics)

        # Maintain history size
        if len(self.metrics_history) > self.max_history_size:
            self.metrics_history.pop(0)

    def _check_performance_alerts(
        self, operation: str, metrics: Dict[str, Any]
    ) -> None:
        """Check for performance degradation and trigger alerts."""
        # This would implement more sophisticated performance monitoring
        # For now, just log the metrics
        if "duration_seconds" in metrics:
            duration = metrics["duration_seconds"]
            if duration > 300:  # 5 minutes threshold
                self.alert_manager.create_alert(
                    AlertType.PERFORMANCE_DEGRADATION,
                    AlertLevel.WARNING,
                    f"Slow operation: {operation} took {duration:.1f}s",
                    {"operation": operation, "duration_seconds": duration},
                )


# Global instances
_performance_monitor = None
_alert_manager = None


def get_performance_monitor() -> PerformanceMonitor:
    """Get global performance monitor instance."""
    global _performance_monitor
    if _performance_monitor is None:
        _performance_monitor = PerformanceMonitor()
    return _performance_monitor


def get_alert_manager() -> AlertManager:
    """Get global alert manager instance."""
    global _alert_manager
    if _alert_manager is None:
        _alert_manager = AlertManager()
    return _alert_manager


def init_monitoring(config: Optional[Dict[str, Any]] = None) -> None:
    """Initialize monitoring system."""
    global _performance_monitor, _alert_manager

    config = config or {}

    _alert_manager = AlertManager(config.get("alerting", {}))
    _performance_monitor = PerformanceMonitor(config.get("monitoring", {}))

    # Start monitoring if enabled
    if config.get("monitoring", {}).get("enabled", True):
        _performance_monitor.start_monitoring()

    logger = get_logger("monitoring")
    logger.info("Monitoring system initialized")
