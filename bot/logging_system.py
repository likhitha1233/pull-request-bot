"""
Production-ready logging system with structured logging and multiple outputs
"""

import logging
import logging.handlers
import sys
import json
import os
from typing import Dict, Any, Optional, Union
from datetime import datetime
from pathlib import Path
from enum import Enum
import threading
from contextlib import contextmanager


class LogLevel(Enum):
    """Log levels enumeration"""
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class LogFormat(Enum):
    """Log format enumeration"""
    TEXT = "text"
    JSON = "json"
    STRUCTURED = "structured"


class StructuredFormatter(logging.Formatter):
    """Structured log formatter for better parsing"""
    
    def __init__(self, include_extra: bool = True):
        super().__init__()
        self.include_extra = include_extra
    
    def format(self, record: logging.LogRecord) -> str:
        """Format log record as structured data"""
        # Create base log entry
        log_entry = {
            "timestamp": datetime.fromtimestamp(record.created).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
            "thread": record.thread,
            "process": record.process
        }
        
        # Add exception info if present
        if record.exc_info:
            log_entry["exception"] = {
                "type": record.exc_info[0].__name__,
                "message": str(record.exc_info[1]),
                "traceback": self.formatException(record.exc_info)
            }
        
        # Add stack trace if present
        if record.stack_info:
            log_entry["stack_trace"] = record.stack_info
        
        # Add extra fields
        if self.include_extra and hasattr(record, '__dict__'):
            extra_fields = {
                k: v for k, v in record.__dict__.items()
                if k not in {
                    'name', 'msg', 'args', 'levelname', 'levelno', 'pathname',
                    'filename', 'module', 'lineno', 'funcName', 'created',
                    'msecs', 'relativeCreated', 'thread', 'threadName',
                    'processName', 'process', 'getMessage', 'exc_info',
                    'exc_text', 'stack_info'
                }
            }
            if extra_fields:
                log_entry["extra"] = extra_fields
        
        return json.dumps(log_entry, default=str)


class ColoredFormatter(logging.Formatter):
    """Colored log formatter for console output"""
    
    # ANSI color codes
    COLORS = {
        'DEBUG': '\033[36m',      # Cyan
        'INFO': '\033[32m',       # Green
        'WARNING': '\033[33m',    # Yellow
        'ERROR': '\033[31m',      # Red
        'CRITICAL': '\033[35m',   # Magenta
        'RESET': '\033[0m'        # Reset
    }
    
    def __init__(self, use_colors: bool = True):
        super().__init__()
        self.use_colors = use_colors
    
    def format(self, record: logging.LogRecord) -> str:
        """Format log record with colors"""
        if self.use_colors and sys.stdout.isatty():
            color = self.COLORS.get(record.levelname, self.COLORS['RESET'])
            reset = self.COLORS['RESET']
            
            # Format with colors
            formatted = f"{color}[{record.levelname}]{reset} {self._format_message(record)}"
        else:
            formatted = f"[{record.levelname}] {self._format_message(record)}"
        
        return formatted
    
    def _format_message(self, record: logging.LogRecord) -> str:
        """Format the message part"""
        timestamp = datetime.fromtimestamp(record.created).strftime('%Y-%m-%d %H:%M:%S')
        return f"{timestamp} - {record.name} - {record.getMessage()}"


class LoggerManager:
    """Centralized logger management"""
    
    def __init__(self):
        self.loggers: Dict[str, logging.Logger] = {}
        self.handlers: Dict[str, logging.Handler] = {}
        self._lock = threading.Lock()
    
    def get_logger(
        self,
        name: str,
        level: Optional[LogLevel] = None,
        format_type: Optional[LogFormat] = None,
        file_path: Optional[str] = None,
        enable_rotation: bool = True,
        max_file_size: int = 10 * 1024 * 1024,  # 10MB
        backup_count: int = 5
    ) -> logging.Logger:
        """Get or create a logger with specified configuration"""
        with self._lock:
            if name in self.loggers:
                return self.loggers[name]
            
            # Create logger
            logger = logging.getLogger(name)
            
            # Set level
            if level:
                logger.setLevel(getattr(logging, level.value))
            
            # Clear existing handlers
            logger.handlers.clear()
            
            # Add console handler
            console_handler = self._create_console_handler(format_type)
            logger.addHandler(console_handler)
            
            # Add file handler if specified
            if file_path:
                file_handler = self._create_file_handler(
                    file_path,
                    format_type,
                    enable_rotation,
                    max_file_size,
                    backup_count
                )
                logger.addHandler(file_handler)
            
            # Prevent propagation to avoid duplicate logs
            logger.propagate = False
            
            self.loggers[name] = logger
            return logger
    
    def _create_console_handler(self, format_type: Optional[LogFormat]) -> logging.StreamHandler:
        """Create console handler"""
        handler_key = "console"
        
        if handler_key not in self.handlers:
            handler = logging.StreamHandler(sys.stdout)
            
            # Set formatter
            if format_type == LogFormat.JSON:
                formatter = StructuredFormatter()
            elif format_type == LogFormat.STRUCTURED:
                formatter = StructuredFormatter()
            else:
                formatter = ColoredFormatter()
            
            handler.setFormatter(formatter)
            self.handlers[handler_key] = handler
        
        return self.handlers[handler_key]
    
    def _create_file_handler(
        self,
        file_path: str,
        format_type: Optional[LogFormat],
        enable_rotation: bool,
        max_file_size: int,
        backup_count: int
    ) -> logging.Handler:
        """Create file handler"""
        handler_key = f"file_{file_path}"
        
        if handler_key not in self.handlers:
            # Create directory if it doesn't exist
            Path(file_path).parent.mkdir(parents=True, exist_ok=True)
            
            if enable_rotation:
                handler = logging.handlers.RotatingFileHandler(
                    file_path,
                    maxBytes=max_file_size,
                    backupCount=backup_count,
                    encoding='utf-8'
                )
            else:
                handler = logging.FileHandler(file_path, encoding='utf-8')
            
            # Set formatter
            if format_type == LogFormat.JSON:
                formatter = StructuredFormatter()
            elif format_type == LogFormat.STRUCTURED:
                formatter = StructuredFormatter()
            else:
                formatter = logging.Formatter(
                    '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                    datefmt='%Y-%m-%d %H:%M:%S'
                )
            
            handler.setFormatter(formatter)
            self.handlers[handler_key] = handler
        
        return self.handlers[handler_key]
    
    def set_level(self, logger_name: str, level: LogLevel):
        """Set log level for a specific logger"""
        if logger_name in self.loggers:
            self.loggers[logger_name].setLevel(getattr(logging, level.value))
    
    def add_handler(self, logger_name: str, handler: logging.Handler):
        """Add handler to a specific logger"""
        if logger_name in self.loggers:
            self.loggers[logger_name].addHandler(handler)
    
    def remove_handler(self, logger_name: str, handler: logging.Handler):
        """Remove handler from a specific logger"""
        if logger_name in self.loggers:
            self.loggers[logger_name].removeHandler(handler)
    
    def get_logger_stats(self) -> Dict[str, Any]:
        """Get logger statistics"""
        stats = {
            "total_loggers": len(self.loggers),
            "total_handlers": len(self.handlers),
            "loggers": {}
        }
        
        for name, logger in self.loggers.items():
            stats["loggers"][name] = {
                "level": logging.getLevelName(logger.level),
                "handlers_count": len(logger.handlers),
                "propagate": logger.propagate
            }
        
        return stats


class ContextualLogger:
    """Contextual logger that adds context to log messages"""
    
    def __init__(self, logger: logging.Logger, context: Dict[str, Any]):
        self.logger = logger
        self.context = context
    
    def _log_with_context(self, level: int, message: str, *args, **kwargs):
        """Log message with context"""
        extra = kwargs.get('extra', {})
        extra.update(self.context)
        kwargs['extra'] = extra
        self.logger.log(level, message, *args, **kwargs)
    
    def debug(self, message: str, *args, **kwargs):
        """Log debug message"""
        self._log_with_context(logging.DEBUG, message, *args, **kwargs)
    
    def info(self, message: str, *args, **kwargs):
        """Log info message"""
        self._log_with_context(logging.INFO, message, *args, **kwargs)
    
    def warning(self, message: str, *args, **kwargs):
        """Log warning message"""
        self._log_with_context(logging.WARNING, message, *args, **kwargs)
    
    def error(self, message: str, *args, **kwargs):
        """Log error message"""
        self._log_with_context(logging.ERROR, message, *args, **kwargs)
    
    def critical(self, message: str, *args, **kwargs):
        """Log critical message"""
        self._log_with_context(logging.CRITICAL, message, *args, **kwargs)
    
    def exception(self, message: str, *args, **kwargs):
        """Log exception message"""
        kwargs['exc_info'] = True
        self._log_with_context(logging.ERROR, message, *args, **kwargs)


# Global logger manager instance
_logger_manager: Optional[LoggerManager] = None


def get_logger_manager() -> LoggerManager:
    """Get global logger manager instance"""
    global _logger_manager
    if _logger_manager is None:
        _logger_manager = LoggerManager()
    return _logger_manager


def get_logger(
    name: str,
    level: Optional[LogLevel] = None,
    format_type: Optional[LogFormat] = None,
    file_path: Optional[str] = None
) -> logging.Logger:
    """Get logger with specified configuration"""
    return get_logger_manager().get_logger(
        name=name,
        level=level,
        format_type=format_type,
        file_path=file_path
    )


def setup_logging(
    level: LogLevel = LogLevel.INFO,
    format_type: LogFormat = LogFormat.TEXT,
    file_path: Optional[str] = None,
    enable_rotation: bool = True,
    max_file_size: int = 10 * 1024 * 1024,
    backup_count: int = 5
) -> logging.Logger:
    """Setup default logging configuration"""
    return get_logger(
        name="pull_request_bot",
        level=level,
        format_type=format_type,
        file_path=file_path
    )


@contextmanager
def log_context(logger: logging.Logger, **context):
    """Context manager for adding context to log messages"""
    contextual_logger = ContextualLogger(logger, context)
    yield contextual_logger


def log_function_call(func):
    """Decorator to log function calls"""
    def wrapper(*args, **kwargs):
        logger = get_logger(func.__module__)
        
        with log_context(logger, function=func.__name__):
            logger.debug(f"Calling {func.__name__} with args={len(args)}, kwargs={len(kwargs)}")
            
            try:
                result = func(*args, **kwargs)
                logger.debug(f"Completed {func.__name__} successfully")
                return result
            except Exception as e:
                logger.error(f"Error in {func.__name__}: {e}")
                raise
    
    return wrapper


def log_performance(func):
    """Decorator to log function performance"""
    import time
    
    def wrapper(*args, **kwargs):
        logger = get_logger(func.__module__)
        
        start_time = time.time()
        with log_context(logger, function=func.__name__):
            try:
                result = func(*args, **kwargs)
                execution_time = time.time() - start_time
                logger.info(f"Performance: {func.__name__} took {execution_time:.3f}s")
                return result
            except Exception as e:
                execution_time = time.time() - start_time
                logger.error(f"Performance: {func.__name__} failed after {execution_time:.3f}s: {e}")
                raise
    
    return wrapper


class LogCapture:
    """Capture log messages for testing"""
    
    def __init__(self, logger_name: str = None):
        self.logger_name = logger_name
        self.records = []
        self.handler = None
    
    def __enter__(self):
        self.handler = logging.Handler()
        self.handler.emit = self._capture_record
        
        if self.logger_name:
            logger = logging.getLogger(self.logger_name)
        else:
            logger = logging.getLogger()
        
        logger.addHandler(self.handler)
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.handler:
            if self.logger_name:
                logger = logging.getLogger(self.logger_name)
            else:
                logger = logging.getLogger()
            logger.removeHandler(self.handler)
    
    def _capture_record(self, record):
        """Capture log record"""
        self.records.append(record)
    
    def get_messages(self, level: Optional[str] = None) -> list:
        """Get captured messages"""
        messages = []
        for record in self.records:
            if level is None or record.levelname == level:
                messages.append(record.getMessage())
        return messages
    
    def clear(self):
        """Clear captured records"""
        self.records.clear()
