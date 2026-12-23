#!/usr/bin/env python3
"""
Luna AI - Native Arch Linux Desktop Application Launcher (PyQt6 GUI Window)
Renders a 100% native Arch Linux desktop application window with zero browser chrome, address bar, or tabs.
"""

import os
import sys
import time
import signal
import socket
import subprocess
import shutil
from pathlib import Path

os.environ.setdefault(
    "QT_WEBENGINE_CHROMIUM_FLAGS",
    "--autoplay-policy=no-user-gesture-required --enable-features=NetworkService,NetworkServiceInProcess",
)

BASE_DIR = Path(__file__).parent.resolve()
LOG_DIR = Path(os.environ.get("XDG_CACHE_HOME") or (Path.home() / ".cache")) / "luna-ai" / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)


def _terminate_proc_group(proc: subprocess.Popen) -> None:
    if proc.poll() is not None:
        return
    try:
        os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
        proc.wait(timeout=4)
    except Exception:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
            proc.wait(timeout=2)
        except Exception:
            try:
                proc.terminate()
            except Exception:
                pass


def ensure_services():
    processes = []
    log_handles = []

    # 1. Start FastAPI Backend on port 3000 if not running
    if not is_port_open("127.0.0.1", 3000):
        print("[Desktop Application] Starting FastAPI backend on http://127.0.0.1:3000 ...")
        backend_log = open(LOG_DIR / "backend.log", "a", encoding="utf-8")
        log_handles.append(backend_log)
        host = os.environ.get("LUNA_HOST", "0.0.0.0")
        uv_cmd = get_uvicorn_cmd() + ["backend.main:app", "--host", host, "--port", "3000"]
        proc_backend = subprocess.Popen(
            uv_cmd,
            cwd=str(BASE_DIR),
            stdout=backend_log,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        processes.append(proc_backend)

    # 2. Start Frontend Server on port 5173 if not running
    if not is_port_open("127.0.0.1", 5173):
        frontend_log = open(LOG_DIR / "frontend.log", "a", encoding="utf-8")
        log_handles.append(frontend_log)
        dist_dir = BASE_DIR / "dist"
        if dist_dir.exists() and (dist_dir / "index.html").exists():
            print("[Desktop Application] Serving production frontend on http://127.0.0.1:5173 ...")
            proc_frontend = subprocess.Popen(
                [get_python_exe(), "-m", "http.server", "5173", "--bind", "127.0.0.1", "--directory", str(dist_dir)],
                cwd=str(BASE_DIR),
                stdout=frontend_log,
                stderr=subprocess.STDOUT,
                start_new_session=True,
            )
            processes.append(proc_frontend)
        else:
            print("[Desktop Application] Starting Vite frontend on http://127.0.0.1:5173 ...")
            proc_frontend = subprocess.Popen(
                ["npx", "vite"],
                cwd=str(BASE_DIR),
                stdout=frontend_log,
                stderr=subprocess.STDOUT,
                start_new_session=True,
            )
            processes.append(proc_frontend)

    # Wait for both FastAPI backend & frontend to become responsive (detect early exit)
    print("[Desktop Application] Initializing Luna OS Core Services...")
    ready = False
    for _ in range(40):
        if is_port_open("127.0.0.1", 3000) and is_port_open("127.0.0.1", 5173):
            print("[Desktop Application] Core Services Online!")
            ready = True
            break
        for p in processes:
            if p.poll() is not None:
                print(f"[Desktop Application] Warning: service (pid={p.pid}) exited early with code {p.returncode}. Check logs in {LOG_DIR}")
        time.sleep(0.5)

    if not ready:
        print(f"[Desktop Application] Timed out waiting for services. Logs: {LOG_DIR}")

    return processes, log_handles


def launch_native_qt_app():
    procs, log_handles = ensure_services()
    url = "http://127.0.0.1:5173"
    keep_services_alive = False

    print("[Desktop Application] Opening Luna AI Native Qt Application Window...")

    try:
        from PyQt6.QtCore import QUrl
        from PyQt6.QtWidgets import QApplication, QMainWindow
        from PyQt6.QtWebEngineWidgets import QWebEngineView
        from PyQt6.QtWebEngineCore import QWebEngineSettings
        from PyQt6.QtGui import QIcon

        app = QApplication(sys.argv)
        app.setApplicationName("Luna AI")
        app.setDesktopFileName("Luna-AI")

        window = QMainWindow()
        window.setWindowTitle("Luna AI | Autonomous Personal AI Operating System")
        window.resize(1340, 850)

        icon_path = str(BASE_DIR / "public" / "deskopticon.png")
        if not os.path.exists(icon_path):
            icon_path = str(BASE_DIR / "assets" / "deskopticon.png")
        if os.path.exists(icon_path):
            window.setWindowIcon(QIcon(icon_path))

        web_view = QWebEngineView()

        settings = web_view.settings()
        settings.setAttribute(QWebEngineSettings.WebAttribute.PlaybackRequiresUserGesture, False)
        settings.setAttribute(QWebEngineSettings.WebAttribute.PluginsEnabled, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.FullScreenSupportEnabled, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.AutoLoadImages, True)

        web_view.setUrl(QUrl(url))
        window.setCentralWidget(web_view)

        window.show()
        exit_code = app.exec()
    except Exception as e:
        print(f"[Desktop Application] Native Qt Window fallback error: {e}")
        exit_code = 0
        try:
            subprocess.Popen(["firefox", "--new-window", url], start_new_session=True)
            keep_services_alive = True
            print(f"[Desktop Application] Handed off to Firefox ({url}). Services left running.")
        except Exception as e2:
            exit_code = 1
            print(f"[Desktop Application] Failed to launch window: {e2}")

    if not keep_services_alive:
        for p in procs:
            _terminate_proc_group(p)
    for fh in log_handles:
        try:
            fh.close()
        except Exception:
            pass

    sys.exit(exit_code)

if __name__ == "__main__":
    launch_native_qt_app()
