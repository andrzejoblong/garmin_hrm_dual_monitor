# Contributing to Garmin HRM-Dual Monitor

Thank you for your interest in contributing to Garmin HRM-Dual Monitor!

## Development Setup

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd hrm-dual-debugger
   ```

2. **Install Poetry** (if not already installed)
   ```bash
   curl -sSL https://install.python-poetry.org | python3 -
   ```

3. **Install dependencies**
   ```bash
   poetry install
   ```

4. **Set up pre-commit hooks**
   ```bash
   poetry run pre-commit install
   ```

## Development Workflow

### Running the Application

```bash
# Using Poetry
poetry run python -m garmin_hrm_dual_monitor

# Or activate the virtual environment
poetry shell
python -m garmin_hrm_dual_monitor

# Using Makefile
make run
```

### Running Tests

```bash
# Run all tests
poetry run pytest

# Run with verbose output
poetry run pytest -v

# Run specific test file
poetry run pytest tests/test_reader.py

# Using Makefile
make test
```

### Code Quality

#### Formatting

We use `black` and `isort` for code formatting:

```bash
# Format code
poetry run black src tests
poetry run isort src tests

# Using Makefile
make format
```

#### Linting

We use `ruff` and `mypy` for linting:

```bash
# Run linters
poetry run ruff check src tests
poetry run mypy src

# Using Makefile
make lint
```

#### Pre-commit Hooks

Pre-commit hooks will automatically run on every commit. To run them manually:

```bash
poetry run pre-commit run --all-files
```

### Code Style Guidelines

- Follow PEP 8 style guidelines
- Use type hints where appropriate
- Write docstrings for functions and classes
- Keep line length to 100 characters
- Write descriptive variable and function names

### Testing Guidelines

- Write tests for new features
- Maintain or improve code coverage
- Use descriptive test names
- Test edge cases and error conditions

### Project Structure

```
garmin-hrm-dual-monitor/
├── src/
│   └── garmin_hrm_dual_monitor/
│       ├── __init__.py
│       ├── __main__.py
│       └── reader.py
├── tests/
│   ├── __init__.py
│   └── test_reader.py
├── pyproject.toml
├── README.md
├── LICENSE
├── Makefile
└── .pre-commit-config.yaml
```

### Pull Request Process

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes
4. Run tests and linters
5. Commit your changes (`git commit -m 'Add amazing feature'`)
6. Push to the branch (`git push origin feature/amazing-feature`)
7. Open a Pull Request

### Commit Message Guidelines

- Use clear and descriptive commit messages
- Start with a verb in present tense (e.g., "Add", "Fix", "Update")
- Keep the first line under 50 characters
- Add detailed description if necessary

### Bug Reports

When reporting bugs, please include:
- Description of the issue
- Steps to reproduce
- Expected behavior
- Actual behavior
- System information (OS, Python version)

### Feature Requests

We welcome feature requests! Please:
- Clearly describe the feature
- Explain why it would be useful
- Provide examples if possible

## Questions?

If you have questions, feel free to open an issue for discussion.

Thank you for contributing! 🎉
