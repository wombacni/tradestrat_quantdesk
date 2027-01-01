# ruff: noqa: E501
"""events_flow-r10: the old blocks come back, a made-up week by hand, no day after 2024, order of the load."""

import os
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

if "QUANTDESK_STORE" not in os.environ:
    pytest.skip("needs the store", allow_module_level=True)

import r05_load  # noqa: E402
import r10_load as weeks  # noqa: E402
import r10_look as look  # noqa: E402

D, H = pd.Timedelta(days=1), pd.Timedelta(hours=1)
if not (weeks.OLD / "step2_drawn_.parquet").exists():
    pytest.skip("needs the store", allow_module_level=True)


# ------------------------------------------------------------------------ the drawn weeks
def test_draw_is_the_lot_alone_and_keeps_its_distance():
    t = weeks.draw(weeks.judged_days())
    assert list(t.day) == weeks.weeks()  # the file is what the seed gives
    days, old = pd.DatetimeIndex(t.day).sort_values(), weeks.judged_days()
    assert min(np.diff(days)) >= np.timedelta64(7, "D")
    assert min(abs(a - b) for a in days for b in old) >= 7 * D
    # holding weeks in hours: none shares an hour with an old one or with another new one
    held = lambda d: set(pd.date_range(d + D + H, periods=168, freq="h"))  # noqa: E731
    seen = set().union(*(held(d) for d in old))
    for d in days:
        assert not seen & held(d)
        seen |= held(d)
    assert max(seen) < pd.Timestamp("2024-12-31 23:00")


def test_no_file_after_2024():
    names = [f for d in weeks.weeks() for f in weeks.files(d)]
    assert len(set(names)) == len(names) == 2 * len(weeks.weeks())
    assert min(names) >= "2021-01-01" and max(names) <= "2024-12-31"


def test_the_load_follows_the_lot(tmp_path, monkeypatch):
    asked = []

    def store(day):
        asked.append(day)
        if len(asked) == 7:
            return r05_load.get("nowhere")
        row = dict(day=day, fetched=1, stored=1, first=f"{day} 00:00:11", last=f"{day} 23:59:59")
        with (tmp_path / "ledger.jsonl").open("a") as h:
            h.write(weeks.json.dumps(row | dict(kept=5 if len(asked) != 2 else 0, seconds=1)) + "\n")
        return row | dict(seconds=1)

    def refuse(*a, **k):
        raise SystemExit("refused: 403, stopped")

    monkeypatch.setattr(weeks, "NEW", tmp_path)
    monkeypatch.setattr(weeks, "CLOCK", weeks.datetime(2100, 1, 1, tzinfo=weeks.UTC))
    monkeypatch.setattr(r05_load, "OUT", tmp_path)
    monkeypatch.setattr(r05_load, "store", store)
    monkeypatch.setattr(r05_load, "get", refuse)
    assert weeks.load().startswith("refusal")
    lot = [f for d in weeks.weeks() for f in weeks.files(d)]
    assert asked == lot[:7]  # one refusal ends it, whatever the files held
    assert weeks.complete() == weeks.weeks()[1:3]  # an empty file makes no week


# ----------------------------------------------------------------------------- old blocks
@pytest.fixture(scope="module")
def old():
    return look.old_blocks()[0]


def test_old_blocks_to_the_digit(old):
    j = look.common.judge(old["rule"], a_year=52)
    twice = look.common.judge(old["double"], a_year=52)
    # notes/models-r10_looks.jsonl, line of the card
    assert j["t"] == pytest.approx(1.652521210177348, rel=1e-12)
    assert j["lead_a_year"] == pytest.approx(0.6302430716291992, rel=1e-12)
    assert twice["t"] == pytest.approx(1.4725445297937696, rel=1e-12)
    assert (old["rule"] - old["rival"]).mean() == pytest.approx(0.015748477275042867, rel=1e-12)
    assert old["positions"] == 1066


def test_other_rounding_is_the_checkers(old):
    # models-r10_check_events.md: 0.714% a block, t 0.89, ratio 1.31, 1,108 positions; his price of
    # 01:00 is the bar before (0.002 points beside ours with the same rounding)
    j = look.common.judge(old["rounded"], a_year=52)
    assert old["positions_rounded"] == 1108
    assert old["rounded"].mean() * 100 == pytest.approx(0.714, abs=0.005)
    assert j["t"] == pytest.approx(0.89, abs=0.01) and j["ratio"] == pytest.approx(1.31, abs=0.015)
    assert look.rule.fifth_sides(np.arange(28.0), 5).sum() == 0  # the rule itself is back
    assert (look.rule.fifth_sides(np.arange(28.0), 5) > 0).sum() == 5


def test_two_files_give_the_saved_reading():
    saved = pd.read_parquet(weeks.OLD / "step2_drawn_.parquet")
    c, w, m = look.flows.contracts(), look.flows.wallets(), look.flows.market()
    key = ["coin", "who", "kind", "route"]
    for day in ("2021-02-17", "2022-10-07", "2024-11-03"):  # first judged days of three blocks
        d = look.week_rows(pd.Timestamp(day), weeks.OLD, c, w, m).sort_values(key)
        s = saved[saved.day == day].sort_values(key)
        assert len(d) == len(s) > 0
        both = [*key, "amount", "usd", "trade", "med", "ret", "past", "sd", "px", "day"]
        pd.testing.assert_frame_equal(
            d[both].reset_index(drop=True), s[both].reset_index(drop=True), check_dtype=False, rtol=1e-12
        )


# ------------------------------------------------------------------- a made-up week by hand
def made_up(tmp_path: Path, n=28, taken=1e9):
    """28 coins, three senders each; i+1 thousand of coin i reach the exchange at a price of 1 dollar,
    and each sender gives a quarter as much to somebody else (else he would count as a deposit
    address). The controls are drawn apart from it. From 01:00 of d+1 a coin gains or loses only as `after`."""
    day = pd.Timestamp("2023-03-29")
    rng = np.random.default_rng(3)
    names = [f"M{i:02d}USDT" for i in range(n)]
    c = pd.DataFrame(
        {
            "symbol": names,
            "contract": [f"0x{i + 1:040x}" for i in range(n)],
            "decimals": 6.0,
            "from": None,
            "to": None,
        }
    )
    b = lambda k: bytes.fromhex(f"{k:040x}")  # noqa: E731
    (tmp_path / "days").mkdir()
    rows = [(b(i + 1), b(10_000 + 10 * i + s), b(999), (i + 1) * 1e9 / 3, 50) for i in range(n) for s in range(3)]
    rows += [(t, f, b(5_000 + k), v / 4, 60) for k, (t, f, _, v, _) in enumerate(rows)]
    t = pd.DataFrame(rows, columns=["token", "from", "to", "value", "second"])
    t.to_parquet(tmp_path / "days" / f"{day:%Y-%m-%d}.parquet")
    # the day before: the first coin's sender took `taken` out of the exchange (1e9: two-way)
    before = pd.DataFrame([(b(1), b(999), b(10_000), taken, 5)], columns=t.columns)
    before.to_parquet(tmp_path / "days" / f"{day - D:%Y-%m-%d}.parquet")
    one = lambda v: pd.DataFrame([v], index=[day], columns=names)  # noqa: E731
    market = dict(px=one([1.0] * n), med=one([1e6] * n), ok=one([True] * n), trade=one(rng.uniform(5e5, 2e6, n)))
    market |= {k: one(rng.normal(0, 0.05, n)) for k in ("ret", "past", "sd")}
    hours = pd.date_range("2023-03-01", "2023-04-30 23:00", freq="h")
    after = rng.normal(0, 0.1, n)
    e = int((day + D + H - hours[0]) / H)
    price = np.ones((n, len(hours)))
    price[:, e + 5 :] = (1 + after)[:, None]
    price[:, : e - 3] = 7.0  # before the entry: must not matter
    fund = np.zeros_like(price)
    fund[:, e + 7] = 0.001  # settled inside the week
    fund[:, e] = 0.5  # settled as we enter: not ours
    h = look.rule.Hours(np.array(names), hours, price, price, price, price * 0 + 1e6, fund)
    return day, c, market, h, after


def test_a_week_by_hand(tmp_path):
    day, c, m, h, after = made_up(tmp_path)
    dep = look.week_rows(day, tmp_path, c, {f"{999:040x}": "X"}, m)
    assert set(dep.kind[dep.coin == "M00USDT"]) == {"two-way", "one-way"}  # so two one-way senders
    bill = pd.Series(0.0001, pd.date_range("2023-01-01", "2023-12-31"))
    f = look.figures(dep[look.USED], h, bill, {day: 0})
    # by hand: M00 falls out (two senders). Ranks of the deposits 1..27 less a line on four ranks
    rank = lambda v: np.argsort(np.argsort(v)) + 1.0  # noqa: E731
    q = {k: m[k].iloc[0].to_numpy()[1:] for k in ("trade", "ret", "past", "sd")}
    a = np.column_stack([np.ones(27), *(rank(q[k]) for k in q)])
    y = np.arange(1, 28.0)
    rest = y - a @ np.linalg.solve(a.T @ a, a.T @ y)
    got = after[1:]
    for k, name in ((5, "rule"), (5, "rounded")):
        order = np.argsort(rest)
        buy, sell = got[order[:k]].mean(), got[order[-k:]].mean()
        hand = 0.5 * buy - 0.5 * sell - 2 * 6.6e-4 - 0.0001 * 7 * 0.5  # funding falls out
        assert f[name][0] == pytest.approx(hand, abs=1e-12)
    order = np.argsort(q["past"])
    hand = 0.5 * got[order[:5]].mean() - 0.5 * got[order[-5:]].mean() - 2 * 6.6e-4 - 0.00035
    assert f["rival"][0] == pytest.approx(hand, abs=1e-12)
    assert f["double"][0] == pytest.approx(f["rule"][0] - 2 * 6.6e-4, abs=1e-12)


def test_other_rounding_takes_six_of_28(tmp_path):
    day, c, m, h, _ = made_up(tmp_path, taken=1e6)  # too little to be two-way: all 28 coins count
    dep = look.week_rows(day, tmp_path, c, {f"{999:040x}": "X"}, m)
    f = look.figures(dep[look.USED], h, pd.Series(0.0, pd.date_range("2023-01-01", "2023-12-31")), {day: 0})
    assert (f["positions"], f["positions_rounded"]) == (10, 12)


def test_a_week_without_enough_coins_counts_as_zero(tmp_path):
    day, c, m, h, _ = made_up(tmp_path)
    dep = look.week_rows(day, tmp_path, c, {f"{999:040x}": "X"}, m)
    bill = pd.Series(0.0, pd.date_range("2023-01-01", "2023-12-31"))
    f = look.figures(dep[look.USED], h, bill, {day: 0, day + 7 * D: 1})
    assert len(f["rule"]) == 2 and f["rule"][0] != 0 and f["rule"][1] == 0


def test_lines():
    good = dict(rule=np.array([1, 2, 3.0]), rival=np.zeros(3), double=np.ones(3), rounded=np.ones(3))
    late = np.array([False, True, True])
    assert all(ok for _, ok in look.lines(good, late).values())
    for k, v in (("rival", 9), ("double", -1), ("rounded", -1)):
        assert sum(not ok for _, ok in look.lines(good | {k: np.full(3, v)}, late).values()) == 1
    assert not look.lines(good | {"rule": np.array([30, -1, -2.0])}, late)["4 from September 2022"][1]
