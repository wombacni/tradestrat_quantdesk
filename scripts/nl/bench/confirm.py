"""The confirmatory p-value of each candidate (protocol amendment A9) and the programme's
Benjamini-Hochberg table (section 4). Reported next to the tier; not a tenth criterion.

One p-value per candidate, on the development headline (net, excess of T-bill), one-sided from
the Newey-West t of the alpha:

- role ``alpha``: against the benchmark of criterion 3; where several are named, the largest p;
- role ``diversifier``: against SPY (the spanning test);
- a candidate that was stopped early counts with p = 1.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping

import pandas as pd

from . import stats, tier
from .validate import Headline, onto_sessions


def one_sided_p(t: float, two_sided: float) -> float:
    """P(T >= t) from the two-sided p of the same symmetric distribution."""
    return two_sided / 2 if t > 0 else 1 - two_sided / 2


def _against(head: Headline, total: pd.Series, name: str) -> dict:
    on_sessions = head.ppy == 365 and not head.daily.index.isin(total.index).all()
    path = onto_sessions(head, total.index) if on_sessions else head  # crypto against SPY
    daily = path.daily
    fit = stats.newey_west_alpha(
        daily["excess"], tier._on(total, daily.index, name) - daily["rf"], ppy=path.ppy)
    return {"against": name, "p": one_sided_p(fit["t_alpha"], fit["p_alpha"]),
            "t": fit["t_alpha"], "alpha_ann": fit["alpha_ann"], "n_obs": fit["n_obs"]}


def confirmatory_p(prereg, head: Headline, *, benchmark=None, spy: pd.Series | None = None
                   ) -> dict:
    """``{id, role, p, t, alpha_ann, against, n_obs, tests}`` of one candidate.

    ``head``: the development headline. ``benchmark`` (role alpha): the series criterion 3 is
    judged against, or ``{name: series}``; ``spy`` (role diversifier): SPY. Both are **total**
    returns, the T-bill is subtracted here. The argument of the other role is refused, so that
    nobody can choose the kinder test.
    """
    tier._path(head, "dev", prereg)
    if head.kind != prereg.headline and head.kind != "single":
        raise ValueError(f"the pre-registered headline is {prereg.headline}, not {head.kind}")
    if prereg.role == "alpha":
        if benchmark is None or spy is not None:
            raise ValueError("role alpha: give benchmark (the one of criterion 3), not spy")
        several = benchmark if isinstance(benchmark, Mapping) else {prereg.benchmark: benchmark}
    else:
        if spy is None or benchmark is not None:
            raise ValueError("role diversifier: give spy, not benchmark")
        several = {"SPY": spy}
    tests = [_against(head, series, str(name)) for name, series in several.items()]
    return {"id": prereg.id, "role": prereg.role, **max(tests, key=lambda x: x["p"]),
            "tests": tests}


def stopped_early(prereg, reason: str) -> dict:
    """The entry of a candidate that never got a development headline: p = 1."""
    if not reason.strip():
        raise ValueError("say why it was stopped")
    return {"id": prereg.id, "role": prereg.role, "p": 1.0, "t": None, "alpha_ann": None,
            "against": None, "n_obs": 0, "tests": [], "stopped": reason}


def programme(results: Iterable[Mapping], ids: Iterable[str], q: float = 0.10) -> pd.DataFrame:
    """Benjamini-Hochberg over the whole programme. ``ids``: every pre-registered candidate
    (``prereg.every_id()``); a missing or repeated one is an error, since dropping candidates
    makes the others look better."""
    rows = list(results)
    have, want = [r["id"] for r in rows], sorted(ids)
    if sorted(have) != want:
        missing, extra = set(want) - set(have), set(have) - set(want)
        raise ValueError(f"one result per candidate is needed: missing {sorted(missing)}, "
                         f"unknown {sorted(extra)}, given {len(have)} for {len(want)}")
    table = stats.benjamini_hochberg({r["id"]: r["p"] for r in rows}, q=q)
    out = pd.DataFrame([{k: r[k] for k in ("id", "role", "against", "t", "p")} for r in rows])
    out["p_adjusted"] = out["id"].map(table["p_adjusted"])
    out["rejected"] = out["id"].map(table["rejected"]).astype(bool)
    return out.sort_values("p", kind="stable").reset_index(drop=True)
