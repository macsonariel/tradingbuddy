"""
Comprehensive tests for phase detection improvements:
1. Phase flip instability prevention
2. Accumulation vs Distribution differentiation
3. Sideways detection quality
4. BOS/CHOCH awareness
5. Momentum & volume decay handling
6. Confidence score improvements
7. Phase boundary alignment
"""

import sys
import os

# Add project root to path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from testing.indicators.phase_detection import (
    detect_market_phases, 
    PhaseConfig,
    _is_sideways_swing_pattern,
    _detect_higher_lows_in_range,
    _detect_lower_highs_in_range,
    _count_failed_breakdowns,
    _count_failed_breakouts,
    _detect_momentum_exhaustion,
    _detect_volume_momentum_divergence,
    _count_bos_events,
    _count_choch_events,
    _calculate_phase_duration_boost,
    _calculate_structural_consistency,
    _is_structural_turning_point
)


def test_phase_persistence():
    """Test that phase persistence prevents rapid phase flipping"""
    print("\n" + "="*60)
    print("TEST 1: Phase Persistence (Prevent Rapid Flipping)")
    print("="*60)
    
    # Create swings that would cause rapid flipping without persistence
    swings = [
        {"index": 0, "type": "low", "price": 100.0, "volume": 1000, "timestamp": "2025-01-01", "structure": "LL"},
        {"index": 1, "type": "high", "price": 105.0, "volume": 1200, "timestamp": "2025-01-02", "structure": "HH"},
        {"index": 2, "type": "low", "price": 103.0, "volume": 1100, "timestamp": "2025-01-03", "structure": "HL"},
        {"index": 3, "type": "high", "price": 108.0, "volume": 1500, "timestamp": "2025-01-04", "structure": "HH"},
        {"index": 4, "type": "low", "price": 106.0, "volume": 1300, "timestamp": "2025-01-05", "structure": "HL"},
        {"index": 5, "type": "high", "price": 112.0, "volume": 1800, "timestamp": "2025-01-06", "structure": "HH"},
    ]
    
    chart_data = {
        "x": [f"2025-01-{i+1:02d}" for i in range(6)],
        "open": [100, 101, 103, 105, 107, 109],
        "high": [102, 105, 106, 108, 110, 112],
        "low": [99, 100, 103, 104, 106, 108],
        "close": [101, 104, 105, 107, 109, 111],
        "volume": [1000, 1200, 1300, 1500, 1600, 1800]
    }
    
    config = PhaseConfig(
        min_phase_confidence=0.3,
        min_phase_candles=3,  # Require 3 swings for confirmation
        verbose=True
    )
    
    phases = detect_market_phases(swings, chart_data, config)
    
    print(f"\nDetected {len(phases)} phases:")
    phase_changes = 0
    for i, phase in enumerate(phases):
        prev_phase = phases[i-1]['phase'] if i > 0 else None
        change_marker = " [CHANGE]" if prev_phase and phase['phase'] != prev_phase else ""
        print(f"  {i+1}. {phase['phase']:12s} (conf: {phase['phaseStrength']:.2f}){change_marker}")
        if prev_phase and phase['phase'] != prev_phase:
            phase_changes += 1
    
    # With persistence, should have fewer phase changes
    print(f"\nPhase changes: {phase_changes}")
    print(f"[PASS] Phase persistence working: {phase_changes < len(phases) // 2}")
    
    return phase_changes < len(phases) // 2


def test_accumulation_vs_distribution():
    """Test improved Accumulation vs Distribution differentiation"""
    print("\n" + "="*60)
    print("TEST 2: Accumulation vs Distribution Differentiation")
    print("="*60)
    
    # Test Accumulation: Higher lows, failed breakdowns
    accumulation_swings = [
        {"index": 0, "type": "low", "price": 100.0, "volume": 1200, "timestamp": "2025-01-01", "structure": "LL"},
        {"index": 1, "type": "high", "price": 102.0, "volume": 1000, "timestamp": "2025-01-02", "structure": None},
        {"index": 2, "type": "low", "price": 101.0, "volume": 1300, "timestamp": "2025-01-03", "structure": None},  # Higher low
        {"index": 3, "type": "high", "price": 103.0, "volume": 1100, "timestamp": "2025-01-04", "structure": None},
        {"index": 4, "type": "low", "price": 101.5, "volume": 1250, "timestamp": "2025-01-05", "structure": None},  # Higher low
    ]
    
    # Test Distribution: Lower highs, failed breakouts
    distribution_swings = [
        {"index": 0, "type": "high", "price": 110.0, "volume": 1500, "timestamp": "2025-01-01", "structure": "HH"},
        {"index": 1, "type": "low", "price": 108.0, "volume": 1200, "timestamp": "2025-01-02", "structure": None},
        {"index": 2, "type": "high", "price": 109.5, "volume": 1600, "timestamp": "2025-01-03", "structure": None},  # Lower high
        {"index": 3, "type": "low", "price": 107.5, "volume": 1300, "timestamp": "2025-01-04", "structure": None},
        {"index": 4, "type": "high", "price": 109.0, "volume": 1550, "timestamp": "2025-01-05", "structure": None},  # Lower high
    ]
    
    chart_data_acc = {
        "x": [f"2025-01-{i+1:02d}" for i in range(5)],
        "open": [100, 101, 101.5, 102, 102.5],
        "high": [102, 102.5, 103, 103.5, 103.5],
        "low": [99.5, 100.5, 101, 101.5, 101.5],
        "close": [101, 102, 102.5, 103, 102.5],
        "volume": [1200, 1000, 1300, 1100, 1250]
    }
    
    chart_data_dist = {
        "x": [f"2025-01-{i+1:02d}" for i in range(5)],
        "open": [110, 109, 108.5, 108, 107.5],
        "high": [110.5, 109.5, 109.5, 109, 109],
        "low": [109, 108, 107.5, 107.5, 107],
        "close": [109.5, 108.5, 108, 108.5, 108],
        "volume": [1500, 1200, 1600, 1300, 1550]
    }
    
    config = PhaseConfig(min_phase_confidence=0.3, min_phase_candles=2, verbose=True)
    
    acc_phases = detect_market_phases(accumulation_swings, chart_data_acc, config)
    dist_phases = detect_market_phases(distribution_swings, chart_data_dist, config)
    
    acc_detected = any(p['phase'] == 'Accumulation' for p in acc_phases)
    dist_detected = any(p['phase'] == 'Distribution' for p in dist_phases)
    
    print(f"\nAccumulation detected: {acc_detected}")
    print(f"Distribution detected: {dist_detected}")
    print(f"[PASS] Differentiation working: {acc_detected and dist_detected}")
    
    return acc_detected and dist_detected


def test_sideways_detection():
    """Test improved sideways detection with range compression"""
    print("\n" + "="*60)
    print("TEST 3: Enhanced Sideways Detection")
    print("="*60)
    
    # Compressed range (should be sideways)
    compressed_swings = [
        {"index": 0, "type": "high", "price": 105.0, "volume": 1000, "timestamp": "2025-01-01"},
        {"index": 1, "type": "low", "price": 103.0, "volume": 950, "timestamp": "2025-01-02"},
        {"index": 2, "type": "high", "price": 105.5, "volume": 1000, "timestamp": "2025-01-03"},
        {"index": 3, "type": "low", "price": 103.5, "volume": 980, "timestamp": "2025-01-04"},
        {"index": 4, "type": "high", "price": 105.2, "volume": 1020, "timestamp": "2025-01-05"},
    ]
    
    # Expanding range (should NOT be sideways)
    expanding_swings = [
        {"index": 0, "type": "high", "price": 105.0, "volume": 1000, "timestamp": "2025-01-01"},
        {"index": 1, "type": "low", "price": 103.0, "volume": 950, "timestamp": "2025-01-02"},
        {"index": 2, "type": "high", "price": 107.0, "volume": 1000, "timestamp": "2025-01-03"},
        {"index": 3, "type": "low", "price": 102.0, "volume": 980, "timestamp": "2025-01-04"},
        {"index": 4, "type": "high", "price": 108.0, "volume": 1020, "timestamp": "2025-01-05"},
    ]
    
    compressed_result = _is_sideways_swing_pattern(compressed_swings, 0, 4, 5.0)
    expanding_result = _is_sideways_swing_pattern(expanding_swings, 0, 4, 5.0)
    
    print(f"\nCompressed range detected as sideways: {compressed_result}")
    print(f"Expanding range detected as sideways: {expanding_result}")
    print(f"[PASS] Enhanced detection: {compressed_result and not expanding_result}")
    
    return compressed_result and not expanding_result


def test_bos_choch_awareness():
    """Test BOS/CHOCH awareness in confidence scoring"""
    print("\n" + "="*60)
    print("TEST 4: BOS/CHOCH Awareness")
    print("="*60)
    
    # Swings with BOS events
    swings_with_bos = [
        {"index": 0, "type": "low", "price": 100.0, "volume": 1000, "timestamp": "2025-01-01", "structure": "LL", "bos": False},
        {"index": 1, "type": "high", "price": 105.0, "volume": 1200, "timestamp": "2025-01-02", "structure": "HH", "bos": True},
        {"index": 2, "type": "low", "price": 103.0, "volume": 1100, "timestamp": "2025-01-03", "structure": "HL", "bos": False},
        {"index": 3, "type": "high", "price": 108.0, "volume": 1500, "timestamp": "2025-01-04", "structure": "HH", "bos": True},
    ]
    
    bos_count = _count_bos_events(swings_with_bos)
    choch_count = _count_choch_events(swings_with_bos)
    
    print(f"\nBOS events counted: {bos_count}")
    print(f"CHOCH events counted: {choch_count}")
    print(f"[PASS] BOS/CHOCH counting: {bos_count == 2 and choch_count == 0}")
    
    return bos_count == 2 and choch_count == 0


def test_momentum_decay():
    """Test momentum exhaustion detection"""
    print("\n" + "="*60)
    print("TEST 5: Momentum Decay Detection")
    print("="*60)
    
    # Momentum declining (exhaustion)
    declining_momentum = [0.8, 0.7, 0.6, 0.5, 0.4]
    current_momentum = 0.35
    
    exhaustion = _detect_momentum_exhaustion(declining_momentum, current_momentum)
    
    print(f"\nMomentum exhaustion detected: {exhaustion}")
    print(f"[PASS] Exhaustion detection: {exhaustion}")
    
    return exhaustion


def test_confidence_improvements():
    """Test confidence scoring improvements"""
    print("\n" + "="*60)
    print("TEST 6: Confidence Score Improvements")
    print("="*60)
    
    # Test duration boost
    phase_history = ["Mark-Up", "Mark-Up", "Mark-Up", "Mark-Up", "Mark-Up"]
    duration_boost = _calculate_phase_duration_boost("Mark-Up", phase_history)
    
    # Test structural consistency
    consistent_swings = [
        {"structure": "HH"},
        {"structure": "HL"},
        {"structure": "HH"},
        {"structure": "HL"},
    ]
    consistency_score = _calculate_structural_consistency("Mark-Up", consistent_swings, "HH")
    
    print(f"\nDuration boost (5 consecutive): {duration_boost:.3f}")
    print(f"Structural consistency: {consistency_score:.3f}")
    print(f"[PASS] Confidence improvements: {duration_boost > 0 and consistency_score > 0}")
    
    return duration_boost > 0 and consistency_score > 0


def test_structural_turning_points():
    """Test structural turning point detection"""
    print("\n" + "="*60)
    print("TEST 7: Structural Turning Points")
    print("="*60)
    
    swing_with_bos = {"index": 0, "type": "high", "price": 105.0, "bos": True, "structure": "HH"}
    swing_with_choch = {"index": 1, "type": "low", "price": 103.0, "choch": True, "structure": "LL"}
    swing_normal = {"index": 2, "type": "high", "price": 106.0, "bos": False, "structure": "HH"}
    
    recent_swings = [swing_normal, swing_with_bos]
    
    turning_point_bos = _is_structural_turning_point(swing_with_bos, recent_swings)
    turning_point_choch = _is_structural_turning_point(swing_with_choch, recent_swings)
    turning_point_normal = _is_structural_turning_point(swing_normal, recent_swings)
    
    print(f"\nBOS detected as turning point: {turning_point_bos}")
    print(f"CHOCH detected as turning point: {turning_point_choch}")
    print(f"Normal swing detected as turning point: {turning_point_normal}")
    print(f"[PASS] Turning point detection: {turning_point_bos and turning_point_choch and not turning_point_normal}")
    
    return turning_point_bos and turning_point_choch and not turning_point_normal


def main():
    """Run all improvement tests"""
    print("\n" + "="*60)
    print("PHASE DETECTION IMPROVEMENTS VERIFICATION")
    print("="*60)
    
    results = {
        "Phase Persistence": test_phase_persistence(),
        "Accumulation vs Distribution": test_accumulation_vs_distribution(),
        "Sideways Detection": test_sideways_detection(),
        "BOS/CHOCH Awareness": test_bos_choch_awareness(),
        "Momentum Decay": test_momentum_decay(),
        "Confidence Improvements": test_confidence_improvements(),
        "Structural Turning Points": test_structural_turning_points()
    }
    
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    for test_name, passed in results.items():
        status = "[PASS]" if passed else "[FAIL]"
        print(f"{test_name:30s}: {status}")
    
    all_passed = all(results.values())
    print("\n" + "="*60)
    if all_passed:
        print("[SUCCESS] ALL IMPROVEMENTS WORKING CORRECTLY!")
    else:
        print("[PARTIAL] SOME IMPROVEMENTS NEED ADJUSTMENT")
    print("="*60 + "\n")
    
    return all_passed


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)




