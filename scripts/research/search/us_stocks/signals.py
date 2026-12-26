"""Signals of the ideas in areas/us_stocks.md, as month x stock scores (higher = buy)."""

from __future__ import annotations

import numpy as np
import pandas as pd
from engine import OUT, SECTORS, Sample, mean_of, rank, within

FIN = (SECTORS.index("FINS"), SECTORS.index("REAL"))


def zero(x):
    return np.nan_to_num(x, nan=0.0)


class Signals:
    def __init__(self, s: Sample):
        self.s = s
        f = s.f
        self.fin = np.isin(s.sec, FIN)
        self.known = np.isfinite(f("operating_cash_flow_now"))
        with np.errstate(all="ignore"):
            self._build(f)

    def _build(self, f):
        s, nf = self.s, ~self.fin
        assets, ago = f("total_assets_now"), f("total_assets_ago")
        cfo, ni = f("operating_cash_flow_now"), f("net_income_now")
        rev = f("revenue_now")
        rd, intr = zero(f("research_and_development_now")), zero(f("interest_expense_now"))
        self.cbop = np.where(nf, (cfo + rd + intr) / assets, np.nan)
        rd0 = zero(f("research_and_development_ago"))
        cbop0 = (f("operating_cash_flow_ago") + rd0 + zero(f("interest_expense_ago"))) / ago
        gross = np.where(np.isfinite(f("gross_profit_now")), f("gross_profit_now"),
                         rev - f("cost_of_revenue_now"))
        gross0 = np.where(np.isfinite(f("gross_profit_ago")), f("gross_profit_ago"),
                          f("revenue_ago") - f("cost_of_revenue_ago"))
        self.gp = np.where(nf, gross / assets, np.nan)
        paid = zero(f("dividends_paid_now")) + zero(f("share_repurchase_now")) \
            - zero(f("stock_issued_now"))
        self.payout = np.where(self.known, paid / s.mcap, np.nan)
        self.shrink = -np.log(f("shares_diluted_weighted_now") / f("shares_diluted_weighted_ago"))
        self.shrink = np.where(np.abs(self.shrink) < np.log(3), self.shrink, np.nan)
        self.accr = -(ni - cfo) / assets
        self.growth = -(assets / ago - 1)
        self.rdm = np.where(rd > 0, rd / s.mcap, np.nan)
        # value
        equity = f("common_equity_now")
        equity = np.where(np.isfinite(equity), equity, f("total_equity_now"))
        fcf = np.where(nf, cfo - zero(f("capital_expenditure_now")), np.nan)
        sec = s.sec
        ok = np.where(s.ok, 1.0, np.nan)
        w = lambda x: within(x * ok, sec)                                       # noqa: E731
        self.w = w
        self.value = np.where(self.fin, mean_of(w(ni / s.mcap), w(equity / s.mcap)),
                              mean_of(w(ni / s.mcap), w(fcf / s.mcap), w(rev / s.mcap)))
        # fundamental momentum: changes over a year of the twelve-month figures
        self.fmom = mean_of(w((ni - f("net_income_ago")) / ago), w(rev / f("revenue_ago") - 1),
                            w(np.where(nf, gross / rev - gross0 / f("revenue_ago"), np.nan)),
                            w(np.where(nf, self.cbop - cbop0, np.nan)), least=2)
        self.quality = mean_of(w(self.cbop), w(self.accr), w(self.growth), w(ni / assets), least=2)
        # F-score (Piotroski), missing parts count as not met
        cr = f("current_assets_now") / f("current_liabilities_now")
        cr0 = f("current_assets_ago") / f("current_liabilities_ago")
        lev = zero(f("long_term_debt_now")) / assets
        lev0 = zero(f("long_term_debt_ago")) / ago
        parts = [ni > 0, cfo > 0, ni / assets > f("net_income_ago") / ago, cfo > ni, lev <= lev0,
                 cr > cr0, self.shrink >= -0.005, gross / rev > gross0 / f("revenue_ago"),
                 rev / assets > f("revenue_ago") / ago]
        self.fscore = np.sum([np.asarray(p, bool) for p in parts], axis=0)
        self.vol_rank = rank(np.where(s.ok, s.vol, np.nan))
        self.mom = s.mom

    # --------------------------------------------------------------------------- others
    def residual(self) -> np.ndarray:
        """Intercept over residual deviation of daily returns on the equal-weight universe, SPY
        and the stock's sector, sessions t-252 to t-21."""
        s = self.s
        out = np.full(s.mom.shape, np.nan)
        spy = pd.Series(s.funds[:, 0]).pct_change().to_numpy()
        for i, t in enumerate(s.rows):
            lo, hi = max(t - 251, 1), t - 20
            r = s.ret[lo:hi]
            good = s.ok[i] & (np.isfinite(r).mean(axis=0) > 0.95)
            r = np.nan_to_num(r)
            market = r[:, good].mean(axis=1)
            for g in np.unique(s.sec[i][good]):
                own = np.flatnonzero(good & (s.sec[i] == g))
                x = [np.ones(len(r)), market, spy[lo:hi]]
                if len(own) >= 8:
                    x.append(r[:, own].mean(axis=1))
                x = np.nan_to_num(np.column_stack(x))
                b, *_ = np.linalg.lstsq(x, r[:, own], rcond=None)
                e = r[:, own] - x @ b
                out[i, own] = b[0] / e.std(axis=0)
        return out

    def insiders(self, column: str) -> np.ndarray:
        t = pd.read_parquet(OUT / "insiders.parquet")
        return zero(self.s.by_company(t, column))

    def holders(self, column: str) -> np.ndarray:
        t = pd.read_parquet(OUT / "holders.parquet")
        t["breadth"] = t["n_managers"] / t["n_managers_before"] - 1
        t["net_new"] = (t["n_new"] - t["n_exits"]) / t["n_managers"]
        return self.s.by_company(t, column)
