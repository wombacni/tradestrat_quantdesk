# ruff: noqa: E501
"""Made-up transfers with a known answer for r05_flows.deposits (no network, no store)."""
import os

os.environ.setdefault("QUANTDESK_STORE", "/tmp")
import pandas as pd  # noqa: E402
from r05_flows import deposits  # noqa: E402

X = {"hotA": "A", "coldA": "A", "hotB": "B"}


def run(rows, n=1):
    x = pd.DataFrame(rows, columns=["n", "from", "to", "amount"]).assign(coin="K")
    d = deposits(x, X, n)
    return {(r.who, r.kind, r.route): (round(r.amount, 6), r.back) for r in d.itertuples()}


def test_origin_behind_deposit_address():
    got = run([(1, "fund", "dep", 100), (1, "dep", "hotA", 100)])
    assert got == {("fund", "one-way", "deposit address"): (100, 0)}


def test_filled_the_day_before_and_unseen_rest():
    got = run([(0, "fund", "dep", 60), (1, "dep", "hotA", 100)])
    assert got == {("fund", "one-way", "deposit address"): (60, 0), ("dep", "unseen", "deposit address"): (40, 0)}


def test_between_exchanges_and_inside_one():
    got = run([(1, "hotB", "hotA", 5), (1, "coldA", "hotA", 7), (1, "hotB", "dep", 9), (1, "dep", "hotA", 9)])
    assert got == {("hotB", "exchange", "between exchanges"): (5, 0), ("hotB", "exchange", "deposit address"): (9, 0)}


def test_two_way_and_leaving_again():
    got = run([(0, "hotA", "mm", 50), (1, "mm", "dep", 100), (1, "dep", "hotA", 100), (2, "hotA", "mm", 80)])
    assert got == {("mm", "two-way", "deposit address"): (100, 80)}


def test_nothing_of_later_days_changes_the_kind():
    a = [(1, "fund", "dep", 100), (1, "dep", "hotA", 100)]
    got = run(a + [(2, "hotA", "fund", 100), (3, "dep", "else", 900)])
    assert got == {("fund", "one-way", "deposit address"): (100, 100)}


def test_direct_sender_with_other_partners():
    got = run([(1, "fund", "hotA", 10), (1, "fund", "friend", 90)])
    assert got == {("fund", "one-way", "direct"): (10, 0)}


def test_hub():
    rows = [(0, "pool", f"p{i}", 1) for i in range(100)] + [(1, "pool", "dep", 30), (1, "dep", "hotA", 30)]
    assert run(rows) == {("pool", "hub", "deposit address"): (30, 0)}


def test_exchange_filling_its_own_deposit_address_is_left_out():
    assert run([(1, "coldA", "dep", 9), (1, "dep", "hotA", 9), (1, "fund", "dep", 1), (1, "dep", "hotA", 1)]) == {("fund", "one-way", "deposit address"): (1, 0)}
