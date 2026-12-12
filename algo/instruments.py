"""Resolve option contracts (security_id, lot size, expiry) from Dhan's scrip master.
The (large) master file is downloaded and parsed once per day and shared by all symbols."""
import datetime as dt
import threading
import time
from pathlib import Path

import pandas as pd
import requests

URL = "https://images.dhan.co/api-data/api-scrip-master.csv"
DOWNLOAD_ATTEMPTS = 3
COLS = ["SEM_EXM_EXCH_ID", "SEM_INSTRUMENT_NAME", "SEM_SMST_SECURITY_ID", "SEM_TRADING_SYMBOL",
        "SEM_LOT_UNITS", "SEM_EXPIRY_DATE", "SEM_STRIKE_PRICE", "SEM_OPTION_TYPE"]
_LOCK = threading.Lock()
_CACHE = {"day": None, "df": None}


def _download_master(path, log):
    temp_path = path.with_name(path.name + ".part")
    for attempt in range(1, DOWNLOAD_ATTEMPTS + 1):
        try:
            with requests.get(URL, timeout=90, stream=True) as response:
                response.raise_for_status()
                with temp_path.open("wb") as f:
                    for chunk in response.iter_content(chunk_size=1024 * 1024):
                        if chunk:
                            f.write(chunk)
            temp_path.replace(path)
            return
        except requests.HTTPError as e:
            status = e.response.status_code if e.response is not None else None
            if status is not None and 400 <= status < 500 and status not in (408, 429):
                raise
            error = e
        except requests.RequestException as e:
            error = e
        finally:
            temp_path.unlink(missing_ok=True)

        if attempt == DOWNLOAD_ATTEMPTS:
            raise error
        log.warning("Scrip master download failed (%d/%d): %s; retrying",
                    attempt, DOWNLOAD_ATTEMPTS, error)
        time.sleep(2 ** (attempt - 1))


def _master(data_dir, log):
    with _LOCK:
        today = dt.date.today().strftime("%Y%m%d")
        if _CACHE["day"] == today and _CACHE["df"] is not None:
            return _CACHE["df"]
        d = Path(data_dir)
        path = d / f"scrip_master_{today}.csv"
        if not path.exists():
            log.info("Downloading Dhan scrip master ...")
            _download_master(path, log)
            for old in d.glob("scrip_master_*.csv"):
                if old != path:
                    old.unlink(missing_ok=True)
        df = pd.read_csv(path, low_memory=False, usecols=lambda c: c in COLS)
        df = df[df["SEM_INSTRUMENT_NAME"].isin(["OPTIDX", "OPTFUT", "FUTCOM"])].copy()
        df["expiry"] = pd.to_datetime(df["SEM_EXPIRY_DATE"], errors="coerce").dt.date
        _CACHE["day"], _CACHE["df"] = today, df.dropna(subset=["expiry"])
        return _CACHE["df"]


class InstrumentResolver:
    def __init__(self, data_dir, symbol, log, exchange="NSE"):
        self.dir, self.symbol, self.log, self.exchange = Path(data_dir), symbol, log, exchange
        self.df = None
        self.fut_df = None

    def load(self):
        m = _master(self.dir, self.log)
        sub = m[(m["SEM_EXM_EXCH_ID"] == self.exchange)
                & m["SEM_TRADING_SYMBOL"].astype(str).str.startswith(self.symbol + "-")]
        self.df = sub[sub["SEM_INSTRUMENT_NAME"].isin(["OPTIDX", "OPTFUT"])].copy()
        self.fut_df = sub[sub["SEM_INSTRUMENT_NAME"] == "FUTCOM"].sort_values("expiry").copy()
        self.log.info("Scrip master loaded: %d %s option contracts (%s)", len(self.df), self.symbol, self.exchange)

    def nearest_future(self, today=None, for_expiry=None):
        """Return nearest active FUTCOM contract (matching `for_expiry` when given) for commodity underlyings."""
        if getattr(self, "fut_df", None) is None or self.fut_df.empty:
            return None
        today = today or dt.date.today()
        fut = self.fut_df[self.fut_df["expiry"] >= today]
        if fut.empty:
            return None
        if for_expiry is not None:
            target = dt.date.fromisoformat(str(for_expiry)[:10])
            matched = fut[fut["expiry"] >= target]
            if not matched.empty:
                fut = matched
        row = fut.iloc[0]
        return {"security_id": str(int(row["SEM_SMST_SECURITY_ID"])),
                "symbol": str(row["SEM_TRADING_SYMBOL"]),
                "expiry": str(row["expiry"])}

    def nearest_expiry(self, today=None):
        today = today or dt.date.today()
        exps = sorted(e for e in self.df["expiry"].unique() if e >= today)
        return exps[0] if exps else None

    def find(self, strike, opt_type, today=None):
        exp = self.nearest_expiry(today)
        if exp is None:
            return None
        d = self.df
        sel = d[(d["expiry"] == exp) & (d["SEM_OPTION_TYPE"] == opt_type)
                & ((d["SEM_STRIKE_PRICE"] - float(strike)).abs() < 0.5)]
        if sel.empty:
            return None
        row = sel.iloc[0]
        return {"security_id": str(int(row["SEM_SMST_SECURITY_ID"])),
                "symbol": str(row["SEM_TRADING_SYMBOL"]),
                "lot_size": int(row["SEM_LOT_UNITS"]),
                "expiry": str(exp), "strike": float(strike), "option_type": opt_type}
