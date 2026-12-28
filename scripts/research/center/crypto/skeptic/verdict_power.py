# ruff: noqa: E501, E731, UP031, B023, B905, I001
"""Skeptic, plan cr_delisting_short: is the deep-fall placebo robust, what does forced closing do to it, and how often does each verdict come out
with the real calendar of 18 notices? Uses the pseudo-events of placebo.py (coins without a notice, 2022 to 2024); hourly highs to 2024-12-31."""
import os
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t as student

H = Path(__file__).resolve().parents[1]
S = Path(os.environ["QUANTDESK_STORE"]) / "nl_results/crypto_base/dev"
r = pd.read_pickle(Path(os.environ["TMPDIR"]) / "placebo.pkl")
deep = r[r.fall < -0.3]
print("falls under -0.30 by year", deep.day.dt.year.value_counts().sort_index().to_dict(), "| most frequent", deep.coin.value_counts().head(12).to_dict())
print("by month", deep.day.dt.to_period("M").astype(str).value_counts().head(6).to_dict())


def say(n, g):
    x = {k: g.groupby("day")[k].mean() for k in (2, 4, 6)}
    print(f"{n:50s} n {len(g):4d} days {g.day.nunique():4d}", {k: f"{v.mean():+.3f} ({v.std() / len(v) ** .5:.3f})" for k, v in x.items()}, "median coin", {k: round(g[k].median(), 3) for k in (2, 4, 6)}, "gap", round(g.gap.mean(), 2))


first = r.sort_values("day")
first = first[first.groupby("coin").day.diff().dt.days.fillna(99) > 6]
for lo in (-0.2, -0.3):
    g = r[r.fall < lo]
    say(f"under {lo}", g)
    say(f"under {lo}, without May and November 2022", g[~g.day.dt.to_period("M").astype(str).isin(["2022-05", "2022-11"])])
    say(f"under {lo}, without LUNA FTT SRM ANC RAY", g[~g.coin.str.contains("LUNA|FTT|SRM|ANC|RAY")])
    say(f"under {lo}, first day of a coin only", g[g.index.isin(first.index)])
    say(f"under {lo}, one row a coin (first ever)", g.sort_values("day").drop_duplicates("coin"))
    say(f"under {lo}, 2023 and 2024", g[g.day >= "2023"])
# forced closing, hourly highs from the fill
names = pd.read_csv(S / "coins.csv").query("market=='um'").symbol.tolist()
print("pseudo-events of coins without an hourly row in this store, left out below:", int((~r.coin.isin(names)).sum()), "of", len(r))
r = r[r.coin.isin(names)].copy()
hi, cl = np.load(S / "um_60/high.npy", mmap_mode="r"), np.load(S / "um_60/close.npy", mmap_mode="r")
t0, off = pd.Timestamp("2020-01-01"), 0
up = {k: [] for k in (2, 4, 6)}
FILL = pd.read_parquet(S.parent.parent / "coin_neutral/panel/h00/fill_last.parquet").loc[:"2024-12-31"]
for x in r.itertuples():
    i, a = names.index(x.coin), int((x.day - t0) / pd.Timedelta(hours=1))           # bar a ends at 01:00 of the entry day
    p = cl[i, a]
    bad = not np.isfinite(p) or abs(p / FILL.loc[x.day, x.coin] - 1) > 1e-3                # not the same bar as the panel's fill
    off += bad
    p = np.nan if bad else p
    for k in up:
        up[k].append(np.nanmax(hi[i, a + 1: a + 1 + 24 * k]) / p - 1 if a + 24 * k < hi.shape[1] else np.nan)
for k in up:
    r[f"up{k}"] = up[k]
print("rows whose fill does not match the hourly table", off)
r = r.dropna()
for lo in (-0.1, -0.2, -0.3):
    g = r[r.fall < lo]
    print("fall under", lo, "share of coins that rose 45% inside the window", {k: round(float((g[f"up{k}"] >= 0.45).mean()), 3) for k in up},
          "| lead with forced closing (short -50%, controls held on)", {k: round(float(np.where(g[f"up{k}"] >= .45, -0.5 + (g[k] - g[f"abs{k}"]), g[k]).mean()), 3) for k in up}, "without", {k: round(float(g[k].mean()), 3) for k in up})
# verdicts by the real calendar
e = pd.read_csv(H / "delisting_events.csv")
e = e[e["in"] & (e.notice >= "2025-01-01")]
n, held = e.groupby("batch").size().to_numpy(), e.groupby("batch").days.first().astype(int).to_numpy()
w = np.minimum(0.05 * n, 0.2)
print("mean over notices gives a coin alone in its notice", round(1 / 18, 3), "of the evidence, a coin in a notice of six", round(1 / 18 / 6, 4), "; by money", round(0.05 / w.sum(), 3), round(0.2 / 6 / w.sum(), 4))
rng = np.random.default_rng(1)
pool = {}
for k in (2, 4, 6):
    g = r[r.fall < -0.10]
    v = np.where(g[f"up{k}"] >= .45, -0.5 + (g[k] - g[f"abs{k}"]), g[k])
    pool[k] = v - v.mean()
near = {2: 2, 4: 4, 5: 4, 6: 6}


def run(true, more, day_sd=0.0, draws=20000, extra=0.006):
    out = {"p": 0, "confirmed": 0, "against": 0}
    c = student.ppf(.95, 17)
    owner = np.repeat(np.arange(18), n)
    for _ in range(draws):
        x = np.concatenate([true + more * rng.choice(pool[near[h]], a) + day_sd * rng.standard_normal() for a, h in zip(n, held, strict=True)])
        m = np.bincount(owner, x) / n
        t = m.mean() / (m.std(ddof=1) / 18 ** .5)
        p = t > c
        keep = np.ones(len(x), bool)
        keep[np.argsort(x)[-3:]] = False
        cnt = np.bincount(owner[keep], minlength=18)
        wo = (np.bincount(owner[keep], x[keep], 18)[cnt > 0] / cnt[cnt > 0]).mean()
        out["p"] += p
        out["confirmed"] += p and wo > 0 and np.delete(m, m.argmax()).mean() > 0 and m.mean() > extra
        out["against"] += m.mean() <= 0
    return {k: round(v / draws, 3) for k, v in out.items()}


for more in (1.0, 1.5):
    for sd in (0.0, 0.05):
        print("spread x", more, "common shock of a notice", sd, {mu: run(mu, more, sd, 4000 if mu else 20000) for mu in (0, 0.03, 0.055, 0.10, 0.13)})
