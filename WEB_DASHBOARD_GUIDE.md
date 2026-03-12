# Web Dashboard Guide

## Overview

The Garmin HRM-Dual Monitor includes a beautiful web dashboard for visualizing your heart rate data in real-time or from saved CSV files.

![Dashboard Preview](https://via.placeholder.com/1200x600/667eea/ffffff?text=Heart+Rate+Dashboard)

## Features

### 📊 **Interactive Charts**
- **Heart Rate History:** Line chart showing HR over time
- **RR Intervals Distribution:** Scatter plot of RR intervals
- Powered by Chart.js for smooth, responsive visualization

### 💓 **Real-time Stats**
- Current Heart Rate with training zone indicator
- Average HR
- Max HR
- Average RR Interval
- HRV (RMSSD) calculation
- Total samples count

### 🎯 **Training Zones**
Automatic classification into 6 zones based on % of max HR:
- 🔵 **Rest** (0-50% max HR)
- 🟢 **Easy** (50-60% max HR)  
- 🟡 **Aerobic** (60-70% max HR)
- 🟠 **Threshold** (70-80% max HR)
- 🔴 **Anaerobic** (80-90% max HR)
- ⚫ **Max** (90-100% max HR)

### ⚠️ **Data Quality Warnings**
- Automatically detects abnormal RR intervals
- Shows warning box when sensor contact issues detected
- Helps troubleshoot hardware problems

### 📱 **Responsive Design**
- Beautiful gradient UI
- Works on desktop, tablet, and mobile
- Modern, clean interface

---

## Quick Start

### View Saved Workout Data

```bash
# Record a workout
poetry run python -m garmin_hrm_dual_monitor --output workout.csv

# View in dashboard
poetry run garmin-hrm-web --csv-file workout.csv
```

Then open: **http://localhost:8080**

### Custom Port

```bash
poetry run garmin-hrm-web --csv-file workout.csv --port 3000
```

Access at: **http://localhost:3000**

---

## Usage Examples

### Example 1: Analyze Yesterday's Ride

```bash
poetry run garmin-hrm-web --csv-file cycling_2026-03-11.csv
```

**What you'll see:**
- Complete HR timeline from your ride
- Training zones breakdown (how long in each zone)
- HRV metrics
- RR interval quality assessment

### Example 2: Compare Multiple Workouts

```bash
# View workout 1
poetry run garmin-hrm-web -f workout1.csv -p 8080

# In another terminal, view workout 2
poetry run garmin-hrm-web -f workout2.csv -p 8081

# Open both:
# http://localhost:8080
# http://localhost:8081
```

### Example 3: Live Monitoring (Coming Soon)

```bash
# Terminal 1: Start monitoring
poetry run python -m garmin_hrm_dual_monitor --output live.csv

# Terminal 2: Start dashboard
poetry run garmin-hrm-web --csv-file live.csv

# In browser:
# 1. Open http://localhost:8080
# 2. Click "📡 Connect Live Stream"
# 3. See real-time updates!
```

---

## Dashboard Sections

### Header
```
💓 Garmin HRM-Dual Monitor
🟢 Live streaming active
```
- Shows connection status (File/Live)
- Live indicator pulses when streaming

### Controls
- **🔄 Reload Data** - Refresh from CSV file
- **📡 Connect Live Stream** - Connect to live monitoring
- **💾 Export Data** - Download CSV (future feature)

### Stats Cards (6 cards)

#### 1. Current Heart Rate
```
Current Heart Rate
95 bpm
🟡 Aerobic
```
- Large, prominent display
- Color-coded training zone badge
- Updates in real-time during live streaming

#### 2. Average HR
```
Average HR
88.5 bpm
```
- Mean of all recorded samples

#### 3. Max HR
```
Max HR
142 bpm
```
- Highest recorded heart rate

#### 4. Average RR Interval
```
Average RR Interval
652.3 ms
```
- Mean RR interval (useful for HRV baseline)

#### 5. HRV (RMSSD)
```
HRV (RMSSD)
45.2 ms
```
- Root Mean Square of Successive Differences
- Standard HRV metric
- Higher = better recovery

#### 6. Total Samples
```
Total Samples
1,234
```
- Number of HR readings in dataset

### Charts

#### Heart Rate History
- X-axis: Time (hh:mm:ss format)
- Y-axis: Heart Rate (bpm)
- Line chart with gradient fill
- Auto-scaling
- Smooth curves (tension: 0.4)

#### RR Intervals Distribution
- X-axis: Sample number
- Y-axis: RR interval (ms)
- Scatter plot
- Helps identify anomalies
- Normal range: 500-1000ms at rest

### Warning Box
```
⚠️ Data Quality Warning
42 samples with abnormal RR intervals detected. Check sensor contact.
```
- Only shown when issues detected
- Yellow background for visibility
- Actionable advice

---

## Technical Details

### Architecture

```
┌─────────────────────────────────────┐
│         Browser                     │
│  ┌─────────────────────────────┐   │
│  │   HTML/CSS/JavaScript       │   │
│  │   Chart.js for visualization│   │
│  └─────────────────────────────┘   │
│          ↕ HTTP/WebSocket           │
├─────────────────────────────────────┤
│      Python Web Server              │
│  ┌─────────────────────────────┐   │
│  │   aiohttp (async server)    │   │
│  │   - HTTP endpoints          │   │
│  │   - WebSocket support       │   │
│  │   - CORS enabled            │   │
│  └─────────────────────────────┘   │
│          ↕                          │
│  ┌─────────────────────────────┐   │
│  │   CSV File / Live Data      │   │
│  └─────────────────────────────┘   │
└─────────────────────────────────────┘
```

### API Endpoints

#### GET `/`
- Serves main HTML dashboard
- Includes inline CSS and JavaScript
- Single-page application

#### GET `/api/data`
- Returns CSV data as JSON array
- Format:
  ```json
  [
    {
      "timestamp": "2026-03-11T20:00:01.234",
      "heart_rate": "95",
      "contact_detected": "True",
      "rr_avg_ms": "632.1",
      "rr_count": "1",
      "rr_intervals_ms": "632.1",
      "raw_data": "10 5f 79 02"
    },
    ...
  ]
  ```

#### GET `/api/stats`
- Returns calculated statistics
- Format:
  ```json
  {
    "current_hr": 95,
    "avg_hr": 88.5,
    "max_hr": 142,
    "min_hr": 65,
    "avg_rr": 652.3,
    "hrv": 45.2,
    "total_samples": 1234,
    "invalid_samples": 42
  }
  ```

#### GET `/ws` (WebSocket)
- Live streaming endpoint
- Broadcasts HR data to connected clients
- Format:
  ```json
  {
    "heart_rate": 95,
    "rr_intervals": [632.1],
    "timestamp": "2026-03-11T20:00:01.234"
  }
  ```

### Technologies Used

**Backend:**
- `aiohttp` - Async web framework
- `aiohttp-cors` - CORS support
- Python 3.10+ async/await

**Frontend:**
- Chart.js 4.4.0 - Charting library
- Vanilla JavaScript (no framework)
- CSS Grid for layout
- CSS animations for live indicator

---

## Customization

### Change Max HR for Training Zones

Edit `web_server.py`, line ~250:

```javascript
const MAX_HR = 200; // Your actual max HR
```

Calculate your max HR:
- **Formula:** 220 - age
- **Or:** Actual measured max during hard workout

### Change Color Scheme

Edit CSS in `web_server.py`, find:

```css
background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
```

Replace with your preferred gradient.

### Add Custom Metrics

Add new stat card in HTML:

```html
<div class="stat-card">
    <div class="stat-label">Calories Burned</div>
    <div class="stat-value" id="calories">
        --<span class="stat-unit">kcal</span>
    </div>
</div>
```

Calculate in Python:

```python
# Rough estimation
calories = (avg_hr / max_hr) * duration_minutes * body_weight_kg * 0.1
stats['calories'] = calories
```

---

## Troubleshooting

### Problem: "Connection refused"

**Solution:**
```bash
# Check if server is running
lsof -i :8080

# If not, start it:
poetry run garmin-hrm-web --csv-file workout.csv
```

### Problem: "CSV file not found"

**Solution:**
```bash
# Check file exists
ls -la workout.csv

# Use absolute path
poetry run garmin-hrm-web --csv-file /full/path/to/workout.csv
```

### Problem: Charts not displaying

**Solution:**
- Open browser console (F12)
- Check for JavaScript errors
- Ensure CSV has data:
  ```bash
  wc -l workout.csv  # Should show > 1 line
  ```

### Problem: Live stream not connecting

**Solution:**
- Check WebSocket support:
  ```javascript
  // In browser console:
  new WebSocket('ws://localhost:8080/ws')
  ```
- Check firewall settings
- Try different browser (Chrome recommended)

### Problem: Slow with large files

**Solution:**
```bash
# For files > 10,000 samples, use sampling:
head -n 1001 workout.csv > workout_sample.csv  # First 1000 samples
poetry run garmin-hrm-web --csv-file workout_sample.csv
```

---

## Performance

### Browser Requirements
- Chrome 90+
- Firefox 88+
- Safari 14+
- Edge 90+

### File Size Limits
- **< 5,000 samples:** Smooth (< 1 second load)
- **5,000 - 20,000 samples:** Good (1-3 seconds load)
- **20,000 - 50,000 samples:** Acceptable (3-10 seconds load)
- **> 50,000 samples:** Consider sampling or pagination

### Memory Usage
- ~1 MB per 10,000 samples
- Charts limited to 60 points in live mode (auto-trim)

---

## Future Features

### Coming Soon:
- 🔴 **Live streaming from monitoring** (WebSocket implementation)
- 💾 **Export filtered data** to new CSV
- 📊 **Multiple workout comparison** view
- 🎯 **Training zones time-in-zone** pie chart
- 📈 **HR recovery analysis** after workout
- 🏃 **Pace/HR correlation** (if pace data available)
- 🌙 **Dark mode** toggle
- 📱 **Mobile app** (React Native wrapper)

### Under Consideration:
- 🤖 **AI workout suggestions** based on HR patterns
- 🔔 **Alerts** when HR exceeds zones
- 📧 **Email reports** after workouts
- ☁️ **Cloud sync** for data backup
- 👥 **Multi-user** support for coaches

---

## Examples

### Example CSV Data

```csv
timestamp,heart_rate,contact_detected,rr_avg_ms,rr_count,rr_intervals_ms,raw_data
2026-03-11T20:00:01.234,95,True,632.1,1,632.1,10 5f 79 02
2026-03-11T20:00:02.456,96,True,625.0,1,625.0,10 60 71 02
2026-03-11T20:00:03.789,94,True,638.3,1,638.3,10 5e 7e 02
```

### Example Stats Response

```json
{
  "current_hr": 94,
  "avg_hr": 95.0,
  "max_hr": 96,
  "min_hr": 94,
  "avg_rr": 631.8,
  "hrv": 6.7,
  "total_samples": 3,
  "invalid_samples": 0
}
```

---

## Screenshots

*(Actual screenshots would go here)*

### Dashboard Overview
- Shows all 6 stat cards
- HR chart with gradient
- Clean, modern design

### Live Streaming
- Pulsing green indicator
- Real-time chart updates
- "Connected" status

### Data Quality Warning
- Yellow warning box
- Clear actionable message
- Links to troubleshooting

---

## Development

### Running in Development Mode

```bash
# With auto-reload (install watchdog)
poetry add watchdog
python -m aiohttp.web -H localhost -P 8080 garmin_hrm_dual_monitor.web_server:app
```

### Testing API Endpoints

```bash
# Get data
curl http://localhost:8080/api/data | jq

# Get stats
curl http://localhost:8080/api/stats | jq

# Test WebSocket (using websocat)
brew install websocat
websocat ws://localhost:8080/ws
```

### Code Structure

```
src/garmin_hrm_dual_monitor/
├── web_server.py       # Main web server implementation
│   ├── HRWebServer     # Server class
│   │   ├── index()           # HTML page
│   │   ├── get_csv_data()    # CSV endpoint
│   │   ├── get_stats()       # Stats calculation
│   │   ├── websocket_handler()  # WebSocket
│   │   └── broadcast_hr_data()  # Live broadcast
│   └── main()          # Entry point
└── __web__.py          # CLI wrapper
```

---

## See Also

- [README.md](../README.md) - General usage
- [DATA_LOGGING_GUIDE.md](DATA_LOGGING_GUIDE.md) - CSV format details
- [ADVANCED_LOGGING.md](ADVANCED_LOGGING.md) - Advanced features
- [RR_WARNINGS_GUIDE.md](RR_WARNINGS_GUIDE.md) - Data quality warnings

---

## Support

For issues or questions:
1. Check this guide
2. Open GitHub issue
3. Check console for errors (F12 in browser)

Enjoy your beautiful heart rate dashboard! 💓📊
