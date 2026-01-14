#!/usr/bin/env python3
"""
Performance Monitor for Datastorm Pipeline
==========================================

Monitors system resources during pipeline execution to ensure optimal performance
with 12 CPU cores and 20GB RAM configuration.

Features:
- Real-time CPU, memory, and disk monitoring
- Performance alerts for resource bottlenecks
- Execution time tracking per pipeline step
- Resource utilization reports
"""

import json
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

import psutil

try:
    import GPUtil

    GPU_AVAILABLE = True
except ImportError:
    GPU_AVAILABLE = False


class PerformanceMonitor:
    """Monitor system performance during pipeline execution."""

    def __init__(self, log_interval: float = 5.0):
        self.log_interval = log_interval
        self.monitoring = False
        self.monitor_thread = None
        self.metrics_history: List[Dict[str, Any]] = []
        self.start_time = None
        self.end_time = None

        # System specs
        self.cpu_count = psutil.cpu_count(logical=True)
        self.cpu_physical = psutil.cpu_count(logical=False)
        self.total_memory = psutil.virtual_memory().total / (1024**3)  # GB

        print("Performance Monitor initialized:")
        print(f"  CPU Cores: {self.cpu_physical} physical, {self.cpu_count} logical")
        print(".1f")
        print(f"  Monitoring interval: {log_interval}s")

    def start_monitoring(self, pipeline_step: str = "unknown"):
        """Start performance monitoring."""
        self.start_time = time.time()
        self.monitoring = True
        self.metrics_history = []

        print(f"\n Starting performance monitoring for: {pipeline_step}")

        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()

    def stop_monitoring(self) -> Dict[str, Any]:
        """Stop monitoring and return summary."""
        self.monitoring = False
        self.end_time = time.time()

        if self.monitor_thread:
            self.monitor_thread.join(timeout=1.0)

        return self._generate_summary()

    def _monitor_loop(self):
        """Main monitoring loop."""
        while self.monitoring:
            try:
                metrics = self._collect_metrics()
                self.metrics_history.append(metrics)
                time.sleep(self.log_interval)
            except Exception as e:
                print(f"Monitoring error: {e}")
                break

    def _collect_metrics(self) -> Dict[str, Any]:
        """Collect current system metrics."""
        timestamp = time.time()

        # CPU metrics
        cpu_percent = psutil.cpu_percent(interval=0.1, percpu=True)
        cpu_avg = sum(cpu_percent) / len(cpu_percent)

        # Memory metrics
        memory = psutil.virtual_memory()
        memory_percent = memory.percent
        memory_used = memory.used / (1024**3)  # GB

        # Disk metrics
        disk = psutil.disk_usage("/")
        disk_percent = disk.percent
        disk_used = disk.used / (1024**3)  # GB

        # Network metrics (if available)
        try:
            network = psutil.net_io_counters()
            bytes_sent = network.bytes_sent / (1024**2)  # MB
            bytes_recv = network.bytes_recv / (1024**2)  # MB
        except Exception:
            bytes_sent = bytes_recv = 0

        # GPU metrics (if available)
        gpu_metrics = {}
        if GPU_AVAILABLE:
            try:
                gpus = GPUtil.getGPUs()
                if gpus:
                    gpu = gpus[0]  # Primary GPU
                    gpu_metrics = {
                        "gpu_utilization": gpu.load * 100,
                        "gpu_memory_used": gpu.memoryUsed,
                        "gpu_memory_total": gpu.memoryTotal,
                        "gpu_temperature": gpu.temperature,
                    }
            except Exception:
                pass

        return {
            "timestamp": timestamp,
            "cpu_percent_avg": cpu_avg,
            "cpu_percent_per_core": cpu_percent,
            "memory_percent": memory_percent,
            "memory_used_gb": memory_used,
            "disk_percent": disk_percent,
            "disk_used_gb": disk_used,
            "network_sent_mb": bytes_sent,
            "network_recv_mb": bytes_recv,
            "gpu_metrics": gpu_metrics,
        }

    def _generate_summary(self) -> Dict[str, Any]:
        """Generate performance summary."""
        if not self.metrics_history:
            return {"error": "No metrics collected"}

        duration = self.end_time - self.start_time

        # Calculate averages
        cpu_avg = sum(m["cpu_percent_avg"] for m in self.metrics_history) / len(
            self.metrics_history
        )
        memory_avg = sum(m["memory_percent"] for m in self.metrics_history) / len(
            self.metrics_history
        )
        memory_peak = max(m["memory_used_gb"] for m in self.metrics_history)

        # CPU utilization distribution
        cpu_cores_avg = []
        for i in range(self.cpu_count):
            core_usage = [
                m["cpu_percent_per_core"][i]
                for m in self.metrics_history
                if i < len(m["cpu_percent_per_core"])
            ]
            if core_usage:
                cpu_cores_avg.append(sum(core_usage) / len(core_usage))

        # Performance assessment
        performance_score = self._calculate_performance_score(cpu_avg, memory_avg)

        summary = {
            "duration_seconds": duration,
            "total_measurements": len(self.metrics_history),
            "cpu_average_percent": cpu_avg,
            "cpu_cores_average": cpu_cores_avg,
            "memory_average_percent": memory_avg,
            "memory_peak_gb": memory_peak,
            "performance_score": performance_score,
            "system_specs": {
                "cpu_cores_logical": self.cpu_count,
                "cpu_cores_physical": self.cpu_physical,
                "memory_total_gb": self.total_memory,
            },
            "recommendations": self._generate_recommendations(
                cpu_avg, memory_avg, performance_score
            ),
        }

        return summary

    def _calculate_performance_score(self, cpu_avg: float, memory_avg: float) -> float:
        """Calculate overall performance score (0-100)."""
        # Target: High CPU utilization with reasonable memory usage
        cpu_score = min(100, cpu_avg * 1.2)  # Bonus for high CPU usage
        memory_score = 100 - abs(memory_avg - 60)  # Optimal around 60% memory usage

        # Weighted average (CPU more important for this workload)
        score = (cpu_score * 0.7) + (memory_score * 0.3)

        return round(score, 1)

    def _generate_recommendations(
        self, cpu_avg: float, memory_avg: float, score: float
    ) -> List[str]:
        """Generate performance recommendations."""
        recommendations = []

        if cpu_avg < 70:
            recommendations.append(
                " CPU utilization is low. Consider increasing parallel jobs or batch sizes."
            )

        if cpu_avg > 95:
            recommendations.append(" CPU is heavily utilized. Monitor for throttling.")

        if memory_avg > 85:
            recommendations.append(
                " High memory usage. Consider enabling memory optimization or increasing batch processing."
            )

        if memory_avg < 30:
            recommendations.append(
                " Memory usage is low. Could increase batch sizes for better throughput."
            )

        if score >= 90:
            recommendations.append(
                " Excellent performance! System resources are optimally utilized."
            )
        elif score >= 75:
            recommendations.append(" Good performance. Minor optimizations possible.")
        else:
            recommendations.append(
                " Performance could be improved. Check configuration settings."
            )

        return recommendations

    def save_report(self, report: Dict[str, Any], filename: str = None):
        """Save performance report to file."""
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"performance_report_{timestamp}.json"

        report_path = Path("reports") / filename
        report_path.parent.mkdir(exist_ok=True)

        with open(report_path, "w") as f:
            json.dump(report, f, indent=2, default=str)

        print(f" Performance report saved: {report_path}")


def main():
    """Command line interface for performance monitoring."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Performance Monitor for Datastorm Pipeline"
    )
    parser.add_argument(
        "--interval", type=float, default=5.0, help="Monitoring interval in seconds"
    )
    parser.add_argument(
        "--test", action="store_true", help="Run a quick performance test"
    )

    args = parser.parse_args()

    monitor = PerformanceMonitor(args.interval)

    if args.test:
        print("Running performance test (30 seconds)...")
        monitor.start_monitoring("performance_test")

        # Simulate some work
        import numpy as np

        for _ in range(6):
            # Generate some CPU load
            _ = np.random.random((1000, 1000)) @ np.random.random((1000, 1000))
            time.sleep(5)

        report = monitor.stop_monitoring()
        monitor.save_report(report)

        print("\n Performance Test Results:")
        print(f"Duration: {report['duration_seconds']:.1f}s")
        print(f"CPU Average: {report['cpu_average_percent']:.1f}%")
        print(f"Memory Average: {report['memory_average_percent']:.1f}%")
        print(f"Performance Score: {report['performance_score']}/100")

        for rec in report["recommendations"]:
            print(f"  {rec}")

    else:
        print("Performance Monitor ready. Use in your pipeline scripts:")
        print("  monitor = PerformanceMonitor()")
        print("  monitor.start_monitoring('pipeline_step')")
        print("  # ... your code ...")
        print("  report = monitor.stop_monitoring()")
        print("  monitor.save_report(report)")


if __name__ == "__main__":
    main()
