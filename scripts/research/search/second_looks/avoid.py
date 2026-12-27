# ruff: noqa: E501
"""Step 3: do the desk's momentum and calm-profitable books gain by not buying what the search learned to avoid?

    python avoid.py A|S|R      one panel at a time (Russell 1000; S&P 400 and 600; Russell rest), writes daily series
    python avoid.py report     reads the three and prints the verdict figures
Flags and variants are fixed in SECOND_LOOKS.md, section 3."""

import gc
import sys

import numpy as np
import pandas as pd
import sl

sys.path.insert(0, str(sl.SEARCH / "us_stocks"))
import v2_core as v  # noqa: E402
from us23_compare_lib import scores  # noqa: E402

from quantdesk import us_panel  # noqa: E402

FLAGS = ["F1", "F2", "F3", "F4", "F5"]
v.SETS["A"] = ["r1000"]
NEED = ["cik", "accepted", "period", "operating_cash_flow", "research_and_development", "interest_expense", "total_assets"]


def flags(p):
    """{signal session: frame of the eligible stocks with one column per flag}."""
    names, days = p.names, p.days
    q = us_panel.load(v.SETS[p.tag], start="2017-01-03", end=v.END, lookback=252, fields=("open", "high", "low"))
    c = q.close.reindex(columns=names)
    assert (c.index == days).all()
    o, hi, lo = (q.more[k].reindex(columns=names) for k in ("open", "high", "low"))
    before = c.shift()  # all four fields are total-return levels
    tr = (np.maximum(hi, before) - np.minimum(lo, before)) / before
    atr = tr.rolling(14, min_periods=10).mean().shift()
    bad = ((o / before - 1) <= -atr) & (c < o)
    ratio = (o / c).stack().median()
    assert 0.98 < ratio < 1.02, ratio
    del hi, lo, tr, q, o, before, atr
    # earnings filings: first session whose open comes after the filing (before 9:30: the same day), or the running session
    e = pd.read_parquet(sl.OUT / "earn.parquet")
    co = p.info.drop_duplicates(["cik", "label"])[["cik", "label"]].dropna()
    co = co.assign(cik=co["cik"].astype(str).str.zfill(10))
    e = e.assign(cik=e["cik"].astype(str).str.zfill(10)).merge(co, on="cik")
    day = e["ny"].dt.normalize().where(e["ny"].dt.hour < 16, e["ny"].dt.normalize() + pd.Timedelta(days=1))
    e["s"] = days.searchsorted(day)
    e["j"] = names.get_indexer(e["label"])
    x = e[(e["s"] < len(days)) & (e["ny"] >= days[0])]
    told = np.zeros(bad.shape, bool)
    told[x["s"], x["j"]] = True
    fell = pd.DataFrame(told & bad.to_numpy()).rolling(20, min_periods=1).max().to_numpy() > 0
    # late: last year's date kept twice within 3 days, now 5 sessions over it without a report
    late = np.zeros(bad.shape, bool)
    for j, g in e.groupby("j"):
        d = np.sort(g["ny"].dt.normalize().unique())
        for i in range(len(d)):
            exp, back = d[i] + np.timedelta64(364, "D"), d[i] - np.timedelta64(364, "D")
            if np.abs(d - back).min() > np.timedelta64(3, "D") or exp < days[0].to_datetime64():
                continue
            k = days.searchsorted(exp)
            got = d[(d >= exp - np.timedelta64(30, "D"))]
            a, b = k + 5, min(k + 45, len(days))
            if len(got):
                b = min(b, days.searchsorted(got[0]))
            if a < b:
                late[a:b, j] = True
    pro = pd.read_parquet(sl.OUT / "promoted.parquet")
    up = np.zeros(bad.shape, bool)
    for z in pro.itertuples():
        if z.label in names:
            up[days.searchsorted(z.ann, "right") - 1 : days.searchsorted(z.chg), names.get_loc(z.label)] = True
    r = c.pct_change(fill_method=None).to_numpy()
    churn = pd.read_parquet(sl.OUT / "churn.parquet")
    out = {}
    for t in p.signals:
        y = scores(p, t)
        p._cache.clear()
        j = y.index.to_numpy()
        f = pd.DataFrame({"F1": fell[t, j], "F2": up[t, j]}, index=j)
        qe = days[t] + pd.Timedelta(days=1) - pd.offsets.QuarterEnd(1)
        if (days[t] - qe).days < 48:
            qe -= pd.offsets.QuarterEnd(1)
        w = churn[churn["quarter"] == qe].drop_duplicates("label").set_index("label")["owner_churn"].reindex(names[j])
        f["F3"] = (w.rank(pct=True) <= 0.2).to_numpy()
        m = np.sort(np.nan_to_num(r[t - 20 : t + 1, j]), axis=0)[-5:].mean(axis=0)
        f["F4"] = pd.Series(m).rank(pct=True).to_numpy() > 0.9
        f["F5"] = late[t, j]
        f["ter"] = pd.qcut(y["vol"].rank(method="first"), 3, labels=False).to_numpy()
        f["mom"], f["cash"] = y["mom"], y["q"].where(y["v"] <= 0.5)
        out[t] = f
    return out


def build(p, tab, col, use=FLAGS, sell=False, deal=None, n=40, keep=80):
    """Monthly book of the n best by ``col``; flagged names are not bought (and with ``sell`` not kept)."""
    out, held, log = {}, set(), []
    for t, f in tab.items():
        s = f[col].dropna().sort_values(ascending=False, kind="stable")
        bad = f[list(use)].any(axis=1) if use else pd.Series(False, index=f.index)
        if deal is not None:
            z = bad.to_numpy().copy()
            for k in range(3):
                i = np.flatnonzero(f["ter"].to_numpy() == k)
                z[i] = z[deal.permutation(i)]
            bad = pd.Series(z, index=f.index)
        no = set(bad.index[bad])
        order = list(s.index)
        stay = [j for j in order[:keep] if j in held and not (sell and j in no)][:n]
        new = [j for j in order if j not in held and j not in no][: n - len(stay)]
        log += [(t, j) for j in new]
        held = set(stay + new)
        out[t] = {j: 1 / n for j in held}
    return out, log


def main(tag):
    p = v.Panel(tag)
    p.f = p.f[p.f["period"] >= "2015-06-30"][NEED].copy()  # the first runs held 7 GB because of this table
    gc.collect()
    tab = flags(p)
    share = pd.concat([f[FLAGS].assign(any=f[FLAGS].any(axis=1)) for f in tab.values()])
    print(tag, "eligible", round(np.mean([len(f) for f in tab.values()])), "share flagged", share.mean().round(3).to_dict())
    res, rng = {}, np.random.default_rng(7)
    for col in ["mom"] if tag == "A" else ["mom", "cash"]:
        plain, log = build(p, tab, col, use=[])
        res[col, "plain"] = v.run(p, plain)
        for k, a in {"V1": {}, "V2": {"sell": True}, "V3": {"use": ["F1", "F2", "F3", "F5"]}}.items():
            res[col, k] = v.run(p, build(p, tab, col, **a)[0])
        for k in FLAGS:
            res[col, k] = v.run(p, build(p, tab, col, use=[k])[0])
        for i in range(100):
            res[col, f"p{i}"] = v.run(p, build(p, tab, col, deal=rng)[0])
        # what the plain book bought: next 21 sessions of flagged and other purchases, less all eligible stocks
        g = []
        for t, j in log:
            w = p.ret[t + 2 : t + 23]
            e = tab[t].index.to_numpy()
            fut = np.prod(1 + w[:, j]) - 1 - np.mean(np.prod(1 + w[:, e], axis=0) - 1)
            g.append({"r": fut * 1e4, **tab[t].loc[j, FLAGS].to_dict()})
        g = pd.DataFrame(g)
        g["any"] = g[FLAGS].any(axis=1)
        print(tag, col, "purchases", len(g), "all", round(g["r"].mean()), {k: (int(g[k].sum()), round(float(g["r"][g[k].astype(bool)].mean()), 0)) for k in [*FLAGS, "any"]}, "not flagged", round(g["r"][~g["any"]].mean()))
        print("  turnover", {k: round(res[col, k].attrs["turn"], 2) for k in ("plain", "V1", "V2", "V3")})
    d = pd.DataFrame({f"{a}|{b}": s for (a, b), s in res.items()})
    d["rf"] = p.rf
    d["spy"] = p.spy
    d.to_parquet(sl.OUT / f"avoid_{tag}.parquet")


def report():
    a, s, r = (pd.read_parquet(sl.OUT / f"avoid_{t}.parquet") for t in "ASR")
    books = {"M1 momentum, Russell 1000": [(a, "mom")], "M2 momentum, S&P 400 and 600": [(s, "mom")], "C calm cash earners, S&P 400/600 and Russell rest": [(s, "cash"), (r, "cash")]}
    month = lambda x: (1 + x).groupby(x.index.to_period("M")).prod() - 1  # noqa: E731
    mean, place = {}, []
    for name, parts in books.items():
        z = lambda k, parts=parts: sum(d[f"{c}|{k}"] for d, c in parts) / len(parts)  # noqa: E731
        base = z("plain").dropna()
        rf = parts[0][0]["rf"]
        print(name, "plain", sl.fmt(sl.line(base, rf)))
        q = np.array([(z(f"p{i}") - base).mean() * 252 for i in range(100)])
        place.append(q)
        for k in ("V1", "V2", "V3", *FLAGS):
            x = z(k).dropna()
            g = month(x) - month(base)
            yr = g.groupby(g.index.year).sum()
            fig = f"{sl.fmt(sl.line(x, rf))} against {sl.fmt(sl.line(base, rf))}: {g.mean() * 12:+.2%} a year (t {sl.tstat(g, 3):.1f}), years {yr.round(3).tolist()}"
            if k == "V1":
                fig += f"; placebo middle {np.median(q):+.2%}, 90th {np.quantile(q, 0.9):+.2%}, beats {np.mean((x - base).mean() * 252 > q):.0%}"
            mean.setdefault(k, []).append((x - base).mean() * 252)
            sl.log("AVOID", f"{name}: {k}", f"{base.index[0].date()} to {base.index[-1].date()}", fig)
    p = np.mean(place, axis=0)
    print("mean of the three books", {k: round(float(np.mean(m)), 4) for k, m in mean.items()}, "| V1 beats", np.mean(np.mean(mean["V1"]) > p), "of the placebo means; middle", np.median(p).round(4), "90th", np.quantile(p, 0.9).round(4))
    x = pd.concat([month(sum(d[f"{c}|V1"] for d, c in ps) / len(ps)) - month(sum(d[f"{c}|plain"] for d, c in ps) / len(ps)) for ps in books.values()], axis=1).mean(axis=1)
    print("three books together: V1 less plain", f"{x.mean() * 12:+.2%} (t {sl.tstat(x, 3):.1f}), smallest gain five years could show {2.8 * x.std() / len(x) ** 0.5 * 12:.1%}")


if __name__ == "__main__":
    report() if sys.argv[1] == "report" else main(sys.argv[1])
