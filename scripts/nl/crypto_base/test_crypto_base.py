"""The shared base, on made-up data only: the locked period, identities, fills and ends, look-ahead
of every table a signal can use, costs, readings, the statistics on known numbers, the archive's
files as the downloader leaves them."""

from __future__ import annotations

import copy
import io
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from crypto_base import costs, fake, levels, stats, tables  # noqa: E402
from crypto_base import readings as rd  # noqa: E402
from crypto_base import world as wd  # noqa: E402
from crypto_base.settings import CONFIG, LockedDates, refuse_locked  # noqa: E402

pytestmark = pytest.mark.filterwarnings("ignore::RuntimeWarning")


@pytest.fixture(scope="module")
def world():
    return fake.world(3, coins=60, start="2020-01-01", end="2020-12-31")


# -------------------------------------------------------------------------- the locked period
@pytest.mark.parametrize("end", [None, "2025-01-01", "2026-12-24", pd.NaT])
def test_an_end_in_the_locked_period_is_refused(end):
    with pytest.raises(LockedDates):
        refuse_locked(end)
    with pytest.raises(LockedDates):
        tables.load(end)
    with pytest.raises(LockedDates):
        tables.bills(end)
    with pytest.raises(LockedDates):
        tables.tether(end)


@pytest.mark.parametrize("name", ["BTCUSDT-1h-2025-01.zip", "BTCUSDT-1h-2026-12-24.zip",
                                  "BTCUSDT-aggTrades-2025-03.parquet", "BTCUSDT.parquet"])
def test_a_file_of_the_locked_period_is_refused_before_it_is_opened(tmp_path, monkeypatch, name):
    path = tmp_path / name
    path.write_bytes(b"never read")

    def opened(*a, **k):
        raise AssertionError("the file was opened")
    monkeypatch.setattr(Path, "read_bytes", opened)
    monkeypatch.setattr(pd, "read_parquet", opened)
    for read in (tables.read_bytes, tables.read_reduced):
        with pytest.raises(LockedDates):
            read(path)
    assert tables.check_name(tmp_path / "BTCUSDT-1h-2024-12.zip")


def test_no_other_function_of_the_base_opens_an_archive_file():
    """Every read of a raw or reduced file goes through the two guarded functions."""
    text = Path(tables.__file__).read_text()
    assert text.count(".read_bytes()") == 1                  # inside read_bytes itself
    assert "prepared" not in text.replace("prepared series", "")


# -------------------------------------------------------------------- the archive's own files
def _zip(rows: pd.DataFrame, header: bool) -> bytes:
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        z.writestr("x.csv", rows.to_csv(index=False, header=header))
    return out.getvalue()


def _klines(first: str, n: int, minutes: int, price: float, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    t = (pd.date_range(first, periods=n, freq=f"{minutes}min") - pd.Timestamp("1970-01-01")
         ) // pd.Timedelta("1ms")
    p = price * np.exp(np.cumsum(rng.normal(0, 0.001, n)))
    volume = 6e6 / (1440 / minutes) / p * np.exp(rng.normal(0, 0.3, n))
    buy = volume * 0.55
    return pd.DataFrame({"open_time": t, "open": p, "high": p * 1.002, "low": p * 0.998,
                         "close": p, "volume": volume, "close_time": t + minutes * 60000 - 1,
                         "quote_volume": volume * p, "trades": 5000 // (1440 // minutes) + 5,
                         "taker_buy_base": buy, "taker_buy_quote": buy * p * 1.0005, "ignore": 0})


@pytest.fixture
def store(tmp_path, monkeypatch):
    """A tiny archive: Bitcoin, a renamed coin, LUNA before and after, one coin with a hole."""
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path))
    root = tmp_path / "ext" / "crypto_archive"
    (root / "plan").mkdir(parents=True)
    rows, ledger = [], []

    def add(tier, market, kind, interval, symbol, date, body):
        tree = "data/spot" if market == "spot" else "data/futures/um"
        inner = f"{symbol}/{interval}/" if interval else f"{symbol}/"
        name = interval or kind
        key = f"{tree}/monthly/{kind}/{inner}{symbol}-{name}-{date}.zip"
        path = root / "raw" / key
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
        rows.append((tier, dict(tier=tier, market=market, kind=kind, interval=interval,
                                symbol=symbol, date=date, key=key, size=len(body))))
        ledger.append(json.dumps({"key": key, "bytes": len(body)}))
    spans = {"BTCUSDT": [("2022-04-01", 100)], "ETHUSDT": [("2022-04-01", 100)],
             "LUNAUSDT": [("2022-04-01", 42), ("2022-05-31", 40)],
             "MATICUSDT": [("2022-04-01", 40)], "POLUSDT": [("2022-05-12", 40)],
             "HOLEUSDT": [("2022-04-01", 30), ("2022-05-10", 30)]}
    for i, (symbol, parts) in enumerate(spans.items()):
        for tier, interval, minutes in (("A", "1h", 60), ("B", "5m", 5)):
            t = pd.concat([_klines(a, d * 1440 // minutes, minutes, 10.0 * (i + 1), i)
                           for a, d in parts])
            stamp = pd.to_datetime(t["open_time"], unit="ms")
            for month, g in t.groupby(stamp.dt.strftime("%Y-%m")):
                for market in ("spot", "um"):
                    add(tier, market, "klines", interval, symbol, month,
                        _zip(g, header=market == "um"))
    funding = pd.DataFrame({"calc_time": (pd.date_range("2022-04-01", periods=90, freq="8h")
                                          - pd.Timestamp("1970-01-01")) // pd.Timedelta("1ms") + 3,
                            "funding_interval_hours": 8, "last_funding_rate": 0.0001})
    add("A", "um", "fundingRate", "", "BTCUSDT", "2022-04", _zip(funding, True))
    # a locked file that would break the build if anything opened it
    add("A", "spot", "klines", "1h", "BTCUSDT", "2025-01", b"locked")
    for tier in "AB":
        import csv
        import gzip
        with gzip.open(root / "plan" / f"files_{tier}.csv.gz", "wt", newline="") as fh:
            w = csv.DictWriter(fh, ["tier", "market", "kind", "interval", "symbol", "date", "key",
                                    "size"])
            w.writeheader()
            w.writerows(r for k, r in rows if k == tier)
    pd.DataFrame({"year": [2022], "symbol": ["BTCUSDT"], "group": ["large"]}).to_csv(
        root / "plan" / "tierC_members.csv", index=False)
    (tmp_path / "meta").mkdir()
    (tmp_path / "meta" / "rates.csv").write_text("date,dtb3\n2017-07-31,1.0\n2024-12-30,4.0\n"
                                                 "2025-01-02,not read\n")
    kraken = tmp_path / "ext" / "crypto" / "clean"
    kraken.mkdir(parents=True)
    days = pd.date_range("2024-12-25", "2025-01-05")
    pd.DataFrame({"date": days, "close": np.where(days > "2024-12-31", 9.0, 0.999),
                  "coin": "USDT"}).to_parquet(kraken / "kraken_daily.parquet")
    return tmp_path


def test_tables_from_the_archive(store):
    got = tables.build_bars(say=lambda x: None, processes=1)
    assert got["coins"]["spot"] == 8 and got["files_missing"] == 0
    w = tables.load("2024-12-31", fine=False)
    b = w.spot
    names = set(b.names)
    # LUNA is two coins, a hole of ten days makes two, an unchecked rename is never bridged
    assert {"LUNAUSDT/LUNA_CLASSIC/0", "LUNAUSDT/LUNA2/1", "MATICUSDT/POL/0", "POLUSDT/POL/0",
            "HOLEUSDT/HOLE/0", "HOLEUSDT/HOLE/1"} <= names
    old, new = b.names.index("MATICUSDT/POL/0"), b.names.index("POLUSDT/POL/0")
    assert b.asset[old] == b.asset[new] and b.continued[new] and not b.continued[old]
    assert b.last[old] < b.first[new]
    # bars carry the time they ENDED
    btc = b.names.index("BTCUSDT/BTC/0")
    assert b.times[b.first[btc]] == pd.Timestamp("2022-04-01 01:00")
    assert b.times[-1] == pd.Timestamp("2025-01-01 00:00")
    # funding stamped 8:00:00.003 belongs to the bar that ends at 8:00
    f = w.um.funding[:, w.um.names.index("BTCUSDT/BTC/0")]
    assert w.um.times[np.flatnonzero(f)[1]] == pd.Timestamp("2022-04-01 16:00")
    assert w.usdt.index[-1] == pd.Timestamp("2024-12-31") and w.usdt.iloc[-1] == 0.999
    tables.build_fine(say=lambda x: None, processes=1)
    w = tables.load("2024-12-31")
    hs = w.spot.hs[w.spot.first[btc] + 24 * 35, btc]
    # buyers paid 5 bp above the mean price, so sellers (45%) got 6.1 below it: half the gap
    assert hs == pytest.approx((0.0005 + 0.0005 * 0.55 / 0.45) / 2, rel=0.01)
    part = w.short.load(500000, 500010)
    assert part["close"].shape == (10, len(w.short.cols))
    # the 5-minute and the hourly table of a coin agree
    k = list(w.short.names).index("BTCUSDT/BTC/0")
    i = w.um.names.index("BTCUSDT/BTC/0")
    row = w.um.first[i] + 100
    five = w.short.load(row * 12, row * 12 + 12)
    assert five["quote"][:, k].sum() > 0
    assert tables.version() == tables.version()


def test_spreads_lie_on_the_hourly_coins_when_one_never_clears_the_floor(store):
    """``load`` leaves such a coin out; the table of spreads must keep its row, without a value."""
    for path in (store / "ext" / "crypto_archive" / "raw").rglob("ETHUSDT-1h-*.zip"):
        with zipfile.ZipFile(path) as z:
            t = pd.read_csv(z.open(z.namelist()[0]), header=None, dtype=str)
        head = t.iloc[0, 0] == "open_time"
        t = t.iloc[1:] if head else t
        t = t.apply(pd.to_numeric)
        t[[5, 7, 9, 10]] *= 1e-6                                   # volumes: far below the floor
        t.columns = list(_klines("2022-04-01", 1, 60, 1.0).columns)
        path.write_bytes(_zip(t, header=head))
    quiet = {"say": lambda x: None, "processes": 1}
    tables.build_bars(**quiet)
    for _ in range(2):                                # the second time over old spreads
        tables.build_fine(**quiet)
        for m in ("spot", "um"):
            coins = tables.coin_table().query("market == @m")["coin"].tolist()
            hs = np.load(tables.folder() / f"{m}_60" / "hs.npy")
            assert len(hs) == len(coins)
            with_spread = [n for n, x in zip(coins, hs, strict=True) if np.isfinite(x).any()]
            assert with_spread == tables.fine_coins(m) and "ETHUSDT/ETH/0" not in with_spread
        w = tables.load("2024-12-31")
        assert "ETHUSDT/ETH/0" not in w.spot.names
        assert np.isfinite(w.spot.hs[w.spot.last, np.arange(w.spot.n)]).all()


def _swapped(store, factor: float) -> dict:
    """Spot ETH comes back on 30 April after four days, in another unit. Returns
    the case as the list holds it."""
    last, back = pd.Timestamp("2022-04-26 03:00"), pd.Timestamp("2022-04-30 05:00")
    files = sorted(p for p in (store / "ext" / "crypto_archive" / "raw").rglob("ETHUSDT-*.zip")
                   if "spot" in p.parts)                             # 1h first, April first
    unit = None
    for path in files:
        with zipfile.ZipFile(path) as z:
            t = pd.read_csv(z.open(z.namelist()[0]), header=None)
        end = pd.to_datetime(t[0], unit="ms") + pd.Timedelta(
            minutes=60 if "-1h-" in path.name else 5)
        new = end > back - pd.Timedelta(hours=1)
        if unit is None:                      # so that the first price after is ``factor`` times
            unit = factor * t.loc[end == last, 4].item() / t.loc[end == back, 1].item()
        t[[1, 2, 3, 4]] = t[[1, 2, 3, 4]].mul(np.where(new, unit, 1.0), axis=0)
        t[[5, 9]] = t[[5, 9]].div(np.where(new, unit, 1.0), axis=0)
        t = t[(end <= last) | new]
        t.columns = list(_klines("2022-04-01", 1, 60, 1.0).columns)
        path.write_bytes(_zip(t, header=False))
    return {"market": "spot", "coin": "ETHUSDT/ETH/0", "last": str(last), "back": str(back),
            "factor": factor, "source": "made up"}


def test_the_builder_splits_a_listed_swap_and_the_loader_refuses_an_unlisted_one(store,
                                                                                 monkeypatch):
    from crypto_base.tables import swaps

    quiet, case = {"say": lambda x: None, "processes": 1}, _swapped(store, 100.0)
    told = {"cases": [], "fold": 3, "moves": []}
    monkeypatch.setattr(swaps, "config", lambda: told)
    tables.build_bars(**quiet)
    with pytest.raises(SystemExit, match="price jump.*ETHUSDT/ETH/0"):
        tables.load("2024-12-31", fine=False)
    with pytest.raises(SystemExit, match="price jump"):               # nor are spreads cut from it
        tables.build_fine(**quiet)
    told["moves"] = [{"market": "spot", "coin": case["coin"], "back": case["back"]}]
    assert case["coin"] in tables.load("2024-12-31", fine=False).spot.names     # looked at, real

    told.update(moves=[], cases=[case])
    tables.build_bars(**quiet)
    tables.build_fine(**quiet)
    w = tables.load("2024-12-31")
    b = w.spot
    old, new = b.names.index("ETHUSDT/ETH/0"), b.names.index("ETHUSDT/ETH/1")
    assert b.asset[old] == b.asset[new] and b.continued[new] and not b.continued[old]
    assert b.times[b.last[old]] == pd.Timestamp(case["last"])
    assert b.times[b.first[new]] == pd.Timestamp(case["back"])
    assert np.nanmax(np.abs(b.past(24 * 5))) < 0.5                    # no return spans the swap
    five = w.fine_spot
    a = five.load(0, len(five.times))["trades"][:, [five.names.index(b.names[i])
                                                    for i in (old, new)]] > 0
    assert five.times[np.flatnonzero(a[:, 0])[-1]] == pd.Timestamp(case["last"])
    assert five.times[np.argmax(a[:, 1])] == pd.Timestamp(case["back"]) - pd.Timedelta(minutes=55)
    assert "ETHUSDT/ETH/1" not in w.um.names                         # listed for spot alone

    # trades by size come by symbol: each coin leaves the rows of the other alone
    cut = tables.beyond_swap("spot")
    assert not a[cut["ETHUSDT/ETH/0"], 0].any() and not a[cut["ETHUSDT/ETH/1"], 1].any()
    assert a[: cut["ETHUSDT/ETH/0"].start, 0].any() and tables.beyond_swap("um") == {}
    told["cases"] = [case | {"factor": 10.0}]
    with pytest.raises(SystemExit, match="do not show the swap"):
        tables.build_bars(**quiet)


def test_the_builder_cuts_as_the_patch_of_the_first_tables_did(store, monkeypatch, tmp_path):
    """Hourly bars, 5-minute bars, spreads and lists: the same, bit for bit."""
    from crypto_base.tables import swaps

    quiet, case = {"say": lambda x: None, "processes": 1}, _swapped(store, 100.0)
    told = {"cases": [], "fold": 3, "moves": []}
    monkeypatch.setattr(swaps, "config", lambda: told)
    with monkeypatch.context() as m:
        m.setattr(tables, "refuse_jumps", lambda fine: None)          # as the first builder was
        tables.build_bars(**quiet)
        tables.build_fine(**quiet)
    swaps.apply(tables.folder(), {"before": tables.version(), "cases": [case]}, "2026-01-01",
                lambda *_: None)
    patched = tables.version()
    tables.folder().rename(tmp_path / "patched")
    tables.folder().mkdir()
    told["cases"] = [case]
    tables.build_bars(**quiet)
    tables.build_fine(**quiet)
    assert tables.version() == patched


def test_an_unfinished_download_is_refused(store):
    next((store / "ext" / "crypto_archive" / "raw").rglob("ETHUSDT-1h-2022-05.zip")).unlink()
    with pytest.raises(SystemExit, match="wait for the download"):
        tables.build_bars(say=lambda x: None, processes=1)


def test_what_is_no_single_coin_is_left_out(store, monkeypatch):
    """Index and basket perpetuals, stable coins, wrapped forms: in no table, and tables that still
    hold one are refused."""
    listed = tables.NOT_COINS
    assert {"BTCDOM", "DEFI", "FOOTBALL", "BLUEBIRD", "DOTECO", "BKRW", "BETH"} <= listed
    assert not listed & {"BTC", "ETH", "JUP", "NXM"}
    quiet = {"say": lambda x: None, "processes": 1}
    tables.build_bars(**quiet)
    assert "HOLE" in tables.load("2024-12-31", fine=False).assets
    monkeypatch.setattr(tables, "NOT_COINS", frozenset({"HOLE"}))
    with pytest.raises(SystemExit, match="HOLE"):
        tables.load("2024-12-31", fine=False)
    tables.build_bars(**quiet)
    w = tables.load("2024-12-31", fine=False, trim=False)
    assert "HOLE" not in w.assets and len(w.spot.names) == 6


def test_a_perpetual_held_twice_by_the_archive_counts_once(store):
    """The copy under the symbol plus SETTLED has the same bars; what it has alone stays."""
    import csv
    import gzip

    root = store / "ext" / "crypto_archive"
    path = root / "plan" / "files_A.csv.gz"
    with gzip.open(path, "rt", newline="") as fh:
        rows = list(csv.DictReader(fh))
    for r in [r for r in rows if r["symbol"] in ("ETHUSDT", "MATICUSDT") and r["market"] == "um"]:
        new = {**r, "symbol": r["symbol"] + "SETTLED",
               "key": r["key"].replace(r["symbol"], r["symbol"] + "SETTLED")}
        (root / "raw" / new["key"]).parent.mkdir(parents=True, exist_ok=True)
        (root / "raw" / new["key"]).write_bytes((root / "raw" / r["key"]).read_bytes())
        rows.append(new)
        if r["symbol"] == "MATICUSDT" and r["date"] == "2022-05":  # here the plain one has a hole
            rows.remove(r)
    with gzip.open(path, "wt", newline="") as fh:
        w = csv.DictWriter(fh, list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    tables.build_bars(say=lambda x: None, processes=1)
    um = tables.load("2024-12-31", fine=False, trim=False).um
    assert not [n for n in um.names if n.startswith("ETHUSDTSETTLED")]
    for coin in ("ETH", "MATIC"):
        mine = [i for i, n in enumerate(um.names) if n.startswith(coin)]
        assert (um.traded[:, mine].sum(axis=1) <= 1).all()
    copy_, plain = (um.names.index(x) for x in ("MATICUSDTSETTLED/MATIC/0", "MATICUSDT/POL/0"))
    assert um.first[copy_] == um.last[plain] + 1


def _step(store, tier, symbol, month):
    """The raw file of one spot month."""
    name = f"{symbol}-{'1h' if tier == 'A' else '5m'}-{month}.zip"
    return next((store / "ext" / "crypto_archive" / "raw" / "data" / "spot").rglob(name))


def test_five_minute_tables_are_cut_again_when_a_file_arrives_later(store, monkeypatch):
    """Built with a hole (--allow-missing), then the file comes: the coin is cut again."""
    quiet = {"say": lambda x: None, "processes": 1}
    path = _step(store, "B", "BTCUSDT", "2022-05")
    body = path.read_bytes()
    path.unlink()
    monkeypatch.setattr(tables, "REQUIRE_ALL", False)
    tables.build_bars(**quiet)
    tables.build_fine(**quiet)
    row = int((pd.Timestamp("2022-05-20") - tables.START["spot"]) / pd.Timedelta("5min"))
    k = tables.fine_coins("spot").index("BTCUSDT/BTC/0")

    def trades():
        return np.load(tables.folder() / "spot_5" / "trades.npy", mmap_mode="r")[k, row]
    assert trades() == 0
    path.write_bytes(body)
    tables.build_fine(**quiet)
    assert trades() > 0


def test_a_loud_new_listing_gets_a_spread_although_it_never_clears_the_floor():
    """K3 buys it after a day or a week; without 5-minute bars it would trade at no spread."""
    w = fake.world(5, coins=40, start="2020-01-01", end="2020-06-30", traps=())
    b = w.spot
    i = int(np.flatnonzero(b.first > 24 * 25)[0])
    d = b.first[i] // 24
    for k in ("quote", "buy", "trades"):
        getattr(b, k)[24 * (d + 8):, i] = 0                        # loud for a week, then dead
    b.quote[24 * d: 24 * (d + 8), i] = 9e6 / 24
    b._cache.clear()
    w.universe = {}
    assert not wd.universe(w)["spot"].before_flags[:, i].any()
    assert i in tables.wanted_coins(w)["spot"]


def test_the_depth_is_that_within_one_percent(tmp_path, monkeypatch):
    """The archive has no band closer to the price; no table claims one."""
    path = tmp_path / "AUSDT-bookDepth-2023-01-01.parquet"
    ends = tables.grid("um", 5)[320000:320002]
    t = pd.DataFrame([(e, p, 3.0 if p == -1.0 else 1.0) for e in ends for p in (-5.0, -1.0, 1.0,
                                                                                5.0)],
                     columns=["bar_end", "percentage", "notional"])
    monkeypatch.setattr(tables.ca, "reduced_path", lambda *_: path)
    for rows, known in ((t, True), (t[t["percentage"].abs() > 1], False)):
        rows.to_parquet(path)
        _, _, got = tables._drawn(("bookDepth", "um", 0, [{"key": "x"}]))
        assert (got is not None) is known
        if known:
            assert set(got) == {"depth"} and np.nanmax(got["depth"]) == 0.5
    assert "near" not in wd.LEVEL_TABLES


def test_the_drawn_list_is_that_of_the_tables(store):
    """A list of the old rule is refused, and what the tests read is hashed with the tables."""
    from crypto_base.tables import ca

    tables.build_bars(say=lambda x: None, processes=1)
    before = tables.version()
    assert tables.drawn_assets(["BTC"]) == {}                      # nothing cut yet
    with pytest.raises(ca.Stop, match="not drawn by the rule"):
        tables.build_drawn(say=lambda x: None, processes=1)
    pd.DataFrame({"year": [2022], "symbol": ["BTCUSDT"], "group": ["large"]}).to_csv(
        tables.folder() / "drawn.csv", index=False)
    assert tables.drawn_assets(["BTC", "ETH"])[2022].tolist() == [True, False]
    assert tables.version() != before


def test_values_beside_the_bars_wait_for_their_stamp_and_know_nothing_later():
    times = tables.grid("um", 5)[:600]
    stamps = pd.Series(times[:500])
    x = np.arange(500, dtype=float)
    got = tables.held(times, stamps, x)
    assert np.isnan(got[0]) and got[1] == 0 and got[300] == 299    # five minutes after the stamp
    assert np.isnan(got[-1])                                       # an hour old at most
    y = np.where(np.arange(500) > 250, -1.0, x)
    np.testing.assert_array_equal(got[:252], tables.held(times, stamps, y)[:252])


def test_the_spread_of_an_hour_knows_nothing_later(tmp_path, monkeypatch):
    monkeypatch.setattr(tables, "folder", lambda: tmp_path)
    b = fake.world(3, coins=6, start="2020-01-01", end="2020-02-29").spot
    rng = np.random.default_rng(0)
    gap = rng.random((6, len(b.times) * 12)).astype(np.float32) / 100
    day = rng.random((6, len(b.times) // 24)).astype(np.float32) / 100

    def table(gap, day):
        tables.hourly_spreads(b, list(range(6)), {"gap": gap, "hs_day": day}, tmp_path)
        return np.load(tmp_path / "spot_60" / "hs.npy")
    a, row = table(gap, day), 24 * 40 + 9
    late_gap, late_day = gap.copy(), day.copy()
    late_gap[:, (row + 1) * 12:] *= 9
    late_day[:, 40:] *= 9                                          # day 40 has not ended
    c = table(late_gap, late_day)
    np.testing.assert_array_equal(a[:, : row + 1], c[:, : row + 1])
    assert not np.array_equal(a, c)


def test_a_checked_rename_is_joined():
    cfg = {"renames": [{"symbol": "AUSDT", "asset": "X", "verified": True},
                       {"symbol": "BUSDT", "asset": "X", "verified": True}]}
    assert tables.coin_name("AUSDT", "X", 0, cfg) == "X"
    cfg["renames"][1]["verified"] = False
    assert tables.coin_name("AUSDT", "X", 0, cfg) == "AUSDT/X/0"


# ------------------------------------------------------------------------------- look-ahead
TABLES = ("open", "high", "low", "close", "quote", "buy", "trades", "hs", "funding")


def later_changed(w: wd.World, row: int) -> wd.World:
    """Every value after the hour ``row`` is another one: prices, volumes, funding, positioning,
    spreads, and half of the coins stop trading."""
    out = copy.copy(w)
    rng = np.random.default_rng(1)
    for name in ("spot", "um"):
        b = getattr(w, name)
        new = copy.copy(b)
        new._cache = {}
        for k in TABLES:
            x = getattr(b, k)
            if x is None:
                continue
            x = x.copy()
            x[row + 1:] *= np.exp(rng.normal(0, 1.0, x[row + 1:].shape)).astype(np.float32)
            if k in ("quote", "buy", "trades"):
                x[row + 1:, ::2] = 0
            elif k in ("open", "high", "low", "close"):
                x[row + 1:, ::2] = np.nan
            setattr(new, k, x)
        new.more = {k: np.concatenate([v[: row + 1], v[row + 1:][::-1] * 1.7])
                    for k, v in b.more.items()}
        setattr(out, name, new)
    out.universe = {}
    return out


@pytest.mark.parametrize("day", [120, 233])
def test_nothing_known_at_a_midnight_uses_a_later_value(world, day):
    row = 24 * day + 23
    a, b = wd.universe(world), wd.universe(later_changed(world, row))
    for m in ("spot", "um"):
        for k in ("eligible", "before_flags", "flagged", "cls", "beta", "beta_btc", "sigma",
                  "usual_hour", "usual_day", "median_hour", "median_day", "order"):
            x, y = getattr(a[m], k)[: day + 1], getattr(b[m], k)[: day + 1]
            np.testing.assert_array_equal(x, y, err_msg=f"{m} {k}")
            assert not np.array_equal(np.nan_to_num(getattr(a[m], k)[day + 5:]),
                                      np.nan_to_num(getattr(b[m], k)[day + 5:])), k


def test_signals_of_a_bar_use_that_bar_and_no_later_one(world):
    row = 24 * 200 + 11
    other = later_changed(world, row)
    for m in ("spot", "um"):
        a, b = getattr(world, m), getattr(other, m)
        for f in (lambda x: x.level, lambda x: x.past(24), lambda x: x.imbalance(24),
                  lambda x: x.total("quote", 4), lambda x: x.more["oi"]):
            np.testing.assert_array_equal(f(a)[: row + 1], f(b)[: row + 1])


def test_stamps_shifted_by_one_bar_are_found():
    """If a table were dated by the START of its bars, the first bar after a midnight signal would
    already be in it: the check above has to fail then."""
    w = fake.world(4, coins=30, start="2020-01-01", end="2020-04-30")
    row = 24 * 60 + 23
    b = later_changed(w, row)
    early_a, early_b = np.roll(w.spot.close, -1, axis=0), np.roll(b.spot.close, -1, axis=0)
    with pytest.raises(AssertionError):
        np.testing.assert_array_equal(early_a[: row + 1], early_b[: row + 1])


# ------------------------------------------------------------------------- fills and the end
def small_fills(end="last_close", wait=2):
    nan = np.nan
    price = np.array([[10, 10], [11, nan], [12, nan], [13, 14], [14, nan], [15, nan], [16, nan]],
                     dtype=np.float32)
    traded = np.isfinite(price)
    return rd.fills(price, price, traded, np.array([False, True]), wait,
                    np.full(price.shape, 0.001, np.float32), None, end)


def test_an_order_waits_for_a_trade_and_is_void_after_its_time():
    f = small_fills(wait=2)
    assert f.price[1, 1] == 14 and f.ok[1, 1]                # two bars later
    assert not small_fills(wait=1).ok[1, 1]
    assert not f.ok[4, 1]                                    # it never trades again


def test_what_a_holder_gets_at_the_end():
    cost = 3 * (0.0010 + 0.001)
    assert small_fills().price[5, 1] == pytest.approx(14 * (1 - cost))
    assert small_fills("half_lost").price[5, 1] == pytest.approx(7 * (1 - cost))
    got = small_fills().forward(1, 3, 0)
    assert got[0, 0] == pytest.approx(14 / 11 - 1)           # signal 0, in at 1, out at 4
    assert np.isnan(got[4, 0])                               # the outcome lies beyond the data
    assert got[2, 1] == pytest.approx(-cost, abs=1e-6)       # in at 14, held to the end


def test_the_fill_leaves_one_full_bar_after_the_signal(world):
    b = world.spot
    f = rd.Outcomes(b, "middle").f(12)
    i = int(np.argmax(b.trades.sum(axis=0)))
    t = 3003
    # bar t+1 starts when the signal bar ends; the headline fills at the open of bar t+2
    assert f[t, i] == pytest.approx(b.open[t + 14, i] / b.open[t + 2, i] - 1, rel=1e-4)
    early = rd.Outcomes(b, "middle", early=True).f(12)
    assert early[t, i] == pytest.approx(b.open[t + 13, i] / b.open[t + 1, i] - 1, rel=1e-4)
    d = world.days_of(b)
    long = rd.Outcomes(d, "long").f(7)
    assert long[100, i] == pytest.approx(d.close[108, i] / d.close[101, i] - 1, rel=1e-4)


def test_funding_inside_the_holding_time_is_paid(world):
    b = world.um
    i = int(np.argmax(b.trades.sum(axis=0)))
    t = 24 * 100 + 3                                          # signal 04:00, in at 05:00
    o = rd.Outcomes(b, "middle")
    price = b.open[t + 14, i] / b.open[t + 2, i] - 1
    paid = b.funding[t + 2: t + 14, i].sum()                  # to 17:00: funding of 8 and 16
    assert np.count_nonzero(b.funding[t + 2: t + 14, i]) == 2
    assert o.f(12)[t, i] == pytest.approx(price - paid, abs=1e-6)


# ------------------------------------------------------------------------------- the readings
def test_readings_by_hand():
    f = np.array([[0.01, 0.03, 0.05, 0.10, 0.20]], dtype=np.float32)
    use = np.array([[True, True, True, True, False]])
    cls = np.array([[0, 0, 0, 1, 1]])
    assert rd.e1(f, use, cls)[0, :3] == pytest.approx([-0.03, 0.0, 0.03], abs=1e-7)
    assert np.isnan(rd.e1(f, use, cls)[0, 3])                 # nobody else in its class
    beta = np.full((1, 5), 0.5, np.float32)
    assert rd.eb(f, use, beta)[0, 0] == pytest.approx(0.01 - 0.5 * 0.0475)
    fifth = np.array([[0, 0, 1, 1, -1]])
    e = rd.e2(f, use, fifth)
    assert e[0, :4] == pytest.approx([-0.01, 0.01, -0.025, 0.025])


def test_against_coins_of_the_same_volatility():
    f = np.array([[0.01, 0.03, 0.10, 0.20] + [0.0] * 6], dtype=np.float32)
    sigma = np.array([[1, 1.1, 5, 5.1, 2, 2.1, 3, 3.1, 4, 4.1]])
    got = rd.e_vol(f, np.ones((1, 10), bool), sigma)             # five classes of two coins
    assert got[0, :4] == pytest.approx([-0.02, 0.02, -0.10, 0.10], abs=1e-6)


def test_groups_need_enough_coins():
    x = np.arange(20, dtype=float)[None, :]
    top, bottom = rd.outer(x, np.ones((1, 20), bool))
    assert not top.any()                                      # 20 coins give groups of four
    x = np.arange(25, dtype=float)[None, :]
    top, bottom = rd.outer(x, np.ones((1, 25), bool))
    assert top[0, -5:].all() and top.sum() == 5 and bottom[0, :5].all()
    x = np.arange(15, dtype=float)[None, :]
    assert rd.outer(x, np.ones((1, 15), bool), small=True)[0].sum() == 3


def test_beta_is_cut_and_drawn_a_quarter_of_the_way_to_one():
    rng = np.random.default_rng(0)
    x = rng.normal(0, 0.01, 400)
    y = np.column_stack([2 * x, 9 * x, -1 * x])
    got = wd.slopes(y, x, np.array([399, 50]))
    assert got[0] == pytest.approx([1.75, 2.5, 0.25], abs=1e-5)  # 2, cut to 3, cut to 0
    assert (got[1] == 1).all()                                 # fewer than 120 values


def test_size_classes_rank_the_assets_above_the_floor(world):
    u = wd.universe(world)["spot"]
    d = 300
    assert ((u.cls[d] >= 0) == u.before_flags[d]).all()
    assert (u.cls[d] == 0).sum() <= CONFIG["classes"]["large"]
    size = pd.DataFrame(world.days_of(world.spot).quote).rolling(90, min_periods=30).median()
    big, mid = u.cls[d] == 0, u.cls[d] == 1
    assert size.iloc[d][big].median() > size.iloc[d][mid].median()


def test_an_odd_trade_size_is_looked_at_in_the_small_class_alone():
    w = fake.world(5, coins=110, start="2020-01-01", end="2020-06-30", traps=())
    before = wd.universe(w)["spot"]
    day = 150
    picks = [int(np.flatnonzero(before.eligible[day] & (before.cls[day] == g))[0])
             for g in (0, 1, 2)]
    w.spot.trades[:, picks] *= 40                               # forty times smaller trades
    w.spot._cache.clear()
    w.universe = {}
    after = wd.universe(w)["spot"]
    assert after.before_flags[day, picks].all()
    assert after.flagged[day, picks].tolist() == [False, False, True]


def test_a_coin_without_a_spread_is_never_eligible():
    """Its trades would be charged no spread. The rules before the filters do not ask for one: the
    builder needs them before there are spreads."""
    def world():
        return fake.world(5, coins=60, start="2020-01-01", end="2020-04-30", traps=())
    w = world()
    before = wd.universe(w)["spot"]
    day = 100
    i, j = np.flatnonzero(before.eligible[day])[:2]
    assert before.priced[before.eligible].all()
    w = world()
    w.spot.hs[:, i] = np.nan                                    # never
    w.spot.hs[24 * day: 24 * day + 24, j] = np.nan              # on one day
    for flagged in (False, True):
        u = wd.universe(w, with_flagged=flagged)["spot"]
        assert not u.eligible[:, i].any() and u.before_flags[day, i]
        assert not u.eligible[day, j] and u.eligible[day - 1, j] and u.eligible[day + 1, j]
    assert i in tables.wanted_coins(w)["spot"]


def test_the_floor_alone_is_no_estimate_of_a_spread():
    daily = np.array([[np.nan, 0.001], [np.nan, np.nan]])
    recent = np.array([[np.nan, np.nan], [0.00001, np.nan]])
    got = costs.charged(daily, recent, np.array([0, 1]))
    assert np.isnan(got[0, 0]) and got[1, 0] == pytest.approx(0.00005)
    assert got[:, 1] == pytest.approx([0.001, 0.001])


def test_only_assets_that_ever_clear_the_floor_are_kept():
    quote = np.zeros((24 * 40, 4))
    quote[:, 0] = 6e6 / 24                                      # above it for a month
    quote[:, 1] = 4e6 / 24                                      # never
    quote[24 * 30: 24 * 38, 2] = 9e6 / 24                       # a new listing with a loud week
    quote[24 * 30: 24 * 38, 3] = 1e6 / 24                       # a quiet one
    first = np.array([0, 0, 24 * 30, 24 * 30])
    assert tables.worth_keeping(quote, quote, np.array([7, 8, 9, 5]), first) == {7, 9}


def test_the_floor_by_hand():
    w = fake.world(5, coins=30, start="2020-01-01", end="2020-04-30", traps=())
    b = w.spot
    i = int(np.argmax(b.trades.sum(axis=0)))
    b.trades[24 * 80 + 23, i] = 0                             # no trade in the hour before midnight
    b._cache.clear()
    w.universe = {}
    u = wd.universe(w)["spot"]
    assert u.before_flags[79, i] and not u.before_flags[80, i] and u.before_flags[81, i]


# ------------------------------------------------------------------------------------- costs
@pytest.mark.parametrize("trades", [20, 200])
@pytest.mark.parametrize("vol", [0.03, 0.08])
def test_half_spread_known(trades, vol):
    """The plan's check: inside a factor of 1.5 on made-up trades with known spreads. It holds, so
    the high-low estimate is not added (``use_high_low: false``)."""
    got = costs.spread_check(vol_day=vol, trades=trades, days=6)
    assert got["inside"].all(), got
    assert CONFIG["half_spread"]["use_high_low"] is False


def test_the_spread_charged_is_the_larger_of_a_month_and_the_last_hour():
    daily = np.array([[0.001], [0.002], [0.003]])
    recent = np.array([[0.0001], [0.009]])
    got = costs.charged(daily, recent, np.array([2, 2]))
    assert got[:, 0] == pytest.approx([0.002, 0.009])
    assert costs.charged(daily, recent, np.array([-1, -1]))[0, 0] == pytest.approx(0.0001)


def test_price_step_and_floor():
    p = np.array([1.0, 1.01, 1.03, np.nan, 1.01])
    assert costs.price_step(p) == pytest.approx(0.01)
    v = costs.day_value(np.zeros(5), p, p, p, p, False)
    assert v == pytest.approx(0.01 / 2 / 1.01)


def test_the_waiting_order_fills_in_parts_and_only_below_its_limit():
    low = np.array([90.0, 100.0, 99.9, 99.0, 99.0])
    sold = np.full(5, 3000.0)
    # bar 0 never fills, bar 1 only touches, bars 2 to 4 give a tenth of 3,000 each
    got, last = costs.waiting_fill(100.0, 500.0, low, sold, 0.01, 5)
    assert got == pytest.approx(1.0) and last == 3
    got, _ = costs.waiting_fill(100.0, 500.0, low, sold, 0.01, 3)
    assert got == pytest.approx(0.6)
    assert costs.waiting_fill(100.0, 500.0, low, sold, 5.0, 5)[0] == 0


# -------------------------------------------------------------------------------- statistics
def sample(x, n=None, size=None, years=2):
    s = stats.Sample(size or len(x), np.repeat(np.arange(years), -(-len(x) // years))[: len(x)])
    n = np.ones(len(x), int) if n is None else np.asarray(n)
    s.add(np.repeat(np.arange(len(x)), n), np.repeat(x, n))
    return s


def test_a_unit_counts_with_at_most_ten_events():
    s = sample([1.0, 0.0], [100, 5])
    assert s.estimate() == pytest.approx(10 / 15)
    assert s.estimate(plain=True) == pytest.approx(0.5)
    s.pooled = True
    assert s.estimate() == pytest.approx(100 / 105)


def one_by_one(a, e, pool, cls, runs, rng):
    """Deals drawn the slow and obvious way."""
    v, block = np.where(pool, e, 0.0), np.where(pool, cls, 9).astype(float)
    mine = np.take_along_axis(a, np.argsort(block, axis=1, kind="stable"), axis=1)
    out = np.zeros(runs)
    for r in range(runs):
        order = np.argsort(block + rng.random(v.shape) * 0.999, axis=1)
        out[r] = (mine * np.take_along_axis(v, order, axis=1)).sum()
    return out


def test_the_closed_form_placebo_equals_drawn_deals():
    rng = np.random.default_rng(0)
    rows, coins = 40, 30
    e, cls = rng.standard_t(3, (rows, coins)), rng.integers(0, 3, (rows, coins))
    pool = rng.random((rows, coins)) < 0.9
    pick = pool & (rng.random((rows, coins)) < 0.2)
    pick[:, 0] = pool[:, 0] = True
    a = pick / pick.sum(axis=1, keepdims=True)
    mu, var = stats.deal_moments(a, e, pool, cls)
    slow = one_by_one(a, e, pool, cls, 4000, rng)
    with stats.dealing(20000):
        s, d = stats.Sample(1, np.zeros(1, int), pooled=True), stats.Dealer(1)
        s.add(np.zeros(rows, int), (a * np.where(pool, e, 0)).sum(axis=1))
        stats.deal_groups(s, d, 0, np.zeros(rows, int), a, e, pool, cls)
    fast = s.dealt() * rows
    for drawn, n in ((slow, 4000), (fast, 20000)):
        assert drawn.mean() == pytest.approx(mu.sum(), abs=4 * drawn.std() / n**0.5)
        assert drawn.std() == pytest.approx(np.sqrt(var.sum()), rel=0.05)
    # the whole distribution, not only its first two moments
    q = [0.01, 0.1, 0.5, 0.9, 0.99]
    assert np.quantile(slow, q) == pytest.approx(np.quantile(fast, q), abs=0.25 * fast.std())


def test_blocks_drawn_together_are_those_drawn_one_by_one():
    """The quick way of dealing groups gives the distribution of the plain one."""
    rng = np.random.default_rng(5)
    rows, coins = 300, 60
    e = np.exp(rng.standard_t(4, (rows, coins))) / 50
    cls = np.where(np.arange(coins) < 15, 0, np.where(np.arange(coins) < 35, 1, 2))
    cls, pool = np.tile(cls, (rows, 1)), rng.random((rows, coins)) < 0.8
    t = rd.tiles(rng.random((rows, coins)), pool)
    a = (t == 4) / (t == 4).sum(axis=1)[:, None] - (t == 0) / (t == 0).sum(axis=1)[:, None]
    unit = np.arange(rows) // 6
    got = []
    for f in (stats.deal_groups, stats._deal_rows):
        with stats.dealing(20000):
            s, d = stats.Sample(50, np.zeros(50, int)), stats.Dealer(4)
            s.add(unit, (a * np.where(pool, e, 0)).sum(axis=1), 0, *stats.deal_moments(
                a, e, pool, cls))
            f(s, d, 0, unit, a, e, pool, cls)
        got.append(s.dealt())
        mu, sd = s.placebo()
        assert got[-1].mean() == pytest.approx(mu, abs=0.03 * sd)
        assert got[-1].std() == pytest.approx(sd, rel=0.02)
        assert np.abs(np.corrcoef(got[-1][:-1], got[-1][1:])[0, 1]) < 0.03
    q = [0.001, 0.01, 0.1, 0.5, 0.9, 0.99, 0.999]
    assert np.quantile(got[0], q) == pytest.approx(np.quantile(got[1], q), abs=0.15 * sd)


def test_drawn_deals_are_as_good_as_independent():
    """The shared table of permutations must not tie the deals of one block to those of another."""
    rng = np.random.default_rng(3)
    with stats.dealing(20000):
        d = stats.Dealer(2)
        a = np.r_[np.full(3, 1 / 3), np.full(3, -1 / 3), np.zeros(6)]
        x = np.array([d.weights(a, rng.standard_t(3, 12)) for _ in range(60)])
        c = np.corrcoef(x)
        assert np.abs(c[np.triu_indices(60, 1)]).max() < 0.05
        total = x.sum(axis=0)
        assert np.abs(np.corrcoef(total[:-1], total[1:])[0, 1]) < 0.03
        trace = np.array([d.trace(rng.normal(size=(8, 8))) for _ in range(40)])
        assert np.abs(np.corrcoef(trace)[np.triu_indices(40, 1)]).max() < 0.05


def test_the_larger_p_counts_once_deals_are_drawn():
    s = sample(np.full(60, 1.0), np.full(60, 3))
    s.given = (0.0, 0.2)                                         # closed form: five deviations
    before = stats.sides(s, "week", 4, 2000, 1)[1]
    s.drawn = np.full(999, 0.0)                                  # a thin tail
    assert stats.sides(s, "week", 4, 2000, 1, drawn_alone=True)[1] == pytest.approx(1 / 1000)
    s.given = (0.0, 0.9)                                         # the formula sees next to nothing
    assert stats.sides(s, "week", 4, 2000, 1)[1] > 0.1           # and the larger p counts, but for
    assert stats.sides(s, "week", 4, 2000, 1, drawn_alone=True)[1] == pytest.approx(1 / 1000)
    s.given = (0.0, 0.2)
    s.drawn = np.r_[np.zeros(950), np.full(50, 2.0)]             # heavy tail: one deal in twenty
    after = stats.sides(s, "week", 4, 2000, 1)[1]
    assert before < 0.001 and after == pytest.approx(51 / 1001)


def test_whole_coin_days_in_closed_form():
    rng = np.random.default_rng(1)
    a, e = rng.random((20, 12)), rng.normal(0, 1, (20, 12)) + rng.normal(0, 2, 12)
    cls = np.repeat([0, 1], 6)
    mu, var = stats.deal_days(a, e, cls)
    got = []
    for _ in range(6000):
        p = np.r_[rng.permutation(6), 6 + rng.permutation(6)]
        got.append((a * e[:, p]).sum())
    assert np.mean(got) == pytest.approx(mu, abs=5 * np.std(got) / 77)
    assert np.std(got) == pytest.approx(np.sqrt(var), rel=0.05)


def test_two_sided_needs_both_readings_on_one_side():
    assert stats.combine([{1: 0.01, -1: 0.99}, {1: 0.02, -1: 0.98}]) == (0.04, 1)
    assert stats.combine([{1: 0.01, -1: 0.99}, {1: 0.99, -1: 0.01}])[0] == 1.0
    assert stats.combine([{1: 0.01, -1: 0.99}], sided=1) == (0.01, 1)


def test_block_bootstrap_knows_the_error_of_a_mean():
    rng = np.random.default_rng(2)
    s = sample(rng.normal(0, 1, 400), size=400)
    assert s.bootstrap(4000, 4, 1).std() == pytest.approx(1 / 20, rel=0.15)


def test_few_events_count_as_p_one():
    s = sample(np.full(50, 1.0))
    s.given = (0.0, 0.01)
    assert stats.sides(s, "week", 4, 200, 1)[1] == 1.0
    big = sample(np.full(50, 1.0), np.full(50, 3))
    big.given = (0.0, 0.01)
    assert stats.sides(big, "week", 4, 200, 1)[1] < 0.01


def test_benjamini_hochberg_as_in_the_sister_map():
    sys.path.insert(0, str(ROOT / "scripts" / "nl" / "data"))
    from tests_x_rs_short_map.evaluate import benjamini_hochberg as theirs

    rng = np.random.default_rng(0)
    for k in range(20):
        p = rng.random(154) ** (1 + k / 4)
        np.testing.assert_array_equal(stats.benjamini_hochberg(p), theirs(p, 0.10))
    assert stats.benjamini_hochberg(np.array([0.001, np.nan])).tolist() == [True, False]


def test_the_drawn_deals_can_confirm_a_lone_cell():
    """Twice the smallest counted p has to lie below what the first place in a family of 154 needs;
    with the 2,000 deals of the first draft it could not."""
    need = CONFIG["stats"]["false_discovery"] / 154
    assert 2 / (CONFIG["stats"]["confirm_deals"] + 1) < need < 2 / 2001


def test_tails_and_best_month():
    x = np.r_[np.zeros(990), np.full(10, 1.0)]
    assert stats.tails(x, None)["from_best_events"] == pytest.approx(1.0)
    s = stats.Sample(4, np.zeros(4, int), month=np.array([0, 0, 1, 2]))
    s.add(np.arange(4), np.array([1.0, 1.0, 1.0, 5.0]))
    assert s.from_best_month() == pytest.approx(5 / 8)


# ----------------------------------------------------------------------------- volume at price
def test_a_profile_by_hand():
    low = np.exp(np.array([[0.0], [0.0], [0.2]]))
    high = np.exp(np.array([[0.4], [0.1], [0.3]]))
    quote = np.array([[4.0], [1.0], [1.0]])
    p, edge = levels.day_profiles(high, low, quote, np.array([0.1]), 2, 1)
    i = int(round((0.0 - edge[0]) / 0.1))
    assert p[0, 0, i: i + 4] == pytest.approx([2, 1, 1, 1], abs=1e-4)     # bars 1 and 2
    assert p[1, 0, i: i + 4] == pytest.approx([1, 0, 1, 0], abs=1e-4)     # bars 2 and 3
    assert p[0].sum() == pytest.approx(5)
    # the grid is laid out before the day begins: a jump later in the day moves no bucket
    q, later = levels.day_profiles(high * np.array([[1], [1], [30.0]]), low, quote,
                                   np.array([0.1]), 2, 1)
    np.testing.assert_array_equal(p[0], q[0])
    assert later == edge and not levels.nodes(q)[1, 0, -1]


def test_nodes_are_peaks_well_above_the_middle():
    x = np.array([1, 1, 1, 9, 1, 1, 1, 1, 2, 1, 1.0])[None, None, :]
    assert np.flatnonzero(levels.nodes(x)[0, 0]).tolist() == [2]          # first of a flat top


# ------------------------------------------------------------------------------ made-up markets
def test_made_up_markets_repeat_and_join():
    a = fake.Maker(7, 5, coins=20, start="2021-01-01", end="2021-04-30")
    b = fake.Maker(7, 5, coins=20, start="2021-01-01", end="2021-04-30")
    edge = 288 * 31
    x, y = a.load(edge - 50, edge + 50), b.load(edge, edge + 50)
    np.testing.assert_array_equal(x["close"][50:], y["close"])
    level = np.log(wd.forward_fill(x["close"]))
    jump = np.abs(np.diff(level, axis=0))
    assert np.nanmax(jump[45:55]) < 0.2                                   # months fit together


def test_one_factor_moves_almost_everything(world):
    r = world.spot.past(24)[24 * 40:: 24]
    r = r[:, np.isfinite(r).all(axis=0)]
    c = np.corrcoef(r.T)
    assert np.median(c[np.triu_indices(len(c), 1)]) > 0.2
    assert pd.Series(world.spot.past(1)[:, 0]).kurt() > 2                 # heavy tails


def test_the_wandering_trap_ties_twins_whose_spread_never_comes_back():
    r = {}
    for on in (True, False):
        traps = [t for t in fake.TRAPS if on or t != "wandering"]
        k = fake.Maker(3, coins=60, start="2020-01-01", end="2021-12-31", traps=traps)
        x = np.concatenate([k.returns(m)[0] for m in range(len(k.cuts) - 1)])
        x = x - k.market[:, None] * k.beta
        a, b = x[:, 0::2], x[:, 1::2]
        r[on] = np.mean([np.corrcoef(a[:, i], b[:, i])[0, 1] for i in range(30)])
        gap = np.cumsum((a - b).reshape(-1, 24, 30).sum(axis=1), axis=0)
        # a walk: the gap of a day says nothing about its next change
        c = np.mean([np.corrcoef(gap[:-1, i], np.diff(gap[:, i]))[0, 1] for i in range(30)])
        assert abs(c) < 0.12
    assert r[True] > 0.6 > 0.4 > r[False]


def test_an_unknown_trap_or_effect_is_refused():
    with pytest.raises(ValueError):
        fake.Maker(1, coins=10, traps=("nothing",))
    with pytest.raises(ValueError):
        fake.world(1, 5, coins=20, start="2021-01-01", end="2021-02-28", effects={"rebound": 1})
