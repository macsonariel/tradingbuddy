import requests
import json
import sys

def test_api():
    url = "http://localhost:8000/api/universal-market-analysis"
    payload = {
        "symbol": "BTCUSDT",
        "current_timeframe": "1h",
        "periods": 100,
        "source": "binance"
    }
    headers = {"Content-Type": "application/json"}
    
    print(f"Testing {url}...")
    try:
        response = requests.post(url, json=payload, headers=headers)
        
        if response.status_code == 200:
            print("Status: 200 OK")
            data = response.json()
            # print(json.dumps(data, indent=2))
            
            # Verify key fields
            print(f"Details present: {'ai_summary' in data}")
            print(f"Events present: {'events' in data.get('analysis', {})}")
            print(f"Phases present: {'phases' in data.get('analysis', {})}")
            
            phases = data.get('analysis', {}).get('phases', {})
            events = data.get('analysis', {}).get('events', {})
            
            print(f"Current Phase: {phases.get('current')}")
            print(f"Event Count: {len(events.get('recent_events', {}).get('structure_breaks', []))}")
            
        else:
            print(f"Failed with status {response.status_code}")
            print(response.text)
            sys.exit(1)
            
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    test_api()
