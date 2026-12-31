# ruff: noqa: E501, B905
"""The skeptic on round 9 of cross_asset. Cuts of the saved tables of merit, all made after the figures: never a rule, never a direction.

    python skeptic_r09.py <folder of the tables> <list|signfree|collect|sight|since|coins>

Reads merit by year (gross, net, themes), nothing after 2021, no price and no return.
"""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import r09_build as B  # noqa: E402
import r09_map as R  # noqa: E402
import r09_measure as M  # noqa: E402

CFG = B.config()
RULES = list(CFG["rules"])
FAM = np.array([v[0] for v in CFG["rules"].values()])
NAMES = np.unique(FAM)
NEAR = CFG["near"]
E = CFG["error"]
# last year of the source's own sample, factor_details.xlsx, column "in-sample period"
SOURCE_END = dict(ret_3_1=1989, ret_6_1=1989, ret_12_1=1989, ret_12_7=2010, prc_highprc_252d=2001, ret_1_0=1982, ret_60_12=1982, seas_2_5na=2002, seas_6_10na=2002, beta_60m=1968,
                  betadown_252d=2001, rvol_21d=2000, ivol_capm_21d=2016, ivol_capm_252d=1997, rmax1_21d=2005, rmax5_21d=2012, rskew_21d=2012, iskew_capm_21d=2016, coskew_21d=1993,
                  rmax5_rvol_21d=2015, seas_1_1an=2002, seas_2_5an=2002, seas_6_10an=2002)
END = np.array([SOURCE_END[r] for r in RULES])


def load(folder: Path, name: str, kind: str, years=(1991, 2021)) -> list[np.ndarray]:
    places = CFG["grounds"][name].get("places", [name])
    return [R.frame(pd.read_csv(folder / f"{name}__{p}__{kind}.csv", index_col=0), list(years)) for p in places]


def link(tabs, fam=FAM, how="ranks", d=NEAR) -> float:
    return M.mean_link(M.by_start(R.link_table(tabs, fam, how), d))


def flip(tabs, fam=FAM, seed=1, n=1000, d=NEAR) -> tuple[float, float]:
    k = R.link_table(tabs, fam)
    rng = np.random.default_rng(seed)
    seen = M.mean_link(M.by_start(k, d))
    f = np.array([M.mean_link(M.by_start(k * np.outer(a, a), d)) for a in rng.choice([-1.0, 1.0], (n, len(k)))])
    return float((1 + (f >= seen).sum()) / (n + 1)), float(f.std())


def follow(tabs, fam=FAM, first=0, key="best") -> np.ndarray:
    f = [M.follow(t, t, fam, CFG["follow"]["years"], CFG["follow"]["least"])[key] for t in tabs]
    with np.errstate(all="ignore"):
        return np.nanmean(f, axis=0)[first:]


def ms(x: np.ndarray) -> str:
    x = x[np.isfinite(x)]
    picks = M.drawn_years(len(x), 5, 1000, np.random.default_rng(1))
    return f"{x.mean():+.2f} ({x[picks].mean(1).std():.2f})"


def the_list(folder: Path) -> None:
    grounds = [g for g in CFG["grounds"] if not CFG["grounds"][g].get("beside")]
    print("A. link inside and after the source's sample (cell counted by its own rule), 1991-2021")
    for g in grounds:
        t = load(folder, g, "gross")
        y = np.arange(1991, 2022)[:, None]
        inside, after = [np.where(y <= END, x, np.nan) for x in t], [np.where(y > END, x, np.nan) for x in t]
        old = END <= 2005
        late = [x[15:, old] for x in t]
        print(f"  {g:24s} all {link(t):+.3f}; inside {link(inside):+.3f}; after {link(after):+.3f}, chance {flip(after)[0]:.3f}; rules with source to 2005, years 2006+: {link(late, FAM[old]):+.3f}, chance {flip(late, FAM[old])[0]:.3f}")
    t = load(folder, "shares_us", "gross", (1931, 2021))
    y = np.arange(1931, 2022)[:, None]
    for n, m in (("inside", y <= END), ("after", y > END)):
        x = [np.where(m, t[0], np.nan)]
        w = M.weights(np.isfinite(x[0]), FAM)
        print(f"  US 1931-2021 {n}: link {link(x):+.3f}, chance {flip(x)[0]:.3f}, mean merit {np.nansum(w * np.nan_to_num(x[0])) / w.sum():+.2f}")
    print("B. signs by lot: whole families (all 32 ways), and single rules (400 ways); the published way beside")
    rng = np.random.default_rng(2)
    for g in grounds:
        t = load(folder, g, "gross")
        seen = link(t)
        a = [link([x * np.where(np.isin(np.searchsorted(NAMES, FAM), [i for i in range(6) if b >> i & 1]), -1, 1) for x in t]) for b in range(32)]
        c = [link([x * s for x in t]) for s in rng.choice([-1, 1], (400, len(RULES)))]
        print(f"  {g:24s} published {seen:+.3f}; families {np.mean(a):+.3f} ({min(a):+.3f} to {max(a):+.3f}), published beats {100 * np.mean(np.array(a) < seen - 1e-9):.0f} in 100; rules {np.mean(c):+.3f} (scatter {np.std(c):.3f}), beats {100 * np.mean(np.array(c) < seen):.0f}")
    print("C. one family left out; and family means alone; and best/worst rules by whole-period mean")
    for g in grounds:
        t = load(folder, g, "gross")
        o = " ".join(f"{f}:{link([x[:, f != FAM] for x in t], FAM[f != FAM]):+.3f}({flip([x[:, f != FAM] for x in t], FAM[f != FAM])[0]:.3f})" for f in NAMES)
        lv = pd.Series(np.nanmean([np.nanmean(x, 0) for x in t], 0), RULES)
        fm = lv.groupby(FAM).mean().round(2).to_dict()
        r = pd.Series({RULES[i]: link([np.delete(x, i, 1) for x in t], np.delete(FAM, i)) for i in range(len(RULES))})
        print(f"  {g:24s} {link(t):+.3f} | {o} | family level {fm} | lowest without one rule {r.idxmin()} {r.min():+.3f}")
    print("D. does the US order foretell other grounds (US year y, ground year y+d), and the same year")
    us = M.ranks(load(folder, "shares_us", "gross")[0], FAM)
    for g in grounds[1:]:
        o = []
        for x in load(folder, g, "gross"):
            k = M.links(np.vstack([us, M.ranks(x, FAM)]), FAM)[:31, 31:]
            o.append((M.mean_link(M.by_start(k, NEAR)), np.nanmean(np.diagonal(k))))
        print(f"  {g:24s} later {np.mean(o, 0)[0]:+.3f}, same year {np.mean(o, 0)[1]:+.3f}, own {link(load(folder, g, 'gross')):+.3f}")


def implied(gross, net, g):
    """Yearly swing of each rule by year, in points, from what the known bill took off its merit."""
    c = (B.share_trades().reindex(RULES).to_numpy() * CFG["grounds"][g]["cost"] / 1e4 + CFG["grounds"][g]["bill"] / 1200) * 12
    return c / (gross - net), c


def collect(folder: Path) -> None:
    for g in ("shares_us", "shares_europe", "shares_canada_australia", "industries_us", "shares_asia", "shares_japan"):
        gr, ne = load(folder, g, "gross"), load(folder, g, "net")
        k = CFG["grounds"][g]["kind"] == "jkp"
        b = follow(ne)
        print(f"== {g}: best third after cost {ms(b)}; without its three best years {np.sort(b[np.isfinite(b)])[:-3].mean():+.2f}; to 2005 {ms(b[:15])}, since 2006 {ms(b[15:])}, since 2012 {ms(b[21:])}")
        held, last, same = np.zeros(len(RULES)), {}, []
        for i, x in enumerate(ne):
            for y in range(3, len(x)):
                h = x[max(0, y - 5): y]
                past = np.where(np.isfinite(h).sum(0) >= 3, np.nanmean(h, 0), np.nan)
                ok = np.isfinite(past) & np.isfinite(x[y])
                if ok.sum() < 6:
                    continue
                pl = np.full(len(RULES), np.nan)
                pl[ok] = M.ranks(past[None, ok], FAM[ok])[0]
                s = pl > 2 / 3
                w = M.weights(ok[None], FAM)[0] * s
                held += w / w.sum()
                if i in last:
                    same.append((s & last[i]).sum() / s.sum())
                last[i] = s
        h = pd.Series(held / held.sum(), RULES)
        print("   weight held by family:", h.groupby(FAM).sum().round(2).to_dict(), "; top rules:", h.sort_values()[::-1][:6].round(2).to_dict(), f"; kept from year to year {np.mean(same):.2f}")
        print("   a family left out:", {f: ms(follow([x[:, FAM != f] for x in ne], FAM[FAM != f])) for f in map(str, NAMES)})
        two = [2 * n - q for n, q in zip(ne, gr)]
        print(f"   before cost {ms(follow(gr))}; cost twice {ms(follow(two))}")
        if k:
            v = [implied(a, n, g) for a, n in zip(gr, ne)]
            print("   implied yearly swing, points, middle rule:", round(100 * float(np.nanmedian([x[0] for x in v])), 1))
            for fee in (2, 5):
                print(f"   loan fee {fee} points more a year:", ms(follow([n - fee / 100 / x[0] for n, x in zip(ne, v)])))
            slow = B.share_trades().reindex(RULES).to_numpy()
            fast = np.array([r in ("ret_1_0", "rskew_21d", "iskew_capm_21d", "coskew_21d", "rmax5_rvol_21d", "rmax1_21d", "rmax5_21d", "rvol_21d", "ivol_capm_21d") for r in RULES])
            print("   without the nine rules read from the last month (one-day lag bites there):", ms(follow([x[:, ~fast] for x in ne], FAM[~fast])))
            cheap = slow <= np.sort(slow)[7]
            z = np.nanmean([[np.average(r[cheap & np.isfinite(r)], weights=M.weights((cheap & np.isfinite(r))[None], FAM)[0][cheap & np.isfinite(r)]) if (cheap & np.isfinite(r)).any() else np.nan for r in x] for x in ne], 0)[3:]
            print("   yardstick, the eight rules that trade least, no past asked:", ms(z), "; picked by the past less that:", ms(b[3:] - z))
        # best family fixed for ever, and error with families drawn
        rng = np.random.default_rng(3)
        out = []
        for m in M.drawn_mixes(6, 200, rng):
            idx = np.concatenate([np.flatnonzero(FAM == NAMES[i]) for i in range(6) for _ in range(m[i])])
            lab = np.concatenate([np.full((FAM == NAMES[i]).sum(), 10 * i + j) for i in range(6) for j in range(m[i])])
            s = follow([x[:, idx] for x in ne], lab)
            s = s[np.isfinite(s)]
            out.append(s[M.drawn_years(len(s), 5, 1, rng)[0]].mean())
        print(f"   error with families drawn too {np.std(out):.2f}; at or below zero in {100 * np.mean(np.array(out) <= 0):.0f} of 100")
    print("== the bar itself: every year's table keeps or changes its sign by lot, the same lot on all ten grounds, then the bill")
    al = {g: (load(folder, g, "gross"), load(folder, g, "net")) for g in CFG["grounds"]}
    rng = np.random.default_rng(4)
    picks = M.drawn_years(31, 5, 300, rng)
    for bill in (0, 1):
        n = []
        for _ in range(150):
            s, c = rng.choice([-1.0, 1.0], (31, 1)), 0
            for gr, ne in al.values():
                t = [a * s - bill * (a - q) for a, q in zip(gr, ne)]
                x, a = follow(t), follow(t, key="all")
                c += x[np.isfinite(x)].mean() > 2 * R.error(x[:, None], picks) and np.nanmean(x - a) > 2 * R.error((x - a)[:, None], picks)
            n.append(c)
        n = np.array(n)
        print(f"   bill {bill}: grounds called collectable, mean {n.mean():.2f}; one or more {100 * (n >= 1).mean():.0f}, two {100 * (n >= 2).mean():.0f}, three {100 * (n >= 3).mean():.0f}, four {100 * (n >= 4).mean():.0f} in 100")


def sight(folder: Path) -> None:
    import r09_worlds as W

    d = json.loads((R.NOTES / "cross_asset-r09_result.json").read_text())["grounds"]
    seen = [d[g]["link"] for g in CFG["grounds"] if not CFG["grounds"][g].get("beside")]
    size = [float(np.interp(max(x, 0), [0, 0.05, 0.12, 0.24], [0, 0.25, 0.4, 0.6])) for x in seen]
    print("sizes that give the links seen:", np.round(size, 2))
    print(W.whole("grounds truly as seen, level", size, "level", 100, 5))
    g = np.random.default_rng(6)
    a = np.array(seen)
    r = []
    for s in (0.035, 0.05, 0.065):
        x = np.array([M.rank_link(a + s * g.normal(size=9), a + s * g.normal(size=9)) for _ in range(4000)])
        r.append(f"error of a half {s}: rank link {x.mean():.2f}, 0.5 or more {100 * (x >= 0.5).mean():.0f} in 100")
    print("halves if the links seen were the truth:", "; ".join(r))
    names = [x for x in CFG["grounds"] if not CFG["grounds"][x].get("beside")]
    rng = np.random.default_rng(7)
    picks, mixes = M.drawn_years(31, 5, 1000, rng), M.drawn_mixes(6, 1000, rng)
    p = {n: M.drawn_links(R.parts(load(folder, n, "gross"), FAM, NEAR), picks, mixes) for n in names}
    for n in names:
        q = np.nanpercentile(p[n], [2.5, 97.5])
        print(f"  {n:24s} {d[n]['link']:+.3f}, 95 of 100 draws {q[0]:+.3f} to {q[1]:+.3f}; less Japan {d[n]['link'] - d['shares_japan']['link']:+.3f} (error {M.spread_error(p[n] - p['shares_japan']):.3f})")
    print("noise of the real tables against the made-up worlds (noise 1, 60 in 100 shared by a family)")
    for n in names:
        x = load(folder, n, "gross")[0]
        z = x - np.nanmean(x, 0)
        c = np.ma.corrcoef(np.ma.masked_invalid(z), rowvar=False).filled(np.nan)
        same = (FAM[:, None] == FAM[None, :]) & ~np.eye(len(FAM), dtype=bool)
        print(f"  {n:24s} swing of a year's merit {np.nanstd(z):.2f}; link of two rules' years within a family {np.nanmean(c[same]):.2f}, across families {np.nanmean(c[FAM[:, None] != FAM[None, :]]):+.2f}, largest shared part {np.linalg.eigvalsh(np.nan_to_num(c))[-1] / len(FAM):.2f}")


def unsigned(tabs) -> np.ndarray:
    """Years x years: mean product of two years' merits over their sizes, no mean taken off. The sign of a rule does not matter."""
    k = []
    for x in tabs:
        ab = M.links(x, FAM, centre=False)
        w = M.weights(np.isfinite(x), FAM)
        n = np.sqrt((w * np.nan_to_num(x) ** 2).sum(1) / w.sum(1))
        k.append(ab / np.outer(n, n))
    with np.errstate(all="ignore"):
        return np.nanmean(k, axis=0)


def sign_free(folder: Path) -> None:
    """The same question with a measure that does not hang on the signs. Counts the height of the winners' list as lasting merit."""
    names = [x for x in CFG["grounds"] if not CFG["grounds"][x].get("beside")]
    y = np.arange(1991, 2022)[:, None]
    a, b, s = [], [], []
    for n in names:
        t = load(folder, n, "gross")
        v = [M.mean_link(M.by_start(unsigned(q), NEAR)) for q in (t, [x[:15] for x in t], [x[15:] for x in t], [np.where(y > END, x, np.nan) for x in t])]
        lv = []
        for m in (y <= END, y > END):
            q = [np.where(m, x, np.nan) for x in t]
            lv.append(np.mean([np.nanmean(np.array([np.nanmean(x[:, FAM == f]) if np.isfinite(x[:, FAM == f]).any() else np.nan for f in NAMES])) for x in q]))
        s.append(v[0])
        a.append(v[1])
        b.append(v[2])
        print(f"  {n:24s} sign-free link {v[0]:+.3f}; to 2005 {v[1]:+.3f}, from 2006 {v[2]:+.3f}; after the source only {v[3]:+.3f}; mean merit inside {lv[0]:+.2f}, after {lv[1]:+.2f}")
    d = json.loads((R.NOTES / "cross_asset-r09_result.json").read_text())["grounds"]
    print(f"  order of the halves {M.rank_link(np.array(a), np.array(b)):+.2f}; order against the page's link {M.rank_link(np.array(s), np.array([d[n]['link'] for n in names])):+.2f}")


def since(folder: Path) -> None:
    t = load(folder, "shares_us", "gross", (2006, 2021))
    print(f"US 2006-2021: link {link(t):+.3f}, chance and scatter if nothing lasts", flip(t, n=4000))
    for a, b in ((1991, 2005), (1996, 2011), (2001, 2016), (1976, 1990), (1961, 1975), (1946, 1960), (1931, 1945)):
        x = load(folder, "shares_us", "gross", (a, b))
        print(f"  {a}-{b}: {link(x):+.3f}, chance {flip(x)[0]:.3f}")
    print("  a family left out:", {f: (round(link([x[:, FAM != f] for x in t], FAM[FAM != f]), 3), round(flip([x[:, FAM != f] for x in t], FAM[FAM != f])[0], 3)) for f in map(str, NAMES)})
    o = {}
    for y in range(16):
        x = [np.where((np.arange(16) == y)[:, None], np.nan, t[0])]
        o[2006 + y] = (round(link(x), 3), round(flip(x)[0], 3))
    print("  a year left out:", o)
    ne = load(folder, "shares_us", "net", (2001, 2021))
    b = follow(ne)[5:]
    print("  best third by year:", dict(zip(range(2006, 2022), b.round(2))), ms(b), f"; without its best two {np.sort(b)[:-2].mean():+.2f}; plain error {b.std(ddof=1) / 4:.2f}")
    lv = pd.Series(np.nanmean(t[0], 0), RULES)
    print("  level before cost by family:", lv.groupby(FAM).mean().round(2).to_dict())
    lv = pd.Series(np.nanmean(ne[0][5:], 0), RULES)
    print("  level after cost by rule:", lv.sort_values().round(2).to_dict())


def the_coins() -> None:
    d = pd.read_csv(B.ROOT / CFG["coins"]["file"])
    cols = [f"year_{y}" for y in range(2021, 2025)]
    d = d[(d[cols].notna().sum(axis=1) == 4) & (d.error > 0)]
    x, fam = (d[cols].to_numpy(float) / d.error.to_numpy()[:, None]).T, d.family.to_numpy(str)
    k = M.links(M.ranks(x, fam), fam)
    seen = M.mean_link(M.by_start(k, [1, 2, 3]))
    import itertools
    f = np.array([M.mean_link(M.by_start(k * np.outer(a, a), [1, 2, 3])) for a in itertools.product([-1.0, 1.0], repeat=4)])
    print(f"coins: link {seen:.3f}; all 16 ways of the signs, share as high {np.mean(f >= seen - 1e-12):.3f}")
    print("swing of the four years by cell (units: error of the whole sample), and share of the largest family", np.round(np.nanstd(x), 2), d.family.value_counts().head(8).to_dict())
    s = np.sign(x)
    print("cells with one sign in all four years", round(float((np.abs(s.sum(0)) == 4).mean()), 2))
    top = pd.Series(x.mean(0), fam).groupby(level=0).agg(["mean", "size"]).sort_values("mean")
    print(top.round(2).to_string())


if __name__ == "__main__":
    folder, what = Path(sys.argv[1]), sys.argv[2]
    {"list": the_list, "collect": collect, "sight": sight, "since": since, "signfree": sign_free}.get(what, lambda _: the_coins())(folder)
