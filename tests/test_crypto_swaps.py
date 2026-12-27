"""Token swaps are split as the table builder splits a long hole. Made-up tables, no market data."""

import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("crypto_swaps", ROOT / "scripts/data/crypto_swaps.py")
sw = importlib.util.module_from_spec(spec)
sys.modules["crypto_swaps"] = sw
spec.loader.exec_module(sw)

HOURS, LAST, BACK = 24 * 20, 24 * 8 + 3, 24 * 12 + 4        # rows: last trade before, first after
CASE = {"market": "spot", "coin": "BBB/B/0", "last": str(sw.START["spot"] + pd.Timedelta(
    hours=LAST + 1)), "back": str(sw.START["spot"] + pd.Timedelta(hours=BACK + 1)),
    "factor": 100.0, "source": "made up"}


def tables(folder: Path, jump: float = 100.0) -> dict:
    """Three spot coins and one perpetual; BBB comes back after four days, 100 times dearer."""
    rng, coins = np.random.default_rng(0), []
    for m, names in (("spot", ["AAA/A/0", "BBB/B/0", "CCC/C/0"]), ("um", ["AAA/A/0"])):
        for minutes, per in ((60, 1), (5, 12)):
            n, where = HOURS * per, folder / f"{m}_{minutes}"
            where.mkdir(parents=True)
            close = np.exp(np.cumsum(rng.normal(0, 0.002, (len(names), n)), axis=1))
            start = np.c_[close[:, :1], close[:, :-1]]
            t = {"open": start, "close": close, "trades": np.ones((len(names), n)),
                 "quote": np.full((len(names), n), 5.0)}
            if m == "spot":
                a, b = (LAST + 1) * per, BACK * per
                t["close"][1, b:] *= jump
                t["open"][1, b:] *= jump
                t["open"][1, b] = t["close"][1, a - 1] * jump
                for k in ("open", "close"):
                    t[k][1, a:b] = np.nan
                for k in ("trades", "quote"):
                    t[k][1, a:b] = 0
            if minutes == 5:
                t["gap"] = np.where(t["trades"] > 0, 0.001, np.nan)
                t["hs_day"] = t["gap"].reshape(len(names), -1, 288)[:, :, 0].copy()
                t["hs_day"][~np.isfinite(t["hs_day"])] = np.nan
                np.save(where / "still.npy", np.zeros(n, np.float32))
                made = {
                    x.split("/")[0]: [1, [[x, "2017-08-01 00:00:00", "2017-08-21 00:00:00"]]]
                    for x in names}
                (where / "done.json").write_text(json.dumps(
                    {"names": names, "done": names[::-1], "from": made}))
            for k, x in t.items():
                np.save(where / f"{k}.npy", x.astype(np.float32))
        gap, day = (np.load(folder / f"{m}_5" / f"{k}.npy") for k in ("gap", "hs_day"))
        np.save(folder / f"{m}_60" / "hs.npy", np.stack(
            [sw.hourly_spread(g, d, HOURS) for g, d in zip(gap, day, strict=True)]))
        coins += [{"market": m, "coin": x, "asset": x.split("/")[1], "symbol": x.split("/")[0],
                   "first": "2017-08-01 01:00:00"} for x in names]
    pd.DataFrame(coins).to_csv(folder / "coins.csv", index=False)
    return {"before": sw.version(folder), "cases": [CASE]}


def quiet(*_):
    return None


def test_a_swap_ends_the_coin_and_starts_a_new_one(tmp_path):
    folder = tmp_path / "dev"
    cfg = tables(folder)
    old = {p.relative_to(folder): p.read_bytes() for p in folder.rglob("*") if p.is_file()}
    assert set(sw.scan(folder)["coin"]) == {"BBB/B/0"}
    got = sw.apply(folder, cfg, "2026-01-01", quiet)

    coins = sw.coin_table(folder)
    spot = coins[coins["market"] == "spot"]
    assert spot["coin"].tolist() == ["AAA/A/0", "BBB/B/0", "BBB/B/1", "CCC/C/0"]
    assert spot["asset"].tolist() == ["A", "B", "B", "C"]
    assert spot["first"].tolist()[2] == CASE["back"]
    assert sw.fine_names(folder, "spot") == spot["coin"].tolist()
    assert len(sw.scan(folder)) == 0                              # no price crosses the swap

    close, trades = (np.load(folder / "spot_60" / f"{k}.npy") for k in ("close", "trades"))
    before = np.load(tmp_path / "dev_before_swaps_2026-01-01" / "spot_60" / "close.npy")
    assert np.isnan(close[1, BACK:]).all() and np.isnan(close[2, :BACK]).all()
    assert (trades[1, BACK:] == 0).all() and (trades[2, :BACK] == 0).all()
    np.testing.assert_array_equal(close[1, :BACK], before[1, :BACK])
    np.testing.assert_array_equal(close[2, BACK:], before[1, BACK:])
    np.testing.assert_array_equal(close[[0, 3]], before[[0, 2]])
    hs = np.load(folder / "spot_60" / "hs.npy")
    assert len(hs) == 4 and np.isfinite(hs[2, BACK:]).all()
    five = np.load(folder / "spot_5" / "close.npy")
    assert np.isnan(five[1, BACK * 12:]).all() and np.isfinite(five[2, BACK * 12:]).all()

    # the originals stand beside, bit for bit; what no case names is untouched
    keep = tmp_path / "dev_before_swaps_2026-01-01"
    for p, data in old.items():
        assert ((keep / p) if (keep / p).exists() else folder / p).read_bytes() == data
    assert not (keep / "um_60").exists() and not (keep / "spot_5" / "still.npy").exists()
    assert got["version_after"] == sw.version(folder) != got["version_before"]
    assert set(json.loads((folder / sw.MANIFEST).read_text())["files"]) == set(got["files"])


def test_the_new_coin_is_what_the_loader_sees_after_a_long_hole(tmp_path):
    """The same split that ``Bars`` makes of a coin whose series is over: it ends, and is ended."""
    sys.path.insert(0, str(ROOT / "scripts" / "nl"))
    from crypto_base.world import Bars

    folder = tmp_path / "dev"
    sw.apply(folder, tables(folder), "2026-01-01", quiet)
    t = {k: np.load(folder / "spot_60" / f"{k}.npy").T for k in ("open", "close", "quote",
                                                                  "trades", "hs")}
    b = Bars("spot", 60, pd.date_range("2017-08-01 01:00", periods=HOURS, freq="h"),
             list("abcd"), np.array([0, 1, 1, 2]), t["open"], t["close"], t["close"], t["close"],
             t["quote"], t["quote"], t["trades"], t["hs"])
    assert b.ended.tolist() == [False, True, False, False]
    assert (b.last[1], b.first[2]) == (LAST, BACK)
    assert np.nanmax(np.abs(b.past(24))) < 0.5


def test_it_refuses_a_second_time_and_other_tables(tmp_path):
    folder = tmp_path / "dev"
    cfg = tables(folder)
    with pytest.raises(sw.Refused, match="was drawn from"):
        sw.apply(folder, cfg | {"before": "crypto_archive@00000000"}, "2026-01-01", quiet)
    sw.apply(folder, cfg, "2026-01-01", quiet)
    state = sw.version(folder)
    with pytest.raises(sw.Refused, match="split already"):
        sw.apply(folder, cfg, "2026-01-02", quiet)
    assert sw.version(folder) == state and not (tmp_path / "dev_before_swaps_2026-01-02").exists()


def test_it_refuses_a_case_the_tables_do_not_show(tmp_path):
    folder = tmp_path / "dev"
    cfg = tables(folder, jump=1.5)
    state = sw.version(folder)
    with pytest.raises(sw.Refused, match="the price moved by"):
        sw.apply(folder, cfg, "2026-01-01", quiet)
    with pytest.raises(sw.Refused, match="no halt"):
        sw.apply(folder, cfg | {"cases": [CASE | {"coin": "AAA/A/0"}]}, "2026-01-01", quiet)
    with pytest.raises(sw.Refused, match="locked"):
        sw.apply(folder, cfg | {"cases": [CASE | {"back": "2025-01-02 00:00"}]}, "2026-01-01",
                 quiet)
    assert sw.version(folder) == state and not list(tmp_path.glob("dev_*"))


def test_the_list_holds_cases_of_the_development_years_only():
    cfg = sw.config()
    assert len({(c["market"], c["coin"]) for c in cfg["cases"]}) == len(cfg["cases"]) == 5
    for c in cfg["cases"]:
        hole = pd.Timestamp(c["back"]) - pd.Timestamp(c["last"])
        assert pd.Timedelta(days=3) < hole <= pd.Timedelta(days=5)
        assert pd.Timestamp(c["back"]) < sw.LOCKED and c["source"]
