#!/usr/bin/env python3
"""
Production Environment Cleanup Script
=====================================

Cleans up temporary files, optimizes storage, and maintains production environment.

Features:
- Remove old log files
- Clean temporary data files
- Optimize storage usage
- Archive old models
- Generate cleanup reports

Usage:
    python cleanup_production.py --dry-run    # Preview cleanup
    python cleanup_production.py --execute    # Execute cleanup
    python cleanup_production.py --archive    # Archive old files
"""

import sys
import os
import shutil
import glob
import json
import time
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Any
import logging

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ProductionCleanup:
    """Production environment cleanup manager."""

    def __init__(self, config_path: str = "production/config/production.yaml"):
        self.config_path = Path(config_path)
        self.project_root = Path(__file__).parent.parent.parent
        self.dry_run = True
        self.stats = {
            'files_removed': 0,
            'space_saved': 0,
            'directories_cleaned': 0,
            'archives_created': 0
        }

    def cleanup(self, execute: bool = False, archive: bool = False) -> Dict[str, Any]:
        """Execute cleanup operations."""
        self.dry_run = not execute

        logger.info("=" * 80)
        logger.info("FMCG SALES FORECASTING PRODUCTION CLEANUP")
        logger.info("=" * 80)

        if self.dry_run:
            logger.info("DRY RUN MODE - No files will be modified")
        else:
            logger.info("EXECUTION MODE - Files will be modified/deleted")

        # Execute cleanup tasks
        tasks = [
            ("Clean Log Files", self._clean_log_files),
            ("Clean Temporary Files", self._clean_temp_files),
            ("Clean Old Backups", self._clean_old_backups),
            ("Optimize Data Storage", self._optimize_data_storage),
            ("Clean Cache Files", self._clean_cache_files),
        ]

        if archive:
            tasks.append(("Archive Old Models", self._archive_old_models))

        for task_name, task_func in tasks:
            logger.info(f"Task: {task_name}")
            try:
                task_func()
                logger.info(f"✓ {task_name} completed")
            except Exception as e:
                logger.error(f"✗ {task_name} failed: {e}")

        # Generate report
        report = self._generate_report()
        self._save_report(report)

        logger.info("=" * 80)
        logger.info("CLEANUP COMPLETED")
        logger.info(f"Files removed: {self.stats['files_removed']}")
        logger.info(f"Space saved: {self.stats['space_saved'] / (1024**2):.2f} MB")
        logger.info("=" * 80)

        return report

    def _clean_log_files(self):
        """Clean old log files."""
        log_dirs = [
            "production/logs",
            "logs"
        ]

        max_age_days = 30  # Keep logs for 30 days

        for log_dir in log_dirs:
            log_path = Path(log_dir)
            if not log_path.exists():
                continue

            cutoff_date = datetime.now() - timedelta(days=max_age_days)

            for log_file in log_path.glob("*.log"):
                if log_file.stat().st_mtime < cutoff_date.timestamp():
                    self._remove_file(log_file, "Old log file")

    def _clean_temp_files(self):
        """Clean temporary files."""
        temp_patterns = [
            "**/*.tmp",
            "**/*.temp",
            "**/*_temp.*",
            "**/temp_*",
            "**/*.pyc",
            "**/__pycache__",
        ]

        for pattern in temp_patterns:
            for temp_file in Path(".").glob(pattern):
                if temp_file.is_file():
                    self._remove_file(temp_file, "Temporary file")

        # Clean empty directories
        for dir_path in Path(".").rglob("*"):
            if dir_path.is_dir() and not any(dir_path.iterdir()):
                try:
                    if not self.dry_run:
                        dir_path.rmdir()
                    self.stats['directories_cleaned'] += 1
                    logger.info(f"Removed empty directory: {dir_path}")
                except Exception as e:
                    logger.debug(f"Could not remove empty directory {dir_path}: {e}")

    def _clean_old_backups(self):
        """Clean old backup files."""
        backup_patterns = [
            "**/backup_*.tar.gz",
            "**/backup_*.zip",
            "**/*_backup.*",
        ]

        max_backups = 5  # Keep only 5 most recent backups

        for pattern in backup_patterns:
            backup_files = list(Path(".").glob(pattern))
            if len(backup_files) > max_backups:
                # Sort by modification time (newest first)
                backup_files.sort(key=lambda x: x.stat().st_mtime, reverse=True)

                # Remove older backups
                for old_backup in backup_files[max_backups:]:
                    self._remove_file(old_backup, "Old backup file")

    def _optimize_data_storage(self):
        """Optimize data storage."""
        # Check for duplicate parquet files
        parquet_files = list(Path("data").glob("**/*.parquet"))

        seen_hashes = {}
        duplicates = []

        for parquet_file in parquet_files:
            try:
                # Simple size-based duplicate detection
                file_size = parquet_file.stat().st_size
                file_key = (parquet_file.name, file_size)

                if file_key in seen_hashes:
                    duplicates.append(parquet_file)
                else:
                    seen_hashes[file_key] = parquet_file
            except Exception:
                continue

        for duplicate in duplicates:
            self._remove_file(duplicate, "Duplicate data file")

        # Optimize file permissions (if on Unix-like system)
        if os.name != 'nt':  # Not Windows
            try:
                for data_file in Path("data").glob("**/*"):
                    if data_file.is_file():
                        # Set read-only for data files
                        if not self.dry_run:
                            data_file.chmod(0o644)
            except Exception as e:
                logger.debug(f"Could not set file permissions: {e}")

    def _clean_cache_files(self):
        """Clean cache files."""
        cache_dirs = [
            "__pycache__",
            ".pytest_cache",
            ".cache",
            "node_modules",
        ]

        for cache_dir in cache_dirs:
            cache_path = Path(cache_dir)
            if cache_path.exists() and cache_path.is_dir():
                try:
                    if not self.dry_run:
                        shutil.rmtree(cache_path)
                    self.stats['directories_cleaned'] += 1
                    logger.info(f"Removed cache directory: {cache_path}")
                except Exception as e:
                    logger.debug(f"Could not remove cache directory {cache_path}: {e}")

        # Clean Python cache files
        for pyc_file in Path(".").glob("**/*.pyc"):
            self._remove_file(pyc_file, "Python cache file")

    def _archive_old_models(self):
        """Archive old model versions."""
        models_dir = Path("production/models")
        archive_dir = Path("production/archives")

        if not models_dir.exists():
            return

        # Create archive directory
        archive_dir.mkdir(exist_ok=True)

        # Find model files older than 7 days
        cutoff_time = time.time() - (7 * 24 * 60 * 60)  # 7 days ago

        old_models = []
        for model_file in models_dir.glob("*.pkl"):
            if model_file.stat().st_mtime < cutoff_time:
                old_models.append(model_file)

        if old_models:
            # Create archive
            archive_name = f"models_archive_{datetime.now().strftime('%Y%m%d_%H%M%S')}.tar.gz"
            archive_path = archive_dir / archive_name

            try:
                if not self.dry_run:
                    import tarfile
                    with tarfile.open(archive_path, "w:gz") as tar:
                        for model_file in old_models:
                            tar.add(model_file, arcname=model_file.name)
                            model_file.unlink()  # Remove after archiving

                self.stats['archives_created'] += 1
                logger.info(f"Archived {len(old_models)} old models to {archive_path}")

            except Exception as e:
                logger.error(f"Failed to archive old models: {e}")

    def _remove_file(self, file_path: Path, reason: str):
        """Safely remove a file."""
        try:
            file_size = file_path.stat().st_size

            if not self.dry_run:
                file_path.unlink()

            self.stats['files_removed'] += 1
            self.stats['space_saved'] += file_size

            logger.info(f"Removed {reason}: {file_path} ({file_size} bytes)")

        except Exception as e:
            logger.debug(f"Could not remove {file_path}: {e}")

    def _generate_report(self) -> Dict[str, Any]:
        """Generate cleanup report."""
        return {
            'timestamp': datetime.now().isoformat(),
            'dry_run': self.dry_run,
            'stats': self.stats,
            'disk_usage': self._get_disk_usage(),
            'recommendations': self._generate_recommendations()
        }

    def _get_disk_usage(self) -> Dict[str, Any]:
        """Get current disk usage."""
        try:
            import shutil
            total, used, free = shutil.disk_usage(".")
            return {
                'total_gb': total / (1024**3),
                'used_gb': used / (1024**3),
                'free_gb': free / (1024**3),
                'usage_percent': (used / total) * 100
            }
        except Exception:
            return {'error': 'Could not get disk usage'}

    def _generate_recommendations(self) -> List[str]:
        """Generate cleanup recommendations."""
        recommendations = []

        if self.stats['space_saved'] > 100 * 1024 * 1024:  # > 100MB saved
            recommendations.append("Consider running cleanup more frequently")

        if self.stats['files_removed'] > 100:
            recommendations.append("High number of temporary files - check application for file leaks")

        disk_usage = self._get_disk_usage()
        if isinstance(disk_usage, dict) and disk_usage.get('usage_percent', 0) > 90:
            recommendations.append("Disk usage above 90% - consider cleanup or storage expansion")

        return recommendations

    def _save_report(self, report: Dict[str, Any]):
        """Save cleanup report."""
        report_file = Path("production/logs/cleanup_report.json")

        try:
            with open(report_file, 'w') as f:
                json.dump(report, f, indent=2, default=str)

            logger.info(f"Cleanup report saved: {report_file}")

        except Exception as e:
            logger.error(f"Failed to save cleanup report: {e}")


def main():
    """Main cleanup function."""
    import argparse

    parser = argparse.ArgumentParser(description="FMCG Sales Forecasting Production Cleanup")
    parser.add_argument('--dry-run', action='store_true', default=True,
                       help='Preview cleanup operations (default)')
    parser.add_argument('--execute', action='store_true',
                       help='Execute cleanup operations')
    parser.add_argument('--archive', action='store_true',
                       help='Archive old files during cleanup')
    parser.add_argument('--config', default='production/config/production.yaml',
                       help='Configuration file')

    args = parser.parse_args()

    # Override dry-run if execute is specified
    if args.execute:
        args.dry_run = False

    cleanup = ProductionCleanup(args.config)
    report = cleanup.cleanup(execute=not args.dry_run, archive=args.archive)

    # Print summary
    print("\nCleanup Summary:")
    print(f"Files removed: {report['stats']['files_removed']}")
    print(f"Space saved: {report['stats']['space_saved'] / (1024**2):.2f} MB")
    print(f"Archives created: {report['stats']['archives_created']}")

    if report.get('recommendations'):
        print("\nRecommendations:")
        for rec in report['recommendations']:
            print(f"- {rec}")


if __name__ == "__main__":
    main()