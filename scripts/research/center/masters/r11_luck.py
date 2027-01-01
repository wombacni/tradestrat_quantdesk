# ruff: noqa: E501
"""masters-r11: what luck alone gives, and (only after the head's word) whether the real leads are wider than that.

    QUANTDESK_STORE=... python scripts/research/center/masters/r11_luck.py luck
    QUANTDESK_STORE=... python scripts/research/center/masters/r11_luck.py real APPROVED

Made-up funds: every real lead loses its own mean, then whole blocks of four weeks are turned over by a coin, the same coin for all funds.
So dates, scatter, lives and the links between funds stay, and nobody has a lead. `luck` prints nothing that depends on a real mean.
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd
from r11_leads import LAST, OUT, START, kind_series

MIN_YEARS, DRAWS, SEED, LINE, ALARM = 5.0, 4000, 11, 2.5, 1.5
PLAIN = ["P bonds plain", "P country or region plain", "P sector plain", "P size or whole market plain"]
NOT_JUDGED = ["volatility sold"]                             # too skewed, error of 12 points
PER = 365.25 / 28                                            # blocks of four weeks a year


def blocks(d: pd.DataFrame) -> np.ndarray:
    """Sums of four weeks, rows are blocks; a block counts for a series when it has at least three weeks."""
    v = d.to_numpy()
    cut = len(v) % 4
    v = v[cut:].reshape(-1, 4, v.shape[1])
    n = np.isfinite(v).sum(1)
    return np.where(n >= 3, np.nansum(v, 1), np.nan)


def stat(mean: np.ndarray, err: np.ndarray) -> np.ndarray:
    return mean / err


def halves(b: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    ok = np.isfinite(b)
    c = ok.cumsum(0)
    first = ok & (c <= c[-1] / 2)
    return first, ok & ~first


def kinds() -> tuple[dict[str, np.ndarray], list[str], dict[str, pd.DataFrame]]:
    k = pd.read_parquet(OUT / "kinds.parquet").set_index("ticker").kind
    ser = {t: kind_series(pd.read_parquet(OUT / f"leads_{t}.parquet").loc[START:LAST], k)[0] for t in ("narrow", "wide")}
    yrs = ser["wide"].notna().sum() / 52.18
    names = [c for c in ser["wide"].columns if yrs[c] >= MIN_YEARS and not c.startswith(("U ", "P ")) and c not in NOT_JUDGED]
    return {t: blocks(s[names]) for t, s in ser.items()}, names, ser


def verdict(B, P, G) -> tuple[pd.DataFrame, bool]:
    """The pass rule of the page, points 6 and 7. B kinds, P plain kinds, G the same kinds on funds above a million dollars a day; blocks by menu."""
    t, alarm = {}, False
    for m, b in B.items():
        f, s = halves(b)
        ok = np.isfinite(b)
        pl = np.nanmean(P[m], 1)                             # average of the four plain kinds, block by block
        alarm |= np.nanmean(pl) * PER * 100 > ALARM
        err = np.nanstd(b, 0, ddof=1) / np.sqrt(ok.sum(0)) * PER * 100
        for q, mask in (("all", ok), ("h1", f), ("h2", s)):
            lead = np.where(mask, np.nan_to_num(b), 0).sum(0) / mask.sum(0) * PER * 100
            base = np.array([np.nanmean(np.where(mask[:, j], pl, np.nan)) for j in range(b.shape[1])]) * PER * 100
            t[f"{q}_{m}"] = lead - np.maximum(base, 0)       # what flatters plain funds is taken off; a loss of theirs is no gift
            if q == "all":
                t[f"t_{m}"] = t[f"all_{m}"] / err
                n = ok.sum(0)
                t[f"noblock_{m}"] = (lead * n - np.nanmax(b, 0) * PER * 100) / (n - 1) - np.maximum(base, 0)
                t[f"big_{m}"] = np.nanmean(G[m], 0) * PER * 100 - np.maximum(base, 0)
    w = pd.DataFrame({q: np.minimum(t[f"{q}_narrow"], t[f"{q}_wide"]) for q in ("t", "all", "h1", "h2", "noblock", "big")})
    w["passes"] = (w.t >= LINE) & (w["all"] >= 2) & (w.h1 >= 1) & (w.h2 >= 1) & (w.noblock >= 1) & (w.big >= 1) & (not alarm)
    return w, alarm


def side(names: list[str]):
    """Blocks of the plain kinds and of the judged kinds on traded funds only."""
    k = pd.read_parquet(OUT / "kinds.parquet").set_index("ticker").kind
    big = pd.read_parquet(OUT / "big.parquet")
    P, G = {}, {}
    for m in ("narrow", "wide"):
        L = pd.read_parquet(OUT / f"leads_{m}.parquet").loc[START:LAST]
        s = kind_series(L, k)[0]
        P[m] = blocks(s[PLAIN])
        g = kind_series(L.where(big.reindex(index=L.index, columns=L.columns)), k, 1)[0].reindex(columns=names)
        G[m] = blocks(g.where(s[names].notna()))
    return P, G


def measures(B: dict[str, np.ndarray], flips: np.ndarray | None) -> dict[str, np.ndarray]:
    """For each draw (or the real data when flips is None): worse-of-two t by kind, lead of whole and halves in points a year."""
    res = {}
    for t, b in B.items():
        ok = np.isfinite(b)
        z = np.where(ok, b, 0.0)
        f, s = halves(b)
        m = z if flips is None else None
        cen = np.where(ok, b - np.nanmean(b, 0), 0.0)
        err = np.sqrt((cen ** 2).sum(0) / (ok.sum(0) - 1)) / np.sqrt(ok.sum(0))
        F = np.ones((1, len(b))) if flips is None else flips
        src = m if flips is None else cen
        mean = lambda mask, src=src, F=F: F @ np.where(mask, src, 0.0) / mask.sum(0)   # noqa: E731
        res[t] = {"t": mean(ok) / err, "all": mean(ok) * PER * 100, "h1": mean(f) * PER * 100, "h2": mean(s) * PER * 100, "err": err * PER * 100}
    w = {q: np.minimum(res["narrow"][q], res["wide"][q]) for q in ("t", "all", "h1", "h2")}
    w["err"] = np.maximum(res["narrow"]["err"], res["wide"]["err"])
    w["tw"] = res["wide"]["t"]
    w["h1w"], w["h2w"] = res["wide"]["h1"], res["wide"]["h2"]
    return w


def link(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Rank correlation of first and second half over the kinds, a draw a row."""
    ra, rb = a.argsort(1).argsort(1).astype(float), b.argsort(1).argsort(1).astype(float)
    ra -= ra.mean(1, keepdims=True)
    rb -= rb.mean(1, keepdims=True)
    return (ra * rb).sum(1) / np.sqrt((ra ** 2).sum(1) * (rb ** 2).sum(1))


def passes(w: dict[str, np.ndarray], line: float) -> np.ndarray:
    return (w["t"] >= line) & (w["all"] >= 2) & (w["h1"] >= 1) & (w["h2"] >= 1)


def lines(B, rng):
    n = len(next(iter(B.values())))
    fl = rng.choice([-1.0, 1.0], (DRAWS, n))
    w = measures(B, fl)
    return fl, w, {"best": np.quantile(w["t"].max(1), .9), "spread": np.quantile(w["tw"].std(1, ddof=1), .9), "link": np.quantile(link(w["h1w"], w["h2w"]), .9)}


if __name__ == "__main__":
    rng = np.random.default_rng(SEED)
    B, names, ser = kinds()
    fl, w, ln = lines(B, rng)
    if sys.argv[1] == "luck":
        print("kinds judged together", len(names), "| blocks of four weeks", len(fl[0]))
        print("luck: best of all kinds, worse of two yardsticks, t: middle", round(float(np.median(w["t"].max(1))), 2), "| one draw in ten above", round(ln["best"], 2))
        print("luck: spread of t over kinds: middle", round(float(np.median(w["tw"].std(1, ddof=1))), 2), "| one in ten above", round(ln["spread"], 2))
        print("luck: rank link first to second half: one in ten above", round(ln["link"], 2))
        print("luck: best lead in points a year, middle", round(float(np.median(w["all"].max(1))), 1), "| draws in which a kind passes all conditions, of 100", round(100 * float(passes(w, LINE).any(1).mean()), 1), "| without the t line", round(100 * float(passes(w, -9).any(1).mean()), 1))
        err = w["err"]
        mar = pd.read_parquet(OUT / "market.parquet").iloc[:, 0]
        k = pd.DataFrame({"err": err}, index=names)
        k["visible"] = (LINE + 0.84) * err
        for true in (2, 3, 4):
            sh = {q: w[q] + true for q in ("all", "h1", "h2")}
            sh["t"] = w["t"] + true / err
            k[f"pass_at_{true}"] = (100 * passes(sh, LINE).mean(0)).round(0)
        for t in ("narrow", "wide"):
            s = ser[t][names]
            k[f"left_{t}"] = [round(float(np.cov(s[c].dropna(), mar.reindex(s[c].dropna().index))[0, 1] / mar.reindex(s[c].dropna().index).var()), 2) for c in names]
        # five later years as judge, one kind, one side, 5 in 100
        from scipy.stats import norm
        life = np.isfinite(B["wide"]).sum(0) / PER
        e5 = err * np.sqrt(life / 5)
        k["err_5y"] = e5
        k["judge_sees_2"] = (100 * norm.sf(1.645 - 2 / e5)).round(0)
        k["judge_sees_4"] = (100 * norm.sf(1.645 - 4 / e5)).round(0)
        print(k.round(2).to_string())
        print("middle of kinds: err", round(float(k.err.median()), 2), "visible", round(float(k.visible.median()), 1), {c: float(k[c].median()) for c in k if c.startswith(("pass", "judge"))})
        for mu, sd in ((-0.75, 0.5), (-0.75, 1.0), (-0.75, 1.5), (-0.75, 2.0), (0, 1.5)):
            tr = rng.normal(mu, sd, w["t"].shape)
            sh = {q: w[q] + tr for q in ("all", "h1", "h2")}
            sh["t"] = w["t"] + tr / err
            p = passes(sh, LINE)
            tw = w["tw"] + tr / err
            lk = link(w["h1w"] + tr, w["h2w"] + tr)
            print(f"if true leads were dealt with mean {mu}, scatter {sd}: a kind passes in", round(100 * float(p.any(1).mean())), "of 100; truth of those passing, middle", round(float(np.median(tr[p])), 1) if p.any() else None,
                  "| spread seen in", round(100 * float((tw.std(1, ddof=1) > ln["spread"]).mean())), "| link seen in", round(100 * float((lk > ln["link"]).mean())))
    elif sys.argv[1] == "planted":                            # the verdict on made-up kinds: means out, coin turned, a lead planted in every third kind
        P, G = side(names)
        zero = lambda X: {m: b - np.nanmean(b, 0) for m, b in X.items()}   # noqa: E731
        B0, P0, G0 = zero(B), zero(P), zero(G)
        for lead, flat in ((0, 0), (0, 0.5), (0, 1.0), (0, 2.0), (3, 0), (4, 0), (4, 1.0)):
            hit, false, al = [], [], []
            for c in fl[:300]:
                add = np.array([lead if j % 3 == 0 else 0 for j in range(len(names))]) / PER / 100
                f = flat / PER / 100
                w, alarm = verdict({m: b * c[:, None] + add + f for m, b in B0.items()}, {m: b * c[:, None] + f for m, b in P0.items()}, {m: b * c[:, None] + add + f for m, b in G0.items()})
                hit.append(w.passes[::3].mean())
                false.append(w.passes.drop(w.index[::3]).any() if lead else w.passes.any())
                al.append(alarm)
            print(f"planted {lead}, everybody flattered by {flat}: planted kinds passing", round(100 * np.mean(hit)), "of 100 | some kind without a lead passes in", round(100 * np.mean(false), 1), "of 100 draws | alarm", round(100 * np.mean(al)))
    elif sys.argv[1:] == ["real", "APPROVED"]:               # once, after the head's word
        P, G = side(names)
        w, alarm = verdict(B, P, G)
        w.index = names
        m = measures(B, None)
        tab = pd.DataFrame({f"{t}_{q}": measures({"narrow": B[t], "wide": B[t]}, None)[q][0] for t in B for q in ("all", "h1", "h2", "t")}, index=names)
        print(w.sort_values("t", ascending=False).round(2).to_string())
        print(tab.round(2).to_string())
        print("plain kinds, points a year", {t: dict(zip([p[2:] for p in PLAIN], (np.nanmean(b, 0) * PER * 100).round(2).tolist(), strict=True)) for t, b in P.items()}, "alarm", alarm)
        print("(a) best t", round(float(w.t.max()), 2), "line", LINE, "| (b) scatter", round(float(m["tw"].std(ddof=1)), 2), "line", round(ln["spread"], 2), "| (c) link", round(float(link(m["h1w"], m["h2w"])[0]), 2), "line", round(ln["link"], 2))
        print("passing:", list(w.index[w.passes]))
