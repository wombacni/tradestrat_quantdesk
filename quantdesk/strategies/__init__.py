"""Strategy registry: ``family`` in config -> module.

Every module exposes ``SUMMARY`` (short plain-language description, or a dict per mode),
``REFERENCES`` (papers behind it), ``rules(params)`` (the parameters that drive entries and
exits, for the Setup tab) and either

- ``tickers(params)`` + ``run(prices, params) -> StrategyOutput`` (daily, weights), or
- ``INTRADAY = True``, ``intraday_tickers(params)`` + ``run_intraday(bars, params)``
  (intraday, daily P&L in ``StrategyOutput.returns``).
"""

from . import opening, pairs, pullback

REGISTRY = {
    "pairs": pairs,
    "trend_pullback": pullback,
    "opening": opening,
}

__all__ = ["REGISTRY"]
