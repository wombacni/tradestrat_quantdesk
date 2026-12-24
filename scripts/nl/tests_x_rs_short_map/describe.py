"""Part 2 of the fourth map (plan, sections 4, 5 and 7): what follows a lead, exits, entry forms,
where the gain comes from, mirrors, index lists, best and worst stocks. No verdicts.

Means are the plan's: over months of the monthly mean of the events. An interval is the mean plus
and minus 1.96 times the error from a bootstrap over blocks of three months.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from tests_x_rs_smid_map.settings import CONFIG as PARENT

from . import evaluate as ev
from . import measures as ms
from .settings import CONFIG

SPEC, LINES, STATS = CONFIG["describe"], CONFIG["lines"], CONFIG["stats"]


def interval(series: np.ndarray, draws: int) -> dict:
    """Mean of a monthly series with its month-block interval (NaN bounds if too short)."""
    x = np.asarray(series, dtype=float)
    if not len(x):
        return {"mean": np.nan, "low": np.nan, "high": np.nan, "months": 0}
    rng = np.random.default_rng(CONFIG["seed"])
    boot = ev.block_bootstrap(x, draws, STATS["block_months"], rng)
    wide = 1.96 * boot.std()
    return {"mean": float(x.mean()), "low": float(x.mean() - wide), "high": float(x.mean() + wide),
            "months": len(x)}


def masked(p: ev.Prepared, r: np.ndarray, pick: np.ndarray, draws: int) -> dict:
    """:func:`interval` of the reading ``r`` over the events ``pick``."""
    cell = ev.Cell("", "", 0, 0, "", "events", pick, None, pick, 0)
    total, count = ev.day_values(cell, r, p.days)
    got = interval(ev.monthly(total, count, p.month[p.days])[1], draws)
    return got | {"events": int(count.sum())}


# ------------------------------------------------------------------------------------ after X
def age_of(leader: np.ndarray) -> np.ndarray:
    """Sessions in a row to t among the leaders, t included (0: no leader)."""
    out = np.zeros(leader.shape, dtype=int)
    for t in range(len(leader)):
        out[t] = np.where(leader[t], (out[t - 1] if t else 0) + 1, 0)
    return out


def after_x(p: ev.Prepared, level: np.ndarray, draws: int) -> pd.DataFrame:
    panel, rows = p.panel, []
    edges = [0, *SPEC["ages"], np.inf]
    names = PARENT["sectors"]
    codes = np.unique(panel.sector[panel.eligible])
    for h in SPEC["further"]:
        e1 = ev.against(ev.forward(panel, level, h), panel.eligible, panel.third)
        for w in LINES["windows"]:
            leader = p.lines[w].leader
            age = age_of(leader)
            groups = [("all", "all", leader)]
            groups += [(f"{lo + 1}-{hi}" if np.isfinite(hi) else f"{lo + 1}+", "all",
                        (age > lo) & (age <= hi)) for lo, hi in zip(edges, edges[1:], strict=False)]
            groups += [("all", names[s] if s < len(names) else str(s), leader & (panel.sector == s))
                       for s in codes]
            for band, sector, pick in groups:
                v = e1[p.days][pick[p.days]]
                v = v[np.isfinite(v)]
                q = np.quantile(v, [0.25, 0.5, 0.75]) if len(v) else [np.nan] * 3
                rows.append({"window": w, "age": band, "sector": sector, "sessions": h,
                             **masked(p, e1, pick, draws), "quartile_1": q[0], "median": q[1],
                             "quartile_3": q[2],
                             "share_above_zero": float((v > 0).mean()) if len(v) else np.nan})
    return pd.DataFrame(rows)


# -------------------------------------------------------------------------------------- exits
def first_true(cond: np.ndarray, longest: int) -> np.ndarray:
    """Sessions held when ``cond[k]`` is read at the close k sessions after the fill and the sale
    is at the next close; ``longest`` if it never holds."""
    hit = cond.any(axis=0)
    return np.where(hit, np.minimum(cond.argmax(axis=0) + 1, longest), longest)


def exits(p: ev.Prepared, level: np.ndarray, draws: int) -> pd.DataFrame:
    """Every form on the same events: those with ``longest`` sessions of data after the fill."""
    s, panel = SPEC["exits"], p.panel
    longest, n = s["longest"], len(level)
    leader = p.lines[s["window"]].leader
    line = p.lines[s["line"]].xs
    falls = line < ms.roll_mean(line, s["line_mean"])
    usual = pd.DataFrame(np.abs(p.base.rel)).rolling(
        s["usual"], min_periods=CONFIG["volatility"]["least"]).median().to_numpy()
    step = np.nan_to_num(p.base.rel)
    filled = np.isfinite(ev.forward(panel, level, longest))
    got: dict = {}
    month = []
    for t in p.days:
        if t + 1 + longest >= n:
            break
        pool = panel.eligible[t] & filled[t]
        cols = np.flatnonzero(leader[t] & pool & (panel.third[t] >= 0))
        if not len(cols):
            continue
        a = t + 1
        path = level[a: a + longest + 1] / level[a] - 1
        mean = np.full((longest + 1, len(cols)), np.nan)
        for g in range(3):
            own, group = panel.third[t, cols] == g, pool & (panel.third[t] == g)
            if group.sum() > 1:
                total = path[:, group].sum(axis=1)[:, None]
                mean[:, own] = (total - path[:, cols[own]]) / (group.sum() - 1)
        over = path[:, cols] - mean
        since = np.vstack([np.zeros((1, len(cols))),
                           np.cumsum(step[a + 1: a + longest, cols], axis=0)])
        back = np.maximum.accumulate(since, axis=0) - since
        held = {f"hold {h}": np.full(len(cols), h) for h in s["fixed"]}
        held["line below its mean"] = first_true(falls[a: a + longest, cols], longest)
        for k in s["give_back"]:
            held[f"gives back {k}x"] = first_true(back > k * usual[t, cols], longest)
        for name, h in held.items():
            if not name.startswith("hold"):                # nothing is held after the last payment
                h = np.minimum(h, np.maximum(panel.end_row[cols] + 1 - a, 1))
            got.setdefault(name, []).append((over[h, np.arange(len(cols))], h))
        month.append(np.full(len(cols), p.month[t]))
    if not month:
        return pd.DataFrame(columns=["exit"])
    month = np.concatenate(month)
    flat = {k: (np.concatenate([x for x, _ in v]), np.concatenate([h for _, h in v]))
            for k, v in got.items()}
    base = flat[f"hold {max(s['fixed'])}"][0]

    def monthly(x):
        ok = np.isfinite(x)
        return interval(ev.monthly(np.where(ok, x, 0.0), ok.astype(float), month)[1], draws)

    rows = []
    for name, (x, h) in flat.items():
        gap = monthly(x - base)
        rows.append({"exit": name, **monthly(x), "events": int(np.isfinite(x).sum()),
                     "sessions_held": float(h.mean()), "sessions_median": float(np.median(h)),
                     "mean_per_session": float(np.nansum(x) / h.sum()),
                     "share_above_zero": float((x > 0).mean()), "never_came": float(
                         (h == longest).mean()) if not name.startswith("hold") else 0.0,
                     "minus_hold_21": gap["mean"], "minus_hold_21_low": gap["low"],
                     "minus_hold_21_high": gap["high"]})
    return pd.DataFrame(rows)


# -------------------------------------------------------------------------------- entry forms
def readings_of(panel, f: np.ndarray, fifth: np.ndarray, use: np.ndarray, name: str) -> np.ndarray:
    return ev.against(f, use, panel.third if name == "e1" else fifth)


def entry_forms(p: ev.Prepared, level: np.ndarray, draws: int) -> pd.DataFrame:
    """Families A1 and A2 under E1 to E3 against the headline entry, on the stocks that have both
    prices. ``difference_after_costs`` also takes off what the entry costs more than the close.
    The row "A2 average" is the one test of the 15:30 form: the mean over all A2 cells."""
    columns = ["form", "cell", "family", "window", "horizon", "reading", "mean", "headline",
               "difference", "low", "high", "months", "events", "difference_after_costs"]
    panel = p.panel
    if panel.hp is None:
        return pd.DataFrame(columns=columns)
    c = CONFIG["costs"]
    early = ms.at_1530(panel)
    with np.errstate(invalid="ignore", divide="ignore"):
        scale = panel.close / panel.raw     # the traded close: the auction step is an outcome
        prices = {"E2": panel.hp[:, :, 0] * scale, "E3": panel.hp[:, :, 1] * scale}
    before = {w: ms.lines(panel, w, early) for w in LINES["windows"]}
    bps = {"E1": c["at_1530"], "E2": c["first_price"], "E3": c["at_1000"]}
    use = {"E1": panel.eligible & np.isfinite(early), "E2": panel.eligible, "E3": panel.eligible}
    cells = [x for x in ev.cells(p) if x.family in ("A1", "A2")]
    rows, gaps = [], []
    for form in ("E1", "E2", "E3"):
        for h in LINES["horizons"]:
            head = ev.forward(panel, level, h)
            new = ev.forward(panel, level, h, offset=0) if form == "E1" \
                else ev.forward(panel, level, h, prices[form])
            both = use[form] & np.isfinite(head) & np.isfinite(new)
            for cell in cells:
                if cell.horizon != h:
                    continue
                ln = p.lines[cell.window]
                moved = before[cell.window] if form == "E1" else ln
                pick = {}
                for key, one in (("head", ln), ("new", moved)):
                    pick[key] = (one.leader & one.strong if cell.family == "A2" else one.leader) \
                        & both
                r = {"head": readings_of(panel, head, ln.fifth, both, cell.reading),
                     "new": readings_of(panel, new, moved.fifth, both, cell.reading)}
                got = {}
                for key in ("head", "new"):
                    one = ev.Cell("", "", 0, 0, "", "events", pick[key], None, both, 0)
                    total, count = ev.day_values(one, r[key], p.days)
                    m, x = ev.monthly(total, count, p.month[p.days])
                    got[key] = pd.Series(x, index=m)
                gap = (got["new"] - got["head"]).dropna()
                est = interval(gap.to_numpy(), draws)
                if form == "E1" and cell.family == "A2":
                    gaps.append(gap)
                here = pick["new"][p.days]
                low = (panel.third[p.days][here] == 0).mean() if here.any() else 0.0
                extra = (bps[form] - c["close"]) / 1e4 * (1 + low * (c["lowest_third_factor"] - 1))
                rows.append({"form": form, "cell": cell.name, "family": cell.family,
                             "window": cell.window, "horizon": h, "reading": cell.reading,
                             "mean": got["new"].mean(), "headline": got["head"].mean(),
                             "difference": est["mean"], "low": est["low"], "high": est["high"],
                             "months": est["months"], "events": int(here.sum()),
                             "difference_after_costs": est["mean"] - extra})
    est = interval(pd.concat(gaps, axis=1).mean(axis=1).to_numpy(), draws)
    rows.append({"form": "E1", "cell": "A2 average", "family": "A2", "difference": est["mean"],
                 "low": est["low"], "high": est["high"], "months": est["months"]})
    return pd.DataFrame(rows, columns=columns)


# ------------------------------------------------------------ where the gain comes from, mirrors
def gains(p: ev.Prepared, c: ev.Cell) -> np.ndarray:
    """One number per event: the reading; for a contrast the reading of a "yes" stock minus the
    day's mean of the "no" stocks (turned round where the expected sign is minus)."""
    r = ev.reading(p, c.reading, c.window, c.horizon)
    out = []
    for t in p.days:
        x = r[t, c.pick[t] & np.isfinite(r[t])]
        if c.kind == "contrast":
            other = r[t, c.other[t] & np.isfinite(r[t])]
            if not len(other):
                continue
            x = (x - other.mean()) * (c.sided or 1)
        out.append(x)
    return np.concatenate(out) if out else np.zeros(0)


def concentration_row(name: str, x: np.ndarray, share: float) -> dict:
    x = np.sort(x)
    n = max(1, int(len(x) * share))
    total = x.sum()
    if not len(x):
        return {"what": name, "events": 0}
    return {"what": name, "events": len(x), "mean": float(x.mean()),
            "share_above_zero": float((x > 0).mean()),
            "best_tenth_mean": float(x[-n:].mean()), "worst_tenth_mean": float(x[:n].mean()),
            # shares of a total that is not a gain say nothing
            "best_tenth_of_total": float(x[-n:].sum() / total) if total > 0 else np.nan,
            "worst_tenth_of_total": float(x[:n].sum() / total) if total > 0 else np.nan,
            "mean_without_best_tenth": float(x[:-n].mean()) if len(x) > n else np.nan}


def concentration(p: ev.Prepared) -> pd.DataFrame:
    s, by = SPEC["concentration"], {}
    for c in ev.cells(p):
        x = gains(p, c)
        by.setdefault(c.family, []).append(x)
        if c.name == f"A1_L{s['window']}_H{s['horizon']}":
            leaders = x
    rows = [concentration_row(f"leaders L{s['window']} H{s['horizon']}", leaders, s["share"])]
    rows += [concentration_row(f"family {k}", np.concatenate(v), s["share"]) for k, v in by.items()]
    return pd.DataFrame(rows)


def mirrors(p: ev.Prepared, draws: int) -> pd.DataFrame:
    """Laggards (A1), laggards in weak sectors (A2), weak sectors against all eligible (A3)."""
    rows = []
    for c in ev.cells(p):
        if not c.family.startswith("A"):
            continue
        ln = p.lines[c.window]
        r = ev.reading(p, c.reading, c.window, c.horizon)
        pick = {"A1": ln.laggard, "A2": ln.laggard & ln.weak, "A3": ln.weak}[c.family]
        if c.family == "A3":
            r = ev.against(r, p.panel.eligible, np.zeros(r.shape, dtype=int))
        rows.append({"mirror_of": c.name, "family": c.family, "window": c.window,
                     "horizon": c.horizon, "reading": c.reading, **masked(p, r, pick, draws)})
    return pd.DataFrame(rows)


def by_index(p: ev.Prepared, draws: int) -> pd.DataFrame:
    rows = []
    for c in ev.cells(p):
        r = ev.reading(p, c.reading, c.window, c.horizon)
        row = {"cell": c.name, "family": c.family}
        for name, mask in (("sp400", p.panel.mid), ("sp600", ~p.panel.mid)):
            total, count = ev.day_values(c, r, p.days, mask)
            got = interval(ev.monthly(total, count, p.month[p.days])[1], draws)
            row |= {f"{name}_{k}": v for k, v in got.items()}
        rows.append(row)
    return pd.DataFrame(rows)


def tails(p: ev.Prepared) -> pd.DataFrame:
    """Share of each cell's stocks among the best and the worst 5% of the day's eligible."""
    side = {h: ms.top_share(p.readings["f", 0, h], p.panel.eligible, SPEC["tails"], 20)
            for h in LINES["horizons"]}
    rows = []
    for c in ev.cells(p):
        known = np.isfinite(p.readings["f", 0, c.horizon])[p.days]
        row = {"cell": c.name, "family": c.family}
        for name, mask in (("", c.pick), ("other_", c.other)):
            if mask is None:
                continue
            m = mask[p.days] & known
            for word, table in zip(("best", "worst"), side[c.horizon], strict=True):
                row[f"{name}{word}"] = float(table[p.days][m].mean()) if m.any() else np.nan
        rows.append(row)
    return pd.DataFrame(rows)


def beside(p: ev.Prepared, table: pd.DataFrame | None, draws: int) -> pd.DataFrame:
    """Family A2 and every passing cell under each table of delisting returns."""
    passed = [] if table is None else table.loc[table["verdict"] == "passes", "cell"].tolist()
    rows = []
    for kind in (CONFIG["delisting"]["headline"], *CONFIG["delisting"]["beside"]):
        q = p if kind == CONFIG["delisting"]["headline"] else ev.prepare(p.panel, kind)
        for c in ev.cells(q):
            if c.family == "A2" or c.name in passed:
                total, count = ev.day_values(c, ev.reading(q, c.reading, c.window, c.horizon),
                                             q.days)
                rows.append({"delisting": kind, "cell": c.name, "family": c.family,
                             "passes": c.name in passed,
                             **interval(ev.monthly(total, count, q.month[q.days])[1], draws)})
    return pd.DataFrame(rows)


def run(prepared: ev.Prepared, folder: Path, draws: int, table: pd.DataFrame | None = None) -> dict:
    p = prepared
    level = ev.valued(p.panel)
    forms = entry_forms(p, level, draws)
    made = {"after_x": after_x(p, level, draws), "exits": exits(p, level, draws),
            "entry_forms": forms, "concentration": concentration(p),
            "mirrors": mirrors(p, draws), "by_index": by_index(p, draws), "tails": tails(p),
            "beside": beside(p, table, draws)}
    for name, one in made.items():
        one.to_csv(folder / f"{name}.csv", index=False)
    entry = forms.loc[forms["cell"] == "A2 average", ["difference", "low", "high", "months"]]
    return {"entry_1530_better": bool((entry["low"] > 0).any()),
            "entry_1530": entry.to_dict("records"),
            "entry_forms_measured": bool(len(forms)),
            "exits": made["exits"].to_dict("records"),
            "concentration": made["concentration"].to_dict("records")}
