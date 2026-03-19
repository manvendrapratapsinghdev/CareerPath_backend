import os
import subprocess
import time
from pyngrok import ngrok

ROOT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')

# Start Flask backend
flask_proc = subprocess.Popen(
    ["flask", "run", "--port", "5000"],
    env={**os.environ, "FLASK_APP": "api/app.py", "FLASK_ENV": "development"},
    cwd=ROOT_DIR
)

# Wait for Flask to start
print("Starting Flask backend...")
time.sleep(2)

# Start ngrok tunnel
print("Starting ngrok tunnel...")
NGROK_DOMAIN = "schedular-lennox-nonpermissible.ngrok-free.dev"
tunnel = ngrok.connect(5000, "http", domain=NGROK_DOMAIN)
public_url = tunnel.public_url
print(f"\nNgrok public URL: {public_url}\n")

try:
    # Keep script running while Flask and ngrok are alive
    while flask_proc.poll() is None:
        time.sleep(1)
except KeyboardInterrupt:
    print("\nShutting down...")
    flask_proc.terminate()
    ngrok.disconnect(public_url)
    ngrok.kill()
