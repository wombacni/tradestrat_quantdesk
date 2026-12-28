# ruff: noqa: E501
"""Skeptic, result of step 1 of cr_fall_goes_on. The frozen program is used read-only to rebuild its run (2022 to 2024); every cut printed here is made AFTER the result was
seen and is listed in the note. No new rule, no other years."""
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "falls"))
import build  # noqa: E402
import report  # noqa: E402

M = build.load(*build.STEPS["step1"]["tables"])
P = report.Period(M, "2022-01-01", "2024-12-31", "2024-12-31")
R, x, c = P.main, P.x, P.main.cases
old = pd.read_parquet(build.home() / "step1_daily.parquet")
print("1. rebuilt run equals the saved one:", bool(np.allclose(old.main.to_numpy(), x)), "| sum by year", {int(y): round(100 * x[R.days.year == y].sum(), 1) for y in (2022, 2023, 2024)})
yr = R.days.year
A = lambda v: f"{100 * v.sum():+.1f}% (error {100 * report.error(v) * len(v):.1f})"  # noqa: E731
five = c.base.isin(report.FIVE).to_numpy(bool)
sh, lo = R.money(legs=(0,)).mean(axis=1), R.money(legs=(1,)).mean(axis=1)
sh5, x5 = R.money(legs=(0,), keep=~five).mean(axis=1), R.money(keep=~five).mean(axis=1)
print("2. sum of a year:  pair | pair without the five | short leg | short leg without the five | five matched coins")
for y in (2022, 2023, 2024):
    k = yr == y
    print("  ", y, A(x[k]), "|", A(x5[k]), "|", A(sh[k]), "|", A(sh5[k]), "|", A(lo[k]))
d = x[yr != 2024].mean() - x[yr == 2024].mean()
print("   2024 against 2022 and 2023: difference", round(100 * d * 365, 1), "points a year, error", round(100 * 365 * (report.error(x[yr != 2024]) ** 2 + report.error(x[yr == 2024]) ** 2) ** .5, 1))
net, g = R.by_case(), R.by_case(costs=False, funding=False)
t = c.assign(net=net, gross=g, one=P.one, fallno=P.fall, year=c.day.dt.year)
f = t.groupby("fallno").agg(coin=("coin", "first"), day=("day", "min"), n=("net", "size"), net=("net", "mean"), gross=("gross", "mean"), money=("net", "sum"), five=("base", lambda b: b.isin(report.FIVE).any()))
f["year"], f["money"] = f.day.dt.year, f.money * .1 / 18 * 100
print("3. an entry and a fall: mean net of the", len(t), "entries", round(100 * net.mean(), 2), "| without the three best cases", round(100 * net[~np.isin(P.one, P.best_cases())].mean(), 2), "| without the five", round(100 * net[~five].mean(), 2), "| mean of the", len(f), "falls, net", round(100 * f.net.mean(), 2), "gross", round(100 * f.gross.mean(), 2), "| falls without the five, gross", round(100 * f[~f.five].gross.mean(), 2))
f["size"] = pd.cut(f.n, [0, 3, 9, 30])
print("   falls by number of entries:", {str(k): (len(v), "gross", round(100 * v.gross.mean(), 1), "money", round(v.money.sum(), 1)) for k, v in f.groupby("size", observed=True)}, "| without the five:", {str(k): (len(v), round(100 * v.gross.mean(), 1), round(v.money.sum(), 1)) for k, v in f[~f.five].groupby("size", observed=True)})
print("   falls by year, gross mean, middle:", {int(y): (len(v), round(100 * v.gross.mean(), 1), round(100 * v.gross.median(), 1)) for y, v in f.groupby("year")}, "without the five 2022", round(100 * f[(f.year == 2022) & ~f.five].gross.mean(), 1))
G = lambda keep: (R.money(keep=keep).sum(axis=0) > 0)  # noqa: E731
g18 = R.money()
print("4. settings above zero of 18: all", int((g18.sum(axis=0) > 0).sum()), "| without the five", int(G(~five).sum()), "| without the three best cases", int(G(~np.isin(P.one, P.best_cases())).sum()), "| 2024", int((g18[yr == 2024].sum(axis=0) > 0).sum()), "| 2022 without the five", int((R.money(keep=~five)[yr == 2022].sum(axis=0) > 0).sum()), "| 2023", int((g18[yr == 2023].sum(axis=0) > 0).sum()),
      "| mean correlation of two settings", round((np.corrcoef(g18.T).sum() - 18) / 306, 2))
print("5. stops, share of entries by year", t.assign(s=t.why == "stop").groupby("year").s.mean().round(2).to_dict(), "| mean net of a stopped entry", t[t.why == "stop"].groupby("year").net.mean().round(3).to_dict(), "of one that was not", t[t.why != "stop"].groupby("year").net.mean().round(3).to_dict())
print("   ends of the tables and of contracts: money, share of the account in %", {w: round(100 * t[t.why == w].net.sum() * .1 / 18, 2) for w in ("contract ended", "end of the tables")}, "of 2024 alone", {w: round(100 * t[(t.why == w) & (t.year == 2024)].net.sum() * .1 / 18, 2) for w in ("contract ended", "end of the tables")})
n = pd.read_csv(Path(__file__).resolve().parents[1] / "delisting_notices.csv")
n = n[(n.kind == "delisting") & n.notice_utc.notna()]
when = {r.coin: pd.Timestamp(r.notice_utc).normalize() for r in n.itertuples()}
f["base"] = [t.base[t.fallno == k].iloc[0] for k in f.index]
f["notice"] = [b in when and pd.Timedelta(0) < q - when[b] <= pd.Timedelta(days=5) for b, q in zip(f.base, f.day, strict=True)]
print("6. falls within five days after a delisting notice:", f[f.notice][["coin", "day", "n", "money"]].round(2).to_string(index=False).replace("\n", "; "), "| sum by year", f[f.notice].groupby("year").money.sum().round(2).to_dict())
print("7. largest losses and gains of 2024 by fall:", f[f.year == 2024].sort_values("money")[["coin", "money"]].round(2).head(8).to_numpy().tolist(), f[f.year == 2024].sort_values("money")[["coin", "money"]].round(2).tail(5).to_numpy().tolist())
f.to_pickle(Path(os.environ["TMPDIR"]) / "falls.pkl")
# by hand, from the desk's older hourly table: entry, first hour 20% above, end
S = Path(os.environ["QUANTDESK_STORE"]) / "nl_results/crypto_base/dev"
nm = pd.read_csv(S / "coins.csv", keep_default_na=False).query("market=='um'").reset_index(drop=True)
hi, cl, tr = (np.load(S / f"um_60/{k}.npy", mmap_mode="r") for k in ("high", "close", "trades"))
print("8. by hand from the desk's hourly table, setting (2 or 3 days, 20%, held 4)")
for coin in ("BLZUSDT", "BONDUSDT", "XMRUSDT", "BNXUSDT#2", "REEFUSDT", "FRONTUSDT", "LUNAUSDT", "ANCUSDT", "FTTUSDT", "PEOPLEUSDT", "TRBUSDT"):
    q = t[(t.coin == coin) & (t.hold == 4)].copy()
    q = q[q.fallno == q.groupby("fallno").net.sum().abs().idxmax()].iloc[[0]]
    for r in q.itertuples():
        a = int((r.day - pd.Timestamp("2020-01-01")) / pd.Timedelta(hours=1))
        at = [i for i in range(len(nm)) if nm.symbol[i] == coin.split("#")[0] and tr[i, a] > 0]
        i = at[0]
        E = cl[i, a]
        H = np.where(tr[i, a + 1: a + 97] > 0, hi[i, a + 1: a + 97], np.nan) / E - 1
        k = np.flatnonzero(H >= .2)
        live = np.flatnonzero(tr[i, a: a + 97] > 0)
        back = cl[i, a - 1] / cl[i, a - 1 - 24 * r.n] - 1
        print("  ", coin, r.day.date(), (r.n, r.depth, r.hold), "own move over the fall", f"{back:+.0%}", "| program:", r.why, f"paid {r.paid:+.1%}", f"days {r._17:.1f}" if hasattr(r, "_17") else "", "| by hand:", f"first hour at +20% is hour {k[0] + 1}, its high {H[k[0]]:+.1%}" if len(k) else f"never +20%, last trade after {live[-1]} hours at {cl[i, a + live[-1]] / E - 1:+.1%}")
