"""
Production-ready environment variable management
"""

import os
import logging
from typing import Dict, Any, Optional, Union, List
from pathlib import Path
from dataclasses import dataclass
from enum import Enum
import json


class Environment(Enum):
    """Environment types"""
    DEVELOPMENT = "development"
    TESTING = "testing"
    STAGING = "staging"
    PRODUCTION = "production"


@dataclass
class EnvironmentVariable:
    """Environment variable definition"""
    name: str
    description: str
    required: bool = True
    default: Optional[Union[str, int, float, bool]] = None
    type: type = str
    choices: Optional[List[str]] = None
    validator: Optional[callable] = None


class EnvironmentManager:
    """Centralized environment variable management"""
    
    def __init__(self, env_file: Optional[str] = None):
        self.env_file = env_file
        self.logger = logging.getLogger(__name__)
        self.variables: Dict[str, EnvironmentVariable] = {}
        self._load_default_variables()
        
        if env_file and os.path.exists(env_file):
            self._load_env_file(env_file)
    
    def _load_default_variables(self):
        """Load default environment variable definitions"""
        
        # GitHub Configuration
        self.register(EnvironmentVariable(
            name="GITHUB_TOKEN",
            description="GitHub token with repository access",
            required=True,
            type=str
        ))
        
        self.register(EnvironmentVariable(
            name="GITHUB_REPOSITORY",
            description="GitHub repository in format 'owner/repo'",
            required=False,
            default="",
            type=str
        ))
        
        self.register(EnvironmentVariable(
            name="GITHUB_API_VERSION",
            description="GitHub API version",
            required=False,
            default="2022-11-28",
            type=str
        ))
        
        # Logging Configuration
        self.register(EnvironmentVariable(
            name="LOG_LEVEL",
            description="Log level",
            required=False,
            default="INFO",
            type=str,
            choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        ))
        
        self.register(EnvironmentVariable(
            name="LOG_FORMAT",
            description="Log format",
            required=False,
            default="text",
            type=str,
            choices=["text", "json", "structured"]
        ))
        
        self.register(EnvironmentVariable(
            name="LOG_FILE",
            description="Log file path",
            required=False,
            default="",
            type=str
        ))
        
        # Monitoring Configuration
        self.register(EnvironmentVariable(
            name="ENABLE_METRICS",
            description="Enable metrics collection",
            required=False,
            default="true",
            type=str,
            validator=lambda x: x.lower() in ["true", "false"]
        ))
        
        self.register(EnvironmentVariable(
            name="EXPORT_METRICS",
            description="Export metrics to files",
            required=False,
            default="false",
            type=str,
            validator=lambda x: x.lower() in ["true", "false"]
        ))
        
        self.register(EnvironmentVariable(
            name="METRICS_DIR",
            description="Metrics export directory",
            required=False,
            default="./metrics",
            type=str
        ))
        
        # Performance Configuration
        self.register(EnvironmentVariable(
            name="GITHUB_RATE_LIMIT",
            description="GitHub API rate limit per minute",
            required=False,
            default="30",
            type=int,
            validator=lambda x: int(x) > 0
        ))
        
        self.register(EnvironmentVariable(
            name="CACHE_TTL",
            description="Cache TTL in seconds",
            required=False,
            default="300",
            type=int,
            validator=lambda x: int(x) > 0
        ))
        
        self.register(EnvironmentVariable(
            name="MAX_FILE_SIZE_MB",
            description="Maximum file size in MB",
            required=False,
            default="10",
            type=int,
            validator=lambda x: int(x) > 0
        ))
        
        self.register(EnvironmentVariable(
            name="CODE_QUALITY_THRESHOLD",
            description="Code quality threshold",
            required=False,
            default="70",
            type=float,
            validator=lambda x: 0 <= float(x) <= 100
        ))
        
        # Model Configuration
        self.register(EnvironmentVariable(
            name="CODEBERT_MODEL",
            description="CodeBERT model name",
            required=False,
            default="microsoft/codebert-base",
            type=str
        ))
        
        self.register(EnvironmentVariable(
            name="BART_MODEL",
            description="BART model name",
            required=False,
            default="facebook/bart-large-cnn",
            type=str
        ))
        
        self.register(EnvironmentVariable(
            name="PEGASUS_MODEL",
            description="Pegasus model name",
            required=False,
            default="google/pegasus-xsum",
            type=str
        ))
        
        # Security Configuration
        self.register(EnvironmentVariable(
            name="MASK_TOKENS",
            description="Mask tokens in logs",
            required=False,
            default="true",
            type=str,
            validator=lambda x: x.lower() in ["true", "false"]
        ))
        
        self.register(EnvironmentVariable(
            name="ENABLE_PATH_VALIDATION",
            description="Enable path validation",
            required=False,
            default="true",
            type=str,
            validator=lambda x: x.lower() in ["true", "false"]
        ))
        
        # Feature Flags
        self.register(EnvironmentVariable(
            name="ENABLE_COMPLEXITY_ANALYSIS",
            description="Enable complexity analysis",
            required=False,
            default="true",
            type=str,
            validator=lambda x: x.lower() in ["true", "false"]
        ))
        
        self.register(EnvironmentVariable(
            name="ENABLE_SENTIMENT_ANALYSIS",
            description="Enable sentiment analysis",
            required=False,
            default="true",
            type=str,
            validator=lambda x: x.lower() in ["true", "false"]
        ))
        
        self.register(EnvironmentVariable(
            name="ENABLE_LLM_FEEDBACK",
            description="Enable LLM feedback",
            required=False,
            default="true",
            type=str,
            validator=lambda x: x.lower() in ["true", "false"]
        ))
        
        # Environment
        self.register(EnvironmentVariable(
            name="ENVIRONMENT",
            description="Application environment",
            required=False,
            default="production",
            type=str,
            choices=["development", "testing", "staging", "production"]
        ))
        
        self.register(EnvironmentVariable(
            name="DEBUG",
            description="Enable debug mode",
            required=False,
            default="false",
            type=str,
            validator=lambda x: x.lower() in ["true", "false"]
        ))
        
        # Database Configuration (if needed)
        self.register(EnvironmentVariable(
            name="DATABASE_URL",
            description="Database connection URL",
            required=False,
            default="",
            type=str
        ))
        
        # Redis Configuration (if needed)
        self.register(EnvironmentVariable(
            name="REDIS_URL",
            description="Redis connection URL",
            required=False,
            default="",
            type=str
        ))
        
        # Notification Configuration
        self.register(EnvironmentVariable(
            name="ENABLE_SLACK_NOTIFICATIONS",
            description="Enable Slack notifications",
            required=False,
            default="false",
            type=str,
            validator=lambda x: x.lower() in ["true", "false"]
        ))
        
        self.register(EnvironmentVariable(
            name="SLACK_WEBHOOK_URL",
            description="Slack webhook URL",
            required=False,
            default="",
            type=str
        ))
    
    def register(self, variable: EnvironmentVariable):
        """Register an environment variable"""
        self.variables[variable.name] = variable
    
    def get(self, name: str, default: Optional[Any] = None) -> Any:
        """Get environment variable value with type conversion"""
        if name not in self.variables:
            raise ValueError(f"Unknown environment variable: {name}")
        
        variable = self.variables[name]
        value = os.getenv(name, default or variable.default)
        
        if value is None:
            if variable.required:
                raise ValueError(f"Required environment variable {name} is not set")
            return None
        
        # Type conversion
        try:
            if variable.type == bool:
                if isinstance(value, str):
                    return value.lower() in ["true", "1", "yes", "on"]
                return bool(value)
            elif variable.type == int:
                return int(value)
            elif variable.type == float:
                return float(value)
            else:
                return str(value)
        except (ValueError, TypeError) as e:
            raise ValueError(f"Invalid value for {name}: {value}. Expected {variable.type.__name__}") from e
        
        # Validation
        if variable.choices and value not in variable.choices:
            raise ValueError(f"Invalid value for {name}: {value}. Must be one of {variable.choices}")
        
        if variable.validator and not variable.validator(value):
            raise ValueError(f"Validation failed for {name}: {value}")
        
        return value
    
    def get_str(self, name: str, default: Optional[str] = None) -> str:
        """Get string environment variable"""
        return str(self.get(name, default))
    
    def get_int(self, name: str, default: Optional[int] = None) -> int:
        """Get integer environment variable"""
        return int(self.get(name, default))
    
    def get_float(self, name: str, default: Optional[float] = None) -> float:
        """Get float environment variable"""
        return float(self.get(name, default))
    
    def get_bool(self, name: str, default: Optional[bool] = None) -> bool:
        """Get boolean environment variable"""
        value = self.get(name, default)
        if isinstance(value, str):
            return value.lower() in ["true", "1", "yes", "on"]
        return bool(value)
    
    def validate_all(self) -> Dict[str, List[str]]:
        """Validate all environment variables"""
        errors = {}
        
        for name, variable in self.variables.items():
            variable_errors = []
            
            try:
                self.get(name)
            except ValueError as e:
                variable_errors.append(str(e))
            
            if variable_errors:
                errors[name] = variable_errors
        
        return errors
    
    def get_environment(self) -> Environment:
        """Get current environment"""
        env_str = self.get_str("ENVIRONMENT", "production")
        return Environment(env_str.lower())
    
    def is_development(self) -> bool:
        """Check if running in development environment"""
        return self.get_environment() == Environment.DEVELOPMENT
    
    def is_production(self) -> bool:
        """Check if running in production environment"""
        return self.get_environment() == Environment.PRODUCTION
    
    def _load_env_file(self, env_file: str):
        """Load environment variables from file"""
        try:
            with open(env_file, 'r') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#') and '=' in line:
                        key, value = line.split('=', 1)
                        key = key.strip()
                        value = value.strip()
                        
                        # Remove quotes if present
                        if value.startswith('"') and value.endswith('"'):
                            value = value[1:-1]
                        elif value.startswith("'") and value.endswith("'"):
                            value = value[1:-1]
                        
                        os.environ[key] = value
                        
            self.logger.info(f"Loaded environment variables from {env_file}")
            
        except Exception as e:
            self.logger.error(f"Failed to load environment file {env_file}: {e}")
    
    def export_to_file(self, file_path: str):
        """Export current environment variables to file"""
        try:
            env_data = {}
            for name in self.variables:
                value = os.getenv(name)
                if value is not None:
                    env_data[name] = value
            
            with open(file_path, 'w') as f:
                for name, value in env_data.items():
                    f.write(f"{name}={value}\n")
            
            self.logger.info(f"Exported environment variables to {file_path}")
            
        except Exception as e:
            self.logger.error(f"Failed to export environment variables: {e}")
    
    def get_documentation(self) -> str:
        """Generate documentation for all environment variables"""
        doc = "# Environment Variables Documentation\n\n"
        
        # Group by category
        categories = {}
        for name, variable in self.variables.items():
            category = self._get_category(name)
            if category not in categories:
                categories[category] = []
            categories[category].append((name, variable))
        
        for category, variables in categories.items():
            doc += f"## {category}\n\n"
            for name, variable in variables:
                doc += f"### {name}\n"
                doc += f"**Description**: {variable.description}\n"
                doc += f"**Required**: {'Yes' if variable.required else 'No'}\n"
                if variable.default is not None:
                    doc += f"**Default**: `{variable.default}`\n"
                doc += f"**Type**: `{variable.type.__name__}`\n"
                if variable.choices:
                    doc += f"**Choices**: {', '.join(f'`{choice}`' for choice in variable.choices)}\n"
                doc += "\n"
        
        return doc
    
    def _get_category(self, name: str) -> str:
        """Get category for environment variable"""
        if "GITHUB" in name:
            return "GitHub Configuration"
        elif "LOG" in name:
            return "Logging Configuration"
        elif "METRICS" in name or "MONITORING" in name:
            return "Monitoring Configuration"
        elif "RATE_LIMIT" in name or "CACHE" in name or "PERFORMANCE" in name:
            return "Performance Configuration"
        elif "MODEL" in name:
            return "Model Configuration"
        elif "SECURITY" in name or "TOKEN" in name:
            return "Security Configuration"
        elif "ENABLE_" in name:
            return "Feature Flags"
        elif "DATABASE" in name or "REDIS" in name:
            return "Database Configuration"
        elif "SLACK" in name or "NOTIFICATION" in name:
            return "Notification Configuration"
        else:
            return "General Configuration"


# Global environment manager instance
_env_manager: Optional[EnvironmentManager] = None


def get_env_manager(env_file: Optional[str] = None) -> EnvironmentManager:
    """Get global environment manager instance"""
    global _env_manager
    if _env_manager is None:
        _env_manager = EnvironmentManager(env_file)
    return _env_manager


def load_env_file(env_file: str) -> EnvironmentManager:
    """Load environment from file"""
    return EnvironmentManager(env_file)


def get_env(name: str, default: Optional[Any] = None) -> Any:
    """Get environment variable"""
    return get_env_manager().get(name, default)


def get_env_str(name: str, default: Optional[str] = None) -> str:
    """Get string environment variable"""
    return get_env_manager().get_str(name, default)


def get_env_int(name: str, default: Optional[int] = None) -> int:
    """Get integer environment variable"""
    return get_env_manager().get_int(name, default)


def get_env_float(name: str, default: Optional[float] = None) -> float:
    """Get float environment variable"""
    return get_env_manager().get_float(name, default)


def get_env_bool(name: str, default: Optional[bool] = None) -> bool:
    """Get boolean environment variable"""
    return get_env_manager().get_bool(name, default)


def validate_environment() -> Dict[str, List[str]]:
    """Validate all environment variables"""
    return get_env_manager().validate_all()


def is_development() -> bool:
    """Check if running in development environment"""
    return get_env_manager().is_development()


def is_production() -> bool:
    """Check if running in production environment"""
    return get_env_manager().is_production()
