"""Databento raw files -> the prepared minute panel that ``quantdesk/minute_store.py`` reads.

    python scripts/data/databento_prepare.py             # everything that is in raw/
    python scripts/data/databento_prepare.py --only SPY,META

Input (never changed): ``$QUANTDESK_STORE/ext/databento/raw/{etf,ndx}_{1m,stat}/*.csv.zst``. Output
beside it: ``bars/<TICKER>.parquet`` (raw prices, raw volume, split factor, session code, segment),
``crosses.parquet``, ``sessions.parquet``, ``events.parquet``, ``coverage.parquet``,
``checks/*.csv`` and ``QUALITY.md``. Nothing here is ever committed (licence: internal use). No
network access.

Splits come from the daily store: ``close_raw / close`` steps on every split, dividend and
spin-off. A step is a split only if it equals a simple share ratio (``RATIOS``) to within 0.05%;
every one is then checked against the raw minute prices, and one that the raw prices do not show is
reported, not applied. Other steps above 5% are distributions (spin-offs, special dividends):
listed, not applied."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.csv as pacsv

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from quantdesk import store as store_mod  # noqa: E402
from quantdesk.minute_store import base_dir  # noqa: E402

START, END = pd.Timestamp("2018-05-01"), pd.Timestamp("2026-12-22")
FUNDS = ("SPY", "QQQ", "IWM", "DIA")
RATIOS = sorted(
    {float(n) for n in range(2, 51)} | {1.5, 1.25, 4 / 3, 2.5} | {1 / n for n in range(2, 51)}
)
TOL = 5e-4
DISTRIBUTION = 0.05
YAML = "config/ticker_changes.yaml"

# label -> [(symbol on the tape, first day, first day no longer, source)]; a label that is not here
# is its own symbol over the whole period, cut by CUTS.
SERIES: dict[str, list[tuple]] = {
    "META": [("FB", None, "2022-06-09", YAML), ("META", "2022-06-09", None, YAML)],
    "WTW": [("WLTW", None, "2022-01-10", YAML), ("WTW", "2022-01-10", None, YAML)],
    "GEN": [
        ("SYMC", None, "2019-11-05", YAML),
        ("NLOK", "2019-11-05", "2022-11-08", YAML),
        ("GEN", "2022-11-08", None, YAML),
    ],
    "BKR": [("BHGE", None, "2019-10-18", YAML), ("BKR", "2019-10-18", None, YAML)],
    "FISV": [
        ("FISV", None, "2023-06-07", YAML),
        ("FI", "2023-06-07", "2025-11-11", YAML),
        ("FISV", "2025-11-11", None, YAML),
    ],
    "TCOM": [
        ("CTRP", None, "2019-11-05", "Ctrip 6-K, exhibit 99.1 (SEC 0001193125-19-274119)"),
        ("TCOM", "2019-11-05", None, "same"),
    ],
}
# label -> (first day kept, first day no longer kept, reason)
CUTS: dict[str, tuple] = {
    "ANSS": (None, "2025-07-17", "Ansys, last session 2025-07-16; another company from Nov 2026"),
    "AXON": (
        "2021-01-26",
        None,
        "before: Axovant Sciences (to Feb 2019), then nothing; Axon traded as AAXN, which was not "
        "bought (Axon press release 2021-01-25)",
    ),
    "CA": (
        None,
        "2018-11-05",
        "CA Technologies, last session 2018-11-02; the symbol is a fund later",
    ),
    "LIN": ("2018-10-31", None, "before: Praxair traded as PX (config/ticker_changes.yaml)"),
    "SPCX": ("2026-06-12", None, "SpaceX, first session 2026-06-12; a fund used the symbol before"),
}
_FOX = "21st Century Fox to 2019-03-18, new Fox Corporation from its first regular session"
# label -> (first day of another company under the same label, note)
NEW_COMPANY: dict[str, tuple] = {"FOX": ("2019-03-19", _FOX), "FOXA": ("2019-03-19", _FOX)}
# nights on which the daily store's step is a split and a distribution together:
# (label, date) -> (split ratio, source)
COMBINED = {
    ("HON", "2026-06-29"): (
        0.5,
        "Honeywell press release, June 2026: 1-for-2 reverse split right after the aerospace "
        "spin-off (1 HONA per 2 HON); the store's step 0.9535 is both together",
    )
}
# Listing on the exchange of the data: label -> [(first day, first day no longer)]; default: always.
# QQQ is listed on Nasdaq, its data is from Arca. The dates of the others come from the data: from
# that day on (or up to it) there is a full-size closing cross on every session and it equals the
# official close of the daily store; on the other side it is absent or a few hundred shares.
LISTED: dict[str, list[tuple]] = {
    "QQQ": [],
    "AEP": [("2020-10-01", None)],
    "AZN": [("2020-09-25", "2026-02-02")],
    "BKR": [("2021-12-08", None)],
    "CCEP": [("2021-09-13", None)],
    "DASH": [("2023-09-27", None)],
    "EXC": [("2019-09-25", None)],
    "FISV": [(None, "2023-06-07"), ("2025-11-11", None)],
    "HON": [("2021-05-11", None)],
    "KDP": [("2020-09-21", None)],
    "KHC": [(None, "2026-09-14")],
    "LIN": [("2023-11-07", None)],
    "PANW": [("2021-10-25", None)],
    "PLTR": [("2024-11-26", None)],
    "ROP": [("2023-07-06", None)],
    "SHOP": [("2025-03-31", None)],
    "TER": [("2018-11-27", None)],
    "TRI": [("2025-02-25", None)],
    "UAL": [("2018-09-07", None)],
    "WMT": [("2025-12-09", None)],
}


# ----------------------------------------------------------------------------- pure parts (tested)
def to_new_york(ts: pd.Series) -> pd.Series:
    return ts.dt.tz_convert("America/New_York").dt.tz_localize(None).astype("datetime64[ns]")


def make_sessions(days: pd.DatetimeIndex) -> pd.DataFrame:
    days = pd.DatetimeIndex(days).normalize()
    early = days.isin(sorted(store_mod.us_early_closes(sorted(set(days.year)))))
    minutes = np.where(early, 210, 390)
    op = days + pd.Timedelta(hours=9, minutes=30)
    return pd.DataFrame(
        {
            "date": days,
            "open": op,
            "close": op + pd.to_timedelta(minutes, unit="min"),
            "early_close": early,
            "minutes": minutes,
        }
    )


def add_session(bars: pd.DataFrame, cal: pd.DataFrame) -> pd.DataFrame:
    """Session code 0 pre, 1 regular, 2 post; bars on days without a session are dropped."""
    day = bars["ts"].dt.normalize()
    c = cal.set_index("date")
    keep = day.isin(c.index)
    bars, day = bars[keep].copy(), day[keep]
    op, cl = day.map(c["open"]), day.map(c["close"])
    bars["session"] = np.where(bars["ts"] < op, 0, np.where(bars["ts"] < cl, 1, 2)).astype("int8")
    return bars


def split_factor(days: pd.Series, splits: pd.DataFrame) -> np.ndarray:
    """Product of the ratios of all splits with an ex-date AFTER the day."""
    f = np.ones(len(days))
    for d, r in splits[["date", "factor"]].itertuples(index=False):
        f = np.where(days < d, f * r, f)
    return f


def find_steps(close: pd.Series, close_raw: pd.Series) -> pd.DataFrame:
    """Steps of the daily store's raw/adjusted ratio: ``date factor kind``."""
    r = (close_raw / close).dropna()
    st = (r.shift(1) / r).dropna()
    rows = []
    for d, v in st.items():
        near = min(RATIOS, key=lambda x: abs(v / x - 1))
        if abs(v / near - 1) < TOL:
            rows.append((d, near, "split"))
        elif abs(v - 1) > DISTRIBUTION:
            rows.append((d, float(v), "distribution"))
    return pd.DataFrame(rows, columns=["date", "factor", "kind"])


def join_series(parts: list[tuple[pd.DataFrame, object, object]], cut=None) -> pd.DataFrame:
    """Rows of each part inside ``[first, stop)``, in order; then cut to ``(first, stop)``."""
    out = []
    for df, a, b in parts:
        if a is not None:
            df = df[df["ts"] >= pd.Timestamp(a)]
        if b is not None:
            df = df[df["ts"] < pd.Timestamp(b)]
        out.append(df)
    df = pd.concat(out, ignore_index=True)
    if cut is not None:
        if cut[0] is not None:
            df = df[df["ts"] >= pd.Timestamp(cut[0])]
        if cut[1] is not None:
            df = df[df["ts"] < pd.Timestamp(cut[1])]
    return df.sort_values("ts", kind="stable").reset_index(drop=True)


def pick_crosses(stat: pd.DataFrame, cal: pd.DataFrame) -> pd.DataFrame:
    """Statistics rows (``ts price quantity stat_type``) -> one row per day. Type 1 is the opening
    cross, type 11 the closing cross; type 16 (early, IPO and halt auctions) is not used. An auction
    without a match has no price: missing. Of several rows the last one with a price counts."""
    s = stat[
        stat["stat_type"].isin([1, 11])
        & stat["price"].notna()
        & (stat["price"] > 0)
        & (stat["price"] < 1e6)
        & (stat["quantity"] > 0)
    ].copy()
    s["date"] = s["ts"].dt.normalize()
    s = s[s["date"].isin(cal["date"])].sort_values("ts", kind="stable")
    last = s.groupby(["date", "stat_type"])[["price", "quantity"]].last()
    out = pd.DataFrame(index=pd.DatetimeIndex(sorted(set(s["date"])), name="date"))
    for code, side in ((1, "open"), (11, "close")):
        x = (
            last.xs(code, level="stat_type")
            if code in set(s["stat_type"])
            else last.iloc[:0].droplevel(1)
        )
        out[f"{side}_cross"] = x["price"].reindex(out.index)
        out[f"{side}_size"] = x["quantity"].reindex(out.index).astype("float64")
    return out


def is_listed(label: str, days: pd.Series) -> np.ndarray:
    if label not in LISTED:
        return np.ones(len(days), dtype=bool)
    ok = np.zeros(len(days), dtype=bool)
    for a, b in LISTED[label]:
        ok |= (
            (days >= pd.Timestamp(a or "1900-01-01")) & (days < pd.Timestamp(b or "2100-01-01"))
        ).to_numpy()
    return ok


# ---------------------------------------------------------------------------------------- files
def raw_files(raw: Path, kind: str) -> dict[str, Path]:
    """symbol -> file, for the complete folders (``manifest.json`` present)."""
    out = {}
    for grp in ("etf", "ndx"):
        d = raw / f"{grp}_{kind}"
        if (d / "manifest.json").exists():
            out |= {
                p.name.removesuffix(".csv.zst").split(".", 2)[2]: p for p in d.glob("*.csv.zst")
            }
    return out


def read_raw_bars(path: Path) -> pd.DataFrame:
    df = pacsv.read_csv(path).to_pandas()
    df["ts"] = to_new_york(df["ts_event"])
    return df[["ts", "open", "high", "low", "close", "volume"]]


def read_raw_stat(path: Path) -> pd.DataFrame:
    df = pacsv.read_csv(path).to_pandas()
    df["ts"] = to_new_york(df["ts_event"])
    df["price"] = pd.to_numeric(df["price"], errors="coerce")
    return df[["ts", "price", "quantity", "stat_type"]]


def members(store) -> pd.DataFrame:
    m = pd.read_csv(store_mod.meta_dir(store) / "ndx100_membership.csv", keep_default_na=False)
    m["start"] = pd.to_datetime(m["start"])
    m["end"] = pd.to_datetime(m["end"].replace("", None))
    return m[m["end"].isna() | (m["end"] >= START)]


class Reference:
    """Daily closes as traded to check against: the daily store, else the free delisted set."""

    def __init__(self, store):
        self.store = store
        d = store_mod.root(store) / "ext" / "us_stocks_delisted" / "clean" / "prices.parquet"
        syms = sorted(set(members(store)["ticker"]) | {s[0] for v in SERIES.values() for s in v})
        self.free = pd.DataFrame(columns=["date", "symbol", "close", "volume"])
        if d.exists():
            self.free = pd.read_parquet(
                d,
                columns=["date", "symbol", "close", "volume"],
                filters=[("symbol", "in", syms), ("date", ">=", START)],
            )

    def daily(self, label: str) -> pd.DataFrame:
        if not store_mod.daily_path(label, self.store).exists():
            return pd.DataFrame(columns=["close", "close_raw", "volume"])
        return store_mod.read_daily_one(label, store=self.store, corrected=False).loc["2018-04-01":]

    def get(self, label: str, days: pd.DatetimeIndex) -> tuple[str, pd.DataFrame]:
        d = self.daily(label)
        if len(d) and d["close_raw"].reindex(days).notna().mean() > 0.5:
            return "daily store", d[["close_raw", "volume"]]
        parts = []
        for sym, a, b, *_ in SERIES.get(label, [(label, None, None)]):
            x = self.free[self.free["symbol"] == sym]
            parts.append(
                x[
                    (x["date"] >= pd.Timestamp(a or START))
                    & (x["date"] < pd.Timestamp(b or "2100-01-01"))
                ]
            )
        x = pd.concat(parts).set_index("date").sort_index()
        return ("delisted set" if len(x) else "none"), x.rename(columns={"close": "close_raw"})[
            ["close_raw", "volume"]
        ]


def daily_from_bars(bars: pd.DataFrame) -> pd.DataFrame:
    reg = bars[bars["session"] == 1]
    g = reg.groupby(reg["ts"].dt.normalize())
    out = g.agg(
        first=("open", "first"),
        last=("close", "last"),
        n=("close", "size"),
        reg_volume=("volume", "sum"),
        first_ts=("ts", "first"),
        last_ts=("ts", "last"),
    )
    out["volume"] = bars.groupby(bars["ts"].dt.normalize())["volume"].sum()
    out.index.name = "date"
    return out


def check_steps(day: pd.DataFrame, steps: pd.DataFrame) -> pd.DataFrame:
    """For each step: raw last-to-first price ratio over the night (``seen``), and whether it fits.
    A split must fit within 25% and within half its own size (logs). A distribution is only
    refused if it is large and the raw prices do not show it. ``expected`` replaces the factor
    where a split and a distribution fall on one night."""
    rows = []
    for r in steps.itertuples(index=False):
        before, on = day.loc[: r.date - pd.Timedelta(days=1)], day.loc[r.date :]
        if not len(before) or not len(on):
            rows.append((np.nan, "outside the data"))
            continue
        seen = before["last"].iloc[-1] / on["first"].iloc[0]
        want = r.expected if pd.notna(r.expected) else r.factor
        off, half = abs(np.log(seen / want)), abs(np.log(want)) / 2
        if r.kind == "split" and pd.isna(r.expected):
            ok = off < min(0.25, half)
        else:
            ok = off < max(0.25, half)
        rows.append((seen, "ok" if ok else "MISMATCH"))
    return steps.assign(seen=[x[0] for x in rows], status=[x[1] for x in rows])


# ---------------------------------------------------------------------------------------- build
def build_one(
    label: str, bar_files: dict, stat_files: dict, cal: pd.DataFrame, ref: Reference, out: Path
):
    spec = SERIES.get(label, [(label, None, None, "")])
    cut = CUTS.get(label, (None, None, ""))[:2]
    have = [s for s in spec if s[0] in bar_files]
    if not have:
        return None
    bars = add_session(
        join_series([(read_raw_bars(bar_files[s[0]]), s[1], s[2]) for s in have], cut), cal
    )
    if not len(bars):
        return None
    day = daily_from_bars(bars)
    src, rf = ref.get(label, day.index)

    dly = ref.daily(label)
    steps = (
        find_steps(dly["close"], dly["close_raw"])
        if src == "daily store"
        else find_steps(pd.Series(dtype=float), pd.Series(dtype=float))
    )
    steps = steps[(steps["date"] >= START) & (steps["date"] <= END)].assign(
        source="daily store, ratio step"
    )
    steps["expected"] = np.nan
    for (lab, d), (f, why) in COMBINED.items():
        if lab != label:
            continue
        raw_step = dly["close_raw"] / dly["close"]
        step = (raw_step.shift(1) / raw_step)[pd.Timestamp(d)]
        both = pd.DataFrame(
            {
                "date": pd.Timestamp(d),
                "factor": [f, step / f],
                "kind": ["split", "distribution"],
                "source": why,
                "expected": step,
            }
        )
        steps = pd.concat([steps[steps["date"] != pd.Timestamp(d)], both])
    steps = steps.sort_values("date", kind="stable").reset_index(drop=True)
    chk = check_steps(day, steps)
    applied = chk[(chk["status"] == "ok") & (chk["kind"] == "split")]

    days = bars["ts"].dt.normalize()
    bars["split_factor"] = split_factor(days, applied)
    nc = NEW_COMPANY.get(label)
    bars["segment"] = (
        np.int8(0) if nc is None else (days >= pd.Timestamp(nc[0])).astype("int8").to_numpy()
    )
    bars.to_parquet(
        out / "bars" / f"{store_mod.ticker_to_file(label)}.parquet", index=False, compression="zstd"
    )

    st = [(read_raw_stat(stat_files[s[0]]), s[1], s[2]) for s in have if s[0] in stat_files]
    cr = (
        pick_crosses(join_series(st, cut), cal)
        if st
        else pd.DataFrame(
            columns=["open_cross", "open_size", "close_cross", "close_size"], dtype=float
        )
    )
    cr = cr.reindex(day.index).astype("float64").reset_index()
    cr.insert(1, "ticker", label)
    cr["official"] = is_listed(label, cr["date"])
    cr["split_factor"] = split_factor(cr["date"], applied)
    cr["segment"] = (
        np.int8(0) if nc is None else (cr["date"] >= pd.Timestamp(nc[0])).astype("int8").to_numpy()
    )

    ev = chk.loc[chk["status"] == "ok", ["date", "kind", "factor", "source"]]
    ev = ev[(ev["date"] > day.index[0]) & (ev["date"] <= day.index[-1])]
    if nc is not None:
        ev = pd.concat(
            [
                ev,
                pd.DataFrame(
                    [[pd.Timestamp(nc[0]), "new_company", np.nan, nc[1]]], columns=ev.columns
                ),
            ]
        )
    ev.insert(0, "ticker", label)

    day = day.reset_index()
    day.insert(0, "ticker", label)
    day["split_factor"] = split_factor(day["date"], applied)
    day["ref"] = day["date"].map(rf["close_raw"])
    day["ref_volume"] = day["date"].map(rf["volume"])
    day["ref_source"] = src
    day = day.merge(
        cr[["date", "open_cross", "open_size", "close_cross", "close_size", "official"]], on="date"
    )
    chk.insert(0, "ticker", label)
    return {"day": day, "crosses": cr, "events": ev, "splits": chk}


def bp(a: pd.Series, b: pd.Series) -> pd.Series:
    return (a / b - 1).abs() * 1e4


def mismatches(day: pd.DataFrame, limit: float = 0.02) -> pd.DataFrame:
    """Runs of sessions whose last regular price is more than ``limit`` from the reference close:
    another company under the symbol, or an error of the reference."""
    d = day[day["ref"].notna()].copy()
    d["ratio"] = d["last"] / d["ref"]
    d["bad"] = (d["ratio"] - 1).abs() > limit
    d["run"] = (d["bad"] != d.groupby("ticker")["bad"].shift()).groupby(d["ticker"]).cumsum()
    g = d[d["bad"]].groupby(["ticker", "run"])
    out = g.agg(
        first=("date", "min"),
        last=("date", "max"),
        sessions=("date", "size"),
        ratio=("ratio", "median"),
        reference=("ref_source", "first"),
    )
    return out.reset_index().drop(columns="run")


def night_jumps(day: pd.DataFrame, limit: float = 0.25) -> pd.DataFrame:
    """Split-adjusted night moves (last regular price to the next first one) above ``limit``."""
    d = day.sort_values(["ticker", "date"]).copy()
    d["adj_last"] = (d["last"] / d["split_factor"]).groupby(d["ticker"]).shift()
    d["move"] = d["first"] / d["split_factor"] / d["adj_last"] - 1
    return d.loc[d["move"].abs() > limit, ["ticker", "date", "move"]].reset_index(drop=True)


def degraded_days(raw: Path, cal: pd.DataFrame) -> dict[str, list[str]]:
    """Sessions that the vendor does not mark ``available``, per raw folder."""
    out = {}
    for f in sorted(raw.glob("*/condition.json")):
        c = pd.DataFrame(json.loads(f.read_text()))
        c = c[pd.to_datetime(c["date"]).isin(cal["date"]) & (c["condition"] != "available")]
        out[f.parent.name] = [
            f"{d} ({x})" for d, x in c[["date", "condition"]].itertuples(index=False)
        ]
    return out


def coverage_table(day: pd.DataFrame, cal: pd.DataFrame, mem: pd.DataFrame) -> pd.DataFrame:
    rows = []
    alld = pd.DatetimeIndex(cal["date"])
    minutes = cal.set_index("date")["minutes"]
    for t, d in day.groupby("ticker"):
        d = d.set_index("date")
        span = alld[(alld >= d.index[0]) & (alld <= d.index[-1])]
        want = pd.DatetimeIndex([])
        for a, b in mem.loc[mem["ticker"] == t, ["start", "end"]].itertuples(index=False):
            want = want.union(
                alld[(alld >= a) & (alld < (b if pd.notna(b) else pd.Timestamp("2100-01-01")))]
            )
        off = d["official"]
        g1, g2 = bp(d["last"], d["ref"]), bp(d["close_cross"].where(off), d["ref"])
        rows.append(
            {
                "ticker": t,
                "first": d.index[0],
                "last": d.index[-1],
                "sessions": len(d),
                "expected": len(span),
                "missing_sessions": len(span.difference(d.index)),
                "minute_share": d["n"].sum() / minutes[d.index].sum(),
                "open_cross_share": d["open_cross"].where(off).notna().mean(),
                "close_cross_share": d["close_cross"].where(off).notna().mean(),
                "member_sessions": len(want),
                "member_covered": len(want.intersection(d.index)),
                "member_open_cross": int(d["open_cross"].where(off).reindex(want).notna().sum()),
                "member_close_cross": int(d["close_cross"].where(off).reindex(want).notna().sum()),
                "reference": d["ref_source"].iloc[0],
                "bar_gap_median": g1.median(),
                "bar_gap_p95": g1.quantile(0.95),
                "bar_gap_over50": int((g1 > 50).sum()),
                "cross_gap_median": g2.median(),
                "cross_gap_p95": g2.quantile(0.95),
                "cross_gap_over50": int((g2 > 50).sum()),
            }
        )
    return pd.DataFrame(rows).set_index("ticker")


def member_days(day: pd.DataFrame, mem: pd.DataFrame, cal: pd.DataFrame) -> pd.DataFrame:
    """All (session, member) pairs, with the day's row where there is one."""
    alld = pd.DatetimeIndex(cal["date"])
    rows = [
        pd.DataFrame(
            {
                "date": alld[
                    (alld >= a) & (alld < (b if pd.notna(b) else pd.Timestamp("2100-01-01")))
                ],
                "ticker": t,
            }
        )
        for t, a, b in mem[["ticker", "start", "end"]].itertuples(index=False)
    ]
    return pd.concat(rows).merge(day, on=["date", "ticker"], how="left")


def md_table(df: pd.DataFrame, digits: int = 2) -> str:
    def f(v):
        if isinstance(v, float):
            return "" if np.isnan(v) else f"{v:.{digits}f}"
        return str(v.date()) if isinstance(v, pd.Timestamp) else str(v)

    head = "| " + " | ".join(df.columns) + " |\n|" + "---|" * len(df.columns)
    return (
        head
        + "\n"
        + "\n".join("| " + " | ".join(f(v) for v in r) + " |" for r in df.itertuples(index=False))
    )


def quality(out: Path, day, splits, events, cov, mem, cal, no_data) -> None:
    stocks = day[~day["ticker"].isin(FUNDS)]
    p = [
        "# Databento minute bars: quality report",
        "",
        "Written by `scripts/data/databento_prepare.py`. Gaps in basis points of the price; "
        "reference = the unadjusted close of the daily store, or of the free delisted-stock set "
        "where the store has no series (column "
        "reference).",
        "",
    ]
    if len(stocks):
        md = member_days(day, mem, cal)
        md["early"] = md["first_ts"] < md["date"] + pd.Timedelta(hours=9, minutes=35)
        md["year"] = md["date"].dt.year
        md["oc"], md["cc"] = (
            md["open_cross"].where(md["official"].eq(True)),
            md["close_cross"].where(md["official"].eq(True)),
        )
        md["g"], md["gb"] = bp(md["cc"], md["ref"]), bp(md["last"], md["ref"])
        md["vs"] = md["volume"] * md["split_factor"] / md["ref_volume"]
        md.loc[md["ref_volume"] <= 0, "vs"] = np.nan
        y = (
            md.groupby("year")
            .apply(
                lambda x: pd.Series(
                    {
                        "member-days": len(x),
                        "with bars %": 100 * x["last"].notna().mean(),
                        "opening cross %": 100 * x["oc"].notna().mean(),
                        "closing cross %": 100 * x["cc"].notna().mean(),
                        "bar before 09:35 %": 100 * x["early"].mean(),
                        "both crosses %": 100 * (x["oc"].notna() & x["cc"].notna()).mean(),
                        "cross gap median": x["g"].median(),
                        "cross gap p95": x["g"].quantile(0.95),
                        "cross gap > 50 bp": int((x["g"] > 50).sum()),
                        "last bar gap median": x["gb"].median(),
                        "last bar gap p95": x["gb"].quantile(0.95),
                        "volume share % (median)": 100 * x["vs"].median(),
                    }
                ),
                include_groups=False,
            )
            .reset_index()
        )
        for c in ("member-days", "cross gap > 50 bp"):
            y[c] = y[c].astype(int)
        p += ["## Nasdaq-100 members, by year (membership of the day)", "", md_table(y), ""]
        bad = cov[(cov["member_sessions"] > 0) & (cov["member_covered"] < cov["member_sessions"])]
        p += [
            "## Members without bars on some membership days",
            "",
            "No data at all: " + (", ".join(no_data) or "none") + ".",
            "",
            md_table(
                bad.reset_index()[["ticker", "first", "last", "member_sessions", "member_covered"]]
            ),
            "",
        ]
        big = md[md["g"] > 50][["date", "ticker", "close_cross", "last", "ref", "ref_source", "g"]]
        big.to_csv(out / "checks" / "cross_gaps_over_50bp.csv", index=False)
        md[md["last"].notna() & (md["oc"].isna() | md["cc"].isna())][
            ["date", "ticker", "official", "open_cross", "close_cross"]
        ].to_csv(out / "checks" / "member_days_missing_cross.csv", index=False)
    f = day[day["ticker"].isin(FUNDS)].copy()
    f["vs"] = 100 * f["volume"] * f["split_factor"] / f["ref_volume"]
    p += [
        "## Funds: Arca share of the daily store's volume, median % by year",
        "",
        md_table(
            f.pivot_table(
                index=f["date"].dt.year.rename("year"),
                columns="ticker",
                values="vs",
                aggfunc="median",
            ).reset_index(),
            1,
        ),
        "",
    ]
    p += [
        "## Splits",
        "",
        "`seen` = last regular price before / first regular price after, raw.",
        "",
        md_table(splits[splits["kind"] == "split"].drop(columns=["kind", "source", "expected"]), 4),
        "",
    ]
    p += [
        "## Events not in the prices (distributions above 5%), and changes of company",
        "",
        md_table(events[events["kind"] != "split"].drop(columns="source"), 4),
        "",
    ]
    mm, nj = mismatches(day), night_jumps(day)
    mm.to_csv(out / "checks" / "mismatches.csv", index=False)
    p += [
        "## Last regular price more than 2% from the reference close (runs of sessions)",
        "",
        md_table(mm, 4),
        "",
        "## Night moves above 25% after split adjustment",
        "",
        md_table(nj, 3),
        "",
        "## Sessions the vendor marks as degraded",
        "",
    ]
    p += [f"- {k}: {', '.join(v) or 'none'}" for k, v in degraded_days(out / "raw", cal).items()]
    p.append("")
    c = cov.reset_index().drop(columns=["expected"])
    p += [
        "## Per ticker",
        "",
        "Cross shares and cross gaps count official crosses only.",
        "",
        md_table(c, 3),
        "",
    ]
    (out / "QUALITY.md").write_text("\n".join(p))


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--store")
    ap.add_argument(
        "--only", help="comma-separated labels; writes their bars, leaves the tables alone"
    )
    a = ap.parse_args(argv)
    out = base_dir(a.store)
    bar_files, stat_files = raw_files(out / "raw", "1m"), raw_files(out / "raw", "stat")
    if "SPY" not in bar_files:
        raise SystemExit(f"no complete raw folder with SPY under {out / 'raw'}")
    for d in ("bars", "checks"):
        (out / d).mkdir(exist_ok=True)
    spy = read_raw_bars(bar_files["SPY"])
    t = spy["ts"].dt.strftime("%H:%M")
    cal = make_sessions(
        pd.DatetimeIndex(sorted(set(spy.loc[(t >= "09:30") & (t < "13:00"), "ts"].dt.normalize())))
    )
    known = store_mod.trading_days(START, END, a.store)
    diff = known.symmetric_difference(pd.DatetimeIndex(cal["date"])[cal["date"] <= known[-1]])
    if len(diff):
        raise SystemExit(f"SPY's minute sessions and the daily store disagree on {list(diff.date)}")

    mem = members(a.store)
    labels = list(FUNDS) + (sorted(set(mem["ticker"])) if len(bar_files) > len(FUNDS) else [])
    if a.only:
        labels = [x for x in labels if x in a.only.split(",")]
    ref, parts, no_data = Reference(a.store), [], []
    for lab in labels:
        r = build_one(lab, bar_files, stat_files, cal, ref, out)
        if r is None:
            no_data.append(lab)
            continue
        parts.append(r)
        print(lab, len(r["day"]), "sessions", flush=True)
    if a.only:
        return
    cat = {k: pd.concat([x[k] for x in parts], ignore_index=True) for k in parts[0]}
    cov = coverage_table(cat["day"], cal, mem)
    cal.to_parquet(out / "sessions.parquet", index=False)
    cat["crosses"].to_parquet(out / "crosses.parquet", index=False)
    cat["events"].to_parquet(out / "events.parquet", index=False)
    cov.to_parquet(out / "coverage.parquet")
    cat["day"].to_parquet(out / "checks" / "daily.parquet", index=False)
    cat["splits"].to_csv(out / "checks" / "splits.csv", index=False)
    quality(out, cat["day"], cat["splits"], cat["events"], cov, mem, cal, no_data)
    print("written:", out / "QUALITY.md")


if __name__ == "__main__":
    main()
