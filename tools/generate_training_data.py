#!/usr/bin/env python3
"""
Generate realistic 2-hour training data with warm-up, endurance zone, and cool-down.

Training structure:
- 0-10 min: Warm-up (HR 100 -> 140)
- 10-110 min: Endurance zone (HR 140-155, zone 2-3)
- 110-120 min: Cool-down (HR 155 -> 100)

Total: 120 minutes = 7200 samples (1 sample/second)

Usage:
    python tools/generate_training_data.py
"""

import csv
from datetime import datetime, timedelta
import random
import math


def generate_hr_value(minute, base_hr=60, max_hr=180):
    """Generate realistic heart rate based on training phase."""
    
    # Warm-up phase (0-10 min): Linear increase from 100 to 140
    if minute < 10:
        progress = minute / 10.0
        hr = 100 + (40 * progress)
        hr += random.uniform(-2, 2)
        return int(hr)
    
    # Endurance zone (10-110 min): Stable 140-155 with natural variation
    elif minute < 110:
        base_endurance = 147
        time_in_zone = minute - 10
        drift = (time_in_zone / 100) * 5
        wave = math.sin(time_in_zone / 10.0) * 3
        noise = random.uniform(-2, 2)
        hr = base_endurance + drift + wave + noise
        hr = max(140, min(155, hr))
        return int(hr)
    
    # Cool-down phase (110-120 min): Linear decrease from 155 to 100
    else:
        progress = (minute - 110) / 10.0
        hr = 155 - (55 * progress)
        hr += random.uniform(-2, 2)
        return int(hr)


def generate_rr_intervals(hr):
    """Generate realistic RR intervals based on heart rate."""
    if hr == 0:
        return []
    
    expected_rr = (60000 / hr)
    
    if hr < 100:
        hrv_range = 80
    elif hr < 140:
        hrv_range = 40
    else:
        hrv_range = 20
    
    num_intervals = random.choices([1, 2], weights=[60, 40])[0]
    
    intervals = []
    for _ in range(num_intervals):
        variation = random.uniform(-hrv_range/2, hrv_range/2)
        rr = expected_rr + variation
        rr = max(300, min(2000, rr))
        intervals.append(round(rr, 1))
    
    return intervals


def generate_raw_data(hr, rr_intervals):
    """Generate simulated raw BLE data."""
    if not rr_intervals:
        return f"00 {hr:02x}"
    
    raw = f"10 {hr:02x}"
    for rr in rr_intervals:
        rr_1024 = int((rr / 1000.0) * 1024)
        low = rr_1024 & 0xFF
        high = (rr_1024 >> 8) & 0xFF
        raw += f" {low:02x} {high:02x}"
    
    return raw


def main():
    output_file = "test_dashboard.csv"
    
    print(f"Generating 2-hour training data to {output_file}...")
    print("Training structure:")
    print("  0-10 min: Warm-up (HR 100->140)")
    print("  10-110 min: Endurance zone (HR 140-155)")
    print("  110-120 min: Cool-down (HR 155->100)")
    print()
    
    start_time = datetime.now()
    rows_written = 0
    
    with open(output_file, 'w', newline='') as f:
        writer = csv.writer(f)
        
        writer.writerow([
            'timestamp',
            'heart_rate',
            'contact_detected',
            'rr_avg_ms',
            'rr_count',
            'rr_intervals_ms',
            'raw_data'
        ])
        
        current_time = start_time
        
        for minute in range(120):
            for second in range(60):
                elapsed_minutes = minute + (second / 60.0)
                hr = generate_hr_value(elapsed_minutes)
                
                if random.random() < 0.8:
                    rr_intervals = generate_rr_intervals(hr)
                else:
                    rr_intervals = []
                
                if rr_intervals:
                    rr_avg = round(sum(rr_intervals) / len(rr_intervals), 1)
                    rr_count = len(rr_intervals)
                    rr_str = ','.join(str(x) for x in rr_intervals)
                else:
                    rr_avg = ''
                    rr_count = 0
                    rr_str = ''
                
                raw_data = generate_raw_data(hr, rr_intervals)
                
                writer.writerow([
                    current_time.isoformat(),
                    hr,
                    'True',
                    rr_avg,
                    rr_count,
                    rr_str,
                    raw_data
                ])
                
                rows_written += 1
                current_time += timedelta(seconds=1)
            
            if (minute + 1) % 10 == 0:
                print(f"  Generated {minute + 1} minutes ({rows_written} samples)...")
    
    print(f"\nCompleted! Generated {rows_written} samples")
    print(f"File size: {rows_written * 150} bytes (approx)")
    print(f"\nTo test dashboard:")
    print(f"  poetry run garmin-hrm-web --csv-file {output_file}")


if __name__ == "__main__":
    main()
