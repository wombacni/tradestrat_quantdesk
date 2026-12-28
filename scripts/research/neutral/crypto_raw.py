# ruff: noqa: E501, F403, F405
"""The daily panel of ``crypto_panel.py`` straight from the archive's files, for any span of days.

``python crypto_raw.py OUT START END HOURS``. Days from 2025 on need a frozen plan with an entered read (guard below).
Coins are named by symbol; a hole of more than five days, or a jump beyond threefold after a pause, starts a new coin.
"""
import io
import os
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts/data"), str(ROOT / "scripts/nl")]
import crypto_archive as ca  # noqa: E402
from crypto_base import costs  # noqa: E402

ARCH = Path(os.environ["QUANTDESK_STORE"]) / "ext/crypto_archive"
NOT = {"BTCDOM", "DEFI", "FOOTBALL", "BLUEBIRD", "DOTECO", "ALL", "RWUSD", "KGST", "U"}
PLAN = "coin_neutral"
BOOK_ALL = os.environ.get("NEUTRAL_BOOK_ALL") == "1"          # the side figure of the plan: every jump is a move
H1 = pd.Timedelta(hours=1)


def guard(end):
    if pd.Timestamp(end) < pd.Timestamp("2025-01-02"):
        return
    base = ROOT / "docs/research/next-level"
    frozen = any(x.startswith(PLAN + ",") for x in (base / "prereg/frozen.csv").read_text().splitlines())
    read = any(f",{PLAN},locked," in x for x in (base / "locked_reads.csv").read_text().splitlines())
    if not (frozen and read):
        raise SystemExit("days from 2025 on are locked: freeze the plan and enter the read first")


def listing(kind, interval, tier, a, b):
    f = pd.read_csv(ARCH / f"plan/files_{tier}.csv.gz", dtype=str)
    f = f[(f.market == "um") & (f.kind == kind)]
    if interval:
        f = f[f.interval == interval]
    m = f.date.str.len() == 7
    keep = (m & (f.date >= a[:7]) & (f.date <= b[:7])) | (~m & (f.date >= a) & (f.date <= b))
    return f[keep].sort_values("date").groupby("symbol")["key"].apply(list).to_dict()


def bodies(keys):
    return [(ARCH / "raw" / k).read_bytes() for k in keys if (ARCH / "raw" / k).exists()]


def hourly(job):
    sym, keys, fkeys, a, b = job
    raw = bodies(keys)
    if not raw:
        return []
    f = pd.concat([ca.read_klines(x, "1h") for x in raw], ignore_index=True).drop_duplicates("bar_end").sort_values("bar_end")
    f = f[(f.trades > 0) & (f.bar_end > pd.Timestamp(a)) & (f.bar_end <= pd.Timestamp(b))]
    if f.empty:
        return []
    hole = f.bar_end.diff() > pd.Timedelta(days=5)
    jump = np.log(f.close / f.close.shift(1)).abs() > np.log(3)
    pause = jump & (f.bar_end.diff() > H1)                      # after a pause: read as a new unit of the price
    seg = (hole | (pause if not BOOK_ALL else False)).cumsum()
    seen = [(sym, str(t), float(x), bool(q)) for t, x, q in zip(f.bar_end[jump], (f.close / f.close.shift(1))[jump], pause[jump], strict=True)]
    fu = bodies(fkeys)
    rate = pd.Series(dtype=float, index=pd.DatetimeIndex([]))
    if fu:
        t = pd.concat([ca.read_zip_csv(x) for x in fu], ignore_index=True)
        rate = t["last_funding_rate"].groupby(ca.to_utc(t["calc_time"]).dt.round("1h").to_numpy()).last()
    out = []
    for i, g in f.groupby(seg):
        g = g.set_index("bar_end")
        r = rate[(rate.index >= g.index[0]) & (rate.index <= g.index[-1])]
        out.append((sym if i == 0 else f"{sym}#{i + 1}", sym, g["close"].astype("float32"), g["quote_volume"], g["taker_buy_quote"], r,
                    seen if i == 0 else []))
    return out


def spread(job):
    sym, keys, hours, a, b = job
    raw = bodies(keys)
    if not raw:
        return sym, None
    f = pd.concat([ca.read_klines(x, "5m") for x in raw], ignore_index=True).drop_duplicates("bar_end").set_index("bar_end")
    f = f[f.trades > 0]
    grid = pd.date_range(pd.Timestamp(a) + pd.Timedelta(minutes=5), b, freq="5min")
    f = f.reindex(grid)
    gap = costs.bar_gap(f.volume.to_numpy(), f.quote_volume.to_numpy(), f.taker_buy_base.to_numpy(), f.taker_buy_quote.to_numpy(),
                        f.close.to_numpy())
    x = {k: f[k].to_numpy("float32") for k in ("open", "high", "low", "close")}
    day = costs.day_values(gap.astype("float32"), x["open"], x["high"], x["low"], x["close"])
    med = pd.Series(day).rolling(30, min_periods=1).median().to_numpy()
    rec = costs.last_bars(gap[:, None])[:, 0]
    out = {}
    for h in hours:
        at = np.arange(len(day)) * 288 + (287 if h == 0 else h * 12 - 1)      # bar that ends at the decision
        m = med if h == 0 else np.r_[np.nan, med[:-1]]
        out[h] = np.fmax(np.fmax(m, rec[at]), .5e-4 * np.where(np.isfinite(m) | np.isfinite(rec[at]), 1, np.nan))
    return sym, out


def metrics(job):
    sym, keys, hours = job
    want = {h: ("23:55" if h == 0 else f"{h - 1:02d}:55") for h in hours}
    out = {h: {} for h in hours}
    for k in keys:
        p = ARCH / "raw" / k
        if not p.exists():
            continue
        with zipfile.ZipFile(io.BytesIO(p.read_bytes())) as zf:
            lines = zf.read(zf.namelist()[0]).decode().splitlines()
        head = lines[0].split(",")
        ix = [head.index(c) for c in ("create_time", "sum_open_interest", "count_long_short_ratio", "count_toptrader_long_short_ratio")]
        rows = sorted(x.split(",") for x in lines[1:] if x)
        for h, hm in want.items():
            lo = f"{(int(hm[:2])):02d}:00"
            best = None
            for r in rows:
                t = r[ix[0]]
                if lo <= t[11:16] <= hm:
                    best = r
            if best:
                d = pd.Timestamp(best[ix[0]][:10])
                out[h][d + pd.Timedelta(days=1) if h == 0 else d + pd.Timedelta(hours=h)] = [
                    float(best[i]) if best[i] not in ("", '""') else np.nan for i in ix[1:]]
    return sym, out


def main():
    out, a, b, hours = Path(sys.argv[1]), sys.argv[2], sys.argv[3], [int(x) for x in sys.argv[4].split(",")]
    guard(b)
    uni = pd.read_csv(ARCH / "plan/universe.csv") if (ARCH / "plan/universe.csv").exists() else None
    ks, fs = listing("klines", "1h", "A", a, b), listing("fundingRate", None, "A", a, b)
    if uni is not None and "excluded" in uni:
        bad = set(uni[(uni.market == "um") & uni.excluded.notna()].symbol)
        ks = {k: v for k, v in ks.items() if k not in bad}
    ks = {k: v for k, v in ks.items() if k.replace("USDTSETTLED", "").replace("USDT", "") not in NOT}
    with ProcessPoolExecutor(4) as pool:
        got = [x for y in pool.map(hourly, [(s, k, fs.get(s, []), a, b) for s, k in ks.items()], chunksize=8) for x in y]
        plain = {n for n, *_ in got}
        got = [x for x in got if not (x[1].endswith("SETTLED") and x[1].replace("SETTLED", "") in plain)]
        names, syms = [x[0] for x in got], {x[0]: x[1] for x in got}
        grid = pd.date_range(pd.Timestamp(a) + H1, b, freq="1h")
        fr = lambda i, fill=np.nan: pd.DataFrame({x[0]: x[i] for x in got}).reindex(grid).fillna(fill) if fill == 0 else pd.DataFrame(  # noqa: E731
            {x[0]: x[i] for x in got}).reindex(grid)
        close, quote, buy, fund = fr(2), fr(3, 0), fr(4, 0), fr(5, 0)
        dayq = quote.rolling(24).sum().iloc[23::24].rolling(30, min_periods=30).median()
        need = sorted({syms[n] for n in names if (dayq[n] >= 8e6).any()})
        s5, me = listing("klines", "5m", "B", a, b), listing("metrics", None, "A", a, b)
        hs = dict(pool.map(spread, [(s, s5.get(s, []), hours, a, b) for s in need], chunksize=2))
        mt = dict(pool.map(metrics, [(s, me.get(s, []), hours) for s in need], chunksize=2))
    cf, last = close.ffill(limit=24), close.ffill()
    cs = fund.cumsum()
    for h in hours:
        o = out / f"h{h:02d}"
        o.mkdir(parents=True, exist_ok=True)
        at = np.arange(23 + h, len(grid), 24)
        ix = grid[at]
        nxt, nx2 = at + 1, at + 25

        def take(f, i):
            v = np.full((len(i), f.shape[1]), np.nan)
            ok = i < len(f)
            v[ok] = f.to_numpy()[i[ok]]
            return v
        t = {"close": cf.iloc[at].to_numpy(), "fill": take(cf, nxt), "fill_last": take(last, nxt),
             "quote": quote.rolling(24).sum().iloc[at].to_numpy(), "buy": buy.rolling(24).sum().iloc[at].to_numpy(),
             "funding_day": fund.rolling(24).sum().iloc[at].to_numpy(), "funding_held": np.nan_to_num(take(cs, nx2) - take(cs, nxt))}
        for k, v in t.items():
            pd.DataFrame(v, ix, names, dtype="float64").to_parquet(o / f"{k}.parquet")
        d0 = pd.date_range(pd.Timestamp(a) + pd.Timedelta(days=1 if h == 0 else 0, hours=h), periods=len(grid) // 24, freq="D")
        H = pd.DataFrame({n: pd.Series(hs[syms[n]][h], d0) for n in names if hs.get(syms[n]) is not None}).reindex(ix)
        H.where(cf.iloc[at][H.columns].notna().to_numpy()).to_parquet(o / "hs.parquet")
        for j, k in enumerate(("oi", "ls_all", "ls_top")):
            pd.DataFrame({n: pd.Series({d: v[j] for d, v in mt[syms[n]][h].items()}, dtype=float) for n in names if syms[n] in mt}
                         ).reindex(ix).replace(0, np.nan).to_parquet(o / f"{k}.parquet")
    jumps = pd.DataFrame([j for x in got for j in x[6]], columns=["symbol", "bar_end", "ratio", "after_pause"])
    jumps.to_csv(out / "jumps.csv", index=False)
    print("jumps beyond threefold:\n", jumps.to_string())
    print("coins", len(names), "with spreads", len(need), "new names after a hole or jump",
          [n for n in names if "#" in n], grid[0], grid[-1])


if __name__ == "__main__":
    main()
