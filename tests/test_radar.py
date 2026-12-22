"""quantdesk/radar.py without network: members, sessions, selection, tags, sentences, data checks,
build/publish behaviour and the data contract of site/data/radar/."""

import copy
import json
import re
from datetime import date, datetime

import numpy as np
import pandas as pd
import pytest

from quantdesk import radar

CFG = radar.load_config()
KEYS = ["1d", "1w", "1m", "3m", "1y"]
NOW = "2026-12-21T21:45:00Z"          # 45 minutes after the New York close on a normal Monday
ASOF = "2026-12-21"
BANNED = re.compile(r"\b(buy|buys|buying|sell|sells|selling|signals?|bullish|bearish|"
                    r"opportunit\w*|recommend\w*)\b", re.I)


# ------------------------------------------------------------------------------ fixtures
HEADER = ('Ticker,Name,Type,Sector,Asset Class,Market Value,Price,Location,Exchange,Currency,'
          'Market Weight')


def holdings_csv(rows):
    """rows: (ticker, name, sector, weight[, type, exchange, asset class])."""
    lines = ["iShares Core S&P 500 ETF", 'Fund Holdings as of,"Dec 18, 2026"', "", HEADER]
    for r in rows:
        t, name, sector, w, kind, exch, asset = (*r, *("EQUITY", "NYSE", "Equity")[len(r) - 4:])
        lines.append(f'"{t}","{name}","{kind}","{sector}","{asset}","1,000.00","10.00",'
                     f'"United States","{exch}","USD","{w}"')
    return "﻿" + "\n".join(lines) + "\n\xa0\n\"a disclaimer\"\n"


def small_cfg():
    cfg = copy.deepcopy(CFG)
    cfg["members"]["min_lines"] = 20
    return cfg


def fake_get(members, fail=()):
    sector = {etf: v["from"] for etf, v in CFG["sectors"].items()}

    def get(url, timeout=0):
        if any(f in url for f in fail):
            raise OSError("no network")
        if "ishares" in url:
            return holdings_csv([(m["t"], m["n"].upper(), sector[m["sector"]], f"{m['w']}")
                                 for m in members])
        head = "Symbol|Security Name|Test Issue|ETF" if "nasdaqlisted" in url else \
            "ACT Symbol|Security Name|Test Issue|ETF"
        rows = [f"{m['t']}|{m['n']}, Inc. - Common Stock|N|N" for m in members]
        return "\n".join([head, *rows]) if "nasdaqlisted" in url else head
    return get


def fake_fetch(frames, splits=None, calls=None):
    def fetch(tickers, start, cfg):
        if calls is not None:
            calls.append((list(tickers), start))
        return {t: frames[t].copy() for t in tickers if t in frames}, splits or {}
    return fetch


@pytest.fixture(scope="module")
def market():
    cfg = copy.deepcopy(CFG)
    cfg["synthetic"]["asof"] = ASOF
    members, frames, _, _ = radar.synthetic_inputs(cfg)
    return members, frames


@pytest.fixture(scope="module")
def built(market, tmp_path_factory):
    members, frames = market
    cache = tmp_path_factory.mktemp("cache")
    res = radar.build(cache, small_cfg(), now=NOW, get=fake_get(members), fetch=fake_fetch(frames))
    assert res["ok"] and res["built"], res["message"]
    return cache, res


def read(folder, name="index"):
    return json.loads((folder / f"{name}.json").read_text())


# ------------------------------------------------------------------------------ members
def test_parse_holdings_odd_rows():
    text = holdings_csv([
        ("AAPL", "APPLE", "Information Technology", "7.79"),
        ("BRK B", "BERKSHIRE HATHAWAY INC CLASS B", "Financials", "1.69"),
        ("BF B", "BROWN FORMAN CLASS B", "Consumer Staples", "0.01"),
        ("SYY", "SYSCO HOLDINGS", "Consumer Staples", "-"),
        ("SYY", "SYSCO CORP", "Consumer Staples", "0.06"),
        ("HOLX", "HOLOGIC INC", "Health Care", "-", "EQUITY", "NO MARKET (E.G. UNLISTED)"),
        ("SKYD/WS US", "SKYDANCE EQUITY WARRANTS", "Communication", "-", "WARRANT"),
        ("WARR", "SOME WARRANTS", "Energy", "0.1", "WARRANT"),
        ("XTSLA", "BLK CSH FND", "Cash and/or Derivatives", "0.2", "EQUITY", "NYSE",
         "Money Market"),
        ("P5N994", "PLACEHOLDER", "Energy", "0.0"),
        ("ODD", "ODD CO", "Other", "0.1"),
    ])
    rows, asof = radar.parse_holdings(text, CFG)
    by = {r["t"]: r for r in rows}
    assert asof == "2026-12-18"
    assert sorted(by) == ["AAPL", "BF-B", "BRK-B", "ODD", "SYY"]
    assert by["AAPL"]["sector"] == "XLK" and by["AAPL"]["w"] == 7.79
    assert by["SYY"]["w"] == 0.06 and by["SYY"]["sector"] == "XLP"
    assert by["ODD"]["sector"] is None
    with pytest.raises(radar.RadarError):
        radar.parse_holdings("<!DOCTYPE html><html></html>", CFG)


@pytest.mark.parametrize("raw,name", [
    ("Apple Inc. - Common Stock", "Apple"),
    ("JP Morgan Chase & Co. Common Stock", "JP Morgan Chase"),
    ("Coca-Cola Company (The) Common Stock", "Coca-Cola"),
    ("Eli Lilly and Company Common Stock", "Eli Lilly"),
    ("Alphabet Inc. - Class C Capital Stock", "Alphabet"),
    ("Accenture plc Class A Ordinary Shares (Ireland)", "Accenture"),
    ("Iron Mountain IncorporatedCommon Stock REIT", "Iron Mountain"),
    ("Kimco Realty Corporation (HC) Common Stock", "Kimco Realty"),
    ("Amazon.com, Inc. - Common Stock", "Amazon"),
    ("Berkshire Hathaway Inc. New Common Stock", "Berkshire Hathaway"),
    ("Goldman Sachs Group, Inc. (The) Common Stock", "Goldman Sachs"),
    ("The Cigna Group Common Stock", "Cigna"),
    ("Johnson & Johnson Common Stock", "Johnson & Johnson"),
    ("AT&T Inc.", "AT&T"),
    ("Deere & Company Common Stock", "Deere"),
])
def test_clean_name(raw, name):
    assert radar.clean_name(raw) == name


def test_names_and_configured_overrides(tmp_path):
    rows = [(t, f"{t} HOLDINGS", "Energy", "1") for t in ("JPM", "KO", "ZZA", "ZZB")]

    def get(url, timeout=0):
        if "ishares" in url:
            return holdings_csv(rows)
        if "nasdaqlisted" in url:
            return ("Symbol|Security Name|Test Issue|ETF\n"
                    "ZZA|Zulu Alpha Corporation - Common Stock|N|N")
        raise OSError("down")
    cfg = small_cfg()
    cfg["members"]["min_lines"] = 1
    out = radar.load_members(cfg, tmp_path, get)
    names = {m["t"]: m["n"] for m in out["members"]}
    assert names == {"JPM": "JPMorgan", "KO": "Coca-Cola",      # config/names.yaml wins
                     "ZZA": "Zulu Alpha", "ZZB": "ZZB"}
    assert radar.title_name("ACME WIDGET HOLDINGS INC CLASS A") == "Acme Widget"


def test_member_list_is_cached_and_used_when_the_download_fails(market, tmp_path):
    members, _ = market
    cfg = small_cfg()
    first = radar.load_members(cfg, tmp_path, fake_get(members))
    again = radar.load_members(cfg, tmp_path, fake_get(members, fail=("ishares", "nasdaq")))
    assert again["holdings_asof"] == "2026-12-18"
    assert again["members"] == first["members"]
    cfg["members"]["min_lines"] = 1000                  # a truncated file counts as a failure
    assert radar.load_members(cfg, tmp_path, fake_get(members))["members"] == first["members"]
    with pytest.raises(radar.RadarError):
        radar.load_members(cfg, tmp_path / "empty", fake_get(members))
    assert "close" not in (tmp_path / "members.json").read_text()     # no prices


def test_share_classes_merge_to_the_more_traded_one():
    idx = pd.bdate_range("2026-01-01", periods=80)

    def f(volume):
        return pd.DataFrame({"close": 10.0, "volume": float(volume)}, index=idx)
    members = [{"t": "GOOGL", "n": "Alphabet", "sector": "XLC", "w": 2.6},
               {"t": "GOOG", "n": "Alphabet", "sector": "XLC", "w": 2.1},
               {"t": "AAA", "n": "Twin", "sector": "XLE", "w": 0.2},
               {"t": "AAB", "n": "Twin", "sector": "XLE", "w": 0.1},
               {"t": "BBB", "n": "Single", "sector": "XLE", "w": 0.3}]
    out = radar.merge_classes(members, {"GOOGL": f(100), "GOOG": f(50), "AAA": f(1),
                                        "AAB": f(9), "BBB": f(1)}, CFG)
    got = {m["t"]: m["w"] for m in out}
    assert got == {"GOOGL": pytest.approx(4.7), "AAB": pytest.approx(0.3), "BBB": 0.3}


# ------------------------------------------------------------------------------ sessions
@pytest.mark.parametrize("now,session", [
    ("2026-12-21T21:45:00Z", "2026-12-21"),     # Monday, 45 minutes after the close
    ("2026-12-21T21:10:00Z", "2026-12-18"),     # 10 minutes after the close: not yet
    ("2026-12-21T21:20:00Z", "2026-12-21"),     # exactly the 20-minute margin
    ("2026-12-21T17:00:00Z", "2026-12-18"),     # during trading hours
    ("2026-12-21T08:00:00Z", "2026-12-18"),     # Monday before the open
    ("2026-12-20T12:00:00Z", "2026-12-18"),     # Sunday
    ("2026-12-24T18:25:00Z", "2026-12-24"),     # half day: closed 13:00 New York
    ("2026-12-24T18:10:00Z", "2026-12-23"),
    ("2026-12-25T23:00:00Z", "2026-12-24"),     # holiday
    ("2026-11-27T19:00:00Z", "2026-11-27"),     # the Friday after Thanksgiving, half day
    ("2026-11-26T23:00:00Z", "2026-11-25"),     # Thanksgiving
])
def test_completed_session(now, session):
    assert radar.completed_session(now, 20) == date.fromisoformat(session)
    assert radar.completed_session(datetime.fromisoformat(now.replace("Z", "+00:00")), 20) \
        == date.fromisoformat(session)


def test_partial_bar_of_the_running_session_is_dropped(market, tmp_path):
    members, frames = market
    res = radar.build(tmp_path, small_cfg(), now="2026-12-21T17:00:00Z",       # market open
                      get=fake_get(members), fetch=fake_fetch(frames))
    assert res["ok"], res["message"]
    assert read(tmp_path / "current")["asof"] == "2026-12-18"


# ------------------------------------------------------------------------------ selection
def snapshot():
    rows = {  # t: (w, base, score, z1m, gap1m)
        "A": (5.0, 3.0, 3.3, 2.0, 0.10), "B": (4.0, 2.5, 2.7, 0.5, 0.20),
        "C": (3.0, 1.9, 2.1, 1.5, 0.05), "D": (2.0, 4.0, 4.1, -2.0, -0.09),
        "E": (1.0, 0.2, 0.2, 1.2, -0.01), "F": (0.5, 0.1, 0.1, -1.0, -0.03),
    }
    snap = pd.DataFrame(rows, index=["w", "base", "score", "z_1m", "gap_1m"]).T
    for k in KEYS:
        if k != "1m":
            snap["z_" + k], snap["gap_" + k] = np.nan, np.nan
    return snap


def test_lists_follow_the_rules():
    snap = snapshot()
    lists = radar.build_lists(snap, list(snap.index), 2, "z_", "gap_", CFG, KEYS)
    assert lists["unusual"] == ["D", "A"]           # by score; C is below the threshold
    assert lists["leaders"]["1m"] == ["A", "C"]     # by gap, at least 1x usual: B is not
    assert lists["laggards"]["1m"] == ["D", "F"]    # E lags but its z is positive
    assert lists["leaders"]["1w"] == [] and lists["largest"] == ["A", "B"]
    assert radar.memberships(lists)["A"] == ["unusual", "leaders:1m", "largest"]


def test_size_bonus_and_strongest_signal():
    w = pd.Series({"big": 9.0, "mid": 2.0, "small": 0.1})
    assert radar.size_bonus(w, 0.3).to_dict() == pytest.approx(
        {"big": 0.3, "mid": 0.15, "small": 0.0})
    one = pd.DataFrame([[1.0, -3.0, np.nan]], columns=["a", "b", "c"])
    m = {"z_1w": one, "z_1m": one * 0.5, "z_3m": one * np.nan,
         "rvz": pd.DataFrame([[-9.0, 0.5, np.nan]], columns=one.columns),
         "volz": pd.DataFrame([[2.0, 0.1, np.nan]], columns=one.columns)}
    base, who = radar.strongest_signal(m, CFG)
    names = radar.signal_names(CFG)
    assert base.iloc[0].tolist() == [2.0, 3.0, 0.0]         # low volume does not count
    assert [names[i] for i in who.iloc[0][:2]] == ["volatility", "1w"]


def test_state_gives_the_same_new_list_when_rebuilt():
    state, previous = radar.roll_state(None, "2026-12-17", ["A"])
    assert previous is None
    state, previous = radar.roll_state(state, "2026-12-18", ["A", "B"])
    assert previous == {"A"}
    again, previous = radar.roll_state(state, "2026-12-18", ["A", "C"])
    assert previous == {"A"} and again["previous"]["asof"] == "2026-12-17"
    _, previous = radar.roll_state(again, "2026-12-21", ["C"])
    assert previous == {"A", "C"}


# ------------------------------------------------------------------------------ tags, words
def row(**kw):
    base = {"base": 0.5, "signal": "1w", "ret": {k: 0.02 for k in KEYS},
            "sret": {k: 0.01 for k in KEYS}, "mret": {k: 0.005 for k in KEYS},
            "z": {k: 0.3 for k in KEYS}, "beta_h": {k: 1.0 for k in KEYS}, "rv": 1.0,
            "vol21": 0.02, "vol252": 0.02, "volp": 0.5, "dd": -0.1, "jump": None}
    base.update(kw)
    return base


def test_tags():
    assert radar.tags_for(row(), CFG, False) == []
    r = row(z={**row()["z"], "1w": 1.4, "3m": -1.2}, rv=2.44, volp=0.97, dd=-0.01,
            jump=(0.123, "17 Dec"))
    assert radar.tags_for(r, CFG, True) == [
        "one-day jump +12.3% on 17 Dec", "strong week in a weak quarter", "volume 2.4× normal",
        "more volatile than usual", "new on the list", "near 52-week high"]
    r = row(z={**row()["z"], "1w": -1.0, "3m": 1.0}, volp=0.02, dd=-0.45, rv=None)
    assert radar.tags_for(r, CFG, False) == [
        "weak week in a strong quarter", "far below 52-week high", "calmer than usual"]
    assert radar.tags_for(row(volp=None, dd=None, z={k: None for k in KEYS}), CFG, False) == []


def test_one_day_jump_needs_the_stock_to_move():
    idx = pd.bdate_range("2026-12-14", periods=7)
    ret = pd.DataFrame(0.001, index=idx, columns=["up", "down", "flat", "old"])
    z = ret * 0
    ewma = ret * 0 + 0.01
    for name, day, r, gap in (("up", 5, 0.10, 6.0), ("down", 4, -0.07, -4.5),
                              ("flat", 5, 0.001, -5.0), ("old", 0, 0.2, 9.0)):
        ret.loc[idx[day], name], z.loc[idx[day], name] = r, gap
    jumps = radar.one_day_jumps(ret, z, ewma, CFG)
    assert jumps == {"up": (0.10, "21 Dec"), "down": (-0.07, "18 Dec")}
    assert radar.tags_for(row(jump=jumps["down"]), CFG, False) == ["one-day drop -7.0% on 18 Dec"]


def say(r, on=(), market=False):
    why, text = radar.describe(r, list(on), CFG, market)
    assert not BANNED.search(why + " " + text), text
    return why, text


def test_sentence_for_a_move():
    r = row(base=3.1, signal="1m", ret={**row()["ret"], "1m": 0.142},
            sret={**row()["sret"], "1m": -0.01}, z={**row()["z"], "1m": 3.1})
    why, text = say(r, ["unusual"])
    assert text == ("Listed because it rose 14.2% over the past month while the sector fell "
                    "1.0%. The gap is 3.1 times its usual size.")
    assert why == "ahead of sector, 1 month: 3.1× usual"
    r["ret"]["1m"], r["z"]["1m"] = -0.142, -3.1
    r["sret"]["1m"] = 0.01
    why, text = say(r)
    assert "it fell 14.2%" in text and "sector rose 1.0%" in text and why.startswith("behind")


def test_sentence_when_the_beta_adjusted_gap_differs():
    # low beta in a falling sector: the raw gap is small, the adjusted one smaller still
    r = row(base=2.4, signal="1w", beta_h={k: 0.1 for k in KEYS},
            ret={**row()["ret"], "1w": -0.01}, sret={**row()["sret"], "1w": -0.05},
            z={**row()["z"], "1w": -2.4})
    why, text = say(r)
    assert "that is worse than expected, by 2.4 times its usual gap" in text
    assert why == "worse than expected, 1 week"
    # high beta: ahead in raw terms, but weaker than such a stock should have been
    r = row(base=2.0, signal="1w", beta_h={k: 2.0 for k in KEYS},
            ret={**row()["ret"], "1w": 0.06}, sret={**row()["sret"], "1w": 0.04},
            z={**row()["z"], "1w": -2.0})
    assert "worse than expected" in say(r)[1]
    # same sign, very different size
    r = row(base=2.0, signal="1w", beta_h={k: 0.1 for k in KEYS},
            ret={**row()["ret"], "1w": 0.06}, sret={**row()["sret"], "1w": 0.04},
            z={**row()["z"], "1w": 2.0})
    assert "Allowing for how it usually moves with the sector" in say(r)[1]


def test_sentences_for_volume_volatility_lists_and_nothing():
    why, text = say(row(base=3, signal="volume", rv=2.6))
    assert why == "volume 2.6× normal" and "2.6 times its normal volume" in text
    why, text = say(row(base=3, signal="volume", rv=1.05))
    assert "unusually high for it next to other stocks" in text
    why, text = say(row(base=3, signal="volatility", vol21=0.032, vol252=0.018))
    assert "about 3.2% on a typical day" in text and "1.8% over the past year" in text
    assert "large for it next to other stocks" in say(
        row(base=3, signal="volatility", vol21=0.015, vol252=None))[1]
    why, text = say(row(), ["leaders:1w", "leaders:1m", "largest"])
    assert why == "strongest in sector, 1 month"
    assert text == ("Listed because it is among the strongest in its sector over the past month: "
                    "it rose 2.0% while the sector rose 1.0%.")
    why, text = say(row(ret={k: -0.03 for k in KEYS}), ["laggards:1y"], market=True)
    assert why == "weakest vs S&P 500, 1 year"
    assert "against the S&P 500 over the past year: it fell 3.0% while the S&P 500 rose" in text
    why, text = say(row(), ["largest"])
    assert why == "one of the largest" and "Nothing else stands out today." in text
    why, text = say(row(ret={k: 0.0 for k in KEYS}))
    assert why == "nothing stands out"
    assert text == ("Nothing stands out today. Over the past month it was flat while the sector "
                    "rose 1.0%.")


# ------------------------------------------------------------------------------ data checks
def bars(returns, volume=1e6, start=100.0, end=ASOF):
    idx = pd.bdate_range(end=end, periods=len(returns))
    close = start * np.cumprod(1 + np.asarray(returns, float))
    v = np.full(len(returns), volume) if np.isscalar(volume) else np.asarray(volume, float)
    return pd.DataFrame({"open": close, "high": close * 1.01, "low": close * 0.99,
                         "close": close, "volume": v, "close_raw": close}, index=idx)


def calm(n=200):
    return np.random.default_rng(5).normal(0, 0.012, n)


def problem(frame, splits=None):
    return radar.series_problem(frame, splits or {}, pd.Timestamp(ASOF), CFG)


def test_data_checks():
    assert problem(bars(calm())) is None
    assert problem(None) == problem(bars(calm()).iloc[:0]) == "no price data"
    assert problem(bars(calm(), end="2026-12-18")) == "no price for the latest session"
    assert problem(bars(calm(63))) == "listed for less than three months"
    assert problem(bars(calm(64))) is None
    f = bars(calm())
    f.iloc[50, f.columns.get_loc("low")] = -1.0
    assert problem(f) == "faulty price data"


def test_split_crash_and_bad_print():
    r = calm()
    # a two-for-one split that was not applied: price halves, twice the shares, same money
    v = np.full(200, 1e6)
    r_split = r.copy()
    r_split[150], v[150:] = -0.5, 2e6
    assert "stock-split ratio" in problem(bars(r_split, v))
    # a real collapse after results, the same size but with heavy trading: stays
    v = np.full(200, 1e6)
    v[150] = 9e6
    assert problem(bars(r_split, v)) is None
    # earnings-sized fall with heavy trading stays, also on the last day
    r_crash, v = r.copy(), np.full(200, 1e6)
    r_crash[-1], v[-1] = -0.4, 8e6
    assert problem(bars(r_crash, v)) is None
    # a big move nobody traded
    r_jump = r.copy()
    r_jump[120] = 0.33
    assert "little trading" in problem(bars(r_jump))
    # a spike that is undone the next day
    r_spike = r.copy()
    r_spike[100], r_spike[101] = 0.24, 1 / 1.24 - 1
    assert "bad print" in problem(bars(r_spike))
    # a jumpy stock: 26% is not far outside its own daily moves
    wild = np.random.default_rng(6).normal(0, 0.06, 200)
    wild[150] = 0.26
    assert problem(bars(wild)) is None


def test_spin_off_records():
    r = calm()
    r[150] = -0.18                                     # the price series breaks
    day = bars(r).index[150]
    assert "spin-off" in problem(bars(r), {day: 1.24})
    assert problem(bars(calm()), {day: 1.24}) is None  # adjusted correctly: smooth
    assert problem(bars(r), {day: 2.0}) is None        # an ordinary split and a real fall


# ------------------------------------------------------------------------------ build
def test_build_writes_the_contract(built, market):
    cache, res = built
    members, _ = market
    out = cache / "current"
    sectors = list(CFG["sectors"])
    assert sorted(p.name for p in out.iterdir()) == sorted(
        ["index.json", "market.json", *[f"{e}.json" for e in sectors]])
    index = read(out)
    assert list(index) == ["schema", "asof", "synthetic", "generated_at", "source", "stale",
                           "status", "universe", "horizons", "sessions", "base", "market",
                           "sectors", "stocks", "lists", "notes", "chance"]
    assert index["schema"] == 1 and index["asof"] == ASOF and index["synthetic"] is False
    assert index["generated_at"] == NOW and index["stale"] is False
    assert index["horizons"] == KEYS and index["sessions"] == [1, 5, 21, 63, 252]
    assert index["base"][0] == "2026-12-18" and index["base"][1] == "2026-12-14"
    u = index["universe"]
    assert u["used"] == u["companies"] == u["members"] == len(members) and u["coverage"] == 1.0
    assert index["market"]["n"] == len(members) and len(index["market"]["beat"]) == 5
    assert [s["id"] for s in index["sectors"]] == sectors
    st = index["stocks"]
    assert len(st["t"]) == len(st["n"]) == len(st["s"]) == len(st["r"]) == len(st["u"]) \
        == len(members)
    assert all(len(r) == 5 for r in st["r"]) and all(0 <= x < 1024 for x in st["u"])
    assert set(index["lists"]) == {"unusual", "leaders", "laggards"}
    assert set(index["lists"]["leaders"]) == set(KEYS)
    listed = set(index["lists"]["unusual"])
    for kind in ("leaders", "laggards"):
        listed.update(*index["lists"][kind].values())
    assert listed == set(index["notes"])
    assert set(index["chance"]) == {"theory", "found", "typical"}
    assert index["chance"]["theory"] == pytest.approx(0.0455 * len(members), abs=0.05)
    assert all(isinstance(x, int) for x in index["chance"]["typical"])

    keys = {"t", "n", "s", "w", "last", "ret", "z", "zm", *radar.RISK_KEYS, "score", "why", "say",
            "tags", "in"}
    for name in [*sectors, "market"]:
        f = read(out, name)
        assert f["asof"] == ASOF and len(f["days"]) == 64 and len(f["weeks"]) == 52
        assert f["weeks"][0] == index["base"][4] and f["weeks"][-1] == f["days"][-1] == ASOF
        assert set(f["risk"]) == set(radar.RISK_KEYS)
        assert set(f["lists"]) == {"unusual", "leaders", "laggards", "largest"}
        assert (f["line"] is None) == (name == "market")
        if name != "market":
            assert len(f["rows"]) == f["n"] and f["line"]["d"][0] == 100 == f["line"]["w"][0]
        for r in f["rows"]:
            assert set(r) == keys | ({"line"} if r["in"] else set()), r["t"]
            assert len(r["ret"]) == len(r["z"]) == len(r["zm"]) == 5
            if r["in"]:
                assert len(r["line"]["d"]) == 64 and len(r["line"]["w"]) == 52
                assert r["line"]["d"][0] == 100 == r["line"]["w"][0]
            assert r["why"] and r["say"].endswith(".")
    for p in out.iterdir():
        text = p.read_text()                                    # compact, strict JSON
        assert text == json.dumps(json.loads(text), separators=(",", ":"), allow_nan=False,
                                  ensure_ascii=False)


def test_returns_and_lines_are_right(built, market):
    cache, _ = built
    _, frames = market
    f = read(cache / "current", "XLK")
    r = next(r for r in f["rows"] if r["in"])
    stock, fund = frames[r["t"]]["close"], frames["XLK"]["close"]
    assert r["ret"][2] == pytest.approx(stock.iloc[-1] / stock.iloc[-22] - 1, abs=1e-4)
    assert f["ret"][4] == pytest.approx(fund.iloc[-1] / fund.iloc[-253] - 1, abs=1e-4)
    ratio = stock / fund
    assert r["line"]["d"][-1] == pytest.approx(ratio.iloc[-1] / ratio.iloc[-64] * 100, abs=0.01)
    assert r["line"]["w"][-1] == pytest.approx(ratio.iloc[-1] / ratio.iloc[-253] * 100, abs=0.01)


def check_tree(x, where, key=""):
    """No price fields, no series other than rebased lines, no banned words."""
    if isinstance(x, dict):
        assert not {"close", "open", "high", "low", "volume", "close_raw", "bars",
                    "prices"} & set(x), where
        for k, v in x.items():
            check_tree(v, where, k)
    elif isinstance(x, list):
        for v in x:
            check_tree(v, where, key)
        if len(x) > 20 and key in ("d", "w") and not isinstance(x[0], str):   # a rebased line
            assert next(v for v in x if v is not None) == 100, where
        elif len(x) > 20 and isinstance(x[0], float):
            raise AssertionError(f"{where}: an unexpected series under {key}")
    elif isinstance(x, str) and key in ("why", "say", "tags", "message"):
        assert not BANNED.search(x), x


def test_nothing_banned_and_no_price_history(built):
    cache, _ = built
    for p in cache.rglob("*.json"):
        check_tree(json.loads(p.read_text()), p.name)


def test_index_stays_small_at_full_scale(tmp_path):
    cfg = copy.deepcopy(CFG)
    cfg["synthetic"]["per_sector"] = 46                  # 506 stocks
    radar.build_synthetic(tmp_path / "r", cfg)
    assert (tmp_path / "r" / "index.json").stat().st_size < 80_000


def test_no_look_ahead(market):
    members, frames = market
    cut = pd.Timestamp("2026-11-13")
    args = dict(splits={}, asof=cut.date(), cfg=small_cfg(), generated_at=NOW)
    full = radar.build_payload(copy.deepcopy(members), frames, **args)[0]
    short = radar.build_payload(copy.deepcopy(members),
                                {t: f[f.index <= cut] for t, f in frames.items()}, **args)[0]
    wild = {t: f.copy() for t, f in frames.items()}
    for f in wild.values():
        f.loc[f.index > cut, ["open", "high", "low", "close"]] *= 3.0
    changed = radar.build_payload(copy.deepcopy(members), wild, **args)[0]
    assert full == short == changed


def test_failure_keeps_the_last_good_files(built, market, tmp_path):
    members, frames = market
    cfg = small_cfg()
    radar.build(tmp_path, cfg, now=NOW, get=fake_get(members), fetch=fake_fetch(frames))
    good = {p.name: p.read_bytes() for p in (tmp_path / "current").iterdir()}

    def broken(tickers, start, cfg):
        raise OSError("yahoo is down")
    later = "2026-12-22T21:45:00Z"
    for fetch in (broken, fake_fetch({})):
        res = radar.build(tmp_path, cfg, now=later, get=fake_get(members), fetch=fetch)
        assert not res["ok"] and not res["built"]
        assert {p.name: p.read_bytes() for p in (tmp_path / "current").iterdir()} == good
        status = read(tmp_path, "status")
        assert status["ok"] is False and status["message"] and status["last_attempt"] == later
    assert "no price for SPY on 2026-12-22" in status["message"]
    assert not [p for p in tmp_path.iterdir() if p.name.startswith((".tmp", ".old"))]


def test_coverage_gate(market, tmp_path):
    members, frames = market
    some = {t: f for t, f in frames.items() if t not in [m["t"] for m in members[::12]]}
    res = radar.build(tmp_path, small_cfg(), now=NOW, get=fake_get(members),
                      fetch=fake_fetch(some))
    assert not res["ok"] and "usable data" in res["message"]
    assert not (tmp_path / "current").exists()
    some = {t: f for t, f in frames.items() if t != members[0]["t"]}
    some[members[1]["t"]] = some[members[1]["t"]].iloc[-40:]
    res = radar.build(tmp_path, small_cfg(), now=NOW, get=fake_get(members),
                      fetch=fake_fetch(some))
    assert res["ok"], res["message"]
    u = read(tmp_path / "current")["universe"]
    assert u["used"] == len(members) - 2 and u["left_out_counts"] == {
        "no price data": 1, "listed for less than three months": 1}
    assert {x["t"] for x in u["left_out"]} == {members[0]["t"], members[1]["t"]}
    assert set(u["left_out"][0]) == {"t", "n", "why"}


def test_recent_listing_gets_the_horizons_it_has(market, tmp_path):
    members, frames = market
    t = members[2]["t"]
    some = {**frames, t: frames[t].iloc[-100:]}
    res = radar.build(tmp_path, small_cfg(), now=NOW, get=fake_get(members),
                      fetch=fake_fetch(some))
    assert res["ok"], res["message"]
    f = read(tmp_path / "current", members[2]["sector"])
    r = next(r for r in f["rows"] if r["t"] == t)
    assert [x is None for x in r["ret"]] == [False] * 4 + [True]
    assert [x is None for x in r["z"]] == [False] * 3 + [True] * 2
    assert r["dd"] is None and r["d200"] is None and r["d50"] is not None


def test_skip_and_rebuild(market, tmp_path):
    members, frames = market
    cfg, calls = small_cfg(), []
    get, fetch = fake_get(members), fake_fetch(frames, calls=calls)
    old = radar.build(tmp_path, cfg, now="2026-12-18T22:00:00Z", get=get, fetch=fetch)
    assert old["built"] and read(tmp_path / "current")["asof"] == "2026-12-18"
    # a newer session exists, but --if-missing keeps what is there
    res = radar.build(tmp_path, cfg, now=NOW, if_missing=True, get=get, fetch=fetch)
    assert res["ok"] and not res["built"] and "if-missing" in res["message"] and len(calls) == 1
    assert radar.build(tmp_path, cfg, now=NOW, get=get, fetch=fetch)["built"]
    first = {p.name: p.read_bytes() for p in (tmp_path / "current").iterdir()}
    res = radar.build(tmp_path, cfg, now="2026-12-22T09:00:00Z", get=get, fetch=fetch)
    assert not res["built"] and "up to date" in res["message"] and len(calls) == 2
    # forced rebuild of the same date: identical files (same time), same "new" tags
    assert radar.build(tmp_path, cfg, now=NOW, force=True, get=get, fetch=fetch)["built"]
    assert {p.name: p.read_bytes() for p in (tmp_path / "current").iterdir()} == first
    assert calls[-1][0][:2] == ["SPY", "XLK"] and calls[-1][1] < "2024-10-01"


def test_new_on_the_list(market, tmp_path):
    members, frames = market
    cfg = small_cfg()
    get, fetch = fake_get(members), fake_fetch(frames)

    def new_tags():
        out = tmp_path / "current"
        return {r["t"] for e in CFG["sectors"] for r in read(out, e)["rows"]
                if "new on the list" in r["tags"]}
    radar.build(tmp_path, cfg, now="2026-12-10T22:00:00Z", get=get, fetch=fetch)
    assert new_tags() == set()                           # nothing to compare with yet
    radar.build(tmp_path, cfg, now=NOW, get=get, fetch=fetch)
    state = read(tmp_path, "state")
    assert new_tags() == set(state["current"]["unusual"]) - set(state["previous"]["unusual"])
    assert new_tags()


# ------------------------------------------------------------------------------ publish
def test_publish(built, tmp_path):
    cache, _ = built
    out = tmp_path / "site"
    assert radar.publish(out, cache, now=NOW) is True
    index = read(out / "radar")
    assert index["stale"] is False and index["status"]["ok"] is True
    assert sorted(p.name for p in (out / "radar").iterdir()) == sorted(
        p.name for p in (cache / "current").iterdir())
    radar.publish(out, cache, now="2026-12-22T22:00:00Z")           # 60 minutes after: not yet
    assert read(out / "radar")["stale"] is False
    radar.publish(out, cache, now="2026-12-22T22:31:00Z")           # over 90 minutes
    assert read(out / "radar")["stale"] is True
    assert read(cache / "current")["stale"] is False                # the cache is not changed


def test_publish_without_cache_removes_the_panel(tmp_path):
    (tmp_path / "site" / "radar").mkdir(parents=True)
    (tmp_path / "site" / "radar" / "index.json").write_text("{}")
    assert radar.publish(tmp_path / "site", tmp_path / "cache", now=NOW) is False
    assert not (tmp_path / "site" / "radar").exists()
    assert radar.publish(tmp_path / "site", tmp_path / "cache", now=NOW) is False


def test_publish_carries_a_failed_attempt(market, tmp_path):
    members, frames = market
    cache = tmp_path / "cache"
    radar.build(cache, small_cfg(), now=NOW, get=fake_get(members), fetch=fake_fetch(frames))
    radar.build(cache, small_cfg(), now="2026-12-22T21:45:00Z", get=fake_get(members),
                fetch=fake_fetch({}))
    radar.publish(tmp_path / "site", cache, now="2026-12-22T23:00:00Z")
    index = read(tmp_path / "site" / "radar")
    assert index["asof"] == ASOF and index["status"]["ok"] is False and index["stale"] is True


def test_synthetic_is_deterministic_and_needs_no_network(tmp_path):
    radar.for_site(tmp_path / "a", "synthetic")
    radar.for_site(tmp_path / "b", "synthetic")
    a = {p.name: p.read_bytes() for p in (tmp_path / "a" / "radar").iterdir()}
    assert a == {p.name: p.read_bytes() for p in (tmp_path / "b" / "radar").iterdir()}
    index = read(tmp_path / "a" / "radar")
    assert index["synthetic"] is True and index["stale"] is False
    assert index["lists"]["unusual"] and index["universe"]["used"] == 66


def test_command_line(market, tmp_path, monkeypatch):
    monkeypatch.setattr(radar, "build", lambda *a, **k: {"ok": False, "message": "nope"})
    assert radar.main(["build", "--cache", str(tmp_path)]) == 0
    assert radar.main(["build", "--cache", str(tmp_path), "--strict"]) == 1
    assert radar.main(["publish", "--out", str(tmp_path / "o"), "--cache", str(tmp_path)]) == 0


def test_split_records_are_kept(monkeypatch):
    from quantdesk.providers.yahoo import YahooProvider

    idx = pd.DatetimeIndex(["2026-12-17", "2026-12-18"])
    cols = pd.MultiIndex.from_product([["AAA"], ["Open", "High", "Low", "Close", "Adj Close",
                                                 "Volume", "Stock Splits"]])
    raw = pd.DataFrame([[1, 1, 1, 1, 1, 5, 0], [1, 1, 1, 1, 1, 5, 1.2]], index=idx, columns=cols)
    monkeypatch.setattr(YahooProvider, "_download", lambda self, *a: (raw, False))
    frames, splits = radar.fetch_prices(["AAA"], "2026-01-01", CFG)
    assert splits == {"AAA": {pd.Timestamp("2026-12-18"): 1.2}} and len(frames["AAA"]) == 2
    late = radar._Recorder(deadline=0.0, clock=lambda: 1.0, max_retries=1, sleep=lambda s: None)
    assert dict(late.daily(["AAA"], "2026-01-01")) == {} and "AAA" in late.errors
