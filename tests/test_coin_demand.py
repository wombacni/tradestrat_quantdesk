"""The extra depot "Coin demand from America": its rule against the research code, the day files,
late runs, corrected funding, and what may leave the private repository. All numbers made up."""

import copy
import datetime as dt
import functools
import io
import json
import logging
import shutil
import subprocess
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from quantdesk.coin_demand import book, fetch, publish, rule, run, tables

ROOT = Path(__file__).resolve().parents[1]
CFG = yaml.safe_load(run.CONFIG.read_text())
DAY, H = tables.DAY, tables.H


# ------------------------------------------------------------------ the rule
def test_same_positions_as_the_research_code(tmp_path, monkeypatch):
    """From day files on the disk to the position held, against the code the plan was read with."""
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path))
    for p in ("scripts", "scripts/research/coin_premia", "scripts/research/neutral"):
        monkeypatch.syspath_prepend(str(ROOT / p))
    import coin_demand_seed as proof
    import regions_screen as reg

    rng = np.random.default_rng(4)
    n, coins = 330, [f"C{chr(65 + i // 26)}{chr(65 + i % 26)}USDT" for i in range(75)]
    ix = pd.date_range("2026-01-02", periods=n)
    size = (n, len(coins))
    market = rng.normal(0, 0.03, (n, 1))
    close = np.exp(np.cumsum(market + rng.normal(0, 0.04, size), 0)).astype("float32")
    close = pd.DataFrame(close, ix, coins).astype(float)
    close.iloc[:200, 3], close.iloc[250:, 7] = np.nan, np.nan           # one comes late, one dies
    quote = pd.DataFrame(np.exp(rng.normal(17.2, 0.8, size)).round(0), ix, coins)
    quote = quote.where(close.notna())
    gap = pd.DataFrame(rng.normal(0, 0.002, size), ix, coins)
    fill = close.ffill() * np.exp(rng.normal(0, 0.004, size))
    fill = fill.where(close.notna())
    fill_last = close.ffill().where(fill.isna(), fill)
    spread = pd.DataFrame(1e-4, ix, coins).where(close.notna())
    panel = {"close": close, "quote": quote.fillna(0), "hs": spread, "fill": fill,
             "fill_last": fill_last, "funding_held": close * 0, "funding_day": close * 0,
             "buy": quote / 2, **dict.fromkeys(("oi", "ls_all", "ls_top"), close * 0 + 1)}
    (tmp_path / "panel/h00").mkdir(parents=True)
    for k, f in panel.items():
        f.to_parquet(tmp_path / f"panel/h00/{k}.parquet")
    us = {}
    for c in coins[:55]:
        us[c] = pd.DataFrame({"close": close[c] * np.exp(gap[c]),
                              "money": np.exp(rng.normal(14, 1, n)).round(0)}).dropna()
        for where in ("coinbase", "upbit"):
            (tmp_path / f"ext/{where}_daily_full").mkdir(parents=True, exist_ok=True)
            us[c].to_parquet(tmp_path / f"ext/{where}_daily_full/{c[:-4]}.parquet")
    monkeypatch.setattr(proof, "PANEL", tmp_path / "panel")
    monkeypatch.setattr(reg, "STORE", tmp_path)
    old = proof.research(str(ix[-1].date()))

    for t in ix:                                                         # the same numbers as files
        d, rows = t - DAY, []
        for c in coins:
            if np.isnan(close.at[t, c]):
                continue
            before = t - DAY
            r = {"coin": c, "close": close.at[t, c], "usd": quote.at[t, c],
                 "fill": fill.at[before, c] if before in ix else np.nan, "spread": 1e-4,
                 "spread_last": 1e-4, "funding": ""}
            if c in us and t in us[c].index:
                r |= {"us_close": us[c].close[t], "us_usd": us[c].money[t]}
            rows.append(r)
        monkeypatch.setattr(tables, "number", lambda x, digits: "" if x is None or np.isnan(x)
                            else repr(float(x)))                         # here without rounding
        tables.write_day(tmp_path / "days", d, rows)
    T = tables.Tables(tables.read_days(tmp_path / "days"), CFG["tables"])
    cfg = CFG["rule"]
    target, ok, own = rule.targets(T, cfg)
    held = rule.path(target, ok, cfg)
    assert (old["held"].iloc[-1] != 0).sum() > 30 and old["held"].iloc[-1].abs().sum() > 0.1
    same = {"check_exact": False, "atol": 1e-9, "check_freq": False, "check_names": False}
    pd.testing.assert_frame_equal(held, old["held"], **same)

    # going on from a day in the middle ends at the same position
    mid = ix[260]
    past = old["own"].loc[:mid].tail(800)
    target, ok, _ = rule.targets(T, cfg, past)
    on = rule.path(target, ok, cfg, old["held"].loc[mid].to_dict(), mid)
    pd.testing.assert_frame_equal(on, old["held"].loc[mid + DAY:], **same)


def test_the_settings_are_those_of_the_plan():
    old = yaml.safe_load((ROOT / "config/research/neutral.yaml").read_text())["crypto"]
    new = yaml.safe_load((ROOT / "config/research/coin_premia.yaml").read_text())
    r, u, f = CFG["rule"], old["universe"], old["final"]
    assert [r[k] for k in u] == list(u.values()) and r["fee_bp"] == old["fee_bp_side"]
    assert all(r[k] == f[k] for k in ("vol_target", "vol_span", "vol_least", "most_gross"))
    assert (r["rate"], r["band"]) == (new["final"]["regions"]["rate"],
                                      new["final"]["regions"]["band"])
    assert r["least_names"] == new["regions"]["least_names"]


# ------------------------------------------------------------------ a day of a coin
def hours(first, n, price=10.0, usd=5e6):
    ix = pd.date_range(pd.Timestamp(first) + H, periods=n, freq="1h")
    p = price * np.exp(np.cumsum(np.random.default_rng(1).normal(0, 0.01, n)))
    return pd.DataFrame({"close": p, "quote_volume": usd / 24}, ix)


def test_day_by_day_or_at_once_gives_the_same_rows():
    b = hours("2026-03-01", 24 * 20)
    b = pd.concat([b.iloc[:24 * 6 + 9],                      # stops at 09:00, away for seven days
                   b.iloc[24 * 13 + 9:24 * 15],
                   b.iloc[24 * 15 + 5:].assign(close=lambda x: x.close * 50)])   # another unit
    days = pd.date_range("2026-03-01", periods=20)
    once, end = tables.rows_of("AUSDT", b, {}, days, CFG["tables"])
    known, many = {}, []
    for d in days:
        part = b[(b.index > d) & (b.index <= d + DAY)]
        got, known = tables.rows_of("AUSDT", part, known, pd.DatetimeIndex([d]), CFG["tables"])
        many += got
    key = lambda x: (x[0], x[1]["coin"])                                          # noqa: E731
    assert end == known and sorted(once, key=key) == sorted(many, key=key)
    names = pd.Series([r["coin"] for _, r in once])
    assert list(names.unique()) == ["AUSDT", "AUSDT#2", "AUSDT#3"]
    by = {(str(d.date()), r["coin"]): r for d, r in once}
    assert ("2026-03-08", "AUSDT") not in by                 # a price counts for 24 hours
    row = by["2026-03-03", "AUSDT"]
    assert row["fill"] == b.close[pd.Timestamp("2026-03-03 01:00")]
    assert row["close"] == b.close[pd.Timestamp("2026-03-04")]
    assert row["usd"] == pytest.approx(5e6)


def test_half_spread_as_in_the_research_code(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts/nl"))
    from crypto_base import costs
    t = costs.ticks_day(np.random.default_rng(2), 8e-4, trades=20)
    f = pd.DataFrame({"open": t["open"], "high": t["high"], "low": t["low"], "close": t["close"],
                      "volume": t["volume"], "quote_volume": t["quote"],
                      "taker_buy_base": t["buy_base"], "taker_buy_quote": t["buy_quote"]})
    f.iloc[100:110] = np.nan
    gap = costs.bar_gap(*(f[k].to_numpy() for k in ("volume", "quote_volume", "taker_buy_base",
                                                    "taker_buy_quote", "close"))).astype("float32")
    px = [f[k].to_numpy("float32") for k in ("open", "high", "low", "close")]
    got = tables.spreads(f, 0.5)
    assert got["spread"] == pytest.approx(costs.day_values(gap, *px)[0], rel=1e-6)
    assert got["spread_last"] == pytest.approx(costs.last_bars(gap[:, None])[-1, 0], rel=1e-6)


def test_provisional_funding_by_the_exchanges_formula():
    flat = pd.DataFrame({"open": [2e-4] * 288, "close": [2e-4] * 288})
    # the premium and the way back to the interest rate, for a payment every eight and four hours
    assert tables.provisional(flat, 8) == pytest.approx({8: 1e-4, 16: 1e-4, 24: 1e-4})
    assert tables.provisional(flat, 4)[24] == pytest.approx(0.5e-4)
    high = flat * 0 + 0.003
    assert tables.provisional(high, 8)[8] == pytest.approx(0.0025)
    assert set(tables.provisional(high, 1)) == set(range(1, 25))
    high.iloc[:200] = np.nan
    assert set(tables.provisional(high, 8)) == {24}
    text = tables.pack({8: 1e-4, 24: -2.5e-3})
    assert tables.unpack(text) == {8: 1e-4, 24: -2.5e-3} and tables.unpack("") == {}


def test_a_day_is_written_once(tmp_path):
    row = {"coin": "AUSDT", "close": 1.23456789, "usd": 123456789.0, "fill": float("nan"),
           "funding": "8:0.0001"}
    d = pd.Timestamp("2026-03-01")
    tables.write_day(tmp_path, d, [row])
    got = tables.read_days(tmp_path).iloc[0]
    assert (got.close, got.usd, got.coin, got.funding) == (1.234568, 123457000, "AUSDT",
                                                           "8:0.0001")
    with pytest.raises(FileExistsError):
        tables.write_day(tmp_path, d, [row])
    tables.write_day(tmp_path, d + 2 * DAY, [row])
    with pytest.raises(ValueError, match="missing"):
        tables.read_days(tmp_path)


# ------------------------------------------------------------------ the money
def small(days=6, funding="8:0.0001 16:0.0001 24:0.0001"):
    """Two coins: A rises by 1% from each price to the next, B stands still."""
    rows = []
    for i, d in enumerate(pd.date_range("2026-03-01", periods=days)):
        rows += [{"day": d, "coin": "AUSDT", "close": 100 * 1.01 ** (2 * i + 1), "usd": 1e8,
                  "fill": 100 * 1.01 ** (2 * i), "spread": 1e-4, "spread_last": 1e-4,
                  "funding": funding, "us_close": np.nan, "us_usd": np.nan},
                 {"day": d, "coin": "BUSDT", "close": 5.0, "usd": 1e8, "fill": 5.0,
                  "spread": 1e-4, "spread_last": 1e-4, "funding": funding, "us_close": np.nan,
                  "us_usd": np.nan}]
    T = tables.Tables(pd.DataFrame(rows), CFG["tables"])
    held = pd.DataFrame({"AUSDT": 0.5, "BUSDT": -0.5}, T.close.index)
    return T, held


def test_a_day_of_the_depot_adds_up():
    T, held = small()
    start = pd.Timestamp("2026-03-03")
    c = book.run(T, held, start, 10000, {}, CFG["rule"])
    assert [d for d, _ in c.daily] == ["2026-03-03", "2026-03-04", "2026-03-05", "2026-03-06"]
    side = 6e-4                                              # 5 bp and the half-spread
    first = 10000 - 10000 * side
    # longs pay the rate, shorts get it: with equal sides nothing is left
    assert c.daily[0][1] == pytest.approx(first + 5000 * 0.01) and c.funding == pytest.approx(0)
    at_fill = first + 5000 * 0.01 + 5000 * 1.01 * 0.01
    want = 0.5 * at_fill                                     # back to half and half, and paid for
    moved = abs(want - 5000 * 1.0201) + abs(-want + 5000)
    assert c.daily[1][1] == pytest.approx(at_fill - moved * side + want * 0.01)
    assert c.n_trades == 8
    late = book.run(T, held, T.days[-1], 10000, {}, CFG["rule"])
    assert late.daily == [["2026-03-06", pytest.approx(first + 50)]]      # nothing before the start


def test_entry_profit_and_trades_as_in_the_other_books():
    T, held = small(days=7, funding="")
    cfg = {**CFG, "start": "2026-03-03"}
    t = held.index
    held.loc[t >= "2026-03-04", "AUSDT"] = 0.6                         # the rule wants more
    held.loc[t >= "2026-03-05", "BUSDT"] = 0.0                         # closed
    held.loc[t >= "2026-03-06", "AUSDT"] = -0.2                        # turned
    c = book.run(T, held, pd.Timestamp("2026-03-03"), 10000, {}, CFG["rule"])
    got = [(x["time"][8:10], x["symbol"], x["side"], x["why"]) for x in c.trades]
    assert got == [("03", "AUSDT", "buy", "New position"), ("03", "BUSDT", "sell", "New position"),
                   ("04", "AUSDT", "buy", "Larger long share"),
                   ("05", "BUSDT", "buy", "Position closed"),
                   ("06", "AUSDT", "sell", "Turned short")]
    assert set(c.small) == {"2026-03-04", "2026-03-05", "2026-03-07"}  # only prices had moved them
    assert c.n_trades == len(c.trades) + sum(n for n, *_ in c.small.values())
    assert c.costs == pytest.approx(sum(x["cost"] for x in c.trades)
                                    + sum(x[2] for x in c.small.values()))
    d = run.view(T, held, {}, cfg, pd.Timestamp("2026-03-08 12:00"))
    assert publish.problem(d) is None
    assert_adds_up(d)
    (p,), fill = d["positions"], 100 * 1.01 ** 10
    # turned on the 6th at its fill, made larger or smaller since: the entry is an average price
    assert p["side"] == "short" and p["entry_date"] == "2026-03-06" and p["entry"] >= fill * 0.999
    assert p["pnl"] == pytest.approx(-(p["price"] / p["entry"] - 1), abs=1e-6) and p["pnl"] < 0
    assert p["today"] == pytest.approx(-(p["price"] / p["before"] - 1), abs=1e-6)
    assert p["share"] == -0.2 and [x[0] for x in d["small"]] == sorted(c.small)


def test_a_contract_for_a_thousand_shows_prices_of_one_coin():
    T, held = small(funding="")
    for f in (T.close, T.usd, T.prices, T.spread, held):
        f.columns = ["1000AUSDT", "BUSDT"]
    d = run.view(T, held, {}, {**CFG, "start": "2026-03-03"}, pd.Timestamp("2026-03-08"))
    p = next(p for p in d["positions"] if p["side"] == "long")
    assert p["symbol"] == "A" and p["price"] == pytest.approx(0.1 * 1.01**11)
    assert p["qty"] * p["price"] == pytest.approx(p["value"], abs=0.01)


def test_true_funding_replaces_the_provisional_one():
    T, held = small()
    held["BUSDT"] = 0.0
    start = pd.Timestamp("2026-03-03")
    first = book.run(T, held, start, 10000, {}, CFG["rule"])
    assert first.funding < 0 and first.provisional == pytest.approx(first.funding)
    times = pd.date_range("2026-03-01", "2026-03-07", freq="8h")
    true = {"2026-03": {"AUSDT": dict.fromkeys(times, 3e-4)}}
    c = book.run(T, held, start, 10000, true, CFG["rule"])
    assert c.provisional == 0 and c.funding == pytest.approx(3 * first.funding, rel=1e-3)
    assert c.correction["2026-03"] == pytest.approx(c.funding * 2 / 3)
    # a payment at midnight belongs to the month that begins, as in the archive's files
    assert book.rate({"2026-04": {"AUSDT": {pd.Timestamp("2026-04-01"): 7e-4}}}, T,
                     pd.Timestamp("2026-03-31"), "AUSDT", 24) == (0.0, 7e-4)


# ------------------------------------------------------------------ pulling, with a made-up archive
COINS = [f"C{chr(65 + i)}USDT" for i in range(17)]
FIRST = pd.Timestamp("2026-01-01")


def packed(f: pd.DataFrame) -> bytes:
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        z.writestr("x.csv", f.to_csv(index=False))
    return out.getvalue()


def price_at(name: str, days):
    """A price that swings, each coin in its own time; ``days`` since the first."""
    k = sum(map(ord, name[:2])) * 7 % 31
    return 10 * np.exp(0.2 * np.sin(days / (3 + k % 7) + k))


@functools.cache
def archive_file(url: str) -> bytes:
    if "fundingRate" in url:
        m = pd.Timestamp(url[-11:-4] + "-01")
        t = pd.date_range(m, m + pd.offsets.MonthBegin(1), freq="8h", inclusive="left")
        return packed(pd.DataFrame({"calc_time": t.as_unit("ms").astype("int64") + 3,
                                    "funding_interval_hours": 8, "last_funding_rate": 2e-4}))
    name, day = url.split("/")[-1][:-4], pd.Timestamp(url[-14:-4])
    minutes = {"1h": 60, "5m": 5}[url.split("/")[-2]]
    n = 1440 // minutes
    i = (day - FIRST).days * n + np.arange(n)
    t = pd.date_range(day, periods=n, freq=f"{minutes}min").as_unit("ms").astype("int64")
    p = price_at(name, (i + 1) / n)
    base, usd = np.full(n, 2e6 / n), 2e6 / n * p
    if "premium" in url:
        p, base, usd = np.full(n, 1e-4), p * 0, p * 0
    return packed(pd.DataFrame({
        "open_time": t, "open": p, "high": p * 1.001, "low": p * 0.999, "close": p, "volume": base,
        "close_time": t, "quote_volume": usd, "trades": 9, "taker_buy_base": base / 2,
        "taker_buy_quote": usd / 2 * 1.0002, "ignore": 0}))


class Web:
    """Answers like the archive and Coinbase. ``gone``: parts of an address that do not exist."""

    def __init__(self, gone=()):
        self.gone, self.asked = list(gone), 0

    def get(self, url, **params):
        self.asked += 1
        if any(g in url for g in self.gone):
            return None
        if "delimiter" in params:
            if "spot" in params["prefix"]:
                return b"<x/>"
            names = [*COINS, "BTCUSDT", "SHAREUSDT", "CAUSDTSETTLED", "BTCUSDT_260327"]
            got = "".join(f"<CommonPrefixes><Prefix>a/{c}/</Prefix></CommonPrefixes>"
                          for c in names)
            return f"<x>{got}</x>".encode()
        if url.endswith("/products"):
            return json.dumps([{"base_currency": c[:-4], "quote_currency": "USD"}
                               for c in COINS]).encode()
        if "candles" in url:
            day, name = pd.Timestamp(params["start"][:10]), url.split("/")[-2]
            i = (day - FIRST).days + 1
            p = price_at(name, i) * (1 + 0.003 * np.sin(i / 5 + ord(name[1])))
            return json.dumps([[int(day.timestamp()), 1, 1, 1, p,
                                1e5 * (1.5 + np.sin(i / 9 + 2 * ord(name[1])))]]).encode()
        return archive_file(url)


def start_folder(folder, cfg):
    """The first days as a seed: written with the depot's own code."""
    (folder / "days").mkdir(parents=True)
    state = {"through": "2025-12-31", 
             "seed": {"day": "2026-01-02", "held": {}, "own": [
                 [f"{FIRST - k * DAY:%Y-%m-%d}", 0.01 * (-1) ** k] for k in range(60, 0, -1)]},
             "symbols": {c: {"every": 8} for c in [*COINS, "BTCUSDT"]}}
    pull = Web()
    before = pd.DataFrame()
    for d in pd.date_range(FIRST, periods=2):
        rows, known = fetch.day_rows(d, state, before, fetch.Archive(cfg["fetch"], pull),
                                     fetch.Coinbase(cfg["fetch"], pull), cfg, d + 2 * DAY)
        tables.write_day(folder / "days", d, rows)
        state["symbols"] |= known
        state["through"] = f"{d:%Y-%m-%d}"
        q = pd.Series({r["coin"]: r["usd"] for r in rows})
        before = pd.concat([before, q.to_frame(d).T])
    run.jdump(folder / "state.json", state)
    run.compute(folder, cfg, FIRST + 3 * DAY)                     # notes the start


@pytest.fixture
def cfg():
    c = copy.deepcopy(CFG)
    c["fetch"] |= {"workers": 2, "most_days": 90}
    c["rule"] |= {"median_days": 3, "least_days": 3, "least_names": 15}
    c["start"] = "2026-02-20"
    return c


def go(folder, cfg, now, web=None):
    web, now = web or Web(), pd.Timestamp(now)
    n = run.pull(folder, cfg, fetch.Archive(cfg["fetch"], web), fetch.Coinbase(cfg["fetch"], web),
                 now)
    return n, run.compute(folder, cfg, now)


def files(folder):
    return {f.relative_to(folder).as_posix(): f.read_bytes() for f in folder.rglob("*.*")
            if f.is_file()}


def test_missed_days_are_made_up_with_the_same_result(tmp_path, cfg, caplog):
    caplog.set_level(logging.INFO)
    a, b = tmp_path / "a", tmp_path / "b"
    start_folder(a, cfg)
    shutil.copytree(a, b)
    for d in pd.date_range("2026-03-04 12:00", "2026-03-04 12:00", freq="7D"):
        go(a, cfg, d)
    n, shown = go(b, cfg, "2026-03-04 12:00")
    assert n == 60 and shown["status"] == "running" and shown["through"] == "2026-03-03"
    one, two = files(a), files(b)
    assert one.keys() == two.keys() and [k for k in one if one[k] != two[k]] == []
    assert len(shown["daily"]) == 13 and shown["daily"][0] == ["2026-02-19", 10000.0]
    assert len(shown["positions"]) > 10
    assert "funding/2026-02.csv" in one and shown["corrections"][0][0] == "2026-02"

    # started again without a new day: nothing changes and hardly anything is asked
    web = Web()
    assert go(b, cfg, "2026-03-04 20:00", web)[0] == 0
    assert files(b) == two and web.asked == 0

    # the file is in the agreed form, adds up, and the log holds none of it
    assert publish.problem(shown) is None and not (b / "positions.json").exists()
    assert_adds_up(shown)
    for p in shown["positions"]:
        assert f"{p['price']:.4f}" not in caplog.text and f"{p['value']:.2f}" not in caplog.text


def assert_adds_up(d):
    rows, near = d["positions"], {"abs": 0.05}
    assert d["cash"] + sum(p["value"] for p in rows) == pytest.approx(d["equity"], **near)
    assert d["open_result"] == pytest.approx(sum(p["pnl_usd"] for p in rows), abs=0.2)
    parts = d["realised"] + d["open_result"] + d["funding"] - d["costs"]
    assert parts == pytest.approx(d["equity"] - d["initial"], **near)


def test_a_day_that_is_not_complete_waits(tmp_path, cfg):
    start_folder(tmp_path, cfg)
    before = files(tmp_path)
    web = Web(["klines/CBUSDT/1h/CBUSDT-1h-2026-01-03"])
    assert go(tmp_path, {**cfg, "start": None}, "2026-01-04 09:00", web)[0] == 0
    assert {k: v for k, v in files(tmp_path).items() if k.startswith("days")} == {
        k: v for k, v in before.items() if k.startswith("days")}
    # after the waiting time the coin counts as gone and the day is taken without it
    assert go(tmp_path, {**cfg, "start": None}, "2026-01-06 14:00", web)[0] == 3
    rows = tables.read_days(tmp_path / "days")
    coins = set(rows[rows.day == "2026-01-03"].coin)
    assert "CAUSDT" in coins and "CBUSDT" in coins       # its last price still counts for a day
    state = run.load(tmp_path / "state.json")
    assert state["symbols"]["SHAREUSDT"] == {"left_out": "no_spot_pair"}
    assert "CAUSDTSETTLED" not in state["symbols"] and "BTCUSDT_260327" not in state["symbols"]


def test_a_stop_of_the_archive_is_obeyed(tmp_path, cfg, monkeypatch):
    class Answer:
        status_code, url = 451, "https://data.example/x"

    n = []
    web = fetch.Web(1000)
    monkeypatch.setattr(fetch.requests.Session, "get", lambda *a, **k: n.append(1) or Answer())
    for _ in range(3):
        with pytest.raises(fetch.Stop):
            web.get("https://data.example/x")
    assert len(n) == 1
    start_folder(tmp_path, cfg)
    before = {k for k in files(tmp_path) if k.startswith("days")}
    assert run.pull(tmp_path, cfg, fetch.Archive(cfg["fetch"], web),
                    fetch.Coinbase(cfg["fetch"], web), pd.Timestamp("2026-01-05")) == 0
    assert {k for k in files(tmp_path) if k.startswith("days")} == before


def test_the_past_may_not_change(tmp_path, cfg):
    start_folder(tmp_path, cfg)
    go(tmp_path, cfg, "2026-03-04 12:00")
    kept = (tmp_path / "book.json").read_bytes()
    other = copy.deepcopy(cfg)
    other["rule"]["rate"] = 0.5
    with pytest.raises(SystemExit, match="came out differently"):
        run.compute(tmp_path, other, pd.Timestamp("2026-03-04 13:00"))
    with pytest.raises(SystemExit, match="start may not be changed"):
        run.compute(tmp_path, {**cfg, "start": "2026-02-18"}, pd.Timestamp("2026-03-04 13:00"))
    assert (tmp_path / "book.json").read_bytes() == kept


def test_the_day_of_the_start_is_shown_with_provisional_entries():
    T, held = small()
    start = T.days[-1] + tables.DAY                          # its own table is not there yet
    held.loc[start] = [0.3, -0.4]
    cfg = {**CFG, "start": f"{start:%Y-%m-%d}"}
    d = run.view(T, held, {}, cfg, start + pd.Timedelta(hours=22))
    assert publish.problem(d) is None and d["status"] == "running"
    assert d["through"] < d["start"] == "2026-03-07" and d["daily"] == [["2026-03-06", 10000.0]]
    assert_adds_up(d)
    a, b = sorted(d["positions"], key=lambda p: p["symbol"])
    assert (a["side"], a["share"], b["side"], b["share"]) == ("long", 0.3, "short", -0.4)
    assert a["entry"] == a["price"] == pytest.approx(100 * 1.01 ** 11) and a["pnl"] == 0
    assert d["costs"] == pytest.approx(7000 * 6e-4) and d["equity"] == pytest.approx(9995.8)
    assert [t["time"] for t in d["trades"]] == ["2026-03-07T01:00:00Z"] * 2
    # with the first table the day is worked out anew, from the price of 01:00
    T, held = small(days=7)
    held.loc[start] = [0.3, -0.4]
    d = run.view(T, held, {}, cfg, start + pd.Timedelta(hours=37))
    (a,) = (p for p in d["positions"] if p["symbol"] == "A")
    assert d["through"] == "2026-03-07" and a["entry"] == pytest.approx(100 * 1.01 ** 12)
    late = {**cfg, "start": "2026-03-09"}
    assert run.view(T, held, {}, late, start)["status"] == "waiting"


def test_nothing_is_filled_in_before_the_start():
    state = {"through": "2026-03-03"}
    with pytest.raises(SystemExit, match="nothing of the past"):
        run.note_start(state, "2026-03-02")
    run.note_start(state, "2026-03-04")                      # not begun: it may still be moved
    run.note_start(state, "2026-03-05")
    state["through"] = "2026-03-08"                          # days that were missed come later
    run.note_start(state, "2026-03-05")
    with pytest.raises(SystemExit, match="may not be changed"):
        run.note_start(state, None)


def test_without_a_start_it_waits(tmp_path, cfg):
    assert CFG["start"] is None or pd.Timestamp(CFG["start"]) >= pd.Timestamp("2026-12-28")
    start_folder(tmp_path, cfg)
    _, shown = go(tmp_path, {**cfg, "start": None}, "2026-01-20 12:00")
    assert shown["status"] == "waiting" and "daily" not in shown and "positions" not in shown
    assert publish.problem(shown) is None


def test_the_tables_never_go_into_this_repository():
    with pytest.raises(SystemExit, match="public repository"):
        run.main(["--folder", str(ROOT / "data" / "coin_demand"), "--no-pull"])


# ------------------------------------------------------------------ the door to the site
def depots(out):
    d = json.loads((out / "desk_extra.json").read_text())
    assert d["schema"] == 3 and set(d) == {"schema", "depots"}
    return {x["id"]: x for x in d["depots"]}


def position(symbol, side, qty, price, entry):
    sign = 1 if side == "long" else -1
    return {"symbol": symbol, "kind": "coin", "side": side, "qty": qty, "entry": entry,
            "entry_date": "2026-03-01", "price": price, "before": price,
            "value": sign * qty * price,
            "weight": sign * qty * price / 10010.5, "share": 0.1 * sign, "today": 0.0,
            "today_usd": 0.0, "pnl": sign * (price / entry - 1),
            "pnl_usd": sign * qty * (price - entry)}


GOOD = {"schema": 2, "id": "america", "name": "x", "generated": "x", "start": "2026-03-01",
        "status": "running", "through": "2026-03-01", "asof": "2026-03-02T00:00:00Z", "filled": "x",
        "initial": 10000, "equity": 10010.5, "ret": 0.00105, "before": 10000.0, "today": 0.00105,
        "today_usd": 10.5, "cash": 10010.5, "long": 5000.0, "short_": -5000.0,
        "daily": [["2026-02-28", 10000], ["2026-03-01", 10010.5]], "costs": 1.0, "funding": 0.0,
        "funding_provisional": 0.0, "corrections": [["2026-02", -1.2]], "realised": 0.0,
        "open_result": 11.5, "n_trades": 5, "small": [["2026-03-01", 2, 3.5, 0.002]],
        "positions": [position("A", "long", 40.0, 125.0, 100.0),
                      position("PEPE", "short", 500000.0, 0.008, 0.01),
                      position("NOSPOT", "short", 10.0, 100.0, 100.0)],
        "trades": [{"time": "x", "symbol": "A", "side": "buy", "qty": 40.0, "price": 100.0,
                    "value": 4000.0, "cost": 2.4, "why": "New position"}]}


def down():
    raise OSError("no answer")


def test_only_the_agreed_form_passes(tmp_path):
    private, out = tmp_path / "private", tmp_path / "out"
    f = private / "coin_demand" / "book.json"
    f.parent.mkdir(parents=True)
    said = []

    def take(d, **more):
        f.write_text(json.dumps(d))
        said.append(publish.take(private, out, down, **more))
        return [p.name for p in out.glob("*")] if out.exists() else []

    assert take(GOOD) == ["desk_extra.json"]
    assert depots(out) == {"coin_demand": {**GOOD, "id": "coin_demand"}}
    p, t = GOOD["positions"][0], GOOD["trades"][0]
    for bad in ({**GOOD, "volume": 123.456}, {**GOOD, "schema": 1}, {**GOOD, "status": "x"},
                {**GOOD, "positions": [{**p, "volume": 123.456}]},
                {**GOOD, "positions": [{**p, "weight": "123.456"}]},
                {**GOOD, "positions": [{**p, "symbol": 123.456}]}, {**GOOD, "positions": ["x"]},
                {**GOOD, "trades": [{**t, "side": "x"}]},
                {**GOOD, "small": [["2026-03-01", 2]]},
                {**GOOD, "daily": [["2026-03-01", 1, 123.456]]},
                {**GOOD, "daily": [["AUSDT", 123.456]]},
                {k: v for k, v in GOOD.items() if k != "costs"}, [123.456]):
        assert take(bad) == [] and "refused" in said[-1]     # nor is the file of before left lying
    waiting = {k: GOOD[k] for k in publish.WAITING} | {"status": "waiting", "start": None}
    assert take(waiting) == take({**waiting, "schema": 1}) == ["desk_extra.json"]
    # a build that may be published gets nothing, whatever the file is
    assert take(GOOD, public=True) == [] and "may be published" in said[-1]
    f.unlink()
    assert "no file" in publish.take(private, out, down) and not list(out.glob("*"))
    assert not any(x in y for y in said for x in ("123.456", "10010", "125", "4000"))


@pytest.mark.parametrize(("site", "there"), [("off", True), ("", False), ("on", False),
                                             ("OFF", False), (None, False)])
def test_the_command_refuses_unless_the_site_is_private(tmp_path, monkeypatch, capsys, site, there):
    monkeypatch.setattr(publish, "spot_prices", down)
    monkeypatch.setattr(publish.take, "__defaults__", (down, False))
    if site is None:
        monkeypatch.delenv("PUBLIC_SITE", raising=False)
    else:
        monkeypatch.setenv("PUBLIC_SITE", site)
    (tmp_path / "p/coin_demand").mkdir(parents=True)
    (tmp_path / "p/coin_demand/book.json").write_text(json.dumps(GOOD))
    out = tmp_path / "out"
    assert publish.main(["--private", str(tmp_path / "p"), "--out", str(out)]) == 0
    assert (out / "desk_extra.json").exists() is there
    assert ("refused" in capsys.readouterr().out) is not there


def test_the_public_repository_holds_no_table():
    """Nothing of the folder may be tracked here, and the writer's names appear nowhere as data."""
    got = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True)
    if got.returncode:
        pytest.skip("no git here")
    assert not [f for f in got.stdout.splitlines()
                if f.startswith(("coin_demand/", "private_data/")) or f.endswith("positions.json")]


def test_nothing_reads_the_live_interface():
    for f in (ROOT / "quantdesk/coin_demand").glob("*.py"):
        text = f.read_text()
        if f.name == "publish.py":      # its public address for market data, for the estimate only
            text = text.replace(publish.SPOT, "").replace("data-api.binance.vision", "")
        assert "fapi" not in text and "api.binance" not in text
    assert "fapi" not in json.dumps(CFG["fetch"])


def test_the_value_of_now_is_an_estimate_from_what_has_a_price():
    now = dt.datetime(2026, 3, 2, 14, 7, tzinfo=dt.UTC)
    spot = {"AUSDT": 126.0, "PEPEUSDT": 0.00784}
    e = publish.estimate(GOOD, lambda: spot, now)
    # 40 x 1 up, 500,000 x 0.00016 up on the short side; the coin without a pair stands still
    assert (e["equity"], e["ret"], e["live"]) == (10130.5, 0.01305, 0.9)
    assert (e["today_usd"], e["time"]) == (120.0, "2026-03-02T14:07:00Z")
    assert e["today"] == pytest.approx(120 / 10010.5, abs=1e-6)
    assert (e["long"], e["short_"]) == (5040.0, -4920.0)
    a, pepe, none = e["positions"]
    assert none is None
    assert a == {"price": 126.0, "value": 5040.0, "today": 0.008, "today_usd": 40.0, "pnl": 0.26,
                 "pnl_usd": 1040.0}
    assert (pepe["today"], pepe["pnl"], pepe["pnl_usd"]) == (0.02, 0.216, 1080.0)
    other = {**spot, "PEPEUSDT": 7.84}                     # another coin of that name: left alone
    assert publish.estimate(GOOD, lambda: other, now)["positions"][1] is None
    assert publish.estimate(GOOD, lambda: {"PEPEUSDT": 0.00784}, now) is None        # below half
    assert publish.estimate({"status": "waiting"}, down, now) is None


def test_the_estimate_comes_on_top_and_the_log_names_counts_only(tmp_path):
    private, out = tmp_path / "private", tmp_path / "out"
    (private / "coin_demand").mkdir(parents=True)
    (private / "coin_demand/book.json").write_text(json.dumps(GOOD))
    assert "without an estimate" in publish.take(private, out, down)
    said = publish.take(private, out, lambda: {"AUSDT": 126.0, "PEPEUSDT": 0.00784})
    d = depots(out)["coin_demand"]
    assert {k: v for k, v in d.items() if k != "estimate"} == {**GOOD, "id": "coin_demand"}
    assert len(d["estimate"]) == 9
    assert said.splitlines()[0] == ("extra depot coin_demand: running, 3 positions, "
                                    "with an estimate of now")


RANK = {"coins_ranked": 102, "stakes_lost": 3, "below_minimum": 0.31, "models": "2027-01-02",
        "awaits_models": True}


def test_each_depot_comes_alone_or_with_the_other(tmp_path):
    private, out = tmp_path / "private", tmp_path / "out"
    for name in publish.DEPOTS:
        (private / name).mkdir(parents=True)
    a, b = (private / name / "book.json" for name in publish.DEPOTS)
    waiting = {k: GOOD[k] for k in publish.WAITING} | {"status": "waiting", "start": "2026-12-30"}
    asked = []

    def prices():
        asked.append(1)
        return {"AUSDT": 126.0, "PEPEUSDT": 0.00784}

    a.write_text(json.dumps(GOOD))
    b.write_text(json.dumps({**GOOD, **RANK}))
    publish.take(private, out, prices)
    assert list(depots(out)) == ["coin_demand", "coin_rank"] and len(asked) == 1
    assert {k: depots(out)["coin_rank"][k] for k in RANK} == RANK
    b.write_text(json.dumps(waiting))
    publish.take(private, out, down)
    assert depots(out)["coin_rank"]["status"] == "waiting"
    # one refused or missing leaves the other
    for bad in ({**GOOD, "volume": 123.456}, {**GOOD, "coins_ranked": "123.456"},
                {**GOOD, "models": "123.456"}, {**GOOD, "awaits_models": "123.456"}):
        b.write_text(json.dumps(bad))
        said = publish.take(private, out, down)
        assert list(depots(out)) == ["coin_demand"] and "coin_rank refused" in said
        assert "123.456" not in said
    b.write_text(json.dumps(waiting))
    a.unlink()
    assert "coin_demand: no file" in publish.take(private, out, down)
    assert list(depots(out)) == ["coin_rank"]
    # the further figures belong to the coin ranking alone
    assert publish.problem({**GOOD, **RANK}) and not publish.problem({**GOOD, **RANK}, "coin_rank")
    assert "may be published" in publish.take(private, out, down, public=True)
    assert not list(out.glob("*"))
