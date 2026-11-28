#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
+====================================================+
|       ShopWise -- Master Launcher                  |
|       TALK-N-OPS AI Buildathon Submission          |
+====================================================+

Usage:
    python run.py              # Start everything (backend + frontend)
    python run.py --check      # Only run integration health checks
    python run.py --backend    # Start backend only
    python run.py --frontend   # Start frontend only
    python run.py --stop       # Kill all processes on ports 8000 & 3000
"""

import argparse
import json
import os
import platform
import shutil
import signal
import subprocess
import sys
import time
import urllib.request
import urllib.error

import io
from pathlib import Path
from threading import Thread

# ── Paths ──────────────────────────────────────────────────────────────────
ROOT = Path(__file__).parent.resolve()
BACKEND_DIR = ROOT / "backend"
FRONTEND_DIR = ROOT / "frontend"
ENV_FILE = BACKEND_DIR / ".env"
ENV_EXAMPLE = BACKEND_DIR / ".env.example"

BACKEND_PORT = int(os.environ.get("PORT", 8000))
FRONTEND_PORT = 3000

IS_WINDOWS = platform.system() == "Windows"

# Force UTF-8 output on Windows so unicode chars don't crash
if IS_WINDOWS:
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

# ── ANSI colours ───────────────────────────────────────────────────────────
GREEN  = "\033[92m"
YELLOW = "\033[93m"
RED    = "\033[91m"
CYAN   = "\033[96m"
BOLD   = "\033[1m"
DIM    = "\033[2m"
RESET  = "\033[0m"

def _c(color: str, text: str) -> str:
    """Wrap text in ANSI colour if the terminal supports it."""
    if not sys.stdout.isatty() and not IS_WINDOWS:
        return text
    return f"{color}{text}{RESET}"

def banner():
    print()
    print(_c(BOLD + CYAN, "+======================================================+"))
    print(_c(BOLD + CYAN, "|  ShopWise -- AI Shopping Intelligence                |"))
    print(_c(BOLD + CYAN, "|  TALK-N-OPS AI Buildathon  |  Multi-Agent Eval        |"))
    print(_c(BOLD + CYAN, "+======================================================+"))
    print()


# ── Helpers ────────────────────────────────────────────────────────────────

def check_command(cmd: str) -> bool:
    return shutil.which(cmd) is not None


def http_get(url: str, timeout: int = 5):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return json.loads(r.read())
    except Exception:
        return None


def wait_for_port(port: int, label: str, timeout: int = 40) -> bool:
    """Poll until a local TCP port is accepting connections."""
    deadline = time.time() + timeout
    dots = 0
    while time.time() < deadline:
        try:
            import socket
            with socket.create_connection(("127.0.0.1", port), timeout=1):
                print(f"\r  {_c(GREEN, 'v')} {label} is up on port {port}        ")
                return True
        except OSError:
            dots = (dots + 1) % 4
            print(f"\r  {_c(YELLOW, '...')} Waiting for {label}{'.' * dots}   ", end="", flush=True)
            time.sleep(0.8)
    print(f"\r  {_c(RED, 'x')} {label} failed to start in {timeout}s")
    return False


def kill_port(port: int):
    """Kill whatever process is occupying a given port."""
    if IS_WINDOWS:
        subprocess.run(
            f'for /f "tokens=5" %a in (\'netstat -ano ^| find ":{port}"\') do taskkill /PID %a /F',
            shell=True, capture_output=True, text=True
        )
    else:
        subprocess.run(
            f"lsof -ti :{port} | xargs kill -9",
            shell=True, capture_output=True
        )


# ── Pre-flight checks ──────────────────────────────────────────────────────

def preflight() -> bool:
    print(_c(BOLD, "Pre-flight checks\n"))
    ok = True

    # Python version
    pv = sys.version_info
    if pv < (3, 10):
        print(f"  {_c(RED, 'x')} Python 3.10+ required (got {pv.major}.{pv.minor})")
        ok = False
    else:
        print(f"  {_c(GREEN, 'v')} Python {pv.major}.{pv.minor}.{pv.micro}")

    # Node / npm
    for cmd in ("node", "npm"):
        resolved = shutil.which(cmd)
        if resolved:
            ver = subprocess.run([resolved, "--version"], capture_output=True, text=True).stdout.strip()
            print(f"  {_c(GREEN, 'v')} {cmd} {ver}")
        else:
            print(f"  {_c(RED, 'x')} {cmd} not found — install Node.js >= 18 from https://nodejs.org")
            ok = False

    # pip packages
    try:
        import fastapi, uvicorn, httpx, dotenv  # noqa: F401
        print(f"  {_c(GREEN, 'v')} Python packages (fastapi, uvicorn, httpx, dotenv)")
    except ImportError as e:
        print(f"  {_c(YELLOW, '!')} Missing Python package: {e}. Run: pip install -r backend/requirements.txt")

    # node_modules
    nm = FRONTEND_DIR / "node_modules"
    if nm.exists():
        print(f"  {_c(GREEN, 'v')} node_modules present")
    else:
        print(f"  {_c(YELLOW, '!')} node_modules missing — will install automatically")

    # .env file
    if ENV_FILE.exists():
        print(f"  {_c(GREEN, 'v')} backend/.env present")
        env_text = ENV_FILE.read_text(encoding="utf-8")
        # Check if keys look like placeholders
        placeholder_count = sum(
            "..." in line and "=" in line
            for line in env_text.splitlines()
            if not line.startswith("#")
        )
        if placeholder_count >= 2:
            print(f"  {_c(YELLOW, '!')} No real API keys detected -> running in Demo Mode")
            print(f"      Edit backend/.env to add keys for live LLM calls.")
        else:
            print(f"  {_c(GREEN, 'v')} API keys configured")
    else:
        print(f"  {_c(YELLOW, '!')} backend/.env not found — copying from .env.example (Demo Mode)")
        if ENV_EXAMPLE.exists():
            import shutil as sh
            sh.copy(ENV_EXAMPLE, ENV_FILE)
        else:
            ENV_FILE.write_text(
                "OPENAI_API_KEY=sk-...\nGEMINI_API_KEY=AIza...\n"
                "ANTHROPIC_API_KEY=sk-ant-...\n"
                "ELEVENLABS_API_KEY=\nELEVENLABS_AGENT_ID=\n",
                encoding="utf-8"
            )
        print(f"  {_c(YELLOW, '!')} Created backend/.env — edit it and add your API keys.")

    print()
    return ok


# ── Backend ────────────────────────────────────────────────────────────────

def install_backend_deps():
    try:
        import fastapi, uvicorn, httpx, dotenv, pydantic  # noqa: F401
        return
    except ImportError:
        pass
    print(_c(DIM, "  Installing Python dependencies..."))
    subprocess.run(
        [sys.executable, "-m", "pip", "install", "-r", "requirements.txt", "-q"],
        cwd=BACKEND_DIR, check=False
    )


def start_backend() -> subprocess.Popen:
    install_backend_deps()
    env = {**os.environ, "PYTHONUNBUFFERED": "1", "PYTHONIOENCODING": "utf-8"}
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "main:app",
         "--host", "0.0.0.0",
         "--port", str(BACKEND_PORT),
         "--log-level", "warning"],
        cwd=BACKEND_DIR,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return proc


# ── Frontend ───────────────────────────────────────────────────────────────

def install_frontend_deps():
    nm = FRONTEND_DIR / "node_modules"
    if not nm.exists():
        print(_c(DIM, "  Installing npm packages (first run)..."))
        npm_cmd = "npm.cmd" if IS_WINDOWS else "npm"
        subprocess.run([npm_cmd, "install", "--silent"], cwd=FRONTEND_DIR, check=False)


def start_frontend() -> subprocess.Popen:
    install_frontend_deps()
    env = {
        **os.environ,
        "NEXT_PUBLIC_API_URL": f"http://localhost:{BACKEND_PORT}",
    }
    npm_cmd = "npm.cmd" if IS_WINDOWS else "npm"
    proc = subprocess.Popen(
        [npm_cmd, "run", "dev"],
        cwd=FRONTEND_DIR,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return proc


# ── Log streaming ──────────────────────────────────────────────────────────

def stream_logs(proc: subprocess.Popen, label: str, color: str):
    """Stream process stdout to terminal with a coloured prefix."""
    prefix = _c(color, f"[{label}]")
    for line in proc.stdout:
        line = line.rstrip()
        if line:
            print(f"  {prefix} {line}")


# ── Integration health checks ──────────────────────────────────────────────

def run_checks():
    """Test every integration endpoint and print a report."""
    print(_c(BOLD, "\nIntegration Health Checks\n"))

    all_ok = True

    # ---- GET: health -------------------------------------------------------
    data = http_get(f"http://localhost:{BACKEND_PORT}/api/health", timeout=5)
    if data:
        print(f"  {_c(GREEN, 'v')} Backend /health  ->  {data}")
    else:
        print(f"  {_c(RED, 'x')} Backend /health  (is the backend running?)")
        all_ok = False

    # ---- GET: dashboard ---------------------------------------------------
    data = http_get(f"http://localhost:{BACKEND_PORT}/api/dashboard/shopwise-demo", timeout=5)
    if data:
        print(f"  {_c(GREEN, 'v')} Dashboard endpoint")
    else:
        print(f"  {_c(RED, 'x')} Dashboard endpoint")
        all_ok = False

    # ---- GET: voice session (graceful - needs keys) -----------------------
    data = http_get(f"http://localhost:{BACKEND_PORT}/api/voice/session", timeout=5)
    if data:
        if "error" in data:
            print(f"  {_c(YELLOW, '!')} Voice session  ->  {data.get('error')} (add ELEVENLABS keys)")
        else:
            print(f"  {_c(GREEN, 'v')} Voice session  ->  {data}")
    else:
        print(f"  {_c(RED, 'x')} Voice session endpoint unreachable")
        all_ok = False

    # ---- POST: compare agent -----------------------------------------------
    try:
        req_data = json.dumps({
            "queries": ["Amul Ghee 1L", "Mother Dairy Ghee 500ml"],
            "include_reviews": False,
            "model": "gemini-1.5-flash",
            "session_id": "healthcheck"
        }).encode()
        req = urllib.request.Request(
            f"http://localhost:{BACKEND_PORT}/api/compare/",
            data=req_data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=12) as r:
            body = json.loads(r.read())
        best = body.get("comparison", {}).get("best_value_product", "?")
        savings = body.get("comparison", {}).get("savings_vs_worst", "?")
        print(f"  {_c(GREEN, 'v')} Compare agent  ->  best: {best}  |  {savings}")
    except Exception as e:
        print(f"  {_c(RED, 'x')} Compare agent  ->  {e}")
        all_ok = False

    # ---- POST: advisor chat ------------------------------------------------
    try:
        req_data = json.dumps({
            "session_id": "healthcheck",
            "message": "Quick test",
            "history": [],
            "model": "gemini-1.5-flash",
        }).encode()
        req = urllib.request.Request(
            f"http://localhost:{BACKEND_PORT}/api/chat/",
            data=req_data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=12) as r:
            body = json.loads(r.read())
        reply = (body.get("reply") or "")[:70]
        print(f"  {_c(GREEN, 'v')} Advisor chat   ->  \"{reply}\"")
    except Exception as e:
        print(f"  {_c(RED, 'x')} Advisor chat   ->  {e}")
        all_ok = False

    # ---- POST: eval runner (non-blocking) ------------------------------------
    try:
        req_data = json.dumps({
            "name": "Health Check Run",
            "models": ["gemini-1.5-flash"],
            "max_tasks": 3,
        }).encode()
        req = urllib.request.Request(
            f"http://localhost:{BACKEND_PORT}/api/evals/run",
            data=req_data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=10) as r:
            body = json.loads(r.read())
        run_id = body.get("run_id", "?")
        print(f"  {_c(GREEN, 'v')} Eval runner    ->  run_id: {run_id}  (background)")
    except Exception as e:
        print(f"  {_c(RED, 'x')} Eval runner    ->  {e}")
        all_ok = False

    # ---- Frontend --------------------------------------------------------
    fe_reachable = False
    for fe_port in (FRONTEND_PORT, 3001):
        try:
            with urllib.request.urlopen(f"http://localhost:{fe_port}", timeout=5) as r:
                if r.status == 200:
                    print(f"  {_c(GREEN, 'v')} Frontend UI    ->  http://localhost:{fe_port}")
                    fe_reachable = True
                    break
        except Exception:
            continue
    if not fe_reachable:
        print(f"  {_c(YELLOW, '!')} Frontend UI    ->  not yet reachable on {FRONTEND_PORT} or 3001")

    # ---- Summary -----------------------------------------------------------
    print()
    if all_ok:
        print(_c(BOLD + GREEN, "  All integrations healthy!"))
    else:
        print(_c(BOLD + YELLOW, "  Some checks failed. Add API keys to backend/.env or check logs."))
    print()
    return all_ok


# ── Stop mode ─────────────────────────────────────────────────────────────

def stop_all():
    print(_c(BOLD, f"\nStopping services on ports {BACKEND_PORT} and {FRONTEND_PORT}..."))
    for port in (BACKEND_PORT, FRONTEND_PORT, 3001):
        kill_port(port)
        print(f"  Killed port {port}")
    print()


# ── Main ───────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="ShopWise master launcher — starts backend + frontend + runs health checks"
    )
    parser.add_argument("--check",    action="store_true", help="Run integration health checks only (services must already be running)")
    parser.add_argument("--backend",  action="store_true", help="Start backend only")
    parser.add_argument("--frontend", action="store_true", help="Start frontend only")
    parser.add_argument("--stop",     action="store_true", help="Stop all services")
    args = parser.parse_args()

    banner()

    if args.stop:
        stop_all()
        return

    if args.check:
        ok = run_checks()
        sys.exit(0 if ok else 1)

    # ── Default: start everything ──────────────────────────────────────────
    preflight()

    processes: list[subprocess.Popen] = []

    def cleanup(sig=None, frame=None):
        print(_c(BOLD + YELLOW, "\n\nShutting down ShopWise..."))
        for p in processes:
            try:
                p.terminate()
                p.wait(timeout=5)
            except Exception:
                try:
                    p.kill()
                except Exception:
                    pass
        print(_c(GREEN, "   Done. Goodbye!\n"))
        sys.exit(0)

    signal.signal(signal.SIGINT,  cleanup)
    signal.signal(signal.SIGTERM, cleanup)

    start_be = not args.frontend   # start backend unless --frontend only
    start_fe = not args.backend    # start frontend unless --backend only

    # ── Backend ────────────────────────────────────────────────────────────
    if start_be:
        print(_c(BOLD, "Starting FastAPI backend..."))
        be_proc = start_backend()
        processes.append(be_proc)
        Thread(target=stream_logs, args=(be_proc, "API", GREEN), daemon=True).start()
        if not wait_for_port(BACKEND_PORT, "Backend API"):
            print(_c(RED, "  Backend failed to start. Check logs above."))
            cleanup()

    # ── Frontend ───────────────────────────────────────────────────────────
    fe_live_port = FRONTEND_PORT
    if start_fe:
        import socket
        port_3000_busy = False
        try:
            with socket.create_connection(("127.0.0.1", FRONTEND_PORT), timeout=0.5):
                port_3000_busy = True
        except OSError:
            pass
        fe_live_port = 3001 if port_3000_busy else FRONTEND_PORT
        print(_c(BOLD, "\nStarting Next.js frontend..."))
        fe_proc = start_frontend()
        processes.append(fe_proc)
        Thread(target=stream_logs, args=(fe_proc, "UI ", CYAN), daemon=True).start()
        wait_for_port(fe_live_port, f"Frontend UI ({fe_live_port})", timeout=40)

    # ── Health checks (after both are up) ──────────────────────────────────
    if start_be:
        time.sleep(1)
        run_checks()

    # ── Ready banner ───────────────────────────────────────────────────────
    print(_c(BOLD + GREEN, "+======================================================+"))
    print(_c(BOLD + GREEN, "|  ShopWise is running!                                |"))
    print(_c(BOLD + GREEN, "|                                                      |"))
    if start_fe:
        print(_c(BOLD + GREEN, f"|  Frontend  ->  http://localhost:{fe_live_port:<23}|"))
    if start_be:
        print(_c(BOLD + GREEN, f"|  API Docs  ->  http://localhost:{BACKEND_PORT}/docs{' ' * 19}|"))
    print(_c(BOLD + GREEN, "|                                                      |"))
    print(_c(BOLD + GREEN, "|  Press Ctrl+C to stop all services                   |"))
    print(_c(BOLD + GREEN, "+======================================================+"))
    print()

    # ── Keep alive with auto-restart on crash ──────────────────────────────
    be_idx = 0 if start_be else -1
    fe_idx = (1 if start_be else 0) if start_fe else -1

    try:
        while True:
            if be_idx >= 0 and processes[be_idx].poll() is not None:
                print(_c(YELLOW, f"\n  Backend crashed (exit {processes[be_idx].returncode}). Restarting..."))
                new_proc = start_backend()
                processes[be_idx] = new_proc
                Thread(target=stream_logs, args=(new_proc, "API", GREEN), daemon=True).start()
                wait_for_port(BACKEND_PORT, "Backend API")

            if fe_idx >= 0 and processes[fe_idx].poll() is not None:
                print(_c(YELLOW, f"\n  Frontend crashed (exit {processes[fe_idx].returncode}). Restarting..."))
                new_proc = start_frontend()
                processes[fe_idx] = new_proc
                Thread(target=stream_logs, args=(new_proc, "UI ", CYAN), daemon=True).start()
                wait_for_port(fe_live_port, "Frontend UI")

            time.sleep(3)
    except KeyboardInterrupt:
        cleanup()


if __name__ == "__main__":
    main()
