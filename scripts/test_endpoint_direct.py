"""Test the endpoint code directly without uvicorn"""

import sys
sys.path.insert(0, 'c:/Users/moeme/repos/tradingbuddy')

# Import the mapping
from backend.chart.scanners.universal_structure import HTF_PHASE_DISPLAY_MAP

print(f"HTF_PHASE_DISPLAY_MAP available: {HTF_PHASE_DISPLAY_MAP}")

# Test the logic
current_tf = '1h'
htf_phase_tf = HTF_PHASE_DISPLAY_MAP.get(current_tf)
print(f"\nFor timeframe '{current_tf}':")
print(f"  HTF phase timeframe should be: {htf_phase_tf}")
print(f"  Expected: '4h'")
print(f"  Match: {htf_phase_tf == '4h'}")

# Test all timeframes
print("\nAll mappings:")
for ltf, htf in HTF_PHASE_DISPLAY_MAP.items():
    print(f"  {ltf} -> {htf}")
