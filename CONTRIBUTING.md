# Contributing to WebHarvest-CLI 🌾

Thank you for your interest in contributing to WebHarvest-CLI! This document provides guidelines for contributing.

## 📋 How to Contribute

### Reporting Bugs

1. Check if the bug has already been reported in [Issues](https://github.com/gitstq/WebHarvest-CLI/issues)
2. If not, create a new issue with:
   - Clear description of the bug
   - Steps to reproduce
   - Expected vs actual behavior
   - Python version and OS
   - Relevant logs or error messages

### Suggesting Features

1. Open an issue with the `[Feature Request]` label
2. Describe the feature and its use case
3. Explain why it would be useful for other users

### Submitting Pull Requests

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/your-feature-name`
3. Write your code with clear comments
4. Add tests for new functionality
5. Ensure all tests pass: `pytest tests/ -v`
6. Commit with conventional commit messages:
   - `feat: add new feature`
   - `fix: fix a bug`
   - `docs: update documentation`
   - `refactor: code refactoring`
   - `test: add/update tests`
7. Push to your fork: `git push origin feature/your-feature-name`
8. Create a Pull Request

### Code Style

- Follow PEP 8 guidelines
- Use `ruff` for linting: `ruff check webharvest_cli/`
- Maximum line length: 100 characters
- Write docstrings for all public functions and classes

### Development Setup

```bash
# Clone the repository
git clone https://github.com/gitstq/WebHarvest-CLI.git
cd WebHarvest-CLI

# Install dependencies
pip install -r requirements.txt

# Install in development mode
pip install -e .

# Run tests
pytest tests/ -v

# Run with verbose output
python -m webharvest_cli.cli -v fetch https://example.com
```

## 📄 License

By contributing, you agree that your contributions will be licensed under the MIT License.
