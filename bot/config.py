"""
Production-ready configuration management for Pull Request Bot
"""

import os
import yaml
import logging
from typing import Dict, Any, Optional, Union
from pathlib import Path
from dataclasses import dataclass, field
from enum import Enum
import json
from datetime import datetime, timedelta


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


@dataclass
class GitHubConfig:
    """GitHub API configuration"""
    token: str = field(default_factory=lambda: os.getenv("GITHUB_TOKEN", ""))
    repository: str = field(default_factory=lambda: os.getenv("GITHUB_REPOSITORY", ""))
    api_version: str = field(default_factory=lambda: os.getenv("GITHUB_API_VERSION", "2022-11-28"))
    rate_limit: int = field(default_factory=lambda: int(os.getenv("GITHUB_RATE_LIMIT", "30")))
    timeout: int = field(default_factory=lambda: int(os.getenv("REQUEST_TIMEOUT", "30")))
    max_retry_attempts: int = field(default_factory=lambda: int(os.getenv("MAX_RETRY_ATTEMPTS", "3")))
    retry_backoff_multiplier: float = field(default_factory=lambda: float(os.getenv("RETRY_BACKOFF_MULTIPLIER", "2.0")))
    max_concurrent_calls: int = field(default_factory=lambda: int(os.getenv("MAX_CONCURRENT_API_CALLS", "5")))


@dataclass
class LoggingConfig:
    """Logging configuration"""
    level: LogLevel = field(default_factory=lambda: LogLevel(os.getenv("LOG_LEVEL", "INFO")))
    format: LogFormat = field(default_factory=lambda: LogFormat(os.getenv("LOG_FORMAT", "text")))
    file_path: Optional[str] = field(default_factory=lambda: os.getenv("LOG_FILE"))
    structured: bool = field(default_factory=lambda: os.getenv("STRUCTURED_LOGGING", "true").lower() == "true")
    enable_rotation: bool = field(default_factory=lambda: os.getenv("LOG_ROTATION", "true").lower() == "true")
    max_file_size: int = field(default_factory=lambda: int(os.getenv("LOG_MAX_FILE_SIZE", "10485760")))  # 10MB
    backup_count: int = field(default_factory=lambda: int(os.getenv("LOG_BACKUP_COUNT", "5")))


@dataclass
class MonitoringConfig:
    """Monitoring configuration"""
    enabled: bool = field(default_factory=lambda: os.getenv("ENABLE_METRICS", "true").lower() == "true")
    export_enabled: bool = field(default_factory=lambda: os.getenv("EXPORT_METRICS", "false").lower() == "true")
    export_dir: str = field(default_factory=lambda: os.getenv("METRICS_DIR", "./metrics"))
    server_enabled: bool = field(default_factory=lambda: os.getenv("ENABLE_MONITORING_SERVER", "false").lower() == "true")
    server_host: str = field(default_factory=lambda: os.getenv("MONITORING_HOST", "0.0.0.0"))
    server_port: int = field(default_factory=lambda: int(os.getenv("MONITORING_PORT", "8080")))
    health_check_interval: int = field(default_factory=lambda: int(os.getenv("HEALTH_CHECK_INTERVAL", "30")))


@dataclass
class PerformanceConfig:
    """Performance configuration"""
    cache_ttl: int = field(default_factory=lambda: int(os.getenv("CACHE_TTL", "300")))
    max_file_size_mb: int = field(default_factory=lambda: int(os.getenv("MAX_FILE_SIZE_MB", "10")))
    code_quality_threshold: float = field(default_factory=lambda: float(os.getenv("CODE_QUALITY_THRESHOLD", "70.0")))
    lazy_loading: bool = field(default_factory=lambda: os.getenv("LAZY_LOADING", "true").lower() == "true")
    enable_profiling: bool = field(default_factory=lambda: os.getenv("ENABLE_PROFILING", "false").lower() == "true")


@dataclass
class ModelConfig:
    """ML model configuration"""
    codebert_model: str = field(default_factory=lambda: os.getenv("CODEBERT_MODEL", "microsoft/codebert-base"))
    bart_model: str = field(default_factory=lambda: os.getenv("BART_MODEL", "facebook/bart-large-cnn"))
    pegasus_model: str = field(default_factory=lambda: os.getenv("PEGASUS_MODEL", "google/pegasus-xsum"))
    device: str = field(default_factory=lambda: os.getenv("MODEL_DEVICE", "auto"))
    batch_size: int = field(default_factory=lambda: int(os.getenv("MODEL_BATCH_SIZE", "1")))
    max_sequence_length: int = field(default_factory=lambda: int(os.getenv("MAX_SEQUENCE_LENGTH", "512")))


@dataclass
class SecurityConfig:
    """Security configuration"""
    mask_tokens: bool = field(default_factory=lambda: os.getenv("MASK_TOKENS", "true").lower() == "true")
    enable_path_validation: bool = field(default_factory=lambda: os.getenv("ENABLE_PATH_VALIDATION", "true").lower() == "true")
    enable_input_validation: bool = field(default_factory=lambda: os.getenv("ENABLE_INPUT_VALIDATION", "true").lower() == "true")
    allowed_file_types: list = field(default_factory=list)
    max_content_length: int = field(default_factory=lambda: int(os.getenv("MAX_CONTENT_LENGTH", "1000000")))


@dataclass
class FeatureFlags:
    """Feature flags configuration"""
    enable_complexity_analysis: bool = field(default_factory=lambda: os.getenv("ENABLE_COMPLEXITY_ANALYSIS", "true").lower() == "true")
    enable_sentiment_analysis: bool = field(default_factory=lambda: os.getenv("ENABLE_SENTIMENT_ANALYSIS", "true").lower() == "true")
    enable_llm_feedback: bool = field(default_factory=lambda: os.getenv("ENABLE_LLM_FEEDBACK", "true").lower() == "true")
    enable_diff_summarization: bool = field(default_factory=lambda: os.getenv("ENABLE_DIFF_SUMMARIZATION", "true").lower() == "true")
    enable_nlp_analysis: bool = field(default_factory=lambda: os.getenv("ENABLE_NLP_ANALYSIS", "true").lower() == "true")


@dataclass
class NotificationConfig:
    """Notification configuration"""
    enable_slack: bool = field(default_factory=lambda: os.getenv("ENABLE_SLACK_NOTIFICATIONS", "false").lower() == "true")
    slack_webhook_url: str = field(default_factory=lambda: os.getenv("SLACK_WEBHOOK_URL", ""))
    enable_email: bool = field(default_factory=lambda: os.getenv("ENABLE_EMAIL_NOTIFICATIONS", "false").lower() == "true")
    smtp_host: str = field(default_factory=lambda: os.getenv("SMTP_HOST", ""))
    smtp_port: int = field(default_factory=lambda: int(os.getenv("SMTP_PORT", "587")))
    smtp_username: str = field(default_factory=lambda: os.getenv("SMTP_USERNAME", ""))
    smtp_password: str = field(default_factory=lambda: os.getenv("SMTP_PASSWORD", ""))
    smtp_use_tls: bool = field(default_factory=lambda: os.getenv("SMTP_USE_TLS", "true").lower() == "true")


@dataclass
class AdvancedConfig:
    """Advanced configuration"""
    config_file_path: str = field(default_factory=lambda: os.getenv("CONFIG_FILE_PATH", ".github/pr-bot-config.yml"))
    enable_config_reload: bool = field(default_factory=lambda: os.getenv("ENABLE_CONFIG_RELOAD", "false").lower() == "true")
    config_reload_interval: int = field(default_factory=lambda: int(os.getenv("CONFIG_RELOAD_INTERVAL", "60")))
    enable_graceful_shutdown: bool = field(default_factory=lambda: os.getenv("ENABLE_GRACEFUL_SHUTDOWN", "true").lower() == "true")
    shutdown_timeout: int = field(default_factory=lambda: int(os.getenv("SHUTDOWN_TIMEOUT", "30")))
    debug_mode: bool = field(default_factory=lambda: os.getenv("DEBUG", "false").lower() == "true")
    mock_external_services: bool = field(default_factory=lambda: os.getenv("MOCK_EXTERNAL_SERVICES", "false").lower() == "true")


@dataclass
class BotConfig:
    """Main bot configuration"""
    github: GitHubConfig = field(default_factory=GitHubConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)
    monitoring: MonitoringConfig = field(default_factory=MonitoringConfig)
    performance: PerformanceConfig = field(default_factory=PerformanceConfig)
    models: ModelConfig = field(default_factory=ModelConfig)
    security: SecurityConfig = field(default_factory=SecurityConfig)
    features: FeatureFlags = field(default_factory=FeatureFlags)
    notifications: NotificationConfig = field(default_factory=NotificationConfig)
    advanced: AdvancedConfig = field(default_factory=AdvancedConfig)
    
    # Runtime configuration
    environment: str = field(default_factory=lambda: os.getenv("ENVIRONMENT", "production"))
    version: str = field(default="1.0.0")
    started_at: datetime = field(default_factory=datetime.now)
    
    def __post_init__(self):
        """Post-initialization validation and setup"""
        self._validate_configuration()
        self._setup_logging()
    
    def _validate_configuration(self):
        """Validate configuration values"""
        # Validate GitHub token
        if not self.github.token:
            raise ValueError("GITHUB_TOKEN is required")
        
        # Validate log level
        if self.logging.level not in LogLevel:
            raise ValueError(f"Invalid log level: {self.logging.level}")
        
        # Validate log format
        if self.logging.format not in LogFormat:
            raise ValueError(f"Invalid log format: {self.logging.format}")
        
        # Validate numeric values
        if self.github.rate_limit <= 0:
            raise ValueError("GitHub rate limit must be positive")
        
        if self.performance.max_file_size_mb <= 0:
            raise ValueError("Max file size must be positive")
        
        if not 0 <= self.performance.code_quality_threshold <= 100:
            raise ValueError("Code quality threshold must be between 0 and 100")
    
    def _setup_logging(self):
        """Setup logging based on configuration"""
        import sys
        
        # Create logger
        logger = logging.getLogger("pull_request_bot")
        logger.setLevel(getattr(logging, self.logging.level.value))
        
        # Clear existing handlers
        logger.handlers.clear()
        
        # Create formatter
        if self.logging.format == LogFormat.JSON:
            formatter = self._create_json_formatter()
        else:
            formatter = self._create_text_formatter()
        
        # Add console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
        
        # Add file handler if configured
        if self.logging.file_path:
            from logging.handlers import RotatingFileHandler
            
            file_handler = RotatingFileHandler(
                self.logging.file_path,
                maxBytes=self.logging.max_file_size,
                backupCount=self.logging.backup_count
            )
            file_handler.setFormatter(formatter)
            logger.addHandler(file_handler)
    
    def _create_text_formatter(self) -> logging.Formatter:
        """Create text log formatter"""
        return logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
    
    def _create_json_formatter(self) -> logging.Formatter:
        """Create JSON log formatter"""
        try:
            from pythonjsonlogger import jsonlogger
            return jsonlogger.JsonFormatter(
                '%(asctime)s %(name)s %(levelname)s %(message)s %(pathname)s %(lineno)d'
            )
        except ImportError:
            # Fallback to text formatter if pythonjsonlogger not available
            return self._create_text_formatter()
    
    @classmethod
    def from_file(cls, config_path: str) -> 'BotConfig':
        """Load configuration from YAML file"""
        try:
            with open(config_path, 'r') as f:
                config_data = yaml.safe_load(f)
            
            return cls.from_dict(config_data)
        
        except FileNotFoundError:
            raise ConfigurationError(f"Configuration file not found: {config_path}")
        except yaml.YAMLError as e:
            raise ConfigurationError(f"Invalid YAML configuration: {e}")
    
    @classmethod
    def from_dict(cls, config_data: Dict[str, Any]) -> 'BotConfig':
        """Create configuration from dictionary"""
        # Extract configuration sections
        github_config = config_data.get('github', {})
        logging_config = config_data.get('logging', {})
        monitoring_config = config_data.get('monitoring', {})
        performance_config = config_data.get('performance', {})
        model_config = config_data.get('models', {})
        security_config = config_data.get('security', {})
        feature_config = config_data.get('features', {})
        notification_config = config_data.get('notifications', {})
        advanced_config = config_data.get('advanced', {})
        
        return cls(
            github=GitHubConfig(**github_config),
            logging=LoggingConfig(**logging_config),
            monitoring=MonitoringConfig(**monitoring_config),
            performance=PerformanceConfig(**performance_config),
            models=ModelConfig(**model_config),
            security=SecurityConfig(**security_config),
            features=FeatureFlags(**feature_config),
            notifications=NotificationConfig(**notification_config),
            advanced=AdvancedConfig(**advanced_config)
        )
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to dictionary"""
        return {
            'github': self.github.__dict__,
            'logging': self.logging.__dict__,
            'monitoring': self.monitoring.__dict__,
            'performance': self.performance.__dict__,
            'models': self.models.__dict__,
            'security': self.security.__dict__,
            'features': self.features.__dict__,
            'notifications': self.notifications.__dict__,
            'advanced': self.advanced.__dict__,
            'environment': self.environment,
            'version': self.version,
            'started_at': self.started_at.isoformat()
        }
    
    def reload(self):
        """Reload configuration from file"""
        if self.advanced.enable_config_reload:
            try:
                new_config = self.from_file(self.advanced.config_file_path)
                # Update current configuration
                self.__dict__.update(new_config.__dict__)
                logging.info("Configuration reloaded successfully")
            except Exception as e:
                logging.error(f"Failed to reload configuration: {e}")
                raise ConfigurationError(f"Configuration reload failed: {e}")


class ConfigurationError(Exception):
    """Configuration-related errors"""
    pass


# Global configuration instance
_config: Optional[BotConfig] = None


def get_config() -> BotConfig:
    """Get global configuration instance"""
    global _config
    if _config is None:
        _config = BotConfig()
    return _config


def load_config(config_path: Optional[str] = None) -> BotConfig:
    """Load configuration from file or environment"""
    global _config
    
    if config_path is None:
        config_path = os.getenv("CONFIG_FILE_PATH", ".github/pr-bot-config.yml")
    
    if os.path.exists(config_path):
        _config = BotConfig.from_file(config_path)
    else:
        _config = BotConfig()
    
    return _config


def reload_config():
    """Reload global configuration"""
    global _config
    if _config:
        _config.reload()
