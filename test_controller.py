# test_controller.py
import subprocess
import json
import time
import sys
import os

print(f"Testing consolidated controller at: {os.path.abspath('electron/src/orb_controller.py')}")

# Start controller
proc = subprocess.Popen(
    ['python', 'electron/src/orb_controller.py'],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    stderr=None,
    text=True,
    bufsize=1
)

# Wait for ready or error
print("Waiting for ready signal...")
while True:
    line = proc.stdout.readline()
    if not line:
        # Check stderr
        error = proc.stderr.read()
        print(f"Controller failed to start. Stderr: {error}")
        sys.exit(1)
    
    print(f"Received: {line.strip()}")
    try:
        data = json.loads(line)
        if data.get("type") == "ready":
            print("✓ Controller ready")
            break
    except:
        continue

# Test cursor movement
print("Testing cursor movement...")
proc.stdin.write(json.dumps({
    "type": "cursor_move",
    "x": 500,
    "y": 300,
    "velocity": 5.0
}) + '\n')
proc.stdin.flush()

response = json.loads(proc.stdout.readline())
print(f"Cursor response: {json.dumps(response, indent=2)}")

# Test status
print("Testing status...")
proc.stdin.write(json.dumps({"type": "get_status"}) + '\n')
proc.stdin.flush()
status = json.loads(proc.stdout.readline())
print(f"Status: {json.dumps(status, indent=2)}")

# Shutdown
print("Shutting down...")
proc.stdin.write(json.dumps({"type": "shutdown"}) + '\n')
proc.stdin.flush()
proc.wait(timeout=5)
print("Test complete")
