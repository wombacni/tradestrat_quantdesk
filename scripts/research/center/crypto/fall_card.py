# ruff: noqa: E501
"""Figures for the idea card `cr_fall_goes_on`: counts, costs, overlap, chance, power. ``python fall_card.py PLACEBO.pkl``.

Returns are used in ONE place: the cell the skeptic had already looked at (coins without a notice that lost more than 30% against the median coin in two
days, 2022 to 2024, four days on), to show what forced closing and a stop do to it, and how likely such a cell is by chance over his cuts. No return of
2020 and 2021, of another depth, or of any new form. Nothing after 31 December 2024 is opened; 2025 and 2026 are estimated from file names.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path[:0] = [str(ROOT / "scripts/research/neutral")]
from crypto_books import raw_weights, scaled  # noqa: E402
from crypto_signals import load, returns  # noqa: E402

STORE = Path(os.environ["QUANTDESK_STORE"])
DEV = STORE / "nl_results/crypto_base/dev"
END, T0 = "2024-12-31", pd.Timestamp("2020-01-01")
DEPTHS, BACK = (0.2, 0.3, 0.4), (1, 2, 3)


def day_means(x: pd.Series, day: pd.Series, lags: int = 6) -> tuple[float, float, int]:
    """Mean over days and its error, the days' correlation up to six case days kept."""
    v = x.groupby(day).mean().sort_index()
    u = v - v.mean()
    t = (v.index - v.index[0]).days.to_numpy()
    s = sum(float(u.iloc[i] * u.iloc[j]) * max(0.0, 1 - abs(t[i] - t[j]) / lags) for i in range(len(u)) for j in range(max(0, i - lags), min(len(u), i + lags + 1)))
    return float(v.mean()), max(s, 0.0) ** 0.5 / len(v), len(v)


def main() -> None:
    P = load(STORE / "nl_results/coin_neutral/panel/h00", END)
    c, q = P["close"], P["quote"]
    old, med = c.notna().cumsum() >= 60, q.rolling(30, min_periods=25).median()
    base = old & c.notna() & (q > 0)
    base[["BTCUSDT", "ETHUSDT"]] = False
    first = {}
    print("## 1. counts, no return. A case: first day on which the fall against the median coin passes the depth, none for the same coin in the five days before; median traded value of 30 days before the fall at least 1 million")
    for n in BACK:
        ret = np.log(c / c.shift(n))
        rel = np.exp(ret.sub(ret.where(base).median(axis=1), axis=0)) - 1                          # fall against the median coin, as a plain percentage
        can = base & (med.shift(n) >= 1e6)
        for d in DEPTHS:
            hit = can & (rel < -d)
            new = hit & ~(hit.shift(1).rolling(5, min_periods=1).max().fillna(0).astype(bool))
            first[n, d] = new
            y = new.index.year
            print(f"{n} days, {d:.0%}: cases {new.sum(axis=1).groupby(y).sum().astype(int).to_dict()} | separate days {(new.any(axis=1)).groupby(y).sum().astype(int).to_dict()} | coins {int(new.any().sum())} | most on one day {int(new.sum(axis=1).max())}")
    living = (base & (med >= 1e6)).sum(axis=1)
    print("coins that could fall, mean a day", living.groupby(living.index.year).mean().round(0).to_dict())

    z = pd.read_csv(STORE / "ext/crypto_archive/plan/files_A.csv.gz", dtype=str)
    m = z[(z.market == "um") & (z.kind == "metrics") & (z.date.str.len() == 10)]
    n_day = pd.to_datetime(m.date).value_counts().sort_index()
    age = (pd.to_datetime(m.date) - pd.to_datetime(m.groupby("symbol").date.transform("min"))).dt.days
    n_old = pd.to_datetime(m.date[age >= 60]).value_counts().sort_index()
    print("contracts with a positioning file, mean a day", n_day.groupby(n_day.index.year).mean().round(0).to_dict(), "older than 60 days", n_old.groupby(n_old.index.year).mean().round(0).to_dict())
    k = living.loc["2022":"2024"].sum() / n_old.loc["2022":"2024"].sum()
    for (n, d), new in first.items():
        rate = {y: new.loc[y].sum().sum() / living.loc[y].sum() for y in ("2022", "2023", "2024")}
        exp = {y: tuple(int(round(f(list(rate.values())) * k * n_old.loc[y].sum())) for f in (min, np.mean, max)) for y in ("2025", "2026")}
        print(f"   estimate {n} days {d:.0%}: cases at the lowest, mean, highest yearly rate of 2022 to 2024: {exp}")

    print("\n## 2. what it costs on such days")
    names = pd.read_csv(DEV / "coins.csv").query("market=='um'").symbol.tolist()
    H = {x: np.load(DEV / f"um_60/{x}.npy", mmap_mode="r") for x in ("hs", "funding", "quote", "close")}
    for d in DEPTHS:
        new = first[2, d]
        rows, left = [], 0
        for t, s in new.stack()[lambda v: v].index:
            a = int((t - T0) / pd.Timedelta(hours=1))
            at = [i for i, n in enumerate(names) if n == s.split("#")[0] and a < H["close"].shape[1] and np.isfinite(H["close"][i, a])]
            if not at or t > pd.Timestamp("2024-12-24"):
                left += 1
                continue
            i = at[0]
            f = np.nan_to_num(H["funding"][i, a + 1 : a + 97])
            rows.append({"day": t, "coin": s, "spread": H["hs"][i, a] * 1e4, "calm": np.nanmedian(H["hs"][i, max(a - 40 * 24, 0) : a - 10 * 24]) * 1e4, "hour": H["quote"][i, a], "funding": f.sum(), "worst": f.min()})
        r = pd.DataFrame(rows)
        print(f"2 days {d:.0%}: cases {len(r)} (left out {left}: last week of 2024 or no bar) | half-spread at the fill, bp: median {r.spread.median():.1f}, nine tenths below {r.spread.quantile(.9):.1f}, most {r.spread.max():.0f}; same coins 10 to 40 days before {r.calm.median():.1f} | traded in the hour of the fill, median {r.hour.median() / 1e6:.2f} million, "
              f"tenth {r.hour.quantile(.1) / 1e6:.2f} | funding a short gets (+) or pays (-) over four days: mean {r.funding.mean():+.2%}, median {r.funding.median():+.2%}, worst tenth below {r.funding.quantile(.1):+.2%}, worst {r.funding.min():+.1%}")
        print("     funding by year", r.funding.groupby(r.day.dt.year).mean().round(4).to_dict())
        near = []
        for x in r[r.day >= "2023"].itertuples():
            sym, day = x.coin.split("#")[0], x.day.strftime("%Y-%m-%d")
            for g in [STORE / f"ext/crypto_archive/reduced/data/futures/um/daily/bookDepth/{sym}/{sym}-bookDepth-{day}.parquet"]:
                if g.exists():
                    b = pd.read_parquet(g)
                    b = b[(b.bar_end > x.day) & (b.bar_end <= x.day + pd.Timedelta(hours=2)) & (b.percentage == -1)]
                    if len(b):
                        near.append(b.notional.median())
        if near:
            print(f"     book within 1% on the bid side in the two hours after the decision (2023 and 2024, drawn coins): {len(near)} cases, median {np.median(near) / 1e3:.0f} thousand dollars, least {np.min(near) / 1e3:.0f}")

    print("\n## 2b. who is on the other side: positions of other people around a case, no price")
    ls, oi, buy = np.log(P["ls_all"]), np.log(P["oi"].where(P["oi"] > 0)), 2 * P["buy"] / q.where(q > 0) - 1
    for d in (0.2, 0.3):
        s = [(t, k6) for t, k6 in first[2, d].stack()[lambda v: v].index if pd.Timestamp("2022-01-01") <= t <= pd.Timestamp("2024-12-26")]
        for nm, x in (("accounts long to short, log change", ls), ("open interest in coins, log change", oi)):
            y = [v.sub(v.median(axis=1), axis=0) for v in (x.diff(2), x.shift(-4) - x)]
            a0, a4 = (pd.Series([v.at[t, k6] if k6 in v else np.nan for t, k6 in s]).dropna() for v in y)
            print(f"2 days {d:.0%}: {nm} against the median coin, during the two days of the fall: median {a0.median():+.2f}, up in {np.mean(a0 > 0):.0%} of {len(a0)}; over the four days after: median {a4.median():+.2f}, up in {np.mean(a4 > 0):.0%}")
        b0 = pd.Series([buy.at[t, k6] - buy.loc[t].median() for t, k6 in s]).dropna()
        print(f"2 days {d:.0%}: buyers less sellers at the market on the day of the fall, share of volume against the median coin: median {b0.median():+.3f}")

    print("\n## 3. overlap with the trend book, from positions alone (one part, 00:00)")
    R = returns(P)
    w = raw_weights(P)[0]["trend"]
    h = scaled(w, P, R)
    for d in DEPTHS:
        got = [(h.at[t, s], h.loc[t].abs().sum()) for t, s in first[2, d].stack()[lambda v: v].index if t >= pd.Timestamp("2021-03-01")]
        x = np.array([g[0] for g in got])
        print(f"2 days {d:.0%}: cases {len(x)}, not in the trend book's 60 coins or flat {np.mean(x == 0):.0%}, short there {np.mean(x < 0):.0%}, long there {np.mean(x > 0):.0%}, size where short, median {np.median(-x[x < 0]):.2%} of the money (this card plans several percent)")

    print("\n## 4. the seen cell: more than 30% in two days, no notice, 2022 to 2024, four days on")
    r = pd.read_pickle(sys.argv[1])
    deep = r[r.fall < -0.3].copy()                                                                 # the skeptic's cut: log fall; second lives of a symbol (#2) kept
    fine = json.loads((DEV / "um_5/done.json").read_text())["names"]
    F = {x: np.load(DEV / f"um_5/{x}.npy", mmap_mode="r") for x in ("high", "close")}
    out = []
    for x in deep.itertuples():
        a = int((x.day - T0) / pd.Timedelta(minutes=5)) + 11                                       # bar a ends at 01:00
        at = [i for i, n in enumerate(fine) if n.split("/")[0] == x.coin.split("#")[0] and np.isfinite(F["close"][i, a])]
        if not at:
            print("   no 5-minute bar at the fill, left out:", x.coin, x.day.date())
            continue
        i = at[0]
        p = F["close"][i, a]
        hi, cl = np.array(F["high"][i, a + 1 : a + 1 + 96 * 12]) / p - 1, np.array(F["close"][i, a + 1 : a + 1 + 96 * 12]) / p - 1
        row = {"day": x.day, "coin": x.coin}
        row["short"] = -cl[np.isfinite(cl)][-1]
        row["up"] = np.nanmax(hi)
        for s in (0.2, 0.3, 0.45):
            k2 = np.flatnonzero(hi >= s)
            if len(k2):
                j = k2[0]
                nxt = cl[j + 1 : j + 13]
                nxt = nxt[np.isfinite(nxt)][:1]
                row[f"stop {s:.0%}"] = -max(hi[j], nxt[0] if len(nxt) else hi[j])                  # the worse of the bar's high and the next bar's close
                row[f"closed {s:.0%}"] = True
            else:
                row[f"stop {s:.0%}"], row[f"closed {s:.0%}"] = row["short"], False
        out.append(row)
    o = pd.DataFrame(out).merge(deep[["day", "coin", 4, "abs4"]], on=["day", "coin"])
    o["hedge"] = o[4] - o.abs4                                                                     # what the five matched coins made
    five = o.coin.str.contains("LUNA|FTT|SRM|ANC|RAY")
    for nm, g in (("all", o), ("without LUNA, FTT, SRM, ANC, RAY", o[~five])):
        say = {"held four days": g[4], "forced closing at +45%, margin lost": g.hedge + np.where(g["closed 45%"], -0.5, g.short)}
        say |= {f"stop at +{s:.0%}, filled at the worse price": g.hedge + g[f"stop {s:.0%}"] for s in (0.2, 0.3)}
        print(nm, "| cases", len(g), "days", g.day.nunique(), "| rose by 20, 30, 45% inside:", [round(float((g.up >= s).mean()), 2) for s in (0.2, 0.3, 0.45)], "| largest rise", round(g.up.max(), 2))
        for k3, v in say.items():
            a1, e1, nd = day_means(v, g.day)
            print(f"   {k3}: mean of days {a1:+.1%} (error {e1:.1%}), median case {v.median():+.1%}, gains in {np.mean(v > 0):.0%}, worst case {v.min():+.0%}, deviation {v.std():.0%}, without the three best cases {v.sort_values().iloc[:-3].mean():+.1%}")

    print("\n## 5. chance over the cuts already made (signs turned at random by fortnight, 4,000 times; deviations, fat tails and overlaps kept)")
    bands = [(-9, -0.3), (-0.3, -0.2), (-0.2, -0.15), (-0.15, -0.10), (-0.10, -0.08), (-9, -0.10), (-9, -0.15), (-9, -0.2)]
    lucky = ~r.coin.str.contains("LUNA|FTT|SRM|ANC|RAY")
    sel = [((r.fall > a) & (r.fall <= b), f"{a} {b}") for a, b in bands] + [((r.fall < -0.3) & lucky, "deep, five out"), ((r.fall < -0.3) & (r.day >= "2023"), "deep, 2023 on"), ((r.fall < -0.2) & lucky, "20%, five out")]
    block = ((r.day - r.day.min()).dt.days // 14).to_numpy()
    cells, seen = [], {}
    for s, nm in sel:
        for k4 in (2, 4, 6):
            g = r[s].groupby([block[s.to_numpy()], "day"])[k4].mean()
            b = g.groupby(level=0).sum()
            cells.append((b.index.to_numpy(), b.to_numpy()))
            seen[nm, k4] = float(b.sum() / np.sqrt((b**2).sum()))
    rng = np.random.default_rng(4)
    top = [max(float((b * s[i]).sum() / np.sqrt((b**2).sum())) for i, b in cells) for s in rng.choice([-1, 1], (4000, block.max() + 1))]
    print("block t of the cells", {k5: round(v, 1) for k5, v in seen.items() if k5[1] == 4}, "| best of all", round(max(seen.values()), 1), "| chance of a best cell at least so good", round(float(np.mean(np.array(top) >= max(seen.values()))), 3),
          "| of one at least as good as the deep cell without the five", round(float(np.mean(np.array(top) >= seen["deep, five out", 4])), 3), "| that cell alone", round(float(np.mean([float((cells[8 * 3 + 1][1] * s[cells[8 * 3 + 1][0]]).sum() / np.sqrt((cells[8 * 3 + 1][1] ** 2).sum())) >= seen["deep, five out", 4] for s in rng.choice([-1, 1], (4000, block.max() + 1))])), 3))


if __name__ == "__main__":
    main()
