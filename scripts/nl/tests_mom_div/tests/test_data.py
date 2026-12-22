"""Price corrections, membership frame, derived dividends and splits, comparison books."""

import books
import mom_signal
import numpy as np
import nyse_calendar as cal
import pandas as pd
import pytest
import stockpanel
from conftest import toy_data, toy_panel

from quantdesk.signals import total_return
from quantdesk.strategies import momentum_rotation as mr


def frame(closes, days=None):
    days = days if days is not None else pd.bdate_range("2011-12-19", periods=len(closes))
    close = np.array(closes, dtype=float)
    return pd.DataFrame({"close": close, "close_raw": 2 * close, "volume": 1000.0}, index=days)


def entry(day, action, value=None):
    out = {"ticker": "AAA", "date": pd.Timestamp(day), "action": action}
    return out if value is None else {**out, "value": value}


def test_set_return_scales_the_earlier_adjusted_closes_only():
    d = frame([10, 11, 5.5, 6.6])                                    # third day: broken spin-off
    out = stockpanel.apply_corrections(d, [entry("2011-12-21", "set_return", 0.02)])
    factor = 5.5 / (1.02 * 11)
    assert out["close"].tolist() == pytest.approx([10 * factor, 11 * factor, 5.5, 6.6])
    returns = out["close"].pct_change().iloc[1:]
    assert returns.tolist() == pytest.approx([0.1, 0.02, 0.2])
    pd.testing.assert_series_equal(out["close_raw"], d["close_raw"])
    pd.testing.assert_series_equal(out["volume"], d["volume"])
    neutral = stockpanel.apply_corrections(d, [entry("2011-12-21", "neutral")])
    assert neutral["close"].pct_change().iloc[2] == pytest.approx(0.0)


def test_corrections_drop_a_row_and_skip_dates_after_the_end():
    d = frame([10, 11, 12])
    out = stockpanel.apply_corrections(d, [entry("2011-12-20", "drop_row"),
                                           entry("2012-06-01", "set_return", 0.5)])
    assert out["close"].tolist() == [10, 12]
    with pytest.warns(UserWarning, match="not in the"):
        same = stockpanel.apply_corrections(d.drop(d.index[1]), [entry("2011-12-20", "neutral")])
    assert same["close"].tolist() == [10, 12]


def test_the_frozen_corrections_load():
    every = stockpanel.load_corrections()
    assert {"DHR", "EXPE", "JCI", "VTR", "XRX", "WBD"} <= set(every)


def test_membership_frame_equals_the_audit_function(monkeypatch):
    import loaders_store_audit as audit

    stamp = pd.Timestamp
    members = pd.DataFrame(
        {"ticker": ["A", "B", "OLD", "C"], "orig": ["A", "B", "OLD", "C"],
         "start": [stamp("2000-01-01"), stamp("2000-01-01"), stamp("2004-03-01"),
                   stamp("2004-01-10")],
         "end": [pd.NaT, stamp("2004-02-02"), pd.NaT, stamp("2004-04-01")]})
    wrong = pd.DataFrame({"label": ["OLD"], "index": ["sp500"], "start": [stamp("2004-03-15")],
                          "end": [stamp("2004-03-20")], "verdict": ["wrong"]})
    recovery = pd.DataFrame({"label": ["OLD"], "file": ["NEWFILE"], "index": ["sp500"],
                             "start": [stamp("2004-03-17")], "end": [pd.NaT]})
    monkeypatch.setattr(audit, "_membership", lambda index, root=None: members)
    monkeypatch.setattr(audit, "wrong_company_series", lambda: wrong)
    monkeypatch.setattr(audit, "recovery_map", lambda: recovery)
    days = pd.bdate_range("2004-01-02", "2004-04-30")
    out = stockpanel.membership_frame(days)
    for one in days:
        want = audit.filter_members(members, one, "sp500", wrong, recovery)
        assert set(out.columns[out.loc[one]]) == set(want), one
    assert out.loc["2004-03-16", "OLD"] == False  # noqa: E712
    assert out.loc["2004-03-18", "NEWFILE"] and not out.loc["2004-02-02", "B"]


def test_splits_and_dividends_from_two_price_series():
    days = pd.bdate_range("2020-01-06", periods=7)
    # as traded: flat 100, 2:1 split on day 2, dividend 1 on day 3, 1:8 reverse split day 4,
    # rounding noise on day 5, a hidden reverse split (price flat although 3 old = 2 new) day 6
    traded = np.array([100.0, 101.0, 50.5, 49.5, 396.0, 396.0, 400.0])
    total = np.array([1.0, 101 / 100, 1.0, (49.5 + 1) / 50.5, 1.0, 1.0 + 1e-6, 0.99])
    total[2] = 2 * 50.5 / 101
    total[4] = (396 / 8) / 49.5
    adjusted = 30 * np.cumprod(total)
    a = pd.DataFrame({"X": adjusted}, index=days)
    p = pd.DataFrame({"X": traded}, index=days)
    dividends, splits = books.derive_actions(a, p)
    assert splits["X"].tolist()[:6] == [1, 1, 2, 1, 0.125, 1]
    assert dividends["X"].tolist()[:6] == pytest.approx([0, 0, 0, 1.0, 0, 0])
    assert dividends["X"].iloc[6] == 0 and splits["X"].iloc[6] == pytest.approx(
        0.99 * 396 / 400)                        # negative cash: taken as a share ratio instead
    from bench import shares

    rebuilt = shares.total_return_prices(p.to_numpy(), dividends.to_numpy(), splits.to_numpy())
    got = rebuilt[1:, 0] / rebuilt[:-1, 0]
    assert got == pytest.approx(total[1:], abs=2e-6)


def test_split_and_dividend_over_a_gap():
    days = pd.bdate_range("2020-01-06", periods=4)
    a = pd.DataFrame({"X": [10.0, np.nan, np.nan, 10.5]}, index=days)
    p = pd.DataFrame({"X": [100.0, np.nan, np.nan, 52.5]}, index=days)
    dividends, splits = books.derive_actions(a, p)
    assert splits["X"].tolist() == [1, 1, 1, 2] and (dividends["X"] == 0).all()


def panel_for_books(end="2005-06-30", seed=5):
    days = cal.planned_sessions("2002-06-03", end)
    data = toy_data(days, n_stocks=15, seed=seed)
    return toy_panel(data, eval_start="2004-01-02"), data


def test_equal_weight_holds_every_eligible_name_on_the_fill_days():
    panel, _ = panel_for_books()
    ew = books.ew_weights(panel)
    strategy = mom_signal.mom_weights(panel, "raw", 4)
    assert ew.index.equals(strategy.index)
    m = mom_signal.market_of(panel)
    i = panel.prices.index.get_loc(ew.index[-1])
    names = m.names[mom_signal.eligible(m, i)]
    assert ew.iloc[-1][names].tolist() == pytest.approx([1 / len(names)] * len(names))
    assert ew.iloc[-1].sum() == pytest.approx(1.0)


def test_five_name_orders_are_the_live_rule_dated_one_day_before_the_fill():
    panel, data = panel_for_books()
    ours = books.five_name_weights(panel)
    names = data["extra"]["member"].columns
    close = panel.prices[names]
    member = data["extra"]["member"]
    plain = mr.rotation_weights(
        close, member, total_return(close, 126, 21),
        {"top_n": 5, "weighting": "inv_vol", "rebalance": "monthly", "buffer": 1.0,
         "lag": 1}).targets.dropna(how="all")
    month_ends = plain.index
    days = panel.prices.index
    assert [days[days.get_loc(d) + 1] for d in ours.index] == list(month_ends)
    np.testing.assert_allclose(ours[names].to_numpy(), plain.to_numpy())
    assert (ours.drop(columns=names) == 0).all().all()
    np.testing.assert_allclose(ours.sum(axis=1).loc["2004":], 1.0)


def test_five_name_orders_do_not_depend_on_where_the_data_ends():
    panel, data = panel_for_books()
    full = books.five_name_weights(panel)
    days = panel.prices.index
    month_end = days.get_loc(pd.Timestamp("2004-03-31"))
    for cut in (month_end - 5, month_end - 1, month_end):
        short = {**data, "prices": data["prices"].iloc[: cut + 1],
                 "rf": data["rf"].iloc[: cut + 1],
                 "extra": {k: v.iloc[: cut + 1] for k, v in data["extra"].items()}}
        got = books.five_name_weights(toy_panel(short, eval_start="2004-01-02"))
        pd.testing.assert_frame_equal(got, full.loc[: days[cut]])
    assert days[month_end - 1] in full.index  # decided the day before the month end


@pytest.mark.parametrize("signal", [books.ew_weights, books.five_name_weights])
def test_books_have_no_look_ahead(signal):
    from bench import probes

    panel, _ = panel_for_books(end="2004-12-31")
    out = probes.lookahead(signal, panel, {}, cuts=8)
    assert out.ok, out.message()
    assert not [w for w in out.warnings if "ends on" in w], out.warnings


# ------------------------------------------------------------- shares actually traded (C11)
SHARES = 1000.0          # shares that change hands on every made-up day


def vendor_file(traded, splits=None, cash=None):
    """A store file as the vendor builds it: split entries {row: ratio} and cash amounts
    {row: cash per new share}; ``close`` is adjusted for both, ``volume`` for the splits."""
    traded = np.array(traded, dtype=float)
    days = pd.bdate_range("2020-01-06", periods=len(traded), name="date")
    splits, cash = splits or {}, cash or {}
    ratio, keep = np.ones(len(traded)), np.ones(len(traded))
    for row, one in splits.items():
        ratio[row] = one
    for row, one in cash.items():
        keep[row] = 1.0 - one / (traded[row - 1] / ratio[row])
    later = np.append(np.cumprod(ratio[::-1])[::-1][1:], 1.0)
    paid = np.append(np.cumprod(keep[::-1])[::-1][1:], 1.0)
    close = traded / later * paid
    frame = pd.DataFrame({"open": close, "high": close, "low": close, "close": close,
                          "volume": SHARES * later, "close_raw": traded}, index=days)
    return frame, later


#: a dividend, a 2:1 split, a spin-off booked as 2.376, a 1:8 reverse split, a large cash
#: distribution, a 5% stock dividend, another dividend
TRADED = [50.0, 50.4, 50.1, 49.0, 49.3, 49.9, 25.1, 25.3, 24.9, 10.6, 10.7, 10.5,
          83.0, 84.1, 83.6, 71.9, 72.4, 68.9, 69.3, 68.1]
SPLITS = {6: 2.0, 9: 2.376, 12: 0.125, 17: 1.05}
CASH = {3: 1.25, 15: 12.0, 19: 0.70}


def write(tmp_path, ticker, frame):
    from quantdesk import store

    store.write_daily(ticker, frame, tmp_path / "store")


def test_later_split_product_counts_splits_and_not_cash(tmp_path):
    frame, later = vendor_file(TRADED, SPLITS, CASH)
    write(tmp_path, "AAA", frame)
    got = stockpanel.later_split_product("AAA", frame.index[-1], tmp_path / "store")
    assert got.index.equals(frame.index)
    np.testing.assert_allclose(got.to_numpy(), later, rtol=1e-12)
    np.testing.assert_allclose(frame["close_raw"] * frame["volume"] / got,
                               np.array(TRADED) * SHARES, rtol=1e-6)
    assert stockpanel.later_split_product("NOFILE", frame.index[-1], tmp_path / "store").empty


def test_later_split_product_does_not_depend_on_the_end(tmp_path):
    frame, later = vendor_file(TRADED, SPLITS, CASH)
    write(tmp_path, "AAA", frame)
    for row in (2, 3, 4, 5, 6, 7, 8, 9, 11, 12, 14, 15, 16, 18):  # around splits and dividends
        end = frame.index[row]
        got = stockpanel.later_split_product("AAA", end, tmp_path / "store")
        assert got.index[-1] == end                      # nothing dated after the end comes out
        np.testing.assert_allclose(got.to_numpy(), later[: row + 1], rtol=1e-12)
    # a file that stops earlier knows fewer later splits: its volume is on that basis, too
    short, short_later = vendor_file(TRADED[:8], {6: 2.0}, {3: 1.25})
    write(tmp_path, "BBB", short)
    got = stockpanel.later_split_product("BBB", short.index[4], tmp_path / "store")
    np.testing.assert_allclose(got.to_numpy(), short_later[:5])
    np.testing.assert_allclose(short["close_raw"][:5] * short["volume"][:5] / got,
                               np.array(TRADED[:5]) * SHARES, rtol=1e-6)


@pytest.mark.parametrize("step, before, want", [
    (2.0000001, 80.0, 2.0), (1.5, 33.0, 1.5), (1.25, 71.4, 1.25), (0.125, 10.0, 0.125),
    (1.05, 66.55, 1.05), (2.376, 66.29, 2.376), (1.046, 127.13, 1.046), (0.9434, 41.44, 0.9434),
    (20.0, 2000.0, 20.0), (1.004, 80.0, None), (1.0, 80.0, None),
    (100.9 / (100.9 - 0.90), 100.9, None),      # 90 cents: the step happens to be 1.009
    (86.0 / (86.0 - 16.50), 86.0, None),        # a large cash distribution
    (100.0 / 99.0 * 1.0001, 100.0, None),       # neither a ratio nor a cash amount
])
def test_split_ratio(step, before, want):
    got = stockpanel.split_ratio(step, before)
    assert got == (None if want is None else pytest.approx(want, rel=1e-12))


def test_split_and_cash_on_one_day_need_the_table(tmp_path, monkeypatch):
    frame, later = vendor_file([60.0, 61.0, 62.0, 122.0, 121.0], {3: 0.5}, {3: 4.06})
    write(tmp_path, "AAA", frame)
    end = frame.index[-1]
    monkeypatch.setattr(stockpanel, "load_volume_splits", lambda: {})
    assert (stockpanel.later_split_product("AAA", end, tmp_path / "store") == 1.0).all()
    monkeypatch.setattr(stockpanel, "load_volume_splits",
                        lambda: {"AAA": [(frame.index[3], 0.5)]})
    got = stockpanel.later_split_product("AAA", end, tmp_path / "store")
    np.testing.assert_allclose(got.to_numpy(), later)


def test_the_volume_split_table_reads():
    table = stockpanel.load_volume_splits()
    assert table["EXPE"] == [(pd.Timestamp("2011-12-21"), 0.5)]
    assert all(ratio > 0 for entries in table.values() for _, ratio in entries)


@pytest.mark.filterwarnings("ignore::UserWarning")
def test_fetch_holds_both_dollar_volumes_and_the_traded_one_ignores_the_end(tmp_path, monkeypatch):
    frame, _ = vendor_file(TRADED, SPLITS, CASH)
    write(tmp_path, "AAA", frame)
    days = frame.index
    monkeypatch.setattr(stockpanel, "calendar", lambda end, root=None: days[days <= end])
    monkeypatch.setattr(stockpanel, "membership_frame",
                        lambda d, index="sp500", root=None: pd.DataFrame(True, d, ["AAA"]))
    monkeypatch.setattr(stockpanel.loaders_xasset, "load_etf_panel",
                        lambda field, names, end=None: pd.DataFrame(1.0, days, names).loc[:end])
    monkeypatch.setattr(stockpanel.store, "read_rates",
                        lambda root=None: pd.DataFrame(index=days))
    monkeypatch.setattr(stockpanel, "tbill_daily", lambda rates, d: pd.Series(0.0, d))
    true = np.array(TRADED) * SHARES
    for build in (stockpanel.fetch, stockpanel.fetch_uncorrected):
        for row in (7, len(days) - 1):
            out = build(None, days[row])["extra"]
            np.testing.assert_allclose(out["dollar_volume_traded"]["AAA"], true[: row + 1],
                                       rtol=1e-6)
            np.testing.assert_allclose(out["dollar_volume"]["AAA"],
                                       (frame["close"] * frame["volume"])[: row + 1], rtol=1e-6)
    # the series as first frozen is another one: dividends shrink its old days
    assert out["dollar_volume"]["AAA"].iloc[0] < 0.85 * true[0]
