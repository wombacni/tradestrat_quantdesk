# ruff: noqa: E501, B905
"""Round 9 of cross_asset: the map. ``count`` says which rules can be judged where (no merit printed); ``run`` is the one look.

    python r09_map.py count
    python r09_map.py dry <folder>      the whole program on noise in place of every merit; reads which cells exist, nothing else
    python r09_map.py run <folder for the tables of merit>
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import r09_build as B  # noqa: E402
import r09_measure as M  # noqa: E402

NOTES = B.ROOT / "docs/research/center/departments/cross_asset/notes"


def frame(t: pd.DataFrame, years: list[int]) -> np.ndarray:
    return t.reindex(range(years[0], years[1] + 1)).to_numpy(float)


def link_table(tabs: list[np.ndarray], family: np.ndarray, how: str = "ranks") -> np.ndarray:
    """Years x years for a ground: the mean over its places."""
    if how == "ranks":
        k = [M.links(M.ranks(t, family), family) for t in tabs]
    elif how == "inside":
        k = [M.links(M.ranks(M.without_family(t, family), family), family) for t in tabs]
    else:
        k = [M.links(t, family, centre=False) for t in tabs]
    with np.errstate(all="ignore"):
        return np.nanmean(k, axis=0)


def error(u: np.ndarray, picks: np.ndarray) -> float:
    """Error from the years alone, the rules taken as given."""
    return float(M.boot(u, picks).std(ddof=1))


def parts(tabs: list[np.ndarray], family: np.ndarray, distances, how: str = "ranks") -> list[np.ndarray]:
    if how == "inside":
        tabs = [M.without_family(t, family) for t in tabs]
    return [M.pieces(M.ranks(t, family), family, distances) for t in tabs]


def one_ground(gross: list[np.ndarray], net: list[np.ndarray], family: np.ndarray, cfg: dict, picks: np.ndarray, rng) -> dict:
    """Every figure of one ground. "error": years and families drawn; "years_error": years alone. ``gross`` and ``net``: a table years x rules for each place."""
    e, near, far = cfg["error"], cfg["near"], cfg["far"]
    out: dict = {}
    k = link_table(gross, family)
    u = M.by_start(k, near)
    mixes = M.drawn_mixes(len(np.unique(family)), len(picks), rng)
    out["link"], out["link_years_error"] = M.mean_link(u), error(u, picks)
    out["link_error"] = M.spread_error(M.drawn_links(parts(gross, family, near), picks, mixes))
    out["chance_if_nothing_lasts"] = M.chance_flipped(k, near, e["shuffles"], rng)
    out["by_distance"] = [M.mean_link(M.by_start(k, [d])) for d in near + far]
    v = M.by_start(k, far)
    out["far"], out["far_error"] = M.mean_link(v), error(v, picks)
    n2 = M.by_start(k, [1, 2])
    mixed = M.shuffled(k, [1, 2], e["shuffles"], rng)
    out["near"], out["near_error"] = M.mean_link(n2), error(n2, picks)
    out["years_mixed"], out["chance_if_only_a_level"] = float(mixed.mean()), float((1 + (mixed >= out["near"]).sum()) / (1 + len(mixed)))
    out["half_life"] = M.half_life(np.array(out["by_distance"][:10]), (near + far)[:10])
    for name, tabs, how in (("inside_family", gross, "inside"), ("link_net", net, "ranks")):
        w = M.by_start(link_table(tabs, family, how), near)
        out[name] = M.mean_link(w)
        out[name + "_error"] = M.spread_error(M.drawn_links(parts(tabs, family, near, how), picks, mixes))
    for name, tabs in (("size", gross), ("size_net", net)):
        w = M.by_start(link_table(tabs, family, "size"), near)
        c, s = M.mean_link(w), error(w, picks)
        out[name] = float(np.sign(c) * np.sqrt(abs(c)))
        out[name + "_t"] = c / s if s > 0 else float("nan")
    f = [M.follow(t, t, family, cfg["follow"]["years"], cfg["follow"]["least"]) for t in net]
    with np.errstate(all="ignore"):
        g = {n: np.nanmean([x[n] for x in f], axis=0) for n in ("best", "plus", "all")}
    g["best_less_all"], g["plus_less_all"] = g["best"] - g["all"], g["plus"] - g["all"]
    for n, x in g.items():
        w = x[:, None]
        out["next_" + n], out["next_" + n + "_error"] = M.mean_link(w), error(w, picks)
    return out


def the_map(grounds: dict[str, list[np.ndarray]], halves: dict[str, tuple[float, float]], picks: np.ndarray, rng) -> dict:
    """Do the grounds differ, and does the first half foretell the second? ``grounds``: the ``parts`` of each."""
    mixes = M.drawn_mixes(next(iter(grounds.values()))[0].shape[1], len(picks), rng)
    wide, p, _ = M.differ(list(grounds.values()), picks, mixes)
    a, b = np.array(list(halves.values())).T
    return {"spread": wide, "chance_of_spread": p, "halves_rank_link": M.rank_link(a, b), "halves": halves}


def half_links(gross: list[np.ndarray], family: np.ndarray, cfg: dict) -> tuple[float, float]:
    y0 = cfg["years"][0]
    return tuple(M.mean_link(M.by_start(link_table([t[a - y0: b - y0 + 1] for t in gross], family), cfg["near"]))
                 for a, b in cfg["halves"])


def coins(cfg: dict, rng) -> dict:
    """The saved cells of crypto_map by year, 2021 to 2024: effect over its error, before costs."""
    d = pd.read_csv(B.ROOT / cfg["coins"]["file"])
    a, b = cfg["coins"]["years"]
    cols = [f"year_{y}" for y in range(a, b + 1)]
    d = d[(d[cols].notna().sum(axis=1) == len(cols)) & (d.error > 0)]
    x, fam = (d[cols].to_numpy(float) / d.error.to_numpy()[:, None]).T, d.family.to_numpy(str)
    k = M.links(M.ranks(x, fam), fam)
    i = M.links(M.ranks(M.without_family(x, fam), fam), fam)
    return {"cells": len(d), "families": len(set(fam)), "by_distance": [M.mean_link(M.by_start(k, [j])) for j in (1, 2, 3)],
            "inside_family": [M.mean_link(M.by_start(i, [j])) for j in (1, 2, 3)],
            "chance_if_nothing_lasts": M.chance_flipped(k, [1, 2, 3], cfg["error"]["shuffles"], rng)}


def count(cfg: dict) -> None:
    a, b = cfg["years"]
    for name in cfg["grounds"]:
        for place, t in B.tables(name, cfg).items():
            n = t["gross"].notna()
            y = n.sum(axis=1).reindex(range(a, b + 1)).fillna(0).astype(int)
            full = n.sum(axis=1)
            print(f"{name:24s} {place:14s} first year {full[full >= 6].index.min()}; rules judged 1991 {y[1991]}, 1995 {y[1995]}, 2000 {y[2000]}, 2006 {y[2006]}, 2021 {y[2021]}"
                  f"; never: {', '.join(n.columns[~n.any()]) or 'none'}", flush=True)
    for place in ("usa", "jpn", "gbr", "tha"):
        r, m = B.share_rules(cfg, place, "all_countries_all_themes_monthly_vw_cap", cfg["themes"])
        n = B.merit_years(B.merit_months(r, m, cfg), cfg).notna().sum(axis=1)
        print("themes", place, n[n >= 6].index.min(), int(n.loc[1995]), int(n.loc[2021]))


def noise(t: pd.DataFrame, rng) -> pd.DataFrame:
    return t.notna().astype(float).where(t.notna()) * rng.normal(size=t.shape)


def run(cfg: dict, folder: Path, dry: bool = False) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    e, years, long_ = cfg["error"], cfg["years"], cfg["long_years"]
    rng = np.random.default_rng(e["seed"])
    family = np.array([v[0] for v in cfg["rules"].values()])
    picks = M.drawn_years(years[1] - years[0] + 1, e["block"], e["draws"], rng)
    far_picks = M.drawn_years(long_[1] - long_[0] + 1, e["block"], e["draws"], rng)
    out: dict = {"grounds": {}, "themes": {}, "long_files": {}}
    us, halves = {}, {}
    for name, g in cfg["grounds"].items():
        t = B.tables(name, cfg)
        if dry:
            t = {p: {k: noise(v, rng) for k, v in x.items()} for p, x in t.items()}
        for place, x in t.items():
            for kind, tab in x.items():
                tab.to_csv(folder / f"{name}__{place}__{kind}.csv", float_format="%.6f")
        gross, net = ([frame(x[kind], years) for x in t.values()] for kind in ("gross", "net"))
        out["grounds"][name] = one_ground(gross, net, family, cfg, picks, rng)
        if not g.get("beside"):
            us[name] = parts(gross, family, cfg["near"])
            halves[name] = half_links(gross, family, cfg)
        if name in ("shares_us", "industries_us"):
            gross, net = ([frame(x[kind], long_) for x in t.values()] for kind in ("gross", "net"))
            out["long_files"][name] = one_ground(gross, net, family, cfg, far_picks, rng)
        if g["kind"] == "jkp":
            tabs = []
            for place in g["places"]:
                r, m = B.share_rules(cfg, place, "all_countries_all_themes_monthly_vw_cap", cfg["themes"])
                tab = B.merit_years(B.merit_months(r, m, cfg), cfg)
                if dry:
                    tab = noise(tab, rng)
                tab.to_csv(folder / f"{name}__{place}__themes.csv", float_format="%.6f")
                tabs.append(frame(tab, years))
            out["themes"][name] = one_ground(tabs, tabs, np.arange(len(cfg["themes"])), cfg, picks, rng)
        print("done", name, flush=True)
    out["map"] = the_map(us, halves, picks, rng)
    if not dry:
        out["coins"] = coins(cfg, rng)
    text = json.dumps(out, indent=1, default=float)
    (folder / "result.json").write_text(text)
    if not dry:
        (NOTES / "cross_asset-r09_result.json").write_text(text + "\n")


if __name__ == "__main__":
    if sys.argv[1] == "count":
        count(B.config())
    elif sys.argv[1] in ("run", "dry"):
        run(B.config(), Path(sys.argv[2]), sys.argv[1] == "dry")
