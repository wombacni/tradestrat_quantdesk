"""The paper account during the day: read only, no account value in the log, gaps are survived."""

import json

import pandas as pd
import pytest

from quantdesk import paper, paper_live

CFG = paper.load_config()
NOW = pd.Timestamp("2026-12-28T18:07:00Z")


def stamp(hm):
    return int(pd.Timestamp(f"2026-12-28 {hm}", tz="America/New_York").timestamp())


class Reader:
    """Answers like Alpaca; ``broken`` names the parts that fail."""

    def __init__(self, broken=()):
        self.broken = broken

    def clock(self):
        return {"is_open": True}

    def account(self):
        return {"equity": "101234.5", "last_equity": "100000", "cash": "4000"}

    def positions(self):
        return [{"symbol": "SPY", "qty": "10", "current_price": "601", "lastday_price": "600",
                 "market_value": "6010", "change_today": "0.0017", "unrealized_intraday_pl": "10",
                 "unrealized_plpc": "-0.01", "unrealized_pl": "-60"},
                {"symbol": "NVDA", "qty": "100", "current_price": "210", "lastday_price": "200",
                 "market_value": "21000", "change_today": "0.05", "unrealized_intraday_pl": "1000",
                 "unrealized_plpc": "0.1", "unrealized_pl": "1900"}]

    def get(self, path, **params):
        assert path == "/v2/account/portfolio/history" and params["period"] == "1D"
        if "course" in self.broken:
            raise paper.AlpacaError("alpaca GET history", 500, '{"code": 5, "equity": 101234.5}')
        return {"timestamp": [stamp("09:30"), stamp("09:45"), stamp("10:00")],
                "equity": [0, 100100.0, 101234.5]}

    def bars(self, symbols, timeframe, start, end, feed):
        if "bars" in self.broken:
            raise ConnectionError("101234.5")
        assert (start, end) == ("2026-12-28T14:30:00Z", "2026-12-28T18:07:00Z") and feed == "iex"
        return {"NVDA": [{"t": "2026-12-28T14:00:00Z", "c": 1}, {"t": "2026-12-28T14:30:00Z",
                                                                "c": 205},
                         {"t": "2026-12-28T15:00:00Z", "c": 210}]}


def test_account_positions_and_courses():
    d = paper_live.build(Reader(), CFG, NOW)
    assert d["today"] == pytest.approx(0.012345) and d["today_usd"] == 1234.5
    assert [r["symbol"] for r in d["positions"]] == ["NVDA", "SPY"]
    assert d["course"] == [["2026-12-28T14:45:00Z", 100100.0], ["2026-12-28T15:00:00Z", 101234.5]]
    # a price belongs to the end of its bar; the bar before the open is not part of the session
    assert d["positions"][0]["course"] == [["2026-12-28T15:00:00Z", 205.0],
                                           ["2026-12-28T15:30:00Z", 210.0]]
    assert d["positions"][1]["course"] == [] and d["session"] == "2026-12-28"


def test_missing_courses_do_not_cost_the_figures():
    d = paper_live.build(Reader(("course", "bars")), CFG, NOW)
    assert d["equity"] == 101234.5 and len(d["positions"]) == 2 and not d["course"]
    assert len(d["notes"]) == 2 and "101234" not in " ".join(d["notes"])


def test_the_command_reads_only_and_prints_no_value(monkeypatch, tmp_path, capsys):
    seen = {}

    def from_env(cfg, read_only=False, http=None):
        seen["read_only"] = read_only
        return Reader()

    monkeypatch.setattr(paper.Alpaca, "from_env", from_env)
    monkeypatch.setattr(paper, "now_utc", lambda: NOW)
    assert paper_live.main(["--out", str(tmp_path)]) == 0
    text = capsys.readouterr().out
    assert seen["read_only"] is True
    assert "101234" not in text and "21000" not in text and "210" not in text
    assert json.loads((tmp_path / "paper_live.json").read_text())["schema"] == 1


def test_without_keys_nothing_is_written(monkeypatch, tmp_path):
    monkeypatch.delenv("ALPACA_API_KEY", raising=False)
    monkeypatch.delenv("ALPACA_SECRET_KEY", raising=False)
    assert paper_live.main(["--out", str(tmp_path)]) == 0
    assert not list(tmp_path.iterdir())
