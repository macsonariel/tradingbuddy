"""
Test script to verify BOS/CHoCH detection in smc_concept.py

This script creates synthetic price data that should produce:
1. Initial CHoCH (change from undefined)
2. BOS (continuation)
3. CHoCH (reversal)
4. BOS (continuation after reversal)
"""

from chart.concepts.concept_algos.smc_concept import detect_smc_structures

def create_test_data():
    """
    Create synthetic price data with clear structure breaks for Pine Script logic.

    Pine Script creates structures when:
    - A structure high/low is BROKEN after 3+ bars of respecting it
    - BOS = breaking in same direction (1->1 or 2->2)
    - CHoCH = breaking in opposite direction (0->1, 0->2, 1->2, 2->1)

    Pattern:
    - Initial uptrend → CHoCH bullish (0->2)
    - Continue up breaking prev high → BOS bullish (2->2)
    - Reversal breaking structure low → CHoCH bearish (2->1)
    - Continue down breaking prev low → BOS bearish (1->1)
    """

    prices = []

    # Phase 1: Initial uptrend (bars 0-9) - should create CHoCH bullish when structure_high breaks
    base = 100
    for i in range(10):
        prices.append({
            'open': base + i * 2,
            'high': base + i * 2 + 2,
            'low': base + i * 2 - 0.5,
            'close': base + i * 2 + 1.5,
        })

    # Phase 2: Consolidation respecting the high for 4+ bars (bars 10-13)
    # This allows the structure_high to be set without breaking
    consolidation_level = 100 + 9 * 2 + 1.5
    for i in range(4):
        prices.append({
            'open': consolidation_level - 2,
            'high': consolidation_level - 1,  # Stay below structure high
            'low': consolidation_level - 3,
            'close': consolidation_level - 1.5,
        })

    # Phase 3: BREAK HIGHER - BOS bullish (bars 14-18)
    # Now break above the previous structure_high → should create BOS (2->2)
    breakout_start = consolidation_level - 1.5
    for i in range(5):
        prices.append({
            'open': breakout_start + i * 3,
            'high': breakout_start + i * 3 + 4,  # Break above structure_high
            'low': breakout_start + i * 3 - 0.5,
            'close': breakout_start + i * 3 + 3,
        })

    # Phase 4: Respect new high for 4+ bars (bars 19-22)
    new_high_level = breakout_start + 4 * 3 + 3
    for i in range(4):
        prices.append({
            'open': new_high_level - 5,
            'high': new_high_level - 2,  # Stay below new structure high
            'low': new_high_level - 7,
            'close': new_high_level - 4,
        })

    # Phase 5: BREAK LOWER - CHoCH bearish (bars 23-32)
    # Break below structure_low → CHoCH (2->1)
    reversal_start = new_high_level - 4
    for i in range(10):
        prices.append({
            'open': reversal_start - i * 5,
            'high': reversal_start - i * 5 + 1,
            'low': reversal_start - i * 5 - 6,  # Break below structure_low
            'close': reversal_start - i * 5 - 5,
        })

    # Phase 6: Respect new low for 4+ bars (bars 33-36)
    new_low_level = reversal_start - 9 * 5 - 5
    for i in range(4):
        prices.append({
            'open': new_low_level + 5,
            'high': new_low_level + 7,
            'low': new_low_level + 2,  # Stay above new structure low
            'close': new_low_level + 4,
        })

    # Phase 7: BREAK LOWER - BOS bearish (bars 37-46)
    # Break below structure_low again → BOS (1->1)
    continued_down = new_low_level + 4
    for i in range(10):
        prices.append({
            'open': continued_down - i * 4,
            'high': continued_down - i * 4 + 2,
            'low': continued_down - i * 4 - 5,  # Break below structure_low
            'close': continued_down - i * 4 - 4,
        })

    # Build chart_data
    chart_data = {
        'x': list(range(len(prices))),
        'open': [p['open'] for p in prices],
        'high': [p['high'] for p in prices],
        'low': [p['low'] for p in prices],
        'close': [p['close'] for p in prices],
        'volume': [1000] * len(prices),
    }

    return chart_data


def main():
    """Run BOS/CHoCH detection test"""

    print("=" * 60)
    print("SMC BOS/CHoCH Detection Test")
    print("=" * 60)

    # Create test data
    chart_data = create_test_data()
    print(f"\nCreated test data with {len(chart_data['close'])} candles")
    print("Pattern: Initial Up -> Consolidate -> Break Higher (BOS) -> Reverse (CHoCH) -> Break Lower (BOS)")

    # Run detection
    result = detect_smc_structures(
        chart_data=chart_data,
        structure_lookback=15,
        struct_history_nbr=20,
        use_body_break=True
    )

    structures = result.get('structures', [])
    print(f"\nDetected {len(structures)} structures:")
    print("-" * 60)

    # Analyze results
    bos_count = 0
    choch_count = 0

    for i, struct in enumerate(structures, 1):
        kind = struct['kind']
        direction = struct['direction']
        start_idx = struct['start_index']
        end_idx = struct['end_index']
        level = struct['level']
        dir_before = struct['structure_direction_before']
        dir_after = struct['structure_direction_after']

        if kind == 'BOS':
            bos_count += 1
        else:
            choch_count += 1

        print(f"{i}. {kind:5s} {direction:8s} | "
              f"Bar {start_idx:2d} -> {end_idx:2d} | "
              f"Level: {level:6.2f} | "
              f"Dir: {dir_before} -> {dir_after}")

    print("-" * 60)
    print(f"\nSummary:")
    print(f"  BOS Count:   {bos_count}")
    print(f"  CHoCH Count: {choch_count}")

    # Verify expectations
    print(f"\nExpected Pattern:")
    print(f"  1st structure: CHoCH bullish (0->2, initial uptrend)")
    print(f"  2nd structure: BOS bullish (2->2, break higher)")
    print(f"  3rd structure: CHoCH bearish (2->1, reversal)")
    print(f"  4th structure: BOS bearish (1->1, break lower)")

    if len(structures) >= 3:
        print(f"\nActual Results:")
        for i in range(min(4, len(structures))):
            print(f"  {i+1}: {structures[i]['kind']} {structures[i]['direction']}")

        # Check if logic is correct
        test_passed = True

        # At minimum, check the pattern of BOS/CHoCH
        if len(structures) >= 2:
            # Second structure should be BOS if first was CHoCH and direction continues
            if structures[0]['kind'] == 'CHoCH' and structures[0]['direction'] == 'bullish':
                if structures[1]['direction'] == 'bullish' and structures[1]['kind'] != 'BOS':
                    print(f"\nFAIL: 2nd bullish structure should be BOS, got {structures[1]['kind']}")
                    test_passed = False

        if len(structures) >= 3:
            # If we have a reversal (direction change), it should be CHoCH
            for i in range(1, len(structures)):
                if structures[i]['direction'] != structures[i-1]['direction']:
                    if structures[i]['kind'] != 'CHoCH':
                        print(f"\nFAIL: Structure {i+1} is a reversal but got {structures[i]['kind']}, should be CHoCH")
                        test_passed = False
                elif structures[i]['direction'] == structures[i-1]['direction']:
                    if structures[i]['kind'] != 'BOS':
                        print(f"\nFAIL: Structure {i+1} is a continuation but got {structures[i]['kind']}, should be BOS")
                        test_passed = False

        if test_passed:
            print(f"\nTEST PASSED: BOS/CHoCH logic is working correctly!")
        else:
            print(f"\nTEST FAILED: BOS/CHoCH logic needs fixing")
    else:
        print(f"\nNot enough structures detected ({len(structures)} < 3)")

    print("=" * 60)


if __name__ == '__main__':
    main()
