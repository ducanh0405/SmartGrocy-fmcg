#!/usr/bin/env python3
"""
PRODUCTION-GRADE LOGGING CONFIGURATION
======================================

Centralized logging configuration for the FMCG forecasting pipeline.
Provides structured logging with multiple handlers for development and production.
"""

import json
import logging
import logging.handlers
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional


class StructuredFormatter(logging.Formatter):
    """
    Custom formatter that outputs structured JSON logs for production monitoring.

    Supports both human-readable development logs and machine-readable
    production logs with consistent metadata.
    """

    def __init__(self, production: bool = False):
        super().__init__()
        self.production = production

    def format(self, record: logging.LogRecord) -> str:
        """Format log record with structured metadata."""

        # Add timestamp if not present
        if not hasattr(record, "timestamp"):
            record.timestamp = datetime.utcnow().isoformat()

        # Add module and function info
        if not hasattr(record, "module"):
            record.module = record.name

        # Add performance metrics if available
        if hasattr(record, "performance_metrics"):
            record.performance_metrics = json.dumps(record.performance_metrics)

        if self.production:
            # JSON format for production (ELK stack, etc.)
            log_entry = {
                "timestamp": record.timestamp,
                "level": record.levelname,
                "module": record.module,
                "function": record.funcName,
                "line": record.lineno,
                "message": record.getMessage(),
                "environment": getattr(record, "environment", "unknown"),
                "pipeline_stage": getattr(record, "pipeline_stage", "unknown"),
                "performance_metrics": getattr(record, "performance_metrics", None),
                "error_code": getattr(record, "error_code", None),
                "correlation_id": getattr(record, "correlation_id", None),
            }

            # Remove None values
            log_entry = {k: v for k, v in log_entry.items() if v is not None}
            return json.dumps(log_entry, default=str)
        else:
            # Human-readable format for development
            timestamp = record.timestamp[:19]  # YYYY-MM-DD HH:MM:SS
            module = f"{record.module}:{record.lineno}"
            level = record.levelname.ljust(8)
            message = record.getMessage()

            formatted = f"[{timestamp}] {level} {module} {message}"

            # Add extra fields for development debugging
            if hasattr(record, "performance_metrics"):
                formatted += f" | PERF: {record.performance_metrics}"

            if hasattr(record, "error_code"):
                formatted += f" | ERROR_CODE: {record.error_code}"

            return formatted


def setup_logging(
    environment: str = "development",
    log_level: str = "INFO",
    log_dir: Optional[Path] = None,
    enable_file_logging: bool = True,
    enable_console_logging: bool = True,
) -> logging.Logger:
    """
    Setup comprehensive logging configuration.

    Args:
        environment: 'development' or 'production'
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_dir: Directory for log files (default: logs/)
        enable_file_logging: Whether to log to files
        enable_console_logging: Whether to log to console

    Returns:
        Root logger configured for the environment
    """

    # Create logger
    logger = logging.getLogger("datastorm")
    logger.setLevel(getattr(logging, log_level.upper()))

    # Remove existing handlers to avoid duplicates
    logger.handlers.clear()

    # Determine if production mode
    is_production = environment.lower() == "production"

    # Formatter
    formatter = StructuredFormatter(production=is_production)

    if enable_console_logging:
        # Console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logger.level)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

    if enable_file_logging:
        # File logging setup
        if log_dir is None:
            log_dir = Path("logs")

        log_dir.mkdir(exist_ok=True)

        # Rotating file handler for general logs
        log_file = log_dir / "datastorm.log"
        file_handler = logging.handlers.RotatingFileHandler(
            log_file,
            maxBytes=10 * 1024 * 1024,
            backupCount=5,  # 10MB per file, 5 backups
        )
        file_handler.setLevel(logger.level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

        # Separate error log
        error_file = log_dir / "errors.log"
        error_handler = logging.handlers.RotatingFileHandler(
            error_file, maxBytes=10 * 1024 * 1024, backupCount=3
        )
        error_handler.setLevel(logging.ERROR)
        error_handler.setFormatter(formatter)
        logger.addHandler(error_handler)

        # Performance log for monitoring
        perf_file = log_dir / "performance.log"
        perf_handler = logging.handlers.RotatingFileHandler(
            perf_file,
            maxBytes=50 * 1024 * 1024,
            backupCount=3,  # Larger for performance data
        )
        perf_handler.setLevel(logging.INFO)
        perf_handler.addFilter(lambda record: hasattr(record, "performance_metrics"))
        perf_handler.setFormatter(formatter)
        logger.addHandler(perf_handler)

    # Add environment context to all logs
    class EnvironmentFilter(logging.Filter):
        def filter(self, record):
            record.environment = environment
            return True

    logger.addFilter(EnvironmentFilter())

    # Log startup
    logger.info(
        "Logging system initialized",
        extra={
            "pipeline_stage": "startup",
            "environment": environment,
            "log_level": log_level,
        },
    )

    return logger


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger instance with the specified name.

    This creates a child logger that inherits the root datastorm configuration.

    Args:
        name: Logger name (typically module name)

    Returns:
        Configured logger instance
    """
    return logging.getLogger(f"datastorm.{name}")


def log_performance_metrics(
    logger: logging.Logger,
    operation: str,
    metrics: Dict[str, Any],
    pipeline_stage: str = "unknown",
) -> None:
    """
    Log performance metrics with structured format.

    Args:
        logger: Logger instance
        operation: Name of the operation
        metrics: Performance metrics dictionary
        pipeline_stage: Pipeline stage for context
    """
    logger.info(
        f"Performance metrics for {operation}",
        extra={
            "performance_metrics": metrics,
            "pipeline_stage": pipeline_stage,
            "correlation_id": getattr(logger, "_correlation_id", None),
        },
    )


def log_error_with_context(
    logger: logging.Logger,
    error: Exception,
    context: Dict[str, Any],
    error_code: Optional[str] = None,
) -> None:
    """
    Log errors with rich context for debugging and monitoring.

    Args:
        logger: Logger instance
        error: Exception that occurred
        context: Additional context information
        error_code: Optional error code for categorization
    """
    error_msg = f"{type(error).__name__}: {str(error)}"

    log_context = {
        "error_type": type(error).__name__,
        "error_message": str(error),
        "pipeline_stage": context.get("pipeline_stage", "unknown"),
        "correlation_id": getattr(logger, "_correlation_id", None),
    }

    if error_code:
        log_context["error_code"] = error_code

    log_context.update(context)

    logger.error(error_msg, extra=log_context)


# Global logger instance
_root_logger = None


def init_logging(config: Optional[Dict[str, Any]] = None) -> logging.Logger:
    """
    Initialize logging system with configuration.

    Args:
        config: Configuration dictionary (optional)

    Returns:
        Configured root logger
    """
    global _root_logger

    if _root_logger is not None:
        return _root_logger

    # Default configuration
    log_config = {
        "environment": "development",
        "log_level": "INFO",
        "enable_file_logging": True,
        "enable_console_logging": True,
    }

    # Override with config if provided
    if config:
        log_config.update(config.get("logging", {}))

    # Setup logging
    _root_logger = setup_logging(**log_config)
    return _root_logger
