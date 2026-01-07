import requests
from datetime import datetime

def ts_to_date(ts):
    if ts:
        return datetime.fromtimestamp(ts / 1000).strftime('%Y-%m-%d %H:%M')
    return 'N/A'

# Test /api/core/analyze endpoint
print("=== /api/core/analyze ENDPOINT ===")
r1 = requests.get('http://localhost:8000/api/core/analyze?symbol=BTCUSDT&timeframe=4h&periods=300')
data1 = r1.json()['data']

ext_high = data1.get('external_high')
ext_low = data1.get('external_low')

if ext_high:
    print(f"External High: ${ext_high['price']:,.2f} @ {ts_to_date(ext_high['timestamp'])}")
if ext_low:
    print(f"External Low: ${ext_low['price']:,.2f} @ {ts_to_date(ext_low['timestamp'])}")

# Test /api/core/analysis endpoint (the one console-print uses)
print("\n=== /api/core/analysis ENDPOINT ===")
r2 = requests.get('http://localhost:8000/api/core/analysis?symbol=BTCUSDT&timeframe=4h&periods=300')
data2 = r2.json()

s1 = data2.get('section_1_context', {})
print(f"External Range: {s1.get('external_range', 'N/A')}")
print(f"HTF Direction: {s1.get('htf_direction', 'N/A')}")
print(f"HTF Leg: {s1.get('htf_leg', 'N/A')}")
