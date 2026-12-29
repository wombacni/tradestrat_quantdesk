"""The extra depot "Coins ranked a week ahead" (docs/COIN_RANK_DEPOT.md): the frozen rule, engine
against the read's, the first purchase, day files, decisions, models by year, what the site gets.
All numbers made up. The proof on real days is scripts/coin_rank_proof.py."""

import hashlib
import json
import shutil

import numpy as np
import pandas as pd
import pytest
import yaml

from quantdesk.coin_demand import publish
from quantdesk.coin_rank import book, decide, engine, frozen, months, pull, run, window
from quantdesk.coin_rank import day as dy
from quantdesk.coin_rank.frozen import states, ve, we

H, DAY, START = dy.H, dy.DAY, book.START
R = frozen.rules()
INPUTS = json.loads((frozen.MODELS / "week_rank_states/inputs.json").read_text())


@pytest.fixture(autouse=True)
def quiet():
    with np.errstate(all="ignore"):
        yield


# ---------------------------------------------------------------------------------- the rule
def test_the_rule_is_the_one_that_was_read():
    frozen.check()
    import v2_run
    assert R == v2_run.rules(frozen.v2.config(), "stakes")


def test_a_changed_rule_stops_the_run(monkeypatch):
    old = frozen.sums()
    monkeypatch.setattr(frozen, "sums", lambda: old | {frozen.CODE[0]: "0"})
    with pytest.raises(SystemExit, match="has changed"):
        frozen.check()


# --------------------------------------------------------------------------------- the engine
def market(seed: int, days: int = 40, n: int = 30) -> we.Market:
    """Coins that jump, pause, end, and funding large enough to matter."""
    rng, t = np.random.default_rng(seed), days * 24
    move = rng.standard_t(3, (t, n)) * 0.012
    move[rng.random((t, n)) < 0.002] += 0.5
    close = 10 * np.exp(np.cumsum(move, axis=0))
    begin = np.vstack([close[:1], close[:-1]]) * np.exp(rng.normal(0, 0.002, (t, n)))
    high = np.maximum(begin, close) * np.exp(np.abs(rng.normal(0, 0.01, (t, n))))
    low = np.minimum(begin, close) * np.exp(-np.abs(rng.normal(0, 0.01, (t, n))))
    on = rng.random((t, n)) > 0.01
    on[t // 2:, 0], on[t // 3:, 1] = False, False
    x = [np.where(on, v, np.nan).astype(np.float32) for v in (begin, high, low, close)]
    hs = np.where(rng.random((t, n)) < 0.05, np.nan, 3e-4).astype(np.float32)
    tax = np.where(np.arange(t)[:, None] % 8 == 7, rng.normal(0, 2e-3, (t, n)), 0)
    return we.Market(pd.date_range(START - 10 * DAY + H, periods=t, freq="h"),
                     [f"C{i}USDT/C{i}/0" for i in range(n)], *x[:3],
                     pd.DataFrame(x[3]).ffill().to_numpy().copy(), on, hs, tax.astype(np.float32))


def some_orders(m: we.Market, seed: int, first: int = 27) -> list:
    rng, out = np.random.default_rng(seed), []
    for k in range(first, len(m.times), 4):
        j = rng.permutation(np.flatnonzero(m.traded[k - 23:k + 1].any(axis=0)))
        out.append(we.Order(k, j[:4], j[4:8]) if rng.random() > 0.03 else we.Order(
            k, j[:0], j[:0]))
    return out


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_the_engine_is_that_of_the_read(seed):
    m = market(seed)
    o = some_orders(m, seed)
    b = ve.run(m, o, R)
    c = engine.run(m, o, R, o[0].row, over=np.where(m.last < len(m.times) - 1, m.last + 1,
                                                    engine.NEVER))
    assert np.abs(c.equity[20::24] - b.equity[1:]).max() < 1e-12
    assert [(k, j) for k, j, _ in c.lost] == [x[:2] for x in b.forced] and len(c.lost) > 3
    assert c.cost.sum() == pytest.approx(b.cost.sum(), abs=1e-12)
    assert c.funding.sum() == pytest.approx(b.funding.sum(), abs=1e-12)
    assert len(c.scaled) == len(b.scaled) and len(c.uncovered) == len(b.uncovered)
    u = c.ledger.units[0]
    opened = (u * (m.mark[-1] - c.ledger.entry[0]))[u != 0].sum()
    assert c.equity[-1] - 1 == pytest.approx(
        c.realised + opened + c.funding.sum() - c.cost.sum(), abs=1e-12)


def calm(m: we.Market, n: int, price) -> None:
    for j in range(n):
        for x in (m.open, m.high, m.low, m.mark):
            x[:, j] = price(j)
        m.traded[:, j], m.hs[:, j], m.funding[:, j] = True, 1e-4, 0


def test_the_first_purchase():
    m = market(5)
    calm(m, 8, lambda j: 2.0 + j)
    row, fill = 9 * 24 + 23, 9 * 24 + 25
    old = [we.Order(row - 4 * k, np.array([0, 1]), np.array([2, 3])) for k in range(41, -1, -1)]
    late = [we.Order(k, np.array([4, 5]), np.array([6, 7])) for k in range(
        row + 4, len(m.times), 4)]
    first = engine.survivors(m, old, R, fill)
    c = engine.run(m, old + late, R, row, fill + 1, first=first)
    want = np.zeros(len(m.names))
    want[:4] = np.array([1, 1, -1, -1]) * 42 / 84 / 2 / (2.0 + np.arange(4))
    s = c.scaled[0][1] if c.scaled else 1.0
    assert s > 0.998                                           # the money pays the costs as well
    assert np.allclose(c.ledger.units[0], want * s, atol=1e-12)  # equal dollars a part, one price
    assert c.cost[2] == pytest.approx(s * 1.0 * 6e-4)          # fee and half-spread, once
    assert (c.equity[:2] == 1).all() and c.equity[2] == pytest.approx(1 - c.cost[2])
    # the oldest part leaves four hours later, each at its own end
    for i in range(1, 43):
        c = engine.run(m, old + late, R, row, fill + 4 * i + 1, first=first)
        assert c.ledger.units[0, 0] == pytest.approx(s * want[0] * (42 - i) / 42, abs=1e-12)
    # what cannot be traded at the first fill is left out and named; its money stays idle
    m.traded[fill, 1] = False
    c = engine.run(m, old + late, R, row, fill + 1, first=engine.survivors(m, old, R, fill))
    assert set(c.left_out) == {1} and c.ledger.units[0, 1] == 0
    assert c.ledger.units[0, 0] == pytest.approx(want[0])


def test_a_stake_that_was_used_up_before_the_start_is_not_bought():
    m = market(6)
    calm(m, 4, lambda j: 2.0)
    row, fill = 9 * 24 + 23, 9 * 24 + 25
    old = [we.Order(row - 4 * k, np.array([0, 1]), np.array([2, 3])) for k in range(41, -1, -1)]
    m.high[row - 50, 2] = 2 * 1.904                            # 2 / 1.05 = 1.9048 times the entry
    m.high[row - 50, 3] = 2 * 1.906
    keep = [k for _, k in engine.survivors(m, old, R, fill)]
    assert all(k[:3].all() for k in keep)
    decided = np.array([o.row for o in old])
    assert [bool(k[3]) for k in keep] == list(decided >= row - 50)


def test_a_coin_is_over_when_that_is_known():
    on = np.ones((400, 4), dtype=bool)
    on[100:, 0], on[395:, 1], on[:300, 3] = False, False, False
    names = ["AUSDT/A/0", "BUSDT/B/0", "CUSDT/C/0", "CUSDT/C/1"]
    # after five days of silence; not after five hours; when the symbol goes on as another coin
    assert list(book.endings(names, on)) == [99 + 121, 394 + 121, 300, 399 + 121]


# ------------------------------------------------------------------------------ a day of a coin
def bars(day: str, close: list, minutes: int = 60) -> pd.DataFrame:
    p = np.array(close, dtype=float)
    f = pd.DataFrame({"bar_end": pd.Timestamp(day) + pd.Timedelta(minutes=minutes) * np.arange(
        1, len(p) + 1), "open": p, "high": p * 1.01, "low": p * 0.99, "close": p, "volume": 10.0,
        "quote_volume": 10 * p, "trades": 5, "taker_buy_base": 5.0,
        "taker_buy_quote": 5 * p * 1.0004})
    return f[np.isfinite(p)]


def test_a_new_coin_begins_after_silence_or_a_jump():
    nan, k = np.nan, {}

    def day(d, close):
        rows, new = dy.one("XUSDT", "um", pd.Timestamp(d), dy.Got(bars(d, close), None, None, {
            8: 1e-4, 16: 2e-4}), k, {}, 6)
        k.update(new)
        return rows
    first = day("2026-12-01", [nan] * 10 + [1.0] * 14)
    assert first[0].name == "XUSDT/X/0" and k["first"] == "2026-12-01 11:00:00"
    f = dy.FIELDS["um"].index("funding")
    assert first[0].x[f, 7] == 0 and first[0].x[f, 15] == np.float32(2e-4)   # not before it began
    assert day("2026-12-02", [1.0] * 5 + [4.0] * 19)[0].name == "XUSDT/X/0"      # a move, no pause
    two = day("2026-12-03", [4.0] * 5 + [nan, nan] + [13.0] * 17)                # after a pause
    assert [r.name for r in two] == ["XUSDT/X/0", "XUSDT/X/1"]
    c = dy.FIELDS["um"].index("close")
    assert np.isfinite(two[0].x[c]).sum() == 5 and np.isfinite(two[1].x[c]).sum() == 17
    assert len(day("2026-12-04", [])) == 1 and len(day("2026-12-05", [])) == 1   # not forgotten
    assert day("2026-12-08", [13.0] * 24)[-1].name == "XUSDT/X/1"                # a pause
    assert day("2026-12-16", [13.0] * 24)[-1].name == "XUSDT/X/2"                # longer: ended


def a_day(d: pd.Timestamp, coins: int = 30, known: dict | None = None) -> dy.Day:
    """A day of ``coins`` coins with a perpetual each."""
    rng, rows = np.random.default_rng(int(d.timestamp())), {m: [] for m in dy.FIELDS}
    known = {m: {} for m in dy.FIELDS} if known is None else known
    for m in dy.FIELDS:
        for i in range(coins):
            s = "BTCUSDT" if i == 0 else f"C{i:02d}USDT"
            wave = np.sin((d.timestamp() / 3600 + np.arange(24)) / (20 + i)) * 0.2
            p = (5.0 + i) * np.exp(wave + rng.normal(0, 0.004, 24))
            q = 1e6 * np.exp(rng.normal(0, 0.4, 24)) * (
                1 + 40 * np.abs(np.diff(p, prepend=p[0]) / p))
            x = {"open": p, "high": p * 1.004, "low": p * 0.996, "close": p * np.exp(rng.normal(
                0, 0.001, 24)), "quote": q, "buy": q * rng.uniform(0.4, 0.6, 24),
                "trades": q / 1000 * rng.uniform(0.8, 1.2, 24), "hs": np.full(24, 3e-4),
                "first5_buy": q / 9, "first5_quote": q / 4,
                "funding": np.where(np.arange(24) % 8 == 7, rng.normal(1e-4, 1e-4, 24), 0),
                "oi": 1e6 * np.exp(rng.normal(0, 0.02, 24)), "ls_all": rng.uniform(1, 2, 24),
                "ls_top": rng.uniform(1, 2, 24)}
            rows[m].append(dy.Row(f"{s}/{s[:-4]}/0", np.array(
                [x[f] for f in dy.FIELDS[m]], np.float32), 3e-4))
            known[m][s] = {"name": f"{s}/{s[:-4]}/0", "asset": s[:-4], "first":
                           "2024-01-01 01:00:00", "last": str(d + DAY), "close": float(p[-1])}
    return dy.assemble(d, rows, json.loads(json.dumps(known)), np.zeros(24, bool), True)


def test_a_day_file_is_written_once_and_read_as_it_was(tmp_path):
    d = a_day(START)
    dy.write(tmp_path, d)
    e = dy.read(tmp_path, START)
    assert all((d.x[m] == e.x[m]).all() and d.names[m] == e.names[m] for m in dy.FIELDS)
    assert d.known == e.known and dy.days_there(tmp_path) == [START]
    with pytest.raises(FileExistsError):
        dy.write(tmp_path, d)


def test_the_sum_of_every_day_file_stands_in_git(tmp_path, monkeypatch):
    folder, tables = tmp_path / "coin_rank", tmp_path / "tables"
    folder.mkdir()
    days = [dy.write(tables, a_day(START - k * DAY, 2)) for k in (3, 2, 1)]
    run.sign(folder, days[:2])
    monkeypatch.setattr(run, "needed", lambda *_: START - 3 * DAY)
    run.trusted(folder, tables)
    assert not days[2].exists()                    # without a sum: left by a run that broke off
    days[1].write_bytes(days[1].read_bytes()[:-9])                     # half uploaded
    with pytest.raises(SystemExit, match="is not the one"):
        run.trusted(folder, tables)
    days[1].unlink()
    with pytest.raises(SystemExit, match="1 day files are missing"):
        run.trusted(folder, tables)


def test_an_hour_in_which_many_contracts_are_silent_is_named():
    a, b, k = a_day(START - DAY), a_day(START), dy.FIELDS["um"].index("trades")
    b.x["um"][k, :19, 5] = 0
    b.x["um"][k, :22, 7:9] = 0
    b.x["um"][k, :25, 11] = 0
    b.x["spot"][dy.FIELDS["spot"].index("trades"), :10, 11] = 0
    assert dy.holes(b, a, 20) == ["2026-12-30T07", "2026-12-30T08"]


def test_which_contracts_are_looked_at():
    now, bases = pd.Timestamp("2027-02-01"), {"XRP", "XRPB", "ADA", "ADAUP"}
    assert pull.judge("ADAUSDT", "spot", bases, now) is None
    assert pull.judge("ADAUPUSDT", "spot", bases, now) == "leveraged_token"
    assert pull.judge("XRPBUSDT", "spot", bases, now) == "tokenised_share"
    assert pull.judge("XRPBUSDT", "um", bases, now) is None            # counts with a spot pair
    assert pull.judge("TSLAUSDT", "um", bases, now) == "not_crypto"
    assert pull.judge("ADAUSDTSETTLED", "um", bases, now)
    assert pull.base_of("ADAUSDT_270326") is None and pull.base_of("1000PEPEUSDT") == "PEPE"
    assert pull.key("um", "metrics", "ADAUSDT", "", now).endswith(
        "um/daily/metrics/ADAUSDT/ADAUSDT-metrics-2027-02-01.zip")


# ------------------------------------------------------------------------- inputs, no look ahead
@pytest.fixture(scope="module")
def tables(tmp_path_factory):
    folder, known = tmp_path_factory.mktemp("tables"), {m: {} for m in dy.FIELDS}
    with np.errstate(all="ignore"):
        for d in pd.date_range(START - 172 * DAY, START + 2 * DAY):
            dy.write(folder, a_day(d, known=known))
    return folder


def year(last: pd.Timestamp) -> pd.DataFrame:
    t = pd.date_range(last - 380 * DAY, last, freq="4h")
    rng = np.random.default_rng(1)
    return pd.DataFrame(rng.normal(0, 1, (len(t), 5)), t, list(window.YEARLY))


def test_no_input_knows_a_later_hour_of_its_day(tables, tmp_path):
    past = year(START)
    a = window.inputs(window.Window(tables, tmp_path, START), past)
    win = window.Window(tables, tmp_path, START)
    noon = len(win.times) - 12
    for side in win.sides.values():
        for x in side.x.values():
            x[noon:] = x[noon:] * np.random.default_rng(3).uniform(0.5, 2, x[noon:].shape)
    b = window.inputs(win, past)
    assert list(a.t.names) == INPUTS
    early, same = a.g.times[a.t.m] <= START + 12 * H, b.g.times[b.t.m] <= START + 12 * H
    assert early.sum() >= 3 * 25 and (a.t.x[early] == b.t.x[same]).all()
    assert not np.array_equal(a.t.x[~early], b.t.x[~same])
    assert (a.market.iloc[:3] == b.market.iloc[:3]).all().all()


class Kept:
    sum = "0" * 64

    def __init__(self, y):
        self.header = {"year": y, "known_until": f"{y - 1}-12-31 00:00"}


@pytest.fixture
def depot(tables, tmp_path, monkeypatch):
    """A folder of the private repository on made-up tables, the start two days before the new
    year, models for 2026 alone, whose forecasts are three of the inputs."""
    folder, mine = tmp_path / "coin_rank", tmp_path / "tables"
    folder.mkdir()
    mine.mkdir()
    for f in tables.glob("*.npz"):
        if pd.Timestamp(f.stem) < START:
            (mine / f.name).symlink_to(f)
    window.write_market(folder / "market.csv", year(decide.first_decision().normalize()))
    (folder / "state.json").write_text(json.dumps({"start": str(pull.CFG["start"])}))
    years = {2026}

    def of(self, t):
        if t.year not in years:
            raise decide.NoModel(f"the models of {t.year} are not there yet")
        return self.have.setdefault(t.year, Kept(t.year))
    monkeypatch.setattr(decide.Models, "of", of)
    monkeypatch.setattr(decide, "forecasts", lambda p, s: {
        m: p.t.x[:, i] for i, m in enumerate(decide.MODELS)})
    return folder, mine, years


def go(folder, mine, now="2027-01-02 12:00"):
    last = dy.days_there(mine)[-1]
    stopped = run.make_decisions(folder, mine, last)
    run.keep_prices(folder, mine, last)
    return run.compute(folder, pd.Timestamp(now), stopped)


def add(tables, mine, *days):
    for d in days:
        (mine / f"{d:%Y-%m-%d}.npz").symlink_to(tables / f"{d:%Y-%m-%d}.npz")


def test_from_day_files_to_the_site(depot, tables):
    folder, mine, years = depot
    b = go(folder, mine)                                       # the day of the start
    assert publish.problem(b, "coin_rank") is None and b["status"] == "running"
    assert b["through"] == "2026-12-29" and len(b["daily"]) == 1 and b["filled"][:13] == (
        "2026-12-30T01")
    assert {p["side"] for p in b["positions"]} == {"long", "short"} and b["coins_ranked"] == 30
    assert abs(b["long"] + b["short_"]) < 1 and not b["awaits_models"]
    assert len(list((folder / "decisions").glob("*.csv"))) == 42
    add(tables, mine, START, START + DAY)
    b = go(folder, mine)                                       # to the end of the old models
    assert publish.problem(b, "coin_rank") is None
    assert b["awaits_models"] and b["through"] == "2026-12-31" and len(b["daily"]) == 3
    state = json.loads((folder / "state.json").read_text())
    assert state["stopped"] == "the models of 2027 are not there yet"
    assert b["models"] == "2025-12-31" and not (folder / "decisions/2027-01-01T00.csv").exists()
    total = b["realised"] + b["open_result"] + b["funding"] - b["costs"]
    assert b["equity"] - b["initial"] == pytest.approx(total, abs=0.03)
    add(tables, mine, START + 2 * DAY)
    assert go(folder, mine) == b                               # it stands and waits
    kept = {f: hashlib.sha256(f.read_bytes()).hexdigest() for f in folder.rglob("*.csv")
            if f.name != "market.csv"}
    years.add(2027)
    b = go(folder, mine)                                       # the new file is there
    assert not b["awaits_models"] and b["through"] == "2027-01-01" and b["models"] == "2026-12-31"
    assert all(hashlib.sha256(f.read_bytes()).hexdigest() == h for f, h in kept.items())


def test_late_runs_give_the_same(depot, tables, tmp_path):
    folder, mine, _ = depot
    other = tmp_path / "late"
    shutil.copytree(folder, other)
    go(folder, mine)
    for d in (START, START + DAY):
        add(tables, mine, d)
        a = go(folder, mine)
    assert {**a, "generated": 0} == {**go(other, mine), "generated": 0}


def test_a_changed_past_stops_the_run(depot, tables):
    folder, mine, _ = depot
    add(tables, mine, START)
    go(folder, mine)
    f = folder / "decisions/2026-12-28T00.csv"
    f.write_text(f.read_text().replace(",1\n", ",0\n", 2))
    before = (folder / "book.json").read_text()
    with pytest.raises(SystemExit, match="came out differently"):
        go(folder, mine)
    assert (folder / "book.json").read_text() == before


def test_true_funding_replaces_the_estimate(depot, tables):
    folder, mine, _ = depot
    add(tables, mine, START)
    a = go(folder, mine)
    assert a["corrections"] == [] and a["funding_provisional"] == a["funding"] != 0
    stamps = pd.date_range("2026-12-01", "2026-12-31 16:00", freq="8h")
    months.write(folder / "funding", "2026-12", {
        f"C{i:02d}USDT": (8, pd.Series(1e-4 * i, stamps)) for i in range(1, 30)})
    b = go(folder, mine)
    assert b["corrections"][0][0] == "2026-12" and b["corrections"][0][1] != 0
    assert b["funding"] == pytest.approx(a["funding"] + b["corrections"][0][1], abs=0.02)


# --------------------------------------------------------------------------- decisions and models
def test_a_decision_is_kept_as_it_was_made(tmp_path):
    row = {"coin": "AUSDT/A/0", "perpetual": "AUSDT/A/0", "M0": np.float32(0.1), "M1": np.float32(
        -1e-7), "M2": np.float32(3), "score": np.float32(1 / 3), "side": -1}
    d = decide.Decision(START, [row, row | {"perpetual": "", "side": ""}], {"models": 2026})
    decide.write(tmp_path, d)
    e = decide.read(tmp_path, START)
    assert e.rows == [row, row | {"perpetual": "", "side": None}] and e.note == d.note
    with pytest.raises(FileExistsError):
        decide.write(tmp_path, d)
    decide.write(tmp_path, decide.Decision(START + 4 * H, [], {"empty": "x"}))
    assert decide.read(tmp_path, START + 4 * H).rows == []


def test_equal_scores_hang_on_the_hour_alone():
    rng = np.random.default_rng(0)
    z = {m: np.round(rng.random((1, 40)), 1).astype(np.float32) for m in decide.MODELS}
    use, vol, beta = np.ones((1, 40), bool), rng.random((1, 40)), rng.random((1, 40))
    a, b = (decide.score(z, use, vol, beta, START) for _ in range(2))
    c = decide.score(z, use, vol, beta, START + 4 * H)
    assert (a == b).all() and 0 < np.abs(a - c).max() < 1e-4


def test_the_model_file_is_checked(tmp_path):
    pytest.importorskip("torch")
    pytest.importorskip("sklearn")
    f = tmp_path / "2026/states.npz"
    with pytest.raises(decide.NoModel, match="not there yet"):
        decide.Models(tmp_path).of(START)
    total = states.made_up(f, INPUTS)
    with pytest.raises(decide.NoModel, match="without their sum"):
        decide.Models(tmp_path).of(START)
    f.with_name("sum.txt").write_text(total + "\n")
    with pytest.raises(decide.NoModel, match="fails a check"):             # random numbers
        decide.Models(tmp_path).of(START)
    assert decide.Models(tmp_path, made_up=True).of(START).header["year"] == 2026
    f.with_name("sum.txt").write_text("0" * 64)
    with pytest.raises(decide.NoModel, match="fails a check"):
        decide.Models(tmp_path, made_up=True).of(START)


def test_forecasts_through_the_kept_models(tables, tmp_path):
    pytest.importorskip("torch")
    pytest.importorskip("sklearn")
    states.made_up(tmp_path / "states.npz", INPUTS)
    p = window.inputs(window.Window(tables, tmp_path, START), year(START))
    z = decide.forecasts(p, states.load(tmp_path / "states.npz", made_up=True))
    got = decide.choose(p, z, list(p.g.times), {})
    assert len(got) == 6 and all(sum(r["side"] == x for r in d.rows) >= 5 for d in got
                                 for x in (1, -1))


# ---------------------------------------------------------------------------------- the workflow
def test_the_private_job_publishes_nothing():
    text = (frozen.ROOT / "deploy/private/coin-rank.yml").read_text()
    job = yaml.safe_load(text)
    assert job["permissions"] == {"contents": "write"} and "secrets." not in text
    assert "upload-artifact" not in text and "actions/cache" not in text
