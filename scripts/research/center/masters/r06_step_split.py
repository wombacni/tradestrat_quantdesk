# ruff: noqa: E501
"""masters-r06: does the known coin trend rule earn its money in the coins with a large price step?

Plan: docs/research/center/departments/masters/rounds/masters-r06.md, "Plan of the one look". Stages, in this order:
``steps`` | ``tests`` | ``check`` | ``error`` | ``look``. Nothing about a half's return, sign or ratio is printed before ``look``,
and ``look`` refuses to run unless the three stages before it passed with exactly this code and these settings.
"""
import datetime as dt
import hashlib
import json
import os
import subprocess
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import yaml

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "scripts/research/neutral"))
import crypto_books as cb  # noqa: E402

SET = ROOT / "config/research/ma_coin_trend_step.yaml"
TEST = Path(__file__).with_name("test_r06_step_split.py")
C = yaml.safe_load(SET.read_text())
STORE = Path(os.environ.get("QUANTDESK_STORE", "/nonexistent"))
OUT = STORE / C["out"]
A, Z = C["judged"]
DEC = 12                                                       # prices as whole numbers of 10^-12
DAY_MS = 86_400_000


# ---------------------------------------------------------------- price step
def whole(text):
    """Price text to a whole number of 10^-DEC, without a float in between."""
    a, _, b = text.partition(".")
    b = b.rstrip("0")
    if len(b) > DEC or not (a + b).isdigit():
        raise ValueError(text)
    return int(a) * 10**DEC + int(b.ljust(DEC, "0") or 0)


def candidates():
    return sorted(m * 10**e for e in range(0, DEC + 7) for m in C["step"]["multiples"] if m * 10**e < 2**62)


def step_days(day, px, first, last):
    """Step for each day D in first..last (day numbers) from the prices of D-7 to D-1; whole numbers in, price units out."""
    s = C["step"]
    n = last - first + 1
    k = s["days"]
    lo = first - k                                             # first day whose prices can matter
    m = (day >= lo) & (day < last) & (px > 0)
    d, p = day[m] - lo, px[m]
    size = n + k
    roll = lambda x: np.r_[0, np.cumsum(x)][np.arange(n) + k] - np.r_[0, np.cumsum(x)][np.arange(n)]  # noqa: E731
    cnt = roll(np.bincount(d, minlength=size)[:size])
    out = np.full(n, np.nan)
    top = p.max() if len(p) else 0
    for c in candidates():                                     # ascending: the largest that holds stays
        if c > top:
            break
        good = roll(np.bincount(d[p % c == 0], minlength=size)[:size])
        hit = (cnt >= s["least_prices"]) & (good >= s["share_on_grid"] * cnt - 1e-9)
        out[hit] = c / 10**DEC
    return pd.Series(out).ffill(limit=s["keep_days"]).to_numpy()


def raw_prices(sym):
    base = STORE / C["raw"]
    s = C["step"]
    files = [f for f in (base / "monthly/klines" / sym / "1h").glob("*.zip") if s["first_file_month"] <= f.stem[-7:] <= s["last_file_month"]]
    files += [f for f in (base / "daily/klines" / sym / "1h").glob("*.zip") if s["first_file_month"] <= f.stem[-10:-3] <= s["last_file_month"]]
    seen, day, px = set(), [], []
    for f in sorted(files):
        with zipfile.ZipFile(f) as z:
            text = z.read(z.namelist()[0]).decode()
        for r in text.splitlines():
            x = r.split(",")
            if not x[0].isdigit() or int(x[8]) <= 0 or x[0] in seen:
                continue
            seen.add(x[0])
            t = int(x[0])
            assert 1_500_000_000_000 < t < 1_735_689_600_000, (sym, f.name)      # milliseconds, before 2025
            day += [t // DAY_MS] * 4
            px += [whole(v) for v in x[1:5]]
    return np.array(day, dtype=np.int64), np.array(px, dtype=np.int64)


def symbol(coin):
    return coin.split("#")[0]


# ---------------------------------------------------------------- panel, measure, split
def load(part):
    end = dt.datetime.combine(dt.date.fromisoformat(C["last_row"]), dt.time(23, 59))
    out = {}
    for f in sorted((STORE / C["panel"] / part).glob("*.parquet")):
        v = pq.read_table(f, filters=[("__index_level_0__", "<=", end)]).to_pandas()
        assert isinstance(v.index, pd.DatetimeIndex) and v.index.max() <= pd.Timestamp(end), f
        out[f.stem] = v
    cols = out["close"].columns
    return {k: v.reindex(columns=cols) for k, v in out.items()}


def measure(close0, steps):
    """Step over the last close before D 00:00 over the deviation of 30 daily log returns to that close. close0: closes at 00:00."""
    last = close0.ffill()
    sd = np.log(close0).diff().rolling(C["measure"]["returns"], min_periods=C["measure"]["least"]).std()
    t = pd.DataFrame({c: steps[symbol(c)] if symbol(c) in steps else np.nan for c in close0.columns}, index=steps.index)
    t = t.reindex(close0.index.normalize())
    t.index = close0.index
    m = (t / last / sd).replace([np.inf, -np.inf], np.nan)
    return m.set_axis(m.index.normalize())


def above_middle(x, ok):
    """1 above the middle one of the coins in ok, 0 at or below it or without a value; nan outside ok."""
    x = x.where(ok)
    return x.gt(x.median(axis=1), axis=0).astype(float).where(ok)


def part(P, M):
    """One part: rule untouched, then per coin and day its half and its gains and costs."""
    R = cb.returns(P)
    ok = cb.signals(P)[1]
    h = cb.scaled(cb.raw_weights(P)[0]["trend"], P, R)
    m = M.reindex(P["close"].index.normalize())[P["close"].columns].set_axis(P["close"].index)
    med = P["quote"].rolling(cb.CFG["universe"]["median_days"], min_periods=cb.CFG["universe"]["median_days"]).median()
    big, more = above_middle(m, ok), above_middle(med, ok)
    side = cb.CFG["fee_bp_side"] * 1e-4 + P["hs"].ffill(limit=5).fillna(20e-4)
    gain = h * R.fillna(0) - h * P["funding_held"].fillna(0)
    cost = h.diff().abs().fillna(0) * side
    return {"h": h, "ok": ok, "m": m.where(ok), "big": big, "more": more, "side": side, "gain": gain, "cost": cost,
            "med": med.where(ok), "past": np.log(P["close"] / P["close"].shift(C["link"]["days"])).where(ok),
            "whole": cb.book(h, P, R)}


def sums(p):
    """Daily table of one part. A coin that left the 60 keeps its last half until it comes back."""
    b, v = p["big"].ffill(), p["more"].ffill()
    out = {("whole", "net"): p["whole"].net, ("whole", "cost"): p["whole"].cost, ("whole", "money"): p["h"].abs().sum(axis=1)}
    masks = {"large": b == 1, "small": b == 0, "large_more": (b == 1) & (v == 1), "small_more": (b == 0) & (v == 1),
             "large_less": (b == 1) & (v == 0), "small_less": (b == 0) & (v == 0)}
    for k, x in masks.items():
        g, c = p["gain"].where(x).sum(axis=1), p["cost"].where(x).sum(axis=1)
        out[k, "net"], out[k, "cost"] = g - c, c
        if k in ("large", "small"):
            own = p["h"].where(x, 0.0)
            cc = (own.diff().abs().fillna(0) * p["side"]).sum(axis=1)
            out[k, "money"], out[k, "charged"], out[k, "charge"] = own.abs().sum(axis=1), g - cc, cc
    d = pd.DataFrame(out)
    return d.set_axis(d.index.normalize())


def average(tables):
    return sum(t.reindex(tables[0].index) for t in tables) / len(tables)


def gap(tables):
    """Check B on the average and on every part."""
    return max(float((t["large", "net"] + t["small", "net"] - t["whole", "net"]).abs().loc[A:Z].max()) for t in [*tables, average(tables)])


def ratio(x):
    return cb.sr(x)


def drawn_error(a, b, demean):
    """Deviation of the lead over circular blocks of days, both halves drawn together."""
    e = C["error"]
    x = pd.concat([a, b], axis=1).to_numpy(float)
    assert np.isfinite(x).all()
    if demean:
        y = pd.DataFrame(x).groupby(a.index.year.to_numpy()).transform("mean").to_numpy()
        x = x - y
    n = len(x)
    rng = np.random.default_rng(e["seed"])
    got = []
    for _ in range(0, e["draws"], 500):
        s = rng.integers(0, n, (min(500, e["draws"]), -(-n // e["block"])))
        i = ((s[:, :, None] + np.arange(e["block"])) % n).reshape(len(s), -1)[:, :n]
        z = x[i]
        r = z.mean(axis=1) / z.std(axis=1, ddof=1) * 365**.5
        got.append(r[:, 0] - r[:, 1])
    return float(np.concatenate(got).std(ddof=1))


# ---------------------------------------------------------------- stages
def stamp():
    return hashlib.sha256(b"".join(f.read_bytes() for f in (Path(__file__), SET, TEST))).hexdigest()[:16]


def save(name, d):
    OUT.mkdir(parents=True, exist_ok=True)
    d = {**d, "code": stamp(), "at": dt.datetime.now(dt.UTC).isoformat(timespec="seconds")}
    (OUT / f"{name}.json").write_text(json.dumps(d, indent=1))
    print(json.dumps(d, indent=1))


def passed(name):
    f = OUT / f"{name}.json"
    d = json.loads(f.read_text()) if f.exists() else {}
    if not d.get("ok") or d.get("code") != stamp():
        raise SystemExit(f"stage {name} has not passed with this code and these settings")
    return d


def do_steps():
    used, close = set(), {}
    for h in C["parts"]:
        P = load(h)
        ok = cb.signals(P)[1].loc[A:]
        used |= {symbol(c) for c in ok.columns[ok.any()]}
    del close
    first, last = pd.Timestamp("2021-01-01"), pd.Timestamp(C["last_row"])
    a, b = first.value // (DAY_MS * 10**6), last.value // (DAY_MS * 10**6)
    t = {}
    for s in sorted(used):
        t[s] = step_days(*raw_prices(s), a, b)
    T = pd.DataFrame(t, index=pd.date_range(first, last, freq="D"))
    OUT.mkdir(parents=True, exist_ok=True)
    T.to_parquet(OUT / "steps.parquet")
    print("symbols that were in the 60:", len(used), "| days", len(T), "| no step at all:", [s for s in T if T[s].isna().all()])
    print("changes of step a symbol, middle and most:", (T.ffill().diff().abs() > 0).sum().quantile([.5, 1]).tolist())


def built():
    T = pd.read_parquet(OUT / "steps.parquet")
    M = measure(load("h00")["close"], T)
    return [part(load(h), M) for h in C["parts"]]


def do_tests():
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", str(TEST)], capture_output=True, text=True, cwd=ROOT)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "tests.txt").write_text(r.stdout + r.stderr)
    save("tests", {"ok": r.returncode == 0, "last_line": (r.stdout.strip().splitlines() or [""])[-1]})
    if r.returncode:
        print(r.stdout[-3000:])


def do_check():
    passed("tests")
    t = [sums(p) for p in built()]
    x = average(t)["whole", "net"].loc[A:Z]
    r, g = float(ratio(x)), gap(t)
    save("check", {"ok": abs(r - C["known_ratio"]) <= C["known_within"] and g <= C["gap_most"], "A_ratio_whole": round(r, 4), "days": len(x),
                   "B_largest_gap": g})


def do_error():
    passed("check")
    ps = built()
    b = average([sums(p) for p in ps]).loc[A:Z]
    lo, sm = b["large", "net"], b["small", "net"]
    year = lambda s: s - s.groupby(s.index.year).transform("mean")  # noqa: E731
    e = drawn_error(lo, sm, True)
    held = sum(int(p["ok"].loc[A:Z].to_numpy().sum()) for p in ps)
    miss = sum(int((p["ok"] & p["m"].isna()).loc[A:Z].to_numpy().sum()) for p in ps) / held
    n = pd.concat([p["big"].loc[A:Z].sum(axis=1) for p in ps])
    save("error", {"ok": miss <= C["most_missing"], "error": round(e, 4), "link": round(float(year(lo).corr(year(sm))), 3),
                   "swing_large": round(float(year(lo).std() * 365**.5), 4), "swing_small": round(float(year(sm).std() * 365**.5), 4),
                   "share_without_measure": round(miss, 5), "coins_large_middle": float(n.median()), "coin_days_all_parts": held,
                   "bar": round(max(C["bar"]["least"], C["bar"]["errors"] * e), 4)})


def spearman(a, b):
    x, y = a.where(b.notna()), b.where(a.notna())
    return x.rank(axis=1).corrwith(y.rank(axis=1), axis=1)


def stays(ps):
    runs, still = [], {k: [0, 0] for k in C["stay_after"]}
    for p in ps:
        s = p["big"].loc[A:Z].fillna(-1).to_numpy()
        for j in range(s.shape[1]):
            cut = np.flatnonzero(np.diff(s[:, j])) + 1
            at = np.r_[0, cut, len(s)]
            runs += [e - a for a, e in zip(at[:-1], at[1:], strict=True) if s[a, j] >= 0]
        for k in still:
            both = (s[k:] >= 0) & (s[:-k] >= 0)
            still[k][0] += int((both & (s[k:] == s[:-k])).sum())
            still[k][1] += int(both.sum())
    return {"stay_middle_days": float(np.median(runs)), "stay_mean_days": round(float(np.mean(runs)), 1),
            **{f"still_after_{k}": round(a / n, 3) for k, (a, n) in still.items()}}


def do_look():
    err, chk = passed("error"), passed("check")
    if (OUT / "look.json").exists() and "--again" not in sys.argv:
        raise SystemExit("the look has been taken")
    ps = built()
    t = [sums(p) for p in ps]
    b = average(t)
    b.set_axis(["_".join(c) for c in b.columns], axis=1).loc[A:Z].to_parquet(OUT / "daily.parquet")
    b = b.loc[A:Z]
    N = lambda k, c="net": b[k, c]  # noqa: E731
    lead = lambda x, y: float(ratio(x) - ratio(y))  # noqa: E731
    bar = max(C["bar"]["least"], C["bar"]["errors"] * drawn_error(N("large"), N("small"), True))
    assert abs(bar - err["bar"]) < 1e-3
    d = {"ratio_large": ratio(N("large")), "ratio_small": ratio(N("small")), "lead": lead(N("large"), N("small")),
         "charged_large": ratio(N("large", "charged")), "charged_small": ratio(N("small", "charged")),
         "lead_charged": lead(N("large", "charged"), N("small", "charged")),
         "more_large": ratio(N("large_more")), "more_small": ratio(N("small_more")), "lead_more": lead(N("large_more"), N("small_more")),
         "less_large": ratio(N("large_less")), "less_small": ratio(N("small_less")), "lead_less": lead(N("large_less"), N("small_less")),
         "bar": bar, "error": err["error"], "A": chk["A_ratio_whole"], "B": chk["B_largest_gap"]}
    v = {"lead_at_bar": d["lead"] >= bar, "charged_at_bar": d["lead_charged"] >= bar, "more_above_zero": d["lead_more"] > 0,
         "less_above_zero": d["lead_less"] > 0, "checks": chk["ok"]}
    d["error_real_days"] = drawn_error(N("large"), N("small"), False)
    d["lead_double_cost"] = lead(N("large") - N("large", "cost"), N("small") - N("small", "cost"))
    for k in ("whole", "large", "small"):
        x, eq = N(k), (1 + N(k)).cumprod()
        d[k] = {"gain_a_year": x.mean() * 365, "part_of_gain": x.sum() / N("whole").sum(), "swing": x.std() * 365**.5,
                "largest_loss": (eq / np.maximum(eq.cummax(), 1) - 1).min(), "cost_a_year": N(k, "cost").mean() * 365, "money": N(k, "money").mean(),
                "ratio": ratio(x), "by_year": {int(y): round(float(ratio(g)), 2) for y, g in x.groupby(x.index.year)}}
        if k != "whole":
            d[k]["charge_a_year"] = N(k, "charge").mean() * 365
    d["lead_by_year"] = {y: round(d["large"]["by_year"][y] - d["small"]["by_year"][y], 2) for y in d["large"]["by_year"]}
    for k, y in (("past112", "past"), ("volume", "med")):
        s = pd.concat([spearman(p["m"], p[y]).loc[A:Z] for p in ps])
        d[f"link_{k}"], d[f"link_{k}_size"] = s.mean(), s.abs().mean()
    vol = [cb.signals(load(h))[2].where(p["ok"]) for h, p in zip(C["parts"], ps, strict=True)]
    s = pd.concat([spearman(p["m"], x).loc[A:Z] for p, x in zip(ps, vol, strict=True)])
    d["link_deviation"], d["link_deviation_size"] = s.mean(), s.abs().mean()
    d.update(stays(ps))
    miss = [(p["ok"] & p["m"].isna()).loc[A:Z] for p in ps]
    d["coin_days_without"], d["coins_without"] = int(sum(m.to_numpy().sum() for m in miss)), int(np.any([m.any().to_numpy() for m in miss], axis=0).sum())
    num = lambda x: {k: num(y) for k, y in x.items()} if isinstance(x, dict) else (x if isinstance(x, (int, str)) else float(f"{float(x):.5g}"))  # noqa: E731
    save("look", {"passes": all(v.values()), "verdict": {k: bool(x) for k, x in v.items()}, "trend_found_twice": bool(abs(d["link_past112"]) > C["link"]["twice_above"]),
                  **num(d)})


if __name__ == "__main__":
    {"steps": do_steps, "tests": do_tests, "check": do_check, "error": do_error, "look": do_look}[sys.argv[1]]()
