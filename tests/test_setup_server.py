"""Offline test: credentials setup page (placeholder config -> Profile page -> saved to config.json)."""
import json
import logging
import shutil
import sys
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from algo.setup_server import wait_for_credentials  # noqa: E402

log = logging.getLogger("t")
PORT = 18765


def post(body):
    req = urllib.request.Request(f"http://127.0.0.1:{PORT}/api/setup", json.dumps(body).encode(), {"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=5).read())


def main():
    tmp = Path(tempfile.mkdtemp())
    cfgp = tmp / "config.json"
    shutil.copy(Path(__file__).resolve().parent.parent / "config.json", cfgp)
    cfg = json.loads(cfgp.read_text())
    cfg["dashboard"] = {"host": "127.0.0.1", "port": PORT, "password": ""}
    res = {}

    def fake_validate(cid, tok):
        if tok != "GOOD":
            raise RuntimeError("bad token")

    t = threading.Thread(target=lambda: res.setdefault("ok", wait_for_credentials(cfg, log, cfgp, True, fake_validate, timeout=20)))
    t.start()
    for _ in range(50):
        try:
            html = urllib.request.urlopen(f"http://127.0.0.1:{PORT}/", timeout=2).read().decode()
            break
        except Exception:
            time.sleep(0.1)
    assert "Dhan Client ID" in html and "Access Token" in html
    assert post({"client_id": "", "access_token": ""})["ok"] is False
    assert post({"client_id": "123", "access_token": "BAD"})["ok"] is False
    assert "YOUR_" in cfgp.read_text()                      # nothing saved on failure
    r = post({"client_id": "1100000001", "access_token": "GOOD"})
    assert r["ok"], r
    t.join(10)
    assert res.get("ok") is True
    saved = json.loads(cfgp.read_text())
    a = saved["accounts"][0]
    assert a["client_id"] == "1100000001" and a["access_token"] == "GOOD" and "stock_futures" in saved
    print("SETUP SERVER TEST PASSED")


if __name__ == "__main__":
    main()
