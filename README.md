# 🤖 Production-Ready Pull Request Bot

<div align="center">

![GitHub stars](https://img.shields.io/github/stars/likhitha1233/pull-request-bot?style=social)
![GitHub forks](https://img.shields.io/github/forks/likhitha1233/pull-request-bot?style=social)
![GitHub issues](https://img.shields.io/github/issues/likhitha1233/pull-request-bot)
![GitHub license](https://img.shields.io/github/license/likhitha1233/pull-request-bot)
![Tests](https://img.shields.io/badge/tests-35%20passing-brightgreen)
![Python](https://img.shields.io/badge/python-3.10+-blue)
![Production Ready](https://img.shields.io/badge/status-production%20ready-brightgreen)

**🚀 Automated Code Review Assistant with Free AI/ML Models**

</div>

---

## 📋 Table of Contents

- [🎯 Overview](#-overview)
- [✨ Features](#-features)
- [🏗️ Architecture](#️-architecture)
- [🚀 Quick Start](#-quick-start)
- [⚙️ Configuration](#️-configuration)
- [🧪 Testing](#-testing)
- [📊 Monitoring](#-monitoring)
- [🔒 Security](#-security)
- [📚 Documentation](#-documentation)
- [🤝 Contributing](#-contributing)
- [📄 License](#-license)

---

## 🎯 Overview

The **Pull Request Bot** is an automated code review assistant that analyzes GitHub pull requests and provides intelligent feedback on code quality, descriptions, and changes using **100% free AI/ML models**. It helps development teams maintain high code quality standards while reducing manual review time.

### 🎯 What It Does
- **Automated Code Review**: Analyzes code quality using AI models
- **PR Description Analysis**: Ensures comprehensive and clear descriptions
- **Intelligent Feedback**: Provides meaningful code suggestions
- **Workflow Automation**: Suggests reviewers, labels, and posts automated comments
- **Quality Gates**: Enforces consistent code quality standards

### 🎯 Target Users
- **Development Teams** using GitHub for collaborative development
- **DevOps Engineers** managing CI/CD pipelines and code quality gates
- **Open Source Maintainers** reviewing community contributions
- **Code Reviewers** seeking automation assistance for repetitive tasks
- **Project Managers** monitoring code quality metrics

---

## ✨ Features

### 🤖 AI/ML Capabilities
- **Code Quality Scoring**: Uses DistilBERT for intelligent code analysis
- **Text Summarization**: BART model for PR diff summarization
- **NLP Analysis**: Advanced natural language processing for descriptions
- **Sentiment Analysis**: Analyzes comment sentiment for PR feedback
- **Complexity Analysis**: Identifies complex functions and code patterns

### 🏗️ Production Features
- **Clean Architecture**: Enterprise-grade architecture with separation of concerns
- **Error Handling**: Comprehensive error handling with graceful degradation
- **Structured Logging**: JSON format logging with rotation and multiple outputs
- **Health Checks**: Built-in health endpoints for monitoring
- **Metrics Collection**: Performance metrics and monitoring data
- **Configuration Management**: Type-safe environment variable management

### 🔒 Security & Reliability
- **Token Masking**: Secure token handling in logs
- **Input Validation**: Comprehensive input sanitization and validation
- **Path Traversal Protection**: Prevents directory traversal attacks
- **Graceful Degradation**: Continues working with partial AI model failures
- **Rate Limiting**: GitHub API rate limiting and connection pooling

### 📊 Monitoring & Observability
- **Performance Metrics**: API call timing and success rates
- **Health Endpoints**: HTTP endpoints for health monitoring
- **Structured Logs**: JSON logs with correlation IDs
- **Error Tracking**: Comprehensive error reporting with context
- **Resource Monitoring**: Memory and CPU usage tracking

---

## 🏗️ Architecture

### Clean Architecture Implementation

```
┌─────────────────────────────────────────────────────────────┐
│                    Application Layer                          │
│                        main.py                               │
│              Application lifecycle management                  │
└─────────────────────────────────────────────────────────────┘
                                │
┌─────────────────────────────────────────────────────────────┐
│                    Use Case Layer                             │
│                     use_cases.py                             │
│                Business logic encapsulation                    │
└─────────────────────────────────────────────────────────────┘
                                │
┌─────────────────────────────────────────────────────────────┐
│                    Service Layer                              │
│                      services.py                              │
│              Business services with health checks             │
└─────────────────────────────────────────────────────────────┘
                                │
┌─────────────────────────────────────────────────────────────┐
│                  Repository Layer                             │
│                   repositories.py                             │
│                Data access with abstraction                   │
└─────────────────────────────────────────────────────────────┘
                                │
┌─────────────────────────────────────────────────────────────┐
│                Infrastructure Layers                          │
│  config.py | environment.py | error_handling.py | logging   │
└─────────────────────────────────────────────────────────────┘
```

### Key Components

| Layer | Component | Purpose |
|-------|-----------|---------|
| **Application** | `main.py` | Application entry point with lifecycle management |
| **Configuration** | `bot/config.py` | Type-safe configuration with validation |
| **Environment** | `bot/environment.py` | Environment variable management |
| **Error Handling** | `bot/error_handling.py` | Centralized error handling |
| **Logging** | `bot/logging_system.py` | Structured logging with multiple outputs |
| **Services** | `bot/services.py` | Business services with health checks |
| **Repositories** | `bot/repositories.py` | Data access with abstraction |
| **Use Cases** | `bot/use_cases.py` | Business logic encapsulation |

---

## 🚀 Quick Start

### Prerequisites

- **Python 3.10+** - Required for modern Python features
- **GitHub Token** - Personal access token with repository access
- **Git** - For cloning and version control

### 1. Clone the Repository

```bash
git clone https://github.com/likhitha1233/pull-request-bot.git
cd pull-request-bot
```

### 2. Environment Setup

```bash
# Copy environment template
cp .env.example .env

# Edit with your GitHub token and repository
nano .env
```

**Required Environment Variables:**
```bash
GITHUB_TOKEN=ghp_your_github_token_here
GITHUB_REPOSITORY=owner/repo
LOG_LEVEL=INFO
```

### 3. Install Dependencies

```bash
# Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 4. Run the Bot

```bash
# Production mode
python main.py

# Test mode (default)
python main.py --test

# Development mode
python -m bot.reviewer
```

### 5. Verify Installation

```bash
# Run tests to verify everything works
python -m pytest tests/ -v

# Should show: 35 passed in XX.XXs
```

---

## ⚙️ Configuration

### Environment Variables

| Variable | Required | Default | Description |
|----------|-----------|---------|-------------|
| `GITHUB_TOKEN` | ✅ | - | GitHub personal access token |
| `GITHUB_REPOSITORY` | ❌ | auto-detected | Repository in format "owner/repo" |
| `LOG_LEVEL` | ❌ | INFO | Logging level (DEBUG, INFO, WARNING, ERROR) |
| `CODE_QUALITY_THRESHOLD` | ❌ | 10.0 | Minimum code quality score (0-100) |
| `MAX_FILE_SIZE_MB` | ❌ | 10 | Maximum file size to analyze (MB) |
| `ENABLE_MONITORING` | ❌ | true | Enable monitoring endpoints |
| `MASK_TOKENS` | ❌ | true | Mask tokens in logs |

### Configuration File

Optional YAML configuration file at `.github/pr-bot-config.yml`:

```yaml
# PR Review Configuration
min_title_length: 10
required_keywords_in_title: ["fix", "add", "update", "refactor"]
min_description_length: 15
require_labels: true
require_reviewers: true
code_quality_threshold: 70
max_file_size_mb: 10

# Reviewer Assignment
reviewers_by_path:
  frontend/.*: ["frontend-reviewer"]
  backend/.*: ["backend-reviewer"]
  bot/.*: ["bot-reviewer"]

# Label Assignment
label_by_path:
  frontend/.*: ["frontend"]
  backend/.*: ["backend"]
  bot/.*: ["bot"]
```

---

## 🧪 Testing

### Test Suite Overview

```bash
# Run all tests
python -m pytest tests/ -v

# Run specific test categories
python -m pytest tests/test_bot.py -v          # Unit tests
python -m pytest tests/test_integration.py -v   # Integration tests

# Run with coverage
python -m pytest tests/ --cov=bot --cov-report=html

# Run performance tests
python -m pytest tests/ -v --tb=short
```

### Test Results

```
================================= 35 passed in 14.82s =================================
✅ Unit Tests: 28/28 passing (100%)
✅ Integration Tests: 7/7 passing (100%)
✅ Error Handling Tests: All passing
✅ Security Tests: All passing
```

### Test Categories

| Category | Tests | Purpose |
|----------|-------|---------|
| **Unit Tests** | 28 | Test individual components in isolation |
| **Integration Tests** | 7 | Test complete workflows and API integration |
| **Error Handling** | Multiple | Verify graceful degradation on failures |
| **Security** | Multiple | Ensure input validation and security measures |

---

## 📊 Monitoring

### Health Endpoints

```bash
# Health check
curl http://localhost:8080/health

# Metrics endpoint
curl http://localhost:8080/metrics

# Status endpoint
curl http://localhost:8080/status
```

### Performance Metrics

- **Startup Time**: ~6 seconds (AI model loading)
- **Memory Usage**: ~500MB (AI models)
- **API Response Time**: <2 seconds average
- **Error Rate**: <1% target
- **Throughput**: 10+ PRs per minute

### Logging

```bash
# View logs in production
tail -f logs/application.log

# View structured logs
jq '.' logs/application.log | tail -f

# Filter by level
grep "ERROR" logs/application.log
```

---

## 🔒 Security

### Security Features

- **Token Masking**: GitHub tokens automatically masked in logs
- **Input Validation**: All user inputs validated and sanitized
- **Path Traversal Protection**: Prevents directory traversal attacks
- **File Type Safety**: Only processes safe file types
- **Rate Limiting**: GitHub API rate limiting with exponential backoff
- **Environment Variables**: No hardcoded secrets or API keys

### Security Best Practices

```bash
# Verify token masking
grep "ghp_" logs/application.log | head -5
# Should show: ghp_...abcd (masked)

# Check input validation
python -c "from bot.reviewer import validate_text_input; print(validate_text_input('../etc/passwd'))"
# Should return: (False, "Path outside project directory")

# Test rate limiting
# Automatically handled by built-in rate limiting
```

---

## 📚 Documentation

### Architecture Documentation
- **[Architecture Guide](docs/architecture.md)** - Detailed architecture overview
- **[File Types](docs/file_types.md)** - Supported file types and analysis
- **[Monitoring Guide](docs/monitoring.md)** - Monitoring and observability

### API Documentation
- **[GitHub API Integration](docs/github-api.md)** - GitHub API usage
- **[AI Models](docs/ai-models.md)** - AI/ML model documentation
- **[Error Handling](docs/error-handling.md)** - Error handling patterns

### Development Documentation
- **[Contributing Guide](CONTRIBUTING.md)** - How to contribute
- **[Development Setup](docs/development.md)** - Local development setup
- **[Testing Guide](docs/testing.md)** - Testing best practices

---

## 🤝 Contributing

We welcome contributions! Please see our [Contributing Guide](CONTRIBUTING.md) for details.

### Development Workflow

1. **Fork** the repository
2. **Create** a feature branch: `git checkout -b feature/amazing-feature`
3. **Make** your changes
4. **Run** tests: `python -m pytest tests/ -v`
5. **Commit** your changes: `git commit -m 'Add amazing feature'`
6. **Push** to the branch: `git push origin feature/amazing-feature`
7. **Open** a Pull Request

### Code Standards

- **Python 3.10+** compatibility
- **Type hints** for all functions
- **Docstrings** for all modules and functions
- **Tests** for all new features
- **Black** code formatting
- **Flake8** linting

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

### AI/ML Models
- **[DistilBERT](https://huggingface.co/distilbert-base-uncased)** - Code quality analysis
- **[BART](https://huggingface.co/facebook/bart-large-cnn)** - Text summarization
- **[Sentence Transformers](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2)** - Text embeddings

### Open Source Libraries
- **[Transformers](https://github.com/huggingface/transformers)** - Hugging Face transformers
- **[spaCy](https://github.com/explosion/spaCy)** - Advanced NLP processing
- **[TextBlob](https://github.com/sloria/TextBlob)** - Text processing
- **[Radon](https://github.com/rubik/radon)** - Code complexity analysis

---

## 📞 Support

- **📧 Email**: support@pullrequestbot.dev
- **🐛 Issues**: [GitHub Issues](https://github.com/likhitha1233/pull-request-bot/issues)
- **💬 Discussions**: [GitHub Discussions](https://github.com/likhitha1233/pull-request-bot/discussions)
- **📖 Documentation**: [Full Documentation](https://pullrequestbot.dev/docs)

---

## 🎉 Production Status

![Production Ready](https://img.shields.io/badge/status-production%20ready-brightgreen)
![Tests Passing](https://img.shields.io/badge/tests-35%20passing-brightgreen)
![Security](https://img.shields.io/badge/security-no%20vulnerabilities-brightgreen)
![Free](https://img.shields.io/badge/cost-100%25%20free-brightgreen)

**✅ This project is production-ready and actively maintained.**

---

<div align="center">

**⭐ Star this repository if it helped you!**

[🔝 Back to top](#-production-ready-pull-request-bot)

</div>
