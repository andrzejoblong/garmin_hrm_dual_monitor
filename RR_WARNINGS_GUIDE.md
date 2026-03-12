# RR Interval Warning System

## Overview

The Garmin HRM-Dual Monitor now includes **automatic detection** of poor sensor contact based on RR interval analysis. This helps identify when the sensor is not properly measuring your heart rate.

## Warning Types

### 1. Abnormal RR Interval Duration

**Trigger:** When measured RR interval is more than 2× the expected value

**Example:**
```
Heart Rate: 90 bpm [RR: 1371ms]
⚠️  WARNING: RR interval (1371 ms) >> expected (667 ms) - Check sensor contact!
```

**Explanation:**
- At 90 bpm, heart should beat every ~667 ms
- Measured RR of 1371 ms = sensor missed a heartbeat
- Likely cause: Poor electrical contact with skin

### 2. Missing RR Intervals

**Trigger:** When no RR intervals received for more than 2 seconds

**Example:**
```
Heart Rate: 90 bpm
Heart Rate: 90 bpm
Heart Rate: 90 bpm
⚠️  WARNING: No RR intervals for 2.5s - Check sensor contact!
```

**Explanation:**
- Sensor is still connected (sending HR)
- But not detecting individual heartbeats (no RR data)
- Strong indicator of poor sensor contact

## Why RR Intervals Matter

### Normal Operation
```
Time:     0ms    600ms   1200ms  1800ms
Heart:    ♥️ ----- ♥️ ----- ♥️ ----- ♥️
RR:         600ms   600ms   600ms
```

### Poor Contact (Missing Beats)
```
Time:     0ms    600ms   1200ms  1800ms
Heart:    ♥️  (X)   (X)    ♥️  (X)   ♥️
RR:              1800ms        1200ms
Sensor sees: Long intervals (missed beats)
```

### No Contact (No RR Data)
```
Time:     0ms    600ms   1200ms  1800ms
Heart:    ♥️  (X)   (X)    (X)   (X)   (X)
RR:              (none)
Sensor: Still shows HR estimate, but no RR intervals
```

## Common Causes & Solutions

### 1. **Dry Electrodes** 💧
- **Symptom:** Intermittent warnings, RR intervals 1000-3000 ms
- **Solution:** Wet the strap electrodes with water or electrode gel

### 2. **Body Hair** 🧔
- **Symptom:** Frequent warnings, RR intervals highly variable
- **Solution:** 
  - Moisten strap thoroughly
  - Position strap in less hairy areas
  - Consider trimming chest hair under electrode contact points

### 3. **Loose Strap** 📏
- **Symptom:** Warnings during movement, RR gaps > 2 seconds
- **Solution:** Tighten the strap (should be snug but comfortable)

### 4. **Poor Positioning** 📍
- **Symptom:** No RR intervals at all, or very long RR (> 5 seconds)
- **Solution:** Position strap just below chest muscles (not on ribs)

### 5. **Cold Skin** ❄️
- **Symptom:** Warnings at workout start, improving over time
- **Solution:** Warm up first, or wear strap for 5 minutes before starting

## Expected RR Intervals

| Heart Rate | Expected RR | Warning Threshold |
|------------|-------------|-------------------|
| 60 bpm     | 1000 ms     | > 2000 ms         |
| 80 bpm     | 750 ms      | > 1500 ms         |
| 100 bpm    | 600 ms      | > 1200 ms         |
| 120 bpm    | 500 ms      | > 1000 ms         |
| 150 bpm    | 400 ms      | > 800 ms          |
| 180 bpm    | 333 ms      | > 666 ms          |

**Formula:** Expected RR (ms) = 60,000 / Heart Rate (bpm)

## Example: Good vs Poor Contact

### ✅ Good Contact (from test.csv)
```
timestamp,heart_rate,rr_avg_ms,raw_data
2026-03-11T19:40:01.234,103,554.7,10 67 2a 02
2026-03-11T19:40:02.011,104,580.1,10 68 48 02
2026-03-11T19:40:02.789,105,571.3,10 69 4b 02
```
- RR intervals: 554-580 ms
- Expected at 103 bpm: 583 ms
- **All values normal** ✓

### ❌ Poor Contact (from stary.csv)
```
timestamp,heart_rate,rr_avg_ms,raw_data
2026-03-11T20:19:25.363,91,1920.9,10 5b af 07
2026-03-11T20:19:33.126,90,1371.1,10 5a 7c 05
2026-03-11T20:19:38.560,90,5148.4,10 5a 98 14
```
- RR intervals: 1371-5148 ms (!)
- Expected at 90 bpm: 667 ms
- **Warnings triggered** ⚠️

## Technical Details

### Detection Logic

```python
# 1. Check RR interval duration
if rr_interval_present:
    expected_rr = 60000 / heart_rate
    if measured_rr > expected_rr * 2.0:
        # WARNING: Abnormal RR interval

# 2. Check RR interval absence
else:
    time_since_last_rr = now - last_rr_time
    if time_since_last_rr > 2.0:
        # WARNING: No RR intervals
```

### Why 2× Threshold?

- Normal HRV (Heart Rate Variability): ±10-20% is typical
- 2× threshold catches genuine missed beats
- Avoids false alarms from normal variability
- Example: At 100 bpm
  - Expected: 600 ms
  - Normal range: 540-660 ms (±10%)
  - Warning threshold: > 1200 ms (missed beat)

## Using Warnings for Troubleshooting

### Workflow

1. **Start monitoring:**
   ```bash
   poetry run python -m garmin_hrm_dual_monitor --output workout.csv
   ```

2. **Watch for warnings:**
   - If you see warnings → adjust sensor immediately
   - Moisten strap, reposition, tighten

3. **Review CSV data:**
   - Check `rr_avg_ms` column
   - Look for gaps in RR data
   - Compare with expected values

4. **Optimize setup:**
   - Note what positions work best
   - Find optimal strap tightness
   - Identify if pre-moistening is needed

### Example Session

```
Connecting to HRM-Dual:475286...
✓ Connected!

Heart Rate: 95 bpm [RR: 632ms] ✓        # Good
Heart Rate: 94 bpm [RR: 1371ms]          # Bad
⚠️  WARNING: RR interval (1371 ms) >> expected (638 ms) - Check sensor contact!

# User adjusts strap, moistens electrodes

Heart Rate: 95 bpm [RR: 625ms] ✓        # Good again!
Heart Rate: 96 bpm [RR: 618ms] ✓
```

## Summary

✅ **Benefits:**
- Real-time feedback on sensor quality
- Helps optimize sensor placement
- Validates workout data quality
- Prevents recording bad data

⚠️ **Remember:**
- Warnings are indicators, not errors
- Some variability is normal
- Focus on consistent warnings
- Good contact = RR intervals near expected value

🎯 **Goal:** RR intervals within 50% of expected value for accurate HR monitoring

## See Also

- [DATA_LOGGING_GUIDE.md](DATA_LOGGING_GUIDE.md) - CSV data analysis
- [RR_INTERVALS_FEATURE.md](RR_INTERVALS_FEATURE.md) - RR interval technical details
- [DEBUG_MODE_GUIDE.md](DEBUG_MODE_GUIDE.md) - Understanding raw BLE data
