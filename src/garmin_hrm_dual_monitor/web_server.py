"""Web dashboard for visualizing heart rate data."""

import asyncio
import csv
import json
from datetime import datetime
from pathlib import Path
from typing import Optional

from aiohttp import web
import aiohttp_cors


class HRWebServer:
    """Web server for heart rate data visualization."""

    def __init__(self, csv_file: Optional[str] = None, port: int = 8080):
        """Initialize web server.
        
        Args:
            csv_file: Path to CSV file to display (optional)
            port: Port to run server on (default: 8080)
        """
        self.csv_file = csv_file
        self.port = port
        self.app = web.Application()
        self.live_clients = set()  # WebSocket clients for live streaming
        self.latest_hr_data = None  # Latest HR reading for live mode
        
        # Setup routes
        self._setup_routes()
    
    def _setup_routes(self):
        """Setup HTTP routes."""
        # Static files (HTML, CSS, JS)
        self.app.router.add_get('/', self.index)
        self.app.router.add_get('/api/data', self.get_csv_data)
        self.app.router.add_get('/api/stats', self.get_stats)
        self.app.router.add_get('/ws', self.websocket_handler)
        
        # Enable CORS
        cors = aiohttp_cors.setup(self.app, defaults={
            "*": aiohttp_cors.ResourceOptions(
                allow_credentials=True,
                expose_headers="*",
                allow_headers="*"
            )
        })
        
        for route in list(self.app.router.routes()):
            cors.add(route)
    
    async def index(self, request):
        """Serve main HTML page."""
        html = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Garmin HRM-Dual Monitor</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
            color: #333;
        }
        
        .container {
            max-width: 1400px;
            margin: 0 auto;
        }
        
        header {
            background: white;
            border-radius: 15px;
            padding: 30px;
            margin-bottom: 20px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.2);
        }
        
        h1 {
            color: #667eea;
            font-size: 2.5em;
            margin-bottom: 10px;
        }
        
        .subtitle {
            color: #666;
            font-size: 1.1em;
        }
        
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin-bottom: 20px;
        }
        
        .stat-card {
            background: white;
            border-radius: 15px;
            padding: 25px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.2);
            transition: transform 0.3s ease;
        }
        
        .stat-card:hover {
            transform: translateY(-5px);
        }
        
        .stat-label {
            color: #666;
            font-size: 0.9em;
            text-transform: uppercase;
            letter-spacing: 1px;
            margin-bottom: 10px;
        }
        
        .stat-value {
            font-size: 3em;
            font-weight: bold;
            color: #667eea;
        }
        
        .stat-unit {
            font-size: 0.5em;
            color: #999;
            margin-left: 5px;
        }
        
        .chart-container {
            background: white;
            border-radius: 15px;
            padding: 30px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.2);
            margin-bottom: 20px;
        }
        
        .chart-title {
            font-size: 1.5em;
            color: #333;
            margin-bottom: 20px;
            font-weight: 600;
        }
        
        .status-indicator {
            display: inline-block;
            width: 12px;
            height: 12px;
            border-radius: 50%;
            margin-right: 8px;
        }
        
        .status-live {
            background: #10b981;
            animation: pulse 2s infinite;
        }
        
        .status-file {
            background: #3b82f6;
        }
        
        @keyframes pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.5; }
        }
        
        .controls {
            background: white;
            border-radius: 15px;
            padding: 20px;
            margin-bottom: 20px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.2);
        }
        
        button {
            background: #667eea;
            color: white;
            border: none;
            padding: 12px 24px;
            border-radius: 8px;
            font-size: 1em;
            cursor: pointer;
            transition: background 0.3s ease;
            margin-right: 10px;
        }
        
        button:hover {
            background: #5568d3;
        }
        
        button:disabled {
            background: #ccc;
            cursor: not-allowed;
        }
        
        .warning {
            background: #fef3c7;
            border-left: 4px solid #f59e0b;
            padding: 15px;
            border-radius: 8px;
            margin-top: 20px;
        }
        
        .warning-title {
            font-weight: bold;
            color: #92400e;
            margin-bottom: 5px;
        }
        
        .zone-indicator {
            display: inline-block;
            padding: 4px 12px;
            border-radius: 20px;
            font-size: 0.8em;
            font-weight: bold;
            margin-left: 10px;
        }
        
        .zone-rest { background: #e0e7ff; color: #3730a3; }
        .zone-easy { background: #dbeafe; color: #1e40af; }
        .zone-aerobic { background: #d1fae5; color: #065f46; }
        .zone-threshold { background: #fef3c7; color: #92400e; }
        .zone-anaerobic { background: #fed7aa; color: #9a3412; }
        .zone-max { background: #fecaca; color: #991b1b; }
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>Garmin HRM-Dual Monitor</h1>
            <p class="subtitle">
                <span class="status-indicator status-file" id="statusIndicator"></span>
                <span id="statusText">Loading data from CSV...</span>
            </p>
        </header>
        
        <div class="controls">
            <button onclick="loadData()">Reload Data</button>
            <button onclick="connectLive()" id="liveBtn">Connect Live Stream</button>
            <button onclick="exportData()" id="exportBtn" disabled>Export Data</button>
        </div>
        
        <div class="stats-grid">
            <div class="stat-card">
                <div class="stat-label">Current Heart Rate</div>
                <div class="stat-value" id="currentHR">
                    --<span class="stat-unit">bpm</span>
                </div>
                <div id="hrZone"></div>
            </div>
            
            <div class="stat-card">
                <div class="stat-label">Average HR</div>
                <div class="stat-value" id="avgHR">
                    --<span class="stat-unit">bpm</span>
                </div>
            </div>
            
            <div class="stat-card">
                <div class="stat-label">Max HR</div>
                <div class="stat-value" id="maxHR">
                    --<span class="stat-unit">bpm</span>
                </div>
            </div>
            
            <div class="stat-card">
                <div class="stat-label">Average RR Interval</div>
                <div class="stat-value" id="avgRR">
                    --<span class="stat-unit">ms</span>
                </div>
            </div>
            
            <div class="stat-card">
                <div class="stat-label">HRV (RMSSD)</div>
                <div class="stat-value" id="hrv">
                    --<span class="stat-unit">ms</span>
                </div>
            </div>
            
            <div class="stat-card">
                <div class="stat-label">Total Samples</div>
                <div class="stat-value" id="totalSamples">
                    --
                </div>
            </div>
        </div>
        
        <div class="chart-container">
            <div class="chart-title">Heart Rate History</div>
            <canvas id="hrChart"></canvas>
        </div>
        
        <div class="chart-container">
            <div class="chart-title">RR Intervals Distribution</div>
            <canvas id="rrChart"></canvas>
        </div>
        
        <div id="warningBox" style="display: none;" class="warning">
            <div class="warning-title">Data Quality Warning</div>
            <div id="warningText"></div>
        </div>
    </div>
    
    <script>
        let hrChart, rrChart;
        let ws = null;
        let isLive = false;
        
        // Training zones (adjust based on your max HR)
        const MAX_HR = 200; // TODO: Make this configurable
        const zones = {
            rest: [0, MAX_HR * 0.50],
            easy: [MAX_HR * 0.50, MAX_HR * 0.60],
            aerobic: [MAX_HR * 0.60, MAX_HR * 0.70],
            threshold: [MAX_HR * 0.70, MAX_HR * 0.80],
            anaerobic: [MAX_HR * 0.80, MAX_HR * 0.90],
            max: [MAX_HR * 0.90, MAX_HR]
        };
        
        function getZone(hr) {
            if (hr < zones.easy[0]) return { name: 'Rest', class: 'zone-rest' };
            if (hr < zones.aerobic[0]) return { name: 'Easy', class: 'zone-easy' };
            if (hr < zones.threshold[0]) return { name: 'Aerobic', class: 'zone-aerobic' };
            if (hr < zones.anaerobic[0]) return { name: 'Threshold', class: 'zone-threshold' };
            if (hr < zones.max[0]) return { name: 'Anaerobic', class: 'zone-anaerobic' };
            return { name: 'Max', class: 'zone-max' };
        }
        
        async function loadData() {
            try {
                const response = await fetch('/api/data');
                const data = await response.json();
                
                updateCharts(data);
                
                const statsResponse = await fetch('/api/stats');
                const stats = await statsResponse.json();
                
                updateStats(stats);
                
                document.getElementById('exportBtn').disabled = false;
            } catch (error) {
                console.error('Error loading data:', error);
                alert('Error loading data. Make sure the server is running and CSV file exists.');
            }
        }
        
        function updateCharts(data) {
            // HR Chart
            const hrCtx = document.getElementById('hrChart').getContext('2d');
            if (hrChart) hrChart.destroy();
            
            hrChart = new Chart(hrCtx, {
                type: 'line',
                data: {
                    labels: data.map(d => new Date(d.timestamp).toLocaleTimeString()),
                    datasets: [{
                        label: 'Heart Rate (bpm)',
                        data: data.map(d => d.heart_rate),
                        borderColor: '#667eea',
                        backgroundColor: 'rgba(102, 126, 234, 0.1)',
                        tension: 0.4,
                        fill: true
                    }]
                },
                options: {
                    responsive: true,
                    plugins: {
                        legend: {
                            display: true
                        }
                    },
                    scales: {
                        y: {
                            beginAtZero: false,
                            title: {
                                display: true,
                                text: 'Heart Rate (bpm)'
                            }
                        }
                    }
                }
            });
            
            // RR Chart
            const rrData = data.filter(d => d.rr_avg_ms).map(d => parseFloat(d.rr_avg_ms));
            if (rrData.length > 0) {
                const rrCtx = document.getElementById('rrChart').getContext('2d');
                if (rrChart) rrChart.destroy();
                
                rrChart = new Chart(rrCtx, {
                    type: 'scatter',
                    data: {
                        datasets: [{
                            label: 'RR Intervals (ms)',
                            data: rrData.map((rr, i) => ({ x: i, y: rr })),
                            backgroundColor: '#10b981',
                            borderColor: '#059669',
                        }]
                    },
                    options: {
                        responsive: true,
                        plugins: {
                            legend: {
                                display: true
                            }
                        },
                        scales: {
                            x: {
                                title: {
                                    display: true,
                                    text: 'Sample'
                                }
                            },
                            y: {
                                title: {
                                    display: true,
                                    text: 'RR Interval (ms)'
                                }
                            }
                        }
                    }
                });
            }
        }
        
        function updateStats(stats) {
            document.getElementById('currentHR').innerHTML = 
                `${stats.current_hr}<span class="stat-unit">bpm</span>`;
            document.getElementById('avgHR').innerHTML = 
                `${stats.avg_hr.toFixed(1)}<span class="stat-unit">bpm</span>`;
            document.getElementById('maxHR').innerHTML = 
                `${stats.max_hr}<span class="stat-unit">bpm</span>`;
            document.getElementById('avgRR').innerHTML = 
                `${stats.avg_rr ? stats.avg_rr.toFixed(1) : '--'}<span class="stat-unit">ms</span>`;
            document.getElementById('hrv').innerHTML = 
                `${stats.hrv ? stats.hrv.toFixed(1) : '--'}<span class="stat-unit">ms</span>`;
            document.getElementById('totalSamples').innerHTML = stats.total_samples;
            
            // Update zone
            const zone = getZone(stats.current_hr);
            document.getElementById('hrZone').innerHTML = 
                `<span class="zone-indicator ${zone.class}">${zone.name}</span>`;
            
            // Show warnings if quality issues
            if (stats.invalid_samples > 0) {
                const warningBox = document.getElementById('warningBox');
                const warningText = document.getElementById('warningText');
                warningBox.style.display = 'block';
                warningText.textContent = 
                    `${stats.invalid_samples} samples with abnormal RR intervals detected. Check sensor contact.`;
            }
        }
        
        function connectLive() {
            if (isLive) {
                // Disconnect
                if (ws) ws.close();
                isLive = false;
                document.getElementById('liveBtn').textContent = 'Connect Live Stream';
                document.getElementById('statusIndicator').className = 'status-indicator status-file';
                document.getElementById('statusText').textContent = 'Viewing CSV data';
                return;
            }
            
            // Connect to WebSocket
            ws = new WebSocket(`ws://${window.location.host}/ws`);
            
            ws.onopen = () => {
                isLive = true;
                document.getElementById('liveBtn').textContent = 'Disconnect Live';
                document.getElementById('statusIndicator').className = 'status-indicator status-live';
                document.getElementById('statusText').textContent = 'Live streaming active';
            };
            
            ws.onmessage = (event) => {
                const data = JSON.parse(event.data);
                updateLiveData(data);
            };
            
            ws.onerror = (error) => {
                console.error('WebSocket error:', error);
                alert('Failed to connect to live stream. Make sure monitoring is running.');
            };
            
            ws.onclose = () => {
                isLive = false;
                document.getElementById('liveBtn').textContent = 'Connect Live Stream';
                document.getElementById('statusIndicator').className = 'status-indicator status-file';
                document.getElementById('statusText').textContent = 'Viewing CSV data';
            };
        }
        
        function updateLiveData(data) {
            // Update current HR
            document.getElementById('currentHR').innerHTML = 
                `${data.heart_rate}<span class="stat-unit">bpm</span>`;
            
            // Update zone
            const zone = getZone(data.heart_rate);
            document.getElementById('hrZone').innerHTML = 
                `<span class="zone-indicator ${zone.class}">${zone.name}</span>`;
            
            // Add to chart
            if (hrChart) {
                const now = new Date().toLocaleTimeString();
                hrChart.data.labels.push(now);
                hrChart.data.datasets[0].data.push(data.heart_rate);
                
                // Keep only last 60 points
                if (hrChart.data.labels.length > 60) {
                    hrChart.data.labels.shift();
                    hrChart.data.datasets[0].data.shift();
                }
                
                hrChart.update();
            }
        }
        
        function exportData() {
            window.open('/api/data?format=csv', '_blank');
        }
        
        // Load data on page load
        window.onload = loadData;
    </script>
</body>
</html>
        """
        return web.Response(text=html, content_type='text/html')
    
    async def get_csv_data(self, request):
        """Get data from CSV file."""
        if not self.csv_file:
            return web.json_response({'error': 'No CSV file specified'}, status=400)
        
        csv_path = Path(self.csv_file)
        if not csv_path.exists():
            return web.json_response({'error': f'CSV file not found: {self.csv_file}'}, status=404)
        
        data = []
        with open(csv_path, 'r') as f:
            reader = csv.DictReader(f)
            for row in reader:
                data.append(row)
        
        return web.json_response(data)
    
    async def get_stats(self, request):
        """Calculate statistics from CSV data."""
        if not self.csv_file:
            return web.json_response({'error': 'No CSV file specified'}, status=400)
        
        csv_path = Path(self.csv_file)
        if not csv_path.exists():
            return web.json_response({'error': f'CSV file not found: {self.csv_file}'}, status=404)
        
        hrs = []
        rrs = []
        invalid_count = 0
        
        with open(csv_path, 'r') as f:
            reader = csv.DictReader(f)
            for row in reader:
                hr = int(row['heart_rate'])
                hrs.append(hr)
                
                if row['rr_avg_ms']:
                    rr = float(row['rr_avg_ms'])
                    rrs.append(rr)
                    
                    # Check if invalid (>2x expected)
                    expected_rr = 60000 / hr
                    if rr > expected_rr * 2.0:
                        invalid_count += 1
        
        # Calculate HRV (RMSSD) from RR intervals
        hrv = None
        if len(rrs) > 1:
            diffs = [(rrs[i+1] - rrs[i]) ** 2 for i in range(len(rrs) - 1)]
            hrv = (sum(diffs) / len(diffs)) ** 0.5
        
        stats = {
            'current_hr': hrs[-1] if hrs else 0,
            'avg_hr': sum(hrs) / len(hrs) if hrs else 0,
            'max_hr': max(hrs) if hrs else 0,
            'min_hr': min(hrs) if hrs else 0,
            'avg_rr': sum(rrs) / len(rrs) if rrs else None,
            'hrv': hrv,
            'total_samples': len(hrs),
            'invalid_samples': invalid_count
        }
        
        return web.json_response(stats)
    
    async def websocket_handler(self, request):
        """Handle WebSocket connections for live streaming."""
        ws = web.WebSocketResponse()
        await ws.prepare(request)
        
        self.live_clients.add(ws)
        print(f"Live client connected (total: {len(self.live_clients)})")
        
        try:
            async for msg in ws:
                # Keep connection alive
                pass
        finally:
            self.live_clients.discard(ws)
            print(f"Live client disconnected (remaining: {len(self.live_clients)})")
        
        return ws
    
    async def broadcast_hr_data(self, hr_data: dict):
        """Broadcast heart rate data to all connected WebSocket clients.
        
        Args:
            hr_data: Dictionary with heart rate data (hr, rr, etc.)
        """
        if not self.live_clients:
            return
        
        self.latest_hr_data = hr_data
        message = json.dumps(hr_data)
        
        # Send to all connected clients
        for ws in list(self.live_clients):
            try:
                await ws.send_str(message)
            except Exception as e:
                print(f"Error sending to client: {e}")
                self.live_clients.discard(ws)
    
    async def start(self):
        """Start the web server."""
        runner = web.AppRunner(self.app)
        await runner.setup()
        site = web.TCPSite(runner, 'localhost', self.port)
        await site.start()
        
        print(f"\nWeb dashboard running at: http://localhost:{self.port}")
        if self.csv_file:
            print(f"Displaying data from: {self.csv_file}")
        print("Live streaming ready (connect from dashboard)")
        print("\nPress Ctrl+C to stop\n")
    
    async def run(self):
        """Run the web server (blocking)."""
        await self.start()
        
        # Keep running
        try:
            await asyncio.Event().wait()
        except KeyboardInterrupt:
            print("\n\nStopping web server...")


async def main(csv_file: str = None, port: int = 8080):
    """Run web dashboard.
    
    Args:
        csv_file: Path to CSV file to display
        port: Port to run server on
    """
    server = HRWebServer(csv_file=csv_file, port=port)
    await server.run()


if __name__ == "__main__":
    import sys
    csv_file = sys.argv[1] if len(sys.argv) > 1 else None
    asyncio.run(main(csv_file=csv_file))
