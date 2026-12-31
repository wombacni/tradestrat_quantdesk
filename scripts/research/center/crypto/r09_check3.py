# ruff: noqa: E501, B905
"""Third checker of crypto-r09: the one look on 2021-2023, blind, from the round page alone.

Opens no minute or premium file dated 2024 or later; signed moves only for stamps of 2021-2023.
Choices where the page is open:
  rebuilt rate: minute premium (o+h+l+c)/4, weights 1..n over bars present, at least 95% of the
    minutes from interval start to the cut; interest 0.01%, clamp 0.05%; flat or times hours/8 by
    the smaller middle error at 0 minutes, per interval and year
  missing half spread of 10 bp is treated like a table value (times 0.53 and the minute factors)
  missing file of entry, stamp or exit day: no case, by form
  comparison (b): a case enters if it is paid every 4 or 8 hours and has a price in both windows
"""

import io
import json
import os
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

STORE = os.environ["QUANTDESK_STORE"]
FUND = Path(f"{STORE}/ext/crypto_archive/raw/data/futures/um/monthly/fundingRate")
DAILY = Path(f"{STORE}/ext/cr_funding_minutes/raw/data/futures/um/daily")
BASE = f"{STORE}/nl_results/crypto_base/dev"
OUT = Path("/private/tmp/claude-501/s/873273256953/scratchpad/crypto/checker4")
T0 = 1577836800000  # 2020-01-01
M, H, D = 60_000, 3_600_000, 86_400_000
END = 1704067200000  # 2024-01-01
NMIN = (END - T0) // M
START = 1609459200000  # 2021-01-01
FORMS = {1: (-5, 1), 2: (1, 15)}
FACT = {-5: 0.98, 1: 1.02, 15: 0.94}


def read_minutes(kind, sym, cols):
    """Dense minute arrays 2020-2023; files dated 2024 or later are skipped by name."""
    out = {c: np.full(NMIN, np.nan) for c in cols}
    days = np.zeros(NMIN // 1440, bool)
    for p in sorted((DAILY / kind / sym / "1m").glob("*.zip")):
        date = p.stem[-10:]
        if date >= "2024":
            continue
        with zipfile.ZipFile(p) as z:
            raw = z.read(z.namelist()[0])
        d = pd.read_csv(io.BytesIO(raw), header=None, skiprows=0 if raw[:1].isdigit() else 1)
        i = (d[0].to_numpy(np.int64) - T0) // M
        ok = (i >= 0) & (i < NMIN)
        for c, col in cols.items():
            out[c][i[ok]] = d[col].to_numpy(float)[ok]
        k = (int(pd.Timestamp(date).value // 1_000_000) - T0) // D
        if 0 <= k < len(days):
            days[k] = True
    return out, days


def funding():
    out = []
    for folder in sorted(FUND.iterdir()):
        for p in sorted(folder.glob("*.zip")):
            if p.stem[-7:] >= "2024":
                continue
            with zipfile.ZipFile(p) as z:
                d = pd.read_csv(io.BytesIO(z.read(z.namelist()[0])))
            d["sym"] = folder.name
            out.append(d)
    f = pd.concat(out, ignore_index=True)
    f["s"] = (f.calc_time + H // 2) // H * H
    f["sym"] = f.sym.str.replace(r"[_-]?SETTLED$", "", regex=True)
    f = f[f.sym.str.endswith("USDT")]
    f["a"] = f.last_funding_rate.abs()
    f = f.sort_values(["sym", "s", "a"]).drop_duplicates(["sym", "s"], keep="last")
    f = f.rename(columns={"last_funding_rate": "paid", "funding_interval_hours": "iv"})
    return f[["sym", "s", "iv", "paid"]].reset_index(drop=True)


def rebuild(f):
    st = f[(f.s >= START) & (f.s < END)].copy().reset_index(drop=True)
    st["year"] = pd.to_datetime(st.s, unit="ms").dt.year
    res = {a: np.full(len(st), np.nan) for a in (0, 15, 135)}
    have = {p.name for p in (DAILY / "premiumIndexKlines").iterdir()}
    for sym, g in st.groupby("sym"):
        if sym not in have:
            continue
        v, _ = read_minutes("premiumIndexKlines", sym, {"o": 1, "h": 2, "l": 3, "c": 4})
        p = (v["o"] + v["h"] + v["l"] + v["c"]) / 4
        for ix, s, iv in zip(g.index, g.s, g.iv):
            e = (s - T0) // M
            b = e - int(iv) * 60
            if b < 0:
                continue
            for a in res:
                if e - a <= b:
                    continue
                x = p[b : e - a]
                x = x[np.isfinite(x)]
                if len(x) >= 0.95 * (int(iv) * 60 - a):
                    w = np.arange(1, len(x) + 1)
                    res[a][ix] = (w * x).sum() / w.sum()
    raw = {a: res[a] + np.clip(0.0001 - res[a], -0.0005, 0.0005) for a in res}
    scaled = {}
    for (iv, y), g in st.assign(r0=raw[0]).dropna(subset=["r0"]).groupby(["iv", "year"]):
        a = (g.r0 - g.paid).abs().median()
        b = (g.r0 * iv / 8 - g.paid).abs().median()
        scaled[(iv, y)] = b < a
        print(f"fit iv {iv} {y} n {len(g)} flat {a * 1e4:.3f} scaled {b * 1e4:.3f} bp")
    mult = np.array([iv / 8 if scaled.get((iv, y), True) else 1.0 for iv, y in zip(st.iv, st.year)])
    for a in res:
        st[f"e{a}"] = raw[a] * mult
    return st


def make_cases(st):
    done = json.load(open(f"{BASE}/um_5/done.json"))
    rows = {}
    for i, n in enumerate(done["names"]):
        rows.setdefault(n.split("/")[0], []).append(i)
    qu = np.load(f"{BASE}/um_5/quote.npy", mmap_mode="r")
    c = st[st.e15 <= -0.003 + 1e-12].copy()
    q24, q5 = np.zeros(len(c)), np.zeros(len(c))
    for n, (sym, s) in enumerate(zip(c.sym, c.s)):
        k = (s - 15 * M - T0) // 300_000 - 1  # bar that ends 15 minutes before the stamp
        for j in rows.get(sym, []):
            q5[n] += np.nan_to_num(float(qu[j, k]))
            q24[n] += np.nansum(np.asarray(qu[j, max(k - 287, 0) : k + 1], float))
    c["q24"], c["q5"] = q24, q5
    print("expected <= -0.3%:", len(c), "| 24h ok", int((c.q24 >= 1e6).sum()))
    c = c[(c.q24 >= 1e6) & (c.q5 >= 1e5)]
    c = c.sort_values(["s", "e15", "sym"])
    c["rank"] = c.groupby("s").cumcount()
    return c[c["rank"] < 5].reset_index(drop=True)


def calm_stamps(f, cases):
    out = []
    g = {s: x for s, x in f[f.paid.abs() <= 0.0002 + 1e-12].groupby("sym")}
    for sym, s in zip(cases.sym, cases.s):
        pick = -1
        if sym in g:
            t = g[sym].s.to_numpy()
            t = t[(t % D) == (s % D)]
            back = t[(t <= s - 3 * D) & (t >= s - 30 * D)]
            fwd = t[(t >= s + 3 * D) & (t <= s + 30 * D)]
            if len(back):
                pick = back.max()
            elif len(fwd):
                pick = fwd.min()
        out.append(pick)
    return np.array(out)


def table_hs(cases):
    coins = pd.read_csv(f"{BASE}/coins.csv")
    coins = coins[coins.market == "um"].reset_index(drop=True)
    at = {}
    for i, c in enumerate(coins.coin):
        at.setdefault(c.split("/")[0], []).append(i)
    hs = np.load(f"{BASE}/um_60/hs.npy", mmap_mode="r")
    out, miss = np.full(len(cases), 10.0), 0
    for n, (sym, s) in enumerate(zip(cases.sym, cases.s)):
        k = (s - H - T0) // H - 1  # hour that ends one hour before the stamp
        v = [float(hs[r, k]) * 1e4 for r in at.get(sym, []) if np.isfinite(hs[r, k])]
        if v:
            out[n] = v[0]
        else:
            miss += 1
    print("half spread missing:", miss, "| middle table half spread bp", np.median(out))
    return out


class Coin:
    def __init__(self, sym):
        v, self.days = read_minutes("klines", sym, {"o": 1, "c": 4, "v": 5, "q": 7, "n": 8})
        self.o, self.c = v["o"], v["c"]
        with np.errstate(invalid="ignore", divide="ignore"):
            self.mean = v["q"] / v["v"]
        self.traded = np.flatnonzero(v["n"] > 0)

    def has_file(self, m):
        return m >= NMIN or (m >= 0 and self.days[m // 1440])

    def entry(self, m):
        i = np.searchsorted(self.traded, m)
        if i < len(self.traded) and self.traded[i] == m:
            return self.o[m], self.mean[m]
        return None

    def exit(self, m):
        """price first, price mean, minute, how: 0 on time, 1 later, 2 last price before."""
        i = np.searchsorted(self.traded, m)
        if i < len(self.traded) and self.traded[i] <= m + 60:
            j = self.traded[i]
            return self.o[j], self.mean[j], j, int(j != m)
        if i == 0:
            return None
        j = self.traded[i - 1]
        return self.c[j], self.c[j], j, 2

    def at_stamp(self, m):
        i = np.searchsorted(self.traded, m)
        return self.c[self.traded[i - 1]] if i else np.nan


def price_cases(f, cases):
    pays = {s: np.sort(x.s.to_numpy()) for s, x in f.groupby("sym")}
    have = {p.name for p in (DAILY / "klines").iterdir()}
    res = [dict() for _ in range(len(cases))]
    for sym, g in cases.groupby("sym"):
        if sym not in have:
            continue
        coin = Coin(sym)
        stamps = pays[sym]
        for ix, s, calm in zip(g.index, g.s, g.calm):
            r = res[ix]
            for form, (a, b) in FORMS.items():
                for tag, off in (("", 0), ("_bef", -120), ("_aft", 120), ("_calm", None)):
                    if off is None:
                        if calm < 0 or calm >= END:
                            continue
                        e = (calm - T0) // M
                    else:
                        e = (s - T0) // M + off
                    m_in, m_out = e + a, e + b
                    if m_in >= NMIN:
                        continue
                    if not (coin.has_file(m_in) and coin.has_file(m_out) and coin.has_file(min(e, NMIN - 1))):
                        r[f"why{form}{tag}"] = "file"
                        continue
                    if off:  # windows b: a payment of the same contract inside drops it
                        lo, hi = T0 + m_in * M, T0 + m_out * M
                        if ((stamps >= lo) & (stamps <= hi)).any():
                            r[f"why{form}{tag}"] = "payment"
                            continue
                    pin = coin.entry(m_in)
                    if pin is None:
                        r[f"why{form}{tag}"] = "no trade"
                        continue
                    pout = coin.exit(m_out)
                    r[f"mv{form}{tag}"] = pout[0] / pin[0] - 1
                    r[f"mvm{form}{tag}"] = pout[1] / pin[1] - 1
                    if tag:
                        continue
                    r[f"how{form}"] = pout[3]
                    # payments with entry >= 1 min before and exit >= 1 min after
                    t_in, t_out = T0 + m_in * M, T0 + int(pout[2]) * M
                    hit = stamps[(stamps >= t_in + M) & (stamps <= t_out - M)]
                    total = totalm = 0.0
                    for h in hit:
                        rate = f.paid_by[(sym, h)]
                        ps = coin.at_stamp((h - T0) // M)
                        total -= rate * ps / pin[0]
                        totalm -= rate * ps / pin[1]
                    r[f"pay{form}"], r[f"paym{form}"], r[f"npay{form}"] = total, totalm, len(hit)
    return pd.concat([cases, pd.DataFrame(res)], axis=1)


def errors(x, day, sym):
    d = x - x.mean()
    n = len(x)
    s = pd.DataFrame({"d": d, "day": day, "sym": sym})
    vd = (s.groupby("day").d.sum() ** 2).sum() / n**2
    vc = (s.groupby("sym").d.sum() ** 2).sum() / n**2
    vx = (s.groupby(["day", "sym"]).d.sum() ** 2).sum() / n**2
    return np.sqrt(vd), np.sqrt(vc), np.sqrt(max(vd + vc - vx, 0))


def draws(num, den, key, seed=7, n=5000):
    """5 to 95% of sum(num)/sum(den) with whole groups drawn again."""
    s = pd.DataFrame({"a": num, "b": den, "k": key}).groupby("k")[["a", "b"]].sum().to_numpy()
    rng = np.random.default_rng(seed)
    ix = rng.integers(0, len(s), (n, len(s)))
    v = s[ix, 0].sum(1) / s[ix, 1].sum(1)
    return np.quantile(v, [0.05, 0.95]), (v > 0).mean()


def net_range(x, day, sym):
    one = np.ones(len(x))
    a, b = draws(x, one, day)[0], draws(x, one, sym)[0]
    return a, b


def best_shares(x, day, sym):
    tot = x.sum()
    d = pd.Series(x).groupby(day).sum().nlargest(10)
    c = pd.Series(x).groupby(sym).sum().nlargest(5)
    return (d.sum() / tot, c.sum() / tot) if tot > 0 else (np.nan, np.nan)


def largest_loss(x):
    acc = 1 + np.cumsum(0.2 * x)
    peak = np.maximum.accumulate(np.maximum(acc, 1))
    return ((peak - acc) / peak).max()


def evaluate(c, form):
    a, b = FORMS[form]
    half = c.hs * (FACT[a] + FACT[b])
    cost = {"head": 10 + half * 0.53 + 0.6, "no053": 10 + half + 0.6}
    cost["twice"] = 2 * cost["head"]
    z = c[c[f"mv{form}"].notna()].sort_values(["s", "rank"])
    day, sym, year = (z.s // D).to_numpy(), z.sym.to_numpy(), z.year.to_numpy()
    out = {"form": form, "n": len(z), "days": len(np.unique(day)), "contracts": z.sym.nunique()}
    out["why"] = c[f"why{form}"].value_counts().to_dict() if f"why{form}" in c else {}
    out["exit_later_lastbefore"] = [int((z[f"how{form}"] == 1).sum()), int((z[f"how{form}"] == 2).sum())]
    out["payments"] = int(z[f"npay{form}"].sum())
    pr = {}
    for price, mv, pay in (("first", f"mv{form}", f"pay{form}"), ("mean", f"mvm{form}", f"paym{form}")):
        move, paym = z[mv].to_numpy() * 1e4, z[pay].to_numpy() * 1e4
        gain = move + paym
        for cname, cc in cost.items():
            k = cc.loc[z.index].to_numpy()
            x = gain - k
            er = errors(x, day, sym)
            r = {
                "move": move.mean(), "pay": paym.mean(), "cost": k.mean(), "net": x.mean(),
                "err_day_con_both": er, "t": x.mean() / max(er),
                "years": {int(y): [int((year == y).sum()), x[year == y].mean()] for y in (2021, 2022, 2023)},
                "without2021": [x[year > 2021].mean(), x[year > 2021].mean() / max(errors(x[year > 2021], day[year > 2021], sym[year > 2021]))],
                "best_share_days_contracts": best_shares(x, day, sym),
                "loss": largest_loss(x / 1e4),
            }
            if cname == "head":
                r["range_day_con"] = [q.tolist() for q in net_range(x, day, sym)]
                rng = np.random.default_rng(11)
                _, inv = np.unique(day, return_inverse=True)
                sh = [best_shares((x - x.mean()) * rng.choice([-1.0, 1.0], inv.max() + 1)[inv] + x.mean(), day, sym) for _ in range(2000)]
                r["even_share"] = np.median(np.array(sh), axis=0).tolist()
                r["best_days"] = pd.Series(x).groupby(pd.to_datetime(day, unit="D").strftime("%Y-%m-%d")).sum().nlargest(10).round(0).to_dict()
                r["best_contracts"] = pd.Series(x).groupby(sym).sum().nlargest(5).round(0).to_dict()
                r["gain_sum"] = x.sum()
                r["worst"] = np.sort(x)[:5].tolist()
            pr[f"{price}/{cname}"] = r
        # comparison b
        iv = z.iv.isin([4, 8]).to_numpy()
        bef, aft = z[f"{mv}_bef"].to_numpy() * 1e4, z[f"{mv}_aft"].to_numpy() * 1e4
        ok = iv & np.isfinite(bef) & np.isfinite(aft)
        sub = ok & (z.e135.to_numpy() <= -0.003 + 1e-12)
        comp = {}
        for name, sel, w in (("before", ok, bef), ("after", ok, aft), ("third", sub, bef)):
            diff = gain[sel] - w[sel]
            comp[name] = {
                "n": int(sel.sum()), "window": w[sel].mean(), "gain": gain[sel].mean(), "diff": diff.mean(),
                "err": max(errors(diff, day[sel], sym[sel])), "met": bool(gain[sel].mean() > 0 and diff.mean() >= 0.5 * gain[sel].mean()),
            }
        calm = z[f"{mv}_calm"].to_numpy() * 1e4
        fin = np.isfinite(calm)
        comp["calm"] = {"n": int(fin.sum()), "move_calm": calm[fin].mean(), "move_cases": move[fin].mean()}
        pr[f"{price}/beside"] = comp
        # share given back
        if form == 1:
            both = np.isfinite(bef) & np.isfinite(aft) & iv
            sh = {}
            for name, sel, m in (("plain", np.ones(len(z), bool), move), ("beside_off", both, move - (bef + aft) / 2),
                                 ("plain_no2021", year > 2021, move), ("beside_off_no2021", both & (year > 2021), move - (bef + aft) / 2)):
                sh[name] = {
                    "n": int(sel.sum()), "share": -m[sel].mean() / paym[sel].mean(),
                    "by_day": (-draws(m[sel], paym[sel], day[sel])[0][::-1]).tolist(),
                    "by_con": (-draws(m[sel], paym[sel], sym[sel])[0][::-1]).tolist(),
                }
            pr[f"{price}/share"] = sh
    out.update(pr)
    return out


def show(o, ind=""):
    for k, v in o.items():
        if isinstance(v, dict) and any(isinstance(x, (dict, list, tuple)) for x in v.values()):
            print(f"{ind}{k}:")
            show(v, ind + "  ")
        else:
            print(f"{ind}{k}: {fmt(v)}")


def fmt(v):
    if isinstance(v, dict):
        return "{" + ", ".join(f"{k}: {fmt(x)}" for k, x in v.items()) + "}"
    if isinstance(v, (list, tuple)):
        return "[" + ", ".join(fmt(x) for x in v) + "]"
    if isinstance(v, (float, np.floating)):
        return f"{v:.4f}" if abs(v) < 5 else f"{v:.2f}"
    return str(v)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    f = funding()
    st = rebuild(f)
    cases = make_cases(st)
    print("cases", len(cases), "days", (cases.s // D).nunique(), "contracts", cases.sym.nunique())
    cases["calm"] = calm_stamps(f, cases)
    cases["hs"] = table_hs(cases)
    f.paid_by = dict(zip(zip(f.sym, f.s), f.paid))
    c = price_cases(f, cases)
    assert c.year.max() <= 2023
    c.to_csv(OUT / "cases.csv", index=False)
    res = {form: evaluate(c, form) for form in (1, 2)}
    show(res)


if __name__ == "__main__":
    sys.exit(main())
