import requests
import json

response = requests.post(
    "http://localhost:8000/api/indicators/fast-structure-pipeline",
    json={"symbol": "BTCUSDT", "current_timeframe": "1h", "source": "binance"},
    timeout=30
)

data = response.json()

# Write full response to file
with open("api_response.json", "w") as f:
    json.dump(data, f, indent=2)

# Check for HTF fields
print("Response status:", response.status_code)
print("Has 'htf_phase_timeframe' key:", "htf_phase_timeframe" in data)
print("Has 'htf_phases' key:", "htf_phases" in data)

if "htf_phase_timeframe" in data:
    print(f"\nhtf_phase_timeframe value: {data['htf_phase_timeframe']}")
    print(f"htf_phases value: {data['htf_phases']}")
else:
    print("\n❌ HTF fields NOT in response!")
    print(f"Available keys: {list(data.keys())}")

print("\nFull response saved to api_response.json")
