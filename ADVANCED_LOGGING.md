# Advanced Logging Features

## Overview

The Garmin HRM-Dual Monitor includes advanced logging capabilities designed for:
- **Long workouts** (1.5+ hours) without memory issues
- **Clean data collection** for charting and analysis
- **Data integrity** with automatic disk flushing
- **Post-processing** ready CSV files

## Features

### 1. Automatic Flush Interval

**Problem:** Long workouts keep data in memory buffer, risking data loss on crashes.

**Solution:** Automatic periodic flushing to disk.

```bash
poetry run python -m garmin_hrm_dual_monitor --output workout.csv --flush-interval 30
```

**How it works:**
- Every N seconds, CSV buffer is flushed to disk
- Memory is cleared after each flush
- No data loss even if program crashes
- Default: 10 seconds (suitable for most workouts)

**Recommended intervals:**
| Workout Duration | Recommended Interval | Reasoning |
|-----------------|---------------------|-----------|
| < 30 minutes    | 10s (default)       | Frequent saves, minimal overhead |
| 30-60 minutes   | 20-30s              | Balanced performance |
| 1-2 hours       | 30-60s              | Reduce disk writes |
| 2+ hours        | 60-120s             | Minimize I/O overhead |

**Example - Marathon tracking:**
```bash
# ~3 hour marathon with 60s flush interval
poetry run python -m garmin_hrm_dual_monitor --output marathon_2026.csv --flush-interval 60
```

**Debug mode shows flush events:**
```bash
poetry run python -m garmin_hrm_dual_monitor --debug --output test.csv --flush-interval 5
```
Output:
```
Heart Rate: 95 bpm [RR: 632ms]
Heart Rate: 96 bpm [RR: 625ms]
[DEBUG] CSV flushed to disk (interval: 5s)
```

### 2. Skip Invalid Samples

**Problem:** Poor sensor contact creates outliers that ruin charts and analysis.

**Solution:** Automatically skip invalid samples during recording.

```bash
poetry run python -m garmin_hrm_dual_monitor --output clean.csv --skip-invalid
```

**What gets skipped:**

1. **Abnormal RR intervals** (>2× expected):
   ```
   HR: 90 bpm, RR: 1371 ms  ← SKIPPED (expected: 667 ms)
   HR: 90 bpm, RR: 5148 ms  ← SKIPPED (expected: 667 ms)
   ```

2. **Missing RR intervals** (>2 seconds without RR data):
   ```
   HR: 90 bpm [RR: 1371ms]   ← LAST VALID
   HR: 90 bpm                ← SKIPPED (2.1s since RR)
   HR: 90 bpm                ← SKIPPED (3.2s since RR)
   HR: 90 bpm                ← SKIPPED (4.3s since RR)
   HR: 91 bpm [RR: 659ms]    ← VALID AGAIN
   ```

**Terminal output:**
```
🔍 Skip invalid mode: Only valid samples will be saved to CSV

Heart Rate: 90 bpm [RR: 632ms] ✓          # Saved
Heart Rate: 90 bpm [RR: 1500ms]            # NOT saved
⚠️  WARNING: RR interval (1500 ms) >> expected (667 ms) - Check sensor contact!
Heart Rate: 90 bpm                         # NOT saved
⚠️  WARNING: No RR intervals for 2.3s - Check sensor contact!
Heart Rate: 91 bpm [RR: 659ms] ✓          # Saved
```

**When to use:**
- ✅ Creating charts/graphs (no outliers)
- ✅ HRV analysis (requires clean RR data)
- ✅ Training zone analysis
- ✅ Post-workout reports
- ❌ Troubleshooting sensor issues (you want to see problems!)
- ❌ Debugging mode (need all data)

### 3. Combined Usage

**Recommended for long, clean workouts:**

```bash
poetry run python -m garmin_hrm_dual_monitor \
  --output cycling_60min.csv \
  --flush-interval 30 \
  --skip-invalid
```

**Benefits:**
- ✅ No memory buildup (30s flush)
- ✅ No invalid data (skip-invalid)
- ✅ Ready for charting
- ✅ Safe for long workouts

## Use Cases

### Use Case 1: Marathon Training Run

**Scenario:** 2-hour training run, want clean HR data for analysis

```bash
poetry run python -m garmin_hrm_dual_monitor \
  --output long_run_$(date +%Y%m%d).csv \
  --flush-interval 60 \
  --skip-invalid
```

**Result:**
- CSV with only valid samples
- Flushed every 60 seconds
- Perfect for creating pace/HR correlation charts

### Use Case 2: Troubleshooting Sensor Contact

**Scenario:** New sensor, testing if it works properly

```bash
poetry run python -m garmin_hrm_dual_monitor \
  --output sensor_test.csv \
  --flush-interval 10
```

**Result:**
- All samples saved (even invalid ones)
- Frequent flush (every 10s) for real-time checking
- Can analyze CSV to see exactly when contact was lost

### Use Case 3: Indoor Cycling Class

**Scenario:** 45-minute spin class, want data for fitness app

```bash
poetry run python -m garmin_hrm_dual_monitor \
  --output spin_class.csv \
  --flush-interval 20 \
  --skip-invalid
```

**Result:**
- Clean data every 20 seconds
- No invalid samples from movement
- Ready to import into Strava/TrainingPeaks

### Use Case 4: Quick Test

**Scenario:** Testing if sensor is positioned correctly

```bash
poetry run python -m garmin_hrm_dual_monitor --output test.csv
```

**Result:**
- Default 10s flush (fast feedback)
- All samples saved (see warnings in real-time)
- Quick validation

## Data Integrity

### Flush Mechanism

**Without flush interval:**
```
Sample 1 → Buffer (RAM)
Sample 2 → Buffer (RAM)
...
Sample 1000 → Buffer (RAM)
Program crash → ❌ ALL DATA LOST
```

**With flush interval (30s):**
```
0-30s:   Samples 1-30 → Buffer (RAM) → Flush → ✅ Saved to disk
30-60s:  Samples 31-60 → Buffer (RAM) → Flush → ✅ Saved to disk
60s:     Program crash → ❌ Lost only last 30 samples (30s worth)
```

### Final Flush

On exit (Ctrl+C or normal termination):
```python
# Automatic final flush
csv_file.flush()  # Ensure all data is written
csv_file.close()
print(f"✅ Data saved to: {output_file}")
```

**Always saved:**
- Keyboard interrupt (Ctrl+C) → ✅
- Sensor disconnection → ✅
- Program completion → ✅

## Performance Considerations

### Memory Usage

**Default (10s flush):**
- ~10 samples in buffer (1 sample/second)
- Memory: ~1-2 KB
- Disk writes: ~360 per hour

**Long workout (60s flush):**
- ~60 samples in buffer
- Memory: ~6-12 KB
- Disk writes: ~60 per hour

**Verdict:** Memory impact is negligible even with large intervals.

### Disk I/O

**Impact of flush interval:**

| Interval | Flushes/hour | I/O overhead | Recommendation |
|----------|--------------|--------------|----------------|
| 5s       | 720          | High         | Testing only   |
| 10s      | 360          | Medium       | ✅ Default     |
| 30s      | 120          | Low          | ✅ Long workouts |
| 60s      | 60           | Very low     | ✅ Ultra endurance |
| 120s     | 30           | Minimal      | Extreme cases only |

### CPU Usage

Flush operation: <1ms per flush (negligible)

## Data Validation

### Valid Sample Criteria

A sample is considered **valid** if:

1. **Has RR intervals** AND **RR intervals are normal**:
   ```python
   expected_rr = 60000 / heart_rate
   avg_rr = sum(rr_intervals) / len(rr_intervals)
   is_valid = avg_rr <= expected_rr * 2.0
   ```

2. **OR** recently had RR intervals (<2 seconds ago):
   ```python
   time_since_last_rr = now - last_rr_time
   is_valid = time_since_last_rr <= 2.0
   ```

### Examples

**Valid samples:**
```csv
timestamp,heart_rate,rr_avg_ms,rr_count
2026-03-11T20:00:01,95,632.1,1      ✅ Normal RR
2026-03-11T20:00:02,96,625.5,2      ✅ Normal RR
2026-03-11T20:00:03,96,,0           ✅ No RR but <2s since last
```

**Invalid samples (skipped with --skip-invalid):**
```csv
2026-03-11T20:00:10,90,1371.0,1     ❌ RR too high (1371 > 667*2)
2026-03-11T20:00:13,90,,0           ❌ No RR for >2s
2026-03-11T20:00:14,90,,0           ❌ No RR for >2s
```

## Post-Processing vs Pre-Filtering

### Option 1: Record Everything, Filter Later

**Advantages:**
- ✅ Can change filtering criteria later
- ✅ Can analyze sensor contact issues
- ✅ Full data for troubleshooting

**Disadvantages:**
- ❌ Larger CSV files
- ❌ Need to filter before charting
- ❌ Outliers in raw data

**Use when:**
- Testing new sensor
- Diagnosing contact problems
- Research/analysis

### Option 2: Filter During Recording (--skip-invalid)

**Advantages:**
- ✅ Smaller CSV files
- ✅ Ready for charting immediately
- ✅ No post-processing needed

**Disadvantages:**
- ❌ Can't see what was filtered
- ❌ Can't change criteria later
- ❌ Missing data during sensor issues

**Use when:**
- Sensor is known to work well
- Want clean data for fitness apps
- Creating charts/graphs

### Recommendation

**Learning phase:**
```bash
# Record everything to understand your sensor
poetry run python -m garmin_hrm_dual_monitor --output learning.csv
```

**Production use:**
```bash
# Once you know sensor works, use filtering
poetry run python -m garmin_hrm_dual_monitor --output workout.csv --skip-invalid
```

## Examples from Real Data

### Example 1: Without --skip-invalid (workout.csv)

```csv
timestamp,heart_rate,rr_avg_ms,rr_count
2026-03-11T20:19:25,91,1920.9,1      ← Invalid: RR too high
2026-03-11T20:19:26,92,,0            ← Invalid: No RR
2026-03-11T20:19:27,93,1243.2,2      ← Invalid: Avg RR too high
2026-03-11T20:19:33,90,1371.1,1      ← Invalid: RR too high
2026-03-11T20:19:34,90,,0            ← Invalid: No RR
2026-03-11T20:19:38,90,5148.4,1      ← Invalid: Extremely high RR
```

**Result:** 6 samples, all invalid due to poor contact

### Example 2: With --skip-invalid

```csv
timestamp,heart_rate,rr_avg_ms,rr_count
(empty - all samples were invalid)
```

**Result:** 0 samples saved (correctly identified bad sensor contact)

### Example 3: Mixed Quality (test.csv)

**Without --skip-invalid:**
```csv
2026-03-11T19:40:01,103,554.7,1      ✅ Valid
2026-03-11T19:40:02,104,1500.0,1     ❌ Invalid
2026-03-11T19:40:03,105,571.3,1      ✅ Valid
```

**With --skip-invalid:**
```csv
2026-03-11T19:40:01,103,554.7,1      ✅ Saved
2026-03-11T19:40:03,105,571.3,1      ✅ Saved
```

**Chart impact:**
- Without filtering: Spike to 1500ms ruins chart scale
- With filtering: Clean chart showing normal variation

## Command Reference

### Basic Usage
```bash
poetry run python -m garmin_hrm_dual_monitor --output FILE.csv
```

### Long Workout
```bash
poetry run python -m garmin_hrm_dual_monitor \
  --output workout.csv \
  --flush-interval 30
```

### Clean Data Only
```bash
poetry run python -m garmin_hrm_dual_monitor \
  --output clean.csv \
  --skip-invalid
```

### Long Workout + Clean Data
```bash
poetry run python -m garmin_hrm_dual_monitor \
  --output marathon.csv \
  --flush-interval 60 \
  --skip-invalid
```

### Debug + Testing
```bash
poetry run python -m garmin_hrm_dual_monitor \
  --debug \
  --output debug.csv \
  --flush-interval 5
```

## See Also

- [DATA_LOGGING_GUIDE.md](DATA_LOGGING_GUIDE.md) - CSV format and analysis
- [RR_WARNINGS_GUIDE.md](RR_WARNINGS_GUIDE.md) - Understanding warnings
- [README.md](README.md) - General usage
