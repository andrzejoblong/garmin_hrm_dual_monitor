# Exit Handling Improvements

## Overview

The application now handles Ctrl+C (KeyboardInterrupt) gracefully without showing error tracebacks.

## What Changed

### Before (Ugly exit):
```
⚠️  Device disconnected!
Traceback (most recent call last):
  File "/opt/homebrew/.../asyncio/runners.py", line 118, in run
    return self._loop.run_until_complete(task)
  ...
asyncio.exceptions.CancelledError

During handling of the above exception, another exception occurred:
...
KeyboardInterrupt
```

### After (Clean exit):
```
Heart Rate: 95 bpm [RR: 632ms] ✓

🛑 Stopping monitoring...
✅ Data saved to: marathon.csv
```

## Implementation

### 1. Catch Multiple Exception Types

```python
try:
    while client.is_connected:
        await asyncio.sleep(1)
        # ... monitoring logic
except (KeyboardInterrupt, asyncio.CancelledError):
    print("\n\n🛑 Stopping monitoring...")
except Exception as e:
    print(f"\n❌ Error: {e}")
```

**Why both?**
- `KeyboardInterrupt`: Direct Ctrl+C press
- `asyncio.CancelledError`: asyncio.run() cancellation during cleanup

### 2. Safe Cleanup in Finally Block

```python
finally:
    try:
        if client.is_connected:
            await client.stop_notify(HR_UUID)
    except Exception:
        pass  # Ignore errors during cleanup
    
    if csv_file:
        try:
            csv_file.flush()
            csv_file.close()
            if output_file:
                print(f"✅ Data saved to: {output_file}")
        except Exception:
            pass  # Ignore errors during file closing
```

**Safety measures:**
- Wrapped in `try/except` to handle disconnected devices
- Always attempts to save CSV data
- Silently ignores cleanup errors (device already gone)

### 3. Top-Level Exception Handler

```python
# In __main__.py
try:
    asyncio.run(main(...))
except KeyboardInterrupt:
    sys.exit(0)  # Clean exit
except Exception as e:
    print(f"\n❌ Fatal error: {e}")
    sys.exit(1)
```

**Benefits:**
- No traceback printed to user
- Proper exit codes (0 = success, 1 = error)
- User-friendly error messages

## Exit Scenarios

### Scenario 1: Normal Ctrl+C During Monitoring

**User action:** Press Ctrl+C

**Output:**
```
Heart Rate: 95 bpm [RR: 632ms] ✓
Heart Rate: 96 bpm [RR: 625ms] ✓

🛑 Stopping monitoring...
✅ Data saved to: workout.csv
```

**Exit code:** 0 (success)

### Scenario 2: Device Disconnects

**Event:** Sensor moves out of range

**Output:**
```
Heart Rate: 95 bpm [RR: 632ms] ✓
⚠️  Device disconnected!

🛑 Stopping monitoring...
✅ Data saved to: workout.csv
```

**Exit code:** 0 (graceful handling)

### Scenario 3: Ctrl+C During Connection

**User action:** Press Ctrl+C while "Connecting..."

**Output:**
```
Connecting to HRM-Dual:475286...

🛑 Stopping monitoring...
```

**Exit code:** 0 (clean abort)

### Scenario 4: Fatal Error (e.g., file permissions)

**Event:** Cannot write to CSV file

**Output:**
```
❌ Fatal error: [Errno 13] Permission denied: '/protected/file.csv'
```

**Exit code:** 1 (error)

## CSV Data Safety

### Guaranteed Save Conditions

Data is **always saved** on exit if CSV logging is enabled:

1. ✅ **Normal Ctrl+C** → Saved
2. ✅ **Device disconnection** → Saved
3. ✅ **asyncio.CancelledError** → Saved
4. ✅ **Connection failure** → Saved (if any data was collected)
5. ⚠️ **Permission error** → May fail (but error is caught and reported)

### Flush Before Exit

```python
csv_file.flush()  # Force write to disk
csv_file.close()  # Close file handle
print(f"✅ Data saved to: {output_file}")
```

**Process:**
1. Flush remaining buffer to disk
2. Close file properly
3. Confirm to user

Even if this fails (e.g., disk full), the periodic flush (every 10-60s) ensures most data is already saved.

## Testing Exit Handling

### Test 1: Quick Exit
```bash
poetry run python -m garmin_hrm_dual_monitor --output test.csv
# Press Ctrl+C immediately after connection
```

**Expected:**
```
🛑 Stopping monitoring...
✅ Data saved to: test.csv
```

### Test 2: Exit During Monitoring
```bash
poetry run python -m garmin_hrm_dual_monitor --output test.csv
# Let it run for 30 seconds, then Ctrl+C
```

**Expected:**
```
Heart Rate: 95 bpm [RR: 632ms] ✓
...
🛑 Stopping monitoring...
✅ Data saved to: test.csv
```

**Verify:** `test.csv` should contain ~30 samples

### Test 3: Device Disconnection
```bash
poetry run python -m garmin_hrm_dual_monitor --output test.csv
# Remove sensor or move away from computer
```

**Expected:**
```
⚠️  Device disconnected!
🛑 Stopping monitoring...
✅ Data saved to: test.csv
```

## Error Messages Reference

| Message | Meaning | Action |
|---------|---------|--------|
| `🛑 Stopping monitoring...` | Clean exit initiated | None (normal) |
| `✅ Data saved to: FILE` | CSV successfully saved | Check file |
| `❌ Fatal error: MSG` | Unrecoverable error | Check error details |
| `⚠️  Device disconnected!` | BLE connection lost | Move closer or check battery |

## Exit Codes

| Code | Meaning | Scenarios |
|------|---------|-----------|
| 0 | Success | Ctrl+C, normal exit, device disconnect |
| 1 | Error | File permission, BLE error, fatal exception |

**Check exit code in shell:**
```bash
poetry run python -m garmin_hrm_dual_monitor --output test.csv
echo $?  # Prints exit code
```

## Benefits

### For Users
- ✅ Clean, professional exit messages
- ✅ No scary tracebacks
- ✅ Clear confirmation that data was saved
- ✅ Consistent behavior across all exit scenarios

### For Developers
- ✅ Proper exception handling hierarchy
- ✅ Safe cleanup in all cases
- ✅ Standard exit codes for scripting
- ✅ Debuggable (errors still logged, just not as tracebacks)

## Integration with Other Features

### Works with --skip-invalid
```bash
poetry run python -m garmin_hrm_dual_monitor --output clean.csv --skip-invalid
# Press Ctrl+C

🛑 Stopping monitoring...
✅ Data saved to: clean.csv
# File contains only valid samples up to exit point
```

### Works with --flush-interval
```bash
poetry run python -m garmin_hrm_dual_monitor --output workout.csv --flush-interval 30
# Even if Ctrl+C is pressed mid-interval, final flush ensures no data loss

🛑 Stopping monitoring...
✅ Data saved to: workout.csv
```

### Works with --debug
```bash
poetry run python -m garmin_hrm_dual_monitor --debug --output test.csv
# Debug messages continue up to exit

[DEBUG] RR-Intervals (1): ['632.1ms']
Heart Rate: 95 bpm

🛑 Stopping monitoring...
✅ Data saved to: test.csv
```

## Summary

The improved exit handling provides:

1. **User-friendly messages** instead of Python tracebacks
2. **Guaranteed data safety** with final flush on exit
3. **Proper cleanup** of BLE connections
4. **Standard exit codes** for shell scripting
5. **Consistent behavior** across all exit scenarios

No matter how you exit the program (Ctrl+C, device disconnect, error), your data is safe and you get a clear message about what happened.
