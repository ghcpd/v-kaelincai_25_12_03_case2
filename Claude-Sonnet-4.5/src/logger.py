"""
Structured logging for MNIST Inference Service.
"""

import logging
import json
import sys
from datetime import datetime
from typing import Any, Dict, Optional
from contextvars import ContextVar

from .config import config


# Context variables for request tracking
request_id_var: ContextVar[Optional[str]] = ContextVar('request_id', default=None)
trace_id_var: ContextVar[Optional[str]] = ContextVar('trace_id', default=None)


class StructuredLogger:
    """Logger that outputs structured JSON logs."""
    
    def __init__(self, name: str):
        self.logger = logging.getLogger(name)
        self.logger.setLevel(getattr(logging, config.log_level))
        
        # Remove default handlers
        self.logger.handlers.clear()
        
        # Add JSON handler
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(JSONFormatter())
        self.logger.addHandler(handler)
    
    def _build_log_entry(
        self,
        level: str,
        event: str,
        data: Optional[Dict[str, Any]] = None,
        error: Optional[Exception] = None
    ) -> Dict[str, Any]:
        """Build structured log entry."""
        entry = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "level": level,
            "service": config.service_name,
            "version": config.version,
            "environment": config.environment,
            "event": event,
        }
        
        # Add request/trace context
        if request_id := request_id_var.get():
            entry["request_id"] = request_id
        if trace_id := trace_id_var.get():
            entry["trace_id"] = trace_id
        
        # Add data payload
        if data:
            entry["data"] = data
        
        # Add error details
        if error:
            entry["error"] = {
                "type": type(error).__name__,
                "message": str(error),
            }
        
        return entry
    
    def info(self, event: str, **kwargs):
        """Log info level event."""
        entry = self._build_log_entry("INFO", event, data=kwargs)
        self.logger.info(json.dumps(entry))
    
    def warning(self, event: str, **kwargs):
        """Log warning level event."""
        entry = self._build_log_entry("WARNING", event, data=kwargs)
        self.logger.warning(json.dumps(entry))
    
    def error(self, event: str, error: Optional[Exception] = None, **kwargs):
        """Log error level event."""
        entry = self._build_log_entry("ERROR", event, data=kwargs, error=error)
        self.logger.error(json.dumps(entry))
    
    def debug(self, event: str, **kwargs):
        """Log debug level event."""
        entry = self._build_log_entry("DEBUG", event, data=kwargs)
        self.logger.debug(json.dumps(entry))


class JSONFormatter(logging.Formatter):
    """Formatter that outputs JSON."""
    
    def format(self, record: logging.LogRecord) -> str:
        # The message is already JSON from StructuredLogger
        return record.getMessage()


# Global logger instance
logger = StructuredLogger(__name__)


def set_request_context(request_id: str, trace_id: Optional[str] = None):
    """Set request context for logging."""
    request_id_var.set(request_id)
    if trace_id:
        trace_id_var.set(trace_id)
    else:
        trace_id_var.set(request_id)  # Use request_id as trace_id if not provided


def clear_request_context():
    """Clear request context."""
    request_id_var.set(None)
    trace_id_var.set(None)
