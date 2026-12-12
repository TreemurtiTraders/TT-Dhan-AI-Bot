"""Telegram alerts (never raises)."""
import requests


class Notifier:
    def __init__(self, cfg, log, tag=""):
        t = cfg["telegram"]
        self.enabled = bool(t.get("enabled")) and "PUT_" not in str(t.get("bot_token", ""))
        self.token, self.chat = t.get("bot_token"), t.get("chat_id")
        self.log, self.tag = log, tag

    def send(self, text):
        msg = f"{self.tag} {text}".strip()
        if not self.enabled:
            return
        if len(msg) > 4000:
            msg = msg[:3997] + "..."
        try:
            r = requests.post(f"https://api.telegram.org/bot{self.token}/sendMessage",
                              json={"chat_id": self.chat, "text": msg}, timeout=10)
            if r.status_code != 200:
                self.log.warning("Telegram HTTP %s: %s", r.status_code, r.text[:200])
        except Exception as e:  # noqa
            self.log.warning("Telegram send failed: %s", e)


def format_position_report(ov, time_label):
    """Format all open positions + P&L totals as a readable Telegram message."""
    tot = ov.get("totals") or {}
    positions = [p for row in (ov.get("symbols") or []) for p in (row.get("positions") or [])]
    title = "OPEN POSITIONS" if positions else "POSITION SUMMARY"
    lines = [
        f"{title} ({time_label} IST)",
        f"Net: {tot.get('net', 0):+,.2f} | Realized: {tot.get('realized', 0):+,.2f} | Unrealized: {tot.get('unrealized', 0):+,.2f}",
        f"Open: {len(positions)} | Closed Trades: {tot.get('trades', 0)}",
    ]
    if not positions:
        lines.append("No open positions.")
        return "\n".join(lines)
    for idx, p in enumerate(positions, 1):
        ltp = "-" if p.get("ltp") is None else f"{float(p['ltp']):.2f}"
        sl = "-" if p.get("sl_price") is None else f"{float(p['sl_price']):.2f}"
        tgt = "-" if p.get("target_price") is None else f"{float(p['target_price']):.2f}"
        lines.append(
            f"\n{idx}. {p.get('symbol_key', '')} | {p.get('symbol', '')} ({p.get('direction', '')} {p.get('qty', 0)}/{p.get('lots', 0)}L)"
            f"\n   Entry: {float(p.get('entry_price') or 0):.2f} | LTP: {ltp} | P&L: {float(p.get('unrealized') or 0):+,.2f}"
            f"\n   SL: {sl} | Target: {tgt} | [{p.get('account', '')}]"
        )
    return "\n".join(lines)
