"""Sheets 6 and 12 on made-up data: planted effects, look-ahead traps, money by hand."""

import numpy as np
import pandas as pd
import pytest
import r10_minutes as k

US = pd.bdate_range("2016-01-04", "2021-12-31")


def no_bill():
    return pd.Series(0.0, US)


# ------------------------------------------------------------------------------------ card 6
MINUTES = np.arange(570, 960)


def bars(low_at=600, level=0.89, after=None, minutes=MINUTES, prev=100.0):
    """100 until the minute `low_at`, there down to `level` and flat, the last close `after`."""
    close = np.where(minutes < low_at, prev, prev * level)
    open_ = np.where(minutes <= low_at, prev, prev * level)
    low = np.minimum(open_, close)
    if after is not None:
        close = close.copy()
        close[-1] = after
    return minutes, open_, low, close


def item(day, label, bars_, end=960, prev=100.0):
    return dict(day=day, label=label, prev=prev, ref=prev, plain=prev, end=end, bars=bars_)


def flat_spy(days):
    return {d: (MINUTES, np.full(390, 300.0), np.full(390, 300.0)) for d in days}


def ban_world(effect, seed=2):
    """A day a week: two shares that reach 10% down and two that stop at 9.5%."""
    rng = np.random.default_rng(seed)
    days = US[US >= "2017-01-01"][::5]
    items = []
    for d in days:
        for n in range(4):
            level, gain = (0.89, effect) if n < 2 else (0.905, 0.0)
            out = 100 * level * (1 + gain + rng.normal(0, 0.02))
            items.append(item(d, f"S{n}", bars(level=level, after=out)))
    return items, flat_spy(days)


def test_ban_a_planted_recovery_passes_and_noise_does_not():
    good = k.look_ban(*ban_world(0.03), no_bill())
    assert good["tested"]["passed"] and good["tested"]["hurts"] > 0.005
    assert good["beside"]["stopped_between_9_and_10"]["cases"] == good["beside"]["cases"]
    assert not k.look_ban(*ban_world(0.0), no_bill())["tested"]["passed"]


def test_ban_later_bars_do_not_move_the_signal_and_the_fill_is_two_minutes_on():
    d = US[300]
    base = item(d, "A", bars(level=0.89))
    m, open_, low, close = (x.copy() for x in base["bars"])
    later = m > 602
    open_[later], low[later], close[later] = 50.0, 40.0, 140.0
    changed = item(d, "A", (m, open_, low, close))
    a, b = (k.ban_cases([x], flat_spy([d]))[0] for x in (base, changed))
    cols = ["group", "minute", "entry"]
    pd.testing.assert_frame_equal(a[cols], b[cols])
    assert a.minute.tolist() == [602, 602]
    # a further fall between the signal and the order earns nothing
    drop = bars(level=0.89)
    drop[1][31:] = drop[3][31:] = drop[2][31:] = 80.0
    cases = k.ban_cases([item(d, "A", drop)], flat_spy([d]))[0]
    assert k.ban_gains(cases, 0.0)[0].tolist() == [0.0, 0.0]


def test_ban_costs_by_hand_and_spy_over_the_same_minutes():
    d = US[300]
    spy = {d: (MINUTES, np.full(390, 300.0), np.r_[np.full(389, 300.0), 303.0])}
    cases = k.ban_cases([item(d, "A", bars(level=0.89))], spy)[0]
    own, rel = k.ban_gains(cases)
    assert own == pytest.approx([-25.7e-4] * 2) and rel == pytest.approx([-25.7e-4 - 0.01] * 2)


def test_ban_late_pause_early_close_and_the_daily_check():
    short = np.arange(570, 780)
    assert k.first_touch(*bars(775, minutes=short), 100.0, 0.9, 780)[0] == 777
    assert k.first_touch(*bars(776, minutes=short), 100.0, 0.9, 780) == "signal too late"
    paused = MINUTES[(MINUTES <= 600) | (MINUTES >= 630)]
    assert k.first_touch(*bars(minutes=paused), 100.0, 0.9, 960)[0] == 630
    assert k.first_touch(*bars(level=0.905), 100.0, 0.9, 960) is None
    assert k.first_touch(*bars(level=0.905), 100.0, 0.91, 960)[0] == 602
    d = US[300]
    split = item(d, "A", bars()) | {"ref": 50.0, "plain": 50.0}
    paid = item(d, "B", bars()) | {"ref": 90.0}
    cases, why = k.ban_cases([split, paid], flat_spy([d]))
    assert cases.empty
    assert why["daily file disagrees (split)"] == 1 and why["distribution above 2%"] == 1


def test_ban_daily_candidates_use_the_past_and_the_share_units_of_the_day():
    days = pd.bdate_range("2017-01-02", periods=30)
    d = pd.DataFrame(
        dict(ticker="X", date=days.date, low=20.0, close=20.0, volume=1e6, closeunadj=20.0)
    )
    d["closeadj"] = d.close
    d.loc[25, "low"] = 18.0
    out = k.daily_candidates(d)
    assert out.day.tolist() == [days[25]] and out.ref.iloc[0] == 20.0
    later = d.copy()
    later.loc[26:, ["close", "volume", "closeunadj", "closeadj"]] = 1.0
    assert k.daily_candidates(later).iloc[0].equals(out.iloc[0])
    split = d.copy()
    split.loc[:24, "closeunadj"] = 40.0  # two for one on day 25: the close before is 20 new shares
    assert k.daily_candidates(split).ref.iloc[0] == 20.0
    special = d.copy()
    special.loc[:24, "closeadj"] = 18.0  # a tenth paid out on day 25
    got = k.daily_candidates(special).iloc[0]
    assert got.ref == pytest.approx(18.0) and got.plain == 20.0
    assert k.daily_candidates(d.assign(volume=1e5)).empty
    five = d.assign(low=d.low / 5, close=d.close / 5, closeunadj=4.0, closeadj=d.closeadj / 5)
    assert k.daily_candidates(five.assign(volume=1e7)).empty


def test_ban_labels_include_an_earlier_company():
    have = {"AB", "AB@2019", "CD"}
    assert k.bar_labels(["AB", "ZZ", "CD"], have) == ["AB", "AB@2019", "CD"]


# ----------------------------------------------------------------------------------- card 12
FUNDS = [f"F{i:02d}" for i in range(12)]
REGION = dict(zip(FUNDS, ["asia", "europe", "america"] * 4, strict=True))


def home_world(effect, seed=4, noise=0.004):
    """Every fund has its own home holidays every few weeks. On them SPY has jumped and so has
    the fund; in the night after, the fund falls by `effect`."""
    rng = np.random.default_rng(seed)
    n = len(US)
    home, hit = {}, {}
    for f, fund in enumerate(FUNDS):
        rows = np.arange(300 + 13 * (f // 4), n - 5, 40)  # three groups with their own days
        home[fund] = US.delete(rows)  # shut at home on `rows`, the days of the cases
        hit[fund] = rows
    m = dict(us=US, home=home, region=REGION, px={}, cum={}, half={}, dollars={})
    m["adj_close"], m["adj_open"] = {}, {}
    for t in [*FUNDS, "SPY"]:
        level = 100 * np.cumprod(1 + rng.normal(0, 0.002, n))
        px = {k_: level.copy() for k_ in ("mclose", "p1130", "pcut")}
        m["cum"][t] = np.ones(n)
        m["adj_close"][t] = np.full(n, 100.0)
        m["adj_open"][t] = 100 * (1 + rng.normal(0, noise, n))
        m["dollars"][t] = np.full(n, 5e7)
        for y in range(2016, 2022):
            m["half"][t, y] = 0.7
        m["px"][t] = px
    for fund in FUNDS:
        for i in hit[fund]:
            m["px"][fund]["pcut"][i] *= 1.05
            m["adj_open"][fund][i + 1] *= 1 - effect
    for i in np.unique(np.concatenate(list(hit.values()))):
        m["px"]["SPY"]["pcut"][i] *= 1.05
    return m, hit


def test_home_a_planted_fall_passes_and_noise_does_not():
    good = k.look_home(home_world(0.015)[0], no_bill())
    assert good["tested"]["passed"] and good["tested"]["hurts"] > 0.005
    assert (
        good["tested"]["periods"] == 60 and good["beside"]["sold"] > 0.9 * good["beside"]["cases"]
    )
    assert not k.look_home(home_world(0.0)[0], no_bill())["tested"]["passed"]


def test_home_signals_do_not_use_anything_after_1540():
    m, hit = home_world(0.0)
    i = int(hit["F00"][10])
    days = {"F00": [(i, US[i])], "F01": [(i, US[i - 1])], "F02": [(i, US[i - 2])]}
    a, _ = k.home_signals(m, days)
    assert len(a)
    for t in m["px"]:
        px = m["px"][t]
        px["mclose"][i:] *= 0.5
        px["p1130"][i + 1 :] *= 2.0
        px["pcut"][i + 1 :] *= 3.0
        m["adj_close"][t][i:] *= 7.0
        m["adj_open"][t][i:] *= 0.3
    pd.testing.assert_frame_equal(a, k.home_signals(m, days)[0])


def test_home_the_move_between_1540_and_the_close_earns_nothing():
    m, _ = home_world(0.0, noise=0.0)
    i = 400
    m["adj_close"]["F00"][i] = 105.0  # up after the signal
    m["adj_open"]["F00"][i + 1] = 105.0
    t = pd.DataFrame([dict(fund="F00", i=i, x=i + 1, side=-1, cost=0.0, loan=0.0)])
    assert k.home_gains(m, t, no_bill())[1].tolist() == [0.0]


def test_home_costs_loan_and_bill_by_hand():
    m, _ = home_world(0.0, noise=0.0)
    i = int(np.flatnonzero(US.day_of_week == 4)[60])  # a Friday: three nights of loan
    for t, price, usd, half in (("F00", 10.0, 5e6, 2.0), ("F01", 100.0, 2e8, 3.0)):
        m["px"][t]["pcut"][i] = price
        m["dollars"][t][i] = usd
        m["half"][t, US[i].year] = half
    signals = pd.DataFrame(dict(fund=["F00", "F01", "F02"], i=i, side=[-1, -1, 1]))
    m["px"]["F02"]["pcut"][i] = 100.0
    t, _ = k.home_cases(m, signals)
    assert t.cost.tolist() == pytest.approx([5e-4, 3e-4, 2.1e-4])
    assert t.loan.tolist() == pytest.approx([0.035 * 3 / 365, 0.01 * 3 / 365, 0.0])
    assert t.dear.tolist() == [8e-4, 5e-4, 5e-4]
    bill = pd.Series(1e-4, US)
    own, rel = k.home_gains(m, t, bill)
    short = -2 * 5e-4 - 0.035 * 3 / 365
    assert own[0] == pytest.approx(short) and rel[0] == pytest.approx(short - 1e-4)
    long_ = -2 * 2.1e-4 - 1e-4
    assert own[2] == pytest.approx(long_) and rel[2] == pytest.approx(long_)


def test_home_ten_places_a_night():
    m, _ = home_world(0.0)
    signals = pd.DataFrame(dict(fund=FUNDS, i=400, side=1))
    t, why = k.home_cases(m, signals)
    assert len(t) == 10 and why["places refused"] == 2


def test_home_closed_days_and_ordinary_days():
    us = pd.bdate_range("2019-01-01", "2019-03-29")
    home = us.delete([10, 11])  # Tuesday 15 and Wednesday 16 January shut
    cases, lost = k.closed_cases(home, us)
    assert lost == 0 and cases == [(11, us[9])]  # the last US session before the reopening
    ordinary = [d for _, d in k.ordinary_days(home, us)]
    assert us[9] not in ordinary and us[12] in ordinary and us[10] not in ordinary
    assert k.closed_cases(us.delete(slice(5, 30)), us) == ([], 0)  # a hole in the data
    both = us.delete(10)
    cases, lost = k.closed_cases(both, us.delete(10))  # shut on both sides: the day itself
    assert cases == [(9, us[9])] and lost == 0


def test_home_start_of_the_move_by_region():
    us = pd.bdate_range("2019-01-01", periods=20)
    p = np.ones(20)
    assert k.start_of("asia", 11, us[9], us, p) == ("close", 8)
    assert k.start_of("europe", 11, us[9], us, p) == ("1130", 9)
    assert k.start_of("america", 11, us[9], us, p) == ("close", 9)
    assert k.start_of("america", 9, us[9], us, p) == ("close", 8)  # the day itself
    assert k.start_of("europe", 9, us[9], us, p) == ("1130", 9)
    p[9] = np.nan
    assert k.start_of("europe", 11, us[9], us, p) == ("close", 8)
    holiday = us.delete(9)
    assert k.start_of("europe", 10, us[9], holiday, p) == ("close", 8)


def test_home_split_inside_the_window_and_the_threshold_needs_250_sessions():
    px = dict(mclose=np.r_[100.0, 0, 0], p1130=np.zeros(3), pcut=np.r_[0, 0, 51.0])
    cum = np.r_[1.0, 2.0, 2.0]  # two for one after the first session
    assert k.move(px, cum, "close", 0, 2) == pytest.approx(0.02)
    flat = dict(mclose=np.ones(300), p1130=np.ones(300), pcut=np.ones(300))
    assert k.spy_rank(flat, np.ones(300), "close", 249, 250) is None
    assert k.spy_rank(flat, np.ones(300), "close", 250, 251) == (0.0, 0.0)


def test_session_prices_at_1130_and_20_minutes_before_the_end():
    days = pd.to_datetime(["2019-07-02", "2019-07-03"])
    sessions = pd.DataFrame(
        dict(close=days + pd.to_timedelta(["16h", "13h"])), index=pd.Index(days, name="date")
    )
    stamps = ["11:29", "11:30", "12:39", "12:40", "15:39", "15:40", "15:59"]
    ts = [days[0] + pd.Timedelta(f"{s}:00") for s in stamps]
    ts += [days[1] + pd.Timedelta(f"{s}:00") for s in stamps[:4]]
    b = pd.DataFrame(dict(close=np.arange(1.0, 12.0)), index=pd.DatetimeIndex(ts))
    got = k.session_prices(b, sessions)
    assert got.p1130.tolist() == [1.0, 8.0]
    assert got.pcut.tolist() == [5.0, 10.0]
    assert got.mclose.tolist() == [7.0, 11.0]


def test_counts_need_no_gain(monkeypatch):
    m, _ = home_world(0.01)
    items, spy = ban_world(0.01)
    monkeypatch.setattr(k, "home_gains", None)
    monkeypatch.setattr(k, "ban_gains", None)
    assert k.count_home(m)["months with a position"] >= 12
    assert k.count_ban(items, spy)["months with a position"] == 60


def test_the_run_reaches_the_record(monkeypatch, tmp_path):
    (tmp_path / "trials.csv").write_text("round,idea,purpose\n")
    monkeypatch.setattr(k.c, "SHEETS", tmp_path / "sheets.md")
    monkeypatch.setattr(k.c, "TRIALS", tmp_path / "trials.csv")
    monkeypatch.setattr(k.c, "release", lambda *a: "abc")
    monkeypatch.setattr(k.c, "bill_days", lambda days: pd.Series(1e-5, days))
    monkeypatch.setattr(k, "us_sessions", lambda: pd.DataFrame(index=US))
    items, spy = ban_world(0.03)
    monkeypatch.setattr(k, "load_ban", lambda: (items, spy, {}))
    monkeypatch.setattr(k, "load_home", lambda: (home_world(0.015)[0], {}))
    for card in k.CARDS:
        k.main([card, "--run"])
    looks = (tmp_path / "models-r10_looks.jsonl").read_text().splitlines()
    assert len(looks) == 2 and all('"passed": true' in x for x in looks)
