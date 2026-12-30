"""scripts/research/center/crypto/r06_load.py on made-up zips; nothing goes over the network."""

from __future__ import annotations

import hashlib
import importlib.util
import io
import json
import urllib.error
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/research/center/crypto/r06_load.py"
SPEC = importlib.util.spec_from_file_location("r06_load", SCRIPT)
L = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(L)

DAY = "2024-12-31"
T0 = int(pd.Timestamp(DAY, tz="UTC").timestamp() * 1000)


def zipped(rows: list[str], kind: str, header: bool) -> bytes:
    head = [",".join(L.COLUMNS[kind])] if header else []
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("x.csv", "\n".join(head + rows) + "\n")
    return buf.getvalue()


def trades(header=True) -> bytes:
    # id, price, quantity, first, last, time, buyer_is_maker
    rows = [
        f"1,99,2,1,1,{T0 + 1000},true",  # a seller, at the bid shown before
        f"2,101,1,2,2,{T0 + 2000},false",  # a buyer, at the offer
        f"3,100,1,3,3,{T0 + 400_000},true",  # a seller, above the bid
        f"3,100,1,3,3,{T0 + 400_000},true",  # published twice
    ]
    return zipped(rows, "aggTrades", header)


def quotes(header=True) -> bytes:
    # update_id, bid, bid_qty, ask, ask_qty, transaction_time, event_time
    rows = [
        f"10,99,5,101,5,{T0},{T0 + 1}",
        f"11,99,5,101,5,{T0 + 10},{T0 + 11}",  # nothing changed
        f"12,99,4,101,5,{T0 + 20},{T0 + 21}",  # a quantity changed
        f"13,99,4,101,5,{T0 + 30},{T0 + 31}",
        f"14,98,4,101,5,{T0 + 1000},{T0 + 1002}",  # written at the millisecond of the first trade
        f"15,99,4,101,6,{T0 + 500},{T0 + 1003}",  # a time out of order
    ]
    return zipped(rows, "bookTicker", header)


class Server:
    def __init__(self, files: dict[str, bytes], sums: dict | None = None):
        self.files, self.calls = files, []
        self.sums = {k: hashlib.sha256(v).hexdigest() for k, v in files.items()} | (sums or {})

    def get(self, url: str) -> bytes:
        self.calls.append(url)
        key = url.removeprefix(L.BASE + "/")
        check = key.endswith(".CHECKSUM")
        key = key.removesuffix(".CHECKSUM")
        if key not in self.files:
            raise urllib.error.HTTPError(url, 404, "no", None, None)
        return f"{self.sums[key]}  x.zip\n".encode() if check else self.files[key]


def draw(symbols=("AAAUSDT",)) -> pd.DataFrame:
    rows = [{"day": DAY, "symbol": s, "third": "large", "quotes": True} for s in symbols]
    return pd.DataFrame(rows)


def server(symbols=("AAAUSDT",), header=True, **kw) -> Server:
    files = {}
    for s in symbols:
        files[L.key_of(s, "aggTrades", DAY)] = trades(header)
        files[L.key_of(s, "bookTicker", DAY)] = quotes(header)
    return Server(files, **kw)


@pytest.fixture(autouse=True)
def _room(monkeypatch):
    monkeypatch.setattr(L.rc, "disk", lambda *a, **k: {"ok": True})
    monkeypatch.setattr(L, "room", lambda root: None)
    monkeypatch.setattr(L, "PAUSE_FROM", L.dt.datetime(2999, 1, 1, tzinfo=L.dt.UTC))


def load(tmp_path, srv, d=None, **kw):
    root = tmp_path / "ext" / "cr_binance_trades"
    return root, L.load(
        root, draw() if d is None else d, "trial", http=srv, say=lambda *_: None, **kw
    )


def table(root: Path, kind: str, symbol="AAAUSDT") -> pd.DataFrame:
    return pd.read_parquet(L.reduced_path(root, L.key_of(symbol, kind, DAY)))


def raws(root: Path) -> list[Path]:
    return list((root / "raw").rglob("*.zip"))


@pytest.mark.parametrize("header", [True, False])
def test_load_and_reduce_with_and_without_header(tmp_path, header):
    root, counts = load(tmp_path, server(header=header))
    assert counts["new"] == 2 and raws(root) == []
    t, q = table(root, "aggTrades"), table(root, "bookTicker")
    assert list(t.columns) == ["time", "price", "quantity", "buyer_is_maker", "id"]
    assert len(t) == 4 and list(t.id) == [1, 2, 3, 3] and t.buyer_is_maker.sum() == 3
    assert list(q.update_id) == [10, 12, 14, 15]
    assert q.transaction_time.iloc[-1] == T0 + 500  # published order kept
    stats = {r["key"].split("/")[4]: r["stats"] for r in L.ca.Ledger(root).seen.values()}
    assert stats["aggTrades"]["id_repeats"] == 1
    assert stats["bookTicker"]["out_of_order"] == 1 and stats["bookTicker"]["rows_zip"] == 6
    assert stats["bookTicker"]["hole_ms"] == 86_400_000 - 1000


def test_broken_checksum_keeps_nothing(tmp_path):
    srv = server(sums={L.key_of("AAAUSDT", "aggTrades", DAY): "0" * 64})
    root, counts = load(tmp_path, srv)
    assert counts["bad_checksum"] == 1 and counts["new"] == 1
    assert not L.reduced_path(root, L.key_of("AAAUSDT", "aggTrades", DAY)).exists()
    assert raws(root) == []


def test_interrupted_run_goes_on(tmp_path, monkeypatch):
    srv = server()

    def killed(*a, **k):
        raise KeyboardInterrupt

    with monkeypatch.context() as m:
        m.setattr(L, "verify", killed)
        with pytest.raises(KeyboardInterrupt):
            load(tmp_path, srv)
    root = tmp_path / "ext" / "cr_binance_trades"
    assert len(raws(root)) == 1 and not list((root / "reduced").rglob("*.parquet"))
    calls = len(srv.calls)
    root, counts = load(tmp_path, srv)
    assert counts["new"] == 2 and raws(root) == []
    again = [c for c in srv.calls[calls:] if "aggTrades" in c]
    assert len(again) == 1 and again[0].endswith(".CHECKSUM")  # the zip on disk was used
    n = len(srv.calls)
    assert load(tmp_path, srv)[1]["kept"] == 2 and len(srv.calls) == n


def test_stop_between_record_and_deletion_is_finished_later(tmp_path, monkeypatch):
    with monkeypatch.context() as m:
        m.setattr(L, "delete_own_zip", lambda *a: None)
        root, _ = load(tmp_path, server())
    assert len(raws(root)) == 2
    load(tmp_path, server())
    assert raws(root) == []


def test_zip_stays_when_table_disagrees(tmp_path, monkeypatch):
    real = L.changed
    calls = []

    def forgetful(v, before):
        mask = real(v, before)
        if not calls:  # the writer loses a change, the check after it does not
            mask[2] = False
        calls.append(1)
        return mask

    monkeypatch.setattr(L, "changed", forgetful)
    root, counts = load(tmp_path, server())
    assert counts["failed"] == 1
    assert [p.name for p in raws(root)] == [f"AAAUSDT-bookTicker-{DAY}.zip"]
    assert not L.reduced_path(root, L.key_of("AAAUSDT", "bookTicker", DAY)).exists()


@pytest.mark.parametrize("column", ["quantity", "price", "time"])
def test_verify_sees_a_changed_trade_table(tmp_path, column):
    part = tmp_path / "t.parquet"
    L.write_reduced("aggTrades", trades(), part, DAY)
    L.verify("aggTrades", trades(), part)
    t = pd.read_parquet(part)
    t.loc[len(t) - 1, column] += 1
    t.to_parquet(part, index=False)
    with pytest.raises(ValueError):
        L.verify("aggTrades", trades(), part)


def test_small_chunks_give_the_same_table(tmp_path):
    for kind, body in (("aggTrades", trades()), ("bookTicker", quotes(False))):
        a, b = tmp_path / "a.parquet", tmp_path / "b.parquet"
        x = L.write_reduced(kind, body, a, DAY)
        y = L.write_reduced(kind, body, b, DAY, rows=1)
        assert x == y
        pd.testing.assert_frame_equal(pd.read_parquet(a), pd.read_parquet(b))
        L.verify(kind, body, a, rows=2)


def test_unknown_header_is_refused():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("x.csv", "a,b,c,d,e,f,g\n1,2,3,4,5,6,true\n")
    with pytest.raises(ValueError):
        next(L.chunks(buf.getvalue(), "aggTrades"))


def test_a_zip_of_unknown_origin_is_neither_used_nor_deleted(tmp_path):
    root = tmp_path / "ext" / "cr_binance_trades"
    raw = root / "raw" / L.key_of("AAAUSDT", "aggTrades", DAY)
    raw.parent.mkdir(parents=True)
    raw.write_bytes(trades())
    with pytest.raises(L.Stop):
        load(tmp_path, server())
    assert raw.exists()


def test_refusal_stops_for_good(tmp_path):
    class Refusing(Server):
        def get(self, url):
            raise L.Stop(f"HTTP 403 for {url}: stop, do not work around it")

    with pytest.raises(L.Stop):
        load(tmp_path, Refusing({}))
    srv = server()
    with pytest.raises(L.Stop, match="refused"):
        load(tmp_path, srv)
    assert srv.calls == []


def test_answer_without_checksum_stops(monkeypatch):
    monkeypatch.setattr(L.ca.Http, "get", lambda self, url: b"<html>are you a robot?</html>")
    with pytest.raises(L.Stop):
        L.Http(4.0).get(L.BASE + "/x.zip.CHECKSUM")


def test_missing_file_is_recorded(tmp_path):
    srv = server()
    del srv.files[L.key_of("AAAUSDT", "aggTrades", DAY)]
    assert load(tmp_path, srv)[1] == {
        "new": 1,
        "kept": 0,
        "missing": 1,
        "bad_checksum": 0,
        "failed": 0,
    }


def test_trial_takes_the_first_twenty_with_six_of_each_third():
    third = ["large"] * 14 + ["middle"] * 10 + ["small"] * 8
    d = pd.DataFrame({"day": DAY, "symbol": "X", "third": third, "quotes": True})
    t = L.trial_days(d)
    assert len(t) == 20 and t.third.value_counts().to_dict() == {
        "large": 8,
        "middle": 6,
        "small": 6,
    }
    assert list(t.index) == [*range(8), *range(14, 20), *range(24, 30)]
    assert len(L.step_days(d, "all")) == 12
    real = pd.read_csv(L.DRAW)
    t = L.trial_days(real)
    assert len(L.wanted(real)) == 126 and len(t) == 20 and t.third.value_counts().min() >= 6


def make_store(tmp_path, high, low) -> Path:
    d = tmp_path / "nl_results/crypto_base/dev/um_5"
    d.mkdir(parents=True)
    for name, v in (("high", high), ("low", low)):
        a = np.full((1, 576), np.nan, np.float32)  # 30 and 31 December; the last bar ends 2025
        a[0, 288], a[0, 289:][0] = v[0], v[1]
        np.save(d / f"{name}.npy", a)
    name = "AAAUSDT/AAA/0"
    spans = {"AAAUSDT": [1, [[name, "2024-01-01 00:00:00", "2025-01-01 00:00:00"]]]}
    (d / "done.json").write_text(json.dumps({"names": [name], "from": spans}))
    return tmp_path


def test_check_and_the_gate_before_all(tmp_path):
    root, _ = load(tmp_path, server())
    with pytest.raises(L.Stop, match="passed test"):
        L.load(root, draw(), "all", http=server(), say=lambda *_: None)
    store = make_store(tmp_path, high=(101, 100), low=(99, 100))
    out = L.check(root, store, draw(), say=lambda *_: None)
    r = out["rows"][0]
    assert r["bars_equal"] == 1.0
    # sellers: 2 at the bid of 99 (the quote of the same millisecond does not count), 2 above it
    assert r["sellers"] == 0.5 and r["buyers"] == 1.0
    assert r["hole_s"] == 86_399 and r["late_quotes"] == 1 and r["crossed"] == 0
    assert out["trial"]["complete"] and not out["trial"]["passed_b"]
    assert out["trial"]["fall_out"] == [f"{DAY} AAAUSDT"]
    assert json.loads((root / "check.json").read_text())["trial"]["passed_b"] is False


def clocked(offset: int):
    """The bid steps every second; each sale prints `offset` ms after a step at the price that held
    on the other side of it, as if the quotes' times were off by that much."""
    at = [T0 + 1000 * k for k in range(1, 40)]
    bid = [100.0 + k % 2 for k in range(len(at))]
    q = pd.DataFrame({"transaction_time": at, "bid_price": bid, "ask_price": np.add(bid, 5)})
    true = bid[:-1] if offset > 0 else bid[1:]
    when = at[1:]
    t = pd.DataFrame({"time": np.add(when, offset), "price": true, "quantity": 1.0})
    t["buyer_is_maker"] = True
    return t, q


@pytest.mark.parametrize("offset, late", [(50, True), (-50, False)])
def test_clock_shift_and_its_sign(offset, late):
    t, q = clocked(offset)
    x = pd.DataFrame([L.clock(t, q)])
    d = L.clock_verdict(x.assign(**{c: 0.0 for c in x if c.startswith("buyers")}))
    v = d["sellers_exact"]
    assert v[0] == 0.0 and not d["passed"]
    best = [s for s in L.SHIFTS if v[s] == 1.0]
    assert best and all((s > 0) == late for s in best)  # quotes stamped early need a later time


def test_clock_passes_when_nothing_is_off():
    t, q = clocked(500)
    t["price"] = q.bid_price[1:].to_numpy()  # what holds 500 ms after the step
    x = pd.DataFrame([L.clock(t, q)])
    assert L.clock_verdict(x)["sellers_exact"][0] == 1.0
    assert x.ms_with_both[0] == 0.0


def test_a_millisecond_with_both_is_counted():
    t, q = clocked(500)
    t.loc[0, "time"] = q.transaction_time[1]
    assert L.clock(t, q)["ms_with_both"] == pytest.approx(1 / 38)


def test_b_is_taken_over_the_coin_days_that_pass_a_and_c():
    t, q = clocked(500)
    good = {"day": DAY, "symbol": "A", "bars_equal": 1.0, "hole_s": 1.0, "sellers": 0.95}
    good |= {"buyers": 0.95} | L.clock(t, q)
    bad = good | {"symbol": "B", "bars_equal": 0.5, "sellers": 0.0, "buyers": 0.0}
    out = L.verdict([good, bad, bad | {"symbol": "C"}])
    assert out["passed_b"] and out["median_sellers_at_bid"] == 0.95
    assert out["fall_out"] == [f"{DAY} B", f"{DAY} C"]


@pytest.mark.parametrize("factor", [1.0, 1000.0])
def test_unit_of_the_quoted_quantity(factor):
    q = pd.DataFrame(
        {
            "transaction_time": [T0, T0 + 100, T0 + 200, T0 + 300],
            "bid_price": [100.0, 99.0, 99.0, 98.0],
            "bid_qty": [5.0, 7.0, 6.0, 1.0],
            "ask_price": [101.0, 101.0, 101.0, 101.0],
            "ask_qty": [1.0, 1.0, 1.0, 1.0],
        }
    )
    t = pd.DataFrame(
        {
            "time": [T0 + 100, T0 + 250, T0 + 280],
            "price": [100.0, 99.0, 99.0],
            "quantity": np.multiply([5.0, 2.0, 4.0], factor),
            "buyer_is_maker": True,
        }
    )
    out = L.unit_of_quoted(t, q)
    # the first trade empties the bid of 100 alone; the two later ones share one window
    assert out["sellers_cases"] == 1 and out["buyers_cases"] == 0
    assert out["sellers_qty_ratio"] == factor
    assert out["sellers_qty_equal"] == (1.0 if factor == 1 else 0.0)


def test_verify_in_pieces_sees_one_wrong_row_anywhere(tmp_path):
    part = tmp_path / "q.parquet"
    L.write_reduced("bookTicker", quotes(), part, DAY)
    whole = pd.read_parquet(part)
    for row in range(len(whole)):
        for piece in (1, 2, 3, 100):
            L.write_reduced("bookTicker", quotes(), part, DAY)
            L.verify("bookTicker", quotes(), part, rows=piece)
            t = whole.copy()
            t.loc[row, "ask_qty"] += 1
            t.to_parquet(part, index=False)
            with pytest.raises(ValueError):
                L.verify("bookTicker", quotes(), part, rows=piece)
