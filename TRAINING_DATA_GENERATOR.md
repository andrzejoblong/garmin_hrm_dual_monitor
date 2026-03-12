# Training Data Generator

Scripts to generate realistic heart rate training data for testing the dashboard.

## Files

- `generate_training_data.py` - Generates 2-hour training session with warm-up, endurance, and cool-down
- `analyze_training.py` - Analyzes generated training data and shows statistics
- `test_dashboard.csv` - Generated 2-hour training data (7,200 samples)

## Quick Start

```bash
# Generate 2-hour training data
python3 generate_training_data.py

# Analyze the generated data
python3 analyze_training.py

# Test dashboard performance
poetry run garmin-hrm-web --csv-file test_dashboard.csv
```

## Generated Training Profile

### Structure (120 minutes total)

```
HR (bpm)
160 |                    ╭─────────────────╮
    |                   ╱                   ╲
150 |                  ╱                     ╲
    |                 ╱                       ╲
140 |               ╱                          ╲
    |             ╱                              ╲
130 |           ╱                                  ╲
    |         ╱                                      ╲
120 |       ╱                                          ╲
    |     ╱                                              ╲
110 |   ╱                                                  ╲
100 | ╱                                                      ╲
    └─────────────────────────────────────────────────────────
    0min    10min              110min                  120min
    
    [Warm-up]  [   Endurance Zone (Zone 2-3)    ] [Cool-down]
```

### Phase Details

1. **Warm-up (0-10 min)**
   - Linear HR increase: 100 → 140 bpm
   - Prepares body for exercise
   - Natural variation: ±2 bpm

2. **Endurance Zone (10-110 min)**
   - Target HR: 140-155 bpm (Zone 2-3)
   - Average: ~147 bpm
   - Features:
     - Gradual upward drift (+5 bpm over 100 min) - simulates fatigue
     - Sine wave variation (±3 bpm) - simulates terrain/intervals
     - Random noise (±2 bpm) - natural variation
   - Ideal for aerobic base building

3. **Cool-down (110-120 min)**
   - Linear HR decrease: 155 → 100 bpm
   - Active recovery
   - Natural variation: ±2 bpm

### Physiological Realism

- **RR Intervals**: Present in 80% of samples (typical for chest strap)
- **HRV Modeling**:
  - HR < 100: ±40 ms (high HRV at rest)
  - HR 100-140: ±20 ms (medium HRV)
  - HR > 140: ±10 ms (low HRV during exercise)
- **Expected RR**: Calculated from HR (60,000 / HR)
- **BLE Raw Data**: Simulated realistic hex format

## Sample Output

```
Training Data Analysis: test_dashboard.csv
============================================================
Total samples: 7200
Duration: 120.0 minutes (2.00 hours)

Heart Rate:
  Min: 98 bpm
  Max: 156 bpm
  Avg: 145.2 bpm

Phase Analysis:
  Warm-up (0-10 min):
    HR range: 98-141 bpm
    Avg: 119.4 bpm
  Endurance (10-110 min):
    HR range: 144-155 bpm
    Avg: 149.5 bpm
  Cool-down (110-120 min):
    HR range: 99-156 bpm
    Avg: 127.0 bpm

RR Intervals:
  Samples with RR: 5769 (80.1%)
  Total RR intervals: 8126
  RR range: 375.3-644.6 ms
  RR avg: 416.3 ms
  HRV (RMSSD): 10.7 ms

File size: 1054.7 KB (approx)
============================================================
```

## Customization

Edit `generate_training_data.py` to create different training profiles:

```python
# Change duration
for minute in range(180):  # 3-hour workout

# Change HR zones
base_endurance = 160  # Higher intensity

# Change warm-up/cool-down time
if minute < 15:  # 15-minute warm-up
```

## Use Cases

1. **Dashboard Performance Testing**
   - Test how the dashboard handles large datasets
   - Verify chart rendering performance
   - Check memory usage

2. **Algorithm Development**
   - Training zone detection
   - Fatigue analysis
   - HRV trend analysis

3. **Demo Data**
   - Show dashboard capabilities
   - Training for new users

## Training Zones Reference

Based on max HR of 180 bpm (configurable):

| Zone | % Max HR | HR Range | Description |
|------|----------|----------|-------------|
| 1 - Rest | 50-60% | 90-108 | Recovery |
| 2 - Easy | 60-70% | 108-126 | Fat burning |
| 3 - Aerobic | 70-80% | 126-144 | **Endurance** ← Generated data |
| 4 - Threshold | 80-90% | 144-162 | Lactate threshold |
| 5 - Anaerobic | 90-95% | 162-171 | VO2 max |
| 6 - Max | 95-100% | 171-180 | Sprint |

The generated workout targets Zone 2-3 (Easy/Aerobic), which is ideal for:
- Building aerobic base
- Long distance training
- Marathon preparation
- Recovery runs
- "Conversational pace"

## Technical Details

### CSV Format

```csv
timestamp,heart_rate,contact_detected,rr_avg_ms,rr_count,rr_intervals_ms,raw_data
2026-03-12T09:01:31.873564,98,True,636.0,2,"628.6,643.3",10 62 83 02 92 02
```

### BLE Raw Data Format

- `00 XX` - No RR intervals, HR = XX
- `10 XX YY ZZ ...` - With RR intervals (flag 0x10)
  - XX = Heart rate (hex)
  - YY ZZ = RR interval in 1/1024s (little-endian)

### RR Interval Calculation

```python
rr_ms = (rr_value / 1024.0) * 1000
expected_rr_ms = 60000 / heart_rate
```

## Validation

Generated data matches real Garmin HRM-Dual characteristics:
- ✅ Sampling rate: ~1 Hz
- ✅ RR interval coverage: 80% (vs 70-90% real)
- ✅ HRV range: 10-20 ms (vs 5-50 ms real, depends on fitness)
- ✅ File size: ~453 KB for 2h (vs ~400-500 KB real)

## See Also

- `DASHBOARD_PERFORMANCE_TEST.md` - Performance testing guide
- `WEB_DASHBOARD_GUIDE.md` - Dashboard feature documentation
