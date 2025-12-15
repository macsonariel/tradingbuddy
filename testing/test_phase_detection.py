"""
Test script to verify phase detection can properly detect:
1. Mark-Up (uptrend) - HH/HL swings with bullish momentum/volume
2. Mark-Down (downtrend) - LH/LL swings with bearish momentum/volume
3. Sideways - neutral momentum/volume with sideways swings
"""

import sys
import os

# Add project root to path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from testing.indicators.phase_detection import detect_market_phases, PhaseConfig

def test_uptrend_detection():
    """Test Mark-Up detection with HH/HL swings and bullish momentum/volume"""
    print("\n" + "="*60)
    print("TEST 1: Mark-Up (Uptrend) Detection")
    print("="*60)
    
    # Create swings with HH/HL structure (uptrend pattern)
    swings = [
        {"index": 0, "type": "low", "price": 100.0, "volume": 1000, "timestamp": "2025-01-01", "structure": "LL"},
        {"index": 1, "type": "high", "price": 105.0, "volume": 1200, "timestamp": "2025-01-02", "structure": "LH"},
        {"index": 2, "type": "low", "price": 103.0, "volume": 1100, "timestamp": "2025-01-03", "structure": "HL"},  # Higher low
        {"index": 3, "type": "high", "price": 108.0, "volume": 1500, "timestamp": "2025-01-04", "structure": "HH"},  # Higher high
        {"index": 4, "type": "low", "price": 106.0, "volume": 1300, "timestamp": "2025-01-05", "structure": "HL"},  # Higher low
        {"index": 5, "type": "high", "price": 112.0, "volume": 1800, "timestamp": "2025-01-06", "structure": "HH"},  # Higher high
    ]
    
    # Create chart data with increasing prices (bullish momentum)
    chart_data = {
        "x": [f"2025-01-{i+1:02d}" for i in range(6)],
        "open": [100, 101, 103, 105, 107, 109],
        "high": [102, 105, 106, 108, 110, 112],
        "low": [99, 100, 103, 104, 106, 108],
        "close": [101, 104, 105, 107, 109, 111],
        "volume": [1000, 1200, 1300, 1500, 1600, 1800]  # Increasing volume
    }
    
    config = PhaseConfig(
        min_phase_confidence=0.3,
        min_phase_candles=2,
        verbose=True
    )
    
    phases = detect_market_phases(swings, chart_data, config)
    
    print(f"\nDetected {len(phases)} phase results:")
    for i, phase in enumerate(phases):
        print(f"  {i+1}. Index {phase['index']}: {phase['phase']} "
              f"(confidence: {phase['phaseStrength']:.2f}, "
              f"swing: {phase['swingDirection']}, "
              f"momentum: {phase['momentumDirection']}, "
              f"volume: {phase['volumeDirection']})")
    
    # Check if Mark-Up was detected
    mark_up_detected = any(p['phase'] == 'Mark-Up' for p in phases)
    print(f"\n[PASS] Mark-Up detected: {mark_up_detected}")
    
    return mark_up_detected


def test_downtrend_detection():
    """Test Mark-Down detection with LH/LL swings and bearish momentum/volume"""
    print("\n" + "="*60)
    print("TEST 2: Mark-Down (Downtrend) Detection")
    print("="*60)
    
    # Create swings with LH/LL structure (downtrend pattern)
    swings = [
        {"index": 0, "type": "high", "price": 110.0, "volume": 1000, "timestamp": "2025-01-01", "structure": "HH"},
        {"index": 1, "type": "low", "price": 105.0, "volume": 1200, "timestamp": "2025-01-02", "structure": "HL"},
        {"index": 2, "type": "high", "price": 108.0, "volume": 1300, "timestamp": "2025-01-03", "structure": "LH"},  # Lower high
        {"index": 3, "type": "low", "price": 102.0, "volume": 1500, "timestamp": "2025-01-04", "structure": "LL"},  # Lower low
        {"index": 4, "type": "high", "price": 105.0, "volume": 1600, "timestamp": "2025-01-05", "structure": "LH"},  # Lower high
        {"index": 5, "type": "low", "price": 98.0, "volume": 1800, "timestamp": "2025-01-06", "structure": "LL"},  # Lower low
    ]
    
    # Create chart data with decreasing prices (bearish momentum)
    chart_data = {
        "x": [f"2025-01-{i+1:02d}" for i in range(6)],
        "open": [110, 108, 106, 104, 102, 100],
        "high": [111, 109, 108, 105, 103, 101],
        "low": [109, 105, 104, 102, 100, 98],
        "close": [108, 106, 105, 103, 101, 99],
        "volume": [1000, 1200, 1300, 1500, 1600, 1800]  # Increasing volume (typical in downtrends)
    }
    
    config = PhaseConfig(
        min_phase_confidence=0.3,
        min_phase_candles=2,
        verbose=True
    )
    
    phases = detect_market_phases(swings, chart_data, config)
    
    print(f"\nDetected {len(phases)} phase results:")
    for i, phase in enumerate(phases):
        print(f"  {i+1}. Index {phase['index']}: {phase['phase']} "
              f"(confidence: {phase['phaseStrength']:.2f}, "
              f"swing: {phase['swingDirection']}, "
              f"momentum: {phase['momentumDirection']}, "
              f"volume: {phase['volumeDirection']})")
    
    # Check if Mark-Down was detected
    mark_down_detected = any(p['phase'] == 'Mark-Down' for p in phases)
    print(f"\n[PASS] Mark-Down detected: {mark_down_detected}")
    
    return mark_down_detected


def test_sideways_detection():
    """Test Sideways detection with neutral momentum/volume and sideways swings"""
    print("\n" + "="*60)
    print("TEST 3: Sideways Market Detection")
    print("="*60)
    
    # Create swings with sideways pattern (no clear HH/HL/LH/LL)
    swings = [
        {"index": 0, "type": "high", "price": 105.0, "volume": 1000, "timestamp": "2025-01-01", "structure": None},
        {"index": 1, "type": "low", "price": 103.0, "volume": 950, "timestamp": "2025-01-02", "structure": None},
        {"index": 2, "type": "high", "price": 106.0, "volume": 1000, "timestamp": "2025-01-03", "structure": None},
        {"index": 3, "type": "low", "price": 104.0, "volume": 980, "timestamp": "2025-01-04", "structure": None},
        {"index": 4, "type": "high", "price": 105.5, "volume": 1020, "timestamp": "2025-01-05", "structure": None},
        {"index": 5, "type": "low", "price": 103.5, "volume": 990, "timestamp": "2025-01-06", "structure": None},
    ]
    
    # Create chart data with sideways price movement (neutral momentum)
    chart_data = {
        "x": [f"2025-01-{i+1:02d}" for i in range(6)],
        "open": [104, 104.5, 105, 104.5, 105, 104.5],
        "high": [105, 105.5, 106, 105.5, 105.5, 105],
        "low": [103, 103.5, 104, 104, 104, 103.5],
        "close": [104.5, 104, 105, 104.5, 105, 104],
        "volume": [1000, 950, 1000, 980, 1020, 990]  # Relatively stable volume
    }
    
    config = PhaseConfig(
        min_phase_confidence=0.3,
        min_phase_candles=2,
        verbose=True
    )
    
    phases = detect_market_phases(swings, chart_data, config)
    
    print(f"\nDetected {len(phases)} phase results:")
    for i, phase in enumerate(phases):
        print(f"  {i+1}. Index {phase['index']}: {phase['phase']} "
              f"(confidence: {phase['phaseStrength']:.2f}, "
              f"swing: {phase['swingDirection']}, "
              f"momentum: {phase['momentumDirection']}, "
              f"volume: {phase['volumeDirection']})")
    
    # Check if Accumulation was detected (sideways markets are now classified as Accumulation)
    # Accumulation is the default for sideways/neutral markets
    accumulation_detected = any(p['phase'] == 'Accumulation' for p in phases)
    print(f"\n[PASS] Accumulation detected (sideways markets): {accumulation_detected}")
    
    return accumulation_detected


def main():
    """Run all tests"""
    print("\n" + "="*60)
    print("PHASE DETECTION VERIFICATION TESTS")
    print("="*60)
    
    results = {
        "Mark-Up": test_uptrend_detection(),
        "Mark-Down": test_downtrend_detection(),
        "Accumulation (Sideways)": test_sideways_detection()
    }
    
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    for phase_type, detected in results.items():
        status = "[PASS]" if detected else "[FAIL]"
        print(f"{phase_type}: {status}")
    
    all_passed = all(results.values())
    print("\n" + "="*60)
    if all_passed:
        print("[SUCCESS] ALL TESTS PASSED - Phase detection is working correctly!")
    else:
        print("[FAIL] SOME TESTS FAILED - Phase detection needs adjustment")
    print("="*60 + "\n")
    
    return all_passed


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)

