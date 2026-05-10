# Contributing to Hash Sentinel

Thank you for your interest in contributing to Hash Sentinel! This document provides
guidelines and instructions for contributing.

## Table of Contents

- [Code of Conduct](#code-of-conduct)
- [Getting Started](#getting-started)
- [Development Setup](#development-setup)
- [Making Changes](#making-changes)
- [Coding Standards](#coding-standards)
- [Testing](#testing)
- [Documentation](#documentation)
- [Submitting Changes](#submitting-changes)
- [Release Process](#release-process)

## Code of Conduct

This project follows a standard code of conduct. Please be respectful and
constructive in all interactions.

## Getting Started

### Finding Issues to Work On

- Look for issues labeled `good first issue` for beginner-friendly tasks
- Issues labeled `help wanted` are open for community contribution
- Feel free to ask questions on any issue before starting work

### Reporting Bugs

When reporting bugs, please include:

1. Python version and operating system
2. Hash Sentinel version
3. Minimal code example to reproduce the issue
4. Expected behavior vs actual behavior
5. Full error traceback if applicable

### Suggesting Features

Feature requests are welcome! Please:

1. Check existing issues to avoid duplicates
2. Describe the use case and motivation
3. Provide examples of how the feature would be used

## Development Setup

### Prerequisites

- Python 3.8 or higher
- pip and virtualenv
- Git

### Setting Up Your Environment

```bash
# Fork and clone the repository
git clone https://github.com/YOUR_USERNAME/hash-sentinel.git
cd hash-sentinel

# Create a virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install in development mode with all dependencies
pip install -e ".[dev]"

# Install pre-commit hooks
pre-commit install
```

### Project Structure

```
hash-sentinel/
├── src/hash_sentinel/    # Main package
│   ├── __init__.py
│   ├── core.py           # Core functionality
│   ├── hasher.py         # Hash computation
│   ├── monitor.py        # Monitoring orchestration
│   ├── watcher.py        # Filesystem watching
│   ├── snapshot.py       # Snapshot management
│   ├── delta.py          # Change detection
│   ├── alerts.py         # Alert system
│   ├── cli.py            # Command-line interface
│   └── ...               # Other modules
├── tests/                # Test suite
├── docs/                 # Documentation
└── examples/             # Usage examples
```

## Making Changes

### Branching Strategy

1. Create a branch from `main` for your changes
2. Use descriptive branch names: `feature/add-blake2-hash`, `fix/watcher-memory-leak`
3. Keep branches focused on a single issue or feature

### Commit Messages

We use conventional commit messages:

```
type: short description

Optional longer description explaining the change in detail.

Fixes #123
```

Types:
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation only
- `style`: Code style changes (formatting, etc.)
- `refactor`: Code refactoring
- `test`: Adding or updating tests
- `chore`: Maintenance tasks

## Coding Standards

### Python Style

- Follow PEP 8 style guidelines
- Use type hints for all function signatures
- Maximum line length: 100 characters
- Use docstrings for all public modules, classes, and functions

### Code Quality Tools

```bash
# Format code
black src/ tests/

# Sort imports
isort src/ tests/

# Lint code
flake8 src/ tests/

# Type checking
mypy src/
```

### Example Code Style

```python
from typing import Optional, List
from pathlib import Path

from hash_sentinel.exceptions import HashSentinelError


def compute_file_hash(
    file_path: Path,
    algorithm: str = "sha256",
    chunk_size: int = 8192,
) -> str:
    """
    Compute the cryptographic hash of a file.

    Args:
        file_path: Path to the file to hash.
        algorithm: Hash algorithm to use (sha256, sha512, md5).
        chunk_size: Size of chunks to read at a time.

    Returns:
        Hexadecimal hash string.

    Raises:
        HashSentinelError: If the file cannot be read.
    """
    # Implementation here
    pass
```

## Testing

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=hash_sentinel --cov-report=html

# Run specific test file
pytest tests/test_hasher.py

# Run tests matching a pattern
pytest -k "test_sha256"
```

### Writing Tests

- Place tests in the `tests/` directory
- Name test files `test_*.py`
- Use descriptive test function names
- Include both positive and negative test cases
- Use fixtures for common setup

```python
import pytest
from hash_sentinel.hasher import FileHasher


class TestFileHasher:
    """Tests for the FileHasher class."""

    @pytest.fixture
    def hasher(self):
        """Create a FileHasher instance."""
        return FileHasher(algorithm="sha256")

    def test_hash_file_returns_hex_string(self, hasher, tmp_path):
        """Test that hashing a file returns a hex string."""
        test_file = tmp_path / "test.txt"
        test_file.write_text("hello world")
        
        result = hasher.hash_file(test_file)
        
        assert isinstance(result, str)
        assert len(result) == 64  # SHA-256 hex length

    def test_hash_nonexistent_file_raises_error(self, hasher):
        """Test that hashing a nonexistent file raises an error."""
        with pytest.raises(FileNotFoundError):
            hasher.hash_file(Path("/nonexistent/file.txt"))
```

## Documentation

### Updating Documentation

- Update docstrings when changing function signatures
- Update `docs/` files for user-facing changes
- Include code examples in documentation
- Keep the README.md up to date

### Building Documentation

```bash
# Build docs locally
cd docs
make html

# View in browser
open _build/html/index.html
```

## Submitting Changes

### Pull Request Process

1. Ensure all tests pass locally
2. Update documentation as needed
3. Add entry to CHANGELOG.md under "Unreleased"
4. Create a pull request with a clear description
5. Link related issues in the PR description
6. Respond to review feedback promptly

### Pull Request Template

```markdown
## Description
Brief description of the changes.

## Type of Change
- [ ] Bug fix
- [ ] New feature
- [ ] Breaking change
- [ ] Documentation update

## Testing
Describe how you tested the changes.

## Checklist
- [ ] Tests pass locally
- [ ] Code follows style guidelines
- [ ] Documentation updated
- [ ] CHANGELOG.md updated
```

## Release Process

Releases are managed by maintainers. The process:

1. Update version in `pyproject.toml`
2. Update CHANGELOG.md with release date
3. Create a git tag: `git tag v0.1.0`
4. Push tag: `git push origin v0.1.0`
5. GitHub Actions builds and publishes to PyPI

## Questions?

Feel free to:
- Open an issue for questions
- Start a discussion in GitHub Discussions
- Reach out to maintainers

Thank you for contributing to Hash Sentinel!
