# ruff: noqa: E501
"""The program of the gate `mo_semis_close` (momentum-r04) on made-up data: no store needed."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts/research/center/momentum"))
import r04_gate_run as g  # noqa: E402

CFG = g.settings()
D = pd.Timestamp


# ---------------------------------------------------------------- a made-up case table
def panel(effect, noise=0.0, seed=0, n_days=100, n_shares=20):
    """Cases with the columns case_table() gives; effect(X, o, lag) is the return in the direction of the move, bp."""
    rng = np.random.default_rng(seed)
    days = pd.bdate_range("2020-01-02", periods=2 * n_days)[::2]
    size = np.exp(np.cumsum(rng.normal(0.01, 0.15, n_days)))  # the funds' size over time
    move = rng.uniform(0.02, 0.06, n_days)
    X = pd.DataFrame({"date": days.repeat(n_shares), "share": np.tile([f"S{i:02d}" for i in range(n_shares)], n_days)})
    share_thin = np.exp(rng.normal(0, 0.7, n_shares))
    X["thin"] = np.tile(share_thin, n_days) * np.exp(rng.normal(0, 0.2, len(X)))
    X["dir"] = rng.choice([-1.0, 1.0], n_days).repeat(n_shares)
    X["mv"] = X["dir"] * move.repeat(n_shares) * rng.uniform(0.7, 1.3, len(X))
    X["order"] = X.thin * (size * move).repeat(n_shares)
    X["order_flows"] = X.order
    X["q"] = X["ctl"] = 0.0
    X["twins"] = "A|B|C"
    lag = X.thin / X.thin.mean() * X.mv.abs().groupby(X.date).transform("mean")
    y = effect(X, g.normal_order(X.order), lag) + noise * rng.normal(size=len(X))
    X["r"] = X["dir"] * y
    calm = pd.Series(rng.uniform(1, 5, n_days), days)
    soft = pd.DataFrame({"sr": 0.0, "sm": 0.03, "dir": X.groupby("date")["dir"].first()})
    return {"cases": X, "calm": calm, "software": soft, "counts": {}}


def slope(table):
    return g.Figures(CFG, table).rule(table)[0]["size_slope"]["value"]


def test_slope_finds_a_push_in_proportion_to_the_order():
    assert slope(panel(lambda X, o, lag: 7 * o)) == pytest.approx(7)
    got = [slope(panel(lambda X, o, lag: 7 * o + 5, noise=30, seed=s)) for s in range(12)]
    assert np.mean(got) == pytest.approx(7, abs=3 * np.std(got) / np.sqrt(len(got)) + 0.3)


@pytest.mark.parametrize(
    "effect",
    [
        lambda X, o, lag: 7 + 0 * o,  # the sector drifts
        lambda X, o, lag: 200 * X.mv.abs().groupby(X.date).transform("mean"),  # more after larger moves
        lambda X, o, lag: X.share.str[1:].astype(float),  # some shares always lag
        lambda X, o, lag: 300 * lag,  # the lag grows with the move and the thinness of the day
    ],
)
def test_slope_is_zero_for_other_causes(effect):
    table = panel(effect)
    assert abs(slope(table)) < 1e-6
    assert g.Figures(CFG, table).daily(table["cases"]).main.mean() > 1  # the cause is there


def test_slope_is_the_textbook_regression_with_errors_by_day():
    t = panel(lambda X, o, lag: 4 * o + 3 * lag, noise=20, n_days=30, n_shares=8)
    F, X = g.Figures(CFG, t), t["cases"]
    y, o, w = (X["dir"] * X.r).values, F.o.values, F.w.values / F.w.mean()
    Z = np.c_[o, F.lag, pd.get_dummies(X.date).values, pd.get_dummies(X.share).values[:, 1:]].astype(float)
    bread = np.linalg.inv(Z.T @ (w[:, None] * Z))
    b = bread @ Z.T @ (w * y)
    score = pd.DataFrame(Z * (w * (y - Z @ b))[:, None]).groupby(X.date.values).sum().values
    se = np.sqrt((bread @ score.T @ score @ bread)[0, 0])
    got = F.slopes["all"].fit(y)
    assert (got["value"], got["error"]) == (pytest.approx(b[0]), pytest.approx(se))


def test_errors_by_day_have_the_right_size():
    """Noise shared within a day and stronger in thin shares: about 5 in 100 beyond 1.96, far more if cases counted alone."""
    t = panel(lambda X, o, lag: 0 * o)
    F, X, rng = g.Figures(CFG, t), t["cases"], np.random.default_rng(3)
    S, day = F.slopes["all"], pd.factorize(X.date)[0]
    root = np.sqrt(X.thin.values)
    tt, alone, main = [], [], []
    for _ in range(1500):
        y = 20 * root * rng.normal(size=100)[day] + 10 * rng.normal(size=len(X))
        f = S.fit(y)
        tt.append(f["t"])
        e = S.rest(y) - f["value"] * S.o
        alone.append(f["value"] / (np.sqrt(((S.wo * e) ** 2).sum()) / S.Q.sum()))
        main.append(g.mean_line(np.bincount(day, y) / 20)["t"])
    assert 0.03 < np.mean(np.abs(tt) > 1.96) < 0.10
    assert 0.03 < np.mean(np.abs(main) > 1.98) < 0.07
    assert np.mean(np.abs(alone) > 1.96) > np.mean(np.abs(tt) > 1.96) + 0.03


def test_week_errors_grow_when_days_of_a_week_move_together():
    y = np.repeat(np.random.default_rng(0).normal(size=40), 5)
    a, b = g.mean_line(y), g.mean_line(y, np.repeat(np.arange(40), 5))
    assert a["value"] == b["value"] and b["error"] == pytest.approx(a["error"] * np.sqrt(5), rel=0.03)


# ---------------------------------------------------------------- the pass rule
def test_the_gate_closes_when_any_one_condition_fails():
    f = {"main": {"value": 6.0, "t": 2.0}, "size_slope": {"value": 5.0, "t": 2.0}, "less_matched": {"value": 1.0, "t": 0.3}}
    assert all(g.gate(CFG, f, f).values())
    n = 0
    for part, k, field, bad in (
        ("a", "main", "value", 4.9), ("a", "main", "t", 1.6), ("a", "size_slope", "t", 1.6), ("a", "less_matched", "value", -0.1),
        ("b", "main", "value", -0.1), ("b", "size_slope", "value", -0.1), ("b", "less_matched", "value", -0.1),
        ("a", "size_slope", "t", np.nan), ("b", "main", "value", np.nan),
    ):  # fmt: skip
        x = {"a": json.loads(json.dumps(f)), "b": json.loads(json.dumps(f))}
        x[part][k][field] = bad
        c = g.gate(CFG, x["a"], x["b"])
        assert sum(not v for v in c.values()) == 1, (part, k, field)
        n += 1
    assert n == 9


# ---------------------------------------------------------------- sizes, weights, matching
def test_size_uses_filed_reports_only_and_goes_through_a_split():
    days = pd.bdate_range("2020-01-01", periods=60)
    traded = pd.Series(100 * 1.01 ** np.arange(60.0), days)
    traded[40:] /= 15  # 15 for 1
    close = traded.copy()
    close[:40] /= 15  # adjusted for the split, as the daily file gives it
    rep = pd.DataFrame({"report_date": [days[5], days[25]], "filed_date": [days[20], days[45]], "net_assets": [1000.0, 9000.0]})
    s = g.carried_size(days, rep, close)
    assert s[: days[20]].isna().all()  # not on the day of filing
    assert s[days[21]] == pytest.approx(1000 * 1.01 ** (20 - 5))  # price of the evening before
    assert s[days[44]] == pytest.approx(1000 * 1.01 ** (43 - 5))  # across the split
    assert s[days[45]] == pytest.approx(1000 * 1.01 ** (44 - 5))  # the second report on its filing day: not yet
    assert s[days[46]] == pytest.approx(9000 * 1.01 ** (45 - 25))


def test_weights_change_the_day_after_filing():
    days = pd.bdate_range("2020-01-01", periods=10)
    w = g.known_weights(days, [(days[6], pd.Series({"B": 1.0})), (days[2], pd.Series({"A": 0.4, "B": 0.6}))])
    assert w.loc[days[2]].isna().all()
    assert w.loc[days[3]].tolist() == w.loc[days[6]].tolist() == [0.4, 0.6]
    assert np.isnan(w.A[days[7]]) and w.B[days[7]] == 1.0


def test_flows_are_rebuilt_with_the_size_of_the_redemption():
    days = pd.bdate_range("2020-01-31", "2020-04-30")
    d = pd.DataFrame({"date": days, "close": 10.0, "closeadj": 10.0, "volume": 5.0})
    rep = pd.DataFrame({"report_date": [D("2020-01-31"), D("2020-04-30")], "net_assets": [100.0, 130.0]})
    fl = pd.DataFrame({"month_end": pd.to_datetime(["2020-02-29", "2020-03-31", "2020-04-30"]), "sales": [50.0, 0, 40], "reinvestment": [0, 0, np.nan], "redemption": [-20.0, 30, -10], "net_flow": 1e9})
    s = g.rebuilt_size(days, rep, fl, d)
    first = lambda m: s[(s.index.month == m)].iloc[0]  # noqa: E731  # the evening before the first day of a month
    assert (first(3), first(4)) == (pytest.approx(130), pytest.approx(100))


def test_matched_shares_reach_the_right_row():
    days = pd.bdate_range("2020-01-01", periods=4)
    X = pd.DataFrame([(d, f"S{i}", 0.01 * i + 0.1 * j) for j, d in enumerate(days) for i in range(5)], columns=["date", "share", "mv"])
    P = pd.concat([X.assign(share=X.share + f"_{k}", mv=X.mv + 1e-4 * k, r=100 * X.mv + k) for k in (-1, 0, 1)])
    P = pd.concat([P, P.assign(share="far" + P.share, mv=P.mv + 5, r=1e6)])
    X = X.sample(frac=1, random_state=1)  # neither table in order, index not 0 to n
    m = g.matched(X, P.sample(frac=1, random_state=2), 3)
    assert m.index.equals(X.index)
    np.testing.assert_allclose(m.ctl, 100 * X.mv)
    assert all(set(t.split("|")) == {f"{s}_{k}" for k in (-1, 0, 1)} for t, s in zip(m.twins, X.share, strict=True))


# ---------------------------------------------------------------- the whole path on a made-up store
class Made:
    """18 members, 30 other shares, four funds; bars of six minutes a day."""

    MINUTES = ["15:30", "15:39", "15:40", "15:41", "15:43", "15:59"]

    def __init__(self, start="2019-10-15", end="2020-05-29", seed=0):
        rng = np.random.default_rng(seed)
        self.all_days = pd.bdate_range(start, end)
        n = len(self.all_days)
        self.members, self.pool = [f"M{i:02d}" for i in range(18)], [f"P{i:02d}" for i in range(30)]
        self.sic = dict.fromkeys(self.pool, "7372")
        market = rng.normal(0, 0.03, n)
        self.b, self.d = {}, {}
        for s in [*self.members, *self.pool, "SOXX", "QQQ", "SOXL", "SOXS"]:
            beta = {"SOXL": 3, "SOXS": -3, "SOXX": 1, "QQQ": 0.8}.get(s, rng.uniform(0.8, 1.2))
            night = beta * market + (0 if s in ("SOXX", "SOXL", "SOXS") else rng.normal(0, 0.004, n))
            late = rng.normal(0, 0.003, n)
            px, rows, close = 50.0, [], []
            for t in range(n):
                p = px * (1 + night[t])
                path = [p, p, p * 1.0001, p * 1.0002, p, p * (1 + late[t])]
                rows += [(self.all_days[t] + pd.Timedelta(hours=15, minutes=int(m[3:])), x, x, rng.uniform(1e4, 2e4)) for m, x in zip(self.MINUTES, path, strict=True)]
                px = path[-1]
                close.append(px)
            self.b[s] = pd.DataFrame(rows, columns=["ts", "open", "close", "volume"]).set_index("ts")
            self.d[s] = pd.DataFrame({"ticker": s, "date": self.all_days, "close": close, "closeadj": close, "closeunadj": close, "volume": 1e6})

    def days(self, a, b):
        return self.all_days[(self.all_days >= a) & (self.all_days <= b)]

    def labels(self):
        return set(self.b)

    def bars(self, s, a, b):
        x = self.b[s]
        return x[(x.index >= a) & (x.index < D(b) + pd.Timedelta(days=1))]

    def daily(self, tickers, table, a, b):
        x = pd.concat([self.d[s] for s in sorted(tickers)])
        return x[x.date.between(a, b)]

    def reports(self, fund):
        big = 4e6 if fund == "SOXL" else 1e6
        return pd.DataFrame({"accession_number": ["r1", "r2"], "report_date": pd.to_datetime(["2019-10-31", "2020-01-31"]), "filed_date": pd.to_datetime(["2019-12-26", "2020-03-30"]), "net_assets": [big, 3 * big]})

    def lines(self, accession):
        return pd.Series(np.arange(1.0, 19) if accession == "r1" else np.arange(18.0, 0, -1), self.members)

    def flows(self, fund):
        m = pd.date_range("2019-11-30", "2020-04-30", freq="ME")
        return pd.DataFrame({"month_end": m, "sales": 1e5, "reinvestment": 0.0, "redemption": -5e4})

    def member(self, index, days):
        return pd.DataFrame(index == "sp500", days, self.pool)


@pytest.fixture(scope="module")
def cfg():
    return CFG | {"years": {"start": D("2020-01-02").date(), "end": D("2020-05-29").date()}}


@pytest.fixture(scope="module")
def table(cfg):
    return g.case_table(Made(), cfg)


BEFORE = ["date", "share", "mv", "w", "usual", "order", "dir", "twins", "gap"]


def test_case_table_by_hand(cfg, table):
    X, src = table["cases"], Made()
    r = X[(X.date > "2020-04-10") & (X.share == "M04")].iloc[0]
    t = src.all_days.get_loc(r.date)
    day = src.b["M04"][src.b["M04"].index.normalize() == r.date]
    close = src.d["M04"].close.values
    assert r.mv == pytest.approx(day.close.iloc[1] / close[t - 1] - 1)
    assert r.r == pytest.approx(1e4 * np.log(close[t] / day.open.iloc[3]))
    b = src.b["M04"]
    half = (b.close * b.volume).groupby(b.index.normalize()).sum()
    assert r.usual == pytest.approx(half.iloc[t - 20 : t].median())
    known = sum(m * n * src.d[f].close[t - 1] / src.d[f].set_index("date").close["2020-01-31"] for f, m, n in (("SOXL", 6, 12e6), ("SOXS", 12, 3e6)))
    soxx = src.b["SOXX"].close[src.b["SOXX"].index == r.date + pd.Timedelta(hours=15, minutes=39)].iloc[0] / src.d["SOXX"].close[t - 1] - 1
    assert abs(soxx) > 0.02 and r["dir"] == np.sign(soxx)
    assert r.order == pytest.approx(known * 14 / 171 * abs(soxx) / r.usual)


@pytest.mark.parametrize("what", ["later days", "the same day after 15:40"])
def test_no_look_ahead_in_the_case_table(cfg, table, what):
    src = Made()
    cut = table["cases"].date.unique()[len(table["cases"].date.unique()) // 2]
    rng = np.random.default_rng(9)
    for s in src.b:
        b, d = src.b[s], src.d[s]
        late = b.index >= cut + (pd.Timedelta(hours=15, minutes=40) if what != "later days" else pd.Timedelta(days=1))
        b.loc[late, ["open", "close", "volume"]] *= rng.uniform(0.5, 2, (late.sum(), 3))
        after = (d.date >= cut) if what != "later days" else (d.date > cut)
        d.loc[after, ["close", "closeadj", "closeunadj"]] = d.loc[after, ["close", "closeadj", "closeunadj"]].mul(rng.uniform(0.5, 2, after.sum()), axis=0)
    new = g.case_table(src, cfg)
    a, b = (t["cases"][t["cases"].date <= cut] for t in (table, new))
    pd.testing.assert_frame_equal(a[BEFORE], b[BEFORE])
    pd.testing.assert_series_equal(table["calm"][:cut], new["calm"][:cut])
    changed = not np.allclose(a.r, b.r)
    assert changed == (what != "later days")
    assert not table["cases"][BEFORE].equals(new["cases"][BEFORE])  # the change was large enough to be seen later on


def test_blind_mode_turns_all_returns_of_a_day_together(cfg, table):
    before = table["cases"].copy()
    (b,) = g.flip([table], 3)
    pd.testing.assert_frame_equal(before, table["cases"])
    x, y = table["cases"], b["cases"]
    sign = pd.DataFrame({c: y[c] / x[c] for c in ("r", "q", "ctl")}).round(12)
    assert set(np.unique(sign)) == {-1.0, 1.0} and (sign.nunique(axis=1) == 1).all()
    by_day = sign.r.groupby(x.date).agg(["min", "max"])
    assert (by_day["min"] == by_day["max"]).all()
    soft = (b["software"].sr / table["software"].sr).round(12)
    assert len(soft) and (soft == by_day["min"].reindex(soft.index)).all()
    rest = [c for c in x if c not in ("r", "q", "ctl")]
    pd.testing.assert_frame_equal(x[rest], y[rest])
    assert g.fingerprint(x) == g.fingerprint(y)


def test_the_whole_path_writes_its_files(cfg, table, tmp_path):
    early = table | {"counts": {}}
    res = g.result(cfg, *g.flip([table, early], 1), "BLIND")
    g.write(res, tmp_path, "BLIND", tmp_path / "t.csv")
    assert json.loads((tmp_path / f"{g.RESULT}.json").read_text())["open"] == res["open"]
    rows = pd.read_csv(tmp_path / "t.csv")
    assert list(rows.columns) == g.COLUMNS == list(pd.read_csv(g.TRIALS, nrows=1).columns)
    assert len(rows) == 6 + len(res["described"]) and rows.result.str.len().min() > 10
    text = (tmp_path / f"{g.RESULT}.txt").read_text()
    assert text.startswith("BLIND") and not any(s in text for s in ("M04", "P04"))


# ---------------------------------------------------------------- the real run is locked
def test_the_real_run_needs_its_release_and_happens_once(tmp_path):
    trials = tmp_path / "trials.csv"
    trials.write_text(",".join(g.COLUMNS) + "\n")
    rel = tmp_path / "release.txt"
    stop = lambda r: pytest.raises(SystemExit, g.may_run, r, tmp_path, trials)  # noqa: E731
    stop(None)
    stop(rel)
    a, b = g.sums().values()
    rel.write_text(f"program {a}\nsettings {'0' * 64}\n")
    stop(rel)
    rel.write_text(f"program {a}\nsettings {b}\n")
    g.may_run(rel, tmp_path, trials)
    (tmp_path / f"{g.RESULT}.txt").write_text("started\n")
    stop(rel)


def test_the_real_path_end_to_end_on_made_up_data(cfg, tmp_path, monkeypatch):
    notes, trials, rel = tmp_path / "notes", tmp_path / "trials.csv", tmp_path / "release.txt"
    notes.mkdir()
    trials.write_text(",".join(g.COLUMNS) + "\n")
    rel.write_text("\n".join(g.sums().values()))
    monkeypatch.setattr(g, "NOTES", notes)
    monkeypatch.setattr(g, "TRIALS", trials)
    monkeypatch.setattr(g.may_run, "__defaults__", (notes, trials))
    monkeypatch.setattr(g, "Store", Made)
    monkeypatch.setattr(g, "settings", lambda: cfg)
    monkeypatch.setitem(g.PLAN, "early", (("2019-11-01", "2019-12-20"), None))
    go = ["--real", "--release", str(rel)]
    with pytest.raises(SystemExit, match="no figure was computed"):  # another table than the plan's
        g.main(go)
    assert not list(notes.iterdir())
    monkeypatch.setitem(g.PLAN, "counts", ({"members ever": 18}, None))
    g.main(go)
    res = json.loads((notes / f"{g.RESULT}.json").read_text())
    X = g.case_table(Made(), cfg)["cases"]
    by_hand = (X["dir"] * (X.r - 1.2 * X.q)).groupby(X.date).mean().mean()
    assert res["rule"]["all days"]["main"]["value"] == pytest.approx(by_hand)
    n = len(trials.read_text().splitlines())
    assert n == 7 + len(res["described"])
    with pytest.raises(SystemExit, match="has been made"):
        g.main(go)
    assert len(trials.read_text().splitlines()) == n


def test_blind_and_real_do_not_mix(tmp_path):
    for args in ([], ["--blind", "1"], ["--blind", "1", "--out", str(g.NOTES)], ["--real"], ["--real", "--blind", "1"]):
        with pytest.raises(SystemExit):
            g.main(args)


def test_settings_stay_before_2022(tmp_path):
    p = tmp_path / "s.yaml"
    p.write_text(g.SETTINGS.read_text().replace("end: 2021-12-31", "end: 2022-01-31"))
    with pytest.raises(SystemExit):
        g.settings(p)
