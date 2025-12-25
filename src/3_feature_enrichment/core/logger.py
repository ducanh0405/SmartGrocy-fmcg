"""Structured logging utility for feature engineering pipeline."""

import logging
from datetime import datetime
from pathlib import Path
from typing import Optional


class PipelineLogger:
    """Logger for feature engineering pipeline with structured output."""
    
    # Color codes for terminal output
    COLORS = {
        'RESET': '\033[0m',
        'BLUE': '\033[94m',
        'GREEN': '\033[92m',
        'YELLOW': '\033[93m',
        'RED': '\033[91m',
        'CYAN': '\033[96m',
        'MAGENTA': '\033[95m',
    }
    
    def __init__(self, name: str = 'FeaturePipeline', log_file: Optional[str] = None):
        """
        Initialize logger.
        
        Args:
            name: Logger name
            log_file: Optional log file path
        """
        self.name = name
        self.log_file = log_file
        self.start_time = datetime.now()
        
        # Create logger
        self.logger = logging.getLogger(name)
        self.logger.setLevel(logging.DEBUG)
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.DEBUG)
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        console_handler.setFormatter(formatter)
        self.logger.addHandler(console_handler)
        
        # File handler (if specified)
        if log_file:
            Path(log_file).parent.mkdir(parents=True, exist_ok=True)
            file_handler = logging.FileHandler(log_file)
            file_handler.setLevel(logging.DEBUG)
            file_handler.setFormatter(formatter)
            self.logger.addHandler(file_handler)
    
    def _colorize(self, text: str, color: str) -> str:
        """Add color to text."""
        return f"{self.COLORS[color]}{text}{self.COLORS['RESET']}"
    
    def section(self, title: str):
        """Log section header."""
        border = "=" * 70
        self.logger.info(self._colorize(border, 'CYAN'))
        self.logger.info(self._colorize(f"🚀 {title}", 'CYAN'))
        self.logger.info(self._colorize(border, 'CYAN'))
    
    def subsection(self, title: str):
        """Log subsection header."""
        self.logger.info(self._colorize(f"\n📋 {title}", 'BLUE'))
    
    def success(self, message: str):
        """Log success message."""
        self.logger.info(self._colorize(f"✅ {message}", 'GREEN'))
    
    def error(self, message: str):
        """Log error message."""
        self.logger.error(self._colorize(f"❌ {message}", 'RED'))
    
    def warning(self, message: str):
        """Log warning message."""
        self.logger.warning(self._colorize(f"⚠️  {message}", 'YELLOW'))
    
    def info(self, message: str):
        """Log info message."""
        self.logger.info(message)
    
    def debug(self, message: str):
        """Log debug message."""
        self.logger.debug(message)
    
    def metric(self, name: str, value, unit: str = ""):
        """Log metric."""
        msg = f"📊 {name}: {self._colorize(str(value), 'MAGENTA')} {unit}"
        self.logger.info(msg)
    
    def table(self, data: dict, title: str = ""):
        """Log table data."""
        if title:
            self.logger.info(f"\n📊 {title}")
        
        # Find max key length
        max_key_len = max(len(str(k)) for k in data.keys())
        max_val_len = max(len(str(v)) for v in data.values())
        
        # Print header
        self.logger.info("-" * (max_key_len + max_val_len + 5))
        
        # Print rows
        for key, value in data.items():
            key_str = str(key).ljust(max_key_len)
            val_str = str(value).ljust(max_val_len)
            self.logger.info(f"{key_str} | {val_str}")
        
        # Print footer
        self.logger.info("-" * (max_key_len + max_val_len + 5))
    
    def summary(self):
        """Log execution summary."""
        elapsed = datetime.now() - self.start_time
        self.logger.info(self._colorize("\n" + "=" * 70, 'GREEN'))
        self.logger.info(self._colorize(f"✅ Pipeline execution completed!", 'GREEN'))
        self.logger.info(self._colorize(f"⏱️  Total time: {elapsed}", 'GREEN'))
        self.logger.info(self._colorize("=" * 70 + "\n", 'GREEN'))
