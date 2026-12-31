"""Checker's own recomputation of crypto-r10 (low resting bid): the plan and the raw 5-minute files.

Uses nothing of r10_look.py. Never opens a file dated after 2024. Writes its figures to the store
(nl_results/center/crypto/r10_checker/), never prices into the repository.

    python scripts/research/center/crypto/r10_check.py
"""

from __future__ import annotations

import csv
import io
import json
import os
import pickle
import re
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[4]
STORE = Path(os.environ.get("QUANTDESK_STORE", ROOT / "data/store"))
CFG = yaml.safe_load((ROOT / "config/research/cr_low_bid.yaml").read_text())
RAW = STORE / "ext/crypto_archive/raw/data"
OUT = STORE / "nl_results/center/crypto/r10_checker"
YEARS = {"2020", "2021", "2022", "2023", "2024"}  # 2025 and 2026 are locked

BAR = 300_000  # ms
HOUR = 12  # bars
DAY = 288
T0 = int(pd.Timestamp("2020-01-01").value // 1_000_000)
TEND = int(pd.Timestamp("2025-01-01").value // 1_000_000)
NB = (TEND - T0) // BAR
SILENT = 5 * DAY


def bar_of(day: str) -> int:
    return int((pd.Timestamp(day).value // 1_000_000 - T0) // BAR)


def stamp(i: int) -> str:
    return str(pd.Timestamp(T0 + int(i) * BAR, unit="ms"))[:16]


def files(market: str, sym: str) -> list[Path]:
    base = RAW / ("futures/um" if market == "um" else "spot") / "monthly/klines" / sym / "5m"
    got = []
    for f in sorted(base.glob("*.zip")):
        m = re.search(r"-5m-(\d{4})-(\d{2})\.zip$", f.name)
        if m and m.group(1) in YEARS:
            got.append(f)
    return got


def load(market: str, sym: str) -> pd.DataFrame | None:
    parts = []
    for f in files(market, sym):
        with zipfile.ZipFile(f) as z:
            raw = z.read(z.namelist()[0])
        head = 0 if raw[:1].isalpha() else None
        d = pd.read_csv(io.BytesIO(raw), header=head, usecols=[0, 1, 2, 3, 4, 7])
        d.columns = ["t", "o", "h", "l", "c", "q"]
        parts.append(d)
    if not parts:
        return None
    d = pd.concat(parts, ignore_index=True)
    d = d[(d.t >= T0) & (d.t < TEND)]
    assert ((d.t - T0) % BAR == 0).all(), f"off-grid stamp in {sym}"
    return d.drop_duplicates("t").sort_values("t")


def grid(d: pd.DataFrame) -> dict:
    i = ((d.t.to_numpy() - T0) // BAR).astype(np.int64)
    g = {}
    for k in "ohlc":
        g[k] = np.full(NB, np.nan)
        g[k][i] = d[k].to_numpy(float)
    g["q"] = np.zeros(NB)
    g["q"][i] = d.q.to_numpy(float)
    return g


def contracts():
    """(name, symbol, asset, frame) per contract: silent over 5 days = a new one, copies dropped."""
    rows = list(csv.DictReader((STORE / "nl_results/crypto_base/dev/coins.csv").open()))
    assets = {r["symbol"]: r["asset"] for r in rows if r["market"] == "um"}
    for n, sym in enumerate(sorted(assets)):
        d = load("um", sym)
        if d is None:
            print("NO FILES", sym)
            continue
        if sym.endswith("SETTLED"):
            plain = load("um", sym[: -len("SETTLED")])
            if plain is not None:
                m = d.merge(plain, on=["t", "o", "h", "l", "c", "q"], how="left", indicator=True)
                before = len(d)
                d = d[(m["_merge"] == "left_only").to_numpy()]
                print(
                    sym,
                    "bars dropped as copies of the plain symbol:",
                    before - len(d),
                    "of",
                    before,
                )
        traded = d.t[d.q > 0].to_numpy()
        if not len(traded):
            continue
        cut = np.flatnonzero(np.diff(traded) > SILENT * BAR) + 1
        for k, run in enumerate(np.split(traded, cut)):
            seg = d[(d.t >= run[0]) & (d.t <= run[-1])]
            yield f"{sym}/{k}", sym, assets[sym], seg
        if n % 50 == 0:
            print("loaded", n, "of", len(assets), flush=True)


def scan(half: str, g: dict, btc_dead: np.ndarray, store: dict, name: str, sym: str, asset: str):
    """One contract in one half: hours it may be drawn, bids touched, fills."""
    lo, hi = (bar_of(x) for x in CFG["halves"][int(half)])
    q = np.where(np.arange(NB) < hi, g["q"], 0.0)  # no bar at `before` or later is read
    traded = q > 0
    if not traded[:hi].any():
        return
    last = int(np.flatnonzero(traded)[-1])
    cq = np.concatenate([[0.0], np.cumsum(q)])
    hours = np.arange(lo, hi, HOUR)  # bar index of each full hour H
    ref_i = hours - CFG["reference_bars_before_hour"]
    vol = cq[ref_i + 1] - cq[np.maximum(ref_i + 1 - DAY, 0)]
    elig = traded[ref_i] & (vol >= CFG["dollars_day"])
    if not elig.any():
        return
    h_el = np.flatnonzero(elig)
    store["elig"][name] = h_el
    ref = g["c"][ref_i[h_el]]
    bid = (1 - CFG["depth"]) * ref
    idx = hours[h_el][:, None] + np.arange(HOUR)[None, :]
    with np.errstate(invalid="ignore"):
        low = np.where(traded[idx], g["l"][idx], np.inf)
    touched = low <= bid[:, None]
    for r in np.flatnonzero(touched.any(axis=1)):
        h = int(h_el[r])
        store["touch"].setdefault(h, []).append(int(np.argmax(touched[r])))
        deep = low[r] <= bid[r] * (1 - CFG["through"])
        if not deep.any():
            store["mere"] += 1
            continue
        big = deep & (q[idx[r]] >= CFG["bar_dollars"])
        if not big.any():
            store["thin"] += 1
            continue
        j = int(np.argmax(big))
        f = int(idx[r, j])
        a = int(ref_i[h])
        own_gap = not traded[a : f + 1].all()
        stand = bool((btc_dead[a:f] & btc_dead[a + 1 : f + 1]).any())
        if own_gap or stand:
            store["gap"] += 1
            continue
        due = f + 1 + CFG["hold_bars"]
        after = np.flatnonzero(traded[due:hi]) if due < hi else np.array([], int)
        ended = cut_off = False
        if len(after):
            s = due + int(after[0])
            px = float(g["o"][s])
        else:
            s, px = due, 0.0
            if last >= hi - SILENT:
                cut_off = True
                px = float(g["c"][last])
            else:
                ended = True
        # five-minute closes while held, the fill bar first, carried over bars without a trade
        stop = min(s, hi)
        path = np.where(traded[f:stop], g["c"][f:stop], np.nan)
        path = pd.Series(path).ffill().to_numpy() / bid[r] - 1
        store["fills"].append(
            dict(
                name=name,
                sym=sym,
                asset=asset,
                h=h,
                bar=j,
                f=f,
                s=s,
                ref=float(ref[r]),
                bid=float(bid[r]),
                low=float(g["l"][f]),
                dollars=float(q[f]),
                close=float(g["c"][f]),
                exit=px,
                ended=ended,
                cut_off=cut_off,
                late=s > due,
                last_px=float(g["c"][last]),
                thin_sale=(not ended) and s < hi and float(q[s]) < CFG["bar_dollars"],
                gross=px / float(bid[r]) - 1,
                path=path.astype(np.float32),
                worst_close=float(np.nanmin(g["c"][a + 1 : f + 1]) / ref[r] - 1),
            )
        )


def collect() -> dict:
    btc = load("um", "BTCUSDT")
    bg = grid(btc)
    btc_dead = ~(bg["q"] > 0)
    st = {h: dict(elig={}, touch={}, fills=[], mere=0, thin=0, gap=0) for h in ("1", "2")}
    for name, sym, asset, d in contracts():
        g = grid(d)
        for half in ("1", "2"):
            scan(half, g, btc_dead, st[half], name, sym, asset)
    # Bitcoin at the same minutes
    bt = bg["q"] > 0
    for half in ("1", "2"):
        hi = bar_of(CFG["halves"][int(half)][1])
        for x in st[half]["fills"]:
            f, s = x["f"], x["s"]
            buy = (bg["h"][f] + bg["l"][f] + bg["c"][f]) / 3
            j = s + int(np.argmax(bt[s:hi])) if s < hi and bt[s:hi].any() else None
            sell = bg["o"][j] if j is not None else bg["c"][int(np.flatnonzero(bt[:hi])[-1])]
            x["btc"] = float(sell / buy - 1)
            x["btc_low"] = float(sell / bg["l"][f] - 1)
    return st


# ---------------------------------------------------------------- the figures
def prepare(half: str, st: dict) -> dict:
    lo, hi = (bar_of(x) for x in CFG["halves"][int(half)])
    nh = (hi - lo) // HOUR
    names = sorted(st["elig"])
    cid = {n: i for i, n in enumerate(names)}
    el = np.zeros((len(names), nh), bool)
    for n, h in st["elig"].items():
        el[cid[n], h] = True
    fills = sorted(st["fills"], key=lambda x: (x["h"], x["name"]))
    per_hour: dict[int, list[int]] = {}
    for i, x in enumerate(fills):
        x["cid"] = cid[x["name"]]
        per_hour.setdefault(x["h"], []).append(i)
    ev, last = -1, None
    for h in sorted(per_hour):
        if last is None or h - last > CFG["event_hours"]:
            ev += 1
        last = h
        for i in per_hour[h]:
            x = fills[i]
            x["event"] = ev
            x["n_hour"] = len(per_hour[h])
            x["crowded"] = len(per_hour[h]) > CFG["crowd"]
            x["cost"] = CFG["cost"] + CFG["crowd_cost"] * x["crowded"]
            x["at_bid"] = sum(1 for j in st["touch"][h] if j <= x["bar"])
            x["year"] = int(stamp(lo + h * HOUR)[:4])
    return dict(
        lo=lo, hi=hi, el=el, n_el=el.sum(axis=0), fills=fills, per_hour=per_hour, n_ev=ev + 1
    )


def lottery(p: dict, draws: int, seed: int) -> list[np.ndarray]:
    """For each draw the indices of the fills the lot of 25 places got."""
    rng = np.random.default_rng(seed)
    fills, el, n_el, lo, places = p["fills"], p["el"], p["n_el"], p["lo"], CFG["places"]
    free_at = [(x["s"] - lo) // HOUR + 1 for x in fills]  # first full hour after the sale
    order = sorted(p["per_hour"])
    out = []
    for _ in range(draws):
        held: dict[int, int] = {}
        got: list[int] = []
        for h in order:
            for c in [c for c, t in held.items() if t <= h]:
                del held[c]
            free = places - len(held)
            if free <= 0:
                continue
            n = int(n_el[h]) - sum(1 for c in held if el[c, h])
            cand = [i for i in p["per_hour"][h] if fills[i]["cid"] not in held]
            m = len(cand)
            if not m:
                continue
            k = min(free, n)
            z = int(rng.hypergeometric(m, n - m, k))
            if not z:
                continue
            pick = cand if z == m else [cand[j] for j in rng.choice(m, z, replace=False)]
            for i in pick:
                held[fills[i]["cid"]] = free_at[i]
                got.append(i)
        out.append(np.array(got, int))
    return out


def event_table(p: dict, lots: list[np.ndarray], val: np.ndarray, keep: np.ndarray | None = None):
    """Sum over draws of the event means, and the number of draws that met each event."""
    ev = np.array([x["event"] for x in p["fills"]])
    s, c = np.zeros(p["n_ev"]), np.zeros(p["n_ev"])
    for got in lots:
        if keep is not None:
            got = got[keep[got]]
        n = np.bincount(ev[got], minlength=p["n_ev"])
        t = np.bincount(ev[got], weights=val[got], minlength=p["n_ev"])
        m = n > 0
        s[m] += t[m] / n[m]
        c[m] += 1
    return s, c


def figure(s, c) -> float:
    return float(s.sum() / c.sum()) if c.sum() else float("nan")


def boot(s, c, seed: int, times: int = 5000):
    rng = np.random.default_rng(seed)
    use = np.flatnonzero(c > 0)
    k = rng.integers(0, len(use), (times, len(use)))
    r = s[use][k].sum(axis=1) / c[use][k].sum(axis=1)
    return [float(x) for x in np.percentile(r, [5, 95])]


def account(p: dict, lots: list[np.ndarray]):
    fills, lo, hi = p["fills"], p["lo"], p["hi"]
    stake, acct = CFG["stake"], CFG["account"]
    n = hi - lo
    years = sorted({x["year"] for x in fills} | {int(stamp(lo)[:4]), int(stamp(hi - 1)[:4])})
    pnl = np.array([stake * (x["gross"] - x["cost"]) for x in fills])
    yr = np.array([x["year"] for x in fills])
    marks = [stake * (x["path"].astype(float) - x["cost"]) for x in fills]
    tot, by, dd, dd_peak = [], {y: [] for y in years}, [], []
    for got in lots:
        eq = np.zeros(n + 1)
        step = np.zeros(n + 1)
        for i in got:
            a = fills[i]["f"] - lo
            m = marks[i]
            b = min(a + len(m), n)
            eq[a:b] += m[: b - a]
            step[min(fills[i]["s"] - lo, n)] += pnl[i]
        eq += np.cumsum(step) + acct
        peak = np.maximum.accumulate(np.maximum(eq, acct))
        dd.append(float((peak - eq).max()))
        dd_peak.append(float(((peak - eq) / peak).max()))
        tot.append(float(pnl[got].sum()) / 2)
        for y in years:
            by[y].append(float(pnl[got][yr[got] == y].sum()))

    def band(v):
        return dict(
            mean=float(np.mean(v)),
            p05=float(np.percentile(v, 5)),
            p50=float(np.median(v)),
            p95=float(np.percentile(v, 95)),
            worst=float(np.max(v)),
        )

    return dict(
        a_year=band(tot),
        by_year={y: band(v) for y, v in by.items()},
        drawdown=band(dd),
        drawdown_of_peak=band(dd_peak),
    )


def report(half: str, st: dict) -> tuple[dict, dict]:
    p = prepare(half, st)
    fills = p["fills"]
    lots = lottery(p, CFG["draws"], CFG["seed"] + int(half))
    net = np.array([x["gross"] - x["cost"] for x in fills])
    net2 = np.array([x["gross"] - 2 * x["cost"] for x in fills])
    btc = np.array([x["btc"] - CFG["cost"] for x in fills])
    s, c = event_table(p, lots, net)
    sb, cb = event_table(p, lots, btc)
    use = np.flatnonzero(c > 0)
    top = use[np.argsort(s[use])[::-1][: CFG["drop"]["best_events"]]]
    rest = np.setdiff1d(use, top)
    mean_top = use[np.argsort((s / np.maximum(c, 1))[use])[::-1][:5]]
    rest_mean = np.setdiff1d(use, mean_top)
    all_hour = p["per_hour"]
    big = max(all_hour, key=lambda h: len(all_hour[h]))
    ev_year = np.zeros(p["n_ev"], int)
    for x in reversed(fills):
        ev_year[x["event"]] = x["year"]
    cnt = dict(
        fills=len(fills),
        by_year={y: sum(x["year"] == y for x in fills) for y in sorted({x["year"] for x in fills})},
        events=p["n_ev"],
        events_met_by_a_lot=float(np.mean([len({fills[i]["event"] for i in g}) for g in lots])),
        fills_of_a_lot=float(np.mean([len(g) for g in lots])),
        largest_hour=[len(all_hour[big]), stamp(p["lo"] + big * HOUR)],
        eligible_middle_hour=float(np.median(p["n_el"])),
        mere_touch=st["mere"],
        thin=st["thin"],
        gap=st["gap"],
        late=sum(x["late"] for x in fills),
        ended=sum(x["ended"] for x in fills),
        ended_names=sorted({x["sym"] for x in fills if x["ended"]}),
        cut_off=sum(x["cut_off"] for x in fills),
        thin_sale_share=float(np.mean([x["thin_sale"] for x in fills])),
        fall_40=sum(x["worst_close"] <= -CFG["look_at_fall"] for x in fills),
    )
    fig = dict(
        mean=figure(s, c),
        range=boot(s, c, CFG["seed"]),
        without_five=figure(s[rest], c[rest]),
        without_five_by_highest_mean=figure(s[rest_mean], c[rest_mean]),
        bitcoin=figure(sb, cb),
        bitcoin_range=boot(sb, cb, CFG["seed"]),
    )
    fig["dead"] = [
        fig["mean"] < CFG["drop"]["event_mean"],
        fig["without_five"] <= 0,
        fig["bitcoin"] >= fig["mean"],
    ]
    pooled = np.concatenate(lots)
    s2, c2 = event_table(p, lots, net2)
    by_year = {int(y): figure(s[ev_year == y], c[ev_year == y]) for y in np.unique(ev_year)}
    d0, d1 = (pd.Timestamp(t) for t in CFG["doubtful_hours"])
    keep = np.array([not (d0 <= pd.Timestamp(stamp(p["lo"] + x["h"] * HOUR)) < d1) for x in fills])
    sk, ck = event_table(p, lots, net, keep)
    lo_k, hi_k = CFG["split_crowd"]
    ab = np.array([x["at_bid"] for x in fills])
    crowd = {}
    for lab, mask in (
        ("1-3", ab < lo_k),
        ("4-50", (ab >= lo_k) & (ab <= hi_k)),
        (">50", ab > hi_k),
    ):
        sg, cg = event_table(p, lots, net, mask)
        crowd[lab] = dict(
            mean=figure(sg, cg),
            fills=int(mask.sum()),
            per_fill=float(net[pooled][mask[pooled]].mean()) if mask[pooled].any() else None,
            events=int((cg > 0).sum()),
        )
    res = dict(
        counts=cnt,
        figure=fig,
        per_fill=float(net[pooled].mean()),
        by_year=by_year,
        cost_twice=figure(s2, c2),
        without_doubtful=figure(sk, ck),
        crowd=crowd,
        money=account(p, lots),
    )
    p["lots"] = lots
    return res, p


# ---------------------------------------------------------------- spot, last
def spot_split(p: dict) -> dict:
    rows = list(csv.DictReader((STORE / "nl_results/crypto_base/dev/coins.csv").open()))
    spot: dict[str, set] = {}
    for r in rows:
        if r["market"] == "spot":
            spot.setdefault(r["asset"], set()).add(r["symbol"])
    fills = p["fills"]
    state = np.full(len(fills), -1)  # -1 no spot, 0 in step, 1 out of step
    by_asset: dict[str, list[int]] = {}
    for i, x in enumerate(fills):
        by_asset.setdefault(x["asset"], []).append(i)
    for asset, ids in by_asset.items():
        for sym in sorted(spot.get(asset, ())):
            d = load("spot", sym)
            perps = {fills[i]["sym"] for i in ids}
            if d is None:
                continue
            sg = grid(d)
            st_ = sg["q"] > 0
            for ps in perps:
                pg = grid(load("um", ps))
                both = st_ & (pg["q"] > 0)
                for i in (i for i in ids if fills[i]["sym"] == ps and state[i] < 0):
                    f = fills[i]["f"]
                    if not (st_[f] and both[f - 2 - 71 : f - 1].any() and both[f - 2]):
                        continue
                    w = slice(f - 2 - 71, f - 1)
                    r = pg["c"][w][both[w]] / sg["c"][w][both[w]]
                    ratio = min(pg["c"][f - 2] / sg["c"][f - 2], float(np.median(r)))
                    floor = (
                        np.nanmin(np.where(st_[f - 1 : f + 1], sg["l"][f - 1 : f + 1], np.nan))
                        * ratio
                    )
                    state[i] = int(fills[i]["low"] / floor - 1 <= CFG["out_of_step"])
    net = np.array([x["gross"] - x["cost"] for x in fills])
    pooled = np.concatenate(p["lots"])
    out = {}
    for lab, v in (("out of step", 1), ("in step", 0), ("no spot", -1)):
        mask = state == v
        s, c = event_table(p, p["lots"], net, mask)
        out[lab] = dict(
            mean=figure(s, c),
            fills=int(mask.sum()),
            events=int((c > 0).sum()),
            per_fill=float(net[pooled][mask[pooled]].mean()) if mask[pooled].any() else None,
        )
    return out


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    st = collect()
    (OUT / "scan.pkl").write_bytes(pickle.dumps(st))  # kept to trace single fills
    res, ps = {}, {}
    for half in ("1", "2"):
        res[half], ps[half] = report(half, st[half])
        print(half, json.dumps(res[half], indent=1), flush=True)
        (OUT / "figures.json").write_text(json.dumps(res, indent=1))
    for half in ("1", "2"):
        res[half]["spot"] = spot_split(ps[half])
        print(half, "spot", res[half]["spot"], flush=True)
        (OUT / "figures.json").write_text(json.dumps(res, indent=1))

    # ten fills by hand: five of each half
    rng = np.random.default_rng(7)
    pct, raw = [], []
    for half in ("1", "2"):
        fills = ps[half]["fills"]
        for i in sorted(rng.choice(len(fills), 5, replace=False)):
            x = fills[int(i)]
            ref_t, fill_t, sale_t = (
                stamp(ps[half]["lo"] + x["h"] * HOUR - 2),
                stamp(x["f"]),
                stamp(x["s"]),
            )
            raw.append(
                dict(
                    sym=x["sym"],
                    ref_t=ref_t,
                    ref=x["ref"],
                    bid=x["bid"],
                    fill_t=fill_t,
                    low=x["low"],
                    dollars=x["dollars"],
                    sale_t=sale_t,
                    open=x["exit"],
                )
            )
            pct.append(
                f"{x['sym']} | ref {ref_t} | fill {fill_t} low {100 * x['low'] / x['ref']:.1f} "
                f"${x['dollars'] / 1e3:,.0f}k | sale {sale_t} {100 * x['exit'] / x['ref']:.1f} | "
                f"net {100 * (x['gross'] - x['cost']):+.1f}%"
            )
    (OUT / "ten.json").write_text(json.dumps(raw, indent=1))
    print("\n".join(pct))


if __name__ == "__main__":
    main()
