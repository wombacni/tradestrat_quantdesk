# ruff: noqa: E501
"""Trend and turning-point toolkit: every method of docs/research/lines/high_return/trend_toolkit/SURVEY.md.

    from trend_toolkit import state, exposure
    state("ema_20_100", d)      # wanted share and confidence at each close, from data up to that close
    exposure("two_key", d)      # share held on each day: known at t-1, traded at the close of t, earns t+1

`d` is a frame with close, ret, rf and, where a tool needs them, open, high, low, volume (common.frame).
Settings: config/research/trend_toolkit.yaml. Nothing here reads a price file; data.py does.
"""

from __future__ import annotations

from .registry import SETTINGS, exposure, names, neighbours, state

__all__ = ["SETTINGS", "exposure", "names", "neighbours", "state"]
