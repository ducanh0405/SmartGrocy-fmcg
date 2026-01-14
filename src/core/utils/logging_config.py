
import logging
import json
import sys
import os
from datetime import datetime
from typing import Any, Dict, Optional

class JsonFormatter(logging.Formatter):
    """
    Format log output to JSON for ELK/Datadog compatibility.
    """
    def format(self, record: logging.LogRecord) -> str:
        log_obj: Dict[str, Any] = {
            "timestamp": datetime.utcfromtimestamp(record.created).isoformat(),
            "level": record.levelname,
            "module": record.module,
            "message": record.getMessage(),
            "line": record.lineno,
            "environment": os.getenv("ENV", "development")
        }
        
        # Include extra attributes if they exist
        if hasattr(record, "sku_id"):
            log_obj["sku_id"] = record.sku_id # type: ignore
        
        # Add any other extra fields from the record's dict
        # Filter out standard attributes to avoid clutter
        standard_attrs = set(logging.LogRecord("", 0, "", 0, "", (), None).__dict__.keys())
        for key, value in record.__dict__.items():
            if key not in standard_attrs and key not in log_obj and not key.startswith("_"):
                log_obj[key] = value

        return json.dumps(log_obj)

def setup_logger(name: str, level: str = "INFO") -> logging.Logger:
    """
    Get a configured logger instance.
    
    Args:
        name: Name of the logger (usually __name__)
        level: Logging level
        
    Returns:
        Configured Logger
    """
    logger = logging.getLogger(name)
    
    # Avoid adding handlers if they already exist
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        
        # Use JSON formatter for production, standard for dev
        if os.getenv("ENV") == "production":
            handler.setFormatter(JsonFormatter())
        else:
            # Nice readable format for dev
            handler.setFormatter(logging.Formatter(
                '[%(asctime)s] %(levelname)s [%(module)s:%(lineno)d] %(message)s'
            ))
            
        logger.addHandler(handler)
        logger.setLevel(level)
        
    return logger

# Alias for backward compatibility if needed, or prefer setup_logger
get_logger = setup_logger
