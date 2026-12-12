"""First-run / expired-token 'Profile' page.

When config.json has placeholder or expired Dhan credentials the bot used to exit. Instead main.py now opens this
small page on the dashboard port: enter Dhan Client ID + Access Token, they are validated against Dhan, saved to
config.json, and the bot continues straight into the normal dashboard on the same address (no restart needed).
"""
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PAGE = """<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Treemurti Bot - Profile</title><style>
body{font:15px system-ui,Segoe UI,Arial;background:#0f141a;color:#e6edf3;margin:0;display:flex;justify-content:center;padding:30px}
.c{background:#161d26;border:1px solid #2a3544;border-radius:10px;padding:22px;max-width:560px;width:100%}
h2{margin:0 0 4px}label{display:block;margin:14px 0 4px;color:#9fb0c3}
input,textarea{width:100%;box-sizing:border-box;background:#0f141a;color:#e6edf3;border:1px solid #2a3544;border-radius:6px;padding:9px;font:inherit}
textarea{height:110px}button{margin-top:16px;background:#2f81f7;color:#fff;border:0;border-radius:6px;padding:10px 18px;font:inherit;cursor:pointer}
.n{color:#9fb0c3;font-size:13px;margin-top:6px}.ok{color:#3fb950}.bad{color:#f85149}</style></head><body><div class="c">
<h2>Treemurti Bot &mdash; Profile</h2><div class="n">Dhan API credentials are missing or expired. Enter them once; the dashboard opens automatically after they are validated.</div>
<label>Dhan Client ID</label><input id="cid" value="__CID__">
<label>Dhan Access Token (24h)</label><textarea id="tok" placeholder="Paste the Access Token from web.dhan.co &rarr; DhanHQ Trading APIs"></textarea>
__PWD__
<button onclick="save()">Validate &amp; Save Dhan API</button><div id="m" class="n"></div>
<div class="n">Token is validated with Dhan first, then saved to config.json on this PC only. Dhan tokens expire every 24 hours.</div></div>
<script>
async function save(){const m=document.getElementById('m');m.className='n';m.textContent='Validating with Dhan...';
 try{const r=await(await fetch('/api/setup',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({client_id:cid.value.trim(),access_token:tok.value.trim(),password:(document.getElementById('pw')||{}).value||''})})).json();
 if(!r.ok){m.className='n bad';m.textContent=r.error||'Failed';return}
 m.className='n ok';m.textContent=r.message+' Starting dashboard...';
 for(let i=0;i<90;i++){await new Promise(s=>setTimeout(s,1000));try{const x=await fetch('/api/settings');if(x.ok){const j=await x.json();if(j&&typeof j==='object'){location.href='/';return}}}catch(e){}}
 }catch(e){m.className='n bad';m.textContent='Error: '+e}}
</script></body></html>"""


def _default_validate(cfg, log, paper):
    def fn(client_id, token):
        from .broker import DhanBroker
        acct = dict(next((a for a in cfg["accounts"] if a.get("enabled", True)), cfg["accounts"][0]))
        acct.update({"client_id": client_id, "access_token": token})
        return DhanBroker(acct, cfg, paper, log).validate()
    return fn


def wait_for_credentials(cfg, log, config_path, paper=True, validate_fn=None, timeout=None, on_ready=None):
    """Blocks until valid credentials are saved. Returns True when saved, False on timeout."""
    d = cfg.get("dashboard", {})
    host, port = d.get("host", "127.0.0.1"), int(d.get("port", 8080))
    password = d.get("password", "")
    validate_fn = validate_fn or _default_validate(cfg, log, paper)
    path = Path(config_path)
    done = threading.Event()
    cur = next((a for a in cfg["accounts"] if a.get("enabled", True)), cfg["accounts"][0])
    cid = "" if "YOUR_" in str(cur.get("client_id")) else str(cur.get("client_id", ""))
    pwd_html = '<label>Dashboard password</label><input id="pw" type="password">' if password else ""

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, body, ctype="text/html; charset=utf-8", code=200):
            b = body.encode("utf-8") if isinstance(body, str) else body
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(b)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(b)

        def do_GET(self):
            if self.path.split("?")[0] == "/":
                self._send(PAGE.replace("__CID__", cid.replace('"', "")).replace("__PWD__", pwd_html))
            else:
                self._send("{}", "application/json", 503)          # real dashboard not up yet

        def do_POST(self):
            if self.path != "/api/setup":
                return self._send("{}", "application/json", 404)
            try:
                n = int(self.headers.get("Content-Length") or 0)
                b = json.loads(self.rfile.read(n) or b"{}")
                if password and b.get("password") != password:
                    return self._send(json.dumps({"ok": False, "error": "Wrong dashboard password"}), "application/json")
                client, token = str(b.get("client_id", "")).strip(), str(b.get("access_token", "")).strip()
                if not client or not token or "YOUR_" in client + token:
                    return self._send(json.dumps({"ok": False, "error": "Enter both Client ID and Access Token"}), "application/json")
                try:
                    validate_fn(client, token)
                except Exception as e:  # noqa
                    return self._send(json.dumps({"ok": False, "error": f"Dhan rejected the credentials: {str(e)[:250]}"}), "application/json")
                raw = json.loads(path.read_text(encoding="utf-8"))
                accts = raw.get("accounts") or []
                idx = next((i for i, a in enumerate(accts) if a.get("enabled", True)), 0)
                accts[idx].update({"client_id": client, "access_token": token})
                raw["accounts"] = accts
                path.write_text(json.dumps(raw, indent=2), encoding="utf-8")
                log.info("Setup page: Dhan credentials validated and saved to %s", path)
                self._send(json.dumps({"ok": True, "message": "Validated and saved."}), "application/json")
                done.set()
            except Exception as e:  # noqa
                self._send(json.dumps({"ok": False, "error": str(e)[:250]}), "application/json", 500)

    try:
        srv = ThreadingHTTPServer((host, port), H)
    except OSError as e:
        log.error("Setup page could not start on %s:%s (%s)", host, port, e)
        return False
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    log.warning("Dhan credentials missing/expired -> open http://%s:%s and enter Client ID + Access Token (Profile).",
                "127.0.0.1" if host in ("0.0.0.0", "::", "") else host, port)
    if on_ready:
        on_ready(f"http://{'127.0.0.1' if host in ('0.0.0.0', '::', '') else host}:{port}")
    ok = done.wait(timeout)
    time.sleep(1.5)                                             # let the browser receive the success reply
    srv.shutdown()
    srv.server_close()
    return ok
