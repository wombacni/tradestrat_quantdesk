"""``trade --missing-only``: buy the shares ordered and not filled while the market is open, on the
paper address only, without any rule decision or signal record. No network."""

from __future__ import annotations

import copy

import pytest
from test_paper import CFG, FakeAlpaca, args, paper_env  # noqa: F401
from test_paper_missing import first_day

from quantdesk import paper as P

MORNING = {"is_open": True, "timestamp": "2026-12-15T11:00:00-05:00",
           "next_close": "2026-12-15T16:00:00-05:00", "next_open": "2026-12-16T09:30:00-05:00"}


class Paper(FakeAlpaca):
    base, tif = P.PAPER_URL, "day"

    def calendar(self, start, end):
        return [{"date": d} for d in ("2026-12-14", "2026-12-15", "2026-12-16")]


def run(client, execute=True, cfg=CFG):
    log: list[str] = []
    a = args(execute=execute, ignore_window=not execute, missing_only=True)
    return P.cmd_trade(cfg, a, client=client, out=log.append), "\n".join(log)


@pytest.fixture
def unfilled(paper_env, tmp_path):  # noqa: F811
    """Day 1 traded and nothing filled: every ordered share is missing."""
    sent, _, _, _ = first_day(tmp_path, lambda o: 0)
    return {o.symbol: o.qty for o in sent}


def test_sends_the_missing_shares_and_records_no_signal(unfilled, tmp_path):
    c = Paper(MORNING, read_only=False)
    rc, _ = run(c)
    assert rc == 0 and {o.symbol: o.qty for o in c.submitted} == unfilled
    assert not P.signals_path(CFG, "2026-12-15").exists()
    doc = P.load_intents(CFG, tmp_path / "paper")["2026-12-15"]
    assert doc["decided"] == [] and doc["cash_transfers"] == {}


def test_market_closed_refuses(unfilled):
    for execute in (True, False):
        c = Paper({**MORNING, "is_open": False}, read_only=not execute)
        rc, log = run(c, execute)
        assert rc == 2 and c.submitted == [] and "closed" in log


def test_nothing_missing_sends_nothing(paper_env, tmp_path):  # noqa: F811
    first_day(tmp_path, lambda o: o.qty)
    c = Paper(MORNING, read_only=False)
    rc, _ = run(c)
    assert rc == 0 and c.submitted == []
    assert "2026-12-15" not in P.load_intents(CFG, tmp_path / "paper")


def test_a_symbol_ordered_today_is_not_ordered_again(unfilled):
    first = sorted(unfilled)[0]
    today = [{"symbol": first, "status": "filled", "client_order_id": f"qd-2026-12-15-n-{first}"}]
    c = Paper(MORNING, read_only=False, orders=today)
    run(c)
    assert {o.symbol for o in c.submitted} == set(unfilled) - {first}


def test_preview_sends_and_writes_nothing(unfilled, tmp_path):
    c = Paper(MORNING)                                  # read-only: submit would raise
    rc, log = run(c, execute=False)
    assert rc == 0 and c.submitted == [] and f"{len(unfilled)} net order(s) it would send" in log
    assert "2026-12-15" not in P.load_intents(CFG, tmp_path / "paper")


@pytest.mark.parametrize("url", [
    "https://api.alpaca.markets",
    "https://paper-api.alpaca.markets@api.alpaca.markets",
])
def test_any_address_but_the_paper_one_is_refused(unfilled, url):
    cfg = copy.deepcopy(CFG)
    cfg["alpaca"]["paper_base_url"] = url
    c = Paper(MORNING, read_only=False)
    rc, log = run(c, cfg=cfg)                           # from the configuration
    assert rc == 2 and c.submitted == [] and "paper address" in log
    c.base = url                                        # from the client
    rc, log = run(c)
    assert rc == 2 and c.submitted == [] and "paper address" in log
    with pytest.raises(ValueError):
        P.Alpaca("k", "s", cfg)
