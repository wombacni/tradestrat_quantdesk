# ruff: noqa: E501
"""Round crypto-r04: coins with a supply figure by year, and supply steps drawn by lot for a reader to explain. No return is computed; days to 31 December 2024."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / "scripts/research/neutral"), str(Path(__file__).parent)]
from crypto_signals import load  # noqa: E402
from r04_releases import PRIVATE, D, supply  # noqa: E402

END = "2024-12-31"
PANEL = D.parents[1] / "nl_results/coin_neutral/panel/h00"


def panel() -> dict[str, pd.DataFrame]:
    """Table row d holds what was known at 00:00 of d; S of the day before is the last known then, S of two days before is used (safe delay)."""
    P = load(PANEL, END)
    m = pd.read_csv(D / "ticker_map.csv")
    m = m[m.flag.isna() | m.flag.eq("")] if m.flag.notna().any() else m
    S, C = supply()
    of = dict(zip(m.symbol, m.asset, strict=True))
    cols = [c for c in P["close"].columns if c in of or f"{c}USDT" in of]
    ren = {c: of.get(c, of.get(f"{c}USDT")) for c in cols}
    s = pd.DataFrame({c: S[a] if a in S else np.nan for c, a in ren.items()})
    P["S"] = s.reindex(pd.date_range(s.index[0], END)).ffill(limit=7).shift(2).reindex(P["close"].index)
    q = P["quote"].rolling(30, min_periods=20).median()
    age = P["close"].notna().cumsum()
    P["usd"] = q
    P["ok"] = P["close"].notna() & (q >= 2e6) & (age >= 30)
    return P


def main() -> None:
    P = panel()
    ok, S = P["ok"], P["S"].reindex(columns=P["close"].columns)
    g = S / S.shift(28) - 1
    lg = S / S.shift(91) - 1
    print("coins with 2 million dollars a day and 30 days of age, mean a day; with supply; with 28-day growth; growth exactly zero, >0.5%, >2%, >5%, >10%, >20%, below -5%; 91 days: >10%, >25%")
    for h, k in ok.groupby([ok.index.year, (ok.index.month > 6) + 1]):
        if h[0] < 2021:
            continue
        G, L = g.loc[k.index].where(k), lg.loc[k.index].where(k)
        f = lambda x: x.sum(axis=1).mean()  # noqa: E731
        print(h, f"{f(k):5.0f} {f(S.loc[k.index].notna() & k):5.0f} {f(G.notna()):5.0f} |", " ".join(f"{f(x):5.1f}" for x in (G.abs() < 1e-6, G > .005, G > .02, G > .05, G > .1, G > .2, G < -.05)), "|", " ".join(f"{f(x):5.1f}" for x in (L > .1, L > .25)))
    one = S.diff() / S.shift()
    big = one.where(ok.shift(1).eq(True)).stack()
    big = big[(big.abs() >= .1) & (big.index.get_level_values(0) >= "2021")]
    e = big.rename("step").rename_axis(["row", "coin"]).reset_index()
    back = [abs(S[c].asof(d + pd.Timedelta(days=30)) / S[c].asof(d - pd.Timedelta(days=1)) - 1) < .3 * abs(v) for d, c, v in e.itertuples(index=False)]
    e["undone30"] = back
    e["day"] = e.row - pd.Timedelta(days=2)
    print("steps of S of 10% or more in one day, eligible coins: up, down, undone within 30 days\n", e.groupby([e.day.dt.year, np.where(e.step > 0, "up", "down")]).undone30.agg(["size", "sum"]).unstack())
    print("coins with such steps:", e.coin.nunique(), "| most:", e.coin.value_counts().head(12).to_dict())
    rng = np.random.default_rng(20261229)
    pick = pd.concat([x.iloc[np.sort(rng.choice(len(x), min(9, len(x)), replace=False))] for _, x in e[e.step > 0].groupby(e.day.dt.year)])
    out = pick[["coin", "day", "undone30"]].assign(size_pct=(100 * pick.step).round(-1).clip(upper=300).astype(int), cause="", tokens="", public_date="", source_url="", source_kind="", confidence="", remark="")
    f = PRIVATE / "crypto-r04_steps.csv"
    if not f.exists():
        out.to_csv(f, index=False)
    print(out[["coin", "day", "size_pct", "undone30"]].to_string())


if __name__ == "__main__":
    np.seterr(all="ignore")
    main()
