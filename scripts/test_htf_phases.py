"""Test HTF phase display in API response"""

import requests
import json

response = requests.post(
    "http://localhost:8000/api/indicators/fast-structure-pipeline",
    json={"symbol": "BTCUSDT", "current_timeframe": "1h", "source": "binance"},
    timeout=60
)

data = response.json()

print(f"\n{'='*80}")
print("HTF PHASE DISPLAY TEST")
print(f"{'='*80}\n")

print(f"Current TF: 1h")
print(f"HTF Phase TF: {data.get('htf_phase_timeframe', 'NOT FOUND')}")
print(f"HTF Phases: {len(data.get('htf_phases', [])) if data.get('htf_phases') else 'NOT FOUND'}")

if data.get('htf_phases'):
    print(f"\nHTF Phases (4h):")
    for i, phase in enumerate(data['htf_phases'], 1):
        print(f"  Phase {i}: {phase.get('phase', 'unknown').upper()}")
        print(f"    Confidence: {phase.get('confidence', 0):.0%}")
        print(f"    Active: {phase.get('is_active', False)}")
        print()
else:
    print("\n[ERROR] HTF phases not in response!")
    print(f"Available keys: {list(data.keys())}")
