"""Strategy registry: ``family`` in config -> module with ``tickers()`` and ``run()``.

To add a strategy family, write a module exposing
``tickers(params) -> list[str]`` and ``run(prices, params) -> StrategyOutput``
and register it here.
"""

from . import etf_tracking, momentum, pairs

REGISTRY = {
    "pairs": pairs,
    "momentum": momentum,
    "etf_tracking": etf_tracking,
}

__all__ = ["REGISTRY"]
