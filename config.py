# Configuration for GitHub API and Feature Flags

import os

class Config:
    # GitHub API Configuration
    GITHUB_API_URL = os.getenv('GITHUB_API_URL', 'https://api.github.com')
    GITHUB_TOKEN = os.getenv('GITHUB_TOKEN')

    # Validation Rules
    MAX_RETRIES = 3
    TIMEOUT = 30  # seconds

    # Logging Configuration
    LOGGING_LEVEL = os.getenv('LOGGING_LEVEL', 'DEBUG')
    LOGGING_FORMAT = '%(asctime)s - %(levelname)s - %(message)s'

    # Feature Flags
    FEATURE_X_ENABLED = os.getenv('FEATURE_X_ENABLED', 'False') == 'True'

