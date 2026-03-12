# 🚀 Quick Start - Web Dashboard

## Test the Dashboard in 30 Seconds!

### Step 1: Start the Dashboard

```bash
cd /Users/sqm/repo/hrm-dual-debugger
poetry run garmin-hrm-web --csv-file test.csv
```

### Step 2: Open Browser

Go to: **http://localhost:8080**

### Step 3: Enjoy! 🎉

You should see:
- 💓 Your heart rate statistics
- 📊 Beautiful charts
- 🎯 Training zones
- ⚠️ Data quality warnings (if any)

---

## What You'll See

```
┌─────────────────────────────────────────────────────┐
│  💓 Garmin HRM-Dual Monitor                         │
│  🔵 Loading data from CSV...                        │
├─────────────────────────────────────────────────────┤
│                                                     │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐         │
│  │ Current  │  │ Average  │  │   Max    │         │
│  │  95 bpm  │  │  88 bpm  │  │ 142 bpm  │         │
│  │ 🟡 Aerobic│  │          │  │          │         │
│  └──────────┘  └──────────┘  └──────────┘         │
│                                                     │
│  📊 Heart Rate History                              │
│  [Beautiful line chart showing HR over time]       │
│                                                     │
│  📊 RR Intervals Distribution                       │
│  [Scatter plot of RR intervals]                    │
│                                                     │
└─────────────────────────────────────────────────────┘
```

---

## Try Different Files

### View marathon.csv:
```bash
poetry run garmin-hrm-web --csv-file marathon.csv
```

### View test.csv:
```bash
poetry run garmin-hrm-web --csv-file test.csv
```

---

## Stop the Server

Press **Ctrl+C** in the terminal

---

## Next Steps

1. ✅ **Record new workout:**
   ```bash
   poetry run python -m garmin_hrm_dual_monitor --output new_workout.csv
   ```

2. ✅ **View it in dashboard:**
   ```bash
   poetry run garmin-hrm-web --csv-file new_workout.csv
   ```

3. 🔜 **Coming soon: Live streaming!**
   - Start monitoring
   - Open dashboard
   - Click "Connect Live Stream"
   - See real-time updates

---

## Full Documentation

- [WEB_DASHBOARD_GUIDE.md](WEB_DASHBOARD_GUIDE.md) - Complete guide
- [README.md](README.md) - Main documentation

Enjoy! 💓
