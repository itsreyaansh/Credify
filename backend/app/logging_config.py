"""
Advanced logging configuration for Credify application
Supports structured logging, multiple handlers, and production-ready logging
"""

import logging
import logging.config
import sys
import os
from datetime import datetime
from typing import Dict, Any, Optional
import json
import structlog
from rich.logging import RichHandler
from rich.console import Console

from app.config import get_settings

settings = get_settings()

# Create logs directory if it doesn't exist
logs_dir = "logs"
if not os.path.exists(logs_dir):
    os.makedirs(logs_dir)

# Console for rich output
console = Console()

# Structured logging processor
def add_timestamp(logger, method_name, event_dict):
    """Add timestamp to log entries"""
    event_dict["timestamp"] = datetime.utcnow().isoformat()
    return event_dict

def add_level(logger, method_name, event_dict):
    """Add log level to log entries"""
    event_dict["level"] = method_name
    return event_dict

def add_logger_name(logger, method_name, event_dict):
    """Add logger name to log entries"""
    event_dict["logger"] = logger.name
    return event_dict

# Custom JSON formatter for structured logging
class JSONFormatter(logging.Formatter):
    """JSON formatter for structured logging"""
    
    def format(self, record):
        log_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno
        }
        
        # Add exception info if present
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)
        
        # Add extra fields from record
        for key, value in record.__dict__.items():
            if key not in ['name', 'msg', 'args', 'levelname', 'levelno', 'pathname',
                          'filename', 'module', 'lineno', 'funcName', 'created', 'msecs',
                          'relativeCreated', 'thread', 'threadName', 'processName',
                          'process', 'getMessage', 'exc_info', 'exc_text', 'stack_info']:
                log_data[key] = value
        
        return json.dumps(log_data, default=str)

# Custom filter for security-sensitive information
class SecurityFilter(logging.Filter):
    """Filter to remove sensitive information from logs"""
    
    SENSITIVE_FIELDS = [
        'password', 'token', 'secret', 'key', 'authorization', 'cookie',
        'session_id', 'api_key', 'private_key', 'hash', 'signature'
    ]
    
    def filter(self, record):
        # Clean the message
        message = record.getMessage()
        for field in self.SENSITIVE_FIELDS:
            if field in message.lower():
                record.args = tuple(
                    '[REDACTED]' if isinstance(arg, str) and any(
                        sensitive in arg.lower() for sensitive in self.SENSITIVE_FIELDS
                    ) else arg for arg in (record.args or ())
                )
        
        return True

# Development logging configuration
DEVELOPMENT_CONFIG = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "detailed": {
            "format": "%(asctime)s [%(levelname)s] %(name)s:%(lineno)d - %(message)s",
            "datefmt": "%Y-%m-%d %H:%M:%S"
        },
        "simple": {
            "format": "%(levelname)s - %(name)s - %(message)s"
        },
        "json": {
            "()": JSONFormatter,
        }
    },
    "filters": {
        "security": {
            "()": SecurityFilter,
        }
    },
    "handlers": {
        "console": {
            "class": "rich.logging.RichHandler",
            "level": "DEBUG",
            "formatter": "simple",
            "filters": ["security"],
            "rich_tracebacks": True,
            "show_time": True,
            "show_level": True,
            "show_path": True
        },
        "file": {
            "class": "logging.handlers.RotatingFileHandler",
            "level": "INFO",
            "formatter": "detailed",
            "filters": ["security"],
            "filename": "logs/credify.log",
            "maxBytes": 10485760,  # 10MB
            "backupCount": 5
        },
        "error_file": {
            "class": "logging.handlers.RotatingFileHandler",
            "level": "ERROR",
            "formatter": "json",
            "filters": ["security"],
            "filename": "logs/errors.log",
            "maxBytes": 10485760,  # 10MB
            "backupCount": 10
        }
    },
    "loggers": {
        "app": {
            "level": "DEBUG",
            "handlers": ["console", "file", "error_file"],
            "propagate": False
        },
        "uvicorn": {
            "level": "INFO",
            "handlers": ["console", "file"],
            "propagate": False
        },
        "sqlalchemy.engine": {
            "level": "INFO",
            "handlers": ["file"],
            "propagate": False
        }
    },
    "root": {
        "level": "INFO",
        "handlers": ["console", "file"]
    }
}

# Production logging configuration
PRODUCTION_CONFIG = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "json": {
            "()": JSONFormatter,
        },
        "detailed": {
            "format": "%(asctime)s [%(levelname)s] %(name)s:%(lineno)d - %(message)s",
            "datefmt": "%Y-%m-%d %H:%M:%S"
        }
    },
    "filters": {
        "security": {
            "()": SecurityFilter,
        }
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "level": "WARNING",
            "formatter": "json",
            "filters": ["security"],
            "stream": sys.stdout
        },
        "file": {
            "class": "logging.handlers.RotatingFileHandler",
            "level": "INFO",
            "formatter": "json",
            "filters": ["security"],
            "filename": "logs/credify.log",
            "maxBytes": 52428800,  # 50MB
            "backupCount": 10
        },
        "error_file": {
            "class": "logging.handlers.RotatingFileHandler",
            "level": "ERROR",
            "formatter": "json",
            "filters": ["security"],
            "filename": "logs/errors.log",
            "maxBytes": 52428800,  # 50MB
            "backupCount": 20
        },
        "security_file": {
            "class": "logging.handlers.RotatingFileHandler",
            "level": "WARNING",
            "formatter": "json",
            "filename": "logs/security.log",
            "maxBytes": 52428800,  # 50MB
            "backupCount": 30
        }
    },
    "loggers": {
        "app": {
            "level": "INFO",
            "handlers": ["console", "file", "error_file"],
            "propagate": False
        },
        "app.security": {
            "level": "WARNING", 
            "handlers": ["security_file", "error_file"],
            "propagate": False
        },
        "uvicorn": {
            "level": "WARNING",
            "handlers": ["console", "file"],
            "propagate": False
        },
        "uvicorn.error": {
            "level": "ERROR",
            "handlers": ["error_file"],
            "propagate": False
        },
        "sqlalchemy.engine": {
            "level": "WARNING",
            "handlers": ["file"],
            "propagate": False
        }
    },
    "root": {
        "level": "WARNING",
        "handlers": ["console", "file", "error_file"]
    }
}

def setup_logging():
    """Setup logging configuration based on environment"""
    
    # Choose config based on environment
    if settings.DEBUG or settings.ENVIRONMENT == "development":
        config = DEVELOPMENT_CONFIG
    else:
        config = PRODUCTION_CONFIG
    
    # Apply logging configuration
    logging.config.dictConfig(config)
    
    # Setup structured logging
    structlog.configure(
        processors=[
            add_timestamp,
            add_level,
            add_logger_name,
            structlog.processors.add_log_level,
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.JSONRenderer()
        ],
        wrapper_class=structlog.make_filtering_bound_logger(
            logging.getLogger().level
        ),
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )
    
    # Log startup message
    logger = logging.getLogger("app.startup")
    logger.info(
        "Logging configured successfully",
        extra={
            "environment": settings.ENVIRONMENT,
            "debug": settings.DEBUG,
            "log_level": settings.LOG_LEVEL
        }
    )

def get_logger(name: str) -> logging.Logger:
    """Get a configured logger instance"""
    return logging.getLogger(f"app.{name}")

def log_request(
    method: str,
    url: str,
    status_code: int,
    response_time: float,
    user_id: Optional[str] = None,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
    **kwargs
):
    """Log HTTP request details"""
    logger = get_logger("requests")
    
    log_data = {
        "method": method,
        "url": str(url),
        "status_code": status_code,
        "response_time_ms": round(response_time * 1000, 2),
        "user_id": user_id,
        "ip_address": ip_address,
        "user_agent": user_agent,
        **kwargs
    }
    
    if status_code >= 400:
        logger.error("HTTP request failed", extra=log_data)
    elif status_code >= 300:
        logger.warning("HTTP request redirected", extra=log_data)
    else:
        logger.info("HTTP request completed", extra=log_data)

def log_security_event(
    event_type: str,
    severity: str,
    message: str,
    user_id: Optional[str] = None,
    ip_address: Optional[str] = None,
    **kwargs
):
    """Log security-related events"""
    logger = get_logger("security")
    
    log_data = {
        "event_type": event_type,
        "severity": severity,
        "user_id": user_id,
        "ip_address": ip_address,
        **kwargs
    }
    
    if severity == "critical":
        logger.critical(message, extra=log_data)
    elif severity == "high":
        logger.error(message, extra=log_data)
    elif severity == "medium":
        logger.warning(message, extra=log_data)
    else:
        logger.info(message, extra=log_data)

def log_business_event(
    event_type: str,
    entity_type: str,
    entity_id: str,
    action: str,
    details: Dict[str, Any],
    user_id: Optional[str] = None
):
    """Log business logic events"""
    logger = get_logger("business")
    
    logger.info(
        f"{entity_type.title()} {action}",
        extra={
            "event_type": event_type,
            "entity_type": entity_type,
            "entity_id": entity_id,
            "action": action,
            "details": details,
            "user_id": user_id
        }
    )

def log_performance_metrics(
    operation: str,
    duration_ms: float,
    success: bool,
    details: Optional[Dict[str, Any]] = None
):
    """Log performance metrics"""
    logger = get_logger("performance")
    
    log_data = {
        "operation": operation,
        "duration_ms": duration_ms,
        "success": success,
        "details": details or {}
    }
    
    if duration_ms > 5000:  # 5 seconds
        logger.warning("Slow operation detected", extra=log_data)
    else:
        logger.info("Operation completed", extra=log_data)

# Context managers for structured logging
from contextlib import contextmanager

@contextmanager
def log_operation(operation_name: str, **context):
    """Context manager for logging operations with timing"""
    logger = get_logger("operations")
    start_time = datetime.utcnow()
    
    logger.info(f"Starting {operation_name}", extra=context)
    
    try:
        yield logger
        duration = (datetime.utcnow() - start_time).total_seconds() * 1000
        logger.info(
            f"Completed {operation_name}",
            extra={**context, "duration_ms": duration, "success": True}
        )
    except Exception as e:
        duration = (datetime.utcnow() - start_time).total_seconds() * 1000
        logger.error(
            f"Failed {operation_name}: {str(e)}",
            extra={
                **context,
                "duration_ms": duration,
                "success": False,
                "error": str(e)
            },
            exc_info=True
        )
        raise

# Export main functions
__all__ = [
    "setup_logging",
    "get_logger", 
    "log_request",
    "log_security_event",
    "log_business_event",
    "log_performance_metrics",
    "log_operation"
]
