# ruff: noqa: E501
"""Second agent, new ideas US33 to US42. Written down here BEFORE any return was looked at (26 Dec 2026).

Common rules: S (S&P 400 and 600), R (Russell 2000 outside the S&P 1500), both 2017 to 2021 with dead names,
L (S&P 500, 2010-07 to 2021). Eligible as in US23 (5 dollars, 3 million a day), no financials or property, ranks
within sector, 40 names, a holding stays while in the best 80, monthly, signal day t, fill at the close of t+1.
Judged against the equal weight of the same non-financial stocks, and against that plus a plain low-volatility
book and a plain cash-profit book (is it more than US16 and US02?).

US33 cash profit with low investment. a: mean rank of cash profit and low asset growth; b: cash profit among the
     two thirds with the lower asset growth. Reason: profitable companies that over-invest are the weak part.
US34 good companies on sale whose business held. a: weakest third of its sector over 12 months, cash profit and
     sales not below a year ago, ranked by cash profit. New against US27 b: the business must not have fallen.
US35 dividend growth. a: payers whose dividend is covered by free cash flow, ranked by growth of the dividend per
     share; b: companies that began (or resumed) paying within the last year, all of them.
US36 outside money. a: least net money raised (shares and debt issued less bought back, repaid and paid out) /
     assets; b: buybacks / market value where free cash flow covers all payouts and debt did not rise.
US37 earnings quality. a: (cash flow less profit) / profit among profitable companies; b: receivables and stocks
     growing slower than sales; c: free cash flow after stock pay / assets.
US38 surprise against the company's own trend. a: quarterly sales change on a year ago less its mean over the eight
     quarters before, in standard deviations; b: mean rank of that and the same for the operating margin.
US40 management score (Stambaugh and Yuan). a: mean rank of falling share count, low asset growth, low net
     operating assets, low accruals, little outside money; b: half that, half cash profit.
US41 growth without investment. a: rank of sales growth less rank of asset growth; b: the same where cash flow is
     positive and the share count did not rise by more than 2%.
US42 turn to cash. a: twelve-month cash flow positive, negative a year ago, all such; b: and sales up.
"""

import csv
import datetime as dt
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from us23_compare_lib import calm_only, ew_books, his, prof_only, scores
from us23_scrutiny import month, ols
from v2_core import NOT, OUT, Panel, line, pick, run

warnings.filterwarnings("ignore")
TRIALS = Path(__file__).with_name("trials.csv")


class Large(Panel):
    """S&P 500 members from the first agent's scratch panel (cut at 2021), my filings."""

    def __init__(self):
        z = np.load(OUT.parent / "panel_L.npz")
        from engine import SECTORS

        full = dict(
            zip(
                SECTORS,
                (
                    "Cons",
                    "Consumer Cyclical",
                    "Energy",
                    "Financials",
                    "Funds & Trusts",
                    "Gov",
                    "Health Care",
                    "Industrials",
                    "Materials",
                    "Real Estate",
                    "Shell & Blank Check",
                    "Technology",
                    "Telecom & Media",
                    "Uncl",
                    "Utilities",
                ),
                strict=True,
            )
        )
        full["CONC"], full["COND"] = "Consumer Cyclical", "Consumer Defensive"
        a = int(np.searchsorted(z["days"], np.datetime64("2009-06-01")))
        self.tag, self.days = "L", pd.DatetimeIndex(z["days"][a:])
        assert self.days[-1] <= pd.Timestamp("2021-12-31")
        self.names = pd.Index(z["names"])
        self.member, self.price = z["member"][a:], z["price"][a:].astype(float)
        self.suspect, self.cik = z["suspect"][a:], z["cik"][a:]
        names = np.array([full[s] for s in SECTORS] + [None], dtype=object)
        self.sector = names[z["sector"][a:]]
        close = pd.DataFrame(z["close"][a:], index=self.days)
        have = close.notna().to_numpy()
        self.ret = np.nan_to_num(close.ffill().pct_change(fill_method=None).to_numpy())
        last = np.where(have.any(0), len(have) - 1 - have[::-1].argmax(0), -1)
        self.gone = np.where(last < len(have) - 1, last + 1, len(have))
        r = close.pct_change(fill_method=None)
        self.vol = r.rolling(252, min_periods=200).std().to_numpy()
        self.mom = (close.shift(21) / close.shift(252) - 1).to_numpy()
        self.r1y = (close / close.shift(251) - 1).to_numpy()
        self.adv = pd.DataFrame(z["dollars"][a:]).rolling(63, min_periods=40).median().to_numpy()
        self.close = close.to_numpy()
        self.spy = pd.Series(z["funds"][a:, 0], index=self.days).pct_change().fillna(0)
        self.rf = pd.Series(z["rf"][a:], index=self.days)
        d = pd.Series(self.days)
        self.signals = [
            self.days.get_loc(x)
            for x in d.groupby(d.dt.to_period("M")).last()
            if x >= pd.Timestamp("2010-06-30")
        ][:-1]
        self.f = pd.read_parquet(OUT / "filings.parquet")
        self._cache = {}

    def at(self, t, max_age=300):
        if t in self._cache:
            return self._cache[t]
        day = self.days[t]
        cut = (day + pd.Timedelta(hours=16)).tz_localize("America/New_York").tz_convert("UTC")
        j = np.flatnonzero(self.member[t])
        x = pd.DataFrame(
            {
                "j": j,
                "label": self.names[j],
                "price": self.price[t, j],
                "adv": self.adv[t, j],
                "vol": self.vol[t, j],
                "mom": self.mom[t, j],
                "r1y": self.r1y[t, j],
                "suspect": self.suspect[t, j],
                "cik": self.cik[t, j],
                "sector": self.sector[t, j],
            }
        )
        f = self.f[self.f["accepted"] < cut].drop_duplicates("cik", keep="last")
        f = f[(day - f["period"]).dt.days <= max_age]
        x = x.merge(f, on="cik", how="left").set_index("j", drop=False)
        x = x[
            (x["price"] >= 5)
            & (x["adv"] >= 3e6)
            & x["vol"].notna()
            & x["sector"].notna()
            & x["cik"].notna()
        ]
        self._cache[t] = x
        return x


def features(p, t):
    x = scores(p, t)
    x = x[~x["sector"].isin(NOT) & x["cash"].notna()].copy()
    z = lambda c: x[c].fillna(0)  # noqa: E731
    A, A0 = x["total_assets"], x["total_assets_ago"]
    x["cap"] = x["shares"] * x["price"]
    x["ag"] = A / A0 - 1
    x["sg"] = x["revenue"] / x["revenue_ago"].where(x["revenue_ago"] > 0) - 1
    x["dcash"] = (
        x["cash"]
        - (
            x["operating_cash_flow_ago"]
            + z("research_and_development_ago")
            + z("interest_expense_ago")
        )
        / A0
    )
    fcf = x["operating_cash_flow"] - z("capital_expenditure").abs()
    div, buy = z("dividends_paid").abs(), z("share_repurchase").abs()
    d0 = z("dividends_paid_ago").abs()
    dps, dps0 = div / x["shares"], d0 / x["shares_ago"]
    x["divg"] = (dps / dps0 - 1).where((d0 > 0) & (div > 0) & (fcf >= div))
    x["starter"] = (div > 0) & (d0 == 0) & x["operating_cash_flow_ago"].notna()
    x["outside"] = (
        z("stock_issued").abs() + z("debt_issued").abs() - buy - div - z("debt_repaid").abs()
    ) / A
    debt, debt0 = (
        z("long_term_debt") + z("short_term_debt"),
        z("long_term_debt_ago") + z("short_term_debt_ago"),
    )
    x["buy"] = (buy / x["cap"]).where((buy > 0) & (fcf >= buy + div) & (debt <= debt0 * 1.001))
    ni = x["net_income"]
    x["conv"] = ((x["operating_cash_flow"] - ni) / ni).where(ni > 0)
    wc, wc0 = (
        z("accounts_receivable") + z("inventory"),
        z("accounts_receivable_ago") + z("inventory_ago"),
    )
    x["wcg"] = -(wc / wc0.where(wc0 > 0) - 1 - x["sg"])
    x["fcfs"] = (fcf - z("share_based_compensation")) / A
    for c in ("revenue", "operating_income"):
        q = x[[f"{c}_q{m}" for m in range(13)]].to_numpy(float)
        if c == "operating_income":
            rv = x[[f"revenue_q{m}" for m in range(13)]].to_numpy(float)
            q = np.where(rv > 0, q / rv, np.nan)
        d = q[:, :9] - q[:, 4:]
        old = d[:, 1:]
        n = np.isfinite(old).sum(1)
        sd = np.nanstd(old, axis=1, ddof=1)
        s = (d[:, 0] - np.nanmean(old, axis=1)) / np.where((n >= 6) & (sd > 0), sd, np.nan)
        x["sue_" + c] = np.clip(s, -10, 10)
    sh = -np.log(x["shares"] / x["shares_ago"])
    x["shrink"] = sh.where(sh.abs() < np.log(3))
    x["noa"] = -(A - z("cash_and_equivalents") - (A - x["total_equity"] - debt)) / A0
    x["accr"] = -(ni - x["operating_cash_flow"]) / A
    x["w"] = 1.0
    g = x["sector"]

    def r(c, least=8):
        s = x[c].replace([np.inf, -np.inf], np.nan)
        n = s.groupby(g).transform("count")
        return ((s.groupby(g).rank() - 0.5) / n).where(n >= least)

    q = r("cash")
    lowinv = 1 - r("ag")
    x["mgmt"] = (
        pd.concat([r("shrink"), lowinv, r("noa"), r("accr"), 1 - r("outside")], axis=1)
        .mean(axis=1, skipna=True)
        .where(x[["shrink", "ag", "noa", "accr"]].notna().sum(axis=1) >= 3)
    )
    S = {}
    S["US33", "a"] = (q + lowinv) / 2
    S["US33", "b"] = q.where(lowinv >= 1 / 3)
    S["US34", "a"] = q.where((r("r1y") <= 1 / 3) & (x["dcash"] >= 0) & (x["sg"] >= 0))
    S["US35", "a"] = r("divg")
    S["US35", "b"] = "all", x["starter"]
    S["US36", "a"] = 1 - r("outside")
    S["US36", "b"] = r("buy")
    S["US37", "a"] = r("conv")
    S["US37", "b"] = r("wcg")
    S["US37", "c"] = r("fcfs")
    S["US38", "a"] = r("sue_revenue")
    S["US38", "b"] = (r("sue_revenue") + r("sue_operating_income")) / 2
    S["US40", "a"] = r("mgmt")
    S["US40", "b"] = (r("mgmt") + q) / 2
    up = r("sg") - r("ag")
    S["US41", "a"] = up
    S["US41", "b"] = up.where((x["operating_cash_flow"] > 0) & (x["shrink"] >= -0.02))
    turn = (x["operating_cash_flow"] > 0) & (x["operating_cash_flow_ago"] < 0)
    S["US42", "a"] = "all", turn
    S["US42", "b"] = "all", turn & (x["sg"] > 0)
    return S


def log(idea, variant, period, figure):
    with TRIALS.open("a", newline="") as fh:
        csv.writer(fh).writerow([idea, variant, period, figure, dt.date.today().isoformat()])


def judge(p, r, base, idea, var, names, save=True):
    x = base.assign(x=r).dropna()
    m = x.apply(month)
    e = m.sub(m["rf"], axis=0)
    d = m["x"] - m["ewnf"]
    a = ols(e["x"], e[["ewnf"]], boot=2)
    a3 = ols(e["x"], e[["ewnf", "calm", "prof"]], boot=2)
    s = ols(e["x"], e[["spy"]], boot=2)
    y = d.groupby(d.index.year).sum()
    l_ = line(x["x"])
    h = len(d) // 2
    fig = (
        f"{l_['ret']:.1%} vol {l_['vol']:.0%} loss {l_['loss']:.0%} turn {r.attrs['turn']:.1f} n {names:.0f}; EW {line(x['ewnf'])['ret']:.1%} excess {d.mean() * 12:+.1%} "
        f"(t {d.mean() / d.std() * len(d) ** 0.5:.1f}) halves {d[:h].mean() * 12:+.1%} {d[h:].mean() * 12:+.1%} years {int((y > 0).sum())}/{len(y)} without best {y.drop(y.idxmax()).mean():+.1%}; "
        f"beta {a[5][0]:.2f} alpha {a[0]:+.1%} (t {a[1]:.1f}); beyond calm and profit {a3[0]:+.1%} (t {a3[1]:.1f}); alpha SPY {s[0]:+.1%} (t {s[1]:.1f})"
    )
    print(f"{idea}{var} {p.tag} {fig}", flush=True)
    if save:
        log(
            idea,
            var,
            f"{p.tag} {x.index[0].date()} to {x.index[-1].date()}",
            "2nd agent engine: " + fig,
        )
    return m["x"]


def main(tags):
    keep = {}
    for tag in tags:
        p = Large() if tag == "L" else Panel(tag)
        base = pd.DataFrame(
            {
                "ewnf": run(p, ew_books(p, False), 0),
                "calm": run(p, calm_only(p)),
                "prof": run(p, prof_only(p)),
            }
        )
        base["spy"], base["rf"] = p.spy, p.rf
        base.to_parquet(OUT / f"base_{tag}.parquet")
        held, bk = {}, {}
        for t in p.signals:
            for k, s in features(p, t).items():
                if isinstance(s, tuple):
                    h = list(s[1].index[s[1].to_numpy(bool)])
                    if len(h) < 5:
                        h = []
                    b = {j: 1 / len(h) for j in h}
                    if not b:  # too few: hold the universe
                        u = scores(p, t)
                        u = u[~u["sector"].isin(NOT)]
                        b = {j: 1 / len(u) for j in u.index}
                    bk.setdefault(k, {})[t] = b
                    held.setdefault(k, []).append(len(h))
                else:
                    h = pick(s.dropna(), set(bk[k][max(bk[k])]) if k in bk else set())
                    bk.setdefault(k, {})[t] = {j: 1 / len(h) for j in h}
                    held.setdefault(k, []).append(len(h))
        for k, b in bk.items():
            keep[(tag, *k)] = judge(p, run(p, b), base, *k, np.mean(held[k]))
        if tag == "L":
            judge(p, run(p, his(p)), base, "US23", "c (rebuild)", 40)
    pd.DataFrame(keep).to_parquet(OUT / "batch_monthly.parquet")


if __name__ == "__main__":
    main(sys.argv[1:])
