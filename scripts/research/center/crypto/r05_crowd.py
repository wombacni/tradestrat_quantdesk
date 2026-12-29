# ruff: noqa: E501
"""crypto-r05: does the measure "crowd of small accounts at Hyperliquid" exist, is it new, how fast does it move? A count: no price, no return.

    r05_crowd.py hand 2026-06-01 ETH     one coin on one day, counted again in plain loops
    r05_crowd.py metrics                 dollars of open interest and the ratio by money from Binance's raw files, for the paired contracts
    r05_crowd.py build [first last]      one pass over the daily pictures (one row a coin and day; nothing by single account is kept)
    r05_crowd.py tables                  the note

Definitions: docs/research/center/departments/crypto/rounds/crypto-r05.md. Row d of the desk's panel (coin_neutral/panel/h00) = what was known at d 00:00 UTC:
dollars and funding of the 24 hours that END then, open interest and ratios of the last five-minute row between 23:00 and 23:55 of the day before.
Opened of that panel: ls_all, ls_top, oi, funding_day, quote. Not opened: anything with a price in it."""
import io
import os
import pickle
import resource
import sys
import time
import zipfile
from collections import deque
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from scipy.stats import rankdata

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "scripts/research/center/models"))
from r04_names import NO_COIN, canon  # noqa: E402

S = Path(os.environ["QUANTDESK_STORE"])
HOLD, PANEL, RAW = S / "ext/ca_hl_accounts/holdings", S / "nl_results/coin_neutral/panel/h00", S / "ext/crypto_archive/raw/data/futures/um/daily/metrics"
OUT = Path(os.environ.get("R05_OUT", "/private/tmp/claude-501/s/348917095205/scratchpad/crypto-r05/quant"))
FIRST, LAST, PANEL_END, FUND_END = (pd.Timestamp(x) for x in ("2025-09-28", "2026-12-28", "2026-12-24", "2026-11-30"))
NOT = set(yaml.safe_load((ROOT / "config/research/crypto_base.yaml").read_text())["identity"]["not_a_coin"]) | set(NO_COIN)
SEED, WINDOW, GROUP = 20261229, 28, 5
OPEN_OK = ("ls_all", "ls_top", "oi", "funding_day", "quote")


# ------------------------------------------------------------------------------------------------ Binance
def panel(name):
    assert name in OPEN_OK
    return pd.read_parquet(PANEL / f"{name}.parquet")


def pairs(q):
    """day x coin -> column of the panel: the contract with the most dollars among those that carry the coin's name on that day."""
    live = [c for c in q if (q[c].loc[FIRST:] > 0).any()]
    n = {}
    for c in live:
        for day in pd.date_range(FIRST, PANEL_END):
            n[c, day] = canon("binance", c.split("#")[0], day)
    t = pd.Series(n).unstack(0)
    return t


def binance():
    """Long table day, coin (one name), column, median dollars of 30 days, bars, traded."""
    q = panel("quote")
    med, bars = q.loc["2025-08":].rolling(30, min_periods=30).median(), (q > 0).cumsum()
    t = pairs(q)
    days = t.index
    long = pd.DataFrame({"name": t.stack(), "med": med.reindex(days)[t.columns].stack(), "bars": bars.loc[days, t.columns].stack(), "q": q.loc[days, t.columns].stack()})
    long.index.names = ["day", "col"]
    long = long.reset_index()
    long = long[~long.name.isin(NOT) & (long.q > 0)]                                   # traded on the day that ended at d
    double = long[long.duplicated(["day", "name"], keep=False)]
    long = long.sort_values(["day", "med"], ascending=[True, False]).drop_duplicates(["day", "name"])
    return long, sorted(set(double.name))


def metrics():
    """(g) and (i): last row between 23:00 and 23:55 of the day before d, as in crypto_raw.py; the three known columns beside them as a check of the panel."""
    names = pickle.loads((OUT / "names.pkl").read_bytes())
    long, _ = binance()
    long = long[long.name.isin(names)]
    want = ("sum_open_interest_value", "sum_toptrader_long_short_ratio", "sum_open_interest", "count_long_short_ratio", "count_toptrader_long_short_ratio")
    out = []
    for col, g in long.groupby("col"):
        sym = col.split("#")[0]
        for d in g.day:
            p = RAW / sym / f"{sym}-metrics-{d - pd.Timedelta(days=1):%Y-%m-%d}.zip"
            if not p.exists():
                continue
            with zipfile.ZipFile(io.BytesIO(p.read_bytes())) as z:
                rows = z.read(z.namelist()[0]).decode().splitlines()
            h = rows[0].split(",")
            r = [x.split(",") for x in rows[1:] if "23:00" <= x[11:16] <= "23:55"]
            if r:
                r = max(r, key=lambda x: x[0])
                out.append((d, col, *(float(r[h.index(k)]) if r[h.index(k)] not in ("", '""') else np.nan for k in want)))
    t = pd.DataFrame(out, columns=["day", "col", "oi_usd", "top_money", "oi", "ls_all", "ls_top"]).replace(0, np.nan)
    t.to_parquet(OUT / "metrics.parquet")
    for k in ("oi", "ls_all", "ls_top"):
        p = panel(k).stack().rename("p").rename_axis(["day", "col"]).reset_index()
        m = t[["day", "col", k]].merge(p, on=["day", "col"], how="outer", indicator=True)
        m = m[m.day.between(FIRST, PANEL_END) & m.col.isin(t.col.unique())]
        b = m[m._merge == "both"].dropna()
        print(k, "rows in both", len(b), "different", int((abs(b[k] / b.p - 1) > 1e-6).sum()), "| only raw", int((m._merge == "left_only").sum()), "| only panel", int((m._merge == "right_only").sum()))


# ------------------------------------------------------------------------------------------------ one picture
def mix(x):
    """64-bit mixing (splitmix64): the same number gives the same number, every day."""
    x = np.asarray(x).astype(np.uint64) + np.uint64(0x9E3779B97F4A7C15)
    x = (x ^ (x >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)
    x = (x ^ (x >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
    return x ^ (x >> np.uint64(31))


def middle(c, z, m, K):
    """Weighted middle by coin; rows sorted by coin, then size. With weights 1 this is the ordinary median."""
    cum = np.cumsum(m)
    end = np.searchsorted(c, np.arange(K), side="right")
    base = np.r_[0, cum][np.searchsorted(c, np.arange(K))]
    tot = np.r_[0, cum][end] - base
    out = np.full(K, np.nan)
    has = tot > 0
    half = base[has] + tot[has] / 2
    i = np.minimum(np.searchsorted(cum, half - 1e-7), len(c) - 1)
    j = np.minimum(np.where(cum[i] <= half + 1e-7, i + 1, i), end[has] - 1)
    out[has] = (z[i] + z[j]) / 2
    return out


def weigh(c, z, s, n, m, K, med=None):
    """Both forms and the effective votes, by coin. m: how much of an account a row stands for (1; 1 / size of its group). med: a middle holding from elsewhere."""
    med = middle(c, z, m, K) if med is None else med
    w = m * np.minimum(1, z / med[c]) / n
    b = lambda x: np.bincount(c, x, K)  # noqa: E731
    lo = s > 0
    wl, ws, nl, ns = b(w * lo), b(w * ~lo), b(m * lo), b(m * ~lo)
    with np.errstate(all="ignore"):
        return {"vote": (wl - ws) / (wl + ws), "head": np.log(np.where((nl > 0) & (ns > 0), nl / ns, np.nan)), "eff": (wl + ws) ** 2 / b(w * w), "n": nl + ns, "med": med}, w


def groups(key, ok, least=GROUP):
    """Size of the group of each row (1 where it is in none of at least ``least``) and its number."""
    _, inv, cnt = np.unique(key, return_inverse=True, return_counts=True)
    cnt = np.bincount(inv[ok], minlength=len(cnt))
    m = np.where(ok & (cnt[inv] >= least), cnt[inv], 1)
    return m, inv


def same_day(g, start, on, rng, among):
    """Share of the members of groups that opened on their group's commonest day; beside it with the days shuffled inside coin and side."""
    on = on & (start > 0)
    if not on.any():
        return np.nan, np.nan

    def share(st):
        k = pd.DataFrame({"g": g[on], "s": st[on]}).groupby(["g", "s"]).size()
        return k.groupby(level=0).max().sum() / on.sum()
    p = np.lexsort((rng.random(len(among)), among))                                    # a random order inside each coin and side
    q = np.argsort(among, kind="stable")
    sh = np.empty_like(start)
    sh[q] = start[p]
    known = sh > 0
    if (on & known).sum() == 0:
        return share(start), np.nan
    a = share(start)
    on = on & known
    return a, share(sh)


def picture(day, names):
    x = pd.read_parquet(HOLD / f"{day:%Y-%m-%d}.parquet", columns=["coin", "account", "size", "funding_rate", "own_vault"])
    cat = list(x.coin.cat.categories)
    of = np.full(len(cat), -1)
    for i, k in enumerate(cat):
        if ":" not in k:
            nm = canon("hyperliquid", k, day)
            if nm not in NOT:
                of[i] = names.setdefault(nm, len(names))
    c = of[x.coin.cat.codes.to_numpy()]
    keep = c >= 0
    c, z = c[keep], x["size"].to_numpy()[keep]
    a, v, f = x.account.to_numpy()[keep].astype(np.uint64), x.own_vault.to_numpy()[keep], x.funding_rate.to_numpy()[keep]
    return c, z, a, v, f


ALTS = ("whole", "half A", "half B", "same size", "same set", "both", "both, middle holding left as it is", "without top 1%", "alike", "all three")


def build(first=FIRST, last=LAST):
    t0, names = time.time(), {}
    long, _ = binance()
    liquid = {d: dict(zip(g.name, g.med, strict=True)) for d, g in long[(long.med >= 10e6) & (long.bars >= 60)].groupby("day")}
    rng = np.random.default_rng(SEED)
    rows, daily, month, past = [], [], [], deque(maxlen=WINDOW)
    old_k = old_s = old_t = None
    ev_a, ev_h, n_ev = [], [], 0
    for i, day in enumerate(pd.date_range(first, last)):
        c, z, a, vault, f = picture(day, names)
        K = len(names)
        oi = np.bincount(c, np.abs(z), K) / 2
        fund = np.full(K, np.nan)
        fund[c] = f
        c, z, a = c[~vault], z[~vault], a[~vault]
        o = np.lexsort((np.abs(z), c))
        c, s, z, a = c[o], np.sign(z[o]).astype(np.int8), np.abs(z[o]), a[o]
        _, ia, na = np.unique(a, return_inverse=True, return_counts=True)
        n = na[ia]
        key = (a << np.uint64(8)) | c.astype(np.uint64)
        assert K < 256 and len(np.unique(key)) == len(key)
        one = np.ones(len(c))
        W, w = weigh(c, z, s, n, one, K)
        res = {"whole": W}
        # ---- in the set today: liquid at Binance and 100 effective votes
        lq = liquid.get(day, {})
        inset = np.zeros(K, bool)
        for nm, k in names.items():
            inset[k] = nm in lq and W["eff"][k] >= 100
        on = inset[c]
        V, H = w[on].sum(), on.sum()
        r = {"day": day, "accounts": len(na), "rows": len(c), "V": V, "H": H}
        share = lambda tag, m: r.update({f"{tag}|votes": w[on & m].sum() / V, f"{tag}|heads": (on & m).sum() / H}) if H else None  # noqa: E731, B023
        for lab, lo, hi in (("1", 1, 1), ("2-5", 2, 5), ("6-20", 6, 20), ("over 20", 21, 999)):
            share(f"coins {lab}", (n >= lo) & (n <= hi))
        rel = z / W["med"][c]
        share("crumbs", rel < .1)
        part = z / oi[c]
        for lab, lo, hi in (("<0.0001%", 0, 1e-6), ("0.0001-0.001%", 1e-6, 1e-5), ("0.001-0.01%", 1e-5, 1e-4), ("0.01-0.1%", 1e-4, 1e-3), ("0.1-1%", 1e-3, 1e-2), (">1%", 1e-2, 9)):
            share(f"of open {lab}", (part >= lo) & (part < hi))
        # ---- two random halves of the accounts
        half = (mix(a ^ np.uint64(SEED)) & np.uint64(1)) == 0
        for lab, h in (("half A", half), ("half B", ~half)):
            res[lab] = weigh(c[h], z[h], s[h], n[h], one[h], K)[0]
        # ---- when was the holding opened (first day with this side; 0: in the first picture)
        ks = np.argsort(key)
        kk, sk = key[ks], s[ks]
        start = np.full(len(kk), i)
        if old_k is None:
            start[:] = 0
        else:
            p = np.minimum(np.searchsorted(old_k, kk), len(old_k) - 1)
            hit = (old_k[p] == kk) & (old_s[p] == sk)
            start[hit] = old_t[p[hit]]
            p2 = np.minimum(np.searchsorted(kk, old_k), len(kk) - 1)
            stay = (kk[p2] == old_k) & (sk[p2] == old_s)
            for kx, sx, kind in ((kk[~hit], sk[~hit], 0), (old_k[~stay], old_s[~stay], 1)):          # opened, closed
                ev_a.append(kx >> np.uint64(8))
                ev_h.append(mix((kx & np.uint64(255)) * np.uint64(4) + (sx > 0).astype(np.uint64) * np.uint64(2) + np.uint64(kind) + np.uint64(1024 * i)))
            n_ev += 1
        old_k, old_s, old_t = kk, sk, start
        st = np.empty_like(start)
        st[ks] = start
        # ---- groups that look like one person
        side = c * 2 + (s > 0)
        g1, id1 = groups(mix(mix(side.astype(np.uint64)) ^ z.view(np.uint64)), np.ones(len(c), bool))
        ha = np.zeros(len(na), np.uint64)
        np.add.at(ha, ia, mix(side.astype(np.uint64) + np.uint64(7)))                                    # the set of coins and sides
        ga, ida = groups(ha, na >= 3)
        g2 = ga[ia]
        id2 = ida[ia].astype(np.int64) * 256 + c
        share("same size", g1 > 1)
        share("same set", g2 > 1)
        share("both", (g1 > 1) | (g2 > 1))
        digits = np.array([len(f"{x:.6g}".replace(".", "").strip("0").split("e")[0]) for x in z[(g1 > 1) & on]]) if (g1 > 1).any() else np.array([])
        r["same size, three digits and more, of these heads"] = (digits >= 3).mean() if len(digits) else np.nan
        r["same size opened same day"], r["same size, shuffled"] = same_day(id1, st, on & (g1 > 1), rng, side)
        r["same set opened same day"], r["same set, shuffled"] = same_day(id2, st, on & (g2 > 1), rng, side)
        with np.errstate(all="ignore"):
            fleet = np.bincount(c, w * (g2 > 1), K) / np.bincount(c, w, K)                      # share of a coin's votes that lies in groups with the same set of coins and sides
        big = np.unique(ida[ga > 1], return_index=True, return_counts=True)
        o3 = np.argsort(-big[2])[:5]
        r |= {"same set, groups": len(big[0]), "same set, accounts": int((ga > 1).sum())} | {f"same set, size {j + 1}": int(big[2][x]) for j, x in enumerate(o3)} | {f"same set, coins {j + 1}": int(na[ga > 1][big[1][x]]) for j, x in enumerate(o3)}
        for lab, m in (("same size", 1 / g1), ("same set", 1 / g2), ("both", 1 / np.maximum(g1, g2))):
            res[lab] = weigh(c, z, s, n, m, K)[0]
        res["both, middle holding left as it is"] = weigh(c, z, s, n, 1 / np.maximum(g1, g2), K, W["med"])[0]
        # ---- without the 1% of accounts with the largest weight in each coin (ties: the larger holding goes first)
        o2 = np.lexsort((z, w, c))
        cnt = np.bincount(c, minlength=K)
        endc = np.cumsum(cnt)
        rank_from_top = np.empty(len(c), int)
        rank_from_top[o2] = endc[c[o2]] - 1 - np.arange(len(c))
        top = rank_from_top < np.ceil(.01 * cnt)[c]
        share("top 1%", top)
        k = ~top
        lo = s > 0
        wl, ws = np.bincount(c[k], w[k] * lo[k], K), np.bincount(c[k], w[k] * ~lo[k], K)               # weights as they were: only the 1% are gone
        nl, ns = np.bincount(c[k], lo[k], K), np.bincount(c[k], ~lo[k], K)
        with np.errstate(all="ignore"):
            res["without top 1%"] = {"vote": (wl - ws) / (wl + ws), "head": np.log(np.where((nl > 0) & (ns > 0), nl / ns, np.nan))}
        # ---- how long they stay
        for back in (7, 28):
            if len(past) >= back:
                pk, ps, pw, pon, pcoins = past[-back]
                q = np.minimum(np.searchsorted(kk, pk), len(kk) - 1)
                there = kk[q] == pk
                same = there & (sk[q] == ps)
                r |= {f"stay {back}|votes": pw[pon & same].sum() / pw[pon].sum(), f"stay {back}|heads": (pon & same).sum() / pon.sum(), f"turned {back}|heads": (pon & there & ~same).sum() / pon.sum()} if pon.any() else {}
                q = np.minimum(np.searchsorted(pk, kk), len(pk) - 1)
                new, on_k = pk[q] != kk, on[ks] & pcoins[c[ks].clip(0, len(pcoins) - 1)] & (c[ks] < len(pcoins))
                r |= {f"new {back}|votes": w[ks][on_k & new].sum() / w[ks][on_k].sum(), f"new {back}|heads": (on_k & new).sum() / on_k.sum()} if on_k.any() else {}
        there_now = np.bincount(c, minlength=K) > 0
        past.append((kk, sk, w[ks].astype(np.float32), on[ks], there_now))
        # ---- addresses that act alike over 28 days: opened and closed the same coins on the same days
        if n_ev == WINDOW:
            res |= alike(np.concatenate(ev_a), np.concatenate(ev_h), a, c, z, s, n, g1, g2, w, on, V, H, K, day, month)
            ev_a, ev_h, n_ev = [], [], 0
        for lab in ALTS:
            if lab in res:
                x = res[lab]
                for k in np.flatnonzero(cnt):
                    if k < len(x["vote"]):
                        rows.append((day, k, lab, x["vote"][k], x["head"][k], *((W["eff"][k], W["n"][k], W["med"][k] / oi[k], oi[k], fund[k], z[(c == k) & (z <= W["med"][k])].sum() / 2 / oi[k], fleet[k]) if lab == "whole" else (np.nan,) * 7)))
        daily.append(r)
        if i % 50 == 0:
            print(f"{day.date()} {time.time() - t0:.0f} s, {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2**30:.2f} GB", flush=True)
    inv = {v: k for k, v in names.items()}
    t = pd.DataFrame(rows, columns=["day", "k", "alt", "vote", "head", "eff", "n", "med_share", "oi", "fund", "small_half", "fleet"])
    t["coin"] = t.k.map(inv)
    t.drop(columns="k").to_parquet(OUT / "coins.parquet")
    pd.DataFrame(daily).to_parquet(OUT / "daily.parquet")
    pd.DataFrame(month).to_parquet(OUT / "month.parquet")
    (OUT / "names.pkl").write_bytes(pickle.dumps(sorted(names)))
    print(f"built {len(daily)} days in {time.time() - t0:.0f} s, largest memory {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2**30:.2f} GB")


def alike(ea, eh, a, c, z, s, n, g1, g2, w, on, V, H, K, day, month):
    """Accounts with at least four events in the window. Exact: the same events, all of them. Near: about 70% of the events of both together are common
    (24 smallest-hash samples, eight bands of three). Groups of five and more; a member of a band's bucket is compared with the bucket's first."""
    acc, ie = np.unique(ea, return_inverse=True)
    cnt = np.bincount(ie)
    tot = np.zeros(len(acc), np.uint64)
    np.add.at(tot, ie, eh)
    act = cnt >= 4
    ex, _ = groups(tot, act)
    sig = np.empty((24, len(acc)), np.uint64)
    order = np.argsort(ie, kind="stable")
    at = np.r_[0, np.cumsum(cnt)[:-1]]
    for j in range(24):
        sig[j] = np.minimum.reduceat(mix(eh[order] ^ np.uint64(1000003 * (j + 1))), at)
    parent = np.arange(len(acc))
    idx = np.flatnonzero(act)
    for b in range(8):
        h = mix(sig[3 * b][idx]) ^ mix(sig[3 * b + 1][idx] + np.uint64(1)) ^ mix(sig[3 * b + 2][idx] + np.uint64(2))
        _, first, inv = np.unique(h, return_index=True, return_inverse=True)
        lead = idx[first][inv]
        ok = (sig[:, idx] == sig[:, lead]).mean(axis=0) >= .7
        for x, y in zip(idx[ok], lead[ok], strict=True):
            while parent[x] != x:
                x = parent[x]
            while parent[y] != y:
                y = parent[y]
            parent[max(x, y)] = min(x, y)
    for _ in range(30):
        parent = parent[parent]
    near, _ = groups(parent, act)
    near = np.maximum(near, ex)
    two, _ = groups(parent, act, 2)
    p = np.minimum(np.searchsorted(acc, a), len(acc) - 1)
    known = acc[p] == a
    gn, ge, tested, g_two = np.where(known, near[p], 1), np.where(known, ex[p], 1), known & act[p], np.where(known, two[p], 1)
    q = lambda m: {"votes": w[on & m].sum() / V, "heads": (on & m).sum() / H} if H else {"votes": np.nan, "heads": np.nan}  # noqa: E731
    r = {"day": day, "accounts with four events": int(act.sum()), "in exact groups": int((ex > 1).sum()), "in near groups": int((near > 1).sum()), "in near groups of two and more": int((two > 1).sum()), "largest near group": int(near.max())}
    for lab, m in (("tested", tested), ("exact", ge > 1), ("near", gn > 1), ("near, two and more", g_two > 1), ("near and also same size or same set", (gn > 1) & ((g1 > 1) | (g2 > 1)))):
        r |= {f"{lab}|{k}": v for k, v in q(m).items()}
    month.append(r)
    return {"alike": weigh(c, z, s, n, 1 / np.maximum(gn, g_two), K)[0], "all three": weigh(c, z, s, n, 1 / np.maximum(np.maximum(g1, g2), np.maximum(gn, g_two)), K)[0]}


def hand(day, coin):
    """Plain loops, no function of the build."""
    x = pd.read_parquet(HOLD / f"{day}.parquet")
    x["coin"] = x.coin.astype(str)
    x = x[~x.own_vault & ~x.coin.str.contains(":") & ~x.coin.isin(["PAXG", "USTC", "NFTI"])]
    hold = {}
    for a in x.account:
        hold[a] = hold.get(a, 0) + 1
    m = [(a, v) for a, c, v in zip(x.account, x.coin, x["size"], strict=True) if c == coin]
    size = sorted(abs(v) for _, v in m)
    k = len(size)
    med = size[k // 2] if k % 2 else (size[k // 2 - 1] + size[k // 2]) / 2
    lo = sh = sq = nl = ns = 0
    for a, v in m:
        w = min(1, abs(v) / med) / hold[a]
        sq += w * w
        if v > 0:
            lo, nl = lo + w, nl + 1
        else:
            sh, ns = sh + w, ns + 1
    same = {}
    for _, v in m:
        same[v] = same.get(v, 0) + 1
    print("by hand ", coin, day, "vote", (lo - sh) / (lo + sh), "head", np.log(nl / ns), "effective votes", (lo + sh) ** 2 / sq, "accounts", k, "middle", med, "in groups of the same size", sum(v for v in same.values() if v >= 5))
    if (OUT / "coins.parquet").exists():
        t = pd.read_parquet(OUT / "coins.parquet")
        t = t[(t.coin == canon("hyperliquid", coin)) & (t.day == day) & (t.alt == "whole")]
        print(t[["vote", "head", "eff", "n", "med_share", "oi"]].to_string())


# ------------------------------------------------------------------------------------------------ the note
KNOWN = {"a": "accounts long, all (Binance)", "b": "top traders less all (Binance)", "c": "funding, 7 days (Binance)", "d": "funding, last day (Binance)", "e": "funding of that hour (Hyperliquid)",
         "f": "open interest, 7-day change (coins)", "g": "open interest in dollars", "h": "open interest over dollars traded", "i": "top traders by money (Binance)"}
SPREAD_BP = 1.78                    # what the book of ml_coin_week_rank_v2 paid in 2022 to 2024: 4.09% a year on 16.52% of the equity traded a day = 6.78 bp, less 5 bp fee (result.json, check)
FORMS = {"vote": "one vote", "head": "by heads"}


def rho(A, B, on, least=10):
    """Spearman between the coins of each day."""
    a, b, m = A.to_numpy(float), B.to_numpy(float), on.to_numpy(bool)
    out = np.full(len(a), np.nan)
    for t in range(len(a)):
        k = m[t] & np.isfinite(a[t]) & np.isfinite(b[t])
        if k.sum() >= least:
            x, y = rankdata(a[t, k]), rankdata(b[t, k])
            if x.std() > 0 and y.std() > 0:
                out[t] = np.corrcoef(x, y)[0, 1]
    return pd.Series(out, A.index)


def quarter(ix):
    return np.asarray(pd.PeriodIndex(ix, freq="Q").astype(str).str.replace("2025Q3", "2025Q4"))      # 30 September 2025 goes with the quarter after it


def line(x):
    return {"mean": x.mean(), "middle": x.median(), "10th": x.quantile(.1), "90th": x.quantile(.9), "days": x.notna().sum()}


def say(title, t=None, f="{:.2f}"):
    print("\n" + title)
    if t is not None:
        print(t.to_string(float_format=f.format))


def tables():
    C = pd.read_parquet(OUT / "coins.parquet")
    D = pd.read_parquet(OUT / "daily.parquet").set_index("day")
    M = pd.read_parquet(OUT / "month.parquet").set_index("day")
    days = pd.date_range(FIRST, PANEL_END)
    wide = lambda alt, k: C[C.alt == alt].pivot(index="day", columns="coin", values=k).reindex(pd.date_range(FIRST, LAST))  # noqa: E731
    W = {k: wide("whole", k) for k in ("vote", "head", "eff", "n", "med_share", "small_half", "fund")}
    coins = W["vote"].columns
    three = lambda x: x.rolling(3, min_periods=3).mean().reindex(index=days, columns=coins)  # noqa: E731
    X = {k: three(W[k]) for k in FORMS}
    long, double = binance()
    lw = long[long.name.isin(coins)]
    b = lambda k: lw.pivot(index="day", columns="name", values=k).reindex(index=days, columns=coins)  # noqa: E731
    med, bars, col = b("med"), b("bars").fillna(0), b("col")
    eff = W["eff"].reindex(days)

    def from_panel(f):
        """day x column of the panel -> day x coin."""
        f = f.reindex(days)
        out = np.full((len(days), len(coins)), np.nan)
        pos = {c: j for j, c in enumerate(f.columns)}
        v, cc = f.to_numpy(float), col.to_numpy(object)
        for t in range(len(days)):
            for j in range(len(coins)):
                p = pos.get(cc[t, j])
                if p is not None:
                    out[t, j] = v[t, p]
        return pd.DataFrame(out, days, coins)
    la, lt, oi, fu = np.log(panel("ls_all")), np.log(panel("ls_top")), panel("oi"), panel("funding_day")
    zero = int((from_panel(fu).where(med.notna()).loc[:FUND_END] == 0).sum().sum())
    fu = fu.loc[:FUND_END]
    m = pd.read_parquet(OUT / "metrics.parquet")
    usd, money = (np.log(m.pivot(index="day", columns="col", values=k)) for k in ("oi_usd", "top_money"))
    K = {"a": from_panel(la.rolling(3, min_periods=1).mean()), "b": from_panel((lt - la).rolling(3, min_periods=1).mean()), "c": from_panel(fu.rolling(7, min_periods=7).mean()),
         "d": from_panel(fu), "e": W["fund"].reindex(days), "f": from_panel(np.log(oi / oi.shift(7))), "g": from_panel(usd), "i": from_panel(money)}
    K["h"] = K["g"] - np.log(med)
    three_ok = X["vote"].notna() & X["head"].notna()
    old = (bars >= 60) & med.notna()
    sets = {(q, e): old & (med >= q) & (eff >= e) & three_ok for q in (10e6, 5e6) for e in (50, 100, 200)}
    z = np.load(S / "nl_results/center/ml_coin_week_rank_v2/read/forecasts.npz", allow_pickle=True)
    ti, who = pd.DatetimeIndex(z["times"])[z["m"]], z["i"]
    k = (ti.hour == 0) & (ti >= days[0])
    asset = [str(x).split("/")[1] for x in z["names"]]
    R = pd.DataFrame({"day": ti[k], "asset": [asset[j] for j in who[k]]}).drop_duplicates()
    R["name"] = [canon("spot", x, d) for x, d in zip(R.asset, R.day, strict=True)]
    can = R.assign(v=True).drop_duplicates(["day", "name"]).pivot(index="day", columns="name", values="v").reindex(days)
    n_can = can.notna().sum(axis=1).where(days <= FUND_END)
    canr = can.reindex(columns=coins).notna()
    ranked = {e: canr & (eff >= e) & three_ok for e in (50, 100, 200)}
    on = sets[10e6, 100]
    use = days[2:]
    n = on.sum(axis=1).loc[use]
    lab = lambda ix: [str(p) for p in pd.PeriodIndex(ix, freq="M")]  # noqa: E731

    print("crypto-r05, count: does the crowd of small accounts at Hyperliquid exist as a measure, is it new, how fast does it move?")
    print("No price and no return was opened. Program: scripts/research/center/crypto/r05_crowd.py. Definitions: rounds/crypto-r05.md. Row d of the panel = what was known at d 00:00 UTC")
    print("(dollars and funding of the 24 hours that end then; open interest and ratios of the last five-minute row of the day before, 23:55 where it is there).")
    print(f"Pictures {FIRST.date()} to {LAST.date()}; the set needs three pictures and Binance's dollars: {use[0].date()} to {use[-1].date()}, {len(use)} days; funding to {FUND_END.date()}.")

    print("\n================ 1. COINS A DAY")
    t = {}
    for tag, s in [("10 million, 100 votes: THE SET", on), ("10 million, 50", sets[10e6, 50]), ("10 million, 200", sets[10e6, 200]), ("5 million, 50", sets[5e6, 50]), ("5 million, 100", sets[5e6, 100]), ("5 million, 200", sets[5e6, 200])] + [(f"coins the confirmed rule could rank, {e}", ranked[e]) for e in (50, 100, 200)]:
        c = s.sum(axis=1).loc[use]
        c = c.loc[:FUND_END] if tag.startswith("coins") else c
        t[tag] = {"middle": c.median(), "lowest": c.min(), "days under 20": (c < 20).sum(), "days": len(c), "a fifth": c.median() // 5}
    say("Whole span (dollars traded a day at Binance, effective votes at Hyperliquid)", pd.DataFrame(t).T, "{:.0f}")
    g = n.groupby(lab(n.index))
    big = long[(long.med >= 10e6) & (long.bars >= 60)]
    has = C[C.alt == "whole"].groupby("day").coin.agg(set)
    big = big[big.day.isin(use)]
    miss = big[[nm not in has[d] for nm, d in zip(big.name, big.day, strict=True)]]
    at_bn, at_no = big.groupby("day").size().reindex(use), miss.groupby("day").size().reindex(use)
    r100 = ranked[100].sum(axis=1).loc[use].where(use <= FUND_END)
    by = pd.DataFrame({"middle": g.median(), "lowest": g.min(), "under 20": g.apply(lambda x: (x < 20).sum()), "a fifth": g.median() // 5, "50 votes": sets[10e6, 50].sum(axis=1).loc[use].groupby(lab(use)).median(), "200 votes": sets[10e6, 200].sum(axis=1).loc[use].groupby(lab(use)).median(),
                       "5 mn": sets[5e6, 100].sum(axis=1).loc[use].groupby(lab(use)).median(), "rankable, 100 votes": r100.groupby(lab(use)).median(), "of rankable": n_can.loc[use].groupby(lab(use)).median(),
                       "Binance 10 mn": at_bn.groupby(lab(use)).median(), "of these not at HL": at_no.groupby(lab(use)).median(), "coins at HL": W["n"].notna().sum(axis=1).loc[use].groupby(lab(use)).median()})
    say("By month (middle day)", by, "{:.0f}")
    print(f"Share of Binance's dollars (30-day medians of the coins above 10 million) in coins that have no market at Hyperliquid: {miss.med.sum() / big.med.sum():.1%}. The largest missing ones:", ", ".join(miss.groupby("name").med.median().sort_values(ascending=False).index[:15]))
    ever = sorted(on.columns[on.any()])
    print(f"Coins ever in the set: {len(ever)}. Pairs (Hyperliquid name = Binance contract), written k where the name differs in thousands:")
    print(", ".join(f"{c}={'/'.join(sorted(set(col[c].where(on[c]).dropna())))}" for c in ever))
    print("Two contracts of one name on one day at Binance (the one with more dollars is taken):", double or "none")
    fr = {c: K["e"][c].where(on[c]).corr(K["d"][c], method="spearman") for c in ever if on[c].sum() >= 60}
    fr = pd.Series(fr).sort_values()
    print(f"Same coin on both? Funding of the two exchanges for one coin through time, rank correlation: middle {fr.median():.2f}, lowest five:", ", ".join(f"{c} {v:.2f}" for c, v in fr.head(5).items()))

    gap = (np.log10(from_panel(oi)) - np.log10(wide("whole", "oi").reindex(days))).where(on)
    g_mid, g_std = gap.median().dropna(), gap.std()
    print(f"Open size in coins, Binance over Hyperliquid (a wrong pair or a wrong unit would stand apart by a power of ten or jump): middle coin {10 ** g_mid.median():.1f} times; most",
          ", ".join(f"{c} {10 ** v:.0f}" for c, v in g_mid.sort_values().tail(4).items()), "| least", ", ".join(f"{c} {10 ** v:.2f}" for c, v in g_mid.sort_values().head(4).items()), f"| widest movement through time {g_std.idxmax()}, standard deviation {g_std.max():.2f} powers of ten")
    jd = lambda a, b_, h: rho(a.diff(h), b_.diff(h).shift(h_), on).mean()  # noqa: E731
    row = {}
    for nm, x in (("one vote", W["vote"]), ("by heads", W["head"])):
        for h_ in (-2, -1, 0, 1, 2):
            row.setdefault(nm + ", change of one day", {})[f"(a) moved by {h_} days"] = jd(x.reindex(days), from_panel(la), 1)
    say("Is the joining right? Changes of one day against changes of (a) the same day, one and two days before and after: only the same day may stand out", pd.DataFrame(row).T)

    print("\n================ 2. WHAT THE CROWD LOOKS LIKE")
    qt = quarter(use)
    rank_usd = med.where(on).rank(axis=1, pct=True)
    small = on & (rank_usd <= 1 / 3)
    row = {}
    for q in np.unique(qt):
        d = use[qt == q]
        f = lambda x, s: x.loc[d].where(s.loc[d]).stack().median()  # noqa: E731, B023
        WW = {k: W[k].reindex(days) for k in ("n", "eff", "med_share", "small_half")}
        row[q] = {"accounts, middle coin": f(WW["n"], on), "small coins": f(WW["n"], small), "effective votes": f(WW["eff"], on), "small coins ": f(WW["eff"], small), "middle holding, % of open size": 100 * f(WW["med_share"], on), "small coins  ": 100 * f(WW["med_share"], small),
                  "smaller half of the accounts holds, % of open size": 100 * f(WW["small_half"], on), "accounts a day (all coins)": D.accounts.loc[d].median()}
    say("a. Accounts (small coins: the third of the set with the fewest dollars at Binance)", pd.DataFrame(row), "{:.4g}")
    d2 = D.loc[use]
    qm = lambda cols: (100 * d2[cols].groupby(qt).mean()).T  # noqa: E731
    say("a. Share of votes and heads by size of the holding, % of the coin's open size", qm([c for c in D if c.startswith("of open")]), "{:.1f}")
    say("b. How long they stay: % still there on the same side after 7 and 28 days (day d = the start; quarter of the end day), turned to the other side, and % of a coin's holders who were not there 7 or 28 days before", qm([c for c in D if c.startswith(("stay", "turned", "new"))]), "{:.1f}")
    say("c. % of votes and heads by number of coins the account holds; crumbs = below a tenth of the coin's middle holding", qm([c for c in D if c.startswith(("coins", "crumbs"))]), "{:.1f}")
    row = {}
    for k, nm in FORMS.items():
        v = X[k].where(on).loc[use]
        for q in [*np.unique(qt), "all"]:
            w = v if q == "all" else v[qt == q]
            s = w.stack().dropna()
            row[nm, q] = {**{f"{p}%": s.quantile(p / 100) for p in (1, 10, 50, 90, 99)}, "% of coin-days long": 100 * (s > 0).mean(), "spread between coins (std)": w.std(axis=1).mean()}
    say("d. The measure over coin-days ('one vote' runs from -1 to 1; 'by heads' is a logarithm, 0 = even)", pd.DataFrame(row).T)
    row, auto = {}, {}
    for k, nm in FORMS.items():
        v = X[k].where(on).loc[use]
        rk = v.rank(axis=1, pct=True)
        for tag, u in (("value", v), ("rank", rk)):
            e = u.sub(u.mean(axis=1), axis=0)
            cnt = e.notna().sum()
            row[f"{nm}, {tag}"] = {"share of the spread that is the coin's own mean, %": 100 * (cnt * e.mean() ** 2).sum() / (e**2).sum().sum()}
        ac = {}
        for h in (1, 7, 28, 91):
            nx = X[k].where(on).shift(-h)
            ac[f"after {h} days"] = rho(X[k], nx, on).loc[use].mean()
        auto[nm] = ac
        row[f"{nm}, rank"] |= ac
    say("d. How fixed is it? (rank correlation of the coins' order with itself later, coins in the set on both days)", pd.DataFrame(row).T)
    row, turn = {}, {}
    for k, nm in FORMS.items():
        v = X[k].where(on).loc[use].to_numpy()
        T, L = np.zeros(v.shape, bool), np.zeros(v.shape, bool)
        for t in range(len(v)):
            o = np.argsort(np.where(np.isfinite(v[t]), v[t], np.inf), kind="stable")
            m_ = int(np.isfinite(v[t]).sum())
            if m_ >= 20:
                L[t, o[:m_ // 5]] = True
                T[t, o[m_ - m_ // 5:m_]] = True
        w = (L / np.maximum(L.sum(axis=1), 1)[:, None] - T / np.maximum(T.sum(axis=1), 1)[:, None]) / 14
        net = pd.DataFrame(w).rolling(7, min_periods=1).sum()
        tr = net.diff().abs().sum(axis=1).iloc[7:]
        gross = net.abs().sum(axis=1).iloc[7:].mean()
        turn[k] = tr.mean()
        row[nm] = {"still in the highest fifth after 7 days, %": 100 * (T[:-7] & T[7:]).sum() / T[:-7].sum(), "still in the lowest": 100 * (L[:-7] & L[7:]).sum() / L[:-7].sum(), "gone over to the other end": 100 * ((T[:-7] & L[7:]).sum() + (L[:-7] & T[7:]).sum()) / (T[:-7].sum() + L[:-7].sum()),
                   **{f"still in its fifth after {h} days": 100 * ((T[:-h] & T[h:]).sum() + (L[:-h] & L[h:]).sum()) / (T[:-h].sum() + L[:-h].sum()) for h in (28, 91)},
                   "traded a day, % of the equity": 100 * tr.mean(), "money at stake, % of the equity": 100 * gross, "cost a year, % (5 bp + 1.78 bp)": 365 * tr.mean() * (5 + SPREAD_BP) / 100,
                   "coins that make up half of the seats": int((np.sort((T | L).sum(axis=0))[::-1].cumsum() < (T | L).sum() / 2).sum() + 1)}
    say("e. How fast it moves: book of seven parts, each held 7 days, equal amounts in the two outer fifths, one net position a coin, half the equity a side (price moves left out)", pd.DataFrame(row), "{:.1f}")
    print("   Half-spread 1.78 bp a side: what the book of ml_coin_week_rank_v2 paid on 2022 to 2024 (4.09% a year on 16.5% of the equity traded a day, less 5 bp fee). It ranked other coins; one of its trades in seven coins of the smaller kind costs more.")
    row, rel = {}, {}
    for k, nm in FORMS.items():
        A, B = three(wide("half A", k)), three(wide("half B", k))
        r = rho(A, B, on).loc[use]
        sm = rho(A, B, small).loc[use]
        rel[k] = 2 * r.mean() / (1 + r.mean())
        row[nm] = {**line(r), "lowest": r.min(), "Spearman-Brown, whole": rel[k], **{q: r[qt == q].mean() for q in np.unique(qt)}, "small coins only": sm.mean()}
    say("f. Two random halves of the accounts (own middle holding each, same half every day): rank correlation between coins", pd.DataFrame(row))
    say("g. Many addresses, one hand: % of votes and heads in groups of five and more", qm([c for c in D if c.startswith(("same size|", "same set|", "both|"))]), "{:.1f}")
    late = d2.loc["2026-01-01":]
    print("   of the heads in groups of the same size: size with three digits or more", f"{late['same size, three digits and more, of these heads'].mean():.0%}", "(the rest hold round sizes that strangers also hold)")
    print("   opened on their group's commonest day (from January 2026, holdings opened since the first picture; beside it the days shuffled between holders of the same coin and side):",
          f"same size {late['same size opened same day'].mean():.0%} against {late['same size, shuffled'].mean():.0%}, same set {late['same set opened same day'].mean():.0%} against {late['same set, shuffled'].mean():.0%}")
    row = {}
    for alt in ("same size", "same set", "both", "both, middle holding left as it is", "without top 1%"):
        for k, nm in FORMS.items():
            r = rho(three(wide(alt, k)), X[k], on).loc[use]
            row[alt, nm] = {**line(r), "lowest": r.min(), **{q: r[qt == q].mean() for q in np.unique(qt)}}
    for alt in ("alike", "all three"):
        for k, nm in FORMS.items():
            r = rho(wide(alt, k).reindex(index=days, columns=coins), W[k].reindex(days), on).dropna()
            row[alt + " (one picture every 28 days)", nm] = {**line(r), "lowest": r.min()}
    say("g and h. The measure with each group counted as ONE account, and without the 1% of accounts with the largest weight in each coin (ties: the larger holding goes): rank correlation with the measure as it is", pd.DataFrame(row).T, "{:.3f}")
    fl = wide("whole", "fleet").reindex(days).where(on).loc[use]
    row = {q: {"groups": d2["same set, groups"][qt == q].median(), "accounts in them": d2["same set, accounts"][qt == q].median(), **{f"{j}. largest, accounts": d2[f"same set, size {j}"][qt == q].median() for j in range(1, 6)}, **{f"{j}. largest, coins each": d2[f"same set, coins {j}"][qt == q].median() for j in range(1, 6)},
               "share of a coin's votes, middle coin, %": 100 * fl[qt == q].stack().dropna().median(), "coin at the 90th percentile": 100 * fl[qt == q].stack().dropna().quantile(.9), "highest coin of the day": 100 * fl[qt == q].max(axis=1).median(), "same, small coins (middle)": 100 * fl.where(small.loc[use])[qt == q].stack().dropna().median(),
               "coins a day with more than 15%": (fl[qt == q] > .15).sum(axis=1).median()} for q in np.unique(qt)}
    say("g. Why the same set of coins matters although it is 4 to 5% of the votes: fleets of addresses with exactly the same coins and sides, and their share of a coin's votes (middle day of the quarter)", pd.DataFrame(row), "{:.1f}")
    print("   coins in which they hold most votes on the middle day:", ", ".join(f"{c} {100 * v:.0f}%" for c, v in fl.loc[:, on.loc[use].sum() >= 60].median().sort_values(ascending=False).head(10).items()))
    mm = M[M.index <= PANEL_END]
    say("g. A better test: accounts that opened and closed the same coins, on the same side, on the same days, over 28 days (at least four such events; exact = all the same, near = about 70% of them common)",
        mm.mean().to_frame("mean of the windows").assign(lowest=mm.min(), highest=mm.max()).drop(index=[]), "{:.3f}")
    print(f"h. The 1% carry {100 * d2['top 1%|votes'].mean():.1f}% of the votes.")

    print("\n================ 3. IS IT NEW? Spearman between the coins of the set, day by day")
    five = on & (med.where(on).rank(axis=1, ascending=False) > 5)
    summary = {"n": float(n.median()), "auto": auto, "turn": turn, "rel": rel}
    for k, nm in FORMS.items():
        row = {}
        for j, what in KNOWN.items():
            r, r5 = rho(X[k], K[j], on).loc[use], rho(X[k], K[j], five).loc[use]
            row[f"({j}) {what}"] = {**line(r), **{q[2:]: r[qt == q].mean() for q in np.unique(qt)}, "without 5 largest": r5.mean(), "middle of |r|": r.abs().median(), "cleaned of noise": r.abs().median() / rel[k] ** .5}
        say(f"{nm.upper()} (cleaned: middle of |r| over the root of {rel[k]:.2f})", pd.DataFrame(row).T)
    r = rho(X["vote"], X["head"], on).loc[use]
    r5 = rho(X["vote"], X["head"], five).loc[use]
    print("\none vote against by heads:", ", ".join(f"{a} {b_:.2f}" for a, b_ in line(r).items()), f"| without the 5 largest {r5.mean():.2f}")
    r = rho(X["vote"], from_panel(money.rolling(3, min_periods=1).mean()), on).loc[use]
    print(f"(i) as a mean of three days instead of the last day: mean {r.mean():.2f}")
    row = {}
    for x, y in (("a", "c"), ("a", "b"), ("a", "i"), ("a", "g"), ("c", "e")):
        r = rho(K[x], K[y], on).loc[use]
        row[f"({x}) with ({y})"] = {**line(r), "middle of |r|": r.abs().median()}
    say("Yardstick: the known ones among themselves, same set", pd.DataFrame(row).T)
    print(f"Funding of exactly zero over a day before December, coin-days: {zero}")

    # what is left over after all nine
    names9 = list(KNOWN)
    Y = {"whole": X["vote"], "half A": three(wide("half A", "vote")), "half B": three(wide("half B", "vote"))}
    rest = {k: pd.DataFrame(np.nan, days, coins) for k in Y}
    r2 = {k: pd.Series(np.nan, days) for k in Y}
    r2_ab = pd.Series(np.nan, days)
    for t, d in enumerate(days):
        ok = on.loc[d].to_numpy() & np.all([np.isfinite(K[j].iloc[t].to_numpy(float)) for j in names9] + [np.isfinite(y.iloc[t].to_numpy(float)) for y in Y.values()], axis=0)
        if ok.sum() < 20:
            continue
        Z = np.column_stack([np.ones(ok.sum())] + [rankdata(K[j].iloc[t].to_numpy(float)[ok]) for j in names9])
        for k, y in Y.items():
            v = rankdata(y.iloc[t].to_numpy(float)[ok])
            e = v - Z @ np.linalg.lstsq(Z, v, rcond=None)[0]
            r2[k].iloc[t] = 1 - (e @ e / (len(v) - Z.shape[1])) / v.var(ddof=1)
            rest[k].iloc[t, np.flatnonzero(ok)] = e
            if k == "whole":
                z3 = Z[:, :3]
                e = v - z3 @ np.linalg.lstsq(z3, v, rcond=None)[0]
                r2_ab.iloc[t] = 1 - (e @ e / (len(v) - 3)) / v.var(ddof=1)
    al = pd.Series(True, coins).to_frame().T.reindex(days).fillna(True).astype(bool)
    say("One vote, ranks, on all nine together, day by day")
    print("   share explained, adjusted R2:", ", ".join(f"{a} {b_:.2f}" for a, b_ in line(r2["whole"]).items()), "| by quarter", ", ".join(f"{q} {r2['whole'].loc[use][qt == q].mean():.2f}" for q in np.unique(qt)))
    print("   by (a) and (b) alone:", f"{r2_ab.mean():.2f}")
    print("   what is left over, rank correlation with itself after 7 days", f"{rho(rest['whole'], rest['whole'].shift(-7), al).mean():.2f}", "after 28 days", f"{rho(rest['whole'], rest['whole'].shift(-28), al).mean():.2f}", "after 91 days", f"{rho(rest['whole'], rest['whole'].shift(-91), al).mean():.2f}")
    hh = rho(rest["half A"], rest["half B"], al).mean()
    print(f"   what is left over in one half of the accounts with that of the other half: {hh:.2f} (Spearman-Brown {2 * hh / (1 + hh):.2f}): how much of the rest is no noise")
    (OUT / "summary.pkl").write_bytes(pickle.dumps(summary))


if __name__ == "__main__":
    what = sys.argv[1]
    if what == "hand":
        hand(*sys.argv[2:4])
    elif what == "build":
        build(*(pd.Timestamp(x) for x in sys.argv[2:4]))
    elif what == "metrics":
        metrics()
    else:
        tables()
