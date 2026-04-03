"""
Production-ready error handling and exception management
"""

import logging
import traceback
import sys
from typing import Dict, Any, Optional, List, Union
from datetime import datetime
from enum import Enum
import json
from pathlib import Path


class ErrorSeverity(Enum):
    """Error severity levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ErrorCategory(Enum):
    """Error categories"""
    AUTHENTICATION = "authentication"
    AUTHORIZATION = "authorization"
    NETWORK = "network"
    API = "api"
    VALIDATION = "validation"
    PROCESSING = "processing"
    CONFIGURATION = "configuration"
    SYSTEM = "system"
    BUSINESS_LOGIC = "business_logic"
    EXTERNAL_SERVICE = "external_service"


class BotError(Exception):
    """Base exception for all bot-related errors"""
    
    def __init__(
        self,
        message: str,
        category: ErrorCategory = ErrorCategory.SYSTEM,
        severity: ErrorSeverity = ErrorSeverity.MEDIUM,
        context: Optional[Dict[str, Any]] = None,
        cause: Optional[Exception] = None
    ):
        super().__init__(message)
        self.message = message
        self.category = category
        self.severity = severity
        self.context = context or {}
        self.cause = cause
        self.timestamp = datetime.utcnow()
        self.traceback_str = traceback.format_exc()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert error to dictionary for logging"""
        return {
            "error_type": self.__class__.__name__,
            "message": self.message,
            "category": self.category.value,
            "severity": self.severity.value,
            "context": self.context,
            "timestamp": self.timestamp.isoformat(),
            "cause": str(self.cause) if self.cause else None,
            "traceback": self.traceback_str
        }


class AuthenticationError(BotError):
    """Authentication-related errors"""
    
    def __init__(self, message: str, context: Optional[Dict[str, Any]] = None, cause: Optional[Exception] = None):
        super().__init__(
            message=message,
            category=ErrorCategory.AUTHENTICATION,
            severity=ErrorSeverity.HIGH,
            context=context,
            cause=cause
        )


class AuthorizationError(BotError):
    """Authorization-related errors"""
    
    def __init__(self, message: str, context: Optional[Dict[str, Any]] = None, cause: Optional[Exception] = None):
        super().__init__(
            message=message,
            category=ErrorCategory.AUTHORIZATION,
            severity=ErrorSeverity.HIGH,
            context=context,
            cause=cause
        )


class NetworkError(BotError):
    """Network-related errors"""
    
    def __init__(self, message: str, context: Optional[Dict[str, Any]] = None, cause: Optional[Exception] = None):
        super().__init__(
            message=message,
            category=ErrorCategory.NETWORK,
            severity=ErrorSeverity.MEDIUM,
            context=context,
            cause=cause
        )


class APIError(BotError):
    """API-related errors"""
    
    def __init__(
        self,
        message: str,
        status_code: Optional[int] = None,
        response_body: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None,
        cause: Optional[Exception] = None
    ):
        context = context or {}
        if status_code:
            context["status_code"] = status_code
        if response_body:
            context["response_body"] = response_body[:500]  # Limit response body length
        
        super().__init__(
            message=message,
            category=ErrorCategory.API,
            severity=ErrorSeverity.MEDIUM,
            context=context,
            cause=cause
        )


class ValidationError(BotError):
    """Validation-related errors"""
    
    def __init__(self, message: str, field: Optional[str] = None, value: Optional[Any] = None, context: Optional[Dict[str, Any]] = None):
        context = context or {}
        if field:
            context["field"] = field
        if value is not None:
            context["value"] = str(value)[:100]  # Limit value length
        
        super().__init__(
            message=message,
            category=ErrorCategory.VALIDATION,
            severity=ErrorSeverity.MEDIUM,
            context=context,
            cause=None
        )


class ProcessingError(BotError):
    """Processing-related errors"""
    
    def __init__(self, message: str, context: Optional[Dict[str, Any]] = None, cause: Optional[Exception] = None):
        super().__init__(
            message=message,
            category=ErrorCategory.PROCESSING,
            severity=ErrorSeverity.MEDIUM,
            context=context,
            cause=cause
        )


class ConfigurationError(BotError):
    """Configuration-related errors"""
    
    def __init__(self, message: str, config_key: Optional[str] = None, context: Optional[Dict[str, Any]] = None, cause: Optional[Exception] = None):
        context = context or {}
        if config_key:
            context["config_key"] = config_key
        
        super().__init__(
            message=message,
            category=ErrorCategory.CONFIGURATION,
            severity=ErrorSeverity.HIGH,
            context=context,
            cause=cause
        )


class SystemError(BotError):
    """System-related errors"""
    
    def __init__(self, message: str, context: Optional[Dict[str, Any]] = None, cause: Optional[Exception] = None):
        super().__init__(
            message=message,
            category=ErrorCategory.SYSTEM,
            severity=ErrorSeverity.HIGH,
            context=context,
            cause=cause
        )


class BusinessLogicError(BotError):
    """Business logic errors"""
    
    def __init__(self, message: str, context: Optional[Dict[str, Any]] = None, cause: Optional[Exception] = None):
        super().__init__(
            message=message,
            category=ErrorCategory.BUSINESS_LOGIC,
            severity=ErrorSeverity.MEDIUM,
            context=context,
            cause=cause
        )


class ExternalServiceError(BotError):
    """External service errors"""
    
    def __init__(
        self,
        message: str,
        service_name: Optional[str] = None,
        status_code: Optional[int] = None,
        context: Optional[Dict[str, Any]] = None,
        cause: Optional[Exception] = None
    ):
        context = context or {}
        if service_name:
            context["service_name"] = service_name
        if status_code:
            context["status_code"] = status_code
        
        super().__init__(
            message=message,
            category=ErrorCategory.EXTERNAL_SERVICE,
            severity=ErrorSeverity.MEDIUM,
            context=context,
            cause=cause
        )


class ErrorHandler:
    """Centralized error handling and reporting"""
    
    def __init__(self, logger: Optional[logging.Logger] = None):
        self.logger = logger or logging.getLogger(__name__)
        self.error_history: List[Dict[str, Any]] = []
        self.max_history_size = 1000
    
    def handle_error(
        self,
        error: Exception,
        context: Optional[Dict[str, Any]] = None,
        reraise: bool = True
    ) -> Optional[Dict[str, Any]]:
        """Handle an error with logging and optional reraising"""
        error_info = self._create_error_info(error, context)
        
        # Log the error
        self._log_error(error_info)
        
        # Store in history
        self._store_error(error_info)
        
        # Send to external services if configured
        self._notify_external_services(error_info)
        
        # Reraise if requested
        if reraise:
            raise error
        
        return error_info
    
    def _create_error_info(self, error: Exception, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Create error information dictionary"""
        if isinstance(error, BotError):
            error_info = error.to_dict()
        else:
            error_info = {
                "error_type": error.__class__.__name__,
                "message": str(error),
                "category": ErrorCategory.SYSTEM.value,
                "severity": ErrorSeverity.MEDIUM.value,
                "context": context or {},
                "timestamp": datetime.utcnow().isoformat(),
                "cause": str(error.__cause__) if error.__cause__ else None,
                "traceback": traceback.format_exc()
            }
        
        # Add additional context
        if context:
            error_info["context"].update(context)
        
        return error_info
    
    def _log_error(self, error_info: Dict[str, Any]):
        """Log error with appropriate level"""
        severity = ErrorSeverity(error_info["severity"])
        
        if severity == ErrorSeverity.CRITICAL:
            self.logger.critical(f"CRITICAL ERROR: {error_info['message']}", extra=error_info)
        elif severity == ErrorSeverity.HIGH:
            self.logger.error(f"HIGH SEVERITY ERROR: {error_info['message']}", extra=error_info)
        elif severity == ErrorSeverity.MEDIUM:
            self.logger.error(f"MEDIUM SEVERITY ERROR: {error_info['message']}", extra=error_info)
        else:
            self.logger.warning(f"LOW SEVERITY ERROR: {error_info['message']}", extra=error_info)
    
    def _store_error(self, error_info: Dict[str, Any]):
        """Store error in history"""
        self.error_history.append(error_info)
        
        # Maintain history size
        if len(self.error_history) > self.max_history_size:
            self.error_history = self.error_history[-self.max_history_size:]
    
    def _notify_external_services(self, error_info: Dict[str, Any]):
        """Send error notifications to external services"""
        try:
            # Send to monitoring system
            self._send_to_monitoring(error_info)
            
            # Send to notification services
            self._send_notifications(error_info)
            
        except Exception as e:
            self.logger.error(f"Failed to send error notifications: {e}")
    
    def _send_to_monitoring(self, error_info: Dict[str, Any]):
        """Send error to monitoring system"""
        # Implementation depends on monitoring system used
        # This could integrate with Prometheus, Datadog, etc.
        pass
    
    def _send_notifications(self, error_info: Dict[str, Any]):
        """Send error notifications"""
        # Implementation depends on notification system used
        # This could integrate with Slack, email, etc.
        severity = ErrorSeverity(error_info["severity"])
        
        # Only notify for high and critical severity
        if severity in [ErrorSeverity.HIGH, ErrorSeverity.CRITICAL]:
            self._send_slack_notification(error_info)
            self._send_email_notification(error_info)
    
    def _send_slack_notification(self, error_info: Dict[str, Any]):
        """Send Slack notification"""
        try:
            from bot.config import get_config
            config = get_config()
            
            if config.notifications.enable_slack and config.notifications.slack_webhook_url:
                import requests
                
                payload = {
                    "text": f"🚨 Pull Request Bot Error ({error_info['severity'].upper()})",
                    "attachments": [
                        {
                            "color": "danger" if error_info['severity'] == 'critical' else "warning",
                            "fields": [
                                {
                                    "title": "Error Type",
                                    "value": error_info['error_type'],
                                    "short": True
                                },
                                {
                                    "title": "Category",
                                    "value": error_info['category'],
                                    "short": True
                                },
                                {
                                    "title": "Message",
                                    "value": error_info['message'],
                                    "short": False
                                },
                                {
                                    "title": "Timestamp",
                                    "value": error_info['timestamp'],
                                    "short": True
                                }
                            ]
                        }
                    ]
                }
                
                response = requests.post(
                    config.notifications.slack_webhook_url,
                    json=payload,
                    timeout=10
                )
                
                if response.status_code != 200:
                    self.logger.error(f"Failed to send Slack notification: {response.status_code}")
        
        except Exception as e:
            self.logger.error(f"Error sending Slack notification: {e}")
    
    def _send_email_notification(self, error_info: Dict[str, Any]):
        """Send email notification"""
        try:
            from bot.config import get_config
            config = get_config()
            
            if config.notifications.enable_email and all([
                config.notifications.smtp_host,
                config.notifications.smtp_username,
                config.notifications.smtp_password
            ]):
                import smtplib
                from email.mime.text import MIMEText
                from email.mime.multipart import MIMEMultipart
                
                # Create email
                msg = MIMEMultipart()
                msg['From'] = config.notifications.smtp_username
                msg['To'] = config.notifications.smtp_username  # Send to self
                msg['Subject'] = f"Pull Request Bot Error: {error_info['error_type']}"
                
                # Email body
                body = f"""
Error Details:
- Type: {error_info['error_type']}
- Category: {error_info['category']}
- Severity: {error_info['severity']}
- Message: {error_info['message']}
- Timestamp: {error_info['timestamp']}
- Context: {json.dumps(error_info['context'], indent=2)}

Traceback:
{error_info['traceback']}
"""
                
                msg.attach(MIMEText(body, 'plain'))
                
                # Send email
                server = smtplib.SMTP(config.notifications.smtp_host, config.notifications.smtp_port)
                if config.notifications.smtp_use_tls:
                    server.starttls()
                
                server.login(config.notifications.smtp_username, config.notifications.smtp_password)
                server.send_message(msg)
                server.quit()
        
        except Exception as e:
            self.logger.error(f"Error sending email notification: {e}")
    
    def get_error_statistics(self) -> Dict[str, Any]:
        """Get error statistics"""
        if not self.error_history:
            return {
                "total_errors": 0,
                "by_category": {},
                "by_severity": {},
                "by_type": {},
                "recent_errors": []
            }
        
        # Calculate statistics
        by_category = {}
        by_severity = {}
        by_type = {}
        
        for error in self.error_history:
            # Count by category
            category = error["category"]
            by_category[category] = by_category.get(category, 0) + 1
            
            # Count by severity
            severity = error["severity"]
            by_severity[severity] = by_severity.get(severity, 0) + 1
            
            # Count by type
            error_type = error["error_type"]
            by_type[error_type] = by_type.get(error_type, 0) + 1
        
        return {
            "total_errors": len(self.error_history),
            "by_category": by_category,
            "by_severity": by_severity,
            "by_type": by_type,
            "recent_errors": self.error_history[-10:]  # Last 10 errors
        }
    
    def clear_history(self):
        """Clear error history"""
        self.error_history.clear()
        self.logger.info("Error history cleared")


# Global error handler instance
_error_handler: Optional[ErrorHandler] = None


def get_error_handler() -> ErrorHandler:
    """Get global error handler instance"""
    global _error_handler
    if _error_handler is None:
        _error_handler = ErrorHandler()
    return _error_handler


def handle_error(
    error: Exception,
    context: Optional[Dict[str, Any]] = None,
    reraise: bool = True
) -> Optional[Dict[str, Any]]:
    """Handle an error using the global error handler"""
    return get_error_handler().handle_error(error, context, reraise)


def safe_execute(
    func,
    *args,
    default_return: Any = None,
    context: Optional[Dict[str, Any]] = None,
    reraise: bool = False
) -> Any:
    """Safely execute a function with error handling"""
    try:
        return func(*args)
    except Exception as e:
        handle_error(e, context or {"function": func.__name__}, reraise)
        return default_return


# Decorator for error handling
def error_handler(
    default_return: Any = None,
    reraise: bool = False,
    context: Optional[Dict[str, Any]] = None
):
    """Decorator for automatic error handling"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                func_context = context or {"function": func.__name__}
                handle_error(e, func_context, reraise)
                return default_return
        return wrapper
    return decorator
