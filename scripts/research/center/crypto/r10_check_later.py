# ruff: noqa: E501
"""Checker's recomputation of the read of cr_low_bid_later (2025 and 2026), from the plan and the raw 5-minute files.

Written without r10_later.py and r10_look.py (it grew from r10_check.py, another checker's blind program for 2021
to 2024). Part of the one read ordered for this plan: no other setting, depth, time, coin choice or cut.
Writes to the store (nl_results/center/crypto/r10_checker_later/), no price into the repository.

    python scripts/research/center/crypto/r10_check_later.py
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import pickle
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[4]
STORE = Path(os.environ.get("QUANTDESK_STORE", ROOT / "data/store"))
CFG = yaml.safe_load((ROOT / "config/research/cr_low_bid.yaml").read_text())
CUTS = yaml.safe_load((ROOT / "config/research/cr_low_bid_cuts.yaml").read_text())
ARCH = STORE / "ext/crypto_archive"
RAW = ARCH / "raw/data/futures/um/monthly/klines"
OUT = STORE / "nl_results/center/crypto/r10_checker_later"

BAR = 300_000  # ms
HOUR = 12  # bars
DAY = 288
SILENT = 5 * DAY


def ms(day: str) -> int:
    return int(pd.Timestamp(day).value // 1_000_000)


T0 = ms("2024-12-30")  # two warm days
TEND = ms("2026-12-01")
NB = (TEND - T0) // BAR
H0 = (ms("2025-01-01") - T0) // BAR
# hours whose latest possible sale (H + 1 h + 4 h) lies before the end
HOURS = np.arange(H0, NB - 5 * HOUR, HOUR)
NH = len(HOURS)
MONTHS = [str(m) for m in pd.period_range("2024-12", "2026-11", freq="M")]


def stamp(i: int) -> str:
    return str(pd.Timestamp(T0 + int(i) * BAR, unit="ms"))[:16]


def universe() -> dict[str, str]:
    """symbol -> base of every contract that is a coin."""
    f = ARCH / "plan/universe.csv"
    assert hashlib.sha256(f.read_bytes()).hexdigest().startswith("cc452af7283fe1ff")
    g = ROOT / "config/research/crypto_base.yaml"
    assert hashlib.sha256(g.read_bytes()).hexdigest().startswith("b4114e565845fdbd")
    out_base = set(yaml.safe_load(g.read_text())["identity"]["not_a_coin"])
    struck = set(CUTS["not_coins"])
    assert not CUTS["units"]
    return {
        r["symbol"]: r["base"]
        for r in csv.DictReader(f.open())
        if r["market"] == "um"
        and not r["excluded"]
        and r["base"] not in out_base
        and r["symbol"] not in struck
    }


LOG = dict(micro_files=0, differing_duplicates=0, settled_copies={}, no_bars=[])


def load(sym: str) -> pd.DataFrame | None:
    parts = []
    for m in MONTHS:
        f = RAW / sym / "5m" / f"{sym}-5m-{m}.zip"
        if not f.exists():
            continue
        with zipfile.ZipFile(f) as z:
            raw = z.read(z.namelist()[0])
        head = 0 if raw[:1].isalpha() else None
        d = pd.read_csv(io.BytesIO(raw), header=head, usecols=[0, 1, 2, 3, 4, 7])
        d.columns = ["t", "o", "h", "l", "c", "q"]
        if len(d) and d.t.iloc[0] > 10**14:
            d["t"] //= 1000
            LOG["micro_files"] += 1
        p = pd.Period(m, "M")
        assert ((d.t >= ms(str(p.start_time))) & (d.t < ms(str((p + 1).start_time)))).all(), (
            f"time outside its month: {f.name}"
        )
        parts.append(d)
    if not parts:
        return None
    d = pd.concat(parts, ignore_index=True)
    d = d[(d.t >= T0) & (d.t < TEND)]
    assert ((d.t - T0) % BAR == 0).all(), f"off-grid stamp in {sym}"
    dup = d.t.duplicated(keep=False)
    if dup.any():
        LOG["differing_duplicates"] += int(d[dup].drop_duplicates().t.duplicated().sum())
    return d.drop_duplicates("t").sort_values("t")


def contracts(names: dict[str, str]):
    """(name, symbol, frame) per contract: silent over 5 days = a new one, SETTLED copies dropped."""
    for n, sym in enumerate(sorted(names)):
        d = load(sym)
        if d is None or not len(d):
            LOG["no_bars"].append(sym)
            continue
        plain = sym
        while plain.endswith("SETTLED"):
            plain = plain[: -len("SETTLED")]
            other = load(plain)
            if other is not None and len(d):
                m = d.merge(other, on=["t", "o", "h", "l", "c", "q"], how="left", indicator=True)
                keep = (m["_merge"] == "left_only").to_numpy()
                LOG["settled_copies"][sym] = LOG["settled_copies"].get(sym, 0) + int((~keep).sum())
                d = d[keep]
        traded = d.t[d.q > 0].to_numpy()
        if not len(traded):
            continue
        cut = np.flatnonzero(np.diff(traded) > SILENT * BAR) + 1
        for k, run in enumerate(np.split(traded, cut)):
            seg = d[(d.t >= run[0]) & (d.t <= run[-1])]
            yield f"{sym}/{k}", sym, seg
        if n % 100 == 0:
            print("loaded", n, "of", len(names), flush=True)


def grid(d: pd.DataFrame) -> dict:
    i = ((d.t.to_numpy() - T0) // BAR).astype(np.int64)
    g = {}
    for k in "ohlc":
        g[k] = np.full(NB, np.nan)
        g[k][i] = d[k].to_numpy(float)
    g["q"] = np.zeros(NB)
    g["q"][i] = d.q.to_numpy(float)
    return g


def scan(g: dict, dead: np.ndarray, st: dict, name: str, sym: str) -> None:
    q = g["q"]
    traded = q > 0
    idx_t = np.flatnonzero(traded)
    if not len(idx_t):
        return
    last = int(idx_t[-1])
    cq = np.concatenate([[0.0], np.cumsum(q)])
    ref_i = HOURS - CFG["reference_bars_before_hour"]
    vol = cq[ref_i + 1] - cq[np.maximum(ref_i + 1 - DAY, 0)]
    elig = traded[ref_i] & (vol >= CFG["dollars_day"])
    if not elig.any():
        return
    h_el = np.flatnonzero(elig)
    ref = g["c"][ref_i[h_el]]
    bid = (1 - CFG["depth"]) * ref
    idx = HOURS[h_el][:, None] + np.arange(HOUR)[None, :]
    with np.errstate(invalid="ignore"):
        low = np.where(traded[idx], g["l"][idx], np.inf)
    touched = low <= bid[:, None]
    any_t = touched.any(axis=1)
    first_touch = np.where(any_t, np.argmax(touched, axis=1), HOUR).astype(np.int8)
    st["elig"][name] = (h_el, first_touch)
    st["bars"][name] = (idx_t.astype(np.int32), g["o"][idx_t], g["c"][idx_t])
    for r in np.flatnonzero(any_t):
        h = int(h_el[r])
        deep = low[r] <= bid[r] * (1 - CFG["through"])
        if not deep.any():
            st["mere"] += 1
            continue
        big = deep & (q[idx[r]] >= CFG["bar_dollars"])
        if not big.any():
            st["thin"] += 1
            continue
        j = int(np.argmax(big))
        f = int(idx[r, j])
        a = int(ref_i[h])
        own_gap = not traded[a : f + 1].all()
        stand = bool((dead[a:f] & dead[a + 1 : f + 1]).any())
        if own_gap or stand:
            st["gap" if own_gap else "stand"] += 1
            continue
        due = f + 1 + CFG["hold_bars"]
        after = idx_t[np.searchsorted(idx_t, due) :]
        ended = cut_off = False
        if len(after):
            s = int(after[0])
            px = float(g["o"][s])
        else:
            s, px = due, 0.0
            if last >= NB - SILENT:
                cut_off = True
                px = float(g["c"][last])
            else:
                ended = True
        nxt = idx_t[np.searchsorted(idx_t, f + 1) :]
        if len(nxt) and nxt[0] < s:
            buy_n, n_late = float(g["o"][nxt[0]]), int(nxt[0]) != f + 1
        else:
            buy_n, n_late = None, True  # nothing traded between fill bar and sale
        path = np.where(traded[f:s], g["c"][f:s], np.nan)
        path = pd.Series(path).ffill().to_numpy() / bid[r] - 1
        first_px = g["o"][idx[r, 0]] if traded[idx[r, 0]] else np.nan
        st["fills"].append(
            dict(
                name=name,
                sym=sym,
                h=h,
                j=j,
                f=f,
                s=s,
                due=due,
                ref=float(ref[r]),
                bid=float(bid[r]),
                low=float(g["l"][f]),
                dollars=float(q[f]),
                exit=px,
                ended=ended,
                cut_off=cut_off,
                late=s > due,
                gross=px / float(bid[r]) - 1,
                buy_next=buy_n,
                next_late=n_late,
                gross_next=(px / buy_n - 1) if buy_n else 0.0,
                first_px=float(first_px),
                path=path.astype(np.float32),
            )
        )


def yardsticks(st: dict, btc: dict) -> None:
    """Per fill: the others of the same hour (gross, their number) and Bitcoin."""
    fills = st["fills"]
    hh = np.array([x["h"] for x in fills])
    jj = np.array([x["j"] for x in fills])
    ff = np.array([x["f"] for x in fills])
    ss = np.array([x["s"] for x in fills])
    tot, num = np.zeros(len(fills)), np.zeros(len(fills), int)
    own = np.array([x["name"] for x in fills])
    for name, (h_el, first_touch) in st["elig"].items():
        idx, o, c = st["bars"][name]
        ft = np.full(NH, -1, np.int8)
        ft[h_el] = first_touch
        cand = np.flatnonzero((ft[hh] > jj) & (own != name))
        if not len(cand):
            continue
        k = np.searchsorted(idx, ff[cand])
        at = (k < len(idx)) & (idx[np.minimum(k, len(idx) - 1)] == ff[cand])
        cand, k = cand[at], k[at]
        m = np.searchsorted(idx, ss[cand])
        sold = m < len(idx)
        sell = np.where(sold, o[np.minimum(m, len(idx) - 1)], c[-1] if idx[-1] >= NB - SILENT else 0.0)
        np.add.at(tot, cand, sell / c[k] - 1)
        np.add.at(num, cand, 1)
    bt = btc["q"] > 0
    bidx = np.flatnonzero(bt)
    for i, x in enumerate(fills):
        x["n_others"] = int(num[i])
        x["others_gross"] = float(tot[i] / num[i]) if num[i] else 0.0
        f, s = x["f"], x["s"]
        buy = (btc["h"][f] + btc["l"][f] + btc["c"][f]) / 3
        m = np.searchsorted(bidx, s)
        sell = btc["o"][bidx[m]] if m < len(bidx) else btc["c"][bidx[-1]]
        x["btc_gross"] = float(sell / buy - 1)


def prepare(st: dict) -> dict:
    names = sorted(st["elig"])
    cid = {n: i for i, n in enumerate(names)}
    el = np.zeros((len(names), NH), bool)
    for n, (h, _) in st["elig"].items():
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
            x["time"] = stamp(HOURS[h])
            x["year"] = int(x["time"][:4])
            x["net"] = x["gross"] - x["cost"]
            x["net_next"] = (x["gross_next"] - x["cost"]) if x["buy_next"] else 0.0
            x["others"] = (
                x["others_gross"] - x["cost"] if x["n_others"] >= 5 else 0.0
            )  # fewer than five: the stake lies idle
            x["btc"] = x["btc_gross"] - CFG["cost"]
    return dict(el=el, n_el=el.sum(axis=0), fills=fills, per_hour=per_hour, n_ev=ev + 1)


def lottery(p: dict, draws: int, seed: int) -> list[np.ndarray]:
    rng = np.random.default_rng(seed)
    fills, el, n_el, places = p["fills"], p["el"], p["n_el"], CFG["places"]
    free_at = [(x["s"] - H0) // HOUR + 1 for x in fills]  # first full hour after the sale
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
            z = int(rng.hypergeometric(m, n - m, min(free, n)))
            if not z:
                continue
            pick = cand if z == m else [cand[j] for j in rng.choice(m, z, replace=False)]
            for i in pick:
                held[fills[i]["cid"]] = free_at[i]
                got.append(i)
        out.append(np.array(got, int))
    return out


def event_table(p: dict, lots: list[np.ndarray], val: np.ndarray):
    ev = np.array([x["event"] for x in p["fills"]])
    s, c = np.zeros(p["n_ev"]), np.zeros(p["n_ev"])
    for got in lots:
        n = np.bincount(ev[got], minlength=p["n_ev"])
        t = np.bincount(ev[got], weights=val[got], minlength=p["n_ev"])
        m = n > 0
        s[m] += t[m] / n[m]
        c[m] += 1
    return s, c


def fig(s, c) -> float:
    return float(s.sum() / c.sum())


def largest_loss(p: dict, lots: list[np.ndarray]) -> dict:
    fills, stake, acct = p["fills"], CFG["stake"], CFG["account"]
    n = NB - H0
    marks = [stake * (x["path"].astype(float) - x["cost"]) for x in fills]
    from_peak, below_start, of_peak, most = [], [], [], []
    for got in lots:
        eq, step, taken = np.zeros(n + 1), np.zeros(n + 1), np.zeros(n + 1)
        for i in got:
            a = fills[i]["f"] - H0
            b = min(a + len(marks[i]), n)
            z = min(fills[i]["s"] - H0, n)
            eq[a:b] += marks[i][: b - a]
            step[z] += stake * fills[i]["net"]
            taken[a] += 1
            taken[z] -= 1
        eq += np.cumsum(step) + acct
        peak = np.maximum.accumulate(np.maximum(eq, acct))
        from_peak.append(float((peak - eq).max() / acct))
        of_peak.append(float(((peak - eq) / peak).max()))
        below_start.append(float(max(acct - eq.min(), 0.0) / acct))
        most.append(int(np.cumsum(taken).max()))
    return dict(
        median_fall_in_pct_of_25000=float(np.median(from_peak)) * 100,
        median_fall_in_pct_of_peak=float(np.median(of_peak)) * 100,
        median_below_start_pct=float(np.median(below_start)) * 100,
        worst_lot_fall_pct=float(np.max(from_peak)) * 100,
        most_places=int(max(most)),
    )


def episodes(times: list[str], days: int) -> int:
    t = sorted(pd.Timestamp(x) for x in times)
    return sum(1 for i, x in enumerate(t) if i == 0 or x - t[i - 1] > pd.Timedelta(days=days))


def report(st: dict) -> tuple[dict, dict]:
    p = prepare(st)
    fills = p["fills"]
    lots = lottery(p, CFG["draws"], CFG["seed"])
    pooled = np.concatenate(lots)
    stake, draws = CFG["stake"], len(lots)
    val = {k: np.array([x[k] for x in fills]) for k in ("net", "net_next", "others", "btc")}
    year = np.array([x["year"] for x in fills])
    ev = np.array([x["event"] for x in fills])
    res: dict = {}
    for k, v in val.items():
        s, c = event_table(p, lots, v)
        res[k] = dict(
            mean_per_event=fig(s, c),
            per_fill=float(v[pooled].mean()),
            dollars=float(stake * v[pooled].sum() / draws),
            dollars_by_year={
                int(y): float(stake * v[pooled][year[pooled] == y].sum() / draws)
                for y in (2025, 2026)
            },
        )
        ev_year = np.zeros(p["n_ev"], int)
        for x in reversed(fills):
            ev_year[x["event"]] = x["year"]
        res[k]["mean_per_event_by_year"] = {
            int(y): fig(s[ev_year == y], c[ev_year == y]) for y in (2025, 2026)
        }
        use = np.flatnonzero(c > 0)
        rest = np.setdiff1d(use, use[np.argsort(s[use])[::-1][:5]])
        rest_mean = np.setdiff1d(use, use[np.argsort((s / np.maximum(c, 1))[use])[::-1][:5]])
        res[k]["without_five_best_events"] = fig(s[rest], c[rest])
        res[k]["without_five_highest_means"] = fig(s[rest_mean], c[rest_mean])
        dol = np.bincount(ev[pooled], weights=stake * v[pooled], minlength=p["n_ev"]) / draws
        crowd_ev = sorted({x["event"] for x in fills if x["crowded"]})
        best2 = sorted(crowd_ev, key=lambda e: -dol[e])[:2]
        res[k]["dollars_without_two_best_crowd_events"] = float(dol.sum() - dol[best2].sum())
        if k in ("net", "net_next"):
            table = []
            for e in crowd_ev:
                ids = [i for i, x in enumerate(fills) if x["event"] == e]
                crowd_hours = sorted({fills[i]["time"] for i in ids if fills[i]["crowded"]})
                table.append(
                    dict(
                        first_hour=fills[ids[0]]["time"],
                        crowd_hours=crowd_hours,
                        market_fills=len(ids),
                        lot_fills=float(np.isin(pooled, ids).sum() / draws),
                        mean=float(s[e] / c[e]),
                        dollars=float(dol[e]),
                    )
                )
            res[k]["crowd_events"] = table
    crowd_times = [t for r in res["net"]["crowd_events"] for t in r["crowd_hours"]]
    # the other reading: all events joined within seven days, then those that hold a crowd event
    hours = sorted({x["time"] for x in fills})
    blocks, last = [], None
    for t in hours:
        if last is None or pd.Timestamp(t) - last > pd.Timedelta(days=7):
            blocks.append([])
        blocks[-1].append(t)
        last = pd.Timestamp(t)
    res["episodes"] = dict(
        crowd_events=len(res["net"]["crowd_events"]),
        crowd_hours=len(crowd_times),
        chaining_crowd_hours_only=episodes(crowd_times, 7),
        chaining_all_events=sum(any(t in crowd_times for t in b) for b in blocks),
        blocks_of_all_events=len(blocks),
    )
    res["counts"] = dict(
        fills=len(fills),
        by_year={int(y): int((year == y).sum()) for y in (2025, 2026)},
        events=p["n_ev"],
        events_by_year={
            int(y): len({x["event"] for x in fills if x["year"] == y}) for y in (2025, 2026)
        },
        events_met_by_a_lot=float(np.mean([len(set(ev[g])) for g in lots])),
        fills_of_a_lot=float(len(pooled) / draws),
        contracts_ever_drawable=len(st["elig"]),
        mere_touch=st["mere"],
        thin=st["thin"],
        gap=st["gap"],
        standstill=st["stand"],
        late=sum(x["late"] for x in fills),
        ended=sum(x["ended"] for x in fills),
        cut_off=sum(x["cut_off"] for x in fills),
        next_bar_missing=sum(x["next_late"] for x in fills),
        no_purchase_possible_form_n=sum(x["buy_next"] is None for x in fills),
        fills_with_under_five_others=sum(x["n_others"] < 5 for x in fills),
        first_hour=fills[0]["time"],
        last_hour=fills[-1]["time"],
    )
    res["largest_loss"] = largest_loss(p, lots)
    m, d = res["net"]["mean_per_event"], res["net"]["dollars"]
    res["word"] = "AGAINST" if (m <= 0 or d <= 0) else "not AGAINST (other lines needed)"
    p["lots"] = lots
    return res, p


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    names = universe()
    print("coins in", len(names), flush=True)
    btc = grid(load("BTCUSDT"))
    dead = ~(btc["q"] > 0)
    st = dict(elig={}, bars={}, fills=[], mere=0, thin=0, gap=0, stand=0)
    for name, sym, d in contracts(names):
        scan(grid(d), dead, st, name, sym)
    print("scan done, fills", len(st["fills"]), flush=True)
    yardsticks(st, btc)
    res, p = report(st)
    res["loader"] = dict(LOG, coins_in=len(names), btc_dead_bars=int(dead.sum()))
    (OUT / "figures.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
    cols = [k for k in p["fills"][0] if k not in ("path", "cid")]
    pd.DataFrame([{k: x[k] for k in cols} for x in p["fills"]]).to_parquet(OUT / "fills.parquet")
    (OUT / "lots.pkl").write_bytes(pickle.dumps(p["lots"]))
    print(json.dumps(res, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
