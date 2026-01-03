"""Force reload the backend module and verify HTF_PHASE_DISPLAY_MAP exists"""

import subprocess
import sys
import time

# Kill ALL python processes (except this one)
print("Killing all Python processes on port 8000...")
result = subprocess.run(['netstat', '-ano'], capture_output=True, text=True)
lines = result.stdout.split('\n')

pids = set()
for line in lines:
    if ':8000' in line:
        parts = line.split()
        if len(parts) >= 5:
            pid = parts[-1]
            if pid.isdigit() and pid != str(subprocess.os.getpid()):
                pids.add(pid)

for pid in pids:
    subprocess.run(['taskkill', '/F', '/PID', pid], capture_output=True)
    print(f"  Killed PID {pid}")

time.sleep(3)

# Clear __pycache__
print("\nClearing Python cache...")
import os
import shutil
for root, dirs, files in os.walk('backend'):
    for d in dirs:
        if d == '__pycache__':
            path = os.path.join(root, d)
            shutil.rmtree(path, ignore_errors=True)
            print(f"  Removed {path}")

# Verify module can be imported fresh
print("\nVerifying HTF_PHASE_DISPLAY_MAP...")
sys.path.insert(0, os.getcwd())

# Force reimport
if 'backend.chart.scanners.universal_structure' in sys.modules:
    del sys.modules['backend.chart.scanners.universal_structure']
if 'backend.chart.scanners.universal_structure.swing_resolver' in sys.modules:
    del sys.modules['backend.chart.scanners.universal_structure.swing_resolver']

from backend.chart.scanners.universal_structure import HTF_PHASE_DISPLAY_MAP
print(f"[OK] HTF_PHASE_DISPLAY_MAP loaded: {HTF_PHASE_DISPLAY_MAP}")

# Start server
print("\nStarting server...")
subprocess.Popen(
    [sys.executable, '-m', 'uvicorn', 'backend.main:app',
     '--host', '127.0.0.1', '--port', '8000', '--reload'],
    cwd=os.getcwd(),
    creationflags=subprocess.CREATE_NEW_CONSOLE if sys.platform == 'win32' else 0
)

print("[OK] Server started with --reload flag")
print("  Wait 10 seconds for server to start, then test...")
time.sleep(10)

# Test
print("\nTesting API endpoint...")
import requests
try:
    response = requests.post(
        "http://localhost:8000/api/indicators/fast-structure-pipeline",
        json={"symbol": "BTCUSDT", "current_timeframe": "1h", "source": "binance"},
        timeout=30
    )
    data = response.json()

    if 'htf_phase_timeframe' in data:
        print(f"[SUCCESS] htf_phase_timeframe: {data['htf_phase_timeframe']}")
        print(f"[SUCCESS] htf_phases: {len(data.get('htf_phases', []))} phases")
    else:
        print("[FAILED] HTF fields not in response")
        print(f"  Keys: {list(data.keys())}")
except Exception as e:
    print(f"[ERROR] {e}")
