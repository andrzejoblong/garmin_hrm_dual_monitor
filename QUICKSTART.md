# Quick Start Guide

## Installation

```bash
# Install dependencies
poetry install

# Or using Makefile
make install
```

## Running the Application

```bash
# Method 1: Using Poetry
poetry run python -m hrm_dual_debugger

# Method 2: Activate virtual environment
poetry shell
python -m hrm_dual_debugger

# Method 3: Using the console script
poetry run hrm-debugger

# Method 4: Using Makefile
make run
```

## Development Commands

```bash
# Run tests
make test
# or: poetry run pytest -v

# Format code
make format
# or: poetry run black src tests && poetry run isort src tests

# Lint code
make lint
# or: poetry run ruff check src tests && poetry run mypy src

# Clean cache files
make clean
```

## Pre-commit Setup

```bash
# Install pre-commit hooks
poetry run pre-commit install

# Run pre-commit manually
poetry run pre-commit run --all-files
```

## Project Structure

```
hrm-dual-debugger/
├── src/hrm_dual_debugger/   # Main source code
│   ├── __init__.py          # Package initialization
│   ├── __main__.py          # Entry point
│   └── reader.py            # Heart rate reader logic
├── tests/                   # Test files
│   ├── __init__.py
│   └── test_reader.py
├── pyproject.toml           # Project configuration
├── poetry.lock              # Locked dependencies
├── README.md                # Project documentation
├── CONTRIBUTING.md          # Contribution guidelines
├── CHANGELOG.md             # Version history
├── LICENSE                  # MIT License
├── Makefile                 # Convenience commands
└── .pre-commit-config.yaml  # Pre-commit configuration
```

## Common Tasks

### Add a new dependency

```bash
# Production dependency
poetry add package-name

# Development dependency
poetry add --group dev package-name
```

### Update dependencies

```bash
poetry update
```

### View installed packages

```bash
poetry show
```

### Check Python environment

```bash
poetry env info
```

## Troubleshooting

### Poetry not found
Install Poetry: `curl -sSL https://install.python-poetry.org | python3 -`

### Python version mismatch
Ensure Python 3.10+ is installed: `python --version`

### BLE connection issues
- Ensure Bluetooth is enabled
- Check device permissions
- Verify HRM device is in pairing mode

## Help

For more information, see:
- [README.md](README.md) - Full documentation
- [CONTRIBUTING.md](CONTRIBUTING.md) - Development guide
- Run `make help` - Available commands
