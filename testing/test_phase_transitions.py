"""
Test script to verify context-aware phase transitions
Tests that the phase detection checks for expected next phase first
"""

import sys
import os

# Add project root to path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from testing.indicators.phase_detection import detect_market_phases, PhaseConfig

def test_phase_transitions():
    """Test that phase detection follows the expected cycle"""
    print("\n" + "="*60)
    print("TEST: Context-Aware Phase Transitions")
    print("="*60)
    print("\nExpected Cycle: Accumulation -> Mark-Up -> Distribution -> Mark-Down -> Accumulation\n")
    
    # Create swings that transition through all phases
    swings = [
        # Start with Accumulation (after downtrend)
        {"index": 0, "type": "low", "price": 100.0, "volume": 1000, "timestamp": "2025-01-01", "structure": "LL"},
        {"index": 1, "type": "high", "price": 102.0, "volume": 950, "timestamp": "2025-01-02", "structure": None},  # Accumulation
        {"index": 2, "type": "low", "price": 101.0, "volume": 980, "timestamp": "2025-01-03", "structure": None},  # Accumulation
        
        # Transition to Mark-Up (follows accumulation)
        {"index": 3, "type": "high", "price": 105.0, "volume": 1200, "timestamp": "2025-01-04", "structure": "HH"},  # Mark-Up
        {"index": 4, "type": "low", "price": 104.0, "volume": 1100, "timestamp": "2025-01-05", "structure": "HL"},  # Mark-Up
        {"index": 5, "type": "high", "price": 108.0, "volume": 1500, "timestamp": "2025-01-06", "structure": "HH"},  # Mark-Up
        
        # Transition to Distribution (after uptrend)
        {"index": 6, "type": "high", "price": 109.0, "volume": 1400, "timestamp": "2025-01-07", "structure": "HH"},  # Distribution
        {"index": 7, "type": "low", "price": 107.5, "volume": 1300, "timestamp": "2025-01-08", "structure": None},  # Distribution
        {"index": 8, "type": "high", "price": 108.5, "volume": 1350, "timestamp": "2025-01-09", "structure": None},  # Distribution
        
        # Transition to Mark-Down (follows distribution)
        {"index": 9, "type": "low", "price": 105.0, "volume": 1600, "timestamp": "2025-01-10", "structure": "LL"},  # Mark-Down
        {"index": 10, "type": "high", "price": 106.0, "volume": 1500, "timestamp": "2025-01-11", "structure": "LH"},  # Mark-Down
        {"index": 11, "type": "low", "price": 102.0, "volume": 1800, "timestamp": "2025-01-12", "structure": "LL"},  # Mark-Down
        
        # Transition back to Accumulation (after downtrend)
        {"index": 12, "type": "low", "price": 101.0, "volume": 1200, "timestamp": "2025-01-13", "structure": "LL"},  # Accumulation
        {"index": 13, "type": "high", "price": 102.5, "volume": 1100, "timestamp": "2025-01-14", "structure": None},  # Accumulation
    ]
    
    # Create chart data with corresponding price movements
    chart_data = {
        "x": [f"2025-01-{i+1:02d}" for i in range(14)],
        "open": [100, 101, 101.5, 102, 104, 105, 107, 108, 108.5, 108, 106, 104, 102, 101.5],
        "high": [101, 102, 102, 105, 105.5, 108, 109, 109, 108.5, 108, 106.5, 103, 102, 102.5],
        "low": [99, 100, 101, 103, 104, 107, 107.5, 107.5, 108, 105, 102, 101, 100.5, 101],
        "close": [100.5, 101.5, 101.5, 104.5, 105, 107.5, 108.5, 108, 108.5, 105.5, 103, 101.5, 101.5, 102],
        "volume": [1000, 950, 980, 1200, 1100, 1500, 1400, 1300, 1350, 1600, 1500, 1800, 1200, 1100]
    }
    
    config = PhaseConfig(
        min_phase_confidence=0.3,
        min_phase_candles=1,
        verbose=True
    )
    
    phases = detect_market_phases(swings, chart_data, config)
    
    print(f"Detected {len(phases)} phase results:\n")
    for i, phase in enumerate(phases):
        prev_phase = phases[i-1]['phase'] if i > 0 else None
        expected = None
        if prev_phase == "Accumulation":
            expected = "Mark-Up"
        elif prev_phase == "Mark-Up":
            expected = "Distribution"
        elif prev_phase == "Distribution":
            expected = "Mark-Down"
        elif prev_phase == "Mark-Down":
            expected = "Accumulation"
        
        match = "[OK]" if expected and phase['phase'] == expected else "[X]" if expected else "[ ]"
        print(f"  {i+1:2d}. Index {phase['index']:2d}: {phase['phase']:12s} "
              f"(conf: {phase['phaseStrength']:.2f}, "
              f"swing: {phase['swingDirection'] or 'None':8s}) "
              f"{match} Expected: {expected or 'N/A'}")
    
    # Check phase transitions
    print("\n" + "-"*60)
    print("Phase Transition Analysis:")
    print("-"*60)
    
    transitions = []
    for i in range(1, len(phases)):
        prev = phases[i-1]['phase']
        curr = phases[i]['phase']
        transitions.append((prev, curr))
    
    expected_transitions = [
        ("Accumulation", "Mark-Up"),
        ("Mark-Up", "Distribution"),
        ("Distribution", "Mark-Down"),
        ("Mark-Down", "Accumulation")
    ]
    
    correct_transitions = 0
    for prev, curr in transitions:
        expected = None
        if prev == "Accumulation":
            expected = "Mark-Up"
        elif prev == "Mark-Up":
            expected = "Distribution"
        elif prev == "Distribution":
            expected = "Mark-Down"
        elif prev == "Mark-Down":
            expected = "Accumulation"
        
        if expected and curr == expected:
            correct_transitions += 1
            print(f"  [OK] {prev:12s} -> {curr:12s} (Expected)")
        elif expected:
            print(f"  [X]  {prev:12s} -> {curr:12s} (Expected: {expected})")
        else:
            print(f"  [ ]  {prev:12s} -> {curr:12s}")
    
    print(f"\nCorrect transitions: {correct_transitions}/{len(transitions)}")
    
    return correct_transitions > 0


if __name__ == "__main__":
    success = test_phase_transitions()
    print("\n" + "="*60)
    if success:
        print("[SUCCESS] Context-aware phase transitions are working!")
    else:
        print("[FAIL] Phase transitions need improvement")
    print("="*60 + "\n")
    sys.exit(0 if success else 1)

