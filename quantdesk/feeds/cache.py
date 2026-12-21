"""File cache on ``history/market_cache`` (the checkout of the orphan branch ``market-cache``).

    quotes/<source>.json            {id: Quote}
    daily/<source>/<SAFE>.csv       DailySeries
    official/<name>.csv             date,value
    state.json                      per (source,id) last_ok / last_try / fails / breaker_until
    budget.json                     DailyLedger
    deviations/<YYYY-MM-DD>.csv     every comparison of the day
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd

from .consensus import DEV_COLUMNS
from .http import redact
from .schema import DAILY_COLUMNS, Quote, daily_frame, empty_daily


def safe_name(s: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]", "_", s)


class Cache:
    def __init__(self, root: str | Path):
        self.root = Path(root)
        self._state: dict | None = None

    # ------------------------------------------------------------------ quotes
    def read_quotes(self, source: str) -> dict[str, Quote]:
        p = self.root / "quotes" / f"{source}.json"
        if not p.exists():
            return {}
        try:
            return {k: Quote.from_json(v) for k, v in json.loads(p.read_text()).items()}
        except (ValueError, TypeError):
            return {}

    def write_quotes(self, source: str, quotes: dict[str, Quote]) -> None:
        p = self.root / "quotes" / f"{source}.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(redact(json.dumps({k: v.to_json() for k, v in sorted(quotes.items())},
                                       indent=0)))

    def merge_quotes(self, source: str, new: dict[str, Quote]) -> dict[str, Quote]:
        cur = self.read_quotes(source)
        cur.update(new)                     # never overwrite good data with nothing
        self.write_quotes(source, cur)
        return cur

    # ------------------------------------------------------------------ daily
    def _daily_path(self, source: str, id_: str) -> Path:
        return self.root / "daily" / source / f"{safe_name(id_)}.csv"

    def read_daily(self, source: str, id_: str) -> pd.DataFrame:
        p = self._daily_path(source, id_)
        if not p.exists():
            return empty_daily()
        df = pd.read_csv(p, index_col=0, parse_dates=True)
        df["final"] = df["final"].astype(bool)
        return daily_frame(df)

    def write_daily(self, source: str, id_: str, df: pd.DataFrame) -> None:
        p = self._daily_path(source, id_)
        p.parent.mkdir(parents=True, exist_ok=True)
        out = df[DAILY_COLUMNS[1:]].copy()
        out.index.name = "date"
        out.to_csv(p, float_format="%.6g")

    def merge_daily(self, source: str, id_: str, new: pd.DataFrame) -> tuple[pd.DataFrame, bool]:
        """Overlay ``new`` on the cache (new wins, but a final bar is never replaced by a
        non-final one). Returns (merged, refactored) where ``refactored`` means the adjustment
        factor of overlapping bars changed (an ex-date was recorded): a back-fill is due."""
        old = self.read_daily(source, id_)
        if old.empty:
            merged = new
            refactored = False
        else:
            common = old.index.intersection(new.index)
            refactored = False
            if len(common):
                f_old = (old.loc[common, "close_adj"] / old.loc[common, "close_raw"]).dropna()
                f_new = (new.loc[common, "close_adj"] / new.loc[common, "close_raw"]).dropna()
                both = f_old.index.intersection(f_new.index)
                refactored = bool(len(both)) and bool(((f_new[both] / f_old[both] - 1).abs()
                                                       > 1e-4).any())
            keep_final = old.loc[common][old.loc[common, "final"].astype(bool)].index
            new = new.drop(index=[d for d in keep_final if not bool(new.loc[d, "final"])])
            kept = old.drop(index=new.index.intersection(old.index))
            merged = pd.concat([kept, new]).sort_index()
        merged = daily_frame(merged)
        self.write_daily(source, id_, merged)
        return merged, refactored

    # ------------------------------------------------------------------ official
    def read_official(self, name: str) -> pd.Series:
        p = self.root / "official" / f"{safe_name(name)}.csv"
        if not p.exists():
            return pd.Series(dtype=float)
        df = pd.read_csv(p, parse_dates=["date"])
        return pd.Series(df["value"].values, index=pd.DatetimeIndex(df["date"]), dtype=float)

    def write_official(self, name: str, s: pd.Series) -> None:
        p = self.root / "official" / f"{safe_name(name)}.csv"
        p.parent.mkdir(parents=True, exist_ok=True)
        s = s[~s.index.duplicated(keep="last")].sort_index()
        pd.DataFrame({"date": s.index.strftime("%Y-%m-%d"), "value": s.values}).to_csv(
            p, index=False, float_format="%.6g")

    # ------------------------------------------------------------------ state
    @property
    def state(self) -> dict:
        if self._state is None:
            p = self.root / "state.json"
            try:
                self._state = json.loads(p.read_text()) if p.exists() else {}
            except ValueError:
                self._state = {}
            self._state.setdefault("items", {})
            self._state.setdefault("not_on_plan", [])
        return self._state

    def item(self, source: str, id_: str = "*") -> dict:
        return self.state["items"].setdefault(f"{source}:{id_}", {"fails": 0})

    def note_ok(self, source: str, now, id_: str = "*") -> None:
        it = self.item(source, id_)
        it.update(last_ok=pd.Timestamp(now).strftime("%Y-%m-%dT%H:%M:%SZ"), fails=0,
                  breaker_until=None)
        it["last_try"] = it["last_ok"]

    def note_fail(self, source: str, now, err, id_: str = "*", breaker=(3, 6)) -> None:
        it = self.item(source, id_)
        it["last_try"] = pd.Timestamp(now).strftime("%Y-%m-%dT%H:%M:%SZ")
        it["fails"] = int(it.get("fails", 0)) + 1
        it["last_error"] = redact(err)[:200]
        if it["fails"] >= breaker[0]:
            it["breaker_until"] = (pd.Timestamp(now) + pd.Timedelta(hours=breaker[1])
                                   ).strftime("%Y-%m-%dT%H:%M:%SZ")

    def breaker_open(self, source: str, now, id_: str = "*") -> bool:
        until = self.item(source, id_).get("breaker_until")
        return bool(until) and pd.Timestamp(until) > pd.Timestamp(now)

    def last_try_age_min(self, source: str, now, id_: str = "*") -> float | None:
        t = self.item(source, id_).get("last_try")
        return None if not t else (pd.Timestamp(now) - pd.Timestamp(t)).total_seconds() / 60

    def save_state(self) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        (self.root / "state.json").write_text(redact(json.dumps(self.state, indent=1)))

    # ------------------------------------------------------------------ deviations
    def append_deviations(self, date: str, rows: list[dict]) -> None:
        if not rows:
            return
        p = self.root / "deviations" / f"{date}.csv"
        p.parent.mkdir(parents=True, exist_ok=True)
        df = pd.DataFrame(rows)[DEV_COLUMNS]
        df.to_csv(p, mode="a", header=not p.exists(), index=False)

    def read_deviations(self, date: str) -> pd.DataFrame:
        p = self.root / "deviations" / f"{date}.csv"
        if not p.exists():
            return pd.DataFrame(columns=DEV_COLUMNS)
        df = pd.read_csv(p)
        df["ok"] = df["ok"].astype(bool)
        return df

    def is_empty(self) -> bool:
        return not (self.root / "quotes").exists() and not (self.root / "daily").exists()
