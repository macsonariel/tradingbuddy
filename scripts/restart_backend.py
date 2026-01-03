import subprocess
import time
import re

def kill_port_8000():
    """Kill all processes on port 8000"""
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

    print(f"Found {len(pids)} processes on port 8000")

    for pid in pids:
        try:
            subprocess.run(['taskkill', '/F', '/PID', pid], capture_output=True)
            print(f"Killed PID {pid}")
        except:
            pass

    time.sleep(2)

def start_server():
    """Start the backend server"""
    print("\nStarting backend server...")
    # Use the venv python
    subprocess.Popen(
        ['c:\\Users\\moeme\\repos\\tradingbuddy\\venv\\Scripts\\python.exe',
         '-m', 'uvicorn', 'backend.main:app',
         '--host', '127.0.0.1', '--port', '8000'],
        cwd='c:\\Users\\moeme\\repos\\tradingbuddy',
        creationflags=subprocess.CREATE_NEW_CONSOLE
    )
    print("Server started in new console window")
    time.sleep(5)  # Wait for server to start

if __name__ == "__main__":
    print("=== Restarting Backend Server ===\n")
    kill_port_8000()
    start_server()
    print("\nDone! Server should be running on http://127.0.0.1:8000")
