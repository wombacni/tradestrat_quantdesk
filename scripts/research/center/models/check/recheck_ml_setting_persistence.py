# ruff: noqa: B905, E501, E702, E731, E741, I001
"""Checker's second version on the real data, years to 2021 only. Writes statistics only."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "scripts/nl/data"))
import engine as E  # noqa: E402
from loaders_xasset import roll_safe_returns  # noqa: E402

CFG = yaml.safe_load(open(ROOT / "config/research/ml_setting_persistence.yaml"))
STORE = Path(os.environ["QUANTDESK_STORE"])
END = pd.Timestamp("2021-12-31")


def read(key):
    d = pd.read_parquet(STORE / CFG["data"][key])
    if "date" in d.columns:
        d = d[d["date"] <= END]
    else:
        d = d[d.index <= END]
    return d


def load(variant):
    """groups of members: name -> DataFrame of daily returns; and the daily T-bill."""
    out = {}
    d = read("industries")
    out["industries"] = d.reset_index().pivot(index="date", columns="series", values="value")
    t = read("tbill")
    rf = t[t.series == "RF"].value.sort_index()
    c = CFG["countries"]
    d = read("countries")
    d = d[d.location.isin(c["list"]) & (d.date >= pd.Timestamp(c["from"]))
          & (d.n_stocks >= c["least_stocks"]) & (d.date.dt.dayofweek < 5)]
    p = d.pivot(index="date", columns="location", values="ret")
    assert p.shape[1] == 21
    out["countries"] = p.clip(-CFG["cut"], CFG["cut"])
    d = read("factors")
    d = d[d.date >= pd.Timestamp(CFG["factors"]["from"])]
    out["factors"] = d.pivot(index="date", columns="name", values="ret")
    assert out["factors"].shape[1] == 153
    fu = read("futures")
    for g, markets in CFG["futures"].items():
        cols = {}
        for m in markets:
            x = fu[fu.market == m].drop(columns="market").sort_index(kind="stable")
            assert len(x)
            wk = x.index.dayofweek < 5
            if variant.get("weekend_after"):        # returns first, weekend rows dropped after
                r = roll_safe_returns(x[~x.index.duplicated()])
                r = r[r.index.dayofweek < 5]
            else:                                   # weekend rows dropped, then returns
                x = x[wk]
                r = roll_safe_returns(x[~x.index.duplicated()])
            if variant.get("price_calendar"):       # a row with a price but no return counts 0
                r = r.fillna(0.0)
            cols[m] = r.clip(-CFG["cut"], CFG["cut"])
        out[g] = pd.DataFrame(cols).sort_index()
    return out, rf


def build_units(groups, rf, long_only=False, tbill_all=False):
    units = []
    for rule, spec in CFG["units"].items():
        if long_only and rule != "RS":
            continue
        for name, members in spec.items():
            ret = pd.concat([groups[g] for g in members], axis=1).sort_index()
            ret = ret[ret.notna().any(axis=1)]
            bps = []
            for g in members:
                key = g if g in ("fx", "bond") else "default"
                bps += [CFG["costs_bps"][key]] * groups[g].shape[1]
            r_d = rf.reindex(ret.index.union(rf.index)).ffill().reindex(ret.index).fillna(0.0)
            rf_arr = None
            if rule == "TS" and name == "industries":
                ret = ret.sub(r_d, axis=0)
            if long_only and (tbill_all or name == "industries"):
                rf_arr = r_d.to_numpy()
            u = E.Unit(ret, rf_arr)
            fam = name if name in ("industries", "countries", "factors") else "futures"
            units.append({"id": f"{rule} {name}", "rule": rule, "family": fam, "u": u,
                          "rate": np.array(bps, float) / 1e4})
    return units


def books(units, mult, long_only=False):
    rule_of = lambda x: "LONG" if long_only else x["rule"]
    for x in units:
        if "Ps" not in x:
            x["Ps"], x["h"] = E.unit_setup(x["u"], rule_of(x), long_only)
    return [dict(E.unit_books(x["u"], x["Ps"], x["h"], x["rate"] * mult, long_only=long_only),
                 id=x["id"], family=x["family"], month=x["u"].month) for x in units]


def six(units, mult):
    return [dict(E.unit_books(x["u"], x["Ps"], x["h"], x["rate"] * mult, use=range(1, 7)),
                 id=x["id"], family=x["family"], month=x["u"].month) for x in units]


def measure(bs, kind):
    diffs, months = [], []
    for b in bs:
        m = b["F_months"] if kind == "F" else b["D_months"]
        if len(m) == 0:
            continue
        if kind == "D":
            x = E.vol1(b["choice"][1][m]) - E.vol1(b["avg"][1][m])
        elif kind == "F":
            x = E.vol1(b["choice"][1][m]) - E.vol1(b["old"][1][m])
        elif kind == "K":
            x = E.vol1(b["choice"][1][m]) - np.mean([E.vol1(n[m]) for n in b["net_s"]], axis=0)
        elif kind == "smoothing":
            x = E.vol1(b["avg"][1][m]) - np.mean([E.vol1(n[m]) for n in b["net_s"]], axis=0)
        diffs.append(x)
        months.append(b["month"][m])
    return E.cluster(diffs, months)


def sharpe_of(bs, which):
    """pooled: 12 x mean over unit-months at vol one; portfolio: units in equal parts by month."""
    rows = []
    for b in bs:
        m = b["D_months"]
        rows.append(pd.DataFrame({"m": b["month"][m], "x": E.vol1(b[which][1][m])}))
    d = pd.concat(rows)
    p = d.groupby("m").x.mean()
    return {"pooled": float(12 * d.x.mean()),
            "portfolio": float(p.mean() / p.std() * np.sqrt(12))}


def agreement(bs):
    out = {}
    edges = {"1-5": (1, 5), "6-10": (6, 10), "11-20": (11, 20), "over 20": (21, 999)}
    for key, field in (("after_costs", "net_s"), ("before_costs", "gross_s")):
        per = {k: [] for k in edges}
        for b in bs:
            yr = b["month"] // 12
            h = b["h"]
            years = [y for y in np.unique(yr) if (yr == y).sum() == 12
                     and np.flatnonzero(yr == y)[0] >= h]
            v = np.array([b[field][:, yr == y].sum(axis=1) for y in years])
            d = v - v.mean(axis=1, keepdims=True)
            A = d @ d.T / 6
            gap = np.abs(np.subtract.outer(years, years))
            iu = np.triu_indices(len(years), 1)
            for k, (lo, hi) in edges.items():
                sel = (gap[iu] >= lo) & (gap[iu] <= hi)
                if sel.any():
                    per[k].append((A[iu][sel].mean(), len(years), sel.sum(), A[iu][sel].sum()))
        out[key] = {k: {"by_unit_years": float(np.average([a for a, *_ in v],
                                                        weights=[n for _, n, *_ in v])),
                        "pooled_pairs": float(sum(s for *_, s in v) / sum(c for _, _, c, _ in v))}
                    for k, v in per.items()}
    return out


def changes(bs):
    out, c, n = {}, 0, 0
    for b in bs:
        p = [b["picks"][y] for y in b["years"]]
        k = sum(a != z for a, z in zip(p[1:], p[:-1]))
        out[b["id"]] = {"years": len(p), "changes": int(k),
                        "picks": [E.LB[i] for i in p]}
        c, n = c + k, n + len(p) - 1
    out["all"] = {"changes": int(c), "of": int(n), "share": c / n}
    return out


def by_unit(bs):
    out = {}
    for b in bs:
        m = b["D_months"]
        one = {"history_from": f"{b['month'][b['h']] // 12}-{b['month'][b['h']] % 12 + 1:02d}",
               "first_year": int(b["years"][0]), "years": len(b["years"]),
               "F_years": len(b["old_years"]),
               "D": float(12 * (E.vol1(b["choice"][1][m]) - E.vol1(b["avg"][1][m])).mean()),
               "K": float(12 * (E.vol1(b["choice"][1][m])
                                - np.mean([E.vol1(x[m]) for x in b["net_s"]], axis=0)).mean()),
               "sr_average": float(12 * E.vol1(b["avg"][1][m]).mean()),
               "sr_choice": float(12 * E.vol1(b["choice"][1][m]).mean()),
               "turn_choice": float(b["choice"][2][m].mean()),
               "turn_average": float(b["avg"][2][m].mean())}
        f = b["F_months"]
        if len(f):
            one["F"] = float(12 * (E.vol1(b["choice"][1][f]) - E.vol1(b["old"][1][f])).mean())
        out[b["id"]] = one
    return out


def run(variant, full=True):
    groups, rf = load(variant)
    units = build_units(groups, rf)
    res = {}
    for mult, tag in ((1, "single"), (CFG["costs_bps"]["double"], "double")):
        bs = books(units, mult)
        r = {k: measure(bs, k) for k in ("D", "F", "K", "smoothing")}
        r["sharpe_average"] = sharpe_of(bs, "avg")
        r["sharpe_choice"] = sharpe_of(bs, "choice")
        for fam in CFG["families"]:
            sub = [b for b in bs if b["family"] != fam]
            r[f"D without {fam}"] = measure(sub, "D")
            r[f"F without {fam}"] = measure(sub, "F")
        b6 = six(units, mult)
        for a, b in zip(bs, b6):
            assert a["years"] == b["years"]
        r["D without one month"] = measure(b6, "D")
        r["F without one month"] = measure(b6, "F")
        r["units"] = by_unit(bs)
        if full:
            r["agreement"] = agreement(bs)
            r["changes"] = changes(bs)
        parts = [r[f"D without {p}"]["est"] for p in CFG["families"] + ["one month"]]
        D, K, F = r["D"], r["K"], r["F"]
        one = D["low"] > 0 and K["low"] > 0
        two = D["high"] < CFG["margin"]
        if D["low"] > 0 and not K["low"] > 0:
            v = "3 undecided: D above zero but not because the choice picks well"
        elif two:
            v = ("2 take the average" if all(p < CFG["middle"] for p in parts)
                 else "3 undecided, hangs on a part")
        elif one:
            v = ("1 choosing pays" if all(p > CFG["middle"] for p in parts)
                 else "3 undecided, hangs on a part")
        else:
            v = "3 undecided"
        r["verdict"] = v
        r["second_verdict"] = ("not shown" if not F["low"] > 0 else
                               "a fresh choice is worth more")
        res[tag] = r
    if full:
        for name, tb_all in (("long_only", False), ("long_only_tbill_everywhere", True)):
            lu = build_units(groups, rf, long_only=True, tbill_all=tb_all)
            for mult, tag in ((1, "single"), (2, "double")):
                lb = books(lu, mult, long_only=True)
                res[tag][name] = {"D": measure(lb, "D"), "smoothing": measure(lb, "smoothing"),
                                  "K": measure(lb, "K"), "units": by_unit(lb)}
    return res


if __name__ == "__main__":
    which = sys.argv[1]
    variant = {"primary": {}, "weekend_after": {"weekend_after": True},
               "price_calendar": {"price_calendar": True}}[which]
    res = run(variant, full=which in ("primary", "weekend_after"))
    (HERE / f"figures_{which}.json").write_text(json.dumps(res, indent=1))
    for tag, r in res.items():
        print(tag)
        for k, v in r.items():
            if isinstance(v, dict) and "est" in v:
                print(f"  {k:24s} {v['est']:+.4f}  se {v['se']:.4f}  [{v['low']:+.4f}, {v['high']:+.4f}]"
                      f"  um {v['unit_months']} uy {v['unit_years']} from {v['first_year']}")
        print("  verdict", r["verdict"], "|", r["second_verdict"])
        print("  SR avg", r["sharpe_average"], "SR choice", r["sharpe_choice"])
