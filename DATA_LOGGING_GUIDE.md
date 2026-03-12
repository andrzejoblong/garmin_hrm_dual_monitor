# Data Logging & Analysis Guide 📊

## Recording Heart Rate Data

### Basic Recording

Save all heart rate data to a CSV file:

```bash
poetry run python -m garmin_hrm_dual_monitor --output hrm_data.csv
```

Output:
```
📝 Logging to: /Users/you/hrm_data.csv

Scanning for BLE devices...
Connecting to HRM-Dual:475286...
Connected.
...
Heart Rate: 74 bpm
Heart Rate: 75 bpm [RR: 801ms]
^C
✅ Data saved to: hrm_data.csv
```

### Recording with Debug Info

```bash
poetry run python -m garmin_hrm_dual_monitor --debug --output workout.csv
```

### Custom Output Path

```bash
# Absolute path
poetry run python -m garmin_hrm_dual_monitor -o /Users/you/data/workout_2026-03-11.csv

# Relative path
poetry run python -m garmin_hrm_dual_monitor -o ./data/morning_run.csv
```

## CSV File Format

### Columns

| Column | Description | Example |
|--------|-------------|---------|
| `timestamp` | ISO 8601 timestamp | `2026-03-11T14:23:45.123456` |
| `heart_rate` | Heart rate in bpm | `74` |
| `contact_detected` | Sensor contact status | `True` / `False` |
| `rr_avg_ms` | Average RR interval | `810.5` |
| `rr_count` | Number of RR intervals | `2` |
| `rr_intervals_ms` | All RR intervals | `801.2,819.8` |
| `raw_data` | Raw BLE hex data | `10 4a 51 0a` |

### Example CSV

```csv
timestamp,heart_rate,contact_detected,rr_avg_ms,rr_count,rr_intervals_ms,raw_data
2026-03-11T14:23:45.123456,74,True,810.5,1,810.5,10 4a 51 0a
2026-03-11T14:23:46.234567,74,True,,,0,00 4a
2026-03-11T14:23:47.345678,75,True,801.2,1,801.2,10 4b fb 07
```

## Data Analysis Examples

### Using Python & Pandas

```python
import pandas as pd
import matplotlib.pyplot as plt

# Load data
df = pd.read_csv('hrm_data.csv')
df['timestamp'] = pd.to_datetime(df['timestamp'])

# Basic statistics
print(f"Average HR: {df['heart_rate'].mean():.1f} bpm")
print(f"Min HR: {df['heart_rate'].min()} bpm")
print(f"Max HR: {df['heart_rate'].max()} bpm")
print(f"Duration: {(df['timestamp'].max() - df['timestamp'].min()).total_seconds():.0f} seconds")

# Plot heart rate over time
plt.figure(figsize=(12, 6))
plt.plot(df['timestamp'], df['heart_rate'])
plt.xlabel('Time')
plt.ylabel('Heart Rate (bpm)')
plt.title('Heart Rate Over Time')
plt.grid(True)
plt.xticks(rotation=45)
plt.tight_layout()
plt.savefig('heart_rate_plot.png')
plt.show()

# Calculate HRV (SDNN) from RR intervals
rr_values = df[df['rr_avg_ms'].notna()]['rr_avg_ms']
if len(rr_values) > 1:
    sdnn = rr_values.std()
    print(f"HRV (SDNN): {sdnn:.1f} ms")
```

### Using Excel

1. Open the CSV file in Excel
2. Select data → Insert → Chart → Line Chart
3. Use timestamp as X-axis, heart_rate as Y-axis
4. Calculate statistics using Excel functions:
   - Average: `=AVERAGE(B:B)`
   - Min: `=MIN(B:B)`
   - Max: `=MAX(B:B)`
   - SDNN: `=STDEV(D:D)`

### Quick Command-Line Analysis

```bash
# Count readings
wc -l hrm_data.csv

# Average heart rate (using awk)
awk -F',' 'NR>1 {sum+=$2; count++} END {print "Average HR:", sum/count, "bpm"}' hrm_data.csv

# Min/Max heart rate
awk -F',' 'NR>1 {print $2}' hrm_data.csv | sort -n | head -1  # Min
awk -F',' 'NR>1 {print $2}' hrm_data.csv | sort -n | tail -1  # Max
```

## Use Cases

### 1. Workout Tracking

Record your entire workout:

```bash
poetry run python -m garmin_hrm_dual_monitor -o workout_2026-03-11.csv
# Do your workout
# Press Ctrl+C when done
```

Analyze zones:
- Resting: < 100 bpm
- Fat burn: 100-130 bpm
- Cardio: 130-160 bpm
- Peak: > 160 bpm

### 2. Recovery Monitoring

Track resting heart rate trends:

```bash
# Every morning for a week
poetry run python -m garmin_hrm_dual_monitor -o resting_2026-03-11.csv
# Record for 5 minutes while sitting
```

Lower resting HR over time = better fitness!

### 3. HRV Analysis

For stress/recovery assessment:

```bash
poetry run python -m garmin_hrm_dual_monitor -o hrv_morning.csv
# Record for 5-10 minutes while relaxed
```

Analyze `rr_intervals_ms` for:
- SDNN (overall HRV)
- RMSSD (parasympathetic activity)
- pNN50 (percentage of consecutive RR intervals > 50ms different)

### 4. Sleep Tracking

Record overnight (if sensor is comfortable):

```bash
# Before sleep
nohup poetry run python -m garmin_hrm_dual_monitor -o sleep_2026-03-11.csv &
# Kill process in morning
```

## Advanced: Real-time Processing

Create a custom script that reads and processes data:

```python
import csv
from datetime import datetime

def monitor_callback(hr, rr_avg):
    if hr > 180:
        print(f"⚠️  WARNING: High HR detected: {hr} bpm")
    
    if rr_avg and rr_avg < 300:
        print(f"⚠️  WARNING: Very short RR interval: {rr_avg}ms")

# Read CSV as it's being written
# Process in real-time for alerts
```

## Tips

1. **File naming**: Use descriptive names with dates
   - `workout_2026-03-11_morning.csv`
   - `resting_hr_week12.csv`
   - `race_marathon_2026-04-15.csv`

2. **Backup**: Keep copies of important workout data

3. **Long recordings**: CSV files are small (~1KB per minute)
   - 1 hour workout ≈ 60KB
   - No storage concerns!

4. **Combine data**: Merge multiple CSV files for trend analysis

```bash
# Combine multiple files
cat workout_*.csv | head -1 > all_workouts.csv
cat workout_*.csv | grep -v timestamp >> all_workouts.csv
```

## Next Steps

- Create a dashboard with real-time plotting
- Export to fitness apps (Strava, TrainingPeaks)
- Build a personal HR database
- Correlate with other metrics (sleep, stress, performance)

**Start logging your data now and track your fitness journey!** 🏃‍♂️📈
