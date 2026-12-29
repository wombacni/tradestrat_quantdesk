"""Plan `ma_gmx_follow`, sections 4 to 7: step A, the book and every figure beside it."""

from __future__ import annotations

from functools import cached_property

import book as bk
import numpy as np
import pandas as pd
from follow import (
    Places,
    busy,
    eligible,
    leads,
    positions,
    ranked,
    score,
    seated,
    trades,
    twins,
)
from load import Changes, Market
from rules import CFG, HOUR, YEAR, A, Calendar, markets
from scipy.stats import rankdata
from scipy.stats import t as student

V = CFG["evidence"]
FIFTHS = ("lowest fifth", "second", "third", "fourth", "best fifth")


# ------------------------------------------------------------------ statistics


def rank_correlation(x: np.ndarray, y: np.ndarray) -> float:
    """Spearman with mean ranks for ties; 0 where one side does not vary."""
    if len(x) < 3 or np.ptp(x) == 0 or np.ptp(y) == 0:
        return 0.0
    return float(np.corrcoef(rankdata(x), rankdata(y))[0, 1])


def whole_weeks(dates: pd.DatetimeIndex) -> tuple[int, int]:
    """First day of the first and number of the weeks from Monday to Sunday inside the dates."""
    first = (7 - dates[0].day_of_week) % 7
    return first, (len(dates) - first) // 7


def by_weeks(x: np.ndarray, dates: pd.DatetimeIndex) -> dict:
    """Mean of the weekly sums, Newey-West error with weights 1 - l/5 and no small-sample factor,
    one-sided p against t with weeks - 1 degrees of freedom (43, 44). `year`: a year of 365 days."""
    first, n = whole_weeks(dates)
    w = x[first : first + 7 * n].reshape(n, 7).sum(axis=1)
    lags = V["newey_west_weeks"]
    if n < 3:
        return {"weeks": n, "year": float("nan"), "error": float("nan"), "t": 0.0, "p": 1.0}
    e = w - w.mean()
    s = e @ e + 2 * sum((1 - k / (lags + 1)) * (e[k:] @ e[:-k]) for k in range(1, lags + 1))
    error = float(np.sqrt(max(s, 0.0))) / n
    t = float(w.mean() / error) if error > 0 else 0.0
    return {
        "weeks": n,
        "year": float(w.mean() * YEAR / 7),
        "error": error * YEAR / 7,
        "t": t,
        "p": float(student.sf(t, n - 1)),
    }


def largest_loss(net: np.ndarray) -> float:
    """Deepest fall of 25,000 dollars plus the sum of the days, as a share of 25,000 (47)."""
    path = np.r_[0.0, np.cumsum(net)]
    return float((path - np.maximum.accumulate(path)).min())


def money(net: np.ndarray) -> dict:
    """A year: the sum of all days, brought to 365 days (45)."""
    return {
        "a year": float(net.sum() * YEAR / len(net)) if len(net) else 0.0,
        "largest loss": largest_loss(net),
        "swing": float(net.std(ddof=1) * YEAR**0.5) if len(net) > 1 else 0.0,
    }


def word(lead: dict, sum_of_money: float) -> str:
    if lead["year"] <= 0:
        return "AGAINST"
    if lead["p"] <= V["shown_p"] and sum_of_money > 0:
        return "SHOWN"
    return "NOT SHOWN"


# ------------------------------------------------------------------ the study


class Accounts:
    """Positions of the accounts that are eligible at least once, and who is when. Needs no price,
    so it is made before the market is loaded. `ch` is used up: its rows go."""

    def __init__(self, ch: Changes, cal: Calendar, say=lambda *_: None):
        active = busy(ch, cal)
        ch.keep(active.any(axis=0)[ch.account])  # the others are never eligible
        pos = positions(ch)
        ch.clear()
        say(f"{len(pos):,} positions of the busy accounts")
        self.eligible = eligible(pos, active, cal)
        self.ever = np.unique(np.concatenate([*self.eligible.values(), np.empty(0, np.int64)]))
        self.pos = pos[pos.account.isin(self.ever)].reset_index(drop=True)


class Study:
    """Everything between the two loaded objects and the figures."""

    def __init__(self, who: Accounts, mk: Market, say=lambda *_: None):
        self.mk, self.cal = mk, mk.cal
        self.pos, self.eligible, ever = who.pos, who.eligible, who.ever
        number = {n: i for i, n in enumerate(mk.names)}
        self.coin_of = markets().contract.map(lambda c: number.get(c, -1)).to_numpy()
        if (self.coin_of < 0).any():
            raise SystemExit("a contract of markets.csv is not in the market")
        t = trades(self.pos, self.coin_of, mk)
        self.places = Places(t, self.cal)
        self.list = seated(t, self.places)
        say(f"{len(ever):,} accounts eligible at least once, {len(self.list):,} positions followed")
        self.leads = leads(self.list, ever, mk)
        say("daily leads done")

    def values(self, m: int, kind: str = "net") -> tuple[np.ndarray, np.ndarray]:
        """Score at the start of month m and lead over the days of month m, by eligible account."""
        rows = self.leads.rows(self.eligible[m])
        x = getattr(self.leads, kind)[rows]
        lo, hi = self.cal.first_day(m), self.cal.first_day(m + 1)
        return score(x, self.leads.counts[rows], m, self.cal), x[:, lo:hi].sum(axis=1)

    def scores(self, m: int) -> np.ndarray:
        rows = self.leads.rows(self.eligible[m])
        return score(self.leads.net[rows], self.leads.counts[rows], m, self.cal)

    @cached_property
    def ranking(self) -> dict[int, np.ndarray]:
        return {m: ranked(self.eligible[m], self.scores(m)) for m in self.cal.judged}

    def chosen(self, many: int = A["followed"], without: int | None = None) -> dict:
        return {
            m: (r if without is None else r[r != without])[:many] for m, r in self.ranking.items()
        }

    # -------------------------------------------------------------- step A

    def best_and_rest(self, m: int) -> tuple[float, float]:
        """Mean lead over month m of the 50 best by score, the list the book follows, and of the
        other eligible accounts. Stake of one dollar."""
        best = np.isin(self.eligible[m], self.chosen(CFG["gate_a"]["best"])[m])
        if best.all():
            raise SystemExit(f"{self.cal.months[m]}: nobody eligible beside the best")
        _, y = self.values(m)
        return float(y[best].mean()), float(y[~best].mean())

    def gap_without_top(self) -> float:
        """The mean gap when the account that adds most to the leads of the best is left out."""
        parts, total = [], {}
        for m in self.cal.judged:
            best = np.isin(self.eligible[m], self.chosen(CFG["gate_a"]["best"])[m])
            _, y = self.values(m)
            mine = dict(zip(self.eligible[m][best].tolist(), y[best].tolist(), strict=True))
            for a, v in mine.items():
                total[a] = total.get(a, 0.0) + v
            parts.append((mine, float(y[~best].mean())))
        top = max(total, key=lambda a: (total[a], -a))
        return float(
            np.mean([np.mean([v for a, v in d.items() if a != top]) - rest for d, rest in parts])
        )

    def step_a(self) -> dict:
        months, fifths = [], {k: [] for k in ("net", "without costs")}
        for m in self.cal.judged:
            s, y = self.values(m)
            s0, y0 = self.values(m, "gross")
            best, rest = self.best_and_rest(m)
            months.append(
                {
                    "month": str(self.cal.months[m]),
                    "accounts": len(s),
                    "best": best,
                    "rest": rest,
                    "best less the rest": best - rest,
                    "rank correlation": rank_correlation(s, y),
                    "without the costs of both sides": rank_correlation(s0, y0),
                }
            )
            up = np.lexsort((-self.eligible[m], s))  # the best last, as they are chosen
            for name, v in (("net", y), ("without costs", y0)):
                parts = np.array_split(v[up], 5)
                fifths[name].append([p.mean() if len(p) else 0.0 for p in parts])
        r = np.array([x["rank correlation"] for x in months])
        r0 = np.array([x["without the costs of both sides"] for x in months])
        net = np.array(fifths["net"])
        gap = net[:, 4] - net[:, 1:4].mean(axis=1)
        lead, others = (np.array([x[k] for x in months]) for k in ("best", "rest"))
        ahead, least, n = lead - others, CFG["gate_a"]["least_gap_a_month"], len(r)
        return {
            "passed": bool(ahead.mean() >= least),
            "gate": least,
            "best": CFG["gate_a"]["best"],
            "best less the rest": float(ahead.mean()),
            "error of the gap": float(ahead.std(ddof=1) / n**0.5),
            "the same without the account that adds most": self.gap_without_top(),
            "lead of the best": float(lead.mean()),
            "lead of the rest": float(others.mean()),
            "mean rank correlation": float(r.mean()),
            "error of the rank correlation": float(r.std(ddof=1) / n**0.5),
            "without the costs of both sides": float(r0.mean()),
            "months": months,
            "lead of a month by fifths of the score": {
                k: dict(zip(FIFTHS, np.mean(v, axis=0).tolist(), strict=True))
                for k, v in fifths.items()
            },
            "best fifth less middle three": float(gap.mean()),
            "error of that": float(gap.std(ddof=1) / n**0.5),
            "best fifth above the middle three": bool(gap.mean() > 0),
        }

    # -------------------------------------------------------------- the book

    def book(self, chosen=None, table: pd.DataFrame | None = None, **kw) -> bk.Book:
        s = self.list if table is None else table
        return bk.run(bk.candidates(s, chosen or self.chosen()), self.mk, **kw)


class Window:
    """The book and all that stands beside it over the days first..last."""

    def __init__(self, s: Study, first, last, lead_from, bills: np.ndarray, close_at_end: bool):
        self.s, self.mk, self.close = s, s.mk, close_at_end
        cal = s.cal
        self.d = slice(cal.day(first), cal.day(last) + 1)
        self.dates = cal.dates[self.d]
        self.skip = cal.day(lead_from) - self.d.start  # days of the window without a lead
        self.rf = bills[self.d]
        self.main = s.book(close_at_end=close_at_end)

    # ---- figures of one form

    def lead(self, x: np.ndarray, keep: np.ndarray | None = None) -> dict:
        """Lead by whole weeks; with `keep` (days that stay) by the days left, side by side."""
        dates = self.dates[self.skip :]
        if keep is None:
            return by_weeks(x[self.skip :], dates)
        left = x[self.skip :][keep[self.skip :]]
        return by_weeks(left, pd.date_range("2001-01-01", periods=len(left)))

    def line(self, b: bk.Book, times: float = 1.0, keep: np.ndarray | None = None) -> dict:
        net, over = b.net(times)[self.d], b.lead(self.mk, times)[self.d]
        on = np.ones(len(net), bool) if keep is None else keep
        n = max(int(on.sum()), 1)
        scale = 1 / bk.CAPITAL
        return {
            **money(net[on]),
            "lead": self.lead(over, keep),
            "money at work": float(b.gross[self.d][on].mean() * scale),
            "most money at work": float(b.gross[self.d][on].max() * scale),
            "orders a day": float(b.orders[self.d][on].sum() / n),
            "turnover a year": float(b.traded[self.d][on].sum() * scale * YEAR / n),
            "cost a year": float(times * b.cost[self.d][on].sum() * scale * YEAR / n),
            "days invested": float((b.gross[self.d][on] > 0).mean()),
            "left out for lack of room": int(b.left_out[self.d].sum()),
        }

    def path(self, x: np.ndarray) -> dict:
        return money(x[self.d])

    # ---- everything beside the word

    def best(self) -> dict:
        b, d = self.main, self.d
        each = bk.by_position(b, self.mk, d.start, len(self.dates), self.close)
        account = each.groupby(b.followed.account).sum()
        coin = (b.gain - b.cost)[d].sum(axis=0)
        month = pd.Series(b.net()[d]).groupby(self.dates.to_period("M")).sum()
        return {
            "account": int(account.idxmax()) if len(account) else None,
            "coin": int(np.argmax(coin)),
            "month": month.idxmax(),
        }

    def forms(self) -> dict[str, dict]:
        s, close, main = self.s, self.close, self.main
        kw = {"close_at_end": close}
        hour = seated(trades(s.pos, s.coin_of, self.mk, HOUR), s.places)
        best, t = self.best(), main.followed
        times = float(A["loan_times"])
        self.loan = s.book(
            stake=times * bk.STAKE,
            room=times * bk.CAPITAL,
            floor=float(A["loan_closed_at_equity_share"]),
            floor_from=self.d.start,
            **kw,
        )
        rest = s.list[s.list.coin != best["coin"]]
        few, many = A["beside_followed"]
        one = CFG["costs"]["stressed_times"]
        out = {
            "main": self.line(main),
            "costs twice": self.line(main, one),
            "one hour instead of 60 seconds": self.line(s.book(table=hour, **kw)),
            f"{few} accounts": self.line(s.book(s.chosen(few), **kw)),
            f"{many} accounts": self.line(s.book(s.chosen(many), **kw)),
            "without the best account": self.line(s.book(s.chosen(without=best["account"]), **kw)),
            "without the best month": self.line(
                main, keep=np.asarray(self.dates.to_period("M") != best["month"])
            ),
            "without the best coin": self.line(s.book(table=rest, **kw)),
            "long alone": self.line(bk.run(t[t.side > 0], self.mk, room=np.inf, **kw)),
            "short alone": self.line(bk.run(t[t.side < 0], self.mk, room=np.inf, **kw)),
            "with a loan, stakes doubled": self.line(self.loan),
        }
        out["without the best month"]["which"] = str(best["month"])
        out["without the best coin"]["which"] = self.mk.names[best["coin"]]
        end = self.loan.closed_out
        out["with a loan, stakes doubled"]["closed by force"] = (
            str(self.s.cal.dates[(end - 1) // bk.DAY].date()) if end >= 0 else "no"
        )
        return out

    def beside(self) -> dict[str, dict]:
        """Yardsticks at the same money at work. The trend book and bitcoin hold each day what the
        book has at work at 00:00."""
        b, mk = self.main, self.mk
        work = np.abs(b.at_open).sum(axis=1) / bk.CAPITAL
        own, tr, btc = b.usual(mk), bk.trend(b, mk), work * mk.move[:, mk.bitcoin]
        self.own, self.btc = own, btc
        return {
            "the book's usual weights, no costs": self.path(own),
            "bitcoin, same money at work": self.path(btc),
            "simple trend book, no costs": {
                **self.path(tr),
                "lead of the book over it": self.lead((b.net() - tr)[self.d]),
            },
        }

    def stretches(self) -> dict[str, dict]:
        """By year and half-year: sums of the days, not brought to a year."""
        d, b = self.dates, self.main
        net, over = b.net()[self.d], b.lead(self.mk)[self.d]
        counted = np.arange(len(d)) >= self.skip
        half = np.asarray(
            d.year.astype(str) + np.where(d.month <= 6, " first half", " second half")
        )
        out = {}
        for names in (np.asarray(d.year.astype(str)), half):
            for name in dict.fromkeys(names.tolist()):
                on = names == name
                out[name] = {
                    "days": int(on.sum()),
                    "money": float(net[on].sum()),
                    "largest loss": largest_loss(net[on]),
                    "lead": float(over[on & counted].sum()),
                    "usual weights": float(self.own[self.d][on].sum()),
                    "bitcoin": float(self.btc[self.d][on].sum()),
                    "money at work": float(b.gross[self.d][on].mean() / bk.CAPITAL),
                }
        return out

    def sharpe(self, x: np.ndarray) -> dict:
        """Above T-bills, with the bench's interval from blocks."""
        from bench import stats

        v = x - self.rf
        if np.ptp(v) == 0:
            return {"sharpe": None, "lo": None, "hi": None}
        got = stats.bootstrap_sharpe(v, ppy=YEAR)
        return {k: got[k] for k in ("sharpe", "lo", "hi")}

    def figures(self) -> dict:
        forms = self.forms()
        beside = self.beside()
        cal, s = self.s.cal, self.s
        inside = range(cal.month(self.dates[0]), cal.month(self.dates[-1]) + 1)
        same = [twins(s.pos, s.chosen()[m], m, cal) for m in inside]
        net = self.main.net()[self.d]
        return {
            "days": len(net),
            "from": str(self.dates[0].date()),
            "to": str(self.dates[-1].date()),
            "sum of money": float(net.sum()),
            "forms": forms,
            "sharpe above T-bills": self.sharpe(net),
            "beside": beside,
            "stretches": self.stretches(),
            "chosen accounts that look like one above them, all months": int(sum(same)),
            "chosen a month, least and most": [
                int(min(len(s.chosen()[m]) for m in inside)),
                int(max(len(s.chosen()[m]) for m in inside)),
            ],
        }

    def daily(self) -> pd.DataFrame:
        b, two = self.main, float(CFG["costs"]["stressed_times"])
        return pd.DataFrame(
            {
                "net": b.net()[self.d],
                "net_2x": b.net(two)[self.d],
                "usual": b.usual(self.mk)[self.d],
                "exposure": b.gross[self.d] / bk.CAPITAL,
                "rf": self.rf,
            },
            index=pd.Index(self.dates, name="date"),
        )
