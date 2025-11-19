# Contributing to Discord n8n Bot

Thank you for your interest in contributing to the Discord n8n Bot! This document provides guidelines and information for contributors.

## 🚀 Getting Started

### Prerequisites

- Python 3.11 or higher
- Git
- Docker (optional, for testing)
- Discord bot token (for testing)
- n8n instance (optional, for testing)

### Development Setup

1. **Fork and Clone**
   ```bash
   git clone https://github.com/yourusername/discord-n8n-bot.git
   cd discord-n8n-bot
   ```

2. **Create Virtual Environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install Dependencies**
   ```bash
   pip install -r requirements-dev.txt
   ```

4. **Set Up Environment**
   ```bash
   cp .env.example .env
   # Edit .env with your test configuration
   ```

5. **Set Up Pre-commit Hooks**
   ```bash
   pre-commit install
   ```

6. **Run Tests**
   ```bash
   pytest
   ```

## 📋 Development Workflow

### 1. Create Issue

Before starting work, create an issue to discuss your planned changes:
- Bug reports
- Feature requests
- Documentation improvements
- Performance enhancements

### 2. Create Branch

```bash
git checkout -b feature/your-feature-name
# or
git checkout -b fix/your-bug-fix
```

### 3. Make Changes

Follow these guidelines:
- **Code Style**: Use Black for formatting, isort for imports
- **Type Hints**: Add type annotations where appropriate
- **Documentation**: Include docstrings for new functions/classes
- **Tests**: Add tests for new functionality
- **Security**: Follow security best practices

### 4. Run Tests and Checks

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=bot --cov=cogs

# Code formatting
black .
isort .

# Linting
flake8 .
mypy .

# Security check
bandit -r .
```

### 5. Commit Changes

```bash
git add .
git commit -m "feat: add new feature description"
```

Follow [Conventional Commits](https://www.conventionalcommits.org/) format:
- `feat:` for new features
- `fix:` for bug fixes
- `docs:` for documentation changes
- `style:` for code style changes
- `refactor:` for code refactoring
- `test:` for test changes
- `chore:` for maintenance tasks

### 6. Push and Create PR

```bash
git push origin feature/your-feature-name
```

Create a Pull Request with:
- Clear description of changes
- Related issue number
- Testing instructions
- Screenshots if applicable

## 🏗️ Code Architecture

### Core Components

- **bot/**: Core bot logic and configuration
- **cogs/**: Discord command modules
- **templates/**: Code generation templates
- **tests/**: Test suite
- **docs/**: Documentation

### Design Principles

1. **Security First**: All user inputs must be validated
2. **Modularity**: Keep components loosely coupled
3. **Extensibility**: Easy to add new features
4. **Documentation**: Code should be self-documenting
5. **Testing**: Comprehensive test coverage

### Adding New Features

1. **Core Features**: Add to `bot/` modules
2. **Commands**: Create new cogs in `cogs/`
3. **Templates**: Add to `templates/` directory
4. **Tests**: Add corresponding tests in `tests/`

## 🧪 Testing Guidelines

### Test Structure

```
tests/
├── unit/                   # Unit tests
│   ├── test_bot.py
│   ├── test_config.py
│   └── test_validators.py
├── integration/            # Integration tests
│   ├── test_commands.py
│   └── test_workflows.py
└── fixtures/              # Test data
    └── sample_payloads.json
```

### Writing Tests

1. **Unit Tests**: Test individual functions/classes
2. **Integration Tests**: Test component interactions
3. **Mock External Dependencies**: Use pytest-mock for external APIs
4. **Test Coverage**: Aim for >80% coverage

### Example Test

```python
import pytest
from bot.validators import InputValidator

def test_validate_command_name():
    """Test command name validation."""
    validator = InputValidator()

    # Valid names
    assert validator.validate_command_name("weather") == "weather"
    assert validator.validate_command_name("weather_now") == "weather_now"

    # Invalid names
    with pytest.raises(ValidationError):
        validator.validate_command_name("1weather")

    with pytest.raises(ValidationError):
        validator.validate_command_name("")
```

## 📝 Documentation

### Documentation Types

1. **Code Documentation**: Docstrings and type hints
2. **User Documentation**: README and guides
3. **API Documentation**: Auto-generated from docstrings
4. **Developer Documentation**: Architecture and guides

### Writing Documentation

- Use clear, concise language
- Include code examples
- Add screenshots where helpful
- Keep documentation up to date

## 🔒 Security Considerations

### Security Guidelines

1. **Input Validation**: Always validate user inputs
2. **SSRF Prevention**: Block private IP ranges
3. **Rate Limiting**: Implement appropriate rate limits
4. **Error Handling**: Don't expose internal errors
5. **Dependencies**: Keep dependencies updated

### Security Review

Before merging changes:
- Review input validation
- Check for potential vulnerabilities
- Test with malformed inputs
- Verify error handling

## 🐳 Docker Development

### Local Development

```bash
# Build development image
docker build -f Dockerfile.dev -t discord-n8n-bot-dev .

# Run with hot reloading
docker-compose -f docker-compose.dev.yml up

# Run tests in container
docker-compose -f docker-compose.dev.yml exec bot pytest
```

### Production Testing

```bash
# Build production image
docker build -t discord-n8n-bot .

# Test production configuration
docker run --env-file .env discord-n8n-bot
```

## 🚀 Release Process

### Version Management

We use [Semantic Versioning](https://semver.org/):
- **MAJOR**: Breaking changes
- **MINOR**: New features (backward compatible)
- **PATCH**: Bug fixes (backward compatible)

### Release Checklist

**🚨 IMPORTANT: Quality Gate Requirement**
Before creating any release, you MUST complete the [Quality Assessment Report](docs/QUALITY_ASSESSMENT.md) review process.

**Pre-Release Quality Check:**
1. **[Quality Assessment](docs/QUALITY_ASSESSMENT.md)** - Complete and update quality assessment
2. **Update Version**: Update version in `__init__.py`
3. **Update Changelog**: Add changes to `CHANGELOG.md`
4. **Run Tests**: Ensure all tests pass (68/68)
5. **Check Coverage**: Verify test coverage meets requirements
6. **Security Review**: Run security scans (bandit, safety)
7. **Documentation**: Update documentation
8. **Create Tag**: `git tag v1.0.0`
9. **Push Tag**: `git push origin v1.0.0`

**Quality Gate Requirements:**
- Overall quality score >= 8.0/10
- No critical security issues
- All tests passing
- Documentation up to date
- No outstanding blockers

## 🤝 Community Guidelines

### Code of Conduct

- Be respectful and inclusive
- Welcome newcomers and help them learn
- Focus on constructive feedback
- Assume good intentions

### Getting Help

- **Issues**: For bug reports and feature requests
- **Discussions**: For questions and ideas
- **Discord**: For real-time discussion (link in README)

## 📊 Metrics

### Contribution Metrics

We track:
- Number of contributors
- Pull request response time
- Issue resolution time
- Test coverage percentage

### Quality Metrics

- Code coverage: Target >80%
- Code quality: Pass all linting checks
- Security: Pass security scans
- Documentation: Up-to-date docs

## 🎯 Areas for Contribution

### High Priority

1. **Test Coverage**: Increase test coverage
2. **Documentation**: Improve user and developer docs
3. **Performance**: Optimize bot performance
4. **Security**: Enhance security features

### Feature Ideas

1. **Command Templates**: More command templates
2. **Analytics**: Usage analytics and monitoring
3. **UI Components**: Rich Discord UI components
4. **Integrations**: More third-party integrations

### Bug Fixes

Check the [Issues](https://github.com/yourusername/discord-n8n-bot/issues) page for:
- Bug reports with "good first issue" label
- Performance issues
- Documentation issues

## 📧 Contact

- **Maintainers**: [maintainer@example.com]
- **Security Issues**: [security@example.com]
- **General Questions**: Use GitHub Discussions

---

Thank you for contributing to Discord n8n Bot! Your contributions help make this project better for everyone. 🎉