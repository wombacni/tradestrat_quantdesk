"""On which UTC day was the money of a row of the two coin books made? Statistics only.

Rebuilds the trend book and the America book from their panels and compares each row with the
price moves of the held coins in Binance's hourly futures bars, shifted by every whole hour from
two days before to two days after the row's own time. Then measures what a moved date does to the
figures of the record. See docs/research/notes/coin_record_dates.md.

Run: python scripts/research_center.py run -- python scripts/research/coin_record_dates.py
Needs QUANTDESK_STORE and QUANTDESK_PRIVATE_REPO (read only). The bars are cached in the folder
named by COIN_DATES_CACHE (default: the system's temporary folder), never in the repository.
"""

from __future__ import annotations

import io
import os
import sys
import tempfile
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / p) for p in
                ("scripts/research/neutral", "scripts/research/coin_premia", "scripts", ".")]
STORE = Path(os.environ["QUANTDESK_STORE"])
CACHE = Path(os.environ.get("COIN_DATES_CACHE", tempfile.gettempdir())) / "coin_1h_open.parquet"
KLINES = STORE / "ext/crypto_archive/raw/data/futures/um"
HOUR = pd.Timedelta(hours=1)


from quantdesk import evidence, lab, private_overlay, tearsheet  # noqa: E402
from quantdesk import validation as va  # noqa: E402

TAUS = range(-48, 49)


def _one(path: Path) -> pd.Series:
    with zipfile.ZipFile(path) as z:
        raw = z.read(z.namelist()[0])
    d = pd.read_csv(io.BytesIO(raw), header=None, usecols=[0, 1], dtype=str)
    d = d[d[0].str.isdigit()]
    return pd.Series(d[1].astype(float).to_numpy(),
                     pd.to_datetime(d[0].astype("int64"), unit="ms"))


def _coin(symbol: str) -> pd.Series | None:
    files = sorted(KLINES.glob(f"monthly/klines/{symbol}/1h/*.zip"))
    files += sorted(KLINES.glob(f"daily/klines/{symbol}/1h/*.zip"))
    if not files:
        return None
    s = pd.concat([_one(f) for f in files])
    return s[~s.index.duplicated()].sort_index().rename(symbol)


def hourly(symbols: list[str]) -> pd.DataFrame:
    """Price at each full hour: the open of the bar that starts then."""
    if CACHE.exists():
        return pd.read_parquet(CACHE)
    with ThreadPoolExecutor(8) as pool:
        got = [s for s in pool.map(_coin, symbols) if s is not None]
    out = pd.concat(got, axis=1).sort_index()
    out.to_parquet(CACHE)
    return out


class Bars:
    def __init__(self, px: pd.DataFrame, columns: pd.Index):
        px = px.reindex(pd.date_range(px.index[0], px.index[-1], freq="h"))
        self.start, self.v = px.index[0], px.reindex(columns=columns).to_numpy()

    def at(self, times: pd.DatetimeIndex) -> np.ndarray:
        i = ((times - self.start) // HOUR).to_numpy()
        ok = (i >= 0) & (i < len(self.v))
        out = np.full((len(times), self.v.shape[1]), np.nan)
        out[ok] = self.v[i[ok]]
        return out

    def move(self, rows: pd.DatetimeIndex, tau: int) -> np.ndarray:
        """Price change over the 24 hours that start tau hours after the row's own time."""
        return self.at(rows + (tau + 24) * HOUR) / self.at(rows + tau * HOUR) - 1


def timing(name: str, bars: Bars, w: pd.DataFrame, r: pd.DataFrame, price: pd.Series) -> None:
    """Which 24 hours give the book's price return and the coins' returns of each row."""
    held = w.abs().sum(axis=1) > 0
    w, r, price = w[held], r[held], price[held]
    wv, rv, on = w.to_numpy(), r.to_numpy(), w.to_numpy() != 0
    print(f"\n{name}: {len(w)} rows with positions, "
          f"book price column = sum(w*r) of the same row to "
          f"{np.abs(np.nansum(wv * rv, axis=1) - price.to_numpy()).max():.1e}")
    seen = {}
    for tau in TAUS:
        m = bars.move(w.index, tau)
        book = np.nansum(np.where(on, wv * m, 0), axis=1)
        gap = np.abs(m - rv)[on & np.isfinite(m) & np.isfinite(rv)]
        seen[tau] = (np.corrcoef(book, price)[0, 1], np.median(gap), (gap < 1e-6).mean())
    t = pd.DataFrame(seen, index=["corr", "median gap", "exact"]).T
    best = int(t["corr"].idxmax())
    show = sorted({-24, 0, best - 1, best, best + 1, 24} & set(t.index))
    print("  window = 24 h from row time + tau hours")
    print(t.loc[show].rename_axis("tau").to_string(float_format=lambda x: f"{x:.5f}"))

    days = np.random.default_rng(1).choice(len(w), 12, replace=False)
    moves = {tau: bars.move(w.index[days], tau) for tau in TAUS}
    taus = []
    for k, i in enumerate(days):
        gap = {tau: np.nanmedian(np.abs(moves[tau][k] - rv[i])[on[i]]) for tau in TAUS}
        taus.append(min(gap, key=gap.get))
    print(f"  12 drawn days, best tau of each: {sorted(set(int(x) for x in taus))}")


def close_hour(bars: Bars, close: pd.DataFrame) -> None:
    """The moment of the price in the `close` panel, which the signals use."""
    rows, c = close.index, close.to_numpy()
    fit = {}
    for tau in range(-30, 31):
        gap = np.abs(bars.at(rows + tau * HOUR) / c - 1)
        fit[tau] = np.nanmedian(gap)
    best = min(fit, key=fit.get)
    print(f"  `close` of a row = price at row time + {best} h (median gap {fit[best]:.1e})")


def trend(px: pd.DataFrame | None = None):
    import crypto_books as c

    parts = {}
    for h in c.FI["hours"]:
        P = c.load(STORE / f"nl_results/coin_neutral/panel/h{h:02d}", "2026-12-24")
        r = c.returns(P)
        w = c.scaled(c.raw_weights(P)[0]["trend"], P, r)
        parts[h] = (P, r, w, c.book(w, P, r))
    return parts


def america():
    """The book of the record, built as `coin_america` builds it and caught on its way through
    `book`: weights, returns and daily table; to 2024 from the development files, then others."""
    import read

    real, got = read.reg.book, []
    for end, folder, a, z in (("2024-12-31", "daily", "2021-04-01", "2024-12-29"),
                              ("2026-12-24", "daily_full", "2025-01-01", "2026-12-21")):
        seen = []

        def spy(w, P, R, *args, _seen=seen, **kw):
            b = real(w, P, R, *args, **kw)
            _seen.append((w, R, b))
            return b

        read.reg.book = read.book = spy
        table = read.regions(end, folder)["America"]
        read.reg.book = read.book = real
        hit = [x for x in seen
               if len(x[2]) == len(table) and np.allclose(x[2].net.fillna(0), table.net.fillna(0))]
        if not hit:
            raise SystemExit(f"America: none of {len(seen)} caught books is the saved one")
        got.append([t.loc[a:z] for t in hit[0]])
    return tuple(pd.concat([g[i] for g in got]) for i in range(3))


def hourly_money(bars: Bars, h: int, w: pd.DataFrame, b: pd.DataFrame) -> pd.Series:
    """The money of one part hour by hour: held from the fill, one hour after the decision, for
    24 hours. Funding and costs are booked at the fill. Indexed by the end of each hour."""
    fill = w.index.normalize() + (h + 1) * HOUR
    first = bars.at(fill)
    before, out = first, []
    for k in range(24):
        now = bars.at(fill + (k + 1) * HOUR)
        now = np.where(np.isfinite(now), now, before)          # a coin that stopped keeps its price
        step = np.nansum(w.to_numpy() * (now - before) / first, axis=1)
        if k == 0:
            step = step + (b.funding - b.cost).to_numpy()
        out.append(pd.Series(step, fill + (k + 1) * HOUR))
        before = now
    return pd.concat(out).sort_index()


def ny_closes(sessions: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """16:00 New York of each session, in UTC (half days are not told apart)."""
    at = (sessions + 16 * HOUR).tz_localize("America/New_York")
    return at.tz_convert("UTC").tz_localize(None)


def in_bins(x: pd.Series, ends: pd.DatetimeIndex, labels: pd.DatetimeIndex) -> pd.Series:
    """Sum of the hours that end in (previous end, end]."""
    slot = ends.searchsorted(x.index)
    ok = (slot > 0) & (slot < len(ends))
    got = x[ok].groupby(slot[ok]).sum()
    return got.set_axis(labels[got.index])


def variants(parts: dict) -> dict:
    """The dates of the record: as now, moved to the decision day, and moved part by part."""
    def table(shifts):
        t = []
        for (b, d) in zip(parts, shifts, strict=True):
            x = b.copy()
            x.index = x.index.normalize() + pd.Timedelta(days=d)
            t.append(x)
        t = [t[0]] + [x.reindex(t[0].index) for x in t[1:]]
        m = sum(t) / len(t)
        return pd.DataFrame({"net": m.net, "net_2x": m.net - m.cost, "gross": m.net + m.cost,
                             "exposure": m.exposure}).dropna()

    out = {"now": [1] * len(parts), "moved": [0] * len(parts)}
    if len(parts) == 4:
        out["by part"] = [0, 0, 1, 1]
    return {k: table(v) for k, v in out.items()}


def published(sid: str, d: pd.DataFrame, shift: int) -> str:
    """The two Sharpe ratios on calendar days that `check:` of the records' file holds."""
    import research_record as rr

    spec = yaml.safe_load((ROOT / "config/research_records.yaml").read_text())["records"][sid]
    a, b, c, e = (pd.Timestamp(x) + pd.Timedelta(days=shift) for x in spec["split"])
    seen = [rr._sharpe(d.net.loc[x:y], 365) for x, y in ((a, b), (c, e))]
    return f"{seen[0]:.3f} and {seen[1]:.3f} (check: {spec['check']})"


def record_paths(sid: str, d: pd.DataFrame, shift: int, check: bool) -> list[pd.DataFrame]:
    """`research_record.paths` on the table `d`; `shift` moves the split with the dates."""
    import research_record as rr

    spec = yaml.safe_load((ROOT / "config/research_records.yaml").read_text())["records"][sid]
    maker = spec["maker"]
    if not check:                                  # mixed dates: the published figure cannot hold
        spec["check"] = [None, None]
    t = pd.Timestamp
    a, b, c, e = spec["split"]

    def split(x, _):
        day = pd.Timedelta(days=shift)
        later = [x.loc[t(c) + day:t(e) + day]] if c else []
        return [x.loc[t(a) + day:t(b) + day], *later]

    real, rr.split = rr.split, split
    make, rr.MAKERS[maker] = rr.MAKERS[maker], lambda _: d.copy()
    try:
        return rr.paths(sid, spec)[0]
    finally:
        rr.split, rr.MAKERS[maker] = real, make


def figures(p: pd.DataFrame, spy: pd.Series) -> dict:
    x, m = p.net - p.rf, tearsheet.align_benchmark(spy, p.index)
    eq = (1 + p.net).cumprod()
    return {"Sharpe": va.annual_sharpe(x), "Sharpe 2x": va.annual_sharpe(p.net_2x - p.rf),
            "a year": eq.iloc[-1] ** (252 / len(p)) - 1,
            "largest loss": (eq / eq.cummax().clip(lower=1) - 1).min(),
            "link SPY": x.corr(m - p.rf), "sessions": len(p)}


def judged(sid: str, p: list[pd.DataFrame]) -> None:
    """What the record's own rules make of these paths: interval, deflated ratio, verdict."""
    import research_record as rr

    kb = yaml.safe_load((ROOT / "docs/research/knowledge_base.yaml").read_text())["entries"]
    n = rr.trials(next(e for e in kb if e["id"] == sid))
    head, later = rr.block(p[0], None), rr.block(p[1], None)
    x = p[0].net - p[0].rf
    dsr = va.deflated_sharpe(x, n_trials=n, trial_sharpe_var=252 / len(x))
    verdict = evidence.verdict(head, "sharpe", dsr=dsr, holdout=later, tradable=True,
                               selection="fixed_rule", has_benchmark=False)[0]
    print(f"  to 2024 interval {head['lo']:.2f} to {head['hi']:.2f}, from 2025 "
          f"{later['lo']:.2f} to {later['hi']:.2f}, deflated {dsr:.2f}, verdict {verdict}")


def headline(sid: str) -> pd.Series | None:
    """The days of a record that the site's matrix of links uses."""
    runs = lab.scan_runs(ROOT / "history/snapshots")[sid]
    return tearsheet.oos_series(private_overlay.read_record(runs[-1]["folder"]))


def books_and_figures(bars: Bars, parts: dict, amer: tuple) -> None:
    spy = evidence.benchmark("SPY")
    all_parts = {"coin_neutral": {h: (v[2], v[3]) for h, v in parts.items()},
                 "coin_premia": {0: (amer[0], amer[1])}}
    import research_record as rr

    later = pd.Timestamp("2025-01-01")
    truth, recs = {}, {}
    for sid, book in all_parts.items():
        cols = parts[0][0]["close"].columns
        hours = []
        for h, (w, b) in book.items():
            w = w.reindex(columns=cols).fillna(0)
            w.index, b = w.index.normalize(), b.set_axis(b.index.normalize())
            x = hourly_money(bars, h, w, b)
            whole = in_bins(x, x.index[0].normalize() + HOUR * (h + 1) + pd.to_timedelta(
                np.arange(-1, len(w) + 1), "D"), w.index[0] + pd.to_timedelta(
                np.arange(-2, len(w)), "D"))
            want = b.net.reindex(whole.index)
            print(f"\n{sid} part h{h:02d}: hourly money added up matches the saved daily net, "
                  f"corr {whole.corr(want):.4f}")
            hours.append(x)
        x = pd.concat(hours, axis=1).fillna(0).sum(axis=1) / len(hours)
        first = pd.Timestamp("2021-03-01" if sid == "coin_neutral" else "2021-04-01")
        x = x.loc[first:pd.Timestamp("2026-12-22")]
        days = evidence.nyse_days(first - pd.Timedelta(days=10), x.index[-1])
        ny = in_bins(x, ny_closes(days), days).iloc[1:-1]
        utc = in_bins(x, pd.date_range(first, x.index[-1], freq="D"),
                      pd.date_range(first, x.index[-1], freq="D") - pd.Timedelta(days=1))
        truth[sid] = (ny, utc)

        gross = sum(w.abs().to_numpy().sum() for w, _ in book.values())
        gone = [c for c in cols if not np.isfinite(bars.v[:, cols.get_loc(c)]).any()]
        lost = sum(w.reindex(columns=gone).abs().sum().sum() for w, _ in book.values())
        print(f"  share of the positions in coins without hourly bars: {lost / gross:.2%}")
        tables = variants([b.assign(exposure=w.abs().sum(axis=1) if sid == "coin_neutral"
                                    else 1.0).set_axis(b.index.normalize())
                           for w, b in book.values()])
        m = spy.reindex(ny.index)
        print(f"  link with SPY on the true New York clock: all {ny.corr(m):.3f}, to 2024 "
              f"{ny[:later].corr(m[:later]):.3f}, from 2025 {ny[later:].corr(m[later:]):.3f}")
        maker = "coin_trend" if sid == "coin_neutral" else "coin_america"
        d = rr.MAKERS[maker]({})                       # the record's own maker: dates as now
        tables["now"], tables["moved"] = d, d.set_axis(d.index - pd.Timedelta(days=1))
        for name, d in tables.items():
            recs[sid, name] = record_paths(sid, d, 1 if name == "now" else 0, name != "by part")
        now = pd.concat(recs[sid, "now"])
        saved = runs_csv(sid)
        both = now.index.intersection(saved.index)
        print(f"  rebuilt record against the private returns.csv: {len(now)} and {len(saved)} "
              f"rows, largest gap {np.abs(now.net[both] - saved.ret[both]).max():.1e}")
        for name in tables:
            p = recs[sid, name]
            whole = pd.concat(p)
            common = whole.index.intersection(ny.index)
            print(f"  dates '{name}': calendar-day Sharpe "
                  f"{published(sid, tables[name], 1 if name == 'now' else 0)}")
            days_utc = rr.onto_sessions(pd.DataFrame(
                {"net": utc, "net_2x": utc, "gross": utc, "exposure": 1.0})).net
            other = whole.index.intersection(days_utc.index)
            print(f"  dates '{name}': daily corr with the true series, New York clock "
                  f"{(whole.net - whole.rf)[common].corr(ny[common]):.3f}, UTC days "
                  f"{(whole.net - whole.rf)[other].corr(days_utc[other]):.3f}")
            t = pd.DataFrame({"to 2024": figures(p[0], spy), "from 2025": figures(p[1], spy),
                              "all": figures(whole, spy)})
            print(t.T.to_string(float_format=lambda v: f"{v:.3f}"))
            years = (1 + whole.net).groupby(whole.index.year).prod() - 1
            print("  years: " + ", ".join(f"{y} {v:+.1%}" for y, v in years.items()))
            a, b = figures(p[0], spy), figures(p[1], spy)
            print(f"  P2 {a['Sharpe'] > 0 and b['Sharpe'] >= 0.5 * a['Sharpe']}, P3 "
                  f"{b['Sharpe'] >= 0.75 and b['Sharpe 2x'] >= 0.5}, P4 "
                  f"{a['Sharpe'] > 0 and b['Sharpe'] > 0}")
            judged(sid, p)

    n, a = truth["coin_neutral"], truth["coin_premia"]
    for k, name in enumerate(("New York clock", "UTC days")):
        j = pd.concat([n[k], a[k]], axis=1, join="inner")
        print(f"\ntrend with America, true {name}: {j.corr().iat[0, 1]:.3f}")
    links(recs)


def runs_csv(sid: str) -> pd.DataFrame:
    path = Path(os.environ["QUANTDESK_PRIVATE_REPO"]) / "records/local-2026-12-28" / sid
    return pd.read_csv(path / "returns.csv", index_col="date", parse_dates=True)


def links(recs: dict) -> None:
    """The site's matrix (headline days, equal dates) for the two records, now and moved."""
    others = {s: headline(s) for s in lab.scan_runs(ROOT / "history/snapshots")}
    others = {s: v for s, v in others.items() if v is not None}
    spy = evidence.benchmark("SPY")
    fix = {"coin_neutral": "by part", "coin_premia": "moved"}
    for sid in fix:
        now, new = recs[sid, "now"][0].net, recs[sid, fix[sid]][0].net
        rows = {}
        for other, v in others.items():
            if other == sid:
                continue
            w = recs[other, fix[other]][0].net if other in fix else v
            j, k = (pd.concat(z, axis=1, join="inner").dropna() for z in ((now, v), (new, w)))
            if len(j) >= 60:
                rows[other] = (j.corr().iat[0, 1], k.corr().iat[0, 1], len(k))
        j = pd.concat([now, spy], axis=1, join="inner").dropna()
        k = pd.concat([new, spy], axis=1, join="inner").dropna()
        rows["SPY"] = (j.corr().iat[0, 1], k.corr().iat[0, 1], len(k))
        t = pd.DataFrame(rows, index=["now", "repaired", "days"]).T
        t["change"] = t.repaired - t.now
        show = t[t.index.str.contains("coin|crypto|^cr_|gmx|SPY")]
        print(f"\n{sid}: {len(t)} links, {(t.change.abs() >= 0.03).sum()} move by 0.03 or more")
        print(show.to_string(float_format=lambda v: f"{v:.3f}"))


def other_records(bars: Bars, close: pd.DataFrame) -> None:
    """Straddles (rows of the h00 panel) and the week-ahead ranking, against SPY."""
    import research_record as rr

    spy = evidence.benchmark("SPY")
    cfg = yaml.safe_load((ROOT / "config/research_records.yaml").read_text())["records"]
    for sid in ("coin_options", "ml_coin_week_rank_v2"):
        d = rr.MAKERS[cfg[sid]["maker"]](cfg[sid])
        for shift in (0, -1):
            x = d.copy()
            x.index = x.index + pd.Timedelta(days=shift)
            x = rr.onto_sessions(x).net
            m = tearsheet.align_benchmark(spy, x.index)
            print(f"{sid}: dates shifted {shift:+d} day, link with SPY {x.corr(m):.3f} "
                  f"({len(x)} sessions)")


def main() -> None:
    parts = trend()
    close = parts[0][0]["close"]
    px = hourly(list(close.columns))
    print(f"hourly bars: {px.shape[1]} of {close.shape[1]} coins, "
          f"{px.index[0]:%Y-%m} to {px.index[-1]:%Y-%m}")
    bars = Bars(px, close.columns)
    for h, (P, r, w, b) in parts.items():
        cols = close.columns
        timing(f"trend, part h{h:02d}", bars, w.reindex(columns=cols).fillna(0),
               r.reindex(columns=cols), b.price)
        close_hour(bars, P["close"].reindex(columns=cols))
    w, R, b = america()
    timing("America", bars, w.reindex(columns=close.columns).fillna(0),
           R.reindex(columns=close.columns), b.price)
    books_and_figures(bars, parts, (w, b))
    other_records(bars, close)


if __name__ == "__main__":
    main()
