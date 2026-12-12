"""Entry point: python main.py [--config config.json]"""
import argparse
import logging
import os
import subprocess
import sys
import time
import traceback
import webbrowser
from pathlib import Path
from urllib.parse import quote


def _ensure_venv():
    """Re-run main.py using the project's venv interpreter if invoked outside a venv."""
    if getattr(sys, "frozen", False) or os.environ.get("TREEMURTI_IN_VENV") == "1":
        return
    if sys.prefix != sys.base_prefix:
        return
    venv_py = Path(__file__).resolve().parent / ("venv/Scripts/python.exe" if os.name == "nt" else "venv/bin/python")
    if not venv_py.is_file():
        return
    env = os.environ.copy()
    env["TREEMURTI_IN_VENV"] = "1"
    try:
        rc = subprocess.call([str(venv_py), str(Path(__file__).resolve()), *sys.argv[1:]], env=env)
    except KeyboardInterrupt:
        rc = 130
    sys.exit(rc)


if __name__ == "__main__":
    _ensure_venv()

from algo.backtest import run_backtest
from algo.broker import AuthError, DhanBroker
from algo.config import load_config
from algo.dashboard import Dashboard
from algo.indicators import BACKTEST_STRATEGIES
from algo.manager import SymbolManager
from algo.notifier import Notifier


def setup_logging(cfg):
    base = Path(cfg["_base_dir"])
    (base / "logs").mkdir(exist_ok=True)
    log = logging.getLogger(cfg["strategy_name"])
    log.setLevel(logging.INFO)
    fmt = logging.Formatter("%(asctime)s | %(levelname)-7s | %(message)s")
    fh = logging.FileHandler(base / "logs" / f"{cfg['strategy_name']}.log", encoding="utf-8")
    sh = logging.StreamHandler(sys.stdout)
    for h in (fh, sh):
        h.setFormatter(fmt)
        log.addHandler(h)
    return log


def open_dashboard(url, browser_mode="vscode"):
    """Open the dashboard in VS Code's Simple Browser or in the system browser."""
    mode = str(browser_mode).lower()
    in_vscode = (
        os.environ.get("TERM_PROGRAM") == "vscode"
        or bool(os.environ.get("VSCODE_IPC_HOOK_CLI"))
        or bool(os.environ.get("VSCODE_PID"))
    )

    if mode in ("vscode", "auto") and (mode == "vscode" or in_vscode):
        code_uri = f"vscode://vscode.simpleBrowser.open?url={quote(url, safe='')}"
        code_cmd = os.environ.get("VSCODE_CLI") or "code"
        try:
            subprocess.Popen(
                [code_cmd, "--open-url", code_uri],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return
        except Exception:  # Fall back to the system browser if the code CLI is unavailable.
            pass

    try:
        webbrowser.open(url)
    except Exception:
        pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=None)
    ap.add_argument("--dashboard", action="store_true",
                    help="Run dashboard + option chain only and keep running even when market is closed")
    ap.add_argument("--no-browser", action="store_true",
                    help="Do not auto-open the dashboard URL in the default browser")
    ap.add_argument("--backtest", action="store_true",
                    help="Run historical backtest and print summary without starting live trading")
    ap.add_argument("--symbol", default=None, help="Symbol for --backtest (default: config instrument.symbol)")
    ap.add_argument("--strategy", default="supertrend_macd", choices=list(BACKTEST_STRATEGIES),
                    help="Strategy for --backtest (default: supertrend_macd)")
    ap.add_argument("--days", type=int, default=15, help="Lookback days (1-90) for --backtest")
    ap.add_argument("--tf", type=int, default=None, help="Candle timeframe minutes for --backtest")
    args = ap.parse_args()
    cfg = load_config(args.config)
    log = setup_logging(cfg)
    paper = bool(cfg["paper_mode"])
    notifier = Notifier(cfg, log, tag="[PAPER]" if paper else "[LIVE]")
    log.info("=== %s starting | mode=%s ===", cfg["strategy_name"], "PAPER" if paper else "LIVE")
    try:
        def init_brokers(cfg):
            brokers = {}
            for a in cfg["accounts"]:
                if not a.get("enabled", True):
                    continue
                if "YOUR_" in a["client_id"] or "YOUR_" in a["access_token"]:
                    log.error("[%s] placeholder credentials in config.json - skipped", a["name"])
                    continue
                try:
                    b = DhanBroker(a, cfg, paper, log)
                    b.validate()
                    brokers[a["name"]] = b
                except AuthError as e:
                    log.error("%s", e)
                    notifier.send(f"AUTH FAILED for account '{a['name']}': {e}")
                except Exception as e:  # noqa
                    log.error("[%s] init failed: %s\n%s", a["name"], e, traceback.format_exc())
                    notifier.send(f"Init failed for '{a['name']}': {e}")
            return brokers

        brokers = init_brokers(cfg)
        if not brokers and not args.backtest:
            # No usable Dhan account: instead of exiting, open the Profile page so the user can enter Client ID + token.
            from algo.setup_server import wait_for_credentials
            cfg_path = args.config or (Path(cfg["_base_dir"]) / "config.json")
            bmode0 = str(cfg.get("dashboard", {}).get("browser", "vscode")).lower()
            if wait_for_credentials(cfg, log, cfg_path, paper=paper,
                                    on_ready=None if args.no_browser else (lambda u: open_dashboard(u, bmode0))):
                cfg = load_config(args.config)
                brokers = init_brokers(cfg)
        if not brokers:
            log.error("No usable account. Exiting.")
            notifier.send("No usable Dhan account (check token / config.json). Algo NOT running.")
            sys.exit(1)

        # One independent engine per symbol. Paper and live use separate state files so a simulated position
        # can never be "recovered" as a real one (or vice versa). The primary instrument keeps the old file names.
        mgr = SymbolManager(cfg, brokers, log, paper, start_engines=not (args.dashboard or args.backtest))
        if args.backtest:
            sym = (args.symbol or cfg["instrument"]["symbol"]).upper()
            eng = mgr.ensure(sym, start=False)
            res = run_backtest(eng, {"days": args.days, "tf": args.tf, "strategy": args.strategy})
            if not res.get("ok"):
                log.error("Backtest failed: %s", res.get("error"))
                sys.exit(1)
            s = res["summary"]
            log.info("BACKTEST [%s] %s (%sm) %s..%s | candles=%s | trades=%s wins=%s (%.1f%%) | gross=%s charges=%s net=%s maxDD=%s PF=%s",
                     res["strategy_label"], res["symbol"], res["tf"], res["from_date"], res["to_date"], res["candles"],
                     s["trades"], s["wins"], s["win_rate"], s["gross_pnl"], s["charges"],
                     s["net_pnl"], s["max_drawdown"], s["profit_factor"])
            return
        primary = mgr.ensure(cfg["instrument"]["symbol"])
        mgr.apply_selection()                      # engines for every other ticked symbol (paper-traded)
        dash = Dashboard(primary, cfg, log, mgr)
        dash_ok = dash.start()
        if args.dashboard and not dash_ok:
            log.error("Dashboard did not start. Exiting.")
            sys.exit(1)
        if dash_ok:
            bmode = str(cfg.get("dashboard", {}).get("browser", "vscode")).lower()
            if not args.no_browser and (args.dashboard or sys.stdout.isatty()):
                open_dashboard(dash.url, bmode)
            if sys.stdout.isatty():
                print(f"Dashboard running at \033[93;1m{dash.url}\033[0m", flush=True)
            else:
                print(f"Dashboard running at {dash.url}", flush=True)
        started_at = time.time()
        mgr.run_forever(keep_alive=args.dashboard)
        if not args.dashboard and dash_ok and sys.stdout.isatty() and (time.time() - started_at) < 10:
            log.info("All configured markets are closed. Dashboard running at %s (press Ctrl+C to exit).", dash.url)
            mgr.run_forever(keep_alive=True)
    except KeyboardInterrupt:
        log.warning("Interrupted by user. Open positions (if any) remain in positions.json - check broker.")
    except Exception as e:  # noqa
        log.error("FATAL: %s\n%s", e, traceback.format_exc())
        notifier.send(f"FATAL error: {e}")
        sys.exit(2)


if __name__ == "__main__":
    main()
