"""models-r12, the breaking question: does a perpetual pay its seller less where lockers earn more?

Plan: round page, section 7. One row = one coin in one learning quarter. ``fit`` gives points of
funding (or of the gap, both % a year) lost for each point of reward known from the quarter before.

    python r12_reward.py invented    the program on invented funding, any time
    python r12_reward.py look        the one look
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import r12_classes as classes
import r12_door as door

FEE, LEAST_DAYS, DEALS, YEAR = 0.10, 45, 2000, 365.0
GROUPS = ("pays", "chain", "app", "joke")


THIN = {"interpolated", "search_summary", "barred_summary"}


def rates(without: set[str] = frozenset()) -> pd.DataFrame:
    """Reward in % a year after the usual fee, rows = quarters, columns = assets."""
    path = Path(os.environ["QUANTDESK_STORE"]) / "ext/ml_staking_rates/rates.parquet"
    r = pd.read_parquet(path).dropna(subset=["reward_pct_gross"])
    r = r[~r["basis"].isin(without)]
    q = pd.PeriodIndex(pd.to_datetime(r["month"].astype(str)), freq="Q")
    table = r.assign(quarter=q).pivot_table(
        index="quarter", columns="asset", values="reward_pct_gross", aggfunc="mean"
    )
    return table * (1 - FEE)


def known_rate(reward: pd.DataFrame, asset: str, quarter: str) -> float:
    """The rate of the quarter before, else of the quarter itself; 0.0 if there is none."""
    q = pd.Period(quarter, "Q")
    if asset not in reward:
        return 0.0
    before, now = reward[asset].get(q - 1, np.nan), reward[asset].get(q, np.nan)
    return float(before if before == before else (now if now == now else 0.0))


def payments(f: pd.Series) -> tuple[float, float]:
    """Hours between payments and the share of payments that are there, from the times alone."""
    paid = np.flatnonzero(((f != 0) & f.notna()).to_numpy())
    if len(paid) < 30:
        return np.nan, 0.0
    step = float(np.median(np.diff(paid)))
    return step, len(paid) / (len(f) / step)


def table(reward: pd.DataFrame) -> pd.DataFrame:
    p, funding = door.pairs(), door.funding()
    perp, coin = door.prices()
    listed, usual = door.listed(), door.usual("um")
    out = []
    for q in door.learning():
        days = listed.loc[q.start_time : q.end_time]
        f_q = funding[door.quarter(funding.index) == q]
        gap_q = np.log(perp.loc[f_q.index] / coin.loc[f_q.index])
        before = usual.loc[(q - 1).start_time : q.start_time + 31 * door.DAY]
        for name in days.columns[days.sum() >= LEAST_DAYS]:
            asset = p.asset[name]
            kind = classes.kind(asset, str(q))
            if kind not in GROUPS:
                continue
            on = days.index[days[name]]
            hours = (f_q.index >= on[0]) & (f_q.index <= on[-1] + door.DAY)
            f, g = f_q.loc[hours, name], gap_q.loc[hours, name]
            step, there = payments(f)
            known = known_rate(reward, asset, str(q)) or np.nan
            if (asset, str(q)) == ("SOL", "2021Q1"):
                continue  # its first reward began in the middle: section 8 of the plan
            fixed = 1e-4 * step / 8 if step == step else np.nan
            out.append(
                {
                    "quarter": str(q),
                    "asset": asset,
                    "kind": kind,
                    "reward": known if kind == "pays" else 0.0,
                    "funding": f.mean() * 24 * YEAR * 100 if there >= 0.95 else np.nan,
                    "gap": g.mean() * 24 / step * YEAR * 100 if g.notna().mean() > 0.9 else np.nan,
                    "off_fixed": float((np.abs(f[f != 0] - fixed) > 1e-6).mean()),
                    "step": step,
                    "trade": np.log(before[name].median()),
                }
            )
    return pd.DataFrame(out)


def design(x: pd.DataFrame, trade: bool, extra: list[str]) -> np.ndarray:
    parts = [pd.get_dummies(x.quarter).to_numpy(float), x[extra].to_numpy(float)]
    if trade:
        parts.append((x.trade - x.trade.mean()).to_numpy()[:, None])
    return np.column_stack(parts)


def slope(y: np.ndarray, r: np.ndarray, z: np.ndarray) -> tuple[float, np.ndarray, np.ndarray]:
    """Slope on ``r`` with ``z`` held equal; also what is left of ``r`` and of ``y``."""
    r = r - z @ np.linalg.lstsq(z, r, rcond=None)[0]
    y = y - z @ np.linalg.lstsq(z, y, rcond=None)[0]
    b = float(r @ y / (r @ r))
    return b, r, y - b * r


def fit(
    x: pd.DataFrame, of: str = "funding", trade: bool = True, extra: tuple = (), deals: int = DEALS
) -> dict:
    """Points lost for each point of reward (so minus the slope), with the wider of two ranges."""
    x = x.dropna(subset=[of, "reward", "trade"]).reset_index(drop=True)
    y, r, z = x[of].to_numpy(), x.reward.to_numpy(), design(x, trade, list(extra))
    b, left, e = slope(y, r, z)
    n = x.asset.nunique()
    score = pd.Series(left * e).groupby(x.asset).sum()
    error = float(np.sqrt((score**2).sum() * n / (n - 1)) / (left @ left))
    # the paths of reward dealt out anew among the coins, the quarter kept
    wide = x.pivot_table(index="quarter", columns="asset", values="reward")
    full = wide.ffill().bfill()
    rng = np.random.default_rng(12)
    names, at = list(full), x.quarter.map({q: i for i, q in enumerate(full.index)}).to_numpy()
    who = x.asset.map({a: i for i, a in enumerate(names)}).to_numpy()
    values, y0 = full.to_numpy(), y + 0.0
    shuffled = np.empty(deals)
    null = y0 - b * r  # freed of the effect, so the dealing shows the scatter of b
    for k in range(deals):
        deal = values[at, rng.permutation(len(names))[who]]
        shuffled[k] = slope(null, deal, z)[0]
    lo, hi = np.quantile(shuffled, [0.025, 0.975]) if deals else (0.0, 0.0)
    half = max(2 * error, (hi - lo) / 2)
    return {
        "lost": -b,
        "error": error,
        "low": -b - half,
        "high": -b + half,
        "rows": len(x),
        "coins": n,
    }


def word(low: float, high: float) -> str:
    if high < 0 or low > 1:
        return "another difference is at work"
    if low <= 0 and high < 0.5:
        return "nothing"
    if low > 0.5 and high >= 1:
        return "all"
    if low > 0 and high < 1:
        return "a part"
    return "cannot be told"


def invented(b: float, rng: np.random.Generator, payers: int = 16, zeros: int = 13) -> pd.DataFrame:
    quarters = [str(q) for q in range(8)]
    level = rng.normal(8, 8, 8)
    out = []
    for c in range(payers + zeros):
        rate = rng.uniform(3, 20) if c < payers else 0.0
        own, size = rng.normal(0, 5.5), rng.normal(18, 1)
        for k, q in enumerate(quarters):
            r = rate * rng.uniform(0.8, 1.2)
            y = level[k] + own + 1.0 * (size - 18) - b * r + rng.normal(0, 8)
            out.append({"quarter": q, "asset": f"c{c}", "reward": r, "funding": y, "trade": size})
    return pd.DataFrame(out)


def show(name: str, d: dict) -> None:
    print(
        f"{name:42s} {d['lost']:+.2f} points for each point (error {d['error']:.2f}, range "
        f"{d['low']:+.2f} to {d['high']:+.2f}), {d['coins']} coins, {d['rows']} rows"
        f" -> {word(d['low'], d['high'])}"
    )


if __name__ == "__main__" and sys.argv[1:] == ["invented"]:
    rng = np.random.default_rng(1)
    for payers in (7, 16):
        for b in (0.0, 0.5, 1.0):
            d = [fit(invented(b, rng, payers), deals=200) for _ in range(200)]
            said = pd.Series([word(k["low"], k["high"]) for k in d]).value_counts(normalize=True)
            held = np.mean([k["low"] <= b <= k["high"] for k in d])
            mean, sd = np.mean([k["lost"] for k in d]), np.std([k["lost"] for k in d])
            print(f"{payers} payers, truth {b}: mean {mean:.2f}, scatter {sd:.2f}, range holds "
                  f"{held:.2f}; words {said.round(2).to_dict()}")  # fmt: skip

BEFORE = [("2023-04-01", "2023-09-30")]
AFTER = [("2024-04-01", "2024-06-30"), ("2024-10-01", "2024-12-31")]
STARTS = (  # section 8 of the plan: coin, days before, days after
    ("SOL", [("2021-01-01", "2021-02-09")], [("2021-02-11", "2021-03-31")]),
    ("ATOM", BEFORE, AFTER),
    ("KAVA", BEFORE, AFTER),
)


def stretches(spans: list[tuple[str, str]]) -> pd.DataFrame:
    """Funding and gap, % a year, mean of the days of ``spans``: own-chain coins and the three."""
    p, funding = door.pairs(), door.funding()
    perp, coin = door.prices()
    at = np.zeros(len(funding), bool)
    for a, b in spans:
        at |= (funding.index > a) & (funding.index <= pd.Timestamp(b) + door.DAY)
    f = funding[at]
    g = np.log(perp.loc[f.index] / coin.loc[f.index])
    out = {}
    for name in p.index:
        asset = p.asset[name]
        if asset in classes.CHAIN or asset in {s[0] for s in STARTS}:
            step, there = payments(f[name])
            if there >= 0.95 and g[name].notna().mean() > 0.9:
                k = YEAR * 100 * 24
                out[asset] = {"funding": f[name].mean() * k, "gap": g[name].mean() * k / step}
    return pd.DataFrame(out).T


if __name__ == "__main__" and sys.argv[1:] == ["look"]:
    t = table(rates())
    t.to_csv(Path(os.environ["R12_OUT"]) / "reward_table.csv", index=False)
    fair = t[t.kind.isin(["pays", "chain"])]
    print("THE ANSWER")
    show("b: funding, payers against own chain", fit(fair))
    show("g: gap a year, the same coins", fit(fair, "gap"))
    print("PLACEBO, points of funding lower than own chain, no reward in it")
    for kind in ("app", "joke"):
        x = t[t.kind.isin(["chain", kind])].assign(reward=lambda d, k=kind: (d.kind == k) * 1.0)
        show(f"  {kind}", fit(x))

GOOD = {"ADA", "XTZ", "DOT", "KSM", "KAVA", "ETH"}  # chain or issuance, by the data sheet


if __name__ == "__main__" and sys.argv[1:] == ["beside"]:
    t = pd.read_csv(Path(os.environ["R12_OUT"]) / "reward_table.csv")
    fair = t[t.kind.isin(["pays", "chain"])].assign(pays=lambda d: (d.kind == "pays") * 1.0)
    firm = rates(THIN)
    has = np.array(
        [
            k != "pays" or known_rate(firm, a, q) > 0
            for a, q, k in zip(fair.asset, fair.quarter, fair.kind, strict=True)
        ]
    )
    good = (fair.kind != "pays") | fair.asset.isin(GOOD)
    lines = {
        "without thin points": (fair[has], {}),
        "six coins with good rates only": (fair[good], {}),
        "a yes or no for paying beside it": (fair, {"extra": ("pays",)}),
        "payers alone": (fair[fair.kind == "pays"], {}),
        "eight-hour contracts only": (fair[fair.step == 8], {}),
        "without the trade": (fair, {"trade": False}),
        "without 2021": (fair[fair.quarter >= "2022"], {}),
    }
    for of in ("funding", "gap"):
        print(of.upper())
        for name, (x, more) in lines.items():
            show("  " + name, fit(x, of, **more))
        for q, x in fair.groupby("quarter"):
            show(f"  {q}", fit(x, of))
    x = t[(t.kind != "pays") | t.reward.notna()]
    print(
        x.groupby(["kind", "quarter"])[["funding", "gap", "off_fixed"]].median().round(2).unstack(0)
    )


if __name__ == "__main__" and sys.argv[1:] == ["inside"]:
    r = rates()
    rows = []
    for name, before, after in STARTS:
        a, b = stretches(before), stretches(after)
        both = a.index.intersection(b.index)
        d = (b.loc[both] - a.loc[both]).assign(own=[x in classes.CHAIN for x in both])
        other = d[d.own]
        was = r[name].reindex(pd.period_range(before[0][0], before[-1][1], freq="Q")).mean()
        now = r[name].reindex(pd.period_range(after[0][0], after[-1][1], freq="Q")).mean()
        change = now - (0.0 if name == "SOL" else was)
        for of in ("funding", "gap"):
            own = d.loc[name, of] - other[of].mean()
            rows.append((name, of, change, own, other[of].std(), len(other)))
            print(f"{name} {of}: reward {change:+.1f} points, {of} against {len(other)} others "
                  f"{own:+.1f} (one coin scatters by {other[of].std():.1f})")  # fmt: skip
    x = pd.DataFrame(rows, columns=["coin", "of", "change", "own", "scatter", "n"])
    for of, g in x.groupby("of"):
        w = (g.change**2).sum()
        err = np.sqrt((g.change**2 * g.scatter**2 * (1 + 1 / g.n)).sum()) / w
        print(f"{of}: {-(g.change * g.own).sum() / w:+.2f} lost for each point, error {err:.2f}")
