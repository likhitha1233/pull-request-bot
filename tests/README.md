# Pull Request Bot Testing

This directory contains unit tests and integration tests for the Pull Request Bot.

## Test Structure

- `test_bot.py` - Main unit test suite
- `test_integration.py` - Integration tests for end-to-end workflows
- `test_config.py` - Test configuration and utilities
- `github_mock.py` - GitHub API mocking utilities
- `run_tests.py` - Test runner script

## Running Tests

### Unit Tests
```bash
python -m tests.run_tests --type unit
```

### Integration Tests
```bash
python -m tests.run_tests --type integration
```

### All Tests
```bash
python -m tests.run_tests --type all
```

## Test Coverage

### Unit Tests
- **Input Validation Tests**: Text, file content, PR numbers, repositories
- **Configuration Tests**: Loading, validation, reviewer/label logic
- **File Operations Tests**: Safe file type checking, path validation, complexity analysis
- **ML Function Tests**: Code quality scoring, diff summarization, LLM feedback (mocked)
- **NLP Analysis Tests**: Text quality analysis (mocked NLTK)

### Integration Tests
- **Complete Workflow Tests**: End-to-end bot execution with mocked dependencies
- **GitHub API Integration**: Mocked GitHub API responses and interactions
- **Error Handling Integration**: Failure scenarios and error recovery
- **Configuration Integration**: Real configuration loading and validation
- **File Processing Integration**: Multi-file processing pipeline

## Mock Strategy

### Unit Tests
- Avoid loading heavy ML models during testing
- Avoid making actual GitHub API calls
- Focus on individual function logic

### Integration Tests
- Mock external dependencies (GitHub API, ML models)
- Test component interactions and data flow
- Validate complete workflows and error scenarios

### GitHub API Mock
The `github_mock.py` module provides:
- Realistic GitHub API response simulation
- Configurable test scenarios
- Support for failure testing
- Stateful mock for complex interactions

## Test Scenarios

### Success Scenarios
- Normal PR processing with good quality code
- Proper reviewer and label assignment
- Successful API interactions
- Configuration loading and validation

### Failure Scenarios
- Low quality score rejection
- Missing configuration files
- Invalid PR numbers
- GitHub API failures
- File processing errors

### Edge Cases
- Empty PR descriptions
- Large file handling
- Malformed configuration
- Network timeouts (mocked)

## Test Data

Integration tests use realistic test data:
- Multi-language source files (Python, JavaScript, TypeScript)
- Realistic PR titles and descriptions
- Proper GitHub event structures
- Valid configuration files

## Running Individual Tests

```bash
# Run specific unit tests
python -m unittest tests.test_bot.TestInputValidation

# Run specific integration tests
python -m unittest tests.test_integration.TestBotIntegration

# Run with verbose output
python -m unittest tests.test_integration -v
```

This comprehensive testing strategy ensures the bot works correctly in various scenarios while maintaining fast test execution through intelligent mocking.
