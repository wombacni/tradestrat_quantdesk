"""Offline tests of the crypto parsers, the UTC day stamp and the New York close.

Store tests skip when the data is absent. Nothing here computes strategy performance.
"""

import hashlib
import io
import json
import sys
import zipfile
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import build_crypto as b  # noqa: E402
import loaders_crypto as lc  # noqa: E402
from common import dataset_dir  # noqa: E402

D12 = 1583971200  # 2020-03-12 00:00:00 UTC


def _ts(s: str) -> pd.Timestamp:
    return pd.Timestamp(s, tz="UTC")


def _page(rows: list[tuple]) -> str:
    keys = ["timestamp", "open", "high", "low", "close", "volume"]
    return json.dumps({"data": {"pair": "BTC/USD", "ohlc": [
        {k: str(v) for k, v in zip(keys, r, strict=True)} for r in rows]}})


def _zip(name: str, text: str) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr(name, text)
    return buf.getvalue()


# ------------------------------------------------------------------------------------- the stamp
def test_opening_stamp_becomes_the_covered_day():
    d = b.parse_bitstamp(_page([(D12 - 86400, 7956, 7988, 7590, 7934, 10),
                                (D12, 7934, 7969, 4776, 4841, 20)]))
    out = b.to_daily(b.complete(d, b.DAY))
    assert out["date"].tolist() == [pd.Timestamp("2020-03-11"), pd.Timestamp("2020-03-12")]
    assert out["bar_end"].tolist() == [_ts("2020-03-12"), _ts("2020-03-13")]
    assert (out["available"] == out["bar_end"]).all()
    assert out.loc[out["date"] == "2020-03-12", "close"].item() == 4841  # not one day later


def test_daily_bar_off_midnight_is_rejected():
    d = b.parse_bitstamp(_page([(D12 + 3600, 1, 1, 1, 1, 1)]))
    with pytest.raises(ValueError, match="00:00 UTC"):
        b.to_daily(d)


def test_complete_drops_the_running_bar_and_refuses_conflicts():
    d = b.parse_bitstamp(_page([(D12, 1, 1, 1, 1, 1), (D12, 1, 1, 1, 1, 1),
                                (D12 + 86400, 2, 2, 2, 2, 1)]))
    assert len(b.complete(d, b.DAY, end=_ts("2020-03-13 12:00"))) == 1
    two = b.parse_bitstamp(_page([(D12, 1, 1, 1, 1, 1), (D12, 1, 1, 1, 2, 1)]))
    with pytest.raises(ValueError, match="conflicting"):
        b.complete(two, b.DAY)


def test_day_totals_use_traded_hours_only():
    h = b.parse_bitstamp(_page([(D12, 10, 12, 9, 11, 2), (D12 + 3600, 11, 11, 11, 11, 0),
                                (D12 + 23 * 3600, 11, 15, 11, 14, 1),
                                (D12 + 24 * 3600, 14, 14, 14, 14, 5)]))
    t = b.day_totals(h).loc[pd.Timestamp("2020-03-12")]
    assert t["hours_traded"] == 2 and t["h_close"] == 14 and t["h_high"] == 15
    assert t["dollar_volume"] == pytest.approx(2 * 10.5 + 1 * 12.75)


# ------------------------------------------------------------------------------------ parsers
def test_kraken_csv_and_api():
    d = b.parse_kraken_csv(f"{D12},1,2,0.5,1.5,3,4\n".encode())
    assert d["bar_start"].item() == _ts("2020-03-12") and d["trades"].item() == 4
    res = {"error": [], "result": {"XXBTZUSD": [
        [D12, "1", "2", "0.5", "1.5", "1.2", "3", 4],
        [D12 + 86400, "1.5", "1.5", "1.5", "1.5", "0", "0", 0],
        [D12 + 2 * 86400, "1.5", "3", "1", "2", "2", "1", 2]], "last": D12}}
    api = b.parse_kraken_api(json.dumps(res), b.DAY, retrieved=D12 + 2.5 * 86400)
    assert api["bar_start"].tolist() == [_ts("2020-03-12")]  # no-trade and running bar dropped


@pytest.mark.parametrize("stamp,scale", [(1583971200000, "ms"), (1735689600000000, "us")])
def test_binance_klines_milli_and_micro_seconds(stamp, scale):
    row = f"{stamp},1,2,0.5,1.5,3,{stamp + 1},4.5,7,1,1,0\n"
    d = b.parse_binance_klines(_zip("X-1d.csv", row))
    assert d["bar_start"].item() == _ts("2020-03-12" if scale == "ms" else "2025-01-01")
    assert d["quote_volume"].item() == 4.5


def test_binance_header_line_and_funding():
    head = ",".join(b._BN_COLS) + "\n"
    d = b.parse_binance_klines(_zip("x.csv", head + f"{D12 * 1000},1,2,0.5,1.5,3,1,4,7,1,1,0\n"))
    assert len(d) == 1
    f = b.parse_funding(_zip("f.csv", "calc_time,funding_interval_hours,last_funding_rate\n"
                                      f"{D12 * 1000 + 7},8,-0.00012\n"))
    assert f["rate"].item() == pytest.approx(-0.00012) and f["interval_hours"].item() == 8


def test_listing_keeps_entries_with_extra_checksum_elements():
    """Regression: newer S3 entries put ChecksumAlgorithm between ETag and Size."""
    old = ("<Contents><Key>a/x-2025-01.zip</Key><LastModified>d</LastModified>"
           "<ETag>&quot;aa&quot;</ETag><Size>5</Size></Contents>")
    new = ("<Contents><Key>a/x-2026-11.zip</Key><LastModified>d</LastModified>"
           "<ETag>&quot;bb&quot;</ETag><ChecksumAlgorithm>CRC64NVME</ChecksumAlgorithm>"
           "<ChecksumType>FULL_OBJECT</ChecksumType><Size>6</Size></Contents>")
    skip = ("<Contents><Key>a/x-2026-11.zip.CHECKSUM</Key><LastModified>d</LastModified>"
            "<ETag>&quot;cc&quot;</ETag><Size>88</Size></Contents>")
    got = b.parse_listing("<r>" + old + new + skip + "</r>")
    assert [(g["key"], g["etag"], g["size"]) for g in got] == [
        ("a/x-2025-01.zip", "aa", 5), ("a/x-2026-11.zip", "bb", 6)]


def test_pair_names():
    listed = {"XBTUSD": "XBT/USD", "XBTPYUSD": "XBT/PYUSD", "ARBUSD": "ARB/USD",
              "METUSD": "MET/USD", "AUSD": "A/USD"}
    assert b.kraken_usd_base("XBTUSD", listed) == "XBT"
    assert b.kraken_usd_base("XBTPYUSD", listed) is None
    assert b.kraken_usd_base("ARBUSD", listed) == "ARB"  # not AR quoted in BUSD
    assert b.kraken_usd_base("METUSD", listed) == "MET" and b.kraken_usd_base("AUSD", listed) == "A"
    assert b.kraken_usd_base("ETHTUSD", listed) is None  # no longer listed: by the name
    assert b.kraken_usd_base("PYUSDUSD", listed) == "PYUSD"
    assert b.kraken_usd_base("XBTEUR", listed) is None
    assert b.asset_kind("EUR") == "fiat" and b.asset_kind("USDT") == "stablecoin"
    assert b.binance_kind("BTCUP") == "leveraged_token" and b.binance_kind("JUP") == "coin"


def test_volume_rule_keeps_delisted_leaders_and_perp_names():
    v = pd.DataFrame([("AUSDT", "2020-01", 10.0), ("BUSDT", "2020-01", 5.0),
                      ("CUSDT", "2020-01", 1.0), ("AUSDT", "2020-02", 1.0),
                      ("BUSDT", "2020-02", 2.0), ("CUSDT", "2020-02", 3.0),
                      ("DUSDT", "2020-02", 0.5)], columns=["symbol", "month", "quote_volume"])
    assert b.top_by_volume(v, n=1) == ["AUSDT", "CUSDT"]
    assert b.perps_of("SHIBUSDT", {"1000SHIBUSDT", "BTCUSDT"}) == ["1000SHIBUSDT"]


def test_concat_reads_across_parts(tmp_path):
    raw = _zip("a.csv", "x" * 5000)
    cut = [raw[:7], raw[7:40], raw[40:]]
    paths = []
    for i, part in enumerate(cut):
        p = tmp_path / f"part{i}"
        p.write_bytes(part)
        paths.append(p)
    with zipfile.ZipFile(b.Concat(paths)) as z:
        assert z.read("a.csv") == b"x" * 5000


# ------------------------------------------------------------------------------- New York close
def _hourly(start: str, n: int) -> pd.DataFrame:
    end = pd.date_range(_ts(start), periods=n, freq="h")
    return pd.DataFrame({"close": np.arange(n, dtype=float), "volume": 1.0}, index=end)


def test_ny_close_follows_daylight_saving():
    h = _hourly("2024-03-08 00:00", 24 * 5)
    out = lc.price_at_ny_close(h, "2024-03-09", "2024-03-10")
    assert out["time"].tolist() == [_ts("2024-03-09 21:00"), _ts("2024-03-10 20:00")]
    assert out["price"].tolist() == [h.loc[t, "close"] for t in out["time"]]
    h = _hourly("2024-11-01 00:00", 24 * 5)
    out = lc.price_at_ny_close(h, "2024-11-02", "2024-11-03")
    assert out["time"].tolist() == [_ts("2024-11-02 20:00"), _ts("2024-11-03 21:00")]


def test_ny_close_never_looks_forward_and_drops_stale_prices():
    h = _hourly("2024-01-01 00:00", 24 * 3)
    h.loc[_ts("2024-01-02 14:00"):_ts("2024-01-02 23:00"), "volume"] = 0.0
    out = lc.price_at_ny_close(h, "2024-01-01", "2024-01-09", max_age_hours=6)
    assert out["price"].iloc[0] == h.loc[_ts("2024-01-01 21:00"), "close"]
    assert np.isnan(out["price"].iloc[1]) and out["age_hours"].iloc[1] == 8
    assert out.index[-1] == pd.Timestamp("2024-01-03")  # later dates not observed


# ------------------------------------------------------------- raw page -> build -> loader
def test_pipeline_row_d_uses_the_close_at_the_end_of_day_d(tmp_path, monkeypatch):
    monkeypatch.setenv("QUANTDESK_EXT", str(tmp_path))
    hours = [(D12 - 86400 + 3600 * i, i, i + 1, i, i + 1, 1) for i in range(72)]
    days = []
    for k in range(3):
        day = hours[24 * k: 24 * (k + 1)]
        days.append((day[0][0], day[0][1], day[-1][2], day[0][3], day[-1][4], 24))
    for step, rows in ((b.DAY, days), (b.HOUR, hours)):
        folder = tmp_path / "crypto" / "raw" / "bitstamp" / "btcusd" / str(step)
        folder.mkdir(parents=True)
        (folder / "0.json").write_text(_page(rows))
    b.build_bitstamp()
    d = lc.load_crypto_daily("btc")
    h = lc.load_crypto_hourly("btc")
    assert d.index[0] == pd.Timestamp("2020-03-11")
    for date, row in d.iterrows():
        end = date.tz_localize("UTC") + pd.Timedelta(days=1)
        assert row["available"] == end
        assert row["close"] == h.loc[end, "close"]  # fails on any shift by a day
        assert row["hours_traded"] == 24


def test_alpaca_fees():
    f = lc.alpaca_crypto_fees()
    assert f.loc[1, "taker"] == 0.0025 and f.loc[1, "maker"] == 0.0015
    assert f["min_30d_volume_usd"].is_monotonic_increasing
    assert "BTC" in f.attrs["usd_pairs"] and "XMR" not in f.attrs["usd_pairs"]


# ---------------------------------------------------------------------------------- the store
def _have(name: str) -> bool:
    return (dataset_dir("crypto") / "clean" / f"{name}.parquet").exists()


@pytest.mark.parametrize("source", ["bitstamp", "kraken", "binance"])
def test_store_black_thursday_is_on_2020_03_12(source):
    """The crash of 12 March 2020 (UTC) pins the date: a shift by one day fails here."""
    if not _have(f"{source}_daily"):
        pytest.skip("crypto store absent")
    d = lc.load_crypto_daily("BTC", source)
    ret = d["close"].pct_change(fill_method=None)
    window = ret.loc["2020-03-09":"2020-03-15"]
    assert window.idxmin() == pd.Timestamp("2020-03-12") and window.min() < -0.30
    assert d.loc["2020-03-12", "available"] == _ts("2020-03-13")


@pytest.mark.parametrize("source", ["bitstamp", "kraken"])
@pytest.mark.parametrize("coin", ["BTC", "ETH"])
def test_store_daily_close_equals_last_hour(source, coin):
    if not _have(f"{source}_daily"):
        pytest.skip("crypto store absent")
    d = lc.load_crypto_daily(coin, source).loc["2019-01-01":"2026-09-30"]
    h = lc.load_crypto_hourly(coin, source)["close"]
    last = h.groupby(h.index - pd.Timedelta(seconds=1), sort=True).last()
    last = last.groupby(last.index.floor("D").tz_localize(None)).last()
    both = pd.concat([d["close"], last], axis=1, join="inner").dropna()
    assert len(both) > 1000
    assert (np.abs(both.iloc[:, 0] / both.iloc[:, 1] - 1) > 0.001).mean() < 0.001


# ------------------------------------------------------------------------- Binance, end to end
def test_tokenized_shares_are_not_coins():
    assert b.binance_kind("NVDAB", "2026-06") == "tokenized"
    assert b.binance_kind("ARB", "2023-03") == "coin" and b.is_coin("BNB", "2017-11")
    assert not b.is_coin("NVDAB", "2026-07") and not b.is_coin("BTCUP", "2020-05")
    assert b.binance_kind("BKRW") == "stablecoin" and not b.is_coin("PAX")


def test_binance_loaders_say_clearly_that_there_is_no_table(tmp_path, monkeypatch):
    monkeypatch.setenv("QUANTDESK_EXT", str(tmp_path))
    for call in (lambda: lc.load_crypto_daily("BTC", "binance"),
                 lambda: lc.load_crypto_hourly("BTC", "binance"),
                 lambda: lc.load_funding("BTCUSDT")):
        with pytest.raises(FileNotFoundError, match="cancelled"):
            call()


def _kline_rows(start: int, step: int, n: int) -> str:
    return "".join(f"{(start + step * i) * 1000},10,11,9,10,5,0,50,3,0,0,0\n" for i in range(n))


def _bn_file(root: Path, rel: str, text: str) -> dict:
    out = root / rel.removeprefix("data/")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(_zip(out.name.replace(".zip", ".csv"), text))
    return {"key": rel, "size": out.stat().st_size, "etag": "x"}


def test_finish_writes_the_binance_check_file_even_when_a_step_fails(tmp_path, monkeypatch):
    monkeypatch.setenv("QUANTDESK_EXT", str(tmp_path))
    raw = tmp_path / "crypto" / "raw" / "binance"
    man = raw / "manifest"
    man.mkdir(parents=True)
    (man / "symbols.json").write_text(json.dumps({"spot": ["BTCUSDT"], "funding": ["BTCUSDT"]}))
    for itv, step, n in (("1d", b.DAY, 3), ("1h", b.HOUR, 72)):
        key = f"data/spot/monthly/klines/BTCUSDT/{itv}/BTCUSDT-{itv}-2020-03.zip"
        obj = _bn_file(raw, key, _kline_rows(D12 - 86400, step, n))
        (man / f"spot_{itv}_BTCUSDT.json").write_text(json.dumps([obj]))
    key = "data/futures/um/monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2020-03.zip"
    obj = _bn_file(raw, key, "calc_time,funding_interval_hours,last_funding_rate\n"
                             f"{D12 * 1000},8,0.0001\n")
    (man / "funding_BTCUSDT.json").write_text(json.dumps([obj]))
    b.finish()  # build_listing fails: there are no Kraken tables here
    out = json.loads((tmp_path / "crypto" / "clean" / "checks_binance.json").read_text())
    assert "build_listing" in out["errors"] and "selected_pairs" in out["errors"]
    assert out["funding"]["rows"] == 1 and out["all_pairs_daily"]["rows"] == 3
    assert out["series"][0]["daily_vs_hourly"]["days_compared"] == 3
    assert out["download"]["spot_1h"] == {"symbols_listed": 1, "files_listed": 1,
                                          "files_missing": 0}
    assert lc.load_crypto_daily("BTC", "binance").index[0] == pd.Timestamp("2020-03-11")


def test_published_sha256_is_compared_for_files_already_on_disk(tmp_path, monkeypatch):
    monkeypatch.setenv("QUANTDESK_EXT", str(tmp_path))
    bn = b.Binance()
    good = _bn_file(bn.root, "data/spot/monthly/klines/AUSDT/1d/AUSDT-1d-2026-01.zip", "a\n")
    bad = _bn_file(bn.root, "data/spot/monthly/klines/BUSDT/1d/BUSDT-1d-2026-01.zip", "b\n")
    want = hashlib.sha256((bn.root / good["key"].removeprefix("data/")).read_bytes()).hexdigest()
    bn.http = SimpleNamespace(get=lambda url: SimpleNamespace(text=f"{want}  file.zip"))
    bn.file(good, published=True)
    bn.file(bad, published=True)
    assert bn.checked == 1 and f"{b.BN_FILES}/{good['key']}" in b.Binance().verified()
    assert not (bn.root / bad["key"].removeprefix("data/")).exists()  # set aside as .bad
    assert "mismatch" in (tmp_path / "crypto" / "binance_failures.jsonl").read_text()
