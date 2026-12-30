# ruff: noqa: E501
"""Checker's own recomputation of the look ``ma_coin_trend_step`` (masters-r06), written from the plan's text.

``python recheck_ma_coin_trend_step.py book|step|split``. Daily series go to the scratch folder only.
No row labelled after 30 December 2024 is loaded. Choices where the text is open are marked CHOICE.
"""
import io
import json
import os
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

STORE = Path(os.environ["QUANTDESK_STORE"])
PANEL = STORE / "nl_results/coin_neutral/panel"
RAW = STORE / "ext/crypto_archive/raw/data/futures/um"
OUT = Path("/private/tmp/claude-501/s/873273256953/scratchpad/masters-r06/checker")
HOURS = [0, 6, 12, 18]
CUT = pd.Timestamp("2024-12-31")                      # rows at or after this are never loaded
FIRST, LAST = pd.Timestamp("2021-03-01"), pd.Timestamp("2024-12-29")
SPEEDS = [7, 14, 28, 56, 112]
SCALE = 10 ** 10                                      # prices as whole numbers of 1e-10
STEPS = np.array(sorted(m * 10 ** k for k in range(0, 16) for m in (1, 2, 5)), dtype=np.int64)


def load(h, name):
    t = pq.read_table(PANEL / f"h{h:02d}" / f"{name}.parquet", filters=[("__index_level_0__", "<", CUT)])
    f = t.to_pandas()
    if "__index_level_0__" in f.columns:
        f = f.set_index("__index_level_0__")
    assert f.index.max() < CUT and f.index.is_monotonic_increasing, f.index.max()
    f.index = f.index.normalize()                     # the row's date is the day D of the decision
    assert f.index.is_unique
    return f


def judged(s):
    return s[(s.index >= FIRST) & (s.index <= LAST)]


def ratio(x):
    return float(np.mean(x) / np.std(x, ddof=1) * np.sqrt(365))


def part(h, sign_mode="zero"):
    close, quote, hs, fl, fh = (load(h, n) for n in ("close", "quote", "hs", "fill_last", "funding_held"))
    hs = hs.reindex(columns=close.columns)
    assert close.index.equals(quote.index) and close.index.equals(hs.index) and close.index.equals(fl.index)
    dev = np.log(close).diff().rolling(30, min_periods=25).std()  # log first, then difference (rounding only)
    med = quote.rolling(30, min_periods=30).median()              # CHOICE: full 30 rows
    ok0 = (med >= 1e7) & (close.notna().cumsum() >= 60) & hs.notna() & close.notna()   # CHOICE: a close and a spread that day
    ok = ok0 & (med.where(ok0).rank(axis=1, ascending=False, method="first") <= 60)
    signs = [np.sign(close / close.shift(k) - 1) for k in SPEEDS]
    stack = np.stack([s.to_numpy() for s in signs])
    n = np.isfinite(stack).sum(0)
    if sign_mode == "skip":                                       # mean of the signs that exist (0.915)
        score = np.where(n > 0, np.nansum(stack, 0) / np.maximum(n, 1), np.nan)
    elif sign_mode == "zero":
        score = np.nansum(stack, 0) / len(SPEEDS)
    else:                                                         # all five needed
        score = np.where(n == len(SPEEDS), np.nansum(stack, 0) / len(SPEEDS), np.nan)
    score = pd.DataFrame(score, close.index, close.columns)
    iv = (1 / dev.where(dev > 0)).where(ok)
    w = (score * iv).div(iv.sum(axis=1, min_count=1), axis=0).fillna(0.0)
    ret = (fl.shift(-1) / fl - 1).where(close.notna())
    gain = (w * ret.fillna(0)).sum(axis=1).where(iv.sum(axis=1) > 0)
    vol = gain.ewm(span=60, min_periods=40).std() * np.sqrt(365)
    gross = w.abs().sum(axis=1)
    k = np.minimum(0.15 / vol.shift(2), 3 / gross.where(gross > 0))
    k = k.where(vol.shift(2).notna(), 0).fillna(0.0)
    p = w.mul(k, axis=0)
    c = 5e-4 + hs.ffill(limit=5).fillna(20e-4)
    return {"p": p, "c": c, "ret": ret.fillna(0.0), "fh": fh.fillna(0.0), "ok": ok, "med": med, "close": close}


def sums(x, mask=None, own=False):
    """Daily gain, funding, cost of the coins in mask; own=True charges every change of the half's own positions."""
    p = x["p"]
    m = 1.0 if mask is None else mask.astype(float)
    pm = p * m
    gain = (pm * x["ret"]).sum(axis=1)
    fund = -(pm * x["fh"]).sum(axis=1)
    if own:
        cost = (x["c"] * (pm - pm.shift(1).fillna(0)).abs()).sum(axis=1)
    else:
        cost = (x["c"] * (p - p.shift(1).fillna(0)).abs() * m).sum(axis=1)
    return pd.DataFrame({"gain": gain, "fund": fund, "cost": cost, "net": gain + fund - cost})


def avg(frames):
    return judged(sum(frames) / len(frames))


def book():
    res = {}
    for mode in ("skip", "zero", "all"):
        parts = {h: part(h, mode) for h in HOURS}
        d = avg([sums(parts[h]) for h in HOURS])
        res[mode] = {"days": len(d), "net": ratio(d.net), "before_costs": ratio(d.gain + d.fund), "ret_year": float(d.net.mean() * 365),
                     "swing": float(d.net.std() * np.sqrt(365))}
        if mode == "zero":                                        # CHOICE: a missing sign counts as zero (gives the known 0.922)
            d.to_parquet(OUT / "book.parquet")
            pd.to_pickle(parts, OUT / "parts.pkl")
    (OUT / "book.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


# ---------------------------------------------------------------- price step
def files(sym):
    out = []
    for tier, width in (("monthly", 7), ("daily", 10)):
        for p in sorted((RAW / tier / "klines" / sym / "1h").glob("*.zip")):
            date = p.stem[len(sym) + len("-1h-"):]
            assert len(date) == width, p
            if date[:7] <= "2024-12":
                out.append(p)
    return out


def to_int(s):
    """Decimal text to a whole number of 1e-10, exactly."""
    a = s.str.partition(".")
    frac = a[2].str.rstrip("0")
    assert frac.str.len().max() <= 10 or pd.isna(frac.str.len().max())
    return (a[0] + frac.str.pad(10, side="right", fillchar="0")).astype("int64").to_numpy()


def read_raw(path):
    with zipfile.ZipFile(path) as z:
        body = z.read(z.namelist()[0])
    head = 0 if body[:9] == b"open_time" else None
    f = pd.read_csv(io.BytesIO(body), header=head, dtype=str, usecols=[0, 1, 2, 3, 4, 8])
    f.columns = ["t", "o", "h", "l", "c", "n"]
    return f


def steps_of(sym):
    """For each day D: step from days D-7..D-1; two readings of 'under 48' (prices, or hours)."""
    fs = files(sym)
    if not fs:
        return sym, None
    f = pd.concat([read_raw(p) for p in fs], ignore_index=True)
    t = pd.to_datetime(f.t.astype("int64"), unit="ms")
    f = f.assign(t=t)
    f = f[f.t < CUT - pd.Timedelta(days=1)].drop_duplicates("t")
    f = f[f.n.astype("int64") > 0].sort_values("t")
    if f.empty:
        return sym, None
    px = np.stack([to_int(f[k]) for k in "ohlc"], axis=1)
    day = f.t.dt.normalize()
    hit = np.stack([(px % s == 0).sum(axis=1) for s in STEPS], axis=1)
    g = pd.DataFrame(hit).groupby(day.to_numpy()).sum()
    hours = pd.Series(1, index=day.to_numpy()).groupby(level=0).sum()
    grid = pd.date_range(g.index[0], CUT - pd.Timedelta(days=1))
    g = g.reindex(grid, fill_value=0)
    hours = hours.reindex(grid, fill_value=0)
    seven = g.rolling(7, min_periods=1).sum().shift(1).to_numpy()
    nh = hours.rolling(7, min_periods=1).sum().shift(1).to_numpy()
    out = {}
    for name, least in (("prices", 12), ("hours", 48)):           # CHOICE: headline reads "48 prices" (= 12 hours)
        step = np.full(len(grid), np.nan)
        last, at = np.nan, -999
        for i in range(len(grid)):
            n = nh[i] * 4 if np.isfinite(nh[i]) else 0
            if np.isfinite(nh[i]) and nh[i] >= least:
                good = np.nonzero(seven[i] * 100 >= 99 * n)[0]
                if len(good):
                    last, at = STEPS[good[-1]] / SCALE, i
                    step[i] = last
            elif i - at <= 30:
                step[i] = last
        out[name] = pd.Series(step, grid)
    return sym, pd.DataFrame(out)


def step():
    parts = pd.read_pickle(OUT / "parts.pkl")
    names = sorted({c for x in parts.values() for c in x["ok"].columns[x["ok"].any()]})
    syms = sorted({n.split("#")[0] for n in names})
    with ProcessPoolExecutor(6) as pool:
        got = dict(pool.map(steps_of, syms, chunksize=2))
    pd.to_pickle(got, OUT / "steps.pkl")
    print("coins ever held", len(names), "symbols", len(syms), "without files", [s for s, v in got.items() if v is None])


def measure(parts, reading="prices"):
    got = pd.read_pickle(OUT / "steps.pkl")
    close = parts[0]["close"]                                       # h00 row D: close of the bar ending D 00:00
    dev = np.log(close).diff().rolling(30, min_periods=25).std()
    st = pd.DataFrame({n: got[n.split("#")[0]][reading] for n in close.columns if got.get(n.split("#")[0]) is not None})
    st = st.reindex(index=close.index, columns=close.columns)
    # Corrected after the comparison: 'last close before D 00:00' has no age limit; the first run used the panel's
    # close (at most 24 hours old) and left 123 coin-days of the 2022 holes without a measure.
    return st / close.ffill() / dev.where(dev > 0), st, dev, np.log(close / close.shift(112))


def large_of(x, m):
    v = m.reindex(columns=x["ok"].columns).where(x["ok"])
    mid = v.median(axis=1)
    big = v.gt(mid, axis=0)
    half = big.astype(float).where(x["ok"]).ffill().fillna(0).astype(bool)   # a coin that leaves keeps its last half
    return half, v


def split():
    parts = pd.read_pickle(OUT / "parts.pkl")
    m, st, dev, mom = measure(parts)
    out = {}
    whole, big, small, big_o, small_o = [], [], [], [], []
    cells = {k: [] for k in ("large_more", "small_more", "large_less", "small_less")}
    cnt = dict(coin_days=0, no_measure=0, no_step=0, large=0)
    links, stepdiff = [], None
    halves = {}
    for h, x in parts.items():
        half, v = large_of(x, m)
        halves[h] = half.where(x["ok"])
        ok = x["ok"]
        j = (ok.index >= FIRST) & (ok.index <= LAST)
        cnt["coin_days"] += int(ok[j].sum().sum())
        cnt["no_measure"] += int((ok & v.isna())[j].sum().sum())
        cnt["no_step"] += int((ok & st.isna())[j].sum().sum())
        cnt["large"] += int((ok & half)[j].sum().sum())
        whole.append(sums(x))
        big.append(sums(x, half))
        small.append(sums(x, ~half))
        big_o.append(sums(x, half, own=True))
        small_o.append(sums(x, ~half, own=True))
        vol = x["med"].where(ok)
        more = vol.gt(vol.median(axis=1), axis=0)
        more = more.astype(float).where(ok).ffill().fillna(0).astype(bool)
        cells["large_more"].append(sums(x, half & more))
        cells["small_more"].append(sums(x, ~half & more))
        cells["large_less"].append(sums(x, half & ~more))
        cells["small_less"].append(sums(x, ~half & ~more))
        a, b = v[j], mom.where(ok)[j]
        both = a.notna() & b.notna()
        ra, rb = a.where(both).rank(axis=1), b.where(both).rank(axis=1)
        links.append(ra.corrwith(rb, axis=1))
    W, L, S, Lo, So = avg(whole), avg(big), avg(small), avg(big_o), avg(small_o)
    gap = float((L.net + S.net - W.net).abs().max())
    assert gap < 1e-9, gap
    C = {k: avg(vv) for k, vv in cells.items()}
    # error: circular blocks of 20 days, each year's mean taken out of each half
    pair = np.column_stack([L.net, S.net])
    years = W.index.year
    for y in np.unique(years):
        pair[years == y] -= pair[years == y].mean(axis=0)
    n = len(pair)
    rng = np.random.default_rng(20261230)
    draws = np.empty(10000)
    for i in range(10000):
        idx = ((rng.integers(0, n, int(np.ceil(n / 20)))[:, None] + np.arange(20)) % n).ravel()[:n]
        d = pair[idx]
        r = d.mean(axis=0) / d.std(axis=0, ddof=1) * np.sqrt(365)
        draws[i] = r[0] - r[1]
    err = float(draws.std(ddof=1))

    def stats(d):
        eq = (1 + d.net).cumprod()
        cs = d.net.cumsum()
        return {"ratio": ratio(d.net), "ret_year": float(d.net.mean() * 365), "swing": float(d.net.std() * np.sqrt(365)),
                "largest_loss_compounded": float((eq / eq.cummax().clip(lower=1) - 1).min()),
                "largest_loss_summed": float((cs - cs.cummax().clip(lower=0)).min()),
                "gain_part": float(d.net.sum() / W.net.sum()), "cost_year": float(d.cost.mean() * 365),
                "years": {int(y): ratio(g) for y, g in d.net.groupby(d.index.year)}}
    out["whole"], out["large"], out["small"] = stats(W), stats(L), stats(S)
    out["lead"] = ratio(L.net) - ratio(S.net)
    out["lead_charged"] = ratio(Lo.net) - ratio(So.net)
    out["lead_more_traded"] = ratio(C["large_more"].net) - ratio(C["small_more"].net)
    out["lead_less_traded"] = ratio(C["large_less"].net) - ratio(C["small_less"].net)
    out["cells"] = {k: ratio(v.net) for k, v in C.items()}
    out["error"] = err
    out["bar"] = max(0.43, 1.645 * err)
    out["halves_link"] = float(np.corrcoef(pair.T)[0, 1])
    out["check_B_gap"] = gap
    link = pd.concat(links, axis=1).mean(axis=1)
    out["link_past112_mean"] = float(link.mean())
    out["link_past112_mean_abs"] = float(link.abs().mean())
    out["counts"] = cnt
    out["share_no_measure"] = cnt["no_measure"] / cnt["coin_days"]
    other = measure(parts, "hours")[1]
    stepdiff = sum(int(((other != st) & ~(other.isna() & st.isna()) & x["ok"])[(x["ok"].index >= FIRST) & (x["ok"].index <= LAST)].sum().sum()) for x in parts.values())
    out["coin_days_step_differs_if_48_hours"] = stepdiff
    out["pass"] = bool(out["lead"] >= out["bar"] and out["lead_charged"] >= out["bar"] and out["lead_more_traded"] > 0 and out["lead_less_traded"] > 0)
    pd.DataFrame({"whole": W.net, "large": L.net, "small": S.net, "large_charged": Lo.net, "small_charged": So.net,
                  **{k: v.net for k, v in C.items()}}).to_parquet(OUT / "halves.parquet")
    pd.to_pickle(halves, OUT / "half_of_coin.pkl")
    (OUT / "split.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    {"book": book, "step": step, "split": split}[sys.argv[1]]()
