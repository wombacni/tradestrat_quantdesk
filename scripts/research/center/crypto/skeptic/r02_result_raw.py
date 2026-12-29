# ruff: noqa: E501
"""Skeptic, crypto-r02, result of step 1: every case and its week four weeks later once more from the raw zips, with own code (nothing of newperp/ is used), 2021 to 2024 only.

    python r02_result_raw.py <scratch folder>     writes own.pkl there and prints how far the figures lie from step1_cases.csv
"""
import io
import os
import pickle
import re
import sys
import zipfile
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

STORE = Path(os.environ["QUANTDESK_STORE"])
RAW, PLAN = STORE / "ext/crypto_archive/raw/data/futures/um/monthly", STORE / "ext/crypto_archive/plan"
SPOT = STORE / "ext/crypto_archive/raw/data/spot/monthly/klines"
BOOK = STORE / "ext/crypto_archive/reduced/data/futures/um/daily/bookDepth"
ROOT = Path(__file__).resolve().parents[5]
H, D = pd.Timedelta(hours=1), pd.Timedelta(days=1)
COLS = ["open_time", "open", "high", "low", "close", "volume", "close_time", "quote", "count", "buy", "buy_quote", "ignore"]


LAST = "2024-12"                                                                               # last month that may be opened; r02_read_raw.py, after the ordered read, sets 2026-11


def zipped(path: Path) -> pd.DataFrame | None:
    y = re.search(r"-(\d{4}-\d{2})\.zip$", path.name)
    assert y and y[1] <= LAST, f"{path.name}: not opened"
    if not path.exists():
        return None
    with zipfile.ZipFile(path) as z:
        b = z.read(z.namelist()[0])
    head = not b[:1].isdigit()
    return pd.read_csv(io.BytesIO(b), header=0 if head else None)


@lru_cache(maxsize=1500)
def bars(sym: str, iv: str, month: str) -> pd.DataFrame | None:
    f = zipped(RAW / f"klines/{sym}/{iv}/{sym}-{iv}-{month}.zip")
    if f is None:
        return None
    f.columns = COLS
    f = f[f.volume > 0]
    f.index = pd.to_datetime(f.open_time, unit="ms") + pd.Timedelta({"1h": "1h", "5m": "5min", "1d": "1D"}[iv])
    return f[["high", "close", "volume", "quote", "buy", "buy_quote"]].astype(float)


def span(sym: str, iv: str, a, b) -> pd.DataFrame:
    """Bars that end after a and at b at the latest."""
    got = [x for m in pd.period_range(a, b, freq="M") if str(m) <= LAST and (x := bars(sym, iv, str(m))) is not None]
    if not got:
        return pd.DataFrame(columns=["high", "close", "volume", "quote", "buy", "buy_quote"], index=pd.DatetimeIndex([]), dtype=float)
    f = pd.concat(got)
    return f[(f.index > a) & (f.index <= b)]


@lru_cache(maxsize=1500)
def rates(sym: str, month: str) -> pd.Series | None:
    f = zipped(RAW / f"fundingRate/{sym}/{sym}-fundingRate-{month}.zip")
    return None if f is None else pd.Series(f.last_funding_rate.to_numpy(float), pd.to_datetime(f.calc_time, unit="ms").dt.floor("h"))


def paid(sym: str, a, b, entry: float, close: pd.Series) -> pd.Series:
    """Rate x last hourly close at the stamp / entry, for stamps after a and at b at the latest."""
    got = [x for m in pd.period_range(a, b, freq="M") if (x := rates(sym, str(m))) is not None]
    if not got:
        return pd.Series(dtype=float)
    r = pd.concat(got)
    r = r[(r.index > a) & (r.index <= b)]
    return r * close.asof(r.index).to_numpy() / entry if len(r) else r


def spread(sym: str, end) -> float:
    f = span(sym, "5m", end - H, end)
    s = f[(f.buy > 0) & (f.volume - f.buy > 1e-9 * f.volume)]
    return max(float(((s.buy_quote / s.buy - (s.quote - s.buy_quote) / (s.volume - s.buy)) / 2 / s.close).mean()), 1e-4) if len(s) else 1e-3


def impact(sym: str, end, side: int) -> float:
    f = BOOK / sym / f"{sym}-bookDepth-{(end - pd.Timedelta(seconds=1)):%Y-%m-%d}.parquet"
    usd = 48000.0
    if f.exists():
        d = pd.read_parquet(f)
        d = d[(d.percentage == side) & (d.bar_end <= end) & (d.bar_end > end - pd.Timedelta(minutes=1))]
        usd = float(d.notional.iloc[-1]) if len(d) else usd
    return 0.01 * 2500 / (2 * usd)


def spot(sym: str, a, b) -> pd.DataFrame | None:
    s = sym.removeprefix("1000")
    got = []
    for m in pd.period_range(a, b, freq="M"):
        f = zipped(SPOT / f"{s}/5m/{s}-5m-{m}.zip")
        if f is not None:
            f.columns = COLS
            f.index = pd.to_datetime(f.open_time.where(f.open_time < 10**14, f.open_time // 1000), unit="ms") + pd.Timedelta(minutes=5)
            got.append(f[f.volume > 0][["high", "close"]].astype(float) * (1000 if s != sym else 1))
    if not got:
        return None
    f = pd.concat(got)
    f = f[(f.index > a) & (f.index <= b)]
    return f if len(f) else None


def daily() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Dollars by day and days with trades so far, for every contract the plan allows, from the daily files."""
    import yaml
    no = set(yaml.safe_load((ROOT / "config/research/crypto_base.yaml").read_text())["identity"]["not_a_coin"])
    u = pd.read_csv(PLAN / "universe.csv", keep_default_na=False)
    u = u[(u.market == "um") & (u.excluded == "") & ~u.base.isin(no) & ~u.symbol.str.contains("SETTLED") & (u["first"] < "2025")]
    out = {}
    for s in sorted(u.symbol):
        q = [x.quote for f in sorted((RAW / f"klines/{s}/1d").glob("*.zip")) if f.stem[-7:-3] <= "2024" and (x := bars.__wrapped__(s, "1d", f.stem[-7:])) is not None]
        if q:
            x = pd.concat(q)
            out[s] = pd.Series(x.to_numpy(), x.index - D)
    q = pd.DataFrame(out).reindex(pd.date_range("2020-01-01", "2024-12-31"))
    return q, q.notna().cumsum()


def ten(q, age, day, sym) -> list[str]:
    w = q.loc[day - 30 * D : day - D]
    ok = w.notna().all() & (age.loc[day - D] >= 60)
    ok[sym] = False
    return w.loc[:, ok].median().sort_values(ascending=False, kind="stable").index[:10].tolist()


def case(sym: str, day, basket: list[str], costs: bool = True) -> dict:
    a, b = day + H, day + 7 * D + H
    h = span(sym, "1h", a - 3 * D, b)
    entry = float(h.close.asof(a))
    pay = paid(sym, a, b, entry, h.close)
    f = span(sym, "5m", a, b)
    start = f.index - pd.Timedelta(minutes=5)
    got = pd.Series(0.0, [a]).add(pay.cumsum(), fill_value=0) if len(pay) else pd.Series(0.0, [a])
    so_far = got.sort_index().replace(0.0, np.nan).ffill().fillna(0.0).asof(start).to_numpy() if len(got) > 1 else np.zeros(len(f))
    level = entry * (2 + so_far) / 1.05
    hit = np.flatnonzero(f.high.to_numpy() >= level)
    out = {"sym": sym, "day": day, "entry": entry, "forced": None, "ten": basket}
    if len(hit):
        at = f.index[hit[0]]
        out |= {"forced": at, "level": level[hit[0]], "high": f.high.iloc[hit[0]], "bar_close": f.close.iloc[hit[0]], "bars above": int((f.high.to_numpy()[hit[0]:] >= level[hit[0]:]).sum()),
                "closes above": int((f.close.to_numpy() >= level).sum()), "so far": so_far[hit[0]], "top": f.high.max() / entry}
        sell, price, fund = at + pd.Timedelta(minutes=5), -1.0, 0.0
    else:
        sell, price, fund = b, 1 - float(h.close.asof(b)) / entry, float(pay.sum())
    legs, lf = {}, 0.0
    for s in basket:
        x = span(s, "1h", a - 5 * D, b)
        e = float(x.close.asof(a))
        z = float(span(s, "5m", sell - D, sell).close.asof(sell)) if len(hit) else float(x.close.asof(b))
        legs[s] = z / e - 1
        p = paid(s, a, sell, e, x.close)
        lf -= float(p.sum()) / 10
    out |= {"short": price, "legs": legs, "long": float(np.mean(list(legs.values()))), "funding": fund + lf, "short funding": fund, "stamps": len(pay)}
    if costs:
        px = 0.0 if len(hit) else 1 - price
        last = b if len(hit) or not len(h) else max(h.index[-1], a)
        c = 5e-4 * (1 + px) + spread(sym, a) + impact(sym, a, -1) + 6e-4 * (2 + out["long"])
        if px:
            c += px * (spread(sym, last) * (2 if last < b else 1) + impact(sym, last, 1))
        out["cost"] = c
    out["before"] = out["short"] + out["long"] + out["funding"]
    return out


def main() -> None:
    T = pd.read_csv(STORE / "nl_results/center/crypto/newperp/step1_cases.csv", parse_dates=["decision"])
    q, age = daily()
    own, later = [], []
    for r in T.itertuples():
        own.append(case(r.contract, r.decision, ten(q, age, r.decision, r.contract)))
        d = r.decision + 28 * D
        if np.isfinite(r[13]):
            later.append(case(r.contract, d, ten(q, age, d, r.contract), costs=False))
        else:
            later.append(None)
    with open(Path(sys.argv[1]) / "own.pkl", "wb") as f:
        pickle.dump((own, later), f)
    o = pd.DataFrame([{"net": x["before"] - x["cost"], "before costs": x["before"], "price of the short": x["short"], "price of the ten": x["long"], "funding": x["funding"], "costs": -x["cost"], "forced": x["forced"] is not None} for x in own])
    o["four weeks later, before costs"] = [np.nan if x is None else x["before"] for x in later]
    for c in ("net", "before costs", "price of the short", "price of the ten", "funding", "costs", "four weeks later, before costs"):
        d = (o[c] - T[c]).abs()
        print(f"{c:34s} greatest difference {d.max():.2e}, over 1 bp {int((d > 1e-4).sum())}, mean here {o[c].mean():+.4%}, there {T[c].mean():+.4%}", T.contract[d > 1e-4].tolist()[:8])
    print("forced here", int(o.forced.sum()), "there", int((T["ended by"] == "forced").sum()), "same cases", bool((o.forced == (T["ended by"] == "forced")).all()))
    m = o["four weeks later, before costs"].notna()
    print(f"D1 {o.net.mean():+.4%}, D2 {(o['before costs'] - o['four weeks later, before costs'])[m].mean():+.4%} over {int(m.sum())}")


if __name__ == "__main__":
    main()
