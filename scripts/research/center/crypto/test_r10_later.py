# ruff: noqa: E501
"""cr_low_bid_later: the reader and the words on made-up bars and files. No file of the store is opened."""
import io
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r10_later as x  # noqa: E402

r, DAY = x.r, 288
START = 2 * DAY
BASE = pd.Timestamp("2025-09-01")                  # made-up days; the crash of the settings is day 39 and 40


@pytest.fixture(autouse=True)
def clock(monkeypatch):
    monkeypatch.setattr(r, "ZERO", BASE)
    monkeypatch.setitem(r.CFG, "draws", 200)


def flat(days: int, n: int, quote: float = 2e5) -> dict:
    """n contracts at 100, traded in every bar; the first is Bitcoin."""
    c = {k: np.full((n, days * DAY), 100.0, np.float32) for k in ("open", "high", "low", "close")}
    return c | {"quote": np.full((n, days * DAY), quote, np.float32)}


def drop(tab: dict, i: int, b: int, low: float, close: float, later: float) -> None:
    """Contract i falls in bar b, factors of the price before; it stands at `close` for 40 bars, then at `later`."""
    p = float(tab["close"][i, b - 1])
    tab["low"][i, b], tab["close"][i, b] = p * low, p * close
    for k in ("open", "high", "low", "close"):
        tab[k][i, b + 1 : b + 41], tab[k][i, b + 41 :] = p * close, p * later


def made(tab: dict, cuts=(), names=None) -> dict:
    rows = []
    for i in range(len(tab["quote"])):
        s = "BTCUSDT" if i == 0 else (names or {}).get(i, f"C{i}USDT")
        rows += [(f"{s}/{k}", i, a, b) for k, (a, b) in enumerate(x.pieces(tab["quote"][i], [c for j, c in cuts if j == i], 5 * DAY))]
    return x.of_rows(rows, tab)


def run(tab: dict, monkeypatch, fund=None, **kw):
    w = made(tab, **kw)
    size = tab["quote"].shape[1]
    monkeypatch.setattr(x, "funding_of", fund or (lambda raw, f, w, tag: (np.zeros(len(f)), np.zeros(len(f)))))
    t = {"start": START, "stop": size}
    f, may = x.fills(t, w, None, "read")
    return f, may, t, w


def verdict(tab: dict, monkeypatch, bills: float = 1.0, **kw) -> tuple[dict, list]:
    f, may, t, w = run(tab, monkeypatch, **kw)
    said: list[str] = []
    return x.judge(f, may, t, w, bills, said.append, 7), said


def crashes(days: list[int], later, n: int = 70, falls: int = 60, total: int = 120, low: float = 0.80) -> dict:
    """On each day `falls` contracts fall to `low` of the price, close at 0.82 and stand at `later` four hours on."""
    tab = flat(total, n)
    for e, d in enumerate(days):
        for i in range(1, falls + 1):
            drop(tab, i, d * DAY + 3, low, 0.82, later(e) if callable(later) else later)
    return tab


WEEKS = list(range(4, 118, 9))                     # 13 events, nine days apart; day 40 (11 October) is one of them


# ---------------------------------------------------------------- the words of section 5
def test_confirmed(monkeypatch):
    out, said = verdict(crashes(WEEKS, 0.97), monkeypatch)
    assert out["words"]["bid, all"] == "CONFIRMED" == out["lowest"] and all(out["lines"].values())
    assert out["mean"] == pytest.approx(0.97 / 0.85 - 1 - 0.0115, abs=1e-6)
    assert out["words"]["next open, all"] == "WORTH WATCHING"                 # never better
    assert "the headline's word stands" in "\n".join(said)


def test_against(monkeypatch):
    out, _ = verdict(crashes(WEEKS, 0.80), monkeypatch)
    assert out["words"]["bid, all"] == "AGAINST" and out["lowest"] == "AGAINST"


def test_few_crashes_are_at_best_worth_watching(monkeypatch):
    out, said = verdict(crashes(WEEKS[6:11], 0.97), monkeypatch)              # five crowd events: line 2 has nothing left
    assert out["lines"]["2"] is False and out["words"]["bid, all"] == "NOT SHOWN"
    tab = crashes(WEEKS[6:11], 0.97)
    for i, d in enumerate((60, 62, 64, 66, 68, 70)):                            # and small events beside them
        drop(tab, 61 + i, d * DAY + 3, 0.8, 0.82, 0.97)
    out, said = verdict(tab, monkeypatch)
    assert out["crowd"] == 5 and all(out["lines"].values()) and out["words"]["bid, all"] == "WORTH WATCHING"
    assert any("too few crashes to judge: 5" in s for s in said)


def test_many_crashes_in_two_weeks_are_one_episode(monkeypatch):
    out, said = verdict(crashes(list(range(60, 76, 2)), 0.97), monkeypatch)
    assert out["crowd"] == 8 and all(out["lines"].values()) and out["words"]["bid, all"] == "WORTH WATCHING"
    assert any("8 crowd events in 1 separate episodes" in s for s in said)


def test_no_fill_decides_nothing(monkeypatch):
    out, said = verdict(flat(20, 40), monkeypatch)
    assert out["lowest"] == "NOT SHOWN" and "decided nothing" in said[0]


S = {"mean": 0.03, "dollars": 9000.0, "low": (0.01, 1000.0), "crowd": 9, "crowd_episodes": 6}
OK = dict.fromkeys(range(1, 7), True)


@pytest.mark.parametrize(("s", "ok", "col", "want"), [
    ({}, {}, "net", "CONFIRMED"), ({}, {}, "next_net", "WORTH WATCHING"),
    ({"low": (-0.01, 1000.0)}, {}, "net", "WORTH WATCHING"), ({"low": (0.01, -1.0)}, {}, "net", "WORTH WATCHING"), ({"crowd": 5}, {}, "net", "WORTH WATCHING"), ({"crowd_episodes": 3}, {}, "net", "WORTH WATCHING"),
    ({"mean": 0.0}, {1: False}, "net", "AGAINST"), ({"dollars": -1.0}, {4: False}, "net", "AGAINST"),
    *[({}, {k: False}, "net", "NOT SHOWN") for k in range(1, 7)],
])
def test_every_word(s, ok, col, want):
    assert x.word(S | s, OK | ok, col) == want


def test_what_follows_when_only_one_holds():
    assert "single trades" in x.follows("CONFIRMED", "NOT SHOWN") and "watched on days to come" in x.follows("NOT SHOWN", "WORTH WATCHING")
    assert "closed" in x.follows("AGAINST", "NOT SHOWN") and "word stands" in x.follows("WORTH WATCHING", "WORTH WATCHING")
    assert x.lowest(["CONFIRMED", "NOT SHOWN", "AGAINST"]) == "AGAINST" and x.lowest(["CONFIRMED", "WORTH WATCHING"]) == "WORTH WATCHING"


# ---------------------------------------------------------------- each line falls alone where it should
def form(tab, monkeypatch, bills=1.0):
    f, may, t, w = run(tab, monkeypatch)
    return x.evaluate(f, may, START, (t["stop"] - START) // DAY, bills, "net", w, 7, 0.05)


def test_line_1_and_2(monkeypatch):
    v = form(crashes(WEEKS, 0.862), monkeypatch)                                # 1.41% less 1.15% is under 1%
    assert v["lines"][1] is False and v["mean"] > 0
    v = form(crashes(WEEKS, lambda e: 1.2 if e < 5 else 0.84), monkeypatch)
    assert v["lines"][1] and v["lines"][2] is False


def test_line_3_wants_more_than_the_others(monkeypatch):
    tab = crashes(WEEKS, 0.97)
    for d in WEEKS:                                                             # the coins that did not fall rise by a third
        for i in range(61, 70):
            for k in ("open", "high", "low", "close"):
                tab[k][i, d * DAY + 4 :] *= 1.33
    v = form(tab, monkeypatch)
    assert v["lines"][3] is False and v["lines"][1] and v["others"] == pytest.approx(0.9 * 0.33 - 0.0115, abs=1e-4)     # nine of the ten others rise, Bitcoin does not


def test_line_4_bills_and_line_5_two_crashes(monkeypatch):
    v = form(crashes(WEEKS, 0.97), monkeypatch, bills=500.0)
    assert v["lines"][4] is False and v["bills"] == pytest.approx(5 * 25_000 * 118 / 365.25)
    v = form(crashes(WEEKS, lambda e: 1.5 if e < 2 else 0.84), monkeypatch)
    assert v["lines"][5] is False and v["dollars"] > 0


def test_line_6_counts_the_starting_money(monkeypatch):
    tab = crashes(WEEKS, 0.97)
    b = WEEKS[8] * DAY + 3
    for k in ("close", "low"):
        tab[k][1:61, b + 1 : b + 20] = tab["close"][1:61, b - 1 : b] * 0.30          # 65% under the bid for a while, then as before
    v = form(tab, monkeypatch)
    want = v["f"].event.max() and 25 * (1 - 0.30 / 0.85 + 0.0115) / 25
    held = v["loss"] / want
    assert v["lines"][6] is False and 0.8 < held <= 1.0 and v["lines"][1]
    low = np.median(v["loss_all"][1]) / x.ACC
    assert low >= v["loss"] - 1e-9 and np.median(v["loss_all"][2]) < v["loss"]            # from the peak it looks smaller


# ---------------------------------------------------------------- the lower word
def test_october_2025_counts_and_is_shown_without(monkeypatch):
    """All of the gain on 10 October: with it a good mean, without it none."""
    d = int((pd.Timestamp("2025-10-10") - BASE).days)
    out, said = verdict(crashes(sorted({d, *[k for k in WEEKS if abs(k - d) > 2]}), lambda e: 2.5 if e == 4 else 0.845), monkeypatch)
    assert out["mean"] > 0.01 and out["words"]["bid, without 10 and 11 October 2025"] == "AGAINST" and out["lowest"] == "AGAINST"
    assert "BUT without 10 and 11 October 2025: AGAINST" in said[0]


def test_price_below_the_bid_on_arrival(monkeypatch):
    """The first price of the hour lies 10% under the bid: booked at the bid, and left out in the variant."""
    tab = flat(12, 40)
    for i in range(1, 11):
        b = 5 * DAY
        drop(tab, i, b - 1, 0.75, 0.765, 0.97)
        for k in ("open", "high", "low", "close"):
            tab[k][i, b] = 76.5
    f, may, t, w = run(tab, monkeypatch)
    g = f[f.bar == 5 * DAY]
    assert len(g) == 10 and (g.bid == 85.0).all() and np.allclose(g.arrival, 0.9 - 1) and np.allclose(g.gross, 0.97 / 0.85 - 1)
    k = x.variants(f)["without orders whose price stood over 5% under the bid"]
    assert not k[f.bar == 5 * DAY].any()


# ---------------------------------------------------------------- holes, ends, units, the edge
def test_hole_at_the_sale_ended_contract_and_silence_of_six_days(monkeypatch):
    tab = flat(20, 6)
    b = 4 * DAY + 4
    for i in (1, 2, 3):
        drop(tab, i, b, 0.80, 0.82, 0.90)
    for k in ("open", "high", "low", "close"):
        tab[k][1, b + 40 : b + 40 + 2 * DAY] = np.nan
        tab[k][1, b + 40 + 2 * DAY :] = 70.0                                       # two days without a bar: sold at the first trade after
    tab["quote"][1, b + 40 : b + 40 + 2 * DAY] = 0
    tab["quote"][2, b + 40 :] = 0                                                # never again
    tab["quote"][3, b + 40 : b + 40 + 6 * DAY] = 0                               # six days: another contract, this one ended
    f, *_ = run(tab, monkeypatch)
    g = f.set_index("name")
    assert g.late["C1USDT/0"] == 40 + 2 * DAY - 49 and g.gross["C1USDT/0"] == pytest.approx(70 / 85 - 1) and not g.ended["C1USDT/0"]
    assert g.ended["C2USDT/0"] and g.net["C2USDT/0"] == pytest.approx(-1.0015) and g.ended["C3USDT/0"]
    assert g.next_net[["C2USDT/0", "C3USDT/0"]].tolist() == pytest.approx([-1.0015, -1.0015])


def test_a_contract_that_ends_with_its_fill_bar_cannot_be_bought_at_the_next(monkeypatch):
    tab = crashes(WEEKS, 0.97)
    tab["quote"][60, WEEKS[5] * DAY + 4 :] = 0
    f, may, t, w = run(tab, monkeypatch)
    g = f[f.ended]
    assert len(g) == 1 and np.isnan(g.next_open.iloc[0]) and g.next_net.iloc[0] == 0 and g.net.iloc[0] == pytest.approx(-1.0115)
    v = x.evaluate(f, may, START, 118, 1.0, "next_net", w, 7, 0.025)
    assert np.isfinite(v["loss"]) and v["word"] == "WORTH WATCHING"


def test_a_new_unit_is_no_fall_once_it_is_cut(monkeypatch):
    tab = flat(12, 5)
    b = 5 * DAY + 5
    tab["quote"][1, b - 24 : b] = 0
    for k in ("open", "high", "low", "close"):
        tab[k][1, b:] = 0.1
        tab[k][2, b:] = 10.0                                                       # without a pause
    assert x.unit_jumps({k: v[1] for k, v in tab.items()}, 3, 12, 0.02) == [b]
    assert x.unit_jumps({k: v[2] for k, v in tab.items()}, 3, 12, 0.02) == [b]
    f, *_ = run(tab, monkeypatch)
    assert list(f.name) == ["C2USDT/0"]
    f, *_ = run(tab, monkeypatch, cuts=[(2, b)])
    assert not len(f)


def test_a_crash_without_a_pause_is_not_named_as_a_unit():
    tab = flat(3, 2)
    drop(tab, 1, 300, 0.2, 0.28, 0.5)
    assert x.unit_jumps({k: v[1] for k, v in tab.items()}, 3, 12, 0.02) == []


def test_no_bid_whose_sale_would_fall_after_the_end(monkeypatch):
    tab = flat(6, 3)
    size = 6 * DAY
    drop(tab, 1, size - 62, 0.8, 0.82, 0.9)                                      # last bar of the last hour that may bid: sale at size - 13
    drop(tab, 2, size - 49, 0.8, 0.82, 0.9)                                      # its sale would lie at the end
    f, _, t, _ = run(tab, monkeypatch)
    assert list(f.name) == ["C1USDT/0"] and f.sale.max() < size
    assert pd.Timestamp(x.SET["periods"]["read"][1]) == pd.Timestamp("2026-12-01")


def test_pieces_and_copies():
    q = np.zeros(4000)
    q[10:20], q[100:200], q[3000:3010] = 1, 1, 1
    assert x.pieces(q, [], 1440) == [(10, 199), (3000, 3009)]
    assert x.pieces(q, [150], 1440) == [(10, 149), (150, 199), (3000, 3009)]
    c = {k: np.ones(5) for k in x.FIELDS}
    out = x.without_copy(c, {"quote": np.array([1.0, 1, 0, 2, 1])})
    assert list(out["quote"]) == [0, 0, 1, 1, 0] and np.isnan(out["low"][0])


# ---------------------------------------------------------------- funding
def test_funding_is_paid_only_while_held():
    stamp, rate, close = np.array([12, 24, 36]), np.array([0.01, 0.02, -0.04]), np.full(50, 80.0)
    assert x.held(stamp, rate, close, 11, 35) == (pytest.approx(2.4), pytest.approx(1.6))      # the stamp at the end of the fill bar: only the resting bid
    assert x.held(stamp, rate, close, 12, 36) == (pytest.approx(-1.6), pytest.approx(-1.6))
    assert x.held(stamp, rate, close, 36, 45) == (0, 0)


def zip_of(p: Path, text: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr(p.stem + ".csv", text)
    p.write_bytes(b.getvalue())


def test_funding_from_files(tmp_path, monkeypatch):
    monkeypatch.setattr(r, "ZERO", pd.Timestamp("2022-12-30"))
    t0 = int(pd.Timestamp("2023-01-01 08:00").value // 10**6)
    zip_of(tmp_path / "fundingRate/AUSDT/AUSDT-fundingRate-2023-01.zip", f"calc_time,funding_interval_hours,last_funding_rate\n{t0 + 7},8,0.01\n")
    k = int((pd.Timestamp("2023-01-01 08:00") - r.ZERO) / r.BAR)
    f = pd.DataFrame({"coin": [0], "bar": [k - 10], "sale": [k + 39], "bid": [85.0], "next_open": [80.0]})
    w = {"names": ["AUSDT/0"], "bars": lambda i: ({"quote": np.ones(k + 60), "close": np.full(k + 60, 82.0)}, None)}
    a, b = x.funding_of(x.Raw(root=tmp_path), f, w, "proof")
    assert f.funding_file.all()
    assert a[0] == pytest.approx(-0.01 * 82 / 85) and b[0] == pytest.approx(-0.01 * 82 / 80)


# ---------------------------------------------------------------- the door
def test_closed_years_stay_shut_without_the_permit(tmp_path):
    f = tmp_path / "klines/AUSDT/5m/AUSDT-5m-2025-01.zip"
    zip_of(f, f"{int(pd.Timestamp('2025-01-01').value // 10**6)},1,1,1,1,1,0,1\n")
    with pytest.raises(x.Refused, match="closed year"):
        x.Raw(root=tmp_path).read(f, [0], ["start"])
    assert len(x.Raw({"commit": "x"}, tmp_path).read(f, [0], ["start"])) == 1


def test_times_in_microseconds_and_a_file_of_another_month(tmp_path):
    a = int(pd.Timestamp("2023-02-01").value // 10**6)
    f = tmp_path / "klines/AUSDT/5m/AUSDT-5m-2023-02.zip"
    zip_of(f, "\n".join(f"{(a + k * 300_000) * 1000},1,1,1,1,1,0,1" for k in range(5)))
    t = x.Raw(root=tmp_path).read(f, [0, 1, 2, 3, 4, 7], ["start", *x.FIELDS])
    assert list(t.start) == [a + k * 300_000 for k in range(5)]
    assert (x.grid(t, pd.Timestamp("2023-02-01"), 10)["quote"] > 0).sum() == 5
    f = tmp_path / "klines/AUSDT/5m/AUSDT-5m-2023-03.zip"
    zip_of(f, f"{a},1,1,1,1,1,0,1\n")
    with pytest.raises(SystemExit, match="do not lie in its month"):
        x.Raw(root=tmp_path).read(f, [0], ["start"])


def test_the_heads_file_names_only_what_the_first_step_named():
    first = {"in": ["AUSDT", "BUSDT"], "places": ["AUSDT 2025-03-04 05:10"]}
    x.allowed({"units": [{"symbol": "AUSDT", "back": "2025-03-04 05:10"}], "not_coins": ["BUSDT"]}, first)
    for bad in ({"units": [{"symbol": "AUSDT", "back": "2025-03-04 05:15"}], "not_coins": []}, {"units": [], "not_coins": ["BUSD"]}):
        with pytest.raises(x.Refused, match="not named"):
            x.allowed(bad, first)


def test_a_fault_may_be_mended_only_before_a_figure(monkeypatch, tmp_path):
    monkeypatch.setattr(x, "RESULT", tmp_path)
    monkeypatch.setattr(x, "OUT", tmp_path / "out")
    monkeypatch.setattr(x, "ROOT", tmp_path)
    assert x.repair() is None
    p = tmp_path / "repair.yaml"
    p.write_text("{fault: a file, change: '', commit: abcdef12}")
    with pytest.raises(x.Refused, match="must name"):
        x.repair()
    p.write_text("{fault: a file, change: skips it, commit: abcdef12}")
    monkeypatch.setattr(x, "committed", lambda f: b"other")
    with pytest.raises(x.Refused, match="not committed"):
        x.repair()
    monkeypatch.setattr(x, "committed", lambda f: p.read_bytes())
    assert x.repair()["commit"] == "abcdef12"
    (tmp_path / "read.txt").write_text("")
    with pytest.raises(x.Refused, match="nothing is mended"):
        x.repair()
    assert [f.rsplit("/", 1)[1] for f in x.MENDABLE] == ["r10_later.py", "test_r10_later.py"]


def test_the_gate_wants_freeze_files_and_row(monkeypatch):
    sys.path.insert(0, str(x.ROOT / "scripts"))
    from nl.bench import prereg

    def no(_):
        raise prereg.PreregError("not frozen")

    pre = type("P", (), {"sha256": "abc"})
    monkeypatch.setenv("QUANTDESK_NL_ROOT", "/elsewhere")
    with pytest.raises(x.Refused, match="NL_ROOT"):
        x.gate()
    monkeypatch.delenv("QUANTDESK_NL_ROOT")
    monkeypatch.setattr(prereg, "require_frozen", no)
    with pytest.raises(x.Refused, match="not frozen"):
        x.gate()
    monkeypatch.setattr(prereg, "require_frozen", lambda _: (pre, {"commit": "0" * 40}))
    with pytest.raises(SystemExit, match="unknown or lacks a file"):
        x.gate()
    monkeypatch.setattr(r, "frozen", lambda c: c)
    monkeypatch.setattr(prereg, "locked_reads", lambda _: [])
    with pytest.raises(x.Refused, match="no row"):
        x.gate()
    row = {"hash": "abc", "period": "2025-01-01:2026-11-30", "kind": "locked", "timestamp": "t", "reader": "somebody"}
    for wrong in ({"hash": "abd"}, {"period": "2025-01-01:2025-11-30"}):
        monkeypatch.setattr(prereg, "locked_reads", lambda _, w=wrong: [row | w])
        with pytest.raises(x.Refused, match="no row"):
            x.gate()
    monkeypatch.setattr(prereg, "locked_reads", lambda _: [row])
    assert x.gate()["reader"] == "somebody"


@pytest.mark.parametrize("what", ["first", "read"])
def test_no_step_without_the_gate(monkeypatch, what):
    def shut():
        raise x.Refused("shut")

    monkeypatch.setattr(x, "gate", shut)
    monkeypatch.setattr(sys, "argv", ["x", what])
    monkeypatch.setattr(x, "build", lambda *a, **k: pytest.fail("a table was built"))
    with pytest.raises(x.Refused, match="shut"):
        x.main()


def test_the_read_waits_for_the_first_step_and_the_head(monkeypatch, tmp_path):
    monkeypatch.setattr(x, "gate", lambda: {"plan": "p", "commit": "c", "ordered": "o", "reader": "r", "repair": None})
    monkeypatch.setattr(x, "RESULT", tmp_path)
    monkeypatch.setattr(x, "OUT", tmp_path)
    monkeypatch.setattr(sys, "argv", ["x", "read"])
    with pytest.raises(x.Refused, match="first step comes first"):
        x.main()
    (tmp_path / "first_step.json").write_text("{}")
    with pytest.raises(x.Refused, match="not filled"):
        x.main()
    (tmp_path / "read.txt").write_text("")
    with pytest.raises(x.Refused, match="runs once"):
        x.main()


# ---------------------------------------------------------------- names, and the first step says no price
def test_what_is_a_coin():
    t = pd.DataFrame([("um", "AUSDT", "A", "", "2025-02", "2026-11-30"), ("um", "TSLAUSDT", "TSLA", "not_crypto", "2025-10", "2026-11-30"), ("um", "ALLUSDT", "ALL", "", "2025-10", "2026-11-30"),
                      ("um", "OLDUSDT", "OLD", "", "2021-01", "2022-05-13"), ("um", "XAUUSDT", "XAU", "not_crypto", "", ""), ("um", "NEWUSDT", "NEW", "", "2026-12", "2026-12-24"), ("spot", "BUSDT", "B", "", "2020-01", "2026-12-24")], columns=["market", "symbol", "base", "excluded", "first", "last"])
    keep, every = x.listed(t, {"ALL"}, "2024-12", "2026-11")
    assert keep == ["AUSDT"] and set(every.symbol) == {"AUSDT", "TSLAUSDT", "ALLUSDT", "XAUUSDT"} and set(every.why) == {"", "not_crypto", "index, basket or stable"}


def test_first_step_on_files_names_and_dates_only(tmp_path, monkeypatch):
    """Two contracts of January 2023: a day without five-minute bars, a new unit after two hours, Bitcoin silent for a quarter."""
    monkeypatch.setitem(x.SET["periods"], "proof", ["2023-01-03", "2023-01-11"])
    monkeypatch.setattr(x, "OUT", tmp_path / "out")
    monkeypatch.setattr(x, "names", lambda a, b: (["AUSDT", "BTCUSDT"], pd.DataFrame({"symbol": ["AUSDT", "BTCUSDT", "XUSDT"], "why": ["", "", "not_crypto"]})))
    t0 = int(pd.Timestamp("2023-01-01").value // 10**6)
    for s in ("AUSDT", "BTCUSDT"):
        fine, hour = [], []
        for k in range(10 * DAY):
            day, silent = k // DAY, (s == "AUSDT" and (k // DAY == 4 or 7 * DAY <= k < 7 * DAY + 24)) or (s == "BTCUSDT" and 6 * DAY <= k < 6 * DAY + 3)
            p = 0.0371 if s == "AUSDT" and k >= 7 * DAY else 41.5
            if not silent:
                fine.append(f"{t0 + k * 300_000},{p},{p},{p},{p},1,0,200000,5")
            if k % 12 == 0 and not (s == "AUSDT" and 7 * DAY <= k < 7 * DAY + 24):
                hour.append(f"{t0 + k * 300_000},{p},{p},{p},{p},1,0,2400000,5")
            assert day < 10
        zip_of(tmp_path / f"klines/{s}/5m/{s}-5m-2023-01.zip", "open_time,o,h,l,c,v,ct,q,n\n" + "\n".join(fine))
        zip_of(tmp_path / f"klines/{s}/1h/{s}-1h-2023-01.zip", "\n".join(hour))
    said: list[str] = []
    kept = x.first_step(x.Raw(root=tmp_path), "proof", said.append)
    text = "\n".join(said)
    assert "AUSDT: 2023-01-05" in text and "OUT, not_crypto (1): XUSDT" in text
    assert "AUSDT 2023-01-08 02:00" in text and "2023-01-07 00:00 to 2023-01-07 00:15" in text
    assert "AUSDT 2023-01-05 00:00 to 2023-01-06 00:00" in text and kept["places"] == ["AUSDT 2023-01-06 00:00", "AUSDT 2023-01-08 02:00"] and set(kept["tables"]) == set(x.FIELDS)
    assert "41.5" not in text and "0.0371" not in text and "%" not in text and "1118" not in text
