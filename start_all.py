"""
start_all.py
============
Starts all three services in parallel:
  1. Flask backend       → http://localhost:5000
  2. ngrok tunnel        → public HTTPS URL (printed on startup)
  3. Next.js admin panel → http://localhost:3000

Usage:
    python start_all.py

Stop with Ctrl+C — all processes are shut down cleanly.
"""
import os
import re
import signal
import subprocess
import sys
import time

from pyngrok import ngrok

def update_flutter_url(url: str) -> None:
    """Patch the baseUrl in api_urls.dart so the Flutter app always uses the
    live ngrok address without a manual code change."""
    dart_file = os.path.normpath(
        os.path.join(ROOT, '..', '..', 'career_path', 'lib', 'config', 'api_urls.dart')
    )
    if not os.path.isfile(dart_file):
        print(f"  ⚠  api_urls.dart not found at {dart_file} — skipping auto-update")
        return
    with open(dart_file, 'r') as f:
        content = f.read()
    new_content = re.sub(
        r"(static const String baseUrl\s*=\s*\n?\s*')[^']*(')",
        rf"\1{url}\2",
        content,
    )
    if new_content == content:
        print("  ✓  api_urls.dart baseUrl already up-to-date")
    else:
        with open(dart_file, 'w') as f:
            f.write(new_content)
        print(f"  ✓  api_urls.dart updated → {url}")


def free_port(port: int) -> None:
    """Kill any process currently listening on *port*."""
    try:
        result = subprocess.run(
            ['lsof', '-nP', f'-iTCP:{port}', '-sTCP:LISTEN'],
            capture_output=True, text=True
        )
        for line in result.stdout.splitlines()[1:]:
            pid = int(line.split()[1])
            os.kill(pid, signal.SIGKILL)
            print(f"  Killed stale process {pid} on port {port}")
    except Exception:
        pass

# ── Paths ──────────────────────────────────────────────────────────────────────
ROOT = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = ROOT
FRONTEND_DIR = os.path.join(ROOT, '..', 'admin-panel')

# ── Free stale ports ───────────────────────────────────────────────────────────
print("▶  Clearing ports 5000 and 3000…")
free_port(5000)
free_port(3000)
time.sleep(1)

# ── 1. Flask backend ───────────────────────────────────────────────────────────
print("▶  Starting Flask backend (port 5000)…")
flask_env = {
    **os.environ,
    'FLASK_APP': 'api/app.py',
    'FLASK_ENV': 'development',
}

# Use the venv python if it exists, otherwise fall back to system python
venv_python = os.path.join(BACKEND_DIR, 'venv', 'bin', 'python')
python_bin = venv_python if os.path.isfile(venv_python) else sys.executable

flask_proc = subprocess.Popen(
    [python_bin, 'run.py'],
    cwd=BACKEND_DIR,
    env=flask_env,
)

# Give Flask a moment to bind the port before ngrok connects
time.sleep(2)

# ── 2. ngrok tunnel (Flask backend only) ──────────────────────────────────────
print("▶  Starting ngrok tunnel for Flask backend…")
backend_tunnel = ngrok.connect(5000, 'http', domain='schedular-lennox-nonpermissible.ngrok-free.dev')
# pyngrok returns http:// — normalise to https:// so Android network security
# config (cleartextTrafficPermitted=false) does not block the request.
backend_url = backend_tunnel.public_url.replace('http://', 'https://')
update_flutter_url(backend_url)
print(f"\n{'='*55}")
print(f"  Backend ngrok URL →  {backend_url}")
print(f"  Flask local URL   →  http://localhost:5000")
print(f"  Admin local URL   →  http://localhost:3000")
print(f"{'='*55}\n")

# ── 3. Next.js admin panel ─────────────────────────────────────────────────────
print("▶  Starting Next.js admin panel (port 3000)…")

# Detect npm/npx path
npm_bin = subprocess.run(['which', 'npm'], capture_output=True, text=True).stdout.strip()
if not npm_bin:
    npm_bin = 'npm'

next_proc = subprocess.Popen(
    [npm_bin, 'run', 'dev', '--', '--port', '3000'],
    cwd=FRONTEND_DIR,
)

print("\nAll services started. Press Ctrl+C to stop.\n")

# ── Keep alive & handle shutdown ───────────────────────────────────────────────
try:
    while True:
        # Restart Flask if it crashes unexpectedly
        if flask_proc.poll() is not None:
            print("⚠  Flask exited — restarting…")
            flask_proc = subprocess.Popen(
                [python_bin, 'run.py'],
                cwd=BACKEND_DIR,
                env=flask_env,
            )
        # Stop everything if Next.js dies
        if next_proc.poll() is not None:
            print("⚠  Next.js exited.")
            break
        time.sleep(2)
except KeyboardInterrupt:
    pass
finally:
    print("\nShutting down all services…")
    for proc in [flask_proc, next_proc]:
        try:
            proc.terminate()
            proc.wait(timeout=5)
        except Exception:
            proc.kill()
    try:
        ngrok.disconnect(backend_url)
        ngrok.kill()
    except Exception:
        pass
    print("Done.")
