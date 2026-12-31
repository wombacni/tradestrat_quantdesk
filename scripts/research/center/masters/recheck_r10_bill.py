"""Skeptic's own recount of masters-r10. Months to 2024-12 only, sums over all accounts, no curve.

Written without copying r10_bill.py. Quarter gain of all traders = coins held at the end x price at
the end - coins held at the start x price at the start - dollars paid in between, at Binance
five-minute closes. Section 5 is arithmetic on year sums; its spreads are judgement.
"""

import os
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

STORE = Path(os.environ["QUANTDESK_STORE"]) / "ext"
KLINES = STORE / "crypto_archive/raw/data/futures/um/monthly/klines"
MONTHS = pd.period_range("2023-08", "2024-12", freq="M")
QUARTERS = pd.period_range("2023Q4", "2024Q4", freq="Q")
ALL = 32 / 31
MIN5 = 300


def five_minutes(contract):
    parts = []
    for m in MONTHS:
        p = KLINES / contract / "5m" / f"{contract}-5m-{m}.zip"
        if p.exists():
            with zipfile.ZipFile(p) as z, z.open(z.namelist()[0]) as f:
                parts.append(pd.read_csv(f, header=None, usecols=[0, 1, 4], low_memory=False))
    if not parts:
        return None
    b = pd.concat(parts).apply(pd.to_numeric, errors="coerce").dropna()
    b = pd.DataFrame(
        {"open": b[1].to_numpy(), "close": b[4].to_numpy()}, (b[0] // 1000).astype("int64")
    )
    return b[~b.index.duplicated()].sort_index()


def trades():
    cols = [
        "account",
        "block",
        "timestamp",
        "market",
        "isLong",
        "type",
        "sizeDeltaUsd",
        "sizeInUsd",
        "executionPrice",
        "sizeDeltaInTokens",
    ]
    d = pd.concat(
        [
            pd.read_parquet(STORE / f"ma_gmx_accounts/changes_{m}.parquet", columns=cols)
            for m in MONTHS
        ]
    )
    d = d.sort_values("block", kind="stable").reset_index(drop=True)
    buy = d.isLong == d.type.eq("increase")
    d["coins"] = np.where(buy, 1.0, -1.0) * d.sizeDeltaInTokens
    d["q"] = pd.PeriodIndex(pd.to_datetime(d.timestamp, unit="s"), freq="Q")
    return d


def gap_table(name, x, key):
    """size-weighted signed gap in bp, scatter from the rows, by key"""
    g = x.groupby(key)
    size, cost = g["size"].sum(), g.cost.sum()
    bp = cost / size * 1e4
    dev = (x.cost - x["size"] * x[key].map(bp).astype(float) / 1e4) ** 2
    err = dev.groupby(x[key]).sum() ** 0.5 / size * 1e4
    print(
        name + "\n",
        pd.DataFrame({"bp": bp, "error": err, "size_m": size / 1e6}).round(2).T.to_string(),
    )
    return bp


def main():
    d = trades()
    contract = (
        pd.read_csv(Path(__file__).parent / "follow/markets.csv").set_index("market").contract
    )
    ends = {
        q: int(q.end_time.timestamp() // MIN5 * MIN5)
        for q in pd.period_range("2023Q3", "2024Q4", freq="Q")
    }
    gain, parts, oi, risk = pd.Series(0.0, QUARTERS), [], [], pd.Series(0.0, QUARTERS)
    for market, g in d.groupby("market"):
        if market not in contract.index or (b := five_minutes(contract[market])) is None:
            continue
        bar = g.timestamp // MIN5 * MIN5
        seen = b.reindex(bar)
        raw = np.log10(g.executionPrice.to_numpy() / seen.close.to_numpy())
        unit = 10.0 ** np.round(np.nanmedian(raw))  # raw price / dollars
        price = g.executionPrice.to_numpy() / unit
        coins = g.coins.to_numpy() * unit / 1e30
        paid = coins * price
        held = {q: coins[(g.q <= q).to_numpy()].sum() for q in ends}
        mark = {
            q: b.close.asof(max(t, b.index[0])) for q, t in ends.items()
        }  # first bar if Binance listed it later
        for q in QUARTERS:
            start = held[q - 1] * mark[q - 1] if held[q - 1] else 0.0
            gain[q] += held[q] * mark[q] - start - paid[(g.q == q).to_numpy()].sum()
        s = g.timestamp.to_numpy() % MIN5
        base = pd.DataFrame(
            {
                "q": g.q.to_numpy(),
                "c": contract[market],
                "t": g.timestamp.to_numpy(),
                "s": s,
                "size": np.abs(paid),
                "usd": g.sizeDeltaUsd.to_numpy(),
                "up": g.type.eq("increase").to_numpy(),
                "sign": np.sign(coins),
                "price": price,
                "open": seen.open.to_numpy(),
                "close": seen.close.to_numpy(),
                "coins": coins,
            }
        )
        parts.append(base)
        # open interest by side, marked, every hour: which side pays borrowing
        hour = g.timestamp // 3600
        grid = np.arange(
            int(ends[pd.Period("2023Q3")]) // 3600, int(ends[pd.Period("2024Q4")]) // 3600 + 1
        )
        side = {}
        for name, want in (("long", True), ("short", False)):
            m = (g.isLong == want).to_numpy()
            c = pd.Series(
                np.abs(coins[m]) * np.where(g.type.eq("increase").to_numpy()[m], 1, -1),
                hour[m].to_numpy(),
            )
            side[name] = c.groupby(level=0).sum().cumsum().reindex(grid, method="ffill").fillna(0)
        hourly = b.close.groupby(b.index // 3600).last().reindex(grid).ffill()
        lo, sh = side["long"] * hourly, side["short"] * hourly
        qq = pd.PeriodIndex(pd.to_datetime(grid * 3600, unit="s"), freq="Q")
        r2 = hourly.pct_change().fillna(0).to_numpy() ** 2
        oi.append(
            pd.DataFrame(
                {
                    "q": qq,
                    "c": contract[market],
                    "larger": np.maximum(lo, sh).to_numpy(),
                    "both": (lo + sh).to_numpy(),
                    "net": np.abs(lo - sh).to_numpy(),
                }
            )
        )
        var = pd.Series(((lo - sh).to_numpy() ** 2) * r2).groupby(qq).sum()
        risk = risk.add(var.reindex(QUARTERS).fillna(0))
    gain *= ALL / 1e6
    print("1. gain of all traders before fees, million dollars\n", gain.round(2).to_dict())
    print(
        "luck of their net position, one error of the quarter (own size x own swing by hour):",
        (risk**0.5 * ALL / 1e6).round(1).to_dict(),
        "2024:",
        round(risk[1:].sum() ** 0.5 * ALL / 1e6, 1),
    )

    t = pd.concat(parts)
    t = t[t.q >= "2023Q4"]
    volume = t.groupby("q")["size"].sum() * ALL / 1e6
    t["ref"] = np.where(t.s < 10, t.open, np.where(t.s >= 290, t.close, np.nan))
    e = t[t.ref.notna()].copy()
    e["cost"] = e.coins * (e.price - e.ref)
    bp = gap_table("2. paid above Binance at the bar's edge (the lead's reading)", e, "q")
    print(
        "million dollars:",
        (bp / 1e4 * volume).round(2).to_dict(),
        "volume",
        volume.round(0).to_dict(),
    )
    e["part"] = np.where(
        e.s < 5,
        "0-4 s after",
        np.where(e.s < 10, "5-9 s after", np.where(e.s < 295, "6-10 s before", "1-5 s before")),
    )
    y = e[e.q >= "2024Q1"]
    gap_table("   2024 by place at the edge", y, "part")
    for w in (2, 5, 20, 30):
        n = t[(t.q >= "2024Q1") & ((t.s < w) | (t.s >= 300 - w))].copy()
        n["cost"] = n.coins * (n.price - np.where(n.s < w, n.open, n.close))
        print(f"   2024, within {w} s: {n.cost.sum() / n['size'].sum() * 1e4:.2f} bp")
    big = y.c.isin(["BTCUSDT", "ETHUSDT"])
    gap_table("   2024 BTC and ETH / others", y.assign(k=np.where(big, "BTC, ETH", "others")), "k")
    gap_table("   2024 opened / closed", y.assign(k=np.where(y.up, "opened", "closed")), "k")
    gap_table(
        "   2024 by order size (small orders carry hardly any impact: price source and delay alone)",  # noqa: E501
        y.assign(
            k=pd.cut(
                y.usd,
                [0, 1e3, 1e4, 1e5, 1e6, 1e9],
                labels=["<1k", "1-10k", "10-100k", "0.1-1m", ">1m"],
            ).astype(str)
        ),
        "k",
    )
    cut = y.cost.abs() / y["size"] < 0.01
    print(
        "   2024 without gaps over 100 bp:",
        round(y.cost[cut].sum() / y["size"][cut].sum() * 1e4, 2),
        "bp, share of size",
        round(y["size"][cut].sum() / y["size"].sum(), 3),
    )
    gap_table(
        "   2024 premium of GMX over Binance whatever the side (buy and sell gap averaged)",
        y.assign(k="all", cost=y["size"] * (y.price / y.ref - 1)),
        "k",
    )
    print(
        "   timing test: gap to the price s seconds apart, trades 0-9 s after an edge, by second (bp)"  # noqa: E501
    )
    a = y[y.s < 10]
    print("  ", (a.groupby("s").cost.sum() / a.groupby("s")["size"].sum() * 1e4).round(1).to_dict())
    a = y[y.s >= 290]
    print("  ", (a.groupby("s").cost.sum() / a.groupby("s")["size"].sum() * 1e4).round(1).to_dict())

    print("3. the second itself: exact Binance trades on the drawn days of the store")
    out = []
    for f in sorted(
        [
            *STORE.glob("cr_binance_trades/reduced/**/aggTrades/*/*.parquet"),
            *STORE.glob("cr_usdc_trades/reduced/**/aggTrades/*/*.parquet"),
        ]
    ):
        name, _, day = f.stem.split("-", 2)
        x = t[
            (t.c == name.replace("USDC", "USDT"))
            & (t.t // 86400 == pd.Timestamp(day).timestamp() // 86400)
        ]
        if len(x) < 50 or day < "2023-10-01":
            continue
        k = pd.read_parquet(f, columns=["time", "price"]).sort_values("time")
        row = {"c": name, "day": day, "size": x["size"].sum(), "n": len(x)}
        for lag in (-30, -10, -5, -3, -2, -1, 0, 1, 2, 3, 5, 10, 30, 60):
            i = np.searchsorted(k.time.to_numpy(), (x.t.to_numpy() - lag) * 1000, side="right") - 1
            ref = k.price.to_numpy()[np.clip(i, 0, None)]
            row[lag] = (x.coins * (x.price - ref)).sum()
            row[f"a{lag}"] = np.median(np.abs(x.price / ref - 1)) * 1e4
        out.append(row)
    o = pd.DataFrame(out)
    print(
        "  coin-days",
        len(o),
        "trades",
        o.n.sum(),
        "size m",
        round(o["size"].sum() / 1e6, 1),
        "by coin",
        (o.groupby("c")["size"].sum() / 1e6).round(1).to_dict(),
    )
    lags = [c for c in o if isinstance(c, int)]
    print(
        "  signed gap bp to the price `lag` seconds BEFORE the block:",
        (o[lags].sum() / o["size"].sum() * 1e4).round(2).to_dict(),
    )
    print(
        "  middle absolute gap bp:",
        {c: round(float(np.average(o[f"a{c}"], weights=o.n)), 2) for c in lags},
    )

    m = o[0] / o["size"] * 1e4
    w = o["size"] / o["size"].sum()
    print(
        "  at lag 0:",
        round((m * w).sum(), 2),
        "bp, error over coin-days",
        round(float(((w * (m - (m * w).sum())) ** 2).sum() ** 0.5), 2),
    )

    print(
        "3b. GMX against itself: buys and sells of one coin within the same 2 or 5 seconds, no second price source"  # noqa: E501
    )
    for width in (2, 5):
        k = t.assign(slot=t.t // width, buy=t.coins > 0)
        k["pq"] = k.price * k["size"]
        v = k.groupby(["c", "slot", "buy"])[["size", "pq"]].sum().unstack("buy").dropna()
        buy, sell = v["size"][True], v["size"][False]
        half = (v["pq"][True] / buy) / (v["pq"][False] / sell) - 1
        low = np.minimum(buy, sell)
        qs = pd.PeriodIndex(
            pd.to_datetime(v.index.get_level_values("slot") * width, unit="s"), freq="Q"
        )
        x = pd.DataFrame(
            {
                "q": qs.astype(str),
                "size": 2 * low.to_numpy(),
                "cost": (half / 2 * 2 * low).to_numpy(),
            }
        )
        gap_table(f"   within {width} s", x, "q")
        x["y"] = np.where(x.q >= "2024", "2024", "2023Q4")
        gap_table("   ", x, "y")

    oi = pd.concat(oi)
    h = (
        oi.groupby("q")[["larger", "both", "net"]]
        .sum()
        .div(oi.groupby("q").apply(lambda v: len(v) / v.c.nunique(), include_groups=False), axis=0)
        / 1e6
        * ALL
    )
    print(
        "4. open positions at market price, million dollars, mean of hours\n",
        h.round(1).to_string(),
    )
    fees = pd.Series([21.07, 19.00, 13.67, 23.64], QUARTERS[1:])
    over = fees - 0.0006 * volume[1:]
    print("published fees less 6 bp of volume:", over.round(2).to_dict())
    print(
        "borrowing rate a year this needs on the larger side, %:",
        (over * 4 / h.larger[1:] * 100).round(1).to_dict(),
        "if 5.5 bp:",
        ((fees - 0.00055 * volume[1:]) * 4 / h.larger[1:] * 100).round(1).to_dict(),
    )
    bill(gain[1:].sum(), volume[1:].sum(), fees.sum())


def bill(gain, volume, published):
    """2024 above T-bills in points, one input moved at a time. All in million dollars or percent."""  # noqa: E501

    def one(
        pool=360.0,
        kept=0.75,
        bp=None,
        back=0.0,
        funding=12.47,
        costs=0.5,
        charge=3.0,
        extra=0.0,
        fair=None,
        trade=0.0006,
    ):
        fees = 0.63 * (trade * volume + kept * (published - trade * volume))
        impact = (19.42 if bp is None else bp / 1e4 * volume) * (1 - back)
        lost = -(gain + impact) if fair is None else -fair
        return round(
            (fees + lost + extra) / pool * 100 * 2 / 3 + funding / 3 - costs - 5.2 - charge, 1
        )

    rows = {
        "the lead's middle": {},
        "charge of 3 points only on the two thirds in the pool": dict(charge=2.0),
        "no charge": dict(charge=0.0),
        "pool 300": dict(pool=300.0),
        "pool 420": dict(pool=420.0),
        "borrowing 50%": dict(kept=0.5),
        "borrowing 100%": dict(kept=1.0),
        "impact 2.0 bp": dict(bp=2.0),
        "impact 4.0 bp": dict(bp=4.0),
        "half of the impact flows back to the pool": dict(back=0.5),
        "all of the impact flows back": dict(back=1.0),
        "traders' luck one error better for them": dict(fair=1.5 + 5.1),
        "traders' luck one error worse": dict(fair=1.5 - 5.1),
        "funding of 2022/23": dict(funding=5.28),
        "borrowing 50%, pool 420": dict(kept=0.5, pool=420.0),
        "impact 2.0 bp and charge on two thirds": dict(bp=2.0, charge=2.0),
        "the same, calm funding": dict(bp=2.0, charge=2.0, funding=5.28),
    }
    print(
        "5. 2024, points above T-bills after everything (line 4.0); sums",
        round(gain, 2),
        round(volume),
        published,
    )
    for name, change in rows.items():
        print(f"   {one(**change):5.1f}  {name}")

    # the joint picture: all inputs loose at once. The spreads are the skeptic's judgement, not measured.  # noqa: E501
    rng = np.random.default_rng(10)
    n = 20_000
    tri = rng.triangular

    def draws(flows_back, funding, funding_23, months=False):
        kept, back = (
            tri(0.5, 0.75, 1.0, n),
            rng.uniform(0, flows_back, n) if flows_back else np.zeros(n),
        )
        bp, bp_23 = rng.normal(2.6, 0.5, n), rng.normal(2.1, 0.8, n)
        base, over = 0.0006 * volume, published - 0.0006 * volume
        fees = 0.63 * (base + kept * over)
        year = (fees - gain - bp / 1e4 * volume * (1 - back)) / tri(300, 360, 420, n) * 100
        year = (year + tri(-1, 0, 0.5, n)) * 2 / 3 - tri(0.3, 0.5, 1.0, n) - 5.2 + funding / 3
        if not months:
            return year
        v = 8404.0  # 2023Q4, the lead's relation of fees to volume
        fees = 0.63 * 0.0006 * v * (1 + kept * over / base)
        quarter = (fees - 0.71 - bp_23 / 1e4 * v * (1 - back)) / tri(90, 115, 150, n) * 100
        quarter = quarter * 2 / 3 - 0.15 - 1.3 + funding_23 / 3
        return (year + quarter) / 1.25

    print("   draws, 20,000; a year above T-bills, after the charge")
    for name, x in (
        ("2024, nothing flows back", draws(0, 12.47, 0)),
        ("2024, 0 to 60% of the impact flows back", draws(0.6, 12.47, 0)),
        ("2023Q4 to 2024Q4, nothing flows back", draws(0, 12.47, 3.31, True)),
        ("2023Q4 to 2024Q4, 0 to 60% flows back", draws(0.6, 12.47, 3.31, True)),
        ("2024 with calm funding, nothing flows back", draws(0, 5.28, 0)),
        ("2024 with calm funding, 0 to 60% flows back", draws(0.6, 5.28, 0)),
    ):
        for charge in (3.0, 2.0):
            y = x - charge
            low, mid, high = np.quantile(y, [0.1, 0.5, 0.9])
            print(
                f"   {name}, charge {charge}: {mid:.1f} ({low:.1f} to {high:.1f}), 4 or more: {np.mean(y >= 4):.2f}"  # noqa: E501
            )


def jlp():
    """Second attack, JLP. End figures of a made-up basket (45% SOL, 10% ETH, 10% BTC), no curve."""
    price = {}
    for coin in ("SOL", "ETH", "BTC"):
        b = five_minutes(coin + "USDT").close
        price[coin] = b[b.index % 86400 == 86400 - MIN5]
    p = pd.DataFrame(price)
    p.index = pd.to_datetime(p.index, unit="s").normalize()
    w = p["2023-11-13":"2024-06-16"]
    print("rise 14 Nov 2023 to 16 Jun 2024", (w.iloc[-1] / w.iloc[0] - 1).round(2).to_dict())
    sol = p.SOL
    print("SOL to 31 Dec 2023", round(sol["2023-12-31"] / sol["2023-11-13"] - 1, 2))
    print("SOL January to August 2024", round(sol["2024-08-31"] / sol["2023-12-31"] - 1, 2))
    r, mix = w.pct_change().dropna(), np.array([0.45, 0.10, 0.10])
    basket = (1 + r @ mix).prod()
    left = (basket - 0.57) / basket
    print("basket", round(basket, 2), "JLP over basket, 57 points behind", round(left, 2))
    for net in (0.20, 0.275, 0.35, 0.45):  # what the traders are net long, share of the pool
        own = (1 + r @ (mix - net * np.array([0.75, 0.125, 0.125]))).prod() / basket
        extra = [1 - left / (own * (1 + f * 216 / 365)) for f in (0.168, 0.275, 0.514)]
        print(
            f"net long {net}: direction leaves {own:.2f}, traders' extra gain", np.round(extra, 2)
        )
    swing = sol["2023-12-31":].pct_change().std()
    for d in (0.03, 0.05, 0.10):
        print(
            f"net moves {d} of the pool a day: risk {d * swing * 365**0.5 * 100:.1f} a year,"
            f" cost at 6 bp {d * 365 * 0.06:.1f}, drift per 0.1 of correlation"
            f" {0.1 * d * swing * 365 * 100:.1f}"
        )
    turn = 27.5 / 0.75 * 2 / 3 / 0.065
    print("pool traded a year", round(turn), "times; headroom in bp", round(13.8 / turn * 100, 1))


BIG = {
    "BTC": "0x47c031236e19d024b42f8ae6780e44a573170703",
    "ETH": "0x70d95587d40a2caf56bd97485ab3eec10bee6336",
}


def quarter(second):
    return pd.PeriodIndex(pd.to_datetime(second, unit="s"), freq="Q")


def exact():
    """Third task: fees by day and market from ext/ma_pool_house, the pot, the plan. Sums only."""
    house = STORE / "ma_pool_house"
    c = pd.read_parquet(house / "CollectedFeesInfo.parquet")
    c["m"] = c.address.str.lower()
    position = pd.read_parquet(house / "PositionFeesInfoWithPeriod.parquet").set_index("second")
    swap = pd.read_parquet(house / "SwapFeesInfoWithPeriod.parquet").set_index("second")
    c["size"] = (c.feeUsdForPool / c.feeUsdPerPoolValue).where(c.feeUsdPerPoolValue > 0)
    size = c.pivot(index="second", columns="m", values="size").sort_index().ffill()

    # the pot: what is left when BOTH booked parts are taken off (borrowing sits in the first)
    everything = c.groupby("second").feeUsdForPool.sum()
    pot = everything - position.totalPositionFeeUsdForPool - swap.totalFeeUsdForPool
    on = pot[pot.abs() > 1]
    outside = pot[(pot.index < on.index[0]) | (pot.index > on.index[-1])]
    span = pd.to_datetime([on.index[0], on.index[-1]], unit="s").strftime("%Y-%m-%d")
    print(
        "pot paid from",
        list(span),
        "days without",
        len(outside),
        "largest rest, dollars",
        outside.abs().max(),
    )
    middle = pot[(pot.index >= 1704067200) & (pot.index < 1723680000)]
    for name, other in (
        ("borrowing", position.totalBorrowingFeeUsd),
        ("trading fees", position.totalPositionFeeUsd),
        ("swap fees", swap.totalFeeUsdForPool),
    ):
        pair = pd.concat([middle, other], axis=1, join="inner")
        print(
            "  day against",
            name,
            round(pair.corr().iloc[0, 1], 2),
            "changes",
            round(pair.diff().corr().iloc[0, 1], 2),
        )

    q = quarter(size.index)
    mean = size.sum(axis=1).groupby(q).mean() / 1e6
    fees = everything.groupby(q).sum() / 1e6
    paid = pot.groupby(q).sum() / 1e6
    gain = pd.Series([0.71, -4.05, -4.70, -2.03, -7.14], mean.index)
    impact = pd.Series([1.07, 6.90, 2.87, 2.22, 7.43], mean.index)
    funding = pd.Series([3.31, 5.63, 2.44, 1.04, 3.36], mean.index)
    print(pd.DataFrame({"size": mean, "fees": fees, "pot": paid}).round(2).T.to_string())

    def bill(fees, funding):
        pool = (fees - gain - impact) / mean * 100 * 2 / 3
        return round((pool + funding / 3 - 0.125 - 1.3 - 0.75)[1:].sum(), 2)

    print("2024:", bill(fees, funding), "without the pot", bill(fees - paid, funding))
    print("calm:", bill(fees, 1.32), "without the pot", bill(fees - paid, 1.32))

    d = trades()
    low, high = (int(pd.Timestamp(t).timestamp()) for t in ("2023-11-01", "2025-01-01"))
    years = (high - low) / 86400 / 365
    for name, market in BIG.items():
        b = five_minutes(name + "USDT")
        hours = np.arange(b.index[0] // 3600, high // 3600)
        price = b.close.groupby(b.index // 3600).last().reindex(hours).ffill()
        g = d[d.market.str.lower() == market]
        hour = g.timestamp // 3600
        unit = 10.0 ** np.round(
            np.median(np.log10(g.executionPrice / price.reindex(hour).to_numpy()))
        )
        coins, got = g.coins * unit / 1e30 * ALL, g.executionPrice / unit
        paid_in = (coins * got).groupby(hour).sum().reindex(hours, fill_value=0)
        held = coins.groupby(hour).sum().reindex(hours, fill_value=0).cumsum()
        won = (held * price).diff().fillna(0) - paid_in
        midnight = held.shift(1).where(hours % 24 == 0).ffill()  # known at 0:00, traded at 1:00
        hedge = midnight.shift(1).fillna(0)
        hedged = won - hedge * price.diff().fillna(0)
        pool = pd.Series(size[market].reindex(hours // 24 * 86400).to_numpy(), hours).ffill()
        fee = c[c.m == market].set_index("second").feeUsdPerPoolValue
        r = b.reindex(g.timestamp // MIN5 * MIN5)
        second = g.timestamp.to_numpy() % MIN5
        ref = np.where(second < 10, r.open, np.where(second >= 290, r.close, np.nan))
        use = ~np.isnan(ref) & (g.timestamp >= low).to_numpy()
        rate = (coins * (got - ref))[use].sum() / (coins.abs() * got)[use].sum()
        traded = (coins.abs() * got).groupby(hour).sum().reindex(hours, fill_value=0)
        in_plan = hours * 3600 >= low
        share = (held * price / pool)[in_plan]
        daily = share[hours[in_plan] % 24 == 0].diff()
        row = {
            "fees": fee[(fee.index >= low) & (fee.index < high)].sum(),
            "traders": -(won / pool)[in_plan].sum(),
            "traders beyond the daily hedge": -(hedged / pool)[in_plan].sum(),
            "impact": -(traded * rate / pool)[in_plan].sum(),
        }
        print(
            name,
            "pool, % a year over 14 months:",
            {k: round(v / years * 100, 1) for k, v in row.items()},
        )
        print(
            f"   traders' net, share of the pool: mean {share.mean():.3f}, 5 to 95: "
            f"{share.quantile(0.05):.3f} to {share.quantile(0.95):.3f}, daily change {daily.std():.3f},"  # noqa: E501
            f" hedge trades {daily.abs().sum() / years:.0f} pools a year"
        )


if __name__ == "__main__":
    {"jlp": jlp, "exact": exact}.get(" ".join(sys.argv[1:]), main)()
