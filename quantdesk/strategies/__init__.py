"""Strategy registry: ``family`` in config -> module.

Every module exposes ``SUMMARY`` (short plain-language description, or a dict per mode),
``REFERENCES`` (papers behind it), ``rules(params)`` (the parameters that drive entries and
exits, for the Setup tab) and either

- ``tickers(params)`` + ``run(prices, params) -> StrategyOutput`` (daily, weights), or
- ``INTRADAY = True``, ``intraday_tickers(params)`` + ``run_intraday(bars, params)``
  (intraday, daily P&L in ``StrategyOutput.returns``).
"""

from . import meanrev_index, opening, pairs, pairs_auto, pullback, qullamaggie, residual_reversal

REGISTRY = {
    "pairs": pairs,
    "pairs_auto": pairs_auto,
    "trend_pullback": pullback,
    "opening": opening,
    "qullamaggie": qullamaggie,
    "meanrev_index": meanrev_index,
    "residual_reversal": residual_reversal,
}

__all__ = ["REGISTRY"]
