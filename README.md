# Garmin HRM-Dual Monitor

BLE Heart Rate Monitor for Garmin HRM-Dual - A Python application for reading and monitoring heart rate data from Garmin HRM-Dual heart rate monitors.

## Features

- Automatic BLE Garmin HRM-Dual discovery
- Real-time heart rate monitoring
- **RR-Interval data extraction** (for HRV analysis)
- Battery level reading
- Device information retrieval (manufacturer, model, firmware, etc.)
- Debug mode for raw BLE data inspection

## Installation

### Prerequisites

- Python 3.10 or higher
- Poetry (for dependency management)

### Setup

1. Clone this repository
2. Install dependencies using Poetry:

```bash
poetry install
```

## Usage

Run the application using Poetry:

```bash
poetry run python -m garmin_hrm_dual_monitor
```

Or activate the virtual environment first:

```bash
poetry shell
python -m garmin_hrm_dual_monitor
```

### Debug Mode

To see raw BLE data and debug information:

```bash
poetry run python -m garmin_hrm_dual_monitor --debug
```

This will show:
- Raw flag bytes in hex and binary
- Heart rate format (UINT8/UINT16)
- Sensor contact status bits
- Full raw data from the device

### Data Logging

To save heart rate data to a CSV file:

```bash
poetry run python -m garmin_hrm_dual_monitor --output hrm_data.csv
```

#### Advanced Logging Options

**Automatic flush to disk** (prevent data loss on long workouts):
```bash
poetry run python -m garmin_hrm_dual_monitor --output workout.csv --flush-interval 30
```
- Default: 10 seconds
- For 1.5 hour workout: use 30-60 seconds to reduce disk writes
- Data is automatically saved every N seconds (not kept in memory)

**Skip invalid samples** (only save clean data):
```bash
poetry run python -m garmin_hrm_dual_monitor --output clean_data.csv --skip-invalid
```
- Skips samples with abnormal RR intervals (>2× expected)
- Skips samples when no RR intervals for >2 seconds
- Useful for creating charts without outliers

**Combined example** (long workout with clean data):
```bash
poetry run python -m garmin_hrm_dual_monitor --output marathon.csv --flush-interval 60 --skip-invalid
```

Or combine with debug mode:

```bash
poetry run python -m garmin_hrm_dual_monitor --debug --output hrm_data.csv
```

The CSV file will contain:
- `timestamp` - ISO format timestamp
- `heart_rate` - Heart rate in bpm
- `contact_detected` - Whether sensor contact was detected
- `rr_avg_ms` - Average RR interval in milliseconds
- `rr_count` - Number of RR intervals in this reading
- `rr_intervals_ms` - Individual RR intervals (comma-separated)
- `raw_data` - Raw BLE data in hex format

### Web Dashboard

View your heart rate data in a beautiful web interface:

**View saved CSV data:**
```bash
poetry run garmin-hrm-web --csv-file workout.csv
```

Then open: http://localhost:8080

**Features:**
- 📊 Interactive charts (Chart.js)
- 💓 Real-time heart rate display
- 📈 Training zones visualization
- 🎯 HRV (RMSSD) calculation
- ⚠️ Data quality warnings
- 📱 Responsive design

**Live streaming** (coming soon):
```bash
# Terminal 1: Start monitoring with live mode
poetry run python -m garmin_hrm_dual_monitor --output workout.csv

# Terminal 2: Start web dashboard
poetry run garmin-hrm-web --csv-file workout.csv

# Click "Connect Live Stream" in dashboard
```

**Custom port:**
```bash
poetry run garmin-hrm-web --csv-file workout.csv --port 3000
```

## Development

### Installing Development Dependencies

```bash
poetry install --with dev
```

### Running Tests

```bash
poetry run pytest
```

### Code Formatting

```bash
poetry run black src tests
poetry run isort src tests
```

### Linting

```bash
poetry run ruff check src tests
poetry run mypy src
```

## License

MIT License

## Author

sqm
