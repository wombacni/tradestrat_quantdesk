"""The checked US panel on a small made-up store: every fault that was found in the real files."""
import json

import numpy as np
import pandas as pd
import pytest
import yaml

from quantdesk import data_version, store, us_panel

DAYS = pd.bdate_range("2016-01-04", "2021-12-31")
D = {n: DAYS[i] for n, i in {"split": 700, "spin": 500, "dead": 600, "deal": 1300, "bust": 1350,
                             "phoenix": 1200, "late": 900, "bad": 1000, "list2": 65}.items()}
assert len(DAYS) == 1565


def path(seed, n=1565, level=50.0):
    return level * np.exp(np.cumsum(np.random.default_rng(seed).normal(0.0002, 0.01, n)))


class World:
    """``truth``: total return per label; ``raw`` / ``adj``: what the vendor serves."""

    def __init__(self, root):
        self.root, self.raw, self.adj, self.vol = root, {}, {}, {}
        self.actions, self.names, self.members = [], [], []

    def add(self, label, raw, adj=None, vol=None, index="S&P MidCap 400", asof="",
            last="2021-09-30", in_store=None):
        self.raw[label] = pd.Series(raw, index=DAYS[:len(raw)])
        self.adj[label] = pd.Series(raw if adj is None else adj, index=DAYS[:len(raw)])
        self.vol[label] = pd.Series(1e6 if vol is None else vol, index=DAYS[:len(raw)])
        sym = label.split("@")[0]
        self.names.append((label, sym, asof))
        for q in pd.date_range("2015-12-31", last, freq="QE"):
            self.members.append((index, q, sym, label, q + pd.Timedelta(days=60)))
        if in_store is not None:
            s = pd.Series(in_store, index=DAYS[:len(in_store)])
            store.write_daily(sym, pd.DataFrame(
                {"open": s, "high": s * 1.01, "low": s * 0.99, "close": s, "volume": 1e6,
                 "close_raw": s}), self.root)

    def act(self, kind, day, **kw):
        base = dict.fromkeys(["symbol", "ex_date", "new_rate", "old_rate", "rate", "new_symbol",
                              "source_symbol", "source_rate", "acquiree_symbol", "acquiree_rate",
                              "acquirer_symbol", "acquirer_rate", "cash_rate", "old_symbol"])
        self.actions.append({**base, "type": kind, "process_date": str(day.date()),
                             "ex_date": str(day.date()), **kw})

    def write(self):
        a, u = self.root / "ext/alpaca_daily", self.root / "ext/us_smid_universe/clean"
        for p in (a / "bars/raw", a / "bars/adj", a / "checks", u, self.root / "meta"):
            p.mkdir(parents=True, exist_ok=True)
        seg = []
        for k in self.raw:
            for kind, c in (("raw", self.raw[k]), ("adj", self.adj[k])):
                pd.DataFrame({"ts": c.index, "open": c.to_numpy(), "high": c.to_numpy() * 1.01,
                              "low": c.to_numpy() * 0.99, "close": c.to_numpy(),
                              "volume": self.vol[k].to_numpy(), "trades": 1,
                              "vwap": c.to_numpy()}).to_parquet(
                    a / "bars" / kind / f"{store.ticker_to_file(k)}.parquet")
            seg.append((k, self.raw[k].index[0], self.raw[k].index[-1]))
        pd.DataFrame(seg, columns=["label", "keep_from", "keep_to"]).to_parquet(
            a / "segments.parquet")
        ca = pd.DataFrame(self.actions)
        for c in ("new_rate", "old_rate", "rate", "source_rate", "acquiree_rate", "acquirer_rate",
                  "cash_rate"):
            ca[c] = ca[c].astype(float)
        ca.to_parquet(a / "corporate_actions.parquet")
        pd.DataFrame(self.names, columns=["label", "symbol", "asof"]).to_csv(
            u / "symbols.csv", index=False)
        pd.DataFrame(self.members, columns=["index", "date", "ticker", "label",
                                            "known_from"]).to_parquet(u / "membership.parquet")
        for n in ("sp500", "ndx100"):
            (self.root / "meta" / f"{n}_membership.csv").write_text("ticker,start,end\n")


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    w = World(tmp_path_factory.mktemp("store"))
    w.add("SPY", path(99), index="none", in_store=path(99))
    truth = {}
    pos = {k: DAYS.get_loc(d) for k, d in D.items()}

    # a 3-for-2 split the vendor applied twice; the store has it right
    t = path(1)
    truth["TWICE"] = t
    k = np.where(np.arange(len(t)) < pos["split"], 1.5, 1.0)
    w.add("TWICE", t * k, t / k, in_store=t)
    w.act("forward_splits", D["split"], symbol="TWICE", new_rate=3, old_rate=2)
    # a spin-off before 2020: not in the feed, the vendor shows a fall of 30%, the store does not
    t = path(2)
    truth["SPUN"] = t
    raw = t * np.where(np.arange(len(t)) < pos["spin"], 1 / 0.7, 1.0)
    w.add("SPUN", raw, in_store=t)
    # the same without a second source: marked, not changed
    t = path(3)
    w.add("SPUN2", t * np.where(np.arange(len(t)) < pos["spin"], 1 / 0.7, 1.0))
    # carried on without volume after a takeover, then another company under the symbol
    t = path(4)
    t[pos["dead"]:] = t[pos["dead"] - 1]
    v = np.full(len(t), 1e6)
    v[pos["dead"]:1100] = 0
    t[1100:] = path(5, len(t) - 1100, 9.0)
    w.add("GONE@2018", t, vol=v, asof="2018-03-31", last="2018-03-31")
    # a cash deal at 2% above the last close; a failure
    t = path(6)[:pos["deal"]]
    w.add("DEAL", t, last="2020-12-31")
    w.act("cash_mergers", DAYS[pos["deal"] + 2], acquiree_symbol="DEAL", rate=t[-1] * 1.02)
    t = path(7)[:pos["bust"]]
    t[-200:] = t[-200] * np.geomspace(1, 0.004, 200)
    w.add("BUST", t, last="2020-12-31")
    # shares cancelled in a bankruptcy, the new ones trade under the symbol at 80 times the price
    t = path(8)
    t[pos["phoenix"]:] = 80 * t[pos["phoenix"] - 1] * path(9, len(t) - pos["phoenix"], 1.0)
    w.add("PHOENIX", t)
    # a reverse split booked a day early
    t = path(10)
    truth["LATE"] = t
    i = np.arange(len(t))
    raw = np.where(i < pos["late"] + 1, t / 10, t)
    w.add("LATE", raw, raw * np.where(i < pos["late"], 10.0, 1.0))
    w.act("reverse_splits", D["late"], symbol="LATE", new_rate=1, old_rate=10)
    # one wrong close of the vendor, back the next day; a dividend both know
    t = path(11)
    raw = t.copy()
    raw[pos["bad"]] *= 1.06
    truth["ONEOFF"] = raw
    w.add("ONEOFF", raw, in_store=t)
    t = path(12)
    truth["PAYER"] = t
    f = np.where(i < 800, 1.03, 1.0)
    w.add("PAYER", t * f, t, in_store=t)
    w.act("cash_dividends", DAYS[800], symbol="PAYER", rate=float(t[799] * 1.03 - t[799]))
    w.write()
    us_panel.build(w.root, processes=1)
    return w, truth, pos


@pytest.fixture(scope="module")
def panel(built):
    return us_panel.load("sp400", "2017-06-01", store_root=built[0].root, extra=["SPY"])


@pytest.mark.parametrize("label", ["TWICE", "SPUN", "LATE", "ONEOFF", "PAYER"])
def test_returns_are_the_true_ones(built, panel, label):
    truth = pd.Series(built[1][label], index=DAYS).pct_change().reindex(panel.close.index)
    got = panel.close[label].pct_change()
    np.testing.assert_allclose(got.iloc[1:], truth.iloc[1:], atol=2e-3)


def test_a_fall_nobody_can_check_is_marked_not_changed(built, panel):
    day = D["spin"]
    assert panel.close["SPUN2"].pct_change()[day] == pytest.approx(-0.3, abs=0.05)
    assert panel.suspect.at[day, "SPUN2"] and not panel.suspect.at[day, "SPUN"]


def test_a_dead_series_ends_with_its_last_trade(built, panel):
    last = DAYS[built[2]["dead"] - 1]
    assert panel.price["GONE@2018"].last_valid_index() == last
    assert not panel.member.loc[last:, "GONE@2018"].iloc[1:].any()


def test_a_cancelled_share_earns_nothing_from_the_new_one(panel):
    r = panel.close["PHOENIX"].pct_change()
    assert r[D["phoenix"]] == 0 and r.max() < 0.1 and panel.suspect.at[D["phoenix"], "PHOENIX"]


def test_delisting_returns_by_reason_and_flat(panel):
    e = panel.ends.set_index("label")["reason"].to_dict()
    assert e["DEAL"] == "cash_merger" and e["BUST"] == "distress"
    by, strict = panel.delisting("by_reason_v1"), panel.delisting("strict_v1")
    assert by["DEAL"] == pytest.approx(0.02) and strict["DEAL"] == pytest.approx(0.02)
    assert by["BUST"] == -0.55 and strict["BUST"] == -1.0
    assert set(panel.delisting("flat_30").values()) == {-0.30}
    assert "SPY" not in by                                        # still trading


def test_a_list_counts_only_after_it_was_public(built, panel):
    root = built[0].root
    p = us_panel.load("sp400", "2016-04-01", lookback=0, store_root=root)
    public = pd.Timestamp("2015-12-31") + pd.Timedelta(days=60)
    assert p.member.loc[p.member.index > public, "PAYER"].all()
    early = us_panel.load("sp400", "2016-01-04", lookback=0, store_root=root)
    assert not early.member.loc[early.member.index <= public].any().any()
    # DEAL is on the list of 31 Dec 2020 and priced until it ends
    assert panel.member["DEAL"].sum() == (panel.price["DEAL"].notna()
                                          & (panel.price.index > public)).sum()


def test_nothing_later_changes_an_earlier_day(built, tmp_path):
    """Rebuilt from data that end earlier, all returns up to eleven sessions before the end (the
    check of the second source looks ten days around) and all lists are the same."""
    w = built[0]
    cut = 1150
    x = World(tmp_path)
    x.names, x.actions = w.names, [a for a in w.actions if a["ex_date"] <= str(DAYS[cut].date())]
    x.members = [m for m in w.members if m[1] <= DAYS[cut]]
    x.raw, x.adj, x.vol = ({k: s.iloc[:cut] for k, s in d.items()}
                           for d in (w.raw, w.adj, w.vol))
    for t in store.list_daily(w.root):
        store.write_daily(t, store.read_daily_one(t, w.root).iloc[:cut], tmp_path)
    x.write()
    us_panel.build(tmp_path, processes=1)
    a = us_panel.load("sp400", "2017-06-01", str(DAYS[cut - 12].date()), store_root=w.root)
    b = us_panel.load("sp400", "2017-06-01", str(DAYS[cut - 12].date()), store_root=tmp_path)
    same = [c for c in a.close if c in b.close]
    pd.testing.assert_frame_equal(a.close[same].pct_change(fill_method=None),
                                  b.close[same].pct_change(fill_method=None), check_freq=False)
    pd.testing.assert_frame_equal(a.member[same], b.member[same], check_freq=False)


def test_a_start_without_look_back_and_an_old_panel_are_refused(built):
    root = built[0].root
    with pytest.raises(ValueError, match="first start is"):
        us_panel.load("sp400", "2016-06-01", store_root=root)
    with pytest.raises(KeyError, match="unknown universe"):
        us_panel.load("sp500", "2018-01-02", store_root=root)
    p = us_panel.load("sp400", "2018-01-02", store_root=root)
    assert data_version.CODE.fullmatch(p.version) and p.version.startswith("us_panel@")
    state = us_panel.folder(root) / "state.json"
    good = state.read_text()
    s = json.loads(good)
    s["inputs"]["daily"] = "daily@00000000"
    state.write_text(json.dumps(s))
    with pytest.raises(us_panel.PanelOutdated, match="daily@00000000"):
        us_panel.load("sp400", "2018-01-02", store_root=root)
    state.write_text(good)


def test_every_reason_has_a_return_in_every_table():
    c = yaml.safe_load(us_panel.CONFIG.read_text())["delisting"]["tables"]
    reasons = {"cash_merger", "stock_merger", "renamed", "deal_pattern", "good_standing",
               "worthless", "distress", "unknown"}
    assert all(set(t) == reasons and all(-1 <= v <= 0 for v in t.values()) for t in c.values())
