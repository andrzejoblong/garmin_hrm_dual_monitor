#!/usr/bin/env python3
"""Quick analysis of generated training data."""

import csv
from datetime import datetime

def analyze_training_data(filename):
    with open(filename, 'r') as f:
        reader = csv.DictReader(f)
        data = list(reader)
    
    print(f"\nTraining Data Analysis: {filename}")
    print("=" * 60)
    print(f"Total samples: {len(data)}")
    
    if not data:
        return
    
    # Time range
    start_time = datetime.fromisoformat(data[0]['timestamp'])
    end_time = datetime.fromisoformat(data[-1]['timestamp'])
    duration = (end_time - start_time).total_seconds() / 60
    print(f"Duration: {duration:.1f} minutes ({duration/60:.2f} hours)")
    
    # Heart rate analysis
    hr_values = [int(row['heart_rate']) for row in data]
    print(f"\nHeart Rate:")
    print(f"  Min: {min(hr_values)} bpm")
    print(f"  Max: {max(hr_values)} bpm")
    print(f"  Avg: {sum(hr_values)/len(hr_values):.1f} bpm")
    
    # Phase analysis
    print(f"\nPhase Analysis:")
    
    # Warm-up (0-10 min)
    warmup_end = int(len(data) * 10 / 120)
    warmup_hr = hr_values[:warmup_end]
    print(f"  Warm-up (0-10 min):")
    print(f"    HR range: {min(warmup_hr)}-{max(warmup_hr)} bpm")
    print(f"    Avg: {sum(warmup_hr)/len(warmup_hr):.1f} bpm")
    
    # Endurance (10-110 min)
    endurance_start = warmup_end
    endurance_end = int(len(data) * 110 / 120)
    endurance_hr = hr_values[endurance_start:endurance_end]
    print(f"  Endurance (10-110 min):")
    print(f"    HR range: {min(endurance_hr)}-{max(endurance_hr)} bpm")
    print(f"    Avg: {sum(endurance_hr)/len(endurance_hr):.1f} bpm")
    
    # Cool-down (110-120 min)
    cooldown_hr = hr_values[endurance_end:]
    print(f"  Cool-down (110-120 min):")
    print(f"    HR range: {min(cooldown_hr)}-{max(cooldown_hr)} bpm")
    print(f"    Avg: {sum(cooldown_hr)/len(cooldown_hr):.1f} bpm")
    
    # RR interval analysis
    rr_samples = [row for row in data if row['rr_count'] and int(row['rr_count']) > 0]
    print(f"\nRR Intervals:")
    print(f"  Samples with RR: {len(rr_samples)} ({len(rr_samples)/len(data)*100:.1f}%)")
    
    if rr_samples:
        all_rr = []
        for row in rr_samples:
            intervals = [float(x) for x in row['rr_intervals_ms'].split(',')]
            all_rr.extend(intervals)
        
        print(f"  Total RR intervals: {len(all_rr)}")
        print(f"  RR range: {min(all_rr):.1f}-{max(all_rr):.1f} ms")
        print(f"  RR avg: {sum(all_rr)/len(all_rr):.1f} ms")
        
        # Calculate HRV (RMSSD)
        if len(all_rr) > 1:
            diffs = [(all_rr[i+1] - all_rr[i])**2 for i in range(len(all_rr)-1)]
            rmssd = (sum(diffs) / len(diffs)) ** 0.5
            print(f"  HRV (RMSSD): {rmssd:.1f} ms")
    
    print(f"\nFile size: {len(data) * 150 / 1024:.1f} KB (approx)")
    print("\n" + "=" * 60)

if __name__ == "__main__":
    analyze_training_data("test_dashboard.csv")
