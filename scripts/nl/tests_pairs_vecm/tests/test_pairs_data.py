"""The loaders. The fund loader is tried on the real store, **up to 2016-12-30 only**, and only
columns, first dates and group labels are looked at (no price after that day, no return)."""

import pandas as pd
import pytest
from tests_pairs_vecm import data
from tests_pairs_vecm.rule import RULE

END = pd.Timestamp("2016-12-30")


def test_the_frozen_groups():
    groups = data.fund_groups()
    assert len(groups) == 60 and data.BENCH in groups
    sizes = pd.Series(groups).value_counts().to_dict()
    assert sizes == {"developed": 14, "broad_us": 10, "emerging": 8, "technology_health": 8,
                     "consumer_industry": 8, "energy_materials": 6, "financials_property": 6}
    assert RULE["funds"]["closes_needed"] == 253


def test_fund_loader(monkeypatch):
    import loaders_xasset

    monkeypatch.delenv("QUANTDESK_STORE")            # the store of the main checkout
    try:
        loaders_xasset.load_etf_meta()
    except (FileNotFoundError, OSError):
        pytest.skip("no ETF store on this machine")
    out = data.fetch_funds(None, END)
    prices, extra = out["prices"], out["extra"]
    assert list(prices.columns) == sorted(data.fund_groups())
    assert prices.index.is_monotonic_increasing and prices.index[-1] == END
    assert out["rf"].index.equals(prices.index) and out["rf"].notna().all()
    assert out["static"] == ("sector",) and dict(extra["sector"]) == data.fund_groups()
    for key in ("member", "close_raw", "dollar_volume_traded"):
        assert extra[key].index.equals(prices.index)
        assert list(extra[key].columns) == list(prices.columns)
    first = prices.apply(pd.Series.first_valid_index)
    assert first.max() <= pd.Timestamp("2006-06-22")        # the youngest of the sixty
    for name in prices:                                      # no hole after the first date
        assert prices[name].loc[first[name]:].notna().all()
    assert (extra["close_raw"].notna() == prices.notna()).all().all()
