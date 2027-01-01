"""Checker's own recount of models-r12 link 5 (does more stay with the locker where the lock is
longer?), from the order's four points alone. Eight learning quarters only, cut by ``r12_recount``.

Readings: rows, reward, funding, trade and the bill as in ``r12_recount`` (parts A and B(a)); SOL
2021Q1 falls out of the regression and stays against the bill; no level for a group, only for each
quarter; error clustered by coin (CR1), that of the difference with the covariance.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import r12_recount as m

LONG = ("DOT", "ATOM", "KAVA", "INJ", "TIA")
FREE = ("ADA", "XTZ", "SUI", "POL", "NEAR", "SOL")


def sample(rows: pd.DataFrame, without: tuple = ()) -> pd.DataFrame:
    s = rows[(rows.kind.isin(["pays", "chain"])) & rows.reward.notna() & rows.ok]
    s = s[(s.kind == "chain") | s.asset.isin(LONG + FREE)]
    s = s[~((s.asset == "SOL") & (s.q == "2021Q1")) & ~s.asset.isin(without)]
    return s.reset_index(drop=True)


def fit(s: pd.DataFrame, cols: list) -> tuple[np.ndarray, np.ndarray]:
    """Coefficients of ``cols`` and their covariance, clustered by coin."""
    x = np.column_stack(
        [(s.q == q).to_numpy(float) for q in m.QUARTERS]
        + [np.asarray(c, float) for c in cols]
        + [s.trade.to_numpy(float)]
    )
    y, g = s.funding.to_numpy(float), s.asset.to_numpy()
    inv = np.linalg.inv(x.T @ x)
    b = inv @ x.T @ y
    e = y - x @ b
    meat = sum(np.outer(x[g == a].T @ e[g == a], x[g == a].T @ e[g == a]) for a in np.unique(g))
    n, k, gn = len(y), x.shape[1], len(np.unique(g))
    v = gn / (gn - 1) * (n - 1) / (n - k) * inv @ meat @ inv
    at = slice(len(m.QUARTERS), len(m.QUARTERS) + len(cols))
    return b[at], v[at, at]


def two_slopes(rows: pd.DataFrame, without: tuple = ()) -> dict:
    s = sample(rows, without)
    lg, fr = s.asset.isin(LONG), s.asset.isin(FREE)
    b, v = fit(s, [s.reward.where(lg, 0.0), s.reward.where(fr, 0.0)])
    err = np.sqrt(np.diag(v))
    diff_err = float(np.sqrt(v[0, 0] + v[1, 1] - 2 * v[0, 1]))
    return dict(
        kept_long=float(1 + b[0]), error_long=float(err[0]),
        kept_free=float(1 + b[1]), error_free=float(err[1]),
        difference=float(b[0] - b[1]), error_difference=diff_err,
        rows=len(s), coins=int(s.asset.nunique()),
        long_coins=sorted(s.asset[lg].unique()), long_rows=int(lg.sum()),
        free_coins=sorted(s.asset[fr].unique()), free_rows=int(fr.sum()),
        chain_coins=int(s.asset[s.kind == "chain"].nunique()),
    )


def against_bill(rows: pd.DataFrame, group: tuple) -> list:
    s = rows[(rows.kind == "pays") & rows.reward.notna() & rows.ok & rows.asset.isin(group)]
    out = []
    for q in m.QUARTERS:
        g = s[s.q == q]
        v = float((g.reward + g.full).mean())
        bill = m.BILL[int(q[:4])]
        out.append(dict(q=q, coins=sorted(g.asset), reward=float(g.reward.mean()),
                        funding=float(g.full.mean()), value=v, bill=bill, cleared=v > bill))
    return out


def checks(rows: pd.DataFrame) -> dict:
    """The checker's two: one long coin left out; lock against height of reward."""
    left = {a: two_slopes(rows, (a,)) for a in LONG}
    s = sample(rows)
    lg, fr = s.asset.isin(LONG), s.asset.isin(FREE)
    r_long, r_free = s.reward[lg], s.reward[fr]
    pay = s[lg | fr]
    # points of funding below own-chain coins, by group (a yes or no in place of the reward)
    b, v = fit(s, [lg.astype(float), fr.astype(float)])
    points = dict(
        long=float(-b[0]), error_long=float(np.sqrt(v[0, 0])),
        free=float(-b[1]), error_free=float(np.sqrt(v[1, 1])),
        long_less_free=float(b[1] - b[0]) * -1,
        error=float(np.sqrt(v[0, 0] + v[1, 1] - 2 * v[0, 1])),
        reward_long=float(r_long.mean()), reward_free=float(r_free.mean()),
    )
    # one slope on reward for all payers, and a yes or no for the long lock beside it
    b, v = fit(s, [s.reward, lg.astype(float)])
    same = dict(
        slope=float(b[0]), error_slope=float(np.sqrt(v[0, 0])),
        long_lock_points=float(b[1]), error_lock=float(np.sqrt(v[1, 1])),
    )
    overlap = dict(
        long_range=(float(r_long.min()), float(r_long.max())),
        free_range=(float(r_free.min()), float(r_free.max())),
        free_rows_above_lowest_long=int((r_free >= r_long.min()).sum()),
        long_rows_below_highest_free=int((r_long <= r_free.max()).sum()),
        correlation_lock_reward=float(np.corrcoef(pay.asset.isin(LONG), pay.reward)[0, 1]),
    )
    return dict(left_out=left, points=points, one_slope_and_lock=same, overlap=overlap)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--checks", action="store_true")
    args = ap.parse_args()
    rows = m.build_rows(m.Data(), m.Opt())
    if args.checks:
        res, name = checks(rows), "lock_checks.json"
    else:
        res = dict(
            long_bill=against_bill(rows, LONG),
            slopes=two_slopes(rows),
            slopes_without_sol_xtz=two_slopes(rows, ("SOL", "XTZ")),
            free_bill=against_bill(rows, FREE),
        )
        name = "lock_figures.json"
    (Path(args.out) / name).write_text(json.dumps(res, indent=1, default=float))
    print(json.dumps(res, default=float))


if __name__ == "__main__":
    main()
