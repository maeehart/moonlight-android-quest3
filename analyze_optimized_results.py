#!/usr/bin/env python3
"""
Analyze optimized MediaCodec timing data to validate conservative optimization effectiveness.
This script analyzes the timing data from the optimized release build to determine
if the conservative optimizations achieved the expected 45% improvement.
"""

import re
import statistics
from collections import defaultdict

def parse_timing_log(filename):
    """Parse timing log and extract timing data by operation type."""
    timings = defaultdict(list)
    
    with open(filename, 'r') as f:
        for line in f:
            # Parse log format: [CODEC] API_TIMING: operation took X μs
            match = re.search(r'\[(\w+)\] API_TIMING: (\w+) took (\d+) μs', line)
            if match:
                codec, operation, time_us = match.groups()
                timings[f"{codec}_{operation}"].append(int(time_us))
    
    return timings

def calculate_stats(times):
    """Calculate comprehensive statistics for timing data."""
    if not times:
        return {}
    
    return {
        'count': len(times),
        'mean': statistics.mean(times),
        'median': statistics.median(times),
        'min': min(times),
        'max': max(times),
        'p90': sorted(times)[int(len(times) * 0.9)],
        'p95': sorted(times)[int(len(times) * 0.95)],
        'p99': sorted(times)[int(len(times) * 0.99)]
    }

def analyze_dequeue_output_performance(timings):
    """Focus on dequeueOutputBuffer performance as the critical path."""
    critical_operations = ['AV1_dequeueOutputBuffer', 'HEVC_dequeueOutputBuffer', 'H264_dequeueOutputBuffer']
    
    print("=== CRITICAL PATH ANALYSIS: dequeueOutputBuffer Performance ===")
    
    total_dequeue_times = []
    for op in critical_operations:
        if op in timings:
            times = timings[op]
            stats = calculate_stats(times)
            
            codec = op.split('_')[0]
            print(f"\n{codec} dequeueOutputBuffer:")
            print(f"  Samples: {stats['count']}")
            print(f"  Mean: {stats['mean']:.2f} μs ({stats['mean']/1000:.2f} ms)")
            print(f"  Median: {stats['median']:.2f} μs ({stats['median']/1000:.2f} ms)")
            print(f"  P90: {stats['p90']} μs ({stats['p90']/1000:.2f} ms)")
            print(f"  P95: {stats['p95']} μs ({stats['p95']/1000:.2f} ms)")
            print(f"  P99: {stats['p99']} μs ({stats['p99']/1000:.2f} ms)")
            print(f"  Range: {stats['min']} - {stats['max']} μs")
            
            total_dequeue_times.extend(times)
    
    if total_dequeue_times:
        overall_stats = calculate_stats(total_dequeue_times)
        print(f"\nOVERALL dequeueOutputBuffer Performance:")
        print(f"  Total samples: {overall_stats['count']}")
        print(f"  Mean: {overall_stats['mean']:.2f} μs ({overall_stats['mean']/1000:.2f} ms)")
        print(f"  Median: {overall_stats['median']:.2f} μs ({overall_stats['median']/1000:.2f} ms)")
        print(f"  P90: {overall_stats['p90']} μs ({overall_stats['p90']/1000:.2f} ms)")
        print(f"  P95: {overall_stats['p95']} μs ({overall_stats['p95']/1000:.2f} ms)")
        print(f"  P99: {overall_stats['p99']} μs ({overall_stats['p99']/1000:.2f} ms)")
        
        return overall_stats['mean'] / 1000  # Return mean in milliseconds
    
    return None

def compare_to_baseline(current_mean_ms):
    """Compare current performance to the known baseline."""
    baseline_ms = 3.92  # From previous debug vs release analysis
    target_ms = 2.14    # Expected with 45% improvement
    frame_budget_ms = 8.33  # 120fps frame budget
    
    print(f"\n=== OPTIMIZATION EFFECTIVENESS ANALYSIS ===")
    print(f"Baseline performance (unoptimized): {baseline_ms:.2f} ms")
    print(f"Current performance (optimized): {current_mean_ms:.2f} ms")
    print(f"Expected target (45% improvement): {target_ms:.2f} ms")
    
    if current_mean_ms is not None:
        improvement = ((baseline_ms - current_mean_ms) / baseline_ms) * 100
        print(f"Actual improvement: {improvement:.1f}%")
        
        baseline_frame_usage = (baseline_ms / frame_budget_ms) * 100
        current_frame_usage = (current_mean_ms / frame_budget_ms) * 100
        
        print(f"\n120fps Frame Budget Analysis:")
        print(f"  Frame budget: {frame_budget_ms:.2f} ms")
        print(f"  Baseline usage: {baseline_frame_usage:.1f}%")
        print(f"  Current usage: {current_frame_usage:.1f}%")
        print(f"  Frame budget improvement: {baseline_frame_usage - current_frame_usage:.1f} percentage points")
        
        if improvement >= 40:  # Close to 45% target
            print(f"\n✅ OPTIMIZATION SUCCESS: {improvement:.1f}% improvement achieved!")
            print(f"   This makes 120fps streaming much more viable.")
        elif improvement >= 25:
            print(f"\n✅ OPTIMIZATION EFFECTIVE: {improvement:.1f}% improvement achieved.")
            print(f"   Significant performance gain for 120fps streaming.")
        elif improvement >= 10:
            print(f"\n⚠️  OPTIMIZATION MODERATE: {improvement:.1f}% improvement achieved.")
        else:
            print(f"\n❌ OPTIMIZATION MINIMAL: Only {improvement:.1f}% improvement.")

def analyze_timeout_effectiveness(timings):
    """Analyze if adaptive timeouts are working effectively."""
    print(f"\n=== ADAPTIVE TIMEOUT ANALYSIS ===")
    
    # Look for very low dequeue times (indicating successful quick dequeues)
    if 'AV1_dequeueOutputBuffer' in timings:
        av1_times = timings['AV1_dequeueOutputBuffer']
        quick_dequeues = [t for t in av1_times if t <= 2000]  # 2ms or less
        moderate_dequeues = [t for t in av1_times if 2000 < t <= 5000]  # 2-5ms
        slow_dequeues = [t for t in av1_times if t > 5000]  # >5ms
        
        total = len(av1_times)
        print(f"AV1 dequeueOutputBuffer timeout analysis:")
        print(f"  Quick dequeues (≤2ms): {len(quick_dequeues)} ({len(quick_dequeues)/total*100:.1f}%)")
        print(f"  Moderate dequeues (2-5ms): {len(moderate_dequeues)} ({len(moderate_dequeues)/total*100:.1f}%)")
        print(f"  Slow dequeues (>5ms): {len(slow_dequeues)} ({len(slow_dequeues)/total*100:.1f}%)")
        
        if len(quick_dequeues) > total * 0.6:  # >60% quick dequeues
            print(f"  ✅ Adaptive timeout working well - majority are quick dequeues")
        else:
            print(f"  ⚠️  Adaptive timeout may need tuning")

def main():
    filename = 'optimized_release_timing_data.log'
    
    print("Analyzing optimized MediaCodec timing data...")
    print(f"File: {filename}")
    
    timings = parse_timing_log(filename)
    
    if not timings:
        print("❌ No timing data found in log file!")
        return
    
    print(f"\nFound timing data for {len(timings)} operation types")
    
    # Analyze critical path performance
    current_mean_ms = analyze_dequeue_output_performance(timings)
    
    # Compare to baseline
    if current_mean_ms:
        compare_to_baseline(current_mean_ms)
    
    # Analyze timeout effectiveness
    analyze_timeout_effectiveness(timings)
    
    # Summary of all operations
    print(f"\n=== COMPLETE OPERATION SUMMARY ===")
    for op_type, times in sorted(timings.items()):
        stats = calculate_stats(times)
        codec, operation = op_type.split('_', 1)
        print(f"{codec} {operation}: {stats['count']} samples, mean {stats['mean']:.1f} μs, range {stats['min']}-{stats['max']} μs")

if __name__ == "__main__":
    main()
