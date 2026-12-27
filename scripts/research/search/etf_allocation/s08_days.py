# ruff: noqa: E501
"""Decision day by weekday, shared by the neighbour checks."""
import pandas as pd


def days(ix, wd):
    """First session of the week at or after weekday ``wd`` (0 Monday, 4 Friday)."""
    ok = pd.Series(ix.weekday >= wd, ix)
    return ok & (ok.groupby(ix.to_period("W-FRI")).cumsum() == 1)
