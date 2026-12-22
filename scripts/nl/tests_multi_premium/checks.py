"""The adapters against what the sleeve teams saved (launcher step A, C15).

Only gaps are reported: no return, no statistic. Every function takes a :class:`adapters.Sleeves`.
"""

from __future__ import annotations

from datetime import date

import numpy as np
import pandas as pd
from bench import engine, prereg
from tests_mom_div import held as mom_held
from tests_muni_cef_january import held as muni_held
from tests_tsy_eom import held as tsy_held

from tests_multi_premium import adapters, saved

TOL_NET = 1e-9
TOL_HELD = 1e-12
TOL_STORED_HELD = 1e-6    # mom_div saved its held weights as float32
SAME_NET = 1e-12          # two histories of one sleeve count as identical below this
SLEEVES = ("rb_core", "rb_core_no_gold", "xa_trend", "mom_div", "tsy_eom", "muni_cef_january",
           "crypto_trend")
TEAM_FUNCTIONS = {"mom_div": mom_held, "tsy_eom": tsy_held, "muni_cef_january": muni_held}


def crypto_key(key: str) -> str:
    """The sleeve function's "30" as the bench's cell key."""
    return key if key == saved.AVERAGE else engine.combo_key({"n": int(key)})


def our_net(sleeves: adapters.Sleeves, name: str, end) -> dict[str, pd.Series]:
    """``{cell key or "average": net}`` as the adapters rebuild it."""
    if name == "crypto_trend":
        daily = sleeves.crypto_run(end)["daily"]
        return {crypto_key(k): v["net"] for k, v in daily.items()}
    raw = sleeves.raw(name, end)
    out = {engine.combo_key(c): r.net for c, r in zip(raw.cells, raw.runs, strict=True)}
    return {**out, saved.AVERAGE: raw.average("net")}


def start_of_day(raw: adapters.Raw) -> dict[str, pd.DataFrame]:
    """The rebuilt after-close weights, shifted to the start of the next day."""
    out = {engine.combo_key(c): r.held.shift(1).fillna(0.0)
           for c, r in zip(raw.cells, raw.runs, strict=True)}
    return {**out, saved.AVERAGE: sum(out.values()) / len(out)}


def weight_gap(ours: pd.DataFrame, theirs: pd.DataFrame) -> float:
    """Largest difference on the days of ``theirs`` over every instrument of either; one that a
    side lacks counts as 0 there."""
    if not len(theirs) or not theirs.index.isin(ours.index).all():
        raise ValueError(f"{int((~theirs.index.isin(ours.index)).sum())} saved day(s) not rebuilt")
    names = ours.columns.union(theirs.columns)
    mine = ours.loc[theirs.index].reindex(columns=names, fill_value=0.0)
    other = theirs.reindex(columns=names, fill_value=0.0)
    return float(np.abs(mine.to_numpy(float) - other.to_numpy(float)).max())


def check_held(sleeves: adapters.Sleeves, name: str, end) -> dict[str, float]:
    """``{"files": gap, "function": gap}`` against the team's saved held weights and, where the
    team left ``held_weights(panel)``, against that function on the same data."""
    if name == "crypto_trend":
        ours = {crypto_key(k): v for k, v in sleeves.crypto_run(end)["held"].items()}
    else:
        ours = start_of_day(sleeves.raw(name, end))
    stored = saved.held(name, end)
    out = {"files": max(weight_gap(ours[k], v) for k, v in stored.items())}
    if name in TEAM_FUNCTIONS:
        rule = adapters.RULES[name]
        theirs = TEAM_FUNCTIONS[name].held_weights(
            sleeves.view(rule.candidate, rule.loader, end))
        out["function"] = max(weight_gap(ours[k], v)
                              for k, v in (*theirs["cells"].items(),
                                           (saved.AVERAGE, theirs["average"])))
    return out


def check_rf(sleeves: adapters.Sleeves, end) -> dict[str, float]:
    """Largest difference between the book's T-bill return and each sleeve's own, on the
    sleeve's days after its first (which has none). Crypto counts calendar days: its rf is
    compared with one calendar day of the same rate series."""
    out = {}
    for name in SLEEVES:
        if name == "crypto_trend":
            own = sleeves.crypto_run(end)["rf"]
            rates = sleeves.loaders["rates"](own.index[-1]).dropna()
            known = rates.reindex(rates.index.union(own.index)).ffill().shift(1)
            theirs = known.reindex(own.index) / 100.0 / 360.0
        else:
            own = sleeves.raw(name, end).rf
            theirs = sleeves.rf(own.index)
        out[name] = float((own.iloc[1:] - theirs.iloc[1:]).abs().max())
    return out


def convergence(sleeves: adapters.Sleeves, name: str, end) -> dict:
    """The sleeve's development history (the guard's warm-up days) against all history, on the
    days from its ``dev_start`` to ``end``: the largest gap, and from when on they agree."""
    end = pd.Timestamp(end)
    if name == "crypto_trend":
        early = our_net(sleeves, name, end)
        full = sleeves.crypto_on(sleeves.all_history("crypto_trend", "crypto_trend", end))
        late = {crypto_key(k): v["net"] for k, v in full["daily"].items()}
    else:
        rule = adapters.RULES[name]
        early = our_net(sleeves, name, end)
        raw = adapters.run_rule(rule, sleeves.all_history(rule.candidate, rule.loader, end))
        late = {engine.combo_key(c): r.net for c, r in zip(raw.cells, raw.runs, strict=True)}
        late[saved.AVERAGE] = raw.average("net")
    start = pd.Timestamp(prereg.load(saved.candidate_of(name)).dev_start)
    apart = pd.concat([(early[k] - late[k]).loc[start:end].abs() for k in early], axis=1)
    worst = apart.max(axis=1)
    if worst.isna().any():
        raise ValueError(f"{name}: the two histories cover different days")
    differ = worst.index[worst > SAME_NET]
    if not len(differ):
        first_same: date | None = worst.index[0].date()
    else:
        after = worst.index[worst.index > differ[-1]]
        first_same = after[0].date() if len(after) else None
    return {"gap": float(worst.max()), "gap_average": float(apart.iloc[:, -1].max()),
            "days_apart": int(len(differ)),
            "identical_from": None if first_same is None else str(first_same)}


def development(sleeves: adapters.Sleeves, end, say=print) -> dict:
    """Step A on the development period: net and held weights of every sleeve against the saved
    ones, rf, and the two histories. Raises on a gap above tolerance."""
    report: dict = {"net": {}, "held": {}}
    for name in SLEEVES:
        gap, days = saved.gaps(our_net(sleeves, name, end), saved.net(name, "dev", end))
        report["net"][name] = {"gap": gap, "days": days}
        say(f"{name}: net gap {gap:.2e} on {days} days (every cell and the average)")
        report["held"][name] = check_held(sleeves, name, end)
        say(f"{name}: held weights gap " + ", ".join(
            f"{k} {v:.2e}" for k, v in report["held"][name].items()))
    report["rf"] = check_rf(sleeves, end)
    say("rf gap: " + ", ".join(f"{k} {v:.1e}" for k, v in report["rf"].items()))
    report["histories"] = {name: convergence(sleeves, name, end)
                           for name in ("crypto_trend", "muni_cef_january")}
    for name, one in report["histories"].items():
        say(f"{name}, warm-up history against all history: {one}")
    return report


def failures(report: dict) -> list[str]:
    """What is above tolerance in a report of :func:`development`."""
    out = [f"{n}: net {v['gap']:.2e}" for n, v in report["net"].items() if not v["gap"] <= TOL_NET]
    for name, gap in report["held"].items():
        stored = TOL_STORED_HELD if name == "mom_div" else TOL_HELD
        if not gap["files"] <= stored:
            out.append(f"{name}: held weights against the files {gap['files']:.2e}")
        if not gap.get("function", 0.0) <= TOL_HELD:
            out.append(f"{name}: held weights against held_weights {gap['function']:.2e}")
    out += [f"{n}: rf {v:.1e}" for n, v in report["rf"].items() if not v <= TOL_NET]
    return out
