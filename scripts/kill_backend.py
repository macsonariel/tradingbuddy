import subprocess
import re

# Get processes on port 8000
result = subprocess.run(['netstat', '-ano'], capture_output=True, text=True)
lines = result.stdout.split('\n')

pids = set()
for line in lines:
    if ':8000' in line and 'LISTENING' in line:
        parts = line.split()
        if len(parts) >= 5:
            pid = parts[-1]
            if pid.isdigit():
                pids.add(pid)

print(f"Found {len(pids)} processes on port 8000: {pids}")

# Kill each process
for pid in pids:
    try:
        subprocess.run(['taskkill', '/F', '/PID', pid], check=True)
        print(f"Killed PID {pid}")
    except Exception as e:
        print(f"Failed to kill PID {pid}: {e}")

print("Done!")
