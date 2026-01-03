"""Test phase merging and minimum duration logic"""

import requests
import json

def test_phases(timeframe="15m"):
    """Test a specific timeframe and show phase details"""

    # Test the specified timeframe
    response = requests.post(
        "http://localhost:8000/api/indicators/fast-structure-pipeline",
        json={"symbol": "BTCUSDT", "current_timeframe": timeframe, "source": "binance"},
        timeout=60
    )

    if response.status_code != 200:
        print(f"Error: HTTP {response.status_code}")
        return

    data = response.json()
    phases = data.get('phases_by_timeframe', {}).get(timeframe, [])

    print(f"\n{'='*80}")
    print(f"PHASE ANALYSIS FOR {timeframe.upper()} TIMEFRAME")
    print(f"{'='*80}")
    print(f"\nTotal phases detected: {len(phases)}\n")

    if not phases:
        print("No phases found!")
        return

    # Analyze each phase
    for i, phase in enumerate(phases):
        phase_type = phase.get('phase', 'unknown')
        start_ts = phase.get('start_timestamp', 0)
        end_ts = phase.get('end_timestamp', 0)
        is_active = phase.get('is_active', False)
        confidence = phase.get('confidence', 0)

        # Calculate duration in seconds
        if end_ts and start_ts and isinstance(end_ts, (int, float)) and isinstance(start_ts, (int, float)):
            # Normalize to seconds if needed
            start_sec = start_ts // 1000 if start_ts > 1e12 else start_ts
            end_sec = end_ts // 1000 if end_ts > 1e12 else end_ts
            duration_sec = end_sec - start_sec
            duration_hours = duration_sec / 3600

            # Calculate approximate number of 1h candles
            num_candles = int(duration_sec / 3600)
        else:
            duration_sec = "active"
            duration_hours = "active"
            num_candles = "active"

        print(f"Phase {i+1}: {phase_type.upper()}")
        print(f"  Start: {start_ts}")
        print(f"  End: {end_ts if end_ts else 'ACTIVE'}")
        print(f"  Duration: {duration_sec}s ({duration_hours}h)")
        print(f"  Approx candles: {num_candles}")
        print(f"  Confidence: {confidence:.2%}")
        print(f"  Active: {is_active}")

        # Check if duration meets minimum (15 hours for 1h chart)
        if isinstance(duration_sec, (int, float)):
            min_duration = 15 * 3600  # 15 hours in seconds
            meets_min = duration_sec >= min_duration
            print(f"  Meets minimum? {meets_min} (min: {min_duration}s / 15h)")

        print()

    # Check for consecutive duplicates
    print(f"{'='*80}")
    print("CHECKING FOR CONSECUTIVE DUPLICATE PHASES")
    print(f"{'='*80}\n")

    duplicates_found = False
    for i in range(len(phases) - 1):
        current_phase = phases[i].get('phase')
        next_phase = phases[i+1].get('phase')

        if current_phase == next_phase:
            print(f"[WARN] DUPLICATE FOUND: Phase {i+1} and {i+2} are both '{current_phase}'")
            duplicates_found = True

    if not duplicates_found:
        print("[OK] No consecutive duplicate phases found")

    print()

if __name__ == "__main__":
    import sys
    tf = sys.argv[1] if len(sys.argv) > 1 else "15m"
    test_phases(tf)
