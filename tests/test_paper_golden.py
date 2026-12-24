"""Golden test: the orders of the trade job for a fixed input. ``paper_golden_orders.json`` was
written by the code as it was before the execution log (24 Dec 2026), so logging must not change a
single order, size, id or intent. The config is a frozen copy. No network.

Everything is compared exactly except the last digits of floats: sums of money differ in the 16th
digit between the owner's Mac (ARM) and the CI server (x86)."""

from __future__ import annotations

import json
import math
import os
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

import pytest
import yaml
from test_paper import OPEN_CLOCK, FakeAlpaca, args, paper_env  # noqa: F401
from test_paper_missing import DAY2, Day2, book

from quantdesk import paper as P
from quantdesk import paper_log as PL

_dumps = json.dumps
FIX = Path(__file__).parent / "fixtures"
CFG = {**yaml.safe_load((FIX / "paper_golden_config.yaml").read_text()), "start": "2026-12-14"}
GOLDEN = FIX / "paper_golden_orders.json"


class MonthEnd(Day2):
    def calendar(self, start, end):
        return [{"date": d} for d in ("2026-12-14", "2026-12-15")]


def run(tmp_path, second) -> str:
    hist = tmp_path / "paper"
    P.approve(CFG, P.book_ids(CFG), "tester", "sha", hist=hist)
    out = {}
    c = FakeAlpaca(OPEN_CLOCK, read_only=False)
    P.cmd_trade(CFG, args(execute=True), client=c, out=lambda *_: None)
    got = {o.symbol: o.qty // 2 for o in c.submitted}
    _, pos = book("2026-12-14", c.submitted, got, datetime(2026, 12, 14, 22, tzinfo=UTC), hist)
    c2 = second(DAY2, read_only=False, positions=pos)
    P.cmd_trade(CFG, args(execute=True), client=c2, out=lambda *_: None)
    for day, client in (("2026-12-14", c), ("2026-12-15", c2)):
        doc = P.load_intents(CFG, hist)[day]
        doc.pop("books")
        out[day] = {"submitted": [asdict(o) for o in client.submitted], "intents_file": doc}
    return json.dumps(out, indent=1, sort_keys=True) + "\n"


def difference(a, b, where="") -> str | None:
    """First place where two JSON documents differ (floats: a
    millionth of a dollar, or relative 1e-12), else None."""
    if type(a) is not type(b):
        return f"{where}: {a!r} != {b!r}"
    if isinstance(a, dict):
        if list(a) != list(b):
            return f"{where}: keys {sorted(set(a) ^ set(b))}"
        return next((d for k in a if (d := difference(a[k], b[k], f"{where}/{k}"))), None)
    if isinstance(a, list):
        if len(a) != len(b):
            return f"{where}: {len(a)} != {len(b)} items"
        return next((d for i, (x, y) in enumerate(zip(a, b, strict=True))
                     if (d := difference(x, y, f"{where}/{i}"))), None)
    same = math.isclose(a, b, rel_tol=1e-12, abs_tol=1e-6) if isinstance(a, float) else a == b
    return None if same else f"{where}: {a!r} != {b!r}"


def test_the_comparison_sees_one_share_and_ignores_the_last_digit():
    a = {"qty": 18, "equity": 1839.0329870947453, "o": [{"id": "x"}]}
    assert difference(a, {**a, "equity": 1839.032987094745}) is None
    assert difference(a, {**a, "equity": 1839.0330}) and difference(a, {**a, "qty": 19})
    assert difference(a, {**a, "o": []}) and difference(a, {**a, "o": [{"id": "y"}]})


def check(name, text):
    if os.environ.get("WRITE_GOLDEN"):
        old = json.loads(GOLDEN.read_text()) if GOLDEN.exists() else {}
        old[name] = text
        GOLDEN.write_text(json.dumps(old, indent=1, sort_keys=True) + "\n")
    assert difference(json.loads(text), json.loads(json.loads(GOLDEN.read_text())[name])) is None


class Boom:
    """A quote that raises whatever is asked of it."""

    def get(self, *a):
        raise RuntimeError("boom")


@pytest.mark.parametrize("what", ["quotes", "quote_row", "target", "submitted", "dump"])
def test_orders_and_records_are_unchanged_when_the_log_fails(paper_env, tmp_path,  # noqa: F811
                                                             monkeypatch, what):
    def boom(*a, **k):
        raise RuntimeError("boom")

    if what == "quotes":
        real = FakeAlpaca.snapshots
        monkeypatch.setattr(FakeAlpaca, "snapshots", lambda self, s, feed: {
            k: {**v, "latestQuote": Boom()} for k, v in real(self, s, feed).items()})
    elif what == "dump":
        monkeypatch.setattr(PL.json, "dumps", lambda *a, **k: boom() if k.get("allow_nan") is False
                            and k.get("default") is None else _dumps(*a, **k))
    elif what == "quote_row":
        monkeypatch.setattr(PL, "quote_row", boom)
    else:
        monkeypatch.setattr(PL, "_now" if what == "submitted" else "_num", boom)
    check("retry", run(tmp_path, Day2))


def test_orders_of_a_retry_day_are_unchanged(paper_env, tmp_path):  # noqa: F811
    check("retry", run(tmp_path, Day2))


def test_orders_of_a_month_end_are_unchanged(paper_env, tmp_path):  # noqa: F811
    check("month_end", run(tmp_path, MonthEnd))
