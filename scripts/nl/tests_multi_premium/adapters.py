"""The sleeves on real data: ``adapter(end) -> inputs.SleeveInput``.

Per sleeve: its frozen loader, signal and engine options, everything cut at ``end`` before the
signal sees it, the cells run through the bench's own day loop (:func:`inputs.after_close`).
Nothing here registers a run, opens a result file or computes a statistic.

History (C17.2, C21). For ``end`` up to the sleeve's own ``dev_end`` the data is what its
``guard.dev_panel`` shows (crypto_trend and muni_cef_january get only their warm-up days before
``dev_start``). For a later ``end`` it is all history, as the sleeve's locked read used. On data
through 2018 the two give identical net returns from each ``dev_start`` on
(:func:`checks.convergence`), so one run per sleeve serves; run_locked.py checks it against both
saved paths.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from types import SimpleNamespace

import loaders_xasset as xa
import numpy as np
import pandas as pd
from bench import engine, guard, prereg, validate
from finish_t2.whole_shares import as_traded
from tests_crypto_trend import data as crypto_data
from tests_crypto_trend import sleeve as crypto_sleeve
from tests_mom_div import books as mom_books
from tests_mom_div import mom_signal, stockpanel
from tests_muni_cef_january import data as muni_data
from tests_muni_cef_january import rule as muni_rule
from tests_muni_cef_january import runner as muni_runner
from tests_rb_core import load as rb_load
from tests_rb_core import rule as rb_rule
from tests_tsy_eom import data as tsy_data
from tests_tsy_eom import rule as tsy_rule
from tests_xa_trend import load as xa_load
from tests_xa_trend import settings as xa_settings
from tests_xa_trend import stages as xa_stages

from quantdesk.strategies.momentum_rotation import tbill_daily
from tests_multi_premium import CANDIDATE
from tests_multi_premium.inputs import CRYPTO, CellRun, SleeveInput, after_close, crypto_input

AVERAGE = "average"
N30 = 30


def _text(day) -> str:
    return str(pd.Timestamp(day).date())


def cut(data: Mapping, end) -> dict:
    """``{"prices", "rf", "extra"}`` without any row dated after ``end``."""
    end = pd.Timestamp(end)
    return {"prices": data["prices"].loc[:end], "rf": data["rf"].loc[:end],
            "extra": {k: v.loc[:end] for k, v in (data.get("extra") or {}).items()}}


# ----------------------------------------------------------------------------------- loaders
def load_rb_core(end) -> dict:
    """``tests_rb_core.load.fetch_etf`` with the files and the rate cut at ``end``."""
    names = list(rb_rule.ETF.instruments())
    prices = xa.load_etf_panel("adj_close", names, end=_text(end))[names]
    return rb_load.etf_data(prices, rb_load.tbill_rates().loc[: pd.Timestamp(end)])


def load_xa_trend(end) -> dict:
    markets = xa_settings.load_settings().universes["broad31"].markets
    return xa_load.etf_fetch(markets)(None, _text(end))


def load_mom_div(end) -> dict:
    """The deciding panel (corrected prices, S&P 500, both volume series)."""
    return stockpanel.fetch(None, pd.Timestamp(end))


def load_crypto(end) -> dict:
    return crypto_data.make_fetch("main")(None, pd.Timestamp(end))


def load_tsy(end) -> dict:
    return tsy_data.etf_fetch()(None, pd.Timestamp(end))


def load_muni(end) -> dict:
    """The dataset's fetch (overlay of C3 included), which returns all it has: cut here."""
    pre = prereg.load("muni_cef_january")
    fetch = muni_data.fetcher(muni_data.default_sources(), list(pre.universe),
                              muni_rule.RULE["hedge_symbol"])
    return cut(fetch(None, pd.Timestamp(end)), end)


def load_sessions(end) -> pd.DatetimeIndex:
    """The exchange sessions of the book up to ``end``: the dates of SPY in the ETF table."""
    return xa.load_etf_panel("adj_close", ["SPY"], end=_text(end))["SPY"].dropna().index


def load_rates(end) -> pd.Series:
    """DTB3 as ``rb_core`` merges it, up to ``end``."""
    return rb_load.tbill_rates().loc[: pd.Timestamp(end)]


def load_etf_bars(names) -> pd.DataFrame:
    """The long ETF table of ``names`` with ALL dates: undoing the split adjustment needs the
    later split ratios (as in ``finish_t2/whole_shares.py``); the caller cuts."""
    return xa.load_etf_daily(list(names))


LOADERS: dict[str, Callable] = {
    "rb_core": load_rb_core, "xa_trend": load_xa_trend, "mom_div": load_mom_div,
    "crypto_trend": load_crypto, "tsy_eom": load_tsy, "muni_cef_january": load_muni,
    "sessions": load_sessions, "rates": load_rates, "etf_bars": load_etf_bars,
}


# ------------------------------------------------------------------------- the sleeves' rules
@dataclass(frozen=True)
class Rule:
    """One sleeve's frozen signal and engine options."""

    candidate: str      # whose pre-registration (grid, costs, cash, dev_start, dev_end)
    loader: str         # key of LOADERS
    signal: Callable    # () -> signal(panel, **cell)
    costs: Callable     # pre -> engine.Costs
    missing: str
    delisting: Mapping[str, float] = field(default_factory=dict)


def _costs(pre) -> engine.Costs:
    """The front matter's costs with the financing floor of protocol amendment A1."""
    return engine.Costs(bps=pre.costs["bps"], borrow_bps=pre.costs["borrow_bps"],
                        financing_spread=max(engine.FINANCING_FLOOR,
                                             pre.costs["financing_spread"]))


def _rb(sets) -> Callable:
    def build():
        pre = prereg.load("rb_core")
        return rb_rule.risk_signal(rb_rule.ETF, pre.dev_start, sets)
    return build


RULES: dict[str, Rule] = {
    "rb_core": Rule("rb_core", "rb_core", _rb(rb_rule.ASSET_SETS), _costs, "error"),
    "rb_core_no_gold": Rule("rb_core", "rb_core", _rb(rb_rule.WITHOUT_GOLD), _costs, "error"),
    "xa_trend": Rule("xa_trend", "xa_trend",
                     lambda: xa_stages.etf_signal(xa_settings.load_settings(), "long"), _costs,
                     "error"),
    "mom_div": Rule("mom_div", "mom_div", lambda: mom_signal.mom_weights, _costs, "hold",
                    {"*": mom_signal.RULE["delisting_return"]}),
    "tsy_eom": Rule("tsy_eom", "tsy_eom", lambda: tsy_rule.signal, _costs, "error"),
    "muni_cef_january": Rule("muni_cef_january", "muni_cef_january", lambda: muni_rule.signal,
                             muni_runner.costs_of, "hold", muni_runner.DELISTING),
}
NAMES = (*RULES, "mom_div_n30", "crypto_trend")


# -------------------------------------------------------------------------------- one raw run
@dataclass(frozen=True)
class Raw:
    """One run of a sleeve's cells on all dates of its data."""

    cells: tuple[dict, ...]
    prices: pd.DataFrame
    rf: pd.Series
    extra: dict
    orders: tuple[pd.DataFrame, ...]
    runs: tuple[CellRun, ...]

    def average(self, what: str) -> pd.Series:
        """Mean over the cells of ``net`` or ``net_2x`` (equal sub-accounts, as the engine)."""
        return sum(getattr(r, what) for r in self.runs) / len(self.runs)


def run_rule(rule: Rule, view) -> Raw:
    pre = prereg.load(rule.candidate)
    if (pre.lag, pre.ppy) != (1, 252):
        raise ValueError(f"{rule.candidate}: lag {pre.lag}, ppy {pre.ppy}; expected 1 and 252")
    signal = rule.signal()
    cells = tuple(validate.grid_cells(pre.grid))
    frames = tuple(signal(view, **cell) for cell in cells)
    runs = after_close(view.prices, view.rf, frames, rule.costs(pre), cash=pre.cash,
                       missing=rule.missing, delisting=dict(rule.delisting) or None)
    return Raw(cells, view.prices, view.rf, dict(view.extra), frames, tuple(runs))


# ----------------------------------------------------------------------------- the book input
def named_delisting(prices: pd.DataFrame, table: Mapping[str, float]) -> dict[str, float]:
    """``table`` (which may hold "*") as one entry per series that the sleeve's run treats as
    ended: the book mixes sleeves, so it gets no "*"."""
    if not table:
        return {}
    gone, value = engine.delisting_table(prices.to_numpy(dtype=float), list(prices.columns),
                                         dict(table))
    return {name: float(v) for name, at, v in zip(prices.columns, gone, value, strict=True)
            if at >= 0 and np.isfinite(v)}


def used_columns(raw: Raw) -> list[str]:
    """Instruments that any cell orders or holds."""
    used = np.zeros(raw.prices.shape[1], dtype=bool)
    for frame, run in zip(raw.orders, raw.runs, strict=True):
        used |= (run.held.to_numpy() != 0).any(axis=0)
        used |= (frame.reindex(columns=raw.prices.columns).fillna(0.0).to_numpy() != 0).any(axis=0)
    return list(raw.prices.columns[used])


def to_input(raw: Raw, start, *, delisting: Mapping[str, float] | None = None,
             cells: list[int] | None = None, columns: list[str] | None = None,
             traded: Callable | None = None) -> SleeveInput:
    """The sleeve (or the chosen ``cells`` of it) as the book's input; returns from ``start``.
    ``traded(prices) -> {"close", "dividend", "split"}``: as-traded tables of the columns."""
    chosen = range(len(raw.cells)) if cells is None else cells
    names = list(raw.prices.columns) if columns is None else columns
    prices = raw.prices[names]
    net, net_2x = (sum(getattr(raw.runs[k], what) for k in chosen) / len(chosen)
                   for what in ("net", "net_2x"))
    named = named_delisting(raw.prices, delisting or {})
    return SleeveInput(
        orders=[raw.orders[k].reindex(columns=names, fill_value=0.0) for k in chosen],
        held=[raw.runs[k].held[names] for k in chosen],
        net=net.loc[pd.Timestamp(start):], net_2x=net_2x.loc[pd.Timestamp(start):], prices=prices,
        delisting={n: v for n, v in named.items() if n in names},
        **(traded(prices) if traded else {}))


# ----------------------------------------------------------------------------- the sleeves
class Sleeves:
    """The adapters on one set of loaders. ``raw`` runs are kept per (sleeve, end)."""

    def __init__(self, loaders: Mapping[str, Callable] | None = None):
        self.loaders = {**LOADERS, **(loaders or {})}
        self._raw: dict = {}

    # data ------------------------------------------------------------------------------------
    def view(self, candidate: str, loader: str, end):
        """What a sleeve may see for a run that ends at ``end``: up to its ``dev_end`` the
        guard's development panel (its own warm-up rule), later all history."""
        end = pd.Timestamp(end)
        if end > pd.Timestamp(prereg.load(candidate).dev_end):
            return self.all_history(candidate, loader, end)
        load = self.loaders[loader]
        return guard.dev_panel(
            candidate, lambda start, last: cut(load(min(end, pd.Timestamp(last))), end))

    def all_history(self, candidate: str, loader: str, end):
        """All history up to ``end``, as the guard's locked panel shows it."""
        data = cut(self.loaders[loader](pd.Timestamp(end)), end)
        return SimpleNamespace(prices=data["prices"], rf=data["rf"], extra=data["extra"],
                               kind="locked",
                               eval_start=pd.Timestamp(prereg.load(candidate).dev_start),
                               eval_end=data["prices"].index[-1])

    def raw(self, name: str, end) -> Raw:
        end = pd.Timestamp(end)
        if (name, end) not in self._raw:
            rule = RULES[name]
            view = self.view(rule.candidate, rule.loader, end)
            self._raw[name, end] = run_rule(rule, view)
        return self._raw[name, end]

    # prices as traded, for the whole-share run of the development period ----------------------
    def _whole_shares(self, end) -> bool:
        return pd.Timestamp(end) <= pd.Timestamp(prereg.load(CANDIDATE).dev_end)

    def _etf_traded(self, prices: pd.DataFrame) -> dict:
        names = list(prices.columns)
        table = as_traded(self.loaders["etf_bars"](names))
        out = {k: table[k].reindex(index=prices.index, columns=names)
               for k in ("close", "dividend", "split")}
        return {"close": out["close"], "dividend": out["dividend"].fillna(0.0),
                "split": out["split"].fillna(1.0)}

    @staticmethod
    def _stock_traded(raw: Raw) -> Callable:
        def traded(prices: pd.DataFrame) -> dict:
            members = [c for c in prices.columns if c in raw.extra["member"].columns]
            close = raw.extra["close_raw"].reindex(columns=members)
            dividend, split = mom_books.derive_actions(prices[members], close)
            return {"close": close, "dividend": dividend, "split": split}
        return traded

    @staticmethod
    def _fund_traded(raw: Raw) -> Callable:
        def traded(prices: pd.DataFrame) -> dict:
            names = list(prices.columns)
            close = raw.extra["close_raw"][names]
            dividend, _ = muni_data.implied_dividends(prices, close)
            return {"close": close, "dividend": dividend,
                    "split": pd.DataFrame(1.0, index=prices.index, columns=names)}
        return traded

    # adapters ------------------------------------------------------------------------------
    def _plain(self, name: str, end, traded: Callable | None = None) -> SleeveInput:
        rule = RULES[name]
        raw = self.raw(name, end)
        if traded is None:
            traded = self._etf_traded
        return to_input(raw, prereg.load(rule.candidate).dev_start, delisting=rule.delisting,
                        traded=traded if self._whole_shares(end) else None)

    def rb_core(self, end) -> SleeveInput:
        return self._plain("rb_core", end)

    def rb_core_no_gold(self, end) -> SleeveInput:
        return self._plain("rb_core_no_gold", end)

    def xa_trend(self, end) -> SleeveInput:
        return self._plain("xa_trend", end)

    def tsy_eom(self, end) -> SleeveInput:
        return self._plain("tsy_eom", end)

    def muni_cef_january(self, end) -> SleeveInput:
        return self._plain("muni_cef_january", end,
                           self._fund_traded(self.raw("muni_cef_january", end)))

    def _stocks(self, end, cells: list[int] | None = None) -> SleeveInput:
        """Only instruments that some cell orders or holds (of some 900 in the panel)."""
        raw = self.raw("mom_div", end)
        return to_input(raw, prereg.load("mom_div").dev_start,
                        delisting=RULES["mom_div"].delisting, cells=cells,
                        columns=used_columns(raw),
                        traded=self._stock_traded(raw) if self._whole_shares(end) else None)

    def mom_div(self, end) -> SleeveInput:
        return self._stocks(end)

    def mom_div_n30(self, end) -> SleeveInput:
        """The two cells with n = 30 of the same runs."""
        cells = [k for k, c in enumerate(self.raw("mom_div", end).cells) if c["n"] == N30]
        return self._stocks(end, cells)

    # crypto ----------------------------------------------------------------------------------
    @staticmethod
    def crypto_on(view) -> dict:
        """One run of the crypto sleeve's frozen account on ``view``, from its ``dev_start``."""
        pre = prereg.load("crypto_trend")
        out = crypto_sleeve.held_weights(view, start=pre.dev_start, end=view.prices.index[-1])
        return {**out, "rf": view.rf}

    def crypto_run(self, end) -> dict:
        """``{"held", "daily", "rf"}`` of the frozen sleeve through ``end``, kept per end."""
        end = pd.Timestamp(end)
        if ("crypto_trend", end) not in self._raw:
            view = self.view("crypto_trend", "crypto_trend", end)
            self._raw["crypto_trend", end] = self.crypto_on(view)
        return self._raw["crypto_trend", end]

    def crypto_trend(self, end) -> SleeveInput:
        daily = self.crypto_run(end)["daily"][crypto_sleeve.AVERAGE]
        pre = prereg.load("crypto_trend")
        path = validate.Headline(
            "grid_average", daily[list(validate.DAILY_COLUMNS)], None, {}, pre.dataset, pre.ppy,
            pre.lag, "crypto_trend")
        return crypto_input(path, self.loaders["sessions"](end), CRYPTO)

    # the book ------------------------------------------------------------------------------
    def adapters(self, names=NAMES) -> dict[str, Callable]:
        return {name: getattr(self, name) for name in names}

    def rf(self, days: pd.DatetimeIndex) -> pd.Series:
        """The book's T-bill return on ``days``."""
        return tbill_daily(self.loaders["rates"](days[-1]), days).rename("rf")
