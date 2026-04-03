import re
import requests
import yaml
import os
import json
import sys
import pathlib
import hashlib
import time
import logging
import threading
from datetime import datetime
from functools import wraps
from typing import Dict, Any, Optional, List, Tuple, Union, Callable

from bot.code_quality_scorer import CodeQualityScorer
from bot.description_llm_feedback import get_smart_description_feedback
from bot.nlp_description_check import analyze_text_quality  # ✅ NEW
from bot.code_complexity_checker import analyze_complexity
from bot.comment_sentiment_analyzer import analyze_sentiment
from bot.diff_summarizer import summarize_diff
from bot.monitoring import get_metrics_collector, get_health_checker, cleanup_monitoring
from bot.file_type_detector import FileTypeDetector

# Configure logging
def setup_logging() -> logging.Logger:
    """Configure logging for the application
    
    Returns:
        logging.Logger: Configured logger instance
    """
    log_level = os.getenv("LOG_LEVEL", "INFO").upper()
    
    # Create logger
    logger = logging.getLogger(__name__)
    logger.setLevel(getattr(logging, log_level, logging.INFO))
    
    # Create console handler
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setLevel(getattr(logging, log_level, logging.INFO))
        
        # Create formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        handler.setFormatter(formatter)
        
        # Add handler to logger
        logger.addHandler(handler)
    
    return logger

# Global logger instance
logger = setup_logging()


class BotError(Exception):
    """Base exception for bot-related errors"""
    pass

class ConfigurationError(BotError):
    """Raised when configuration is invalid"""
    pass

class GitHubAPIError(BotError):
    """Raised when GitHub API calls fail"""
    pass

class FileProcessingError(BotError):
    """Raised when file processing fails"""
    pass


class AuthenticationError(BotError):
    """Raised when authentication fails"""
    pass

class RateLimiter:
    """Simple rate limiter for API calls"""
    def __init__(self, max_requests: int = 30, time_window: int = 60) -> None:
        self.max_requests = max_requests
        self.time_window = time_window
        self.requests: List[float] = []
        self._lock = threading.Lock()
    
    def wait_if_needed(self) -> None:
        """Wait if rate limit would be exceeded"""
        with self._lock:
            current_time = time.time()
            # Remove old requests outside time window
            self.requests = [req_time for req_time in self.requests 
                           if current_time - req_time < self.time_window]
            
            # Check if we're at the limit
            if len(self.requests) >= self.max_requests:
                # Wait until oldest request expires
                oldest_request = min(self.requests)
                wait_time = self.time_window - (current_time - oldest_request)
                if wait_time > 0:
                    logger.info(f"Rate limit reached, waiting {wait_time:.1f} seconds...")
                    time.sleep(wait_time)
            
            # Record this request
            self.requests.append(current_time)
    
    def get_remaining_requests(self) -> int:
        """Get number of remaining requests in current window"""
        with self._lock:
            current_time = time.time()
            self.requests = [req_time for req_time in self.requests 
                           if current_time - req_time < self.time_window]
            return max(0, self.max_requests - len(self.requests))

class GitHubAPIError(BotError):
    """Raised when GitHub API calls fail"""
    pass

# Global rate limiter for GitHub API (30 requests per minute for unauthenticated)
_github_rate_limiter = RateLimiter(max_requests=30, time_window=60)

def rate_limited_api_call(func: Callable) -> Callable:
    """Decorator for rate-limiting GitHub API calls"""
    @wraps(func)
    def wrapper(*args, **kwargs):
        max_retries = 3
        base_delay = 1.0
        
        for attempt in range(max_retries):
            try:
                # Wait if rate limit would be exceeded
                _github_rate_limiter.wait_if_needed()
                
                # Make the API call
                result = func(*args, **kwargs)
                return result
                
            except requests.exceptions.RequestException as e:
                if attempt == max_retries - 1:
                    raise GitHubAPIError(f"API call failed after {max_retries} attempts: {e}")
                
                # Exponential backoff
                delay = base_delay * (2 ** attempt)
                logger.warning(f"API call failed, retrying in {delay}s (attempt {attempt + 1}/{max_retries})")
                time.sleep(delay)
                
            except Exception as e:
                raise GitHubAPIError(f"Unexpected API error: {e}")
        
        return None
    return wrapper


class SecurityError(BotError):
    """Raised when security validation fails"""
    pass


class CacheError(BotError):
    """Raised when caching operations fail"""
    pass


# Simple in-memory cache with TTL
class SimpleCache:
    def __init__(self, default_ttl: int = 300):  # 5 minutes default TTL
        self.cache: Dict[str, Dict[str, Any]] = {}
        self.default_ttl = default_ttl
    
    def _generate_key(self, func_name: str, *args, **kwargs) -> str:
        """Generate cache key from function name and arguments"""
        key_data = f"{func_name}:{str(args)}:{str(sorted(kwargs.items()))}"
        return hashlib.md5(key_data.encode()).hexdigest()
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache if not expired"""
        if key in self.cache:
            entry = self.cache[key]
            if time.time() < entry['expires']:
                return entry['value']
            else:
                del self.cache[key]
        return None
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """Set value in cache with TTL"""
        if ttl is None:
            ttl = self.default_ttl
        self.cache[key] = {
            'value': value,
            'expires': time.time() + ttl
        }
    
    def clear(self) -> None:
        """Clear all cache entries"""
        self.cache.clear()
    
    def cleanup_expired(self) -> None:
        """Remove expired entries"""
        current_time = time.time()
        expired_keys = [
            key for key, entry in self.cache.items()
            if current_time >= entry['expires']
        ]
        for key in expired_keys:
            del self.cache[key]

# Global cache instance
_cache = SimpleCache(default_ttl=300)  # 5 minutes

def cached(ttl: Optional[int] = None):
    """Decorator for caching function results"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # Generate cache key
            cache_key = _cache._generate_key(func.__name__, *args, **kwargs)
            
            # Try to get from cache
            cached_result = _cache.get(cache_key)
            if cached_result is not None:
                return cached_result
            
            # Execute function and cache result
            try:
                result = func(*args, **kwargs)
                _cache.set(cache_key, result, ttl)
                return result
            except Exception as e:
                # Don't cache errors
                raise
        
        return wrapper
    return decorator


def get_github_token() -> str:
    """
    Securely retrieve and validate GitHub token
    
    Returns:
        str: Validated GitHub token
        
    Raises:
        AuthenticationError: If token is missing or invalid
    """
    token = os.getenv("GITHUB_TOKEN")
    
    if not token:
        raise AuthenticationError("GITHUB_TOKEN environment variable not set")
    
    if len(token) < 10:
        raise AuthenticationError("GITHUB_TOKEN appears to be invalid (too short)")
    
    # Basic token format validation (GitHub tokens start with 'ghp_', 'gho_', 'ghu_', 'ghs_', or 'ghr_')
    valid_prefixes = ['ghp_', 'gho_', 'ghu_', 'ghs_', 'ghr_']
    if not any(token.startswith(prefix) for prefix in valid_prefixes):
        print("⚠️ GitHub token format may be invalid")
    
    return token

def get_github_headers() -> Dict[str, str]:
    """
    Get GitHub API headers with secure token handling
    
    Returns:
        dict: Headers for GitHub API requests
    """
    try:
        token = get_github_token()
        return {
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28"
        }
    except AuthenticationError as e:
        raise SecurityError(f"Failed to authenticate with GitHub: {e}")

def mask_token_for_logging(token_string: Optional[str]) -> str:
    """
    Mask token for safe logging
    
    Args:
        token_string (str): Token or string containing token
        
    Returns:
        str: Masked string safe for logging
    """
    if not token_string:
        return "[NONE]"
    
    # If it looks like a token, mask it
    if len(token_string) > 20 and ('ghp_' in token_string or 'gho_' in token_string):
        # Show first 4 and last 4 characters
        return f"{token_string[:4]}...{token_string[-4:]}"
    
    return token_string

def validate_text_input(text: str, max_length: Optional[int] = None, min_length: int = 0) -> Tuple[bool, str]:
    """
    Validate text input for ML models
    
    Args:
        text (str): Input text to validate
        max_length (int): Maximum allowed length
        min_length (int): Minimum required length
        
    Returns:
        tuple: (is_valid, error_message)
    """
    if not isinstance(text, str):
        return False, "Input must be a string"
    
    if len(text) < min_length:
        return False, f"Text too short (minimum {min_length} characters)"
    
    if max_length and len(text) > max_length:
        return False, f"Text too long (maximum {max_length} characters)"
    
    # Check for potentially problematic content
    if len(text.strip()) == 0:
        return False, "Text cannot be empty or whitespace only"
    
    # Basic content validation
    problematic_patterns = ['\x00', '\x01', '\x02', '\x03', '\x04', '\x05']
    for pattern in problematic_patterns:
        if pattern in text:
            return False, "Text contains invalid control characters"
    
    return True, ""

def validate_file_content(content: str, file_path: str) -> Tuple[bool, str]:
    """
    Validate file content for analysis
    
    Args:
        content (str): File content to validate
        file_path (str): Path of the file being validated
        
    Returns:
        tuple: (is_valid, error_message)
    """
    if not isinstance(content, str):
        return False, "Content must be a string"
    
    # Check content length
    if len(content) == 0:
        return False, f"File {file_path} is empty"
    
    if len(content) > 1000000:  # 1MB limit for text content
        return False, f"File {file_path} too large for analysis ({len(content)} chars)"
    
    # Check for binary content indicators
    null_bytes = content.encode('utf-8', errors='ignore').count(b'\x00')
    if null_bytes > 0:
        return False, f"File {file_path} appears to contain binary data"
    
    # Check for extremely high ratio of non-printable characters
    printable_chars = sum(1 for c in content if c.isprintable() or c.isspace())
    if printable_chars / len(content) < 0.8:
        return False, f"File {file_path} contains too many non-printable characters"
    
    return True, ""

def validate_pr_number(pr_number: Union[int, str]) -> Tuple[bool, str]:
    """
    Validate pull request number
    
    Args:
        pr_number: Pull request number to validate
        
    Returns:
        tuple: (is_valid, error_message)
    """
    if not isinstance(pr_number, (int, str)):
        return False, "PR number must be an integer or string"
    
    try:
        pr_num = int(pr_number)
    except (ValueError, TypeError):
        return False, "PR number must be convertible to integer"
    
    if pr_num <= 0:
        return False, "PR number must be positive"
    
    if pr_num > 1000000:  # Reasonable upper limit
        return False, "PR number seems unreasonably large"
    
    return True, ""

def validate_github_repo(repo: str) -> bool:
    """
    Validate GitHub repository format
    
    Args:
        repo (str): Repository name in format "owner/repo"
        
    Returns:
        bool: True if valid format
    """
    if not repo or '/' not in repo:
        return False
    
    parts = repo.split('/')
    return len(parts) == 2 and all(len(part) > 0 for part in parts)


def validate_file_path(file_path: str) -> Tuple[bool, Union[str, pathlib.Path]]:
    """
    Validate and sanitize file path to prevent path traversal attacks
    
    Args:
        file_path (str): Path to validate
        
    Returns:
        tuple: (is_valid, normalized_path or error_message)
    """
    try:
        # Get absolute path and resolve any relative components
        abs_path = os.path.abspath(file_path)
        
        # Get current working directory (project root)
        cwd = os.path.abspath(os.getcwd())
        
        # Check if path is within current working directory
        if not abs_path.startswith(cwd):
            return False, f"Path outside project directory: {file_path}"
        
        # Check for suspicious path components
        path_parts = pathlib.Path(file_path).parts
        suspicious_parts = ['..', '~', '$', '%']
        for part in path_parts:
            if any(suspicious in part for suspicious in suspicious_parts):
                return False, f"Suspicious path component in: {file_path}"
        
        # Normalize path
        normalized_path = os.path.normpath(abs_path)
        
        return True, normalized_path
        
    except Exception as e:
        return False, f"Path validation error: {e}"

def is_safe_file_type(file_path: str) -> bool:
    """
    Check if file type is safe for analysis
    
    Args:
        file_path (str): File path to check
        
    Returns:
        bool: True if safe file type
    """
    # Expanded list of safe file types for code analysis
    safe_extensions = {
        # Programming languages
        '.py', '.js', '.ts', '.jsx', '.tsx', '.java', '.cpp', '.c', '.h', '.hpp',
        '.cs', '.vb', '.php', '.rb', '.go', '.rs', '.swift', '.kt', '.scala',
        '.dart', '.lua', '.perl', '.pl', '.r', '.R', '.m', '.sh', '.bash',
        '.zsh', '.fish', '.ps1', '.psm1', '.psd1', '.sql', '.graphql', '.gql',
        
        # Web technologies
        '.html', '.htm', '.css', '.scss', '.sass', '.less', '.styl', '.vue',
        '.svelte', '.jsx', '.tsx', '.xml', '.xsl', '.xsd', '.xslt', '.xhtml',
        
        # Configuration and data files
        '.json', '.yaml', '.yml', '.toml', '.ini', '.cfg', '.conf', '.config',
        '.env', '.dockerfile', '.gitignore', '.editorconfig', '.eslintrc',
        '.prettierrc', '.babelrc', '.tsconfig', '.package.json', '.composer.json',
        '.requirements.txt', '.pipfile', '.poetry.lock', '.yarn.lock',
        '.package-lock.json', '.gemfile', '.cargo.toml', '.pom.xml', '.build.gradle',
        
        # Documentation
        '.md', '.markdown', '.txt', '.rst', '.adoc', '.tex', '.wiki',
        
        # Build and deployment
        'Dockerfile', 'Makefile', 'CMakeLists.txt', 'build.gradle', 'webpack.config.js',
        'vite.config.js', 'rollup.config.js', 'gulpfile.js', 'Gruntfile.js',
        
        # Version control
        '.gitignore', '.gitattributes', '.hgignore', '.svnignore',
        
        # CI/CD files
        '.github', '.gitlab-ci.yml', '.travis.yml', 'appveyor.yml', 'circle.yml',
        'Jenkinsfile', 'azure-pipelines.yml', 'bitbucket-pipelines.yml'
    }
    
    # Check file extension
    file_ext = os.path.splitext(file_path)[1].lower()
    if file_ext in safe_extensions:
        return True
    
    # Check special files without extensions
    special_files = {
        'Dockerfile', 'Makefile', 'CMakeLists.txt', 'Rakefile', 'Gemfile',
        'Vagrantfile', 'Procfile', 'requirements.txt', 'setup.py', 'pyproject.toml',
        'poetry.lock', 'yarn.lock', 'package-lock.json', 'composer.json',
        'composer.lock', 'Pipfile', 'Pipfile.lock', 'tox.ini', 'pytest.ini',
        'mypy.ini', 'setup.cfg', '.babelrc', '.eslintrc', '.prettierrc',
        '.editorconfig', '.gitignore', '.gitattributes', '.hgignore',
        'Jenkinsfile', 'Dockerfile.dev', 'Dockerfile.prod', 'nginx.conf',
        'apache.conf', 'httpd.conf', 'my.cnf', 'postgresql.conf'
    }
    
    filename = os.path.basename(file_path)
    return filename in special_files

def safe_read_file(file_path: str, config: Optional[Dict[str, Any]] = None, max_size_mb: Optional[int] = None) -> Optional[str]:
    """
    Safely read file with size limits and encoding validation
    
    Args:
        file_path (str): Validated file path
        config (dict): Configuration dictionary
        max_size_mb (int): Maximum file size in MB (overrides config)
        
    Returns:
        str: File content or None if failed
    """
    try:
        # Get max file size from config or parameter
        if max_size_mb is None and config:
            max_size_mb = config.get("max_file_size_mb", 10)
        elif max_size_mb is None:
            max_size_mb = 10
        
        # Check file size
        file_size = os.path.getsize(file_path)
        max_size_bytes = max_size_mb * 1024 * 1024
        
        if file_size > max_size_bytes:
            print(f"⚠️ Skipping large file ({file_size/1024/1024:.1f}MB > {max_size_mb}MB): {file_path}")
            return None
            
        # Read file with encoding fallback
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                return f.read()
        except UnicodeDecodeError:
            # Try with different encodings
            for encoding in ['latin-1', 'cp1252']:
                try:
                    with open(file_path, "r", encoding=encoding) as f:
                        content = f.read()
                        print(f"⚠️ File {file_path} used {encoding} encoding")
                        return content
                except UnicodeDecodeError:
                    continue
            
            print(f"⚠️ Skipping file with unsupported encoding: {file_path}")
            return None
            
    except (IOError, OSError, PermissionError) as e:
        print(f"⚠️ Cannot read file {file_path}: {e}")
        return None


@rate_limited_api_call
@cached(ttl=60)  # Cache for 1 minute
def fetch_pr_comments(pr_number: int) -> List[str]:
    """Fetch PR comments from GitHub API"""
    try:
        repo = os.getenv("GITHUB_REPOSITORY")
        if not validate_github_repo(repo):
            raise SecurityError(f"Invalid repository format: {repo}")
            
        headers = get_github_headers()
        url = f"https://api.github.com/repos/{repo}/issues/{pr_number}/comments"

        response = requests.get(url, headers=headers)
        
        # Check rate limit headers
        remaining = _github_rate_limiter.get_remaining_requests()
        print(f"📊 API calls remaining: {remaining}")

        if response.status_code == 200:
            logger.info(f"Fetched {len(response.json())} PR comments")
            return [c["body"] for c in response.json()]
        elif response.status_code == 403:
            raise GitHubAPIError("Rate limit exceeded or access forbidden")
        else:
            logger.error(f"Failed to fetch PR comments: {response.status_code}")
            return []
    except SecurityError as e:
        logger.error(f"Security error in fetch_pr_comments: {e}")
        return []
    except GitHubAPIError as e:
        logger.error(f"API error in fetch_pr_comments: {e}")
        return []
    except Exception as e:
        logger.error(f"Unexpected error in fetch_pr_comments: {e}")
        return []

@rate_limited_api_call
@cached(ttl=120)  # Cache for 2 minutes
def get_changed_files(pr_number: int) -> List[str]:
    """Get changed files from GitHub API"""
    try:
        repo = os.getenv("GITHUB_REPOSITORY")
        if not validate_github_repo(repo):
            raise SecurityError(f"Invalid repository format: {repo}")
            
        headers = get_github_headers()
        url = f"https://api.github.com/repos/{repo}/pulls/{pr_number}/files"
        
        response = requests.get(url, headers=headers)
        
        # Check rate limit headers
        remaining = _github_rate_limiter.get_remaining_requests()
        logger.info(f"API calls remaining: {remaining}")

        if response.status_code == 200:
            logger.info(f"Fetched {len(response.json())} changed files")
            return [file["filename"] for file in response.json()]
        elif response.status_code == 403:
            raise GitHubAPIError("Rate limit exceeded or access forbidden")
        else:
            logger.error(f"Failed to get changed files: {response.status_code}")
            return []
    except SecurityError as e:
        logger.error(f"Security error in get_changed_files: {e}")
        return []
    except GitHubAPIError as e:
        logger.error(f"API error in get_changed_files: {e}")
        return []
    except Exception as e:
        logger.error(f"Unexpected error in get_changed_files: {e}")
        return []

def suggest_reviewers(files_changed: List[str], config: Dict[str, Any]) -> List[str]:
    """Suggest reviewers based on file changes"""
    reviewers_map = config.get("reviewers_by_path", {})
    suggested_reviewers = set()
    for file in files_changed:
        for pattern, reviewers in reviewers_map.items():
            if re.match(pattern, file):
                suggested_reviewers.update(reviewers)
    return list(suggested_reviewers)

def suggest_labels(files_changed: List[str], config: Dict[str, Any]) -> List[str]:
    """Suggest labels based on file changes"""
    label_map = config.get("label_by_path", {})
    suggested_labels = set()
    for file in files_changed:
        for pattern, labels in label_map.items():
            if re.match(pattern, file):
                suggested_labels.update(labels)
    return list(suggested_labels)

def validate_config(config: Dict[str, Any]) -> Tuple[bool, List[str]]:
    """
    Comprehensive configuration validation
    
    Args:
        config (dict): Configuration dictionary
        
    Returns:
        tuple: (is_valid, error_messages)
    """
    errors = []
    warnings = []
    
    # Validate basic numeric fields
    numeric_fields = {
        "min_title_length": (int, 1, 200),
        "min_description_length": (int, 1, 1000),
        "code_quality_threshold": ((int, float), 0, 100),  # Accept both int and float
        "max_file_size_mb": ((int, float), 1, 100)  # Accept both int and float
    }
    
    for field, (field_types, min_val, max_val) in numeric_fields.items():
        if field in config:
            value = config[field]
            # Check if value is one of the allowed types
            if isinstance(field_types, tuple):
                if not isinstance(value, field_types):
                    errors.append(f"{field} must be a numeric type, got {type(value).__name__}")
                elif value < min_val or value > max_val:
                    errors.append(f"{field} must be between {min_val} and {max_val}, got {value}")
            else:
                if not isinstance(value, field_types):
                    errors.append(f"{field} must be a {field_types.__name__}, got {type(value).__name__}")
                elif value < min_val or value > max_val:
                    errors.append(f"{field} must be between {min_val} and {max_val}, got {value}")
    
    # Validate boolean fields
    bool_fields = ["require_labels", "require_reviewers"]
    for field in bool_fields:
        if field in config and not isinstance(config[field], bool):
            errors.append(f"{field} must be a boolean, got {type(config[field]).__name__}")
    
    # Validate list fields
    list_fields = ["required_keywords_in_title"]
    for field in list_fields:
        if field in config:
            value = config[field]
            if not isinstance(value, list):
                errors.append(f"{field} must be a list, got {type(value).__name__}")
            elif not all(isinstance(item, str) for item in value):
                errors.append(f"All items in {field} must be strings")
            elif len(value) == 0:
                warnings.append(f"{field} is empty")
    
    # Validate mapping fields
    mapping_fields = ["reviewers_by_path", "label_by_path"]
    for field in mapping_fields:
        if field in config:
            value = config[field]
            if not isinstance(value, dict):
                errors.append(f"{field} must be a dictionary, got {type(value).__name__}")
            else:
                for pattern, items in value.items():
                    if not isinstance(pattern, str):
                        errors.append(f"Pattern in {field} must be a string, got {type(pattern).__name__}")
                    elif not isinstance(items, list):
                        errors.append(f"Items for pattern '{pattern}' in {field} must be a list")
                    elif not all(isinstance(item, str) for item in items):
                        errors.append(f"All items for pattern '{pattern}' in {field} must be strings")
                    elif len(items) == 0:
                        warnings.append(f"No items defined for pattern '{pattern}' in {field}")
    
    # Cross-field validation
    if "min_title_length" in config and "required_keywords_in_title" in config:
        min_title = config["min_title_length"]
        keywords = config["required_keywords_in_title"]
        if keywords and any(len(keyword) > min_title for keyword in keywords):
            long_keywords = [k for k in keywords if len(k) > min_title]
            warnings.append(f"Some keywords are longer than min_title_length: {long_keywords}")
    
    # Check for reasonable defaults
    if "code_quality_threshold" in config:
        threshold = config["code_quality_threshold"]
        if threshold > 50:
            warnings.append(f"High quality threshold ({threshold}) may reject many PRs")
        elif threshold < 5:
            warnings.append(f"Very low quality threshold ({threshold}) may allow poor quality code")
    
    if "max_file_size_mb" in config:
        max_size = config["max_file_size_mb"]
        if max_size > 50:
            warnings.append(f"Large max file size ({max_size}MB) may cause memory issues")
        elif max_size < 1:
            errors.append(f"Max file size too small: {max_size}MB")
    
    # Print validation results
    if warnings:
        logger.warning("Configuration warnings:")
        for warning in warnings:
            logger.warning(f"  - {warning}")
    
    if errors:
        logger.error("Configuration errors:")
        for error in errors:
            logger.error(f"  - {error}")
        return False, errors
    
    logger.info("Configuration validation passed")
    return True, []

def load_config() -> Dict[str, Any]:
    """Load and validate configuration from YAML file
    
    Returns:
        dict: Validated configuration dictionary
    """
    config_path = os.path.join(".github", "pr-bot-config.yml")
    if not os.path.exists(config_path):
        logger.warning("Config file not found!")
        return {}
    
    try:
        with open(config_path, "r") as f:
            config = yaml.safe_load(f)
        
        # Validate configuration
        is_valid, errors = validate_config(config)
        if not is_valid:
            logger.error("Configuration validation failed. Using defaults.")
            return {}
        
        # Validate quality threshold
        if "code_quality_threshold" in config:
            threshold = config["code_quality_threshold"]
            if not isinstance(threshold, (int, float)) or threshold < 0 or threshold > 100:
                logger.warning(f"Invalid code_quality_threshold: {threshold}. Using default 10.0")
                config["code_quality_threshold"] = 10.0
            else:
                logger.info(f"Quality threshold set to: {threshold}%")
        
        # Validate max file size
        if "max_file_size_mb" in config:
            max_size = config["max_file_size_mb"]
            if not isinstance(max_size, (int, float)) or max_size <= 0:
                logger.warning(f"Invalid max_file_size_mb: {max_size}. Using default 10MB")
                config["max_file_size_mb"] = 10
            else:
                logger.info(f"Max file size set to: {max_size}MB")
        
        return config
        
    except yaml.YAMLError as e:
        logger.error(f"Error parsing config file: {e}")
        return {}
    except Exception as e:
        logger.error(f"Error loading config file: {e}")
        return {}

def check_pr(pr, config):
    messages = []

    title = pr.get("title", "")
    if len(title.strip()) < config.get("min_title_length", 5):
        messages.append("🔴 PR title is too short.")
    elif not any(word in title.lower() for word in config.get("required_keywords_in_title", [])):
        messages.append("🔴 PR title should include keywords like 'fix', 'add', etc.")
    else:
        messages.append("🟢 PR title looks good.")

    description = pr.get("description", "")
    if len(description.strip()) < config.get("min_description_length", 10):
        messages.append("🔴 PR description is missing or too short.")
    else:
        messages.append("🟢 PR description looks good.")

    if config.get("require_reviewers", False):
        reviewers = pr.get("reviewers", [])
        if not reviewers:
            messages.append("🔴 No reviewers assigned.")
        else:
            messages.append("🟢 Reviewers assigned.")

    if config.get("require_labels", False):
        labels = pr.get("labels", [])
        if not labels:
            messages.append("🔴 No labels assigned.")
        else:
            messages.append("🟢 Labels look good.")

    return messages

@rate_limited_api_call
def assign_labels(pr_number, labels):
    try:
        repo = os.getenv("GITHUB_REPOSITORY")
        if not validate_github_repo(repo):
            raise SecurityError(f"Invalid repository format: {repo}")
            
        headers = get_github_headers()
        url = f"https://api.github.com/repos/{repo}/issues/{pr_number}/labels"

        response = requests.post(url, headers=headers, json={"labels": labels})
        
        # Check rate limit headers
        remaining = _github_rate_limiter.get_remaining_requests()
        print(f"📊 API calls remaining: {remaining}")
        
        if response.status_code in [200, 201]:
            logger.info(f"Labels assigned: {labels}")
        elif response.status_code == 403:
            raise GitHubAPIError("Rate limit exceeded or access forbidden")
        else:
            logger.error(f"Failed to assign labels: {response.status_code} - {response.text}")
    except SecurityError as e:
        logger.error(f"Security error in assign_labels: {e}")
    except GitHubAPIError as e:
        logger.error(f"API error in assign_labels: {e}")
    except Exception as e:
        logger.error(f"Unexpected error in assign_labels: {e}")

@rate_limited_api_call
def assign_reviewers(pr_number, reviewers):
    try:
        repo = os.getenv("GITHUB_REPOSITORY")
        if not validate_github_repo(repo):
            raise SecurityError(f"Invalid repository format: {repo}")
            
        headers = get_github_headers()
        url = f"https://api.github.com/repos/{repo}/pulls/{pr_number}/requested_reviewers"

        response = requests.post(url, headers=headers, json={"reviewers": reviewers})
        
        # Check rate limit headers
        remaining = _github_rate_limiter.get_remaining_requests()
        print(f"📊 API calls remaining: {remaining}")
        
        if response.status_code == 201:
            logger.info(f"Reviewers assigned: {reviewers}")
        elif response.status_code == 403:
            raise GitHubAPIError("Rate limit exceeded or access forbidden")
        else:
            logger.error(f"Failed to assign reviewers: {response.status_code} - {response.text}")
    except SecurityError as e:
        logger.error(f"Security error in assign_reviewers: {e}")
    except GitHubAPIError as e:
        logger.error(f"API error in assign_reviewers: {e}")
    except Exception as e:
        logger.error(f"Unexpected error in assign_reviewers: {e}")

@rate_limited_api_call
@cached(ttl=180)  # Cache for 3 minutes
def fetch_pr_details(pr_number):
    pr_data = {
        "title": "",
        "description": "",
        "reviewers": [],
        "labels": []
    }
    
    try:
        repo = os.getenv("GITHUB_REPOSITORY")
        if not validate_github_repo(repo):
            raise SecurityError(f"Invalid repository format: {repo}")
            
        headers = get_github_headers()
        pr_url = f"https://api.github.com/repos/{repo}/pulls/{pr_number}"
        issue_url = f"https://api.github.com/repos/{repo}/issues/{pr_number}"

        # Fetch PR details
        pr_resp = requests.get(pr_url, headers=headers)
        if pr_resp.status_code == 200:
            pr_json = pr_resp.json()
            pr_data["title"] = pr_json.get("title", "")
            pr_data["description"] = pr_json.get("body", "")
            pr_data["reviewers"] = [r["login"] for r in pr_json.get("requested_reviewers", [])]
        elif pr_resp.status_code == 403:
            raise GitHubAPIError("Rate limit exceeded or access forbidden")
        else:
            print(f"❌ Failed to fetch PR details: {pr_resp.status_code}")

        # Fetch issue labels
        issue_resp = requests.get(issue_url, headers=headers)
        if issue_resp.status_code == 200:
            issue_json = issue_resp.json()
            pr_data["labels"] = [l["name"] for l in issue_json.get("labels", [])]
        elif issue_resp.status_code == 403:
            raise GitHubAPIError("Rate limit exceeded or access forbidden")
        else:
            print(f"❌ Failed to fetch PR labels: {issue_resp.status_code}")
            
        # Check rate limit headers
        remaining = _github_rate_limiter.get_remaining_requests()
        print(f"📊 API calls remaining: {remaining}")
            
    except SecurityError as e:
        print(f"❌ Security error in fetch_pr_details: {e}")
    except GitHubAPIError as e:
        print(f"❌ API error in fetch_pr_details: {e}")
    except Exception as e:
        print(f"❌ Unexpected error in fetch_pr_details: {e}")

    return pr_data

@rate_limited_api_call
def post_comment_to_pr(pr_number, comment):
    try:
        repo = os.getenv("GITHUB_REPOSITORY")
        if not validate_github_repo(repo):
            raise SecurityError(f"Invalid repository format: {repo}")
            
        headers = get_github_headers()
        url = f"https://api.github.com/repos/{repo}/issues/{pr_number}/comments"
        
        response = requests.post(url, headers=headers, json={"body": comment})
        
        # Check rate limit headers
        remaining = _github_rate_limiter.get_remaining_requests()
        print(f"📊 API calls remaining: {remaining}")
        
        if response.status_code in [200, 201]:
            logger.info("Comment posted to PR.")
        elif response.status_code == 403:
            raise GitHubAPIError("Rate limit exceeded or access forbidden")
        else:
            logger.error(f"Failed to post comment: {response.status_code} - {response.text}")
    except SecurityError as e:
        logger.error(f"Security error in post_comment_to_pr: {e}")
    except GitHubAPIError as e:
        logger.error(f"API error in post_comment_to_pr: {e}")
    except Exception as e:
        logger.error(f"Unexpected error in post_comment_to_pr: {e}")


def main() -> int:
    """Main bot execution function
    
    Returns:
        int: Exit code (0 for success, non-zero for failure)
    """
    start_time = time.time()
    errors = []
    warnings = []
    
    # Get monitoring components
    metrics_collector = get_metrics_collector()
    health_checker = get_health_checker()
    
    try:
        # Clean up expired cache entries
        _cache.cleanup_expired()
        
        config = load_config()
        
        # Check if configuration is valid
        if not config:
            logger.error("No valid configuration available. Exiting.")
            return 2

        event_path = os.getenv("GITHUB_EVENT_PATH")
        if not event_path:
            raise ConfigurationError("GITHUB_EVENT_PATH environment variable not set")
        
        with open(event_path, "r") as f:
            event = json.load(f)

        pr_number = event["pull_request"]["number"]
        
        # Validate PR number
        is_valid, error_msg = validate_pr_number(pr_number)
        if not is_valid:
            logger.error(f"Invalid PR number: {error_msg}")
            errors.append(f"Invalid PR number: {error_msg}")
            return 2

        changed_files = get_changed_files(pr_number)
        logger.info(f"Changed files: {changed_files}")
        
        # Analyze file types
        file_type_stats = FileTypeDetector.get_file_statistics(changed_files)
        logger.info(f"File type analysis: {file_type_stats}")
        
        # Group files by category
        grouped_files = FileTypeDetector.group_files_by_category(changed_files)
        for category, files in grouped_files.items():
            logger.info(f"{category}: {len(files)} files")
            if len(files) <= 5:  # Show file names if not too many
                for file in files:
                    logger.debug(f"  - {file}")
            else:
                logger.debug(f"  - {files[0]} and {len(files)-1} more")

        # Initialize scorer (lazy loading)
        try:
            scorer = CodeQualityScorer()
        except Exception as e:
            logger.error(f"Failed to initialize code quality scorer: {e}")
            scorer = None
        
        code_text = ""
        files_processed = 0
        
        for file in changed_files:
            # Validate file path first
            is_valid, result = validate_file_path(file)
            if not is_valid:
                logger.warning(f"Skipping invalid file path: {result}")
                warnings.append(f"Invalid file path: {file}")
                continue
            
            # Check file type safety using FileTypeDetector
            if not FileTypeDetector.is_safe_for_analysis(file):
                category = FileTypeDetector.get_file_category(file)
                logger.warning(f"Skipping unsafe file type ({category}): {file}")
                warnings.append(f"Unsafe file type: {file}")
                continue
                
            validated_path = result
            
            # Check if it's actually a file
            if not os.path.isfile(validated_path):
                logger.warning(f"Skipping non-file path: {file}")
                warnings.append(f"Non-file path: {file}")
                continue
                
            # Safely read file content
            file_content = safe_read_file(validated_path, config)
            if file_content is None:
                warnings.append(f"Could not read file: {file}")
                continue
            
            # Validate file content
            is_valid, error_msg = validate_file_content(file_content, file)
            if not is_valid:
                logger.warning(f"Skipping invalid file content: {error_msg}")
                warnings.append(f"Invalid file content: {file}")
                continue
            
            # Only include code files in quality analysis
            category = FileTypeDetector.get_file_category(file)
            if category in ['programming', 'web']:
                code_text += f"\n# File: {file}\n" + file_content
                files_processed += 1
            else:
                # Still count non-code files as processed for metrics
                files_processed += 1
                logger.debug(f"Included {category} file in analysis: {file}")
                code_text += f"\n# File: {file} ({category})\n" + file_content

        logger.debug(f"Code to score (first 500 chars): {code_text[:500]}...")
        if not code_text.strip():
            logger.warning("No code to score. Exiting gracefully.")
            return 0

        # Validate combined code text before ML processing
        is_valid, error_msg = validate_text_input(code_text, max_length=50000, min_length=10)
        if not is_valid:
            logger.error(f"Invalid code text for analysis: {error_msg}")
            errors.append(f"Invalid code text: {error_msg}")
            return 2

        # Step 1: Code Quality Score
        try:
            if scorer:
                score = scorer.score(code_text)
            else:
                logger.warning("Code quality scorer unavailable, using default score")
                score = 75.0  # Default score
        except Exception as e:
            logger.error(f"Error during code quality scoring: {e}")
            score = 75.0  # Default score on error
        
        logger.info(f"Code Quality Score: {score:.2f}%")

        # Step 2: Summarize PR Diff
        try:
            from bot.diff_summarizer import summarize_diff
            summary = summarize_diff(code_text)
        except Exception as e:
            logger.error(f"Error during diff summarization: {e}")
            summary = "Unable to generate summary due to AI model error."
        
        logger.info(f"PR Summary: {summary}")

        # Get quality threshold from config (default to 10.0)
        QUALITY_THRESHOLD = config.get("code_quality_threshold", 10.0)
        logger.info(f"Quality Threshold: {QUALITY_THRESHOLD}%")
        
        if score < QUALITY_THRESHOLD:
            logger.error(f"Score {score:.2f}% is below threshold. Failing workflow.")
            errors.append(f"Quality score below threshold: {score:.2f}%")
            return 1

        # Step 3: Suggest reviewers and labels
        suggested_reviewers = suggest_reviewers(changed_files, config)
        suggested_labels = suggest_labels(changed_files, config)
        logger.info(f"Suggested reviewers: {suggested_reviewers}")
        logger.info(f"Suggested labels: {suggested_labels}")

        if suggested_reviewers:
            assign_reviewers(pr_number, suggested_reviewers)
        if suggested_labels:
            assign_labels(pr_number, suggested_labels)

        pr_data = fetch_pr_details(pr_number)

        # Step 4: NLP title and description scoring
        from bot.nlp_description_check import analyze_text_quality
        
        # Validate PR title
        title = pr_data.get("title", "")
        is_valid, error_msg = validate_text_input(title, max_length=200, min_length=1)
        if not is_valid:
            logger.warning(f"Invalid PR title: {error_msg}")
            warnings.append(f"Invalid PR title: {error_msg}")
        else:
            title_quality = analyze_text_quality(title)
            logger.info(f"PR Title Analysis: {title_quality}")
        
        # Validate PR description
        description = pr_data.get("description", "")
        is_valid, error_msg = validate_text_input(description, max_length=1000, min_length=1)
        if not is_valid:
            logger.warning(f"Invalid PR description: {error_msg}")
            warnings.append(f"Invalid PR description: {error_msg}")
        else:
            description_quality = analyze_text_quality(description)
            logger.info(f"PR Description Analysis: {description_quality}")

        # Step 5: Code complexity analysis
        from bot.code_complexity_checker import analyze_complexity
        logger.info("Checking code complexity...")
        
        complexity_files_analyzed = 0
        complexity_files_skipped = 0
        complexity_by_language = {}
        
        for file in changed_files:
            # Check if file supports complexity analysis
            if not FileTypeDetector.supports_complexity_analysis(file):
                complexity_files_skipped += 1
                continue
                
            # Check if file actually exists
            if not os.path.isfile(file):
                continue
            
            # Analyze complexity
            language = FileTypeDetector.get_language_name(file)
            results = analyze_complexity(file)
            
            if language not in complexity_by_language:
                complexity_by_language[language] = []
            
            for line in results:
                logger.info(line)
                complexity_by_language[language].append(line)
                complexity_files_analyzed += 1
                break  # analyze_complexity returns a list, we only need to count once
        
        # Log complexity summary by language
        if complexity_by_language:
            logger.info("Complexity analysis by language:")
            for language, issues in complexity_by_language.items():
                logger.info(f"  {language}: {len(issues)} issues found")
        
        logger.info(f"Complexity analysis completed: {complexity_files_analyzed} files analyzed, {complexity_files_skipped} files skipped")

        # LLM feedback (optional, or fallback to spaCy/TextBlob)
        try:
            from bot.description_llm_feedback import get_smart_description_feedback
            feedback = get_smart_description_feedback(pr_data["description"])
        except Exception as e:
            logger.error(f"Error during LLM feedback generation: {e}")
            feedback = "Unable to generate AI feedback due to model error."
        
        logger.info(f"LLM-based Feedback: {feedback}")
        
        # Add error handling around comment posting
        try:
            post_comment_to_pr(pr_number, f" **AI Feedback on PR Description:**\n\n{feedback}")
            post_comment_to_pr(pr_number, f" **Summary of PR Code Changes:**\n\n{summary}")
        except Exception as e:
            logger.error(f"Error posting AI comments to PR: {e}")
            # Continue without posting comments

        # Basic quality check
        for message in check_pr(pr_data, config):
            logger.info(message)

        # Final Step: Analyze PR comments
        from bot.comment_sentiment_analyzer import fetch_pr_comments, analyze_sentiment
        logger.info("Analyzing PR Comments for Sentiment...")
        comments_analyzed = 0
        for c in fetch_pr_comments(pr_number):
            logger.info(analyze_sentiment(c))
            comments_analyzed += 1
        
        # Record metrics
        execution_time = time.time() - start_time
        api_calls = _github_rate_limiter.max_requests - _github_rate_limiter.get_remaining_requests()
        cache_stats = _cache.get_stats() if hasattr(_cache, 'get_stats') else {'hits': 0, 'misses': 0}
        
        metrics_collector.record_bot_execution(
            pr_number=pr_number,
            execution_time=execution_time,
            quality_score=score,
            files_processed=files_processed,
            api_calls=api_calls,
            cache_hits=cache_stats.get('hits', 0),
            cache_misses=cache_stats.get('misses', 0),
            errors=errors,
            warnings=warnings,
            reviewers_suggested=len(suggested_reviewers),
            labels_suggested=len(suggested_labels),
            comments_analyzed=comments_analyzed
        )
        
        # Log performance summary
        perf_summary = metrics_collector.get_performance_summary()
        logger.info(f"Performance: {execution_time:.2f}s, {files_processed} files, score {score:.2f}%")
        
        return 0
        
    except ConfigurationError as e:
        logger.error(f"Configuration error: {e}")
        errors.append(f"Configuration error: {e}")
        return 2
    except GitHubAPIError as e:
        logger.error(f"GitHub API error: {e}")
        errors.append(f"GitHub API error: {e}")
        return 3
    except FileProcessingError as e:
        logger.error(f"File processing error: {e}")
        errors.append(f"File processing error: {e}")
        return 4
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        errors.append(f"Unexpected error: {e}")
        return 5
    finally:
        # Cleanup models on exit
        try:
            if hasattr(CodeQualityScorer, 'cleanup'):
                CodeQualityScorer.cleanup()
        except Exception as cleanup_error:
            logger.error(f"Error during CodeQualityScorer cleanup: {cleanup_error}")
        
        try:
            from bot.diff_summarizer import FreeAITextSummarizer
            if hasattr(FreeAITextSummarizer, 'cleanup'):
                FreeAITextSummarizer.cleanup()
        except Exception as cleanup_error:
            logger.error(f"Error during FreeAITextSummarizer cleanup: {cleanup_error}")
        
        try:
            from bot.description_llm_feedback import FreeAILLMFeedback
            if hasattr(FreeAILLMFeedback, 'cleanup'):
                FreeAILLMFeedback.cleanup()
        except Exception as cleanup_error:
            logger.error(f"Error during FreeAILLMFeedback cleanup: {cleanup_error}")
        
        try:
            from bot.description_llm_feedback import FreeEmbeddings
            if hasattr(FreeEmbeddings, 'cleanup'):
                FreeEmbeddings.cleanup()
        except Exception as cleanup_error:
            logger.error(f"Error during FreeEmbeddings cleanup: {cleanup_error}")
        
        # Export metrics if configured
        if os.getenv("EXPORT_METRICS", "false").lower() == "true":
            try:
                metrics_dir = os.getenv("METRICS_DIR", "metrics")
                os.makedirs(metrics_dir, exist_ok=True)
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                metrics_file = os.path.join(metrics_dir, f"metrics_{timestamp}.json")
                metrics_collector.export_metrics(metrics_file)
            except Exception as export_error:
                logger.error(f"Failed to export metrics: {export_error}")


if __name__ == "__main__":
    sys.exit(main())
