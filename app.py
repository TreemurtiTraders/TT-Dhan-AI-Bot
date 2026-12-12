"""Treemurti Traders Algo - app launcher (used by Start_App.bat and by the packaged .exe).

Starts the bot exactly like `python main.py`, then opens the dashboard in the default browser
once the dashboard port is up. Extra command-line flags are passed through to main.py
(e.g. `app.py --dashboard` for dashboard-only).
"""
import json
import os
import socket
import sys
import threading
import time
import webbrowser
from pathlib import Path


def base_dir():
    return Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent


def _open_when_ready(host, port):
    url = f"http://{'127.0.0.1' if host in ('0.0.0.0', '::', '') else host}:{port}"
    for _ in range(120):
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=1):
                webbrowser.open(url)
                return
        except OSError:
            time.sleep(1)


def main():
    base = base_dir()
    os.chdir(base)
    (base / "logs").mkdir(exist_ok=True)
    (base / "data").mkdir(exist_ok=True)
    host, port = "127.0.0.1", 8080
    try:
        d = json.loads((base / "config.json").read_text(encoding="utf-8")).get("dashboard", {})
        host, port = d.get("host", host), int(d.get("port", port))
    except Exception:  # noqa
        print("config.json not found / unreadable in", base)
    threading.Thread(target=_open_when_ready, args=(host, port), daemon=True).start()
    sys.argv = [sys.argv[0], "--no-browser"] + sys.argv[1:]
    import main as bot
    bot.main()


if __name__ == "__main__":
    main()
