# ruff: noqa: E501
"""Part 4: what is left at the sceptics' forward figures. Each series keeps its days, swings and falls; only its mean excess return
is moved (params.yaml, forward). Growth by scale, the scale of most growth, ten-year losses, equal risk on forward figures, and how
far the largest loss of one period says anything about the next. Writes s4_*.csv."""
import numpy as np
import pandas as pd
import rb
from rb import lib

F, TEN = rb.C["forward"], rb.C["ten_years"]
GRID = np.round(np.arange(0, 5.01, .05), 2)
SHOW = [1.0, 1.25, 1.5, 2.0, 2.5, 3.0]


def moved(d, points):
    x = d.net - d.rf
    return d.assign(net=d.net - x.mean() + points / 25200)


def grow(d, k):
    """Compound return a year less the T-bill's, points."""
    r = rb.at(d, k)
    return (rb.cagr(r) - rb.cagr(d.rf)) * 100 if r.min() > -1 else np.nan


def decades(d, ks, draws, block, seed=3, months=120):
    """Largest losses of resampled ten-year histories, (draws, scales); finished returns in blocks of months."""
    M = rb.month_rows(d.index)
    R = np.stack([rb.at(d, k).to_numpy() for k in ks], axis=1)
    L = np.log1p(np.maximum(R, -.999999))
    out, end = np.empty((draws, len(ks))), np.empty((draws, len(ks)))
    for n, q in enumerate(rb.month_draws(len(M), block, draws, seed, months)):
        c = np.cumsum(L[np.concatenate([M[j] for j in q])], axis=0)
        out[n] = np.exp((c - np.maximum(np.maximum.accumulate(c, axis=0), 0)).min(0)) - 1
        end[n] = c[-1]
    return out, end


def rerun(d, ks, draws, block, months=120, seed=4):
    """The same with the mix of the gates run again on every resampled market. ``d``: bench and rf."""
    M = rb.month_rows(d.index)
    b, f = d.bench.to_numpy(), d.rf.to_numpy()
    out, held = np.empty((draws, len(ks))), np.empty(draws)
    end, hend = np.empty((draws, len(ks))), np.empty(draws)
    base = pd.period_range("1900-01", periods=months + 14, freq="M").start_time
    for n, q in enumerate(rb.month_draws(len(M), block, draws, seed, months + 14)):
        i = np.concatenate([M[j] for j in q])
        ix = pd.DatetimeIndex(np.concatenate([np.asarray(base[m] + pd.to_timedelta(np.arange(len(M[j])), "D")) for m, j in enumerate(q)]))
        mk, rf = pd.Series(b[i], ix), pd.Series(f[i], ix)
        e = rb.gates(mk)["mix"]
        z = ix >= base[14]
        x = pd.DataFrame({"net": rb.gated(mk, rf, e, 10), "rf": rf, "expo": e})[z]
        held[n], hend[n] = lib.max_dd(mk[z]), np.log1p(mk[z]).sum()
        for j, k in enumerate(ks):
            r = np.maximum(rb.at(x, k).to_numpy(), -.999999)
            out[n, j], end[n, j] = lib.max_dd(r), np.log1p(r).sum()
    return out, held, end, hend


if __name__ == "__main__":
    pd.set_option("display.width", 250, "display.max_columns", 60)
    B = pd.read_pickle(rb.SCRATCH / "books.pkl")
    P = F["market_premium"]
    own = lambda d: d.assign(net=d.bench, expo=1.0)  # noqa: E731
    mod = B["index_mix"].loc["1963":]
    A = B["portfolio_a"]
    pairs = {  # name: (book, expected points above bills, benchmark's own expected points)
        "index mix 1928-2021": (B["index_mix"], P * B["index_mix"].expo.mean(), P), "index mix 1963-2021": (mod, P * mod.expo.mean(), P),
        "winners filtered 1928-2021": (B["winners_turn"], P * B["winners_turn"].expo.mean(), P), "half winners, half Treasuries 1963-2021": (B["long_two_part"], None, P),
        "desk momentum filtered 2008-21": (B["mom"], P * B["mom"].expo.mean(), P), "portfolio A 2008-21": (A, 4.83, P), "60/40 2008-21": (B["sixty_forty"], 5.28, P), "60/40 1963-2021": (B["sixty_forty_long"], 5.28, P)}
    rows, tr = [], []
    for name, (d, mu, pb) in pairs.items():
        if mu is None:  # winners' half at the premium, Treasuries 2.2 as the draft
            mu = .5 * P * (2 * d.expo.mean() - 1) + .5 * 2.2
        for case, m in (("expected", 1.0), ("half", F["half"])):
            x, y = moved(d, mu * m), moved(own(d), pb * m)
            g = np.array([grow(x, k) for k in GRID])
            h = np.array([grow(y, k) for k in GRID])
            ks = [*SHOW, float(GRID[np.nanargmax(g)])]
            L, _ = decades(x, np.r_[ks, GRID[10:61:5]], TEN["draws"], TEN["block_months"])
            H, _ = decades(y, [1.0], TEN["draws"], TEN["block_months"])
            t5, med = np.percentile(L, 5, axis=0), np.median(L, axis=0)
            fine = GRID[10:61:5]
            q5 = np.interp(-np.percentile(H, 5), -t5[len(ks):], fine)  # scale with the index's bad-decade loss (1 in 20)
            qm = np.interp(-np.median(H), -med[len(ks):], fine)
            kd = rb.scale_for_loss(x, lib.max_dd(y.net))
            kv = float((y.net - y.rf).std() / (x.net - x.rf).std())
            rows.append({"book": name, "case": case, "points above bills": mu * m, "index: growth at 1x": grow(y, 1), "index: best scale": GRID[np.nanargmax(h)], "index: P(loss>50%)": float((H < -.5).mean()),
                         "index: bad decade": np.percentile(H, 5), **{f"g {k}": grow(x, k) for k in SHOW}, "best scale": ks[-1], "g best": np.nanmax(g), **{f"P50 {k}": float((L[:, j] < -.5).mean()) for j, k in enumerate(SHOW)}, "P50 best": float((L[:, len(SHOW)] < -.5).mean()),
                         "k equal loss": kd, "g equal loss": grow(x, kd), "k equal vol": kv, "g equal vol": grow(x, kv), "k equal bad decade": q5, "g equal bad decade": grow(x, q5), "k equal middle decade": qm, "g equal middle decade": grow(x, qm)})
    t = pd.DataFrame(rows)
    t.to_csv(rb.HERE / "s4_forward.csv", index=False, float_format="%.4f")
    print(t.set_index(["book", "case"]).T.round(2).to_string())
    for _, x in t.iterrows():
        tr.append({"idea": "rb_forward", "variant": f"{x.case}: equal loss {x['k equal loss']:.2f}, best {x['best scale']:.2f}", "book": x.book, "period": "forward figures", "figure": f"growth over bills {x['g equal loss']:.2f} at equal loss, index {x['index: growth at 1x']:.2f}; best {x['g best']:.2f}"})
    # rule run again on resampled markets
    d = B["index_mix"]
    ks = [1.0, 1.25, 1.5, 2.0]
    rows = []
    for lab, m in (("development mean", None), ("expected", 1.0), ("half", F["half"])):
        z = d if m is None else d.assign(bench=moved(own(d), P * m).net)
        for block, n in ((12, 1000), (36, 500)):
            L, H, E, HE = rerun(z, ks, n, block)
            row = {"mean": lab, "block": block, "index P50": (H < -.5).mean(), "index bad": np.percentile(H, 5), "index median loss": np.median(H)}
            for j, k in enumerate(ks):
                row |= {f"P50 {k}": (L[:, j] < -.5).mean(), f"bad {k}": np.percentile(L[:, j], 5), f"median loss {k}": np.median(L[:, j]), f"growth minus index {k}": (E[:, j] - HE).mean() * 10, f"P(ahead of index) {k}": (E[:, j] > HE).mean(), f"P(ahead, loss no deeper) {k}": ((E[:, j] > HE) & (L[:, j] >= H)).mean()}
            rows.append(row)
    t2 = pd.DataFrame(rows)
    t2.to_csv(rb.HERE / "s4_rerun.csv", index=False, float_format="%.4f")
    print(t2.T.round(2).to_string())
    tr += [{"idea": "rb_rerun", "variant": f"mix {k} times, blocks {x.block}", "book": "US market resampled, 10 years", "period": x["mean"], "figure": f"P(loss>50%) {x[f'P50 {k}']:.3f}, index {x['index P50']:.3f}"} for _, x in t2.iterrows() for k in ks]
    # thirty years: the largest loss of the next period against the last
    L, H, _, _ = rerun(d, [1.0, 1.5, 2.0], 400, 36, months=360, seed=8)
    seen = {k: lib.max_dd(rb.at(d.loc["1992":], k)) for k in (1.0, 1.5, 2.0)}
    sh = lib.max_dd(d.bench.loc["1992":])
    print("30-year largest loss, resampled 1928-2021: index 5/50/95%", np.percentile(H, [5, 50, 95]).round(2), "seen 1992-2021", round(sh, 2), "share deeper", (H < sh).mean())
    for j, k in enumerate((1.0, 1.5, 2.0)):
        print("  mix", k, np.percentile(L[:, j], [5, 50, 95]).round(2), "seen 1992-2021", round(seen[k], 2), "share deeper", (L[:, j] < seen[k]).mean())
        tr.append({"idea": "rb_thirty_years", "variant": f"mix {k} times", "book": "US market resampled", "period": "30 years", "figure": f"median loss {np.median(L[:, j]):.2f}, seen {seen[k]:.2f}, share deeper {(L[:, j] < seen[k]).mean():.2f}"})
    # rolling: next 30 years against the last 30, every year
    for lab, s in (("index", d.bench), ("mix", d.net)):
        v = [(lib.max_dd(s.loc[str(y - 30):str(y - 1)]), lib.max_dd(s.loc[str(y):str(y + 29)])) for y in range(1958, 1993)]
        print(lab, "split years 1958 to 1992: next 30 deeper than last 30 in", sum(b < a for a, b in v), "of", len(v), "ratio next/last", np.round([min(b / a for a, b in v), max(b / a for a, b in v)], 2))
    # calendar pieces
    rows = []
    for a, z in (("1928", "1945"), ("1946", "1962"), ("1963", "1981"), ("1982", "1999"), ("2000", "2012"), ("2013", "2021"), ("1946", "2021"), ("1963", "2021")):
        x = d.loc[a:z]
        rows.append({"span": f"{a}-{z}", "index": rb.cagr(x.bench), "index loss": lib.max_dd(x.bench), **{f"{q} {k}": (rb.cagr if q == "ret" else lib.max_dd)(rb.at(x, k)) for k in (1.0, 1.25, 1.5, 2.0) for q in ("ret", "loss")}, "index at the same average share, 1.5": rb.cagr(rb.at(own(x), 1.5 * x.expo.mean())),
                     "equal-loss scale": rb.scale_for_loss(x, lib.max_dd(x.bench))})
    t3 = pd.DataFrame(rows)
    t3.to_csv(rb.HERE / "s4_spans.csv", index=False, float_format="%.4f")
    print(t3.round(3).to_string(index=False))
    tr += [{"idea": "rb_spans", "variant": f"mix {k} times", "book": "US market", "period": x.span, "figure": f"cagr {x[f'ret {k}']:.3f}, mdd {x[f'loss {k}']:.2f}, index {x['index']:.3f}"} for _, x in t3.iterrows() for k in (1.25, 1.5, 2.0)]
    for lab, x, k in (("mix 1.25 1963-2021", d.loc["1963":], 1.25), ("mix 1.5 1963-2021", d.loc["1963":], 1.5), ("mix 1.5 1928-2021", d, 1.5), ("mix 1.25 1928-2021", d, 1.25), ("winners 1.3 since 2000", B["winners_turn"].loc["2000":], 1.3), ("winners 1.3 1963-2021", B["winners_turn"].loc["1963":], 1.3)):
        g = rb.growth_interval(rb.at(x, k), x.bench, 6)
        r = rb.at(x, k)
        print(lab, "minus index", np.round(g, 2), "return", round(rb.cagr(r), 3), "loss", round(lib.max_dd(r), 2), "index", round(rb.cagr(x.bench), 3), round(lib.max_dd(x.bench), 2))
        tr.append({"idea": "rb_fixed", "variant": lab, "book": "US market", "period": f"{x.index[0].year} to 2021", "figure": f"minus index {g[0]:+.2f} ({g[1]:+.2f} to {g[2]:+.2f})"})
    rb.log(tr)
