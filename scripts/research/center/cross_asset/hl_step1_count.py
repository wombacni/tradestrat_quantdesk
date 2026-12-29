# ruff: noqa: E501
"""Step 1 of `ca_hl_accounts`: who is there, who stays, how concentrated. Counts and sizes only, no gain, no return.

    python hl_step1_count.py <folder of hl_step1_load.py>

Dollar sizes use the median trade price of the same hour in the same files; a holding in a market without a trade in that hour has no size.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

F = Path(sys.argv[1])
PAIRS = [("2025-12-15", "2026-01-15"), ("2026-06-15", "2026-07-15"), ("2026-11-15", "2026-12-15")]
LATER = {"2025-08-15": "2025-09-15"} | dict(PAIRS)


def kind(c):
    return c.map(dict((x, "spot" if x[0] == "@" or "/" in x else "outcome" if x[0] == "#" else "hip3" if ":" in x else "perp") for x in c.unique()))


def pct(x):
    return round(100 * float(x), 1)


print("== Accounts that trade in an hour, and those of them that trade in the same hour a month later")
for d, late in LATER.items():
    for h in ("08", "20"):
        t = pd.read_parquet(F / f"f_{d}_{h}.pq")
        t = t[kind(t.coin).isin(["perp", "hip3"])]
        n = t.groupby("user").size()
        u = set(pd.read_parquet(F / f"u_{late}_{h}.pq").user)
        busy = n[n >= 20].index
        print(d, h, "accounts", len(n), "again", pct(np.mean([x in u for x in n.index])), "% | with 20 fills or more", len(busy), "again", pct(np.mean([x in u for x in busy])), "%")

for d, late in PAIRS:
    f = pd.read_parquet(F / f"f_{d}_08.pq")
    f["kind"] = kind(f.coin)
    f = f[f.kind.isin(["perp", "hip3"])]
    f["usd"] = f.px * f.sz
    price = f.groupby("coin").px.median()
    h = pd.read_parquet(F / f"h_{d}.pq")
    k = pd.read_parquet(F / f"h_{late}.pq")
    h["kind"] = kind(h.coin)
    h["usd"] = h.szi * h.coin.map(price)
    a = h.groupby("user").agg(gross=("usd", lambda x: x.abs().sum()), n=("coin", "size"), vault=("vault", "any"))
    print(f"\n== Holdings on {d}, 08:00")
    print("accounts", len(a), "| rows without a price", pct(h.usd.isna().mean()), "% | holding 1,000 dollars or more", int((a.gross >= 1e3).sum()), ", 10,000", int((a.gross >= 1e4).sum()), ", 100,000", int((a.gross >= 1e5).sum()), ", a million", int((a.gross >= 1e6).sum()), "| markets an account, median", a.n.median())
    print("all holdings, both sides, million dollars", round(h.usd.abs().sum() / 1e6), "of them coins", pct(h[h.kind == "perp"].usd.abs().sum() / h.usd.abs().sum()), "% | ten largest accounts", pct(a.gross.nlargest(10).sum() / a.gross.sum()), "%, hundred largest", pct(a.gross.nlargest(100).sum() / a.gross.sum()), "%, own vault", pct(a[a.vault].gross.sum() / a.gross.sum()), "%")
    later = set(k.user)
    for lo in (0, 1e3, 1e4, 1e5):
        g = a[a.gross >= lo]
        print("  from", int(lo), "dollars: holds something a month later", pct(np.mean([x in later for x in g.index])), "%", end=";")
    m = h.merge(k[["user", "coin", "szi"]], on=["user", "coin"], how="left", suffixes=("", "_late"))
    big = m[m.usd.abs() >= 1e3]
    print("\n  a holding of 1,000 dollars or more: same market and side a month later", pct((np.sign(big.szi) == np.sign(big.szi_late)).mean()), "%, by money", pct(big.usd.abs()[np.sign(big.szi) == np.sign(big.szi_late)].sum() / big.usd.abs().sum()), "%")
    c = h[(h.kind == "perp") & h.usd.notna()].copy()
    c["abs"] = c.usd.abs()
    q = c.groupby("coin").agg(usd=("abs", "sum"), n=("abs", "size"), n1k=("abs", lambda x: (x >= 1e3).sum()), top=("abs", lambda x: x.max() / x.sum()), top10=("abs", lambda x: x.nlargest(10).sum() / x.sum()))
    q = q[q.usd > 0]
    print("coins with a holder", len(q), "| one side of the money, median coin, dollars", round(q.usd.median() / 2), "| coins with 1 million or more a side", int((q.usd / 2 >= 1e6).sum()), "| holders of 1,000 dollars or more: median coin", q.n1k.median(), ", coins with 50 or more", int((q.n1k >= 50).sum()), "with 20 or more", int((q.n1k >= 20).sum()))
    print("largest holder's share of a coin (half is the most): median", pct(q.top.median()), "% | ten largest", pct(q.top10.median()), "%")
    one = c.groupby(["coin", np.sign(c.szi)])["abs"].agg(lambda x: x.max() / x.sum()).unstack()
    print("largest account on its side: long median", pct(one[1].median()), "%, short median", pct(one[-1].median()), "%; own vault's share of a coin, median", pct(c[c.vault].groupby("coin")["abs"].sum().div(q.usd).fillna(0).median()), "%")

print("\n== Who trades (both hours of a day together)")
for d in LATER:
    t = pd.concat([pd.read_parquet(F / f"f_{d}_{h}.pq") for h in ("08", "20")])
    t["kind"] = kind(t.coin)
    print(d, "money by kind %", (t.assign(usd=t.px * t.sz).groupby("kind").usd.sum() / (t.px * t.sz).sum() * 100).round(1).to_dict(), end=" | ")
    t = t[t.kind.isin(["perp", "hip3"])].copy()
    t["usd"] = t.px * t.sz
    t["rest"] = t.usd.where(~t.crossed, 0)
    u = t.groupby("user").agg(usd=("usd", "sum"), rest=("rest", "sum"), n=("usd", "size"), coins=("coin", "nunique"), buy=("side", lambda x: (x == "B").mean()), vault=("vault", "any"))
    mm = u[(u.n >= 100) & (u.rest / u.usd >= 0.8) & u.buy.between(0.3, 0.7)]
    print("accounts", len(u), "| resting traders on both sides (100 fills, 80% resting)", len(mm), "accounts,", pct(mm.usd.sum() / u.usd.sum()), "% of money | own vault", pct(u[u.vault].usd.sum() / u.usd.sum()), "% | 20 largest", pct(u.usd.nlargest(20).sum() / u.usd.sum()), "%")
    z = t[t.forced & (t.user == t.forced_user)]
    print("   forced closings: fills", len(z), "accounts", z.user.nunique(), "markets", z.coin.nunique(), "share of money", pct(z.usd.sum() / (t.usd.sum() / 2)), "%")

print("\n== What an hourly picture does not see: positions opened and closed again between two pictures")
for d, _late in PAIRS:
    f = pd.read_parquet(F / f"f_{d}_08.pq")
    f = f[kind(f.coin).isin(["perp", "hip3"])].sort_values(["user", "coin", "time"], kind="stable")
    f["usd"] = f.px * f.sz
    f["after"] = f.start_position + np.where(f.side == "B", f.sz, -f.sz)
    g = f.groupby(["user", "coin"]).agg(a=("start_position", "first"), b=("after", "last"), usd=("usd", "sum"))
    unseen = (g.a.abs() < 1e-9) & (g.b.abs() < 1e-9)
    held = pd.read_parquet(F / f"h_{d}.pq").user
    print(d, "account-markets", len(g), "flat before and after", pct(unseen.mean()), "% of them,", pct(g.usd[unseen].sum() / g.usd.sum()), "% of the money traded | holders that trade within the hour", pct(held.drop_duplicates().isin(f.user.unique()).mean()), "%")
