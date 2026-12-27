# ruff: noqa: E501
"""Part 1: every loss-limited book at the scale of equal largest loss and of equal volatility with its benchmark. Writes s1_*.csv."""
import numpy as np
import pandas as pd
import rb
from rb import lib

B = pd.read_pickle(rb.SCRATCH / "books.pkl")
B["coins"] = pd.read_pickle(rb.SCRATCH / "coins.pkl")
if __name__ == "__main__":
    pd.set_option("display.width", 260, "display.max_columns", 60)
    rows, tr = [], []
    qqq = lib.fund("QQQ")
    B["mom against QQQ"] = B["mom"].assign(bench=qqq.reindex(B["mom"].index))
    boot = rb.C["bootstrap"]
    for name, d in B.items():
        coin = name == "coins"
        S = rb.C["financing"]["coins"] if coin else rb.S
        py, block = rb.year_of(d), boot["coins_block_months"] if coin else boot["block_months"]
        md = lib.max_dd(d.bench)
        ks = {"loss": rb.scale_for_loss(d, md, S), "vol": rb.scale_for_vol(d)}
        for how, k in ks.items():
            r = rb.at(d, k, S)
            est = rb.growth_interval(r, d.bench, block, per_year=py)
            row = {"book": name, "equal": how, "years": len(d) / py, "scale": k, "risky share": d.expo.mean() * k, "share of days with a loan": float((k * d.expo > 1.0001).mean()),
                   "return 1x": rb.cagr(d.net, py), "loss 1x": lib.max_dd(d.net), "return": rb.cagr(r, py), "loss": lib.max_dd(r), "vol": r.std() * py**.5, "bench": rb.cagr(d.bench, py), "bench loss": md,
                   "bench vol": d.bench.std() * py**.5, "diff": est[0], "lo": est[1], "hi": est[2], "p<=0": est[3]}
            for s in rb.C["financing"]["shown"]:
                row[f"diff at {s}"] = (rb.cagr(rb.at(d, k, s), py) - row["bench"]) * 100
            if how == "loss":  # the scale solved again on every resampled history: its own uncertainty is inside
                M, out = rb.month_rows(d.index), []
                n, f, e, h = (d[c].to_numpy(float) for c in ("net", "rf", "expo", "bench"))
                bill = d.bill.to_numpy() if coin else np.zeros(len(d))
                for q in rb.month_draws(len(M), block, boot["draws_resolved"], 7):
                    i = np.concatenate([M[j] for j in q])
                    t, lo, hi = lib.max_dd(h[i]), 0.0, 10.0
                    for _ in range(11):
                        z = (lo + hi) / 2
                        v = rb.scaled(n[i], f[i], e[i], z, S, 10 if coin else 5, bill[i], py)
                        lo, hi = (z, hi) if v.min() > -1 and lib.max_dd(v) > t else (lo, z)
                    v = rb.scaled(n[i], f[i], e[i], lo, S, 10 if coin else 5, bill[i], py)
                    out.append((lo, (rb.cagr(v, py) - rb.cagr(h[i], py)) * 100))
                o = np.array(out)
                row |= {"scale lo": np.percentile(o[:, 0], 2.5), "scale mid": np.median(o[:, 0]), "scale hi": np.percentile(o[:, 0], 97.5), "re lo": np.percentile(o[:, 1], 2.5), "re mid": np.median(o[:, 1]), "re hi": np.percentile(o[:, 1], 97.5)}
            rows.append(row)
        for k in rb.C["scales"]["fixed"]:
            r = rb.at(d, k, S)
            rows.append({"book": name, "equal": f"{k} times", "scale": k, "return": rb.cagr(r, py), "loss": lib.max_dd(r), "vol": r.std() * py**.5, "bench": rb.cagr(d.bench, py), "bench loss": md, "diff": (rb.cagr(r, py) - rb.cagr(d.bench, py)) * 100})
    t = pd.DataFrame(rows)
    t.to_csv(rb.HERE / "s1_equal.csv", index=False, float_format="%.4f")
    print(t[t.equal == "loss"].drop(columns="equal").round(3).T.to_string())
    print(t[t.equal == "vol"].drop(columns="equal").dropna(axis=1).round(3).T.to_string())
    print(t[t.equal.str.contains("times")][["book", "equal", "return", "loss", "vol", "bench", "bench loss", "diff"]].round(3).to_string(index=False))
    tr += [{"idea": "rb_equal", "variant": f"{x.equal}: scale {x.scale:.2f}" if x.equal in ("loss", "vol") else x.equal, "book": x.book, "period": f"{B[x.book].index[0].date()} {B[x.book].index[-1].date()}",
            "figure": f"cagr {x['return']:.3f}, mdd {x.loss:.2f}, minus benchmark {x['diff']:+.2f} points"} for _, x in t.iterrows()]
    # the scale of one part of the history applied to the others
    out = []
    H, T = rb.C["halves"], rb.C["thirds"]
    for name in ("index_mix", "index_trend", "index_turn", "winners_turn", "long_two_part"):
        d = B[name]
        for lab, cut in (("halves", H), ("thirds", T)):
            parts = [d.loc[a:z] for a, z in zip(cut[::2], cut[1::2], strict=True)]
            for i, p in enumerate(parts):
                if len(p) < 2520:
                    continue
                k = rb.scale_for_loss(p, lib.max_dd(p.bench))
                for j, q in enumerate(parts):
                    if len(q) < 2520:
                        continue
                    r = rb.at(q, k)
                    out.append({"book": name, "cut": lab, "scale from": i + 1, "used in": j + 1, "scale": k, "1x loss": lib.max_dd(q.net), "loss": lib.max_dd(r), "bench loss": lib.max_dd(q.bench), "return": rb.cagr(r), "bench": rb.cagr(q.bench), "diff": (rb.cagr(r) - rb.cagr(q.bench)) * 100})
    o = pd.DataFrame(out)
    o.to_csv(rb.HERE / "s1_carried.csv", index=False, float_format="%.4f")
    print(o.round(3).to_string(index=False))
    tr += [{"idea": "rb_carried", "variant": f"scale {x.scale:.2f} from part {x['scale from']} of {x['cut']}", "book": x.book, "period": f"part {x['used in']}", "figure": f"mdd {x.loss:.2f} (index {x['bench loss']:.2f}), diff {x['diff']:+.2f}"} for _, x in o.iterrows()]
    rb.log(tr)
