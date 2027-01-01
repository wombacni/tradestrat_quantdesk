"""events_flow-r10, checker: the look of `ef_deposit_rank` recomputed from the raw transfers.

    check_r10.py blind <out>        five lines and the account, from own code (writes into <out>)
    check_r10.py hand <out> [d]     one week drawn by lot (seed 7), every step printed

Own code: no import from the builder's files. The definitions of `r05_flows.py` (block, deposits,
market) and `r05_count.py` (daily, eligible, homes) are rewritten here. Reads nothing after 2024.

Choices where the plan is open: the price of 01:00 is the close of the hour ending then; a hole in
the prices is not filled (no position's week figure depends on it); the other rounding also needs
five a side (no week has 23 or 24 coins); lead a year is the mean week times 52; the T-bill of a
day is that day's rate.
"""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
STORE = Path(os.environ["QUANTDESK_STORE"])
NOTES = ROOT / "docs/research/center/departments/events_flow/notes"
NEW = STORE / "ext/ef_eth_flows_weeks"
TABLES = STORE / "nl_results/crypto_base/dev"
ZERO = bytes(20)
COST = 6.6e-4
HOUR, DAY = pd.Timedelta(hours=1), pd.Timedelta(days=1)
LAST = pd.Timestamp("2025-01-01")


# ------------------------------------------------------------------------------ inputs
def contracts() -> pd.DataFrame:
    c = pd.read_csv(NOTES / "events_flow-r05_contracts.csv")
    c = c[c.contract.notna() & c.home.isin(["ethereum", "multi"])].copy()
    c["key"] = [bytes.fromhex(x.strip().lower()[-40:]) for x in c.contract]
    return c


def homes() -> set:
    """Symbols whose home is Ethereum, or several chains without another one as the main one."""
    c = pd.read_csv(NOTES / "events_flow-r05_contracts.csv")
    away = c.remark.fillna("").str.contains("mainly|most transfers|own chain from")
    kind = np.where(
        c.home.eq("ethereum"),
        "A",
        np.where(c.home.eq("multi") & ~away, "B", np.where(c.home.eq("multi"), "C", "D")),
    )
    k = pd.Series(kind, c.symbol).groupby(level=0).min()
    return set(k[k.isin(["A", "B"])].index)


def wallets() -> dict:
    w = pd.read_csv(STORE / "ext/ef_eth_flows/exchange_wallets.csv")
    return {bytes.fromhex(a.lower()[-40:]): e for a, e in zip(w.address, w.exchange, strict=True)}


def bills() -> pd.Series:
    """T-bill rate of a calendar day."""
    f = pd.read_parquet(STORE / "ext/fx_rates/clean/fred.parquet")
    s = f[f.series == "DGS3MO"].value.dropna()
    s = s[s.index <= "2024-12-31"] / 100 / 365
    return s.reindex(pd.date_range(s.index.min(), "2024-12-31")).ffill()


class Perps:
    """Hourly tables of the perpetuals; a column is labelled by the end of its bar."""

    def __init__(self):
        d = TABLES / "um_60"
        self.close = np.load(d / "close.npy", mmap_mode="r")
        self.quote = np.load(d / "quote.npy", mmap_mode="r")
        self.trades = np.load(d / "trades.npy", mmap_mode="r")
        self.funding = np.load(d / "funding.npy", mmap_mode="r")
        self.times = pd.date_range("2020-01-01 01:00", LAST, freq="h")
        c = pd.read_csv(TABLES / "coins.csv")
        self.coins = c[c.market == "um"].reset_index(drop=True)
        assert self.close.shape == (len(self.coins), len(self.times))

    def at(self, t) -> int:
        assert t <= LAST
        return int((t - self.times[0]) / HOUR)

    def daily(self, floor: float = 10e6) -> dict:
        """(day, symbol) tables; a day's price is the close at 00:00 of the next day."""
        mid = np.flatnonzero(self.times.hour == 0)
        mid = mid[mid >= 24]
        q = np.nan_to_num(np.asarray(self.quote, float))
        total = np.cumsum(q, axis=1)
        days = self.times[mid] - DAY
        names = self.coins.coin
        trade = pd.DataFrame((total[:, mid] - total[:, mid - 24]).T, days, names)
        px = pd.DataFrame(np.asarray(self.close[:, mid], float).T, days, names)
        med = trade.where(trade > 0).rolling(30, min_periods=20).median()
        ok = (med >= floor) & (px.notna().cumsum() >= 30) & px.notna() & (trade > 0)
        ok.loc[ok.index < "2021-01-01"] = False
        lr = np.log(px / px.shift(1))
        out = {
            "px": px,
            "trade": trade,
            "med": med,
            "ok": ok,
            "ret": lr,
            "past": np.log(px.shift(1) / px.shift(8)),
            "sd": lr.shift(1).rolling(30, min_periods=20).std(),
        }
        # a symbol with two lives: the first column, as in the program's `market`
        first = ~self.coins.symbol.duplicated(keep="first").to_numpy()
        for k, v in out.items():
            v = v.loc[:, first]
            v.columns = self.coins.symbol[first].to_numpy()
            out[k] = v
        return out

    def row(self, symbol: str, when) -> int:
        rows = self.coins.index[self.coins.symbol == symbol]
        live = [i for i in rows if self.trades[i, self.at(when)] > 0]
        return live[0] if live else rows[0]


# ------------------------------------------------------------------------------ transfers
def day_file(day: pd.Timestamp) -> Path:
    for base in (NEW, STORE / "ext/ef_eth_flows"):
        p = base / "days" / f"{day.date()}.parquet"
        if p.exists():
            return p
    raise FileNotFoundError(str(day.date()))


def transfers(day: pd.Timestamp, c: pd.DataFrame, n: int) -> tuple[pd.DataFrame, tuple]:
    assert day < LAST
    t = pd.read_parquet(day_file(day))
    month = str(day.date())[:7]
    m = c[(c["from"].isna() | (c["from"] <= month)) & (c["to"].isna() | (c["to"] >= month))]
    # two symbols on one contract: the later row of the list wins, as in the program
    sym = dict(zip(m.key, m.symbol, strict=True))
    dec = dict(zip(m.key, m.decimals, strict=True))
    t["coin"] = t.token.map(sym)
    span = (int(t.second.min()), int(t.second.max()))
    t["amount"] = t.value / 10.0 ** t.token.map(dec).astype(float)
    t = t.dropna(subset=["coin"])
    t = t[(t.amount > 0) & (t["from"] != t["to"])]
    return t[["coin", "from", "to", "amount", "second"]].assign(n=n), span


def senders(x: pd.DataFrame, wallet: dict) -> pd.DataFrame:
    """Rows (coin, who, kind, route, amount) of the second day (n=1) of two days of transfers."""
    xf, xt = x["from"].map(wallet), x["to"].map(wallet)
    cross = x[xt.notna() & xf.notna() & (xt != xf) & (x.n == 1)]
    into = x[xt.notna() & xf.isna()].assign(ex=xt)
    sent = x.groupby(["from", "coin"]).amount.sum()
    to_ex = into.groupby(["from", "coin"]).amount.sum()
    share = (to_ex / sent.reindex(to_ex.index)).to_dict()
    how_many = into.groupby("from").ex.nunique().to_dict()
    first_ex = into.groupby("from").ex.first().to_dict()
    pairs = pd.DataFrame(
        {
            "a": np.concatenate([x["from"].to_numpy(), x["to"].to_numpy()]),
            "b": np.concatenate([x["to"].to_numpy(), x["from"].to_numpy()]),
        }
    ).drop_duplicates()
    partners = pairs.a.value_counts()
    hub = set(partners.index[partners >= 100])
    got = x[xf.notna() & xt.isna()].groupby(["to", "coin"]).amount.sum().to_dict()
    now = into[into.n == 1].groupby(["from", "coin"]).amount.sum()
    # bytes addresses: pandas' isin drops a trailing zero byte of them, so the set is asked
    wanted = set(now.index.get_level_values(0))
    feeders = x[x["to"].map(wanted.__contains__)]
    filled = feeders.groupby(["to", "coin", "from"]).amount.sum()
    fill: dict = {}
    for (to, coin, src), v in filled.items():
        fill.setdefault((to, coin), {})[src] = v

    base = [
        (coin, who, "exchange", "between exchanges", v)
        for coin, who, v in zip(cross.coin, cross["from"], cross.amount, strict=True)
    ]
    for (a, coin), q in now.items():
        if share.get((a, coin), 0) >= 0.9 and how_many.get(a) == 1 and a not in hub:
            f = fill.get((a, coin), {})
            total = sum(f.values())
            k = min(1.0, q / total) if total else 0.0
            base += [
                (coin, src, "", "deposit address", v * k)
                for src, v in f.items()
                if wallet.get(src) != first_ex[a]
            ]
            if q - total * k > 0.001 * q:
                base.append((coin, a, "unseen", "deposit address", q - total * k))
        else:
            base.append((coin, a, "", "direct", q))
    given: dict = {}
    for coin, who, _, _, v in base:
        given[(who, coin)] = given.get((who, coin), 0.0) + v
    rows = []
    for coin, who, kind, route, v in base:
        if not kind:
            if who in wallet:
                kind = "exchange"
            elif who == ZERO:
                kind = "mint"
            elif who in hub:
                kind = "hub"
            elif got.get((who, coin), 0) >= 0.25 * given[(who, coin)]:
                kind = "two-way"
            else:
                kind = "one-way"
        rows.append((coin, who, kind, route, v))
    d = pd.DataFrame(rows, columns=["coin", "who", "kind", "route", "amount"])
    return d.groupby(["coin", "who", "kind", "route"], as_index=False).amount.sum()


def multiplier(symbol: str) -> int:
    if symbol.startswith("1000000"):
        return 1_000_000
    return 1000 if symbol.startswith("1000") else 1


def readings(d: pd.Timestamp, c, wallet, market, liquid) -> tuple[pd.DataFrame, list]:
    parts, spans = [], []
    for n, day in enumerate((d - DAY, d)):
        t, span = transfers(day, c, n)
        parts.append(t)
        spans.append((str(day.date()), span, len(t)))
    x = pd.concat(parts, ignore_index=True)
    s = senders(x, wallet)
    s = s[(s.kind == "one-way") & s.coin.isin(market["px"].columns)]
    s = s[[(coin in liquid) and bool(market["ok"].at[d, coin]) for coin in s.coin]]
    g = s.groupby("coin").agg(senders=("who", "nunique"), amount=("amount", "sum"))
    g = g[g.senders >= 3].copy()
    for k in ("px", "trade", "med", "ret", "past", "sd"):
        g[k] = [market[k].at[d, coin] for coin in g.index]
    g["usd"] = g.amount * g.px / [multiplier(s) for s in g.index]
    g["y"], g["busy"] = g.usd / g.med, g.trade / g.med
    return g, spans


def residual(g: pd.DataFrame) -> pd.DataFrame:
    """Coins with a full reading, their ranks and the residual of the deposit rank."""
    q = g.dropna(subset=["y", "ret", "busy", "past", "sd"]).copy()
    r = q[["y", "ret", "busy", "past", "sd"]].rank()
    a = np.column_stack([np.ones(len(r)), r[["ret", "busy", "past", "sd"]].to_numpy()])
    b = np.linalg.lstsq(a, r.y.to_numpy(), rcond=None)[0]
    q["rank_y"] = r.y
    q["resid"] = r.y.to_numpy() - a @ b
    return q


def sides(score: pd.Series, k: int) -> pd.Series:
    """-1 the k highest, +1 the k lowest."""
    order = score.sort_values(kind="mergesort").index
    out = pd.Series(0, index=score.index)
    out[order[:k]] = 1
    out[order[-k:]] = -1
    return out[out != 0]


# ------------------------------------------------------------------------------ the money
def position(p: Perps, symbol: str, side: int, d, rf, cost: float = COST):
    """Lead of one dollar, by day, from 01:00 of d+1 for 168 hours; None without an entry trade."""
    entry, out = d + DAY + HOUR, d + 8 * DAY + HOUR
    assert out <= LAST
    i = p.row(symbol, entry)
    a, b = p.at(entry), p.at(out)
    if not p.trades[i, a] > 0:
        return None
    close = np.asarray(p.close[i, a : b + 1], float)
    live = (np.asarray(p.trades[i, a : b + 1]) > 0) & np.isfinite(close)
    last = pd.Series(np.where(live, close, np.nan)).ffill().to_numpy()
    fund = np.asarray(p.funding[i, a : b + 1], float)
    p0 = close[0]
    marks = [entry] + [d + k * DAY for k in range(2, 9)] + [out]
    rows = {}
    for s, e in zip(marks[:-1], marks[1:], strict=True):
        u, v = p.at(s) - a, p.at(e) - a
        day = (e - HOUR).normalize() if e == out else e - DAY
        price = side * (last[v] - last[u]) / p0
        funding = -side * fund[u + 1 : v + 1].sum()
        # T-bill of the long money, only while the contract still trades
        bill = 0.0
        if side > 0 and live[u + 1 :].any():
            bill = -rf[s.normalize()] * ((e - s) / DAY)
        fee = -(cost if s == entry else 0.0) - (cost if e == out else 0.0)
        rows[day] = np.array([price, funding, bill, fee]) + rows.get(day, 0.0)
    t = pd.DataFrame(rows, index=["price", "funding", "bill", "fee"]).T
    used = np.flatnonzero(live)
    info = dict(
        symbol=symbol,
        side=side,
        entry=str(entry),
        p0=p0,
        p1=last[-1],
        last_trade=str(p.times[a + used[-1]]),
        ended=not live[-1],
    )
    return t, info


def book(p, q: pd.DataFrame, pick: pd.Series, d, rf):
    """The week's book: half the money on each side, equal parts. Returns days x parts, trades."""
    legs, infos = {1: [], -1: []}, []
    for symbol, side in pick.items():
        got = position(p, symbol, int(side), d, rf)
        if got is None:
            infos.append(dict(symbol=symbol, side=int(side), left_out=True))
            continue
        legs[int(side)].append(got[0])
        infos.append(got[1] | {"lead": float(got[0].to_numpy().sum())})
    total = 0
    for v in legs.values():
        if v:
            total = total + 0.5 * sum(v) / len(v)
            for i in infos:
                if not i.get("left_out") and i["side"] == (1 if v is legs[1] else -1):
                    i["weight"] = 0.5 / len(v)
    return total, infos


def zero_week(d) -> pd.DataFrame:
    days = pd.date_range(d + DAY, d + 8 * DAY)
    return pd.DataFrame(0.0, days, ["price", "funding", "bill", "fee"])


# ------------------------------------------------------------------------------ the look
def setup():
    p = Perps()
    return p, p.daily(), contracts(), wallets(), homes(), bills()


def blind(out: Path) -> None:
    p, market, c, wallet, liquid, rf = setup()
    days = [pd.Timestamp(x) for x in sorted((NEW / "weeks_read.txt").read_text().split())]
    weeks, trades, readouts, daily, left = [], [], [], {}, []
    for n_done, d in enumerate(days):
        g, spans = readings(d, c, wallet, market, liquid)
        if any(s[1][0] > 600 or s[1][1] < 85800 or s[2] == 0 for s in spans):
            left.append((str(d.date()), spans))
            continue
        q = residual(g)
        n = len(q)
        readouts.append(q.assign(d=d))
        week = dict(d=d, n=n)
        for name, k, score in (
            ("rule", n // 5, "resid"),
            ("past", n // 5, "past"),
            ("near", int(round(n / 5)), "resid"),
        ):
            if k < 5:
                week[name], week[name + "_2x"], week[name + "_pos"] = 0.0, 0.0, 0
                if name == "rule":
                    daily[d] = zero_week(d)
                continue
            total, infos = book(p, q, sides(q[score], k), d, rf)
            held = [i for i in infos if not i.get("left_out")]
            week[name] = float(total.to_numpy().sum())
            week[name + "_2x"] = week[name] + float(total.fee.sum())
            week[name + "_pos"] = len(held)
            trades += [i | {"d": d, "book": name} for i in infos]
            if name == "rule":
                daily[d] = total
                for col in total.columns:
                    week[col] = float(total[col].sum())
        week["bill_account"] = float(sum(rf[d + DAY + i * DAY] for i in range(7)))
        weeks.append(week)
        if n_done % 20 == 0:
            print(n_done, d.date(), n, flush=True)
    w = pd.DataFrame(weeks).set_index("d").fillna(0.0)
    w.to_csv(out / "blind_weeks.csv")
    pd.DataFrame(trades).to_csv(out / "blind_trades.csv", index=False)
    pd.concat(readouts).to_csv(out / "blind_readings.csv")
    marks = []
    for d, t in daily.items():
        x = t.sum(axis=1)
        acc = x.copy()
        # the account's own T-bill, day by day of the week held
        for i in range(7):
            day = d + (i + 1) * DAY
            acc[day] = acc.get(day, 0.0) + rf[day]
        marks.append(pd.DataFrame({"lead": x, "account": acc, "d": d}))
    m = pd.concat(marks).rename_axis("day").reset_index()
    m.to_csv(out / "blind_daily.csv", index=False)
    print("left out:", left)
    report(w, m)


def judge(x: pd.Series) -> tuple[float, float]:
    t = x.mean() / x.std(ddof=1) * np.sqrt(len(x))
    return float(t), float(x.mean() / x.std(ddof=1) * np.sqrt(52))


def report(w: pd.DataFrame, m: pd.DataFrame) -> None:
    print(time.strftime("%Y-%m-%d %H:%M:%S %Z"))
    t, ratio = judge(w.rule)
    diff = w.rule - w["past"]
    late = w.rule[w.index >= "2022-09-01"]
    print(
        f"weeks {len(w)}, with a position {int((w.rule_pos > 0).sum())}, from Sep 2022 {len(late)}"
    )
    print(f"weeks by year {w.groupby(w.index.year).size().to_dict()}")
    print(
        f"positions {int(w.rule_pos.sum())} (past {int(w.past_pos.sum())},"
        f" near {int(w.near_pos.sum())}); weeks with n 23 or 24: {int(w.n.isin([23, 24]).sum())}"
    )
    print(
        f"line 1 t {t:.4f} (ratio {ratio:.3f}) mean week {w.rule.mean():.4%}"
        f" scatter {w.rule.std():.4%}"
    )
    print(
        f"line 2 rule less past {diff.mean():.4%} (past alone {w['past'].mean():.4%},"
        f" t of difference {judge(diff)[0]:.3f})"
    )
    print(f"line 3 double cost {w.rule_2x.mean():.4%}")
    early = w.rule[w.index < "2022-09-01"]
    print(f"line 4 from Sep 2022 {late.mean():.4%} (before {early.mean():.4%})")
    t5 = judge(w.near)[0]
    print(f"line 5 nearest rounding {w.near.mean():.4%} (t {t5:.3f})")
    money = w.rule + w.bill_account
    print(f"lead a year {w.rule.mean() * 52:.4%}, money a year {money.mean() * 52:.4%}")
    year = w.rule.groupby(w.index.year).sum()
    print(
        f"sum by year {(year * 100).round(3).to_dict()}; mean week by year"
        f" {(w.rule.groupby(w.index.year).mean() * 100).round(3).to_dict()}"
    )
    best = year.idxmax()
    print(f"without best year {best}: {w.rule[w.index.year != best].mean():.4%} a week")
    s = m.groupby("day").account.sum().sort_index()
    eq = pd.concat([pd.Series([1.0]), 1.0 + s.cumsum()])
    peak = eq.cummax()
    dd = 1 - eq / peak
    print(
        f"largest loss of account against peak, daily marks {dd.max():.4%}"
        f" (in points of stake {(peak - eq).max():.4%}), at {dd.idxmax()}"
    )
    lead = m.groupby("day")["lead"].sum().sort_index()
    e2 = pd.concat([pd.Series([1.0]), 1.0 + lead.cumsum()])
    print(f"the same on the lead alone {(1 - e2 / e2.cummax()).max():.4%}")
    parts = w[["price", "funding", "bill", "fee"]].mean() * 100
    print("parts of the mean week, %:", parts.round(4).to_dict())


# ------------------------------------------------------------------------------ one week by hand
def hand(out: Path, day: str | None = None) -> None:
    p, market, c, wallet, liquid, rf = setup()
    days = sorted((NEW / "weeks_read.txt").read_text().split())
    rng = np.random.default_rng(7)
    d = pd.Timestamp(day or days[int(rng.integers(len(days)))])
    g, spans = readings(d, c, wallet, market, liquid)
    q = residual(g)
    k = len(q) // 5
    pick = sides(q.resid, k) if k >= 5 else pd.Series(dtype=int)
    print("week d", d.date(), "coins", len(q), "a side", k, "files", spans)
    q["rank"] = q.resid.rank()
    cols = ["senders", "usd", "med", "y", "ret", "busy", "past", "sd", "rank_y", "resid", "rank"]
    print(
        q.sort_values("resid")[cols]
        .assign(side=pick.reindex(q.sort_values("resid").index))
        .to_string()
    )
    total, infos = book(p, q, pick, d, rf)
    t = pd.DataFrame(infos)
    print(t.to_string())
    print("book of the week by part:", total.sum().to_dict(), "sum", total.to_numpy().sum())
    print(total.assign(all=total.sum(axis=1)).to_string())
    # one sold and one bought coin, from the transfers
    parts = [transfers(x, c, n)[0] for n, x in enumerate((d - DAY, d))]
    x = pd.concat(parts, ignore_index=True)
    s = senders(x, wallet)
    s = s[s.kind == "one-way"]
    short = lambda b: "0x" + b.hex()[:6]  # noqa: E731
    sold = q[pick.reindex(q.index) == -1].resid.idxmax()
    bought = q[pick.reindex(q.index) == 1].resid.idxmin()
    for coin in (sold, bought):
        h = x[x.coin == coin]
        rows = s[s.coin == coin].sort_values("amount", ascending=False)
        px = float(market["px"].at[d, coin]) / multiplier(coin)
        print(
            f"\n== {coin} price of a token at the end of d {px:.6g}, one-way senders {len(rows)},"
            f" dollars {rows.amount.sum() * px:,.0f}, usual trade {q.med[coin]:,.0f}"
        )
        for r in rows.head(8).itertuples():
            to_wallet = h["to"].map(wallet.__contains__)
            direct = h[(h.n == 1) & (h["from"] == r.who) & to_wallet]
            if r.route == "deposit address":
                mine = h[h["from"] == r.who]
                banked = set(h[to_wallet & (h.n == 1)]["from"])
                via = mine[mine["to"].map(banked.__contains__)]
                where = sorted(
                    {
                        (short(a), wallet[w])
                        for a in via.to
                        for w in h[(h["from"] == a) & to_wallet]["to"]
                    }
                )
                moved = via.amount.sum()
            else:
                where = sorted({(short(w), wallet[w]) for w in direct.to})
                moved = direct.amount.sum()
            back = h[(h["to"] == r.who) & h["from"].map(wallet.__contains__)].amount.sum()
            all_out = h[h["from"] == r.who].amount.sum()
            partners = len(set(x[x["from"] == r.who]["to"]) | set(x[x["to"] == r.who]["from"]))
            print(
                f"  {short(r.who)} {r.route:16s} {r.amount * px:>14,.0f} $ to {where[:3]}"
                f" | seen going there {moved * px:,.0f} $ | from exchanges {back * px:,.0f} $"
                f" | sent in all {all_out * px:,.0f} $ | partners {partners}"
                f" | own wallet of an exchange {r.who in wallet}"
            )
    t.assign(d=d).to_csv(out / "hand_trades.csv", index=False)


if __name__ == "__main__":
    o = Path(sys.argv[2])
    o.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "blind":
        blind(o)
    else:
        hand(o, sys.argv[3] if len(sys.argv) > 3 else None)
