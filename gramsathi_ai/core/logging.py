"""Logging and monitoring infrastructure for GramSathi AI."""

import json
import logging
import logging.handlers
import sys
import time
from datetime import datetime
from typing import Any, Dict, Optional
from functools import wraps
from contextlib import contextmanager

from .config import get_config


class JSONFormatter(logging.Formatter):
    """JSON formatter for structured logging."""
    
    def format(self, record: logging.LogRecord) -> str:
        """Format log record as JSON."""
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }
        
        # Add exception info if present
        if record.exc_info:
            log_entry["exception"] = self.formatException(record.exc_info)
        
        # Add extra fields
        for key, value in record.__dict__.items():
            if key not in ["name", "msg", "args", "levelname", "levelno", "pathname",
                          "filename", "module", "lineno", "funcName", "created",
                          "msecs", "relativeCreated", "thread", "threadName",
                          "processName", "process", "getMessage", "exc_info",
                          "exc_text", "stack_info"]:
                log_entry[key] = value
        
        return json.dumps(log_entry, ensure_ascii=False)


class PrivacyFilter(logging.Filter):
    """Filter to remove sensitive information from logs."""
    
    SENSITIVE_FIELDS = [
        "password", "token", "key", "secret", "credential",
        "audio_data", "personal_info", "phone", "email"
    ]
    
    def filter(self, record: logging.LogRecord) -> bool:
        """Filter sensitive information from log records."""
        if hasattr(record, 'msg') and isinstance(record.msg, str):
            # Simple string replacement for common sensitive patterns
            for field in self.SENSITIVE_FIELDS:
                if field in record.msg.lower():
                    record.msg = record.msg.replace(field, "[REDACTED]")
        
        # Filter extra fields
        for key in list(record.__dict__.keys()):
            if any(sensitive in key.lower() for sensitive in self.SENSITIVE_FIELDS):
                record.__dict__[key] = "[REDACTED]"
        
        return True


def setup_logging() -> logging.Logger:
    """Set up application logging."""
    config = get_config()
    
    # Create root logger
    logger = logging.getLogger("gramsathi_ai")
    logger.setLevel(getattr(logging, config.monitoring.log_level.upper()))
    
    # Remove existing handlers
    for handler in logger.handlers[:]:
        logger.removeHandler(handler)
    
    # Create formatter
    if config.monitoring.log_format == "json":
        formatter = JSONFormatter()
    else:
        formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        )
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    console_handler.addFilter(PrivacyFilter())
    logger.addHandler(console_handler)
    
    # File handler (if configured)
    if config.monitoring.log_file_path:
        file_handler = logging.handlers.RotatingFileHandler(
            config.monitoring.log_file_path,
            maxBytes=config.monitoring.log_max_size,
            backupCount=config.monitoring.log_backup_count
        )
        file_handler.setFormatter(formatter)
        file_handler.addFilter(PrivacyFilter())
        logger.addHandler(file_handler)
    
    return logger


class RequestLogger:
    """Logger for API requests and responses."""
    
    def __init__(self):
        self.logger = logging.getLogger("gramsathi_ai.requests")
    
    def log_request(self, request_id: str, method: str, path: str, 
                   user_agent: Optional[str] = None, **kwargs):
        """Log incoming request."""
        self.logger.info(
            "Incoming request",
            extra={
                "request_id": request_id,
                "method": method,
                "path": path,
                "user_agent": user_agent,
                **kwargs
            }
        )
    
    def log_response(self, request_id: str, status_code: int, 
                    processing_time: float, **kwargs):
        """Log outgoing response."""
        self.logger.info(
            "Response sent",
            extra={
                "request_id": request_id,
                "status_code": status_code,
                "processing_time": processing_time,
                **kwargs
            }
        )
    
    def log_error(self, request_id: str, error: Exception, **kwargs):
        """Log request error."""
        self.logger.error(
            f"Request error: {str(error)}",
            extra={
                "request_id": request_id,
                "error_type": type(error).__name__,
                **kwargs
            },
            exc_info=True
        )


class PerformanceMonitor:
    """Monitor performance metrics."""
    
    def __init__(self):
        self.logger = logging.getLogger("gramsathi_ai.performance")
        self.metrics = {}
    
    @contextmanager
    def measure_time(self, operation: str, **context):
        """Context manager to measure operation time."""
        start_time = time.time()
        try:
            yield
        finally:
            duration = time.time() - start_time
            self.log_performance(operation, duration, **context)
    
    def log_performance(self, operation: str, duration: float, **context):
        """Log performance metrics."""
        self.logger.info(
            f"Performance metric: {operation}",
            extra={
                "operation": operation,
                "duration": duration,
                "duration_ms": duration * 1000,
                **context
            }
        )
        
        # Store in memory for aggregation
        if operation not in self.metrics:
            self.metrics[operation] = []
        self.metrics[operation].append(duration)
    
    def get_stats(self, operation: str) -> Dict[str, float]:
        """Get performance statistics for an operation."""
        if operation not in self.metrics:
            return {}
        
        durations = self.metrics[operation]
        return {
            "count": len(durations),
            "avg": sum(durations) / len(durations),
            "min": min(durations),
            "max": max(durations),
            "total": sum(durations)
        }


def log_function_call(logger: Optional[logging.Logger] = None):
    """Decorator to log function calls."""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            func_logger = logger or logging.getLogger(func.__module__)
            func_logger.debug(
                f"Calling function: {func.__name__}",
                extra={
                    "function": func.__name__,
                    "module": func.__module__,
                    "args_count": len(args),
                    "kwargs_keys": list(kwargs.keys())
                }
            )
            
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                duration = time.time() - start_time
                func_logger.debug(
                    f"Function completed: {func.__name__}",
                    extra={
                        "function": func.__name__,
                        "duration": duration,
                        "success": True
                    }
                )
                return result
            except Exception as e:
                duration = time.time() - start_time
                func_logger.error(
                    f"Function failed: {func.__name__}",
                    extra={
                        "function": func.__name__,
                        "duration": duration,
                        "success": False,
                        "error": str(e)
                    },
                    exc_info=True
                )
                raise
        
        return wrapper
    return decorator


class HealthChecker:
    """Health check monitoring."""
    
    def __init__(self):
        self.logger = logging.getLogger("gramsathi_ai.health")
        self.checks = {}
    
    def register_check(self, name: str, check_func):
        """Register a health check function."""
        self.checks[name] = check_func
    
    async def run_checks(self) -> Dict[str, Any]:
        """Run all health checks."""
        results = {}
        overall_healthy = True
        
        for name, check_func in self.checks.items():
            try:
                start_time = time.time()
                result = await check_func() if hasattr(check_func, '__call__') else check_func
                duration = time.time() - start_time
                
                results[name] = {
                    "status": "healthy" if result else "unhealthy",
                    "duration": duration,
                    "details": result if isinstance(result, dict) else {}
                }
                
                if not result:
                    overall_healthy = False
                    
            except Exception as e:
                results[name] = {
                    "status": "error",
                    "error": str(e),
                    "duration": 0
                }
                overall_healthy = False
                
                self.logger.error(
                    f"Health check failed: {name}",
                    extra={"check_name": name, "error": str(e)},
                    exc_info=True
                )
        
        results["overall"] = {
            "status": "healthy" if overall_healthy else "unhealthy",
            "timestamp": datetime.utcnow().isoformat()
        }
        
        return results


# Global instances
logger = setup_logging()
request_logger = RequestLogger()
performance_monitor = PerformanceMonitor()
health_checker = HealthChecker()


def get_logger(name: str) -> logging.Logger:
    """Get a logger instance."""
    return logging.getLogger(f"gramsathi_ai.{name}")


# Convenience functions
def log_info(message: str, **kwargs):
    """Log info message."""
    logger.info(message, extra=kwargs)


def log_error(message: str, error: Optional[Exception] = None, **kwargs):
    """Log error message."""
    logger.error(message, extra=kwargs, exc_info=error is not None)


def log_warning(message: str, **kwargs):
    """Log warning message."""
    logger.warning(message, extra=kwargs)


def log_debug(message: str, **kwargs):
    """Log debug message."""
    logger.debug(message, extra=kwargs)