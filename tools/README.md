# Utility Tools

This directory contains utility scripts for testing and analyzing HRM data.

## Scripts

### `generate_training_data.py`

Generate realistic 2-hour training data with warm-up, endurance zone, and cool-down phases.

**Training structure:**
- 0-10 min: Warm-up (HR 100 → 140)
- 10-110 min: Endurance zone (HR 140-155, Zone 2-3)
- 110-120 min: Cool-down (HR 155 → 100)

**Usage:**
```bash
python tools/generate_training_data.py
```

**Output:**
- Creates `test_dashboard.csv` with 7,200 samples (1 sample/second)
- Includes realistic HRV and RR intervals
- Ready for dashboard testing
- **Note:** CSV files are excluded from repository (`.gitignore`)

**Example:**
```bash
# Generate test data 
python tools/generate_training_data.py

# Test dashboard with generated data
poetry run garmin-hrm-web --csv-file test_dashboard.csv
```

---

### `analyze_training.py`

Analyze training data from CSV files to get detailed statistics.

**Features:**
- Training phase analysis (warm-up, endurance, cool-down)
- Heart rate zone distribution (Z0-Z5)
- RR interval statistics
- HRV (RMSSD) calculation

**Usage:**
```bash
python tools/analyze_training.py <csv_file>
```

**Example:**
```bash
# First, generate test data locally (required - not in repo)
python tools/generate_training_data.py

# Analyze generated test data
python tools/analyze_training.py test_dashboard.csv

# Analyze recorded session
python tools/analyze_training.py session_2024-01-15.csv
```

**Output:**
```
=== TRAINING PHASES ===
Total duration: 120.0 minutes (7200 samples)

Warm-up (0-10 min):
  Samples: 600
  HR range: 98 - 142 bpm
  HR avg: 119.5 bpm

=== HEART RATE ZONES ===
Zone Distribution:
  Z0 (  0-100 bpm):    2.5 min (  2.1%)
  Z1 (100-120 bpm):   15.3 min ( 12.8%)
  Z2 (120-140 bpm):   82.7 min ( 68.9%)
  Z3 (140-160 bpm):   18.2 min ( 15.2%)
  ...

=== RR INTERVALS ===
HRV (RMSSD): 42.3 ms
  Status: Normal HRV
```

---

## When to Use These Tools

**Use `generate_training_data.py` when:**
- Testing dashboard performance with large datasets
- Developing new chart features
- Demonstrating dashboard capabilities
- Creating reproducible test scenarios

**Use `analyze_training.py` when:**
- Reviewing completed training sessions
- Checking training zone distribution
- Monitoring HRV trends over time
- Validating training plan effectiveness

---

## Important Notes

**CSV Data Files:**
- All `*.csv` files are excluded from the repository (`.gitignore`)
- Test data must be generated locally using `generate_training_data.py`
- This prevents:
  - Large files in Git history
  - Personal training data being committed
  - Unnecessary repository bloat

**To get started:**
```bash
# 1. Generate test data first
python tools/generate_training_data.py

# 2. Now you can test the dashboard
poetry run garmin-hrm-web --csv-file test_dashboard.csv
```

---

## Notes

- Both scripts work with the standard CSV format used by the HRM monitor
- Generated data includes realistic physiological variations
- Zone calculations can be customized based on athlete's age and fitness level
