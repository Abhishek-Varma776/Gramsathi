"""Secure logging configuration with PII filtering."""

import logging
import json
from typing import Any, Dict
from datetime import datetime

from gramsathi_ai.utils.security import PIIDetector, get_data_anonymizer
from gramsathi_ai.core.config import get_config


class PIIFilteringFormatter(logging.Formatter):
    """Log formatter that filters PII from log messages."""
    
    def __init__(self, *args, **kwargs):
        """Initialize PII filtering formatter."""
        super().__init__(*args, **kwargs)
        self.config = get_config()
        self.anonymizer = get_data_anonymizer()
    
    def format(self, record: logging.LogRecord) -> str:
        """Format log record with PII filtering."""
        # Filter PII from message if anonymization is enabled
        if self.config.security.anonymize_logs:
            record.msg = PIIDetector.remove_pii(str(record.msg))
            
            # Filter PII from args
            if record.args:
                filtered_args = tuple(
                    PIIDetector.remove_pii(str(arg)) if isinstance(arg, str) else arg
                    for arg in record.args
                )
                record.args = filtered_args
        
        return super().format(record)


class SecureJSONFormatter(logging.Formatter):
    """JSON log formatter with PII filtering and structured output."""
    
    def __init__(self):
        """Initialize secure JSON formatter."""
        super().__init__()
        self.config = get_config()
        self.anonymizer = get_data_anonymizer()
    
    def format(self, record: logging.LogRecord) -> str:
        """Format log record as JSON with PII filtering."""
        log_data = {
            'timestamp': datetime.utcnow().isoformat(),
            'level': record.levelname,
            'logger': record.name,
            'message': str(record.getMessage()),
        }
        
        # Add extra fields if present
        if hasattr(record, 'extra'):
            log_data.update(record.extra)
        
        # Filter PII from all string values
        if self.config.security.anonymize_logs:
            log_data = self._filter_pii_from_dict(log_data)
        
        # Add exception info if present
        if record.exc_info:
            log_data['exception'] = self.formatException(record.exc_info)
        
        return json.dumps(log_data)
    
    def _filter_pii_from_dict(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Recursively filter PII from dictionary values."""
        filtered = {}
        for key, value in data.items():
            if isinstance(value, str):
                filtered[key] = PIIDetector.remove_pii(value)
            elif isinstance(value, dict):
                filtered[key] = self._filter_pii_from_dict(value)
            elif isinstance(value, list):
                filtered[key] = [
                    PIIDetector.remove_pii(item) if isinstance(item, str) else item
                    for item in value
                ]
            else:
                filtered[key] = value
        return filtered


def setup_secure_logging():
    """Configure secure logging with PII filtering."""
    config = get_config()
    
    # Get root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, config.monitoring.log_level.upper()))
    
    # Remove existing handlers
    root_logger.handlers.clear()
    
    # Create console handler
    console_handler = logging.StreamHandler()
    
    # Use JSON formatter if configured, otherwise use PII filtering formatter
    if config.monitoring.log_format == 'json':
        formatter = SecureJSONFormatter()
    else:
        formatter = PIIFilteringFormatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
    
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)
    
    logging.info("Secure logging configured with PII filtering")
