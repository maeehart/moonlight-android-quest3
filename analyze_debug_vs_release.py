#!/usr/bin/env python3

import re
import statistics
import csv
from collections import defaultdict

def parse_timing_data(filename):
    """Parse timing data from log file"""
    measurements = []
    with open(filename, 'r') as f:
        for line in f:
            # Match API timing lines with codec type
            match = re.search(r'\[(\w+)\] API_TIMING: (\w+(?:\([^)]*\))?)\s+took (\d+) μs', line)
            if match:
                codec = match.group(1)
                api_call = match.group(2)
                time_us = int(match.group(3))
                measurements.append({
                    'codec': codec,
                    'api_call': api_call,
                    'time_us': time_us,
                    'time_ms': time_us / 1000.0
                })
    return measurements

def analyze_by_api_call(measurements, label):
    """Analyze measurements grouped by API call"""
    by_api = defaultdict(list)
    for m in measurements:
        by_api[m['api_call']].append(m['time_us'])
    
    print(f"\n=== {label} - API Call Breakdown ===")
    total_measurements = len(measurements)
    print(f"Total measurements: {total_measurements}")
    
    # Focus on dequeueOutputBuffer as the main bottleneck
    dequeue_times = by_api.get('dequeueOutputBuffer', [])
    if dequeue_times:
        print(f"\n🎯 dequeueOutputBuffer (Primary Bottleneck):")
        print(f"  Count: {len(dequeue_times)}")
        print(f"  Average: {statistics.mean(dequeue_times)/1000:.2f}ms ({statistics.mean(dequeue_times):.0f}μs)")
        print(f"  Median: {statistics.median(dequeue_times)/1000:.2f}ms ({statistics.median(dequeue_times):.0f}μs)")
        print(f"  Min: {min(dequeue_times)/1000:.2f}ms ({min(dequeue_times)}μs)")
        print(f"  Max: {max(dequeue_times)/1000:.2f}ms ({max(dequeue_times)}μs)")
        print(f"  Std Dev: {statistics.stdev(dequeue_times)/1000:.2f}ms")
        
        # Percentiles
        sorted_times = sorted(dequeue_times)
        p95 = sorted_times[int(0.95 * len(sorted_times))]
        p99 = sorted_times[int(0.99 * len(sorted_times))]
        print(f"  95th percentile: {p95/1000:.2f}ms ({p95}μs)")
        print(f"  99th percentile: {p99/1000:.2f}ms ({p99}μs)")
        
        # Problem calls
        slow_calls = [t for t in dequeue_times if t > 3000]
        very_slow_calls = [t for t in dequeue_times if t > 5000]
        print(f"  Calls >3ms: {len(slow_calls)} ({len(slow_calls)/len(dequeue_times)*100:.1f}%)")
        print(f"  Calls >5ms: {len(very_slow_calls)} ({len(very_slow_calls)/len(dequeue_times)*100:.1f}%)")
    
    # Show other API calls summary
    print(f"\n📊 Other API Calls Summary:")
    for api_call, times in by_api.items():
        if api_call != 'dequeueOutputBuffer' and len(times) > 10:
            avg_ms = statistics.mean(times) / 1000
            max_ms = max(times) / 1000
            print(f"  {api_call}: {len(times)} calls, avg {avg_ms:.2f}ms, max {max_ms:.2f}ms")
    
    return {
        'total_count': total_measurements,
        'dequeue_stats': {
            'count': len(dequeue_times),
            'avg_us': statistics.mean(dequeue_times) if dequeue_times else 0,
            'median_us': statistics.median(dequeue_times) if dequeue_times else 0,
            'min_us': min(dequeue_times) if dequeue_times else 0,
            'max_us': max(dequeue_times) if dequeue_times else 0,
            'std_us': statistics.stdev(dequeue_times) if len(dequeue_times) > 1 else 0,
            'p95_us': p95 if dequeue_times else 0,
            'p99_us': p99 if dequeue_times else 0,
            'slow_calls': len(slow_calls) if dequeue_times else 0,
            'very_slow_calls': len(very_slow_calls) if dequeue_times else 0
        },
        'by_api': dict(by_api)
    }

def analyze_by_codec(measurements, label):
    """Analyze measurements grouped by codec"""
    by_codec = defaultdict(list)
    for m in measurements:
        if m['api_call'] == 'dequeueOutputBuffer':  # Focus on main bottleneck
            by_codec[m['codec']].append(m['time_us'])
    
    print(f"\n🔧 {label} - Codec Comparison (dequeueOutputBuffer only):")
    for codec, times in by_codec.items():
        if len(times) > 10:
            avg_ms = statistics.mean(times) / 1000
            max_ms = max(times) / 1000
            count = len(times)
            slow_pct = len([t for t in times if t > 3000]) / len(times) * 100
            print(f"  {codec}: {count} calls, avg {avg_ms:.2f}ms, max {max_ms:.2f}ms, >3ms: {slow_pct:.1f}%")
    
    return by_codec

def main():
    print("MOONLIGHT DEBUG vs RELEASE BUILD PERFORMANCE ANALYSIS")
    print("=" * 70)
    
    # Parse both datasets
    debug_measurements = parse_timing_data('debug_timing_data.log')
    release_measurements = parse_timing_data('release_timing_data.log')
    
    # Analyze each build
    debug_results = analyze_by_api_call(debug_measurements, "DEBUG BUILD")
    release_results = analyze_by_api_call(release_measurements, "RELEASE BUILD")
    
    # Codec analysis
    debug_codecs = analyze_by_codec(debug_measurements, "DEBUG BUILD")
    release_codecs = analyze_by_codec(release_measurements, "RELEASE BUILD")
    
    # Direct comparison
    print("\n" + "=" * 70)
    print("🏁 DEBUG vs RELEASE COMPARISON (dequeueOutputBuffer)")
    print("=" * 70)
    
    debug_dequeue = debug_results['dequeue_stats']
    release_dequeue = release_results['dequeue_stats']
    
    if debug_dequeue['count'] > 0 and release_dequeue['count'] > 0:
        print(f"\nMeasurement counts:")
        print(f"  Debug: {debug_dequeue['count']} calls")
        print(f"  Release: {release_dequeue['count']} calls")
        
        print(f"\nAverage Performance:")
        debug_avg = debug_dequeue['avg_us']
        release_avg = release_dequeue['avg_us']
        improvement = (debug_avg - release_avg) / debug_avg * 100
        print(f"  Debug: {debug_avg/1000:.2f}ms ({debug_avg:.0f}μs)")
        print(f"  Release: {release_avg/1000:.2f}ms ({release_avg:.0f}μs)")
        print(f"  Improvement: {improvement:+.1f}% ({'better' if improvement > 0 else 'worse'})")
        
        print(f"\nWorst-case Performance:")
        debug_max = debug_dequeue['max_us']
        release_max = release_dequeue['max_us']
        max_improvement = (debug_max - release_max) / debug_max * 100
        print(f"  Debug max spike: {debug_max/1000:.2f}ms ({debug_max}μs)")
        print(f"  Release max spike: {release_max/1000:.2f}ms ({release_max}μs)")
        print(f"  Spike reduction: {max_improvement:+.1f}%")
        
        print(f"\n95th Percentile:")
        debug_p95 = debug_dequeue['p95_us']
        release_p95 = release_dequeue['p95_us']
        p95_improvement = (debug_p95 - release_p95) / debug_p95 * 100
        print(f"  Debug P95: {debug_p95/1000:.2f}ms ({debug_p95}μs)")
        print(f"  Release P95: {release_p95/1000:.2f}ms ({release_p95}μs)")
        print(f"  P95 improvement: {p95_improvement:+.1f}%")
        
        print(f"\nProblem Calls (>3ms):")
        debug_slow_pct = debug_dequeue['slow_calls'] / debug_dequeue['count'] * 100
        release_slow_pct = release_dequeue['slow_calls'] / release_dequeue['count'] * 100
        print(f"  Debug: {debug_dequeue['slow_calls']} calls ({debug_slow_pct:.1f}%)")
        print(f"  Release: {release_dequeue['slow_calls']} calls ({release_slow_pct:.1f}%)")
        print(f"  Reduction: {debug_slow_pct - release_slow_pct:+.1f} percentage points")
    
    # 120fps feasibility
    print("\n" + "=" * 70)
    print("🎯 120FPS STREAMING FEASIBILITY")
    print("=" * 70)
    
    frame_budget_us = 8333  # μs for 120fps (1000ms/120 = 8.33ms)
    
    for build_type, results in [("Debug", debug_results), ("Release", release_results)]:
        if results['dequeue_stats']['count'] > 0:
            avg_decode = results['dequeue_stats']['avg_us']
            decode_percentage = (avg_decode / frame_budget_us) * 100
            
            print(f"\n{build_type} Build:")
            print(f"  Average decode: {avg_decode/1000:.2f}ms ({decode_percentage:.1f}% of 8.33ms budget)")
            
            if decode_percentage < 20:
                status = "✅ Excellent"
                assessment = "plenty of headroom for other pipeline stages"
            elif decode_percentage < 30:
                status = "🔶 Good"
                assessment = "reasonable headroom"
            elif decode_percentage < 45:
                status = "⚠️  Marginal" 
                assessment = "limited headroom"
            else:
                status = "❌ Problematic"
                assessment = "insufficient headroom"
                
            print(f"  Status: {status} - {assessment}")
    
    # Save detailed CSV
    print(f"\nSaving detailed comparison to debug_vs_release_comparison.csv...")
    with open('debug_vs_release_comparison.csv', 'w', newline='') as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(['Build', 'Total_Measurements', 'Dequeue_Count', 'Avg_μs', 'Avg_ms', 
                        'Median_μs', 'Min_μs', 'Max_μs', 'StdDev_μs', 'P95_μs', 'P99_μs', 
                        'Calls_>3ms', 'Calls_>5ms', 'Slow_Percentage'])
        
        for build_name, results in [('Debug', debug_results), ('Release', release_results)]:
            if results['dequeue_stats']['count'] > 0:
                ds = results['dequeue_stats']
                slow_pct = ds['slow_calls'] / ds['count'] * 100 if ds['count'] > 0 else 0
                writer.writerow([
                    build_name, results['total_count'], ds['count'], 
                    f"{ds['avg_us']:.0f}", f"{ds['avg_us']/1000:.2f}",
                    ds['median_us'], ds['min_us'], ds['max_us'], f"{ds['std_us']:.0f}",
                    ds['p95_us'], ds['p99_us'], ds['slow_calls'], ds['very_slow_calls'], f"{slow_pct:.1f}"
                ])
    
    # Final recommendation
    print("\n" + "=" * 70)
    print("🏆 FINAL RECOMMENDATION")
    print("=" * 70)
    
    if debug_dequeue['count'] > 0 and release_dequeue['count'] > 0:
        improvement = (debug_dequeue['avg_us'] - release_dequeue['avg_us']) / debug_dequeue['avg_us'] * 100
        
        if improvement > 15:
            print("✅ RELEASE BUILD SIGNIFICANTLY BETTER")
            print(f"   Release build provides {improvement:.1f}% better decode performance")
            print("   Recommendation: Use release builds for optimal 120fps performance")
        elif improvement > 5:
            print("🔶 RELEASE BUILD MODERATELY BETTER")
            print(f"   Release build provides {improvement:.1f}% improvement")
            print("   Recommendation: Release build preferred, but debug acceptable for testing")
        elif improvement > -5:
            print("⚖️  BUILDS PERFORM SIMILARLY")
            print("   Performance difference <5% - both builds viable")
        else:
            print("❌ DEBUG BUILD UNEXPECTEDLY BETTER")
            print(f"   Debug build {-improvement:.1f}% better (unusual - investigate)")
        
        # Overall 120fps assessment
        release_feasibility = (release_dequeue['avg_us'] / frame_budget_us) * 100
        print(f"\n🎯 120fps Streaming Assessment:")
        print(f"   Release build uses {release_feasibility:.1f}% of frame budget for decode")
        
        if release_feasibility < 25:
            print("   ✅ Excellent foundation for 120fps streaming")
        elif release_feasibility < 35:
            print("   🔶 Good foundation for 120fps streaming") 
        else:
            print("   ⚠️  Decode times may challenge 120fps consistency")

if __name__ == '__main__':
    main()
