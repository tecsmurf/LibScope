# Contributing to LibScope

Thank you for your interest in contributing to LibScope!

## Development Setup

```bash
# Clone the repository
git clone https://github.com/libscope/libscope.git
cd libscope

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # or .venv\Scripts\activate on Windows

# Install in editable mode with dev dependencies
pip install -e ".[dev]"
```

## Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=libscope --cov-report=term-missing

# Run specific test file
pytest tests/unit/core/test_event_bus.py
```

## Code Quality

```bash
# Type checking
mypy src/libscope --strict

# Linting and formatting
ruff check src/ tests/
ruff format src/ tests/
```

## Commit Conventions

We use [Conventional Commits](https://www.conventionalcommits.org/):

```
feat(core): add wildcard event subscriptions
fix(sdk): handle None metadata in event builder
docs(guides): add observer writing guide
test(integration): add multi-extension lifecycle test
```

## Pull Request Process

1. Fork the repository and create a feature branch.
2. Write tests for any new functionality.
3. Ensure all tests pass and type checking succeeds.
4. Update documentation if needed.
5. Submit a pull request with a clear description.

## Architecture

Before making changes, read the [Architecture Specification](libscope_architecture.md).

Key rules:
- **Core changes require an RFC** (see Constraint C4).
- **New extension points require architectural review** (see Constraint C7).
- **No circular imports** across layers (see Constraint C3).
- **All public APIs must have docstrings and tests** (see Constraint C6).
