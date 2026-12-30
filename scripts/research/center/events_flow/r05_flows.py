# ruff: noqa: E501
"""events_flow-r05, step 2: what do deposits of tokens at exchanges look like on 24 blocks of four days in a row (2021 to 2024)?
Counts and sizes against the trade, the book and the price of the SAME and of PAST days. No price after the day of a deposit is read (function `market` cuts it off).

A deposit counts on the day it reaches a known exchange wallet. Everything about addresses is judged on the block up to the end of that day, except the question
whether the money leaves again, which looks two days ahead on the chain and could not be used by a rule.
  A sends to an exchange wallet. If at least 90% of all A has sent went to one exchange, A is a deposit address and those who filled it on this or the day before are the origins;
  what nobody is seen to have filled in is `unseen`. Else A itself is the origin (`direct`).
Kinds of origin: exchange | hub (100 or more partners: pools, routers, unlabelled collectors) | two-way (got from exchanges at least a quarter of what it sent there) | mint | one-way."""
import os
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from r05_count import daily, eligible, homes  # noqa: E402
from r05_load import OUT, contracts  # noqa: E402

pd.set_option("display.width", 220)
ZERO = "00" * 20
DAYS = os.environ.get("EF_DAYS", "drawn_days.txt")  # judged_days.txt: the 12 blocks complete at the clock
STORE = Path(os.environ["QUANTDESK_STORE"])
KINDS = ["exchange", "hub", "two-way", "mint", "one-way", "unseen"]


def wallets() -> dict[str, str]:
    w = pd.read_csv(OUT / "exchange_wallets.csv")
    return dict(zip(w.address.str.lower().str[-40:], w.exchange, strict=True))


def block(days: list[str], c: pd.DataFrame) -> pd.DataFrame:
    x = []
    for n, d in enumerate(days):
        t = pd.read_parquet(OUT / "days" / f"{d}.parquet")
        for k in ("token", "from", "to"):
            u = t[k].astype("category")
            t[k] = u.cat.rename_categories([b.hex() for b in u.cat.categories]).astype(str)
        month = d[:7]
        m = c[(c["from"].isna() | (c["from"] <= month)) & (c["to"].isna() | (c["to"] >= month))]
        t["coin"] = t.token.map(dict(zip(m.contract.str[-40:], m.symbol, strict=True)))
        t["amount"] = t.value / 10.0 ** t.token.map(dict(zip(m.contract.str[-40:], m.decimals, strict=True)))
        x.append(t.dropna(subset=["coin"]).assign(n=n))
    x = pd.concat(x, ignore_index=True)
    return x[(x.amount > 0) & (x["from"] != x["to"])]


def deposits(x: pd.DataFrame, X: dict[str, str], n: int) -> pd.DataFrame:
    """Rows (coin, origin, kind, route, amount) of day n of a block."""
    h = x[x.n <= n]
    xf, xt = h["from"].map(X), h["to"].map(X)
    cross = h[xt.notna() & xf.notna() & (xt != xf) & (h.n == n)]
    into = h[xt.notna() & xf.isna()].assign(ex=xt)
    sent = h.groupby(["from", "coin"]).amount.sum()
    toex = into.groupby(["from", "coin"]).amount.sum()
    share = (toex / sent.reindex(toex.index))
    single = into.groupby("from").ex.nunique()
    home = into.groupby("from").ex.first()
    partners = pd.concat([h[["from", "to"]].set_axis(["a", "b"], axis=1), h[["to", "from"]].set_axis(["a", "b"], axis=1)]).drop_duplicates().groupby("a").size()
    hub = set(partners.index[partners >= 100])
    got = h[xf.notna() & xt.isna()].groupby(["to", "coin"]).amount.sum()
    now = into[into.n == n].groupby(["from", "coin"]).amount.sum()
    near = h[(h.n >= n - 1) & h.to.isin(set(now.index.get_level_values(0)))]
    fill = {k: g for k, g in near.groupby(["to", "coin"]).agg(list)[["from", "amount"]].apply(lambda r: list(zip(r["from"], r["amount"], strict=True)), axis=1).items()} if len(near) else {}
    rows = [(r.coin, r["from"], "exchange", "between exchanges", r.amount) for _, r in cross.iterrows()]
    base = []
    for (a, coin), q in now.items():
        if share.get((a, coin), 0) >= .9 and single.get(a, 9) == 1 and a not in hub:
            f = defaultdict(float)
            for s, v in fill.get((a, coin), []):
                f[s] += v
            tot = sum(f.values())
            k = min(1.0, q / tot) if tot else 0
            base += [(coin, s, "", "deposit address", v * k) for s, v in f.items() if X.get(s) != home[a]]  # an exchange filling its own is no deposit
            if q - tot * k > .001 * q:
                base.append((coin, a, "unseen", "deposit address", q - tot * k))
        else:
            base.append((coin, a, "", "direct", q))
    given = defaultdict(float)
    for coin, s, _, _, v in base:
        given[(s, coin)] += v
    for coin, s, kind, route, v in base:
        if not kind:
            kind = "exchange" if s in X else "mint" if s == ZERO else "hub" if s in hub else "two-way" if got.get((s, coin), 0) >= .25 * given[(s, coin)] else "one-way"
        rows.append((coin, s, kind, route, v))
    d = pd.DataFrame(rows, columns=["coin", "who", "kind", "route", "amount"])
    # does it leave again, to the same origin, within the days still in the block?
    later = x[(x.n > n) & x["from"].isin(X)].groupby(["to", "coin"]).amount.sum()
    d["back"] = [later.get((w, k), 0) for w, k in zip(d.who, d.coin, strict=True)]
    return d.groupby(["coin", "who", "kind", "route"], as_index=False).agg(amount=("amount", "sum"), back=("back", "first"))


def market():
    """By (day, symbol): price at the day's end, trade of the day, 30-day middle, returns of the day and the seven before, swing to the day before. Row label = the day itself."""
    coins, dq, px, _, _ = daily()
    sym = coins.symbol.to_numpy()
    med, ok = eligible(dq, px, 10e6)
    ab = coins.symbol.map(homes()).isin(["A Ethereum", "B several chains"]).to_numpy()
    ok = ok & ab
    lr = np.log(px / px.shift(1))
    out = {"px": px, "trade": dq, "med": med, "ok": ok.reindex(px.index, fill_value=False), "ret": lr, "past": np.log(px.shift(1) / px.shift(8)), "sd": lr.shift(1).rolling(30, min_periods=20).std()}
    for k, v in out.items():
        v = v.copy()
        v.index = v.index - pd.Timedelta(days=1)
        v.columns = sym
        out[k] = v.loc[:, ~v.columns.duplicated(keep="first")]
    return out


def bid(symbol: str, day: str) -> float:
    p = STORE / f"ext/crypto_archive/reduced/data/futures/um/daily/bookDepth/{symbol}/{symbol}-bookDepth-{day}.parquet"
    if not p.exists():
        return np.nan
    t = pd.read_parquet(p, columns=["percentage", "notional"])
    return float(t.notional[t.percentage == -1.0].median())


def build() -> pd.DataFrame:
    days = (OUT / DAYS).read_text().split()
    c, X, M = contracts(), wallets(), market()
    mult = {s: 1_000_000 if s.startswith("1000000") else 1000 if s.startswith("1000") else 1 for s in c.symbol}
    rows, cover = [], []
    for b in range(0, len(days), 4):
        x = block(days[b:b + 4], c)
        cover.append((days[b], x.coin.nunique(), len(x)))
        for n in (1, 2):
            day = pd.Timestamp(days[b + n])
            d = deposits(x, X, n)
            d = d[d.coin.isin(M["px"].columns)]
            d["ok"] = [bool(M["ok"].at[day, s]) for s in d.coin]
            d = d[d.ok].drop(columns="ok")
            for k in ("px", "trade", "med", "ret", "past", "sd"):
                d[k] = [M[k].at[day, s] for s in d.coin]
            d["usd"] = d.amount * d.px / d.coin.map(mult)
            d["day"], d["n"], d["list"] = day, n, int(M["ok"].loc[day].sum())
            z = {s: bid(s, str(day.date())) for s in d.coin.unique()} if day.year >= 2023 else {}
            d["bid"] = d.coin.map(z)
            rows.append(d)
        print(days[b], len(x), "rows,", x.coin.nunique(), "coins", flush=True)
    d = pd.concat(rows, ignore_index=True)
    d.to_parquet(OUT / f"step2_{DAYS[:6]}.parquet")
    return d


def rank_r2(g: pd.DataFrame) -> float:
    r = g.rank(pct=True)
    A = np.column_stack([np.ones(len(r)), r.drop(columns="y").to_numpy()])
    y = r.y.to_numpy()
    e = y - A @ np.linalg.lstsq(A, y, rcond=None)[0]
    n, k = A.shape
    return 1 - (e @ e / (n - k)) / y.var(ddof=1)


def tables(d: pd.DataFrame) -> None:
    y = d.day.dt.year
    d["again"] = d.back >= .5 * d.amount
    print("days judged:", d.day.nunique(), "| liquid coins on the list, mean by year:", d.groupby("day").list.first().groupby(lambda t: t.year).mean().round(0).to_dict())
    print("coins a day with any deposit:", d.groupby(["day"]).coin.nunique().groupby(lambda t: t.year).mean().round(0).to_dict())
    print("\n2. The money that reaches exchanges, % of dollars by kind and year (moves inside one exchange left out)")
    print((d.pivot_table(index="kind", columns=y, values="usd", aggfunc="sum").reindex(KINDS).pipe(lambda t: t / t.sum()) * 100).round(1).assign(all=(d.groupby("kind").usd.sum() / d.usd.sum() * 100).round(1)).to_string())
    print("the same with every coin counted once (mean over coins of its own shares):", (d.pivot_table(index="coin", columns="kind", values="usd", aggfunc="sum").fillna(0).pipe(lambda t: t.div(t.sum(axis=1), axis=0)).mean() * 100).round(1).to_dict())
    print("one-way money by route, %:", (d[d.kind == "one-way"].groupby("route").usd.sum() / d[d.kind == "one-way"].usd.sum() * 100).round(1).to_dict())
    f = d[d.n == 1]
    o = f[f.kind == "one-way"]
    a = o[o.again].usd.sum()
    no = f[f.kind.isin(["exchange", "two-way"])].usd.sum() + a
    print(f"days with two more days behind them: one-way money that leaves again to the same sender {a / o.usd.sum():.1%}; no sale in sight {no / f.usd.sum():.1%}; with hubs, mint and unseen also not told apart {1 - (o.usd.sum() - a) / f.usd.sum():.1%}")

    h = homes()
    w = d.assign(home=d.coin.map(h)).groupby(["day", "coin", "home"], as_index=False).agg(usd=("usd", "sum"), trade=("trade", "first"))
    w["x"] = w.usd / w.trade
    print("beside it, what Ethereum still sees: all deposits of a coin and day over its trade, middle, by home and year, %:\n" + (w.groupby(["home", w.day.dt.year]).x.median().unstack() * 100).round(2).to_string())
    v = f.assign(bad=f.kind.isin(["exchange", "two-way"]) | ((f.kind == "one-way") & f.again))
    print("no sale in sight by year, %:", (v[v.bad].groupby(v.day.dt.year).usd.sum() / v.groupby(v.day.dt.year).usd.sum() * 100).round(1).to_dict())

    one = d[(d.kind == "one-way")].groupby(["day", "coin", "who", "n"], as_index=False).agg(usd=("usd", "sum"), trade=("trade", "first"), bid=("bid", "first"), sd=("sd", "first"), ret=("ret", "first"), past=("past", "first"), med=("med", "first"), route=("route", "first"), again=("again", "max"))
    one["part"] = one.usd / one.trade
    nd = d.groupby(d.day.dt.year).day.nunique()
    print("\n1. Large deposits by one one-way sender, cases a week (days drawn x 7)")
    big = {"5% of the trade": one.part >= .05, "10% of the trade": one.part >= .1, "20% of the trade": one.part >= .2, "more than the bids within 1%": one.usd > one.bid, "HEADLINE 10% or bids": (one.part >= .1) | (one.usd > one.bid)}
    print(pd.DataFrame({k: (one[m].groupby(one.day.dt.year).size() / nd * 7).round(1) for k, m in big.items()}).T.fillna(0).to_string())
    L = one[big["HEADLINE 10% or bids"]].copy()
    print("by route:", L.route.value_counts().to_dict(), "| coins:", L.coin.nunique(), "| most from one coin:", L.coin.value_counts().head(5).to_dict(), "| same sender twice or more:", int((L.groupby("who").size() > 1).sum()))
    s3 = d[d.kind == "one-way"].groupby(["day", "coin"]).who.nunique()
    c3 = (s3 >= 3).groupby("day").sum()
    print("coins a day with three or more one-way senders, by year:", c3.groupby(c3.index.year).mean().round(0).to_dict(), "| least:", int(c3.min()))
    s2 = d[(d.kind == "one-way")].assign(b=d.day - pd.to_timedelta(d.n, unit="D")).groupby(["b", "coin"]).who.nunique()
    c2 = (s2 >= 3).groupby("b").sum()
    print("the same over two days together:", c2.groupby(c2.index.year).mean().round(0).to_dict())

    print("\n3. What the same day and the past explain of the reading (one-way dollars over the 30-day middle trade), ranks across coins")
    g = d[d.kind == "one-way"].groupby(["day", "coin"], as_index=False).agg(usd=("usd", "sum"), trade=("trade", "first"), med=("med", "first"), ret=("ret", "first"), past=("past", "first"), sd=("sd", "first"))
    g["y"], g["busy"], g["abs"] = g.usd / g.med, g.trade / g.med, g.ret.abs()
    r2, sp = [], []
    for _, q in g.groupby("day"):
        q = q.replace([np.inf, -np.inf], np.nan).dropna()
        if len(q) >= 25:
            r2.append(rank_r2(q[["y", "ret", "abs", "busy", "past", "med", "sd"]]))
            sp.append(q[["y", "ret", "abs", "busy", "past", "med", "sd"]].corr("spearman")["y"].drop("y"))
    sp = pd.DataFrame(sp)
    print("days:", len(r2), "| explained, adjusted, mean and middle:", round(float(np.mean(r2)), 2), round(float(np.median(r2)), 2), "| rank correlation, mean (t over days):", {k: f"{sp[k].mean():.2f} ({sp[k].mean() / sp[k].std() * np.sqrt(len(sp)):.1f})" for k in sp})

    print("\n4. Ceiling of the move: 1.0 x daily swing x root(deposit / trade of the day)")
    for name, q in (("large", L), ("large, from 2022", L[L.day.dt.year >= 2022]), ("large, through deposit addresses", L[L.route == "deposit address"])):
        ceil = q.sd * np.sqrt(q.part)
        print(f"  {name}: {len(q)} cases, middle block {q.usd.median():,.0f} dollars, {q.part.median():.1%} of the trade, {(q.usd / q.bid).median():.1f} times the bids within 1%, swing {q.sd.median():.1%} | ceiling: quarter, middle, upper quarter {ceil.quantile(.25):.2%} {ceil.median():.2%} {ceil.quantile(.75):.2%}, mean {ceil.mean():.2%} | half sold before: middle {ceil.median() * (1 - .5 ** .5):.2%}")
    t = g.assign(x=g.usd / g.trade)
    t["fifth"] = t.groupby("day").y.transform(lambda s: pd.qcut(s.rank(method="first"), 5, labels=False))
    t["ceil"] = t.sd * np.sqrt(t.x)
    print("  ranked: middle ceiling by fifth of the reading, all one-way deposits of the day as one block:", {int(k) + 1: f"{v:.2%}" for k, v in t.groupby("fifth").ceil.median().items()}, "| middle share of trade:", {int(k) + 1: f"{v:.2%}" for k, v in t.groupby("fifth").x.median().items()})
    print("  same day of the large deposits: middle return of the coin", f"{L.ret.median():.2%}", "| seven days before", f"{L.past.median():.2%}", "| all coins with deposits, same days:", f"{g.ret.median():.2%}", f"{g.past.median():.2%}")


def complete() -> None:
    """Number of transfers a day against Coin Metrics' own count (another node, another program)."""
    days = (OUT / DAYS).read_text().split()
    cm = pd.read_parquet(STORE / "ext/cr_coinmetrics/daily.parquet")
    tcol = [c for c in cm.columns if c.lower() in ("time", "date", "day")][0]
    cm[tcol] = pd.to_datetime(cm[tcol]).dt.tz_localize(None).dt.normalize()
    t = pd.read_csv(STORE / "ext/cr_coinmetrics/ticker_map.csv").set_index("symbol").asset
    c = contracts()
    c = c[c["from"].isna() & c["to"].isna()]
    c["asset"] = c.symbol.map(t)
    one = cm.pivot_table(index=tcol, columns="asset", values="TxTfrCnt")
    r = []
    for d in days:
        n = pd.read_parquet(OUT / "days" / f"{d}.parquet", columns=["token"]).token.map(lambda b: b.hex()).value_counts()
        for a, k in zip(c.asset, c.contract.str[-40:], strict=True):
            if a in one.columns and one[a].get(pd.Timestamp(d), 0) > 100:
                r.append((d, a, n.get(k, 0) / one[a][pd.Timestamp(d)]))
    r = pd.DataFrame(r, columns=["day", "asset", "ratio"])
    print("0. Completeness: transfers here over Coin Metrics' count,", r.asset.nunique(), "coins, middle", round(r.ratio.median(), 3), "| by day, middle over coins: least", r.groupby("day").ratio.median().round(3).nsmallest(3).to_dict(), "| by coin, middle:", r.groupby("asset").ratio.median().round(2).sort_values().to_dict())


if __name__ == "__main__":
    complete()
    tables(build())
