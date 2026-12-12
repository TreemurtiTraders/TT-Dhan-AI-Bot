"""Paper-trading helpers: adverse slippage, F&O option charges, CSV trade journal.

Only used when paper_mode is true. Charge rates live in config.json -> "paper" so you can
update them without touching code (STT / exchange rates change; verify on Dhan's brokerage calculator).
"""
import csv
import threading
from pathlib import Path

_JLOCK = threading.Lock()

JOURNAL_COLS = ["date", "account", "symbol", "direction", "qty", "entry_time", "exit_time",
                "entry", "exit", "gross_pnl", "charges", "net_pnl", "reason", "strategy", "remark"]


def tick(x):
    return round(round(x * 20) / 20, 2)


def slipped(price, side, pct):
    """Adverse fill: BUY fills higher, SELL fills lower (min one tick)."""
    if not pct:
        return price
    f = 1 + pct / 100.0 if side == "BUY" else 1 - pct / 100.0
    return max(0.05, tick(price * f))


def charges(side, price, qty, n_orders, pc):
    """Total statutory + broker charges for one option leg (BUY or SELL) in rupees."""
    if not pc.get("apply_charges", True):
        return 0.0
    turnover = price * qty
    brokerage = pc["brokerage_per_order"] * n_orders
    txn = turnover * pc["exchange_txn_pct"] / 100.0
    sebi = turnover * pc["sebi_per_crore"] / 1e7
    stt = turnover * pc["stt_sell_pct"] / 100.0 if side == "SELL" else 0.0
    stamp = turnover * pc["stamp_buy_pct"] / 100.0 if side == "BUY" else 0.0
    gst = (brokerage + txn + sebi) * pc["gst_pct"] / 100.0
    return round(brokerage + txn + sebi + stt + stamp + gst, 2)


def append_trade(path, row):
    """Append one closed trade to the CSV journal (creates the file + header on first use)."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with _JLOCK:                      # several symbol engines may close trades at the same moment
        new = not p.exists()
        if not new:                   # old journal without strategy/remark columns -> upgrade header in place
            with open(p, newline="", encoding="utf-8") as f:
                rd = csv.DictReader(f)
                cur, old = rd.fieldnames or [], list(rd)
            if cur != JOURNAL_COLS:
                with open(p, "w", newline="", encoding="utf-8") as f:
                    w = csv.DictWriter(f, fieldnames=JOURNAL_COLS)
                    w.writeheader()
                    for r in old:
                        w.writerow({k: r.get(k, "") for k in JOURNAL_COLS})
        with open(p, "a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=JOURNAL_COLS)
            if new:
                w.writeheader()
            w.writerow({k: row.get(k, "") for k in JOURNAL_COLS})
