"""positions.json persistence (atomic writes) for restart recovery."""
import datetime as dt
import json
import os
from pathlib import Path


class StateStore:
    def __init__(self, path, strategy_name, log):
        self.path, self.log = Path(path), log
        self.data = {"strategy": strategy_name, "date": None, "accounts": {}}

    def load(self):
        if self.path.exists():
            try:
                self.data = json.loads(self.path.read_text(encoding="utf-8"))
            except Exception as e:  # noqa
                self.log.error("positions.json unreadable (%s) - starting empty", e)
        return self.data

    def save(self):
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data, indent=2, default=str), encoding="utf-8")
        os.replace(tmp, self.path)

    def acct(self, name):
        return self.data["accounts"].setdefault(
            name, {"position": None, "blocked_signal": None, "realized_pnl": 0.0, "trades": [], "orders": []})

    def new_day(self, today):
        """Reset daily P&L/trades on a new date; back up prior day state and keep any open position."""
        prev = self.data.get("date")
        if prev != today:
            if prev and any(a.get("trades") or a.get("position") for a in self.data.get("accounts", {}).values()):
                try:
                    bdir = self.path.parent / "backups"
                    bdir.mkdir(parents=True, exist_ok=True)
                    (bdir / f"{self.path.stem}_{prev}.json").write_text(
                        json.dumps(self.data, indent=2, default=str), encoding="utf-8")
                except Exception as e:  # noqa
                    self.log.warning("state backup failed: %s", e)
            for a in self.data["accounts"].values():
                a["realized_pnl"], a["trades"], a["blocked_signal"], a["orders"] = 0.0, [], None, []
            self.data["date"] = today
            self.save()

    @staticmethod
    def stamp():
        return dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
