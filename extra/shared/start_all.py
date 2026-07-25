"""
start_all.py
============
Starts all three services in parallel from the /shared directory:
  1. Flask backend       → http://localhost:5000
  2. ngrok tunnel        → https://schedular-lennox-nonpermissible.ngrok-free.dev
  3. Next.js admin panel → http://localhost:3000

ngrok is REQUIRED — Android emulator cannot reach localhost.
The Flutter app's api_urls.dart is auto-patched with the ngrok URL on every start.

Usage:
    python3 start_all.py

Stop with Ctrl+C — all processes are shut down cleanly.
"""
import glob
import os
import re
import signal
import subprocess
import sys
import time

# ── Paths ─────────────────────────────────────────────────────────────────────
ROOT = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.normpath(os.path.join(ROOT, '..'))

BACKEND_DIR = os.path.join(PROJECT_ROOT, 'CareerPath_backend')
ADMIN_DIR = os.path.join(PROJECT_ROOT, 'CareerPath_admin')
APP_DIR = os.path.join(PROJECT_ROOT, 'CareerPath_app')

# ── Add backend venv site-packages so we can import pyngrok ──────────────────
venv_site = glob.glob(os.path.join(BACKEND_DIR, 'venv', 'lib', 'python*', 'site-packages'))
if venv_site:
    sys.path.insert(0, venv_site[0])

# ── ngrok config ──────────────────────────────────────────────────────────────
NGROK_DOMAIN = 'schedular-lennox-nonpermissible.ngrok-free.dev'
NGROK_URL = f'https://{NGROK_DOMAIN}'

# ── Colors ────────────────────────────────────────────────────────────────────
BLUE = '\033[94m'
MAGENTA = '\033[95m'
CYAN = '\033[96m'
GREEN = '\033[92m'
RED = '\033[91m'
YELLOW = '\033[93m'
RESET = '\033[0m'


def update_flutter_url(url: str) -> None:
    """Patch the baseUrl in api_urls.dart so the Flutter app uses the
    live ngrok address without a manual code change."""
    dart_file = os.path.join(APP_DIR, 'lib', 'config', 'api_urls.dart')
    if not os.path.isfile(dart_file):
        print(f"  {YELLOW}⚠  api_urls.dart not found at {dart_file} — skipping auto-update{RESET}")
        return
    with open(dart_file, 'r') as f:
        content = f.read()
    new_content = re.sub(
        r"(static const String baseUrl\s*=\s*\n?\s*')[^']*(')",
        rf"\1{url}\2",
        content,
    )
    if new_content == content:
        print(f"  {GREEN}✓  api_urls.dart baseUrl already up-to-date{RESET}")
    else:
        with open(dart_file, 'w') as f:
            f.write(new_content)
        print(f"  {GREEN}✓  api_urls.dart updated → {url}{RESET}")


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


def main():
    procs = []
    backend_tunnel = None

    # ── Free stale ports ──────────────────────────────────────────────────────
    print(f"{YELLOW}▶  Clearing ports 5000 and 3000…{RESET}")
    free_port(5000)
    free_port(3000)
    time.sleep(1)

    # ── 1. Flask backend ──────────────────────────────────────────────────────
    print(f"\n{BLUE}▶  Starting Flask backend (port 5000)…{RESET}")
    print(f"   dir: {BACKEND_DIR}")

    flask_env = {
        **os.environ,
        'FLASK_APP': 'api/app.py',
        'FLASK_ENV': 'development',
    }

    venv_python = os.path.join(BACKEND_DIR, 'venv', 'bin', 'python')
    python_bin = venv_python if os.path.isfile(venv_python) else sys.executable

    flask_proc = subprocess.Popen(
        [python_bin, 'run.py'],
        cwd=BACKEND_DIR,
        env=flask_env,
    )
    procs.append(('Backend', flask_proc))
    time.sleep(2)

    # ── 2. ngrok tunnel (REQUIRED for Android emulator) ──────────────────────
    try:
        from pyngrok import ngrok
    except ImportError:
        print(f"\n{RED}✗  pyngrok is required but not installed.{RESET}")
        print(f"   Android emulator cannot reach localhost — ngrok is mandatory.")
        print(f"   Install with: {GREEN}pip install pyngrok{RESET}")
        flask_proc.terminate()
        sys.exit(1)

    print(f"\n{BLUE}▶  Starting ngrok tunnel → {NGROK_DOMAIN}{RESET}")
    try:
        backend_tunnel = ngrok.connect(5000, 'http', domain=NGROK_DOMAIN)
        update_flutter_url(NGROK_URL)
    except Exception as e:
        print(f"{RED}✗  ngrok tunnel failed: {e}{RESET}")
        print(f"   Check your ngrok auth token: ngrok config add-authtoken <token>")
        flask_proc.terminate()
        sys.exit(1)

    # ── 3. Next.js admin panel ────────────────────────────────────────────────
    print(f"\n{MAGENTA}▶  Starting Next.js admin panel (port 3000)…{RESET}")
    print(f"   dir: {ADMIN_DIR}")

    npm_bin = subprocess.run(['which', 'npm'], capture_output=True, text=True).stdout.strip()
    if not npm_bin:
        npm_bin = 'npm'

    next_proc = subprocess.Popen(
        [npm_bin, 'run', 'dev', '--', '--port', '3000'],
        cwd=ADMIN_DIR,
    )
    procs.append(('Admin', next_proc))

    # ── Print summary ─────────────────────────────────────────────────────────
    print(f"\n{GREEN}{'=' * 60}")
    print(f"  CareerPath — All Services Running")
    print(f"{'=' * 60}")
    print(f"  Backend local   →  http://localhost:5000")
    print(f"  Backend ngrok   →  {NGROK_URL}")
    print(f"  Admin panel     →  http://localhost:3000")
    print(f"  Flutter app     →  Run in separate terminal:")
    print(f"                     cd {APP_DIR} && flutter run")
    print(f"{'=' * 60}")
    print(f"  Flutter connects via ngrok (Android emulator safe)")
    print(f"  Press Ctrl+C to stop all services")
    print(f"{'=' * 60}{RESET}\n")

    # ── Keep alive & handle shutdown ──────────────────────────────────────────
    try:
        while True:
            # Restart Flask if it crashes
            if flask_proc.poll() is not None:
                print(f"{YELLOW}⚠  Flask exited — restarting…{RESET}")
                flask_proc = subprocess.Popen(
                    [python_bin, 'run.py'],
                    cwd=BACKEND_DIR,
                    env=flask_env,
                )
                procs[0] = ('Backend', flask_proc)

            # Stop if Next.js dies
            if next_proc.poll() is not None:
                print(f"{RED}⚠  Next.js exited.{RESET}")
                break

            time.sleep(2)
    except KeyboardInterrupt:
        pass
    finally:
        print(f"\n{RED}Shutting down all services…{RESET}")
        for name, proc in procs:
            try:
                proc.terminate()
                proc.wait(timeout=5)
                print(f"  {GREEN}✓ {name} stopped{RESET}")
            except Exception:
                proc.kill()
                print(f"  {YELLOW}✓ {name} killed{RESET}")
        if backend_tunnel:
            try:
                from pyngrok import ngrok
                ngrok.disconnect(NGROK_URL)
                ngrok.kill()
                print(f"  {GREEN}✓ ngrok stopped{RESET}")
            except Exception:
                pass
        print(f"{GREEN}Done.{RESET}")


if __name__ == '__main__':
    main()
