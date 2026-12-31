# ruff: noqa: E501
"""Tests of the look of crypto-r09 on made-up prices: python -m pytest scripts/research/center/crypto/test_r09_look.py"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r09_look as lk  # noqa: E402

Z = pd.Timestamp("2022-05-10 08:00")
COLLECT, RUSH = (-5, 1), (1, 15)


def bars(give_back: float, rate: float = -0.008, drift: float = 0.0, noise: float = 0.0, seed: int = 0, stamp=Z) -> pd.DataFrame:
    """Minutes from three hours before to three after. The price falls by give_back x |rate| in the first second after the stamp."""
    at = pd.date_range(stamp - pd.Timedelta("3h"), stamp + pd.Timedelta("4h"), freq="1min")
    rng = np.random.default_rng(seed)
    step = drift / 1e4 + noise / 1e4 * rng.standard_normal(len(at))
    close = 100 * np.exp(np.cumsum(step))
    close[at >= stamp] *= 1 + give_back * rate
    first = np.r_[100.0, close[:-1]]
    first[at == stamp] = close[at == stamp]
    b = pd.DataFrame({"open": first, "low": np.minimum(first, close), "close": close, "coins": 10.0}, index=at)
    return b.assign(quote=b.coins * (b.open + b.close) / 2)


def one(b, stamps=None, form=COLLECT, how="open"):
    stamps = pd.Series({Z: -0.008}) if stamps is None else stamps
    return lk.trade(lk.clean(b), stamps, Z, form, how)


@pytest.mark.parametrize("share,left", [(1.0, 0.0), (2 / 3, 80 / 3), (0.0, 80.0)])
def test_planted_give_back(share, left):
    r = one(bars(share))
    assert r["pay"] == pytest.approx(80, abs=0.01)
    assert r["move"] + r["pay"] == pytest.approx(left, abs=0.01)


def test_after_the_rush_gets_no_payment_and_sees_no_fall():
    r = one(bars(1.0), form=RUSH)
    assert r["pay"] == 0 and r["move"] == pytest.approx(0, abs=1e-6)


@pytest.mark.parametrize("wrong", [-6, 1, 2])
def test_payment_at_a_wrong_minute_is_caught(wrong):
    """A stamp outside the holding time, or too near its ends, pays nothing: the result shows the whole fall."""
    r = one(bars(1.0), pd.Series({Z + wrong * lk.MIN: -0.008}))
    assert r["pay"] == 0 and r["move"] == pytest.approx(-80, abs=0.01)


def test_payment_uses_the_price_before_the_fall():
    """At a give-back of 3% the value at the stamp is the one before it, not after."""
    b = bars(1.0, rate=-0.03)
    assert one(b, pd.Series({Z: -0.03}))["pay"] == pytest.approx(300, abs=1e-6)
    b.loc[b.index < Z - 2 * lk.MIN, ["open", "close", "low"]] /= 1.1
    assert one(b, pd.Series({Z: -0.03}))["pay"] == pytest.approx(330, abs=1e-6)


def test_hourly_payment_books_only_the_stamp_inside():
    stamps = pd.Series({Z + h * pd.Timedelta("1h"): -0.002 * (h + 3) for h in range(-2, 3)})
    assert one(bars(0.0), stamps)["pay"] == pytest.approx(60, abs=1e-6)
    assert one(bars(0.0), stamps, RUSH)["pay"] == 0
    assert lk.trade(lk.clean(bars(0.0)), stamps, Z, (-65, 1), "open")["pay"] == pytest.approx(100, abs=1e-6)


def test_contract_that_ends():
    b = bars(1.0)
    gone = b[b.index < Z]                                     # nothing after the stamp: the last price before
    r = one(gone)
    assert r["late"] and r["move"] == pytest.approx(0, abs=1e-6)
    hole = b[(b.index < Z) | (b.index >= Z + 7 * lk.MIN)]     # first trade again after seven minutes
    r = one(hole)
    assert r["late"] and r["move"] == pytest.approx(-80, abs=0.01)
    far = b[(b.index < Z) | (b.index > Z + 70 * lk.MIN)]      # later than an hour: the last price before
    assert one(far)["move"] == pytest.approx(0, abs=1e-6)
    assert one(b[b.index != Z - 5 * lk.MIN]) is None          # no trade in the entry minute


def test_mean_price_is_dollars_over_coins():
    b = bars(0.0)
    b.loc[Z - 5 * lk.MIN, "quote"] = 10 * 101.0
    assert one(b, how="mean")["pay"] == pytest.approx(80 * 100 / 101, abs=1e-6)


def test_minutes_without_a_trade_are_no_price():
    b = bars(0.0)
    b.loc[Z + lk.MIN, ["quote", "coins"]] = 0
    assert one(b)["late"]


def test_errors_by_hand():
    e = lk.errors(np.array([1.0, 2.0, 3.0, 6.0]), np.array([1, 1, 2, 2]), np.array(["a", "b", "a", "a"]))
    # about the mean: -2, -1, 0, 3; days -3, 3; contracts a 1, b -1; cells -2, -1, 3
    assert e["day"] == pytest.approx(18**0.5 / 4) and e["contract"] == pytest.approx(2**0.5 / 4)
    assert e["both"] == pytest.approx(6**0.5 / 4) and e["largest"] == e["day"]


def test_cost():
    h = pd.Series([4.0, np.nan])
    assert lk.costs(h, COLLECT).tolist() == pytest.approx([10 + 4 * 0.53 * 2.0 + 0.6, 10 + 10 * 2.0 + 0.6])
    assert lk.costs(h, RUSH, False).tolist() == pytest.approx([10 + 4 * 1.96 + 0.6, 10 + 10 * 1.96 + 0.6])


def test_largest_loss_and_best_share():
    assert lk.largest_loss(np.array([1000.0, -5000.0, 2000.0])) == pytest.approx(0.1 / 1.02)
    net, by = np.array([5.0, 1.0, 1.0, 3.0]), np.array([1, 2, 3, 1])
    assert lk.best_share(net, by, 1) == pytest.approx(0.8) and lk.best_share(-net, by, 1) == np.inf


def table(net: float, n: int = 1500, scatter: float = 60.0, beside: float = 0.0, seed: int = 1) -> pd.DataFrame:
    """A made-up list with a known gain after a cost of 15 bp."""
    rng = np.random.default_rng(seed)
    stamp = pd.Timestamp("2021-01-01") + pd.to_timedelta(rng.integers(0, 3 * 1095, n) * 8, unit="h")
    t = pd.DataFrame({"plain": rng.integers(0, 150, n).astype(str), "stamp": stamp, "hours": 8, "rate": -0.008, "e15": -0.009, "e135": -0.009, "rank": 0, "hs": 3.0})
    t["date"] = t.stamp.dt.normalize()
    for f in lk.CFG["forms"]:
        pay = 80.0 if f == "collect" else 0.0
        for how in ("open", "mean"):
            t[f"{f}_{how}_gross"] = net + 15 + scatter * rng.standard_normal(n)
            t[f"{f}_{how}_move"], t[f"{f}_{how}_pay"] = t[f"{f}_{how}_gross"] - pay, pay
            t[f"{f}_{how}_late"], t[f"{f}_{how}_low"] = 0.0, -50.0
        t[f"{f}_cost"], t[f"{f}_cost19"] = 15.0, 19.0
        t[f"{f}_no_file"] = 0.0
        for w in ("open_b-2", "open_b2", "mean_b-2", "mean_b2", "open_calm"):
            t[f"{f}_{w}"] = beside + 30 * rng.standard_normal(n)
    return t


def test_verdicts():
    f, ok = lk.rules(table(40), "collect")
    assert all(ok.values()) and lk.words(f, ok, "collect").startswith("PASSED")
    f, ok = lk.rules(table(-15), "collect")
    assert not ok[1] and not ok[2] and "gives back too much" in lk.words(f, ok, "collect")
    f, ok = lk.rules(table(-3, scatter=900), "collect")
    assert "not excluded" in lk.words(f, ok, "collect") or "rule" in lk.words(f, ok, "collect")
    f, ok = lk.rules(table(10), "collect")
    assert ok[1] and not ok[2] and "by rule 2" in lk.words(f, ok, "collect")
    f, ok = lk.rules(table(40, beside=50), "after_rush")       # a drift that is there without a payment
    assert not ok[3] and ok[1]


def test_one_bad_window_is_enough():
    for w in ("b-2", "b2"):
        t = table(40)
        t[f"collect_open_{w}"] += 40
        assert not lk.rules(t, "collect")[1][3]
    t = table(40)
    t.loc[t.index % 2 == 0, "e135"] = -0.001                   # not chosen early: only the others count
    t.loc[t.index % 2 == 1, "collect_open_b-2"] += 40
    f, ok = lk.rules(t, "collect")
    assert not ok[3] and f["lead"]["chosen"]["n"] == 750 and f["lead"]["before"]["lead"] > 27.5


def test_range_covers_and_ratio():
    t = table(20)
    lo, hi = lk.wider((t.collect_open_gross - 15).to_numpy(), np.ones(len(t)), t)
    assert lo < 20 < hi and hi - lo < 12
    a, p = -(t.collect_open_move).to_numpy(), t.collect_open_pay.to_numpy()
    assert a.sum() / p.sum() == pytest.approx(45 / 80, abs=0.05)


def test_the_lock():
    with pytest.raises(PermissionError):
        lk.read_bars(Path("BTCUSDT-1m-2024-01-01.zip"))


def test_report_runs():
    out = []
    lk.report(table(20), out.append)
    assert "SHARE OF THE PAYMENT" in out[0] and "SHARE OF THE PAYMENT" in out[1] and sum("===" in x for x in out) == 2


def test_rule_1_needs_all_four():
    good = table(40)
    assert lk.rules(good, "collect")[1][1]
    low = good.assign(collect_open_gross=good.collect_open_gross - 37)                # 3 bp
    assert not lk.rules(low, "collect")[1][1]
    low = good.assign(collect_mean_gross=good.collect_mean_gross - 37)                # only the mean price is too dear
    assert not lk.rules(low, "collect")[1][1] and lk.rules(low, "collect")[1][2]
    for how in ("open", "mean"):                                                      # over 5 bp, but t under 2
        wild = table(0)
        noise = 1200 * np.random.default_rng(3).standard_normal(len(wild))
        wild[f"collect_{how}_gross"] = 15 + 20 + noise - noise.mean()
        wild[f"collect_{'mean' if how == 'open' else 'open'}_gross"] = good[f"collect_{'mean' if how == 'open' else 'open'}_gross"]
        f, ok = lk.rules(wild, "collect")
        assert not ok[1] and f["net"] > 5 and f["net_mean_price"] > 5 and min(f["t"], f["t_mean_price"]) < 2


def test_even_gain_by_hand():
    """Four days, one case each, results 10, -2, 8, 4: the middle over all sixteen sign draws, one best day."""
    x = pd.DataFrame({"date": [1, 2, 3, 4] * 1, "plain": list("abcd")})
    net = np.array([10.0, -2.0, 8.0, 4.0])
    want = []
    for m in range(16):
        v = (net - 5) * np.array([1 if m >> i & 1 else -1 for i in range(4)]) + 5
        top = {10: v.sum(), 5: v.sum()}
        want.append(top[10] / v.sum())
    assert lk.even_share(net, x) == (pytest.approx(np.median(want)), pytest.approx(np.median(want)))
    t = table(10, scatter=200)
    f, _ = lk.rules(t, "collect")
    assert f["even_days"] > 0.3                                                       # scatter alone makes ten days weigh


def test_rule_4_one_bad_year():
    for year in (2022, 2023):
        t = table(60)
        t.loc[t.stamp.dt.year == year, "collect_open_gross"] -= 70
        f, ok = lk.rules(t, "collect")
        assert not ok[4] and ok[2] and f["years"][year] < 0
    t = table(60)
    t.loc[t.stamp.dt.year == 2021, "collect_open_gross"] -= 70                        # 2021 is not asked
    assert lk.rules(t, "collect")[1][4]


def test_rule_5_few_days_or_few_contracts():
    t = table(5, scatter=5)
    best = t.date.isin(sorted(t.date.unique())[:10])
    t.loc[best, "collect_open_gross"] += 1500
    f, ok = lk.rules(t, "collect")
    assert not ok[5] and f["best_days"] > 0.5 > f["best_contracts"] and f["even_days"] > 0.09
    t = table(5, scatter=5)
    t.loc[t.plain.isin(["1", "2", "3", "4", "5"]), "collect_open_gross"] += 400
    f, ok = lk.rules(t, "collect")
    assert not ok[5] and f["best_contracts"] > 0.5 > f["best_days"]


def test_rule_6_and_the_order_of_cases():
    t = table(60, scatter=5).sort_values("stamp").reset_index(drop=True)
    t.loc[400:404, "collect_open_gross"] = -9000                                      # five in a row: 90 of the account's 100
    f, ok = lk.rules(t.sample(frac=1, random_state=0), "collect")
    assert not ok[6] and f["loss"] > 0.5
    t = table(60, scatter=5).sort_values("stamp").reset_index(drop=True)
    t.loc[[400, 401], "collect_open_gross"] = -9000
    assert lk.rules(t, "collect")[1][6]


def test_words_know_the_form_and_the_head_decides():
    f, ok = lk.rules(table(-15), "after_rush")
    assert "after the rush" in lk.words(f, ok, "after_rush") and "gives back" not in lk.words(f, ok, "after_rush")
    f = {"net": 25.0, "range": (10.0, 40.0)}
    fine = dict.fromkeys(range(1, 7), True)
    assert "head decides" in lk.words(f, fine | {5: False}, "collect") and "head decides" in lk.words(f, fine | {4: False, 5: False}, "collect")
    assert "head decides" not in lk.words(f, fine | {2: False, 5: False}, "collect")


def test_window_beside_with_a_payment_inside_is_dropped():
    b, there = lk.clean(bars(0.0)), {Z.normalize()}
    at = Z + 2 * pd.Timedelta("1h")
    assert np.isfinite(lk.beside(b, there, pd.Series({Z: -0.008}), at, COLLECT, "open"))
    paid = pd.Series({Z: -0.008, at: -0.002})
    assert np.isnan(lk.beside(b, there, paid, at, COLLECT, "open")) and np.isfinite(lk.beside(b, there, paid, at, RUSH, "open"))
    assert np.isnan(lk.beside(b, set(), pd.Series({Z: -0.008}), at, COLLECT, "open"))


def test_release(tmp_path, monkeypatch):
    def git(*a):
        return lk.subprocess.run(["git", "-C", str(tmp_path), "-c", "user.name=x", "-c", "user.email=x@x", *a], check=True, capture_output=True, text=True).stdout.strip()

    monkeypatch.setattr(lk, "ROOT", tmp_path)
    monkeypatch.setattr(lk, "FROZEN", ["a.txt"])
    git("init", "-q")
    (tmp_path / "a.txt").write_text("one")
    git("add", "."), git("commit", "-qm", "1")
    first = git("rev-parse", "HEAD")
    assert lk.frozen(first[:10]) == first
    (tmp_path / "a.txt").write_text("two")
    with pytest.raises(SystemExit):
        lk.frozen(first)
    git("commit", "-qam", "2")                       # committed, but not what was released
    with pytest.raises(SystemExit):
        lk.frozen(first)
    with pytest.raises(SystemExit):
        lk.frozen("0123456789")
    with pytest.raises(SystemExit):
        lk.frozen("HEAD")
    for name in ("note.txt", "look.parquet"):        # either of the two is enough
        lk.once(tmp_path / "note.txt", tmp_path / "look.parquet")
        (tmp_path / name).write_text("x")
        with pytest.raises(SystemExit):
            lk.once(tmp_path / "note.txt", tmp_path / "look.parquet")
        (tmp_path / name).unlink()


def test_share_given_back_takes_the_drift_off():
    """Move -45, payment 80; beside, the price falls by 20 before and by 10 after without a payment: 45/80 and 30/80."""
    t = table(20, scatter=0)
    t["collect_open_b-2"], t["collect_open_b2"] = -20.0, -10.0
    out = []
    lk.give_back(t, out.append)
    assert "56%" in out[0] and "38%" in out[1]


def test_day_of_dollars_ends_fifteen_minutes_ahead(tmp_path, monkeypatch):
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path))
    import r09_scatter as s

    monkeypatch.setattr(s, "DEV", tmp_path)
    (tmp_path / "um_5").mkdir()
    (tmp_path / "um_5/done.json").write_text('{"names": ["A/A/0"]}')
    q = np.zeros((1, 2000))
    p = 1200                                          # the bar p - 1 ends at the stamp
    q[0, p - 292], q[0, p - 291], q[0, p - 4], q[0, p - 3] = 1, 10, 100, 1000
    np.save(tmp_path / "um_5/quote.npy", q)
    k = pd.DataFrame({"plain": ["A", "B"], "stamp": pd.Timestamp("2020-01-01") + p * pd.Timedelta("5min")})
    assert lk.day_dollars(k).tolist() == [110.0, 0.0]


def test_whole_way_two_contracts_at_midnight(monkeypatch):
    """Two contracts with prices, rates and falls of their own, stamps at 00:00. A gives back half, B all. One day of B has no file."""
    zeros = list(pd.date_range("2022-03-02", periods=20, freq="1D"))
    at = pd.date_range("2022-02-28", "2022-03-24", freq="1min", inclusive="left")
    rate, fall, start = {"A": -0.008, "B": -0.02}, {"A": 0.004, "B": 0.02}, {"A": 100.0, "B": 3.0}
    data = {}
    for c in "AB":
        close = np.full(len(at), start[c])
        for z in zeros:
            close[at >= z] *= 1 - fall[c]
        first = np.r_[start[c], close[:-1]]
        first[np.isin(at, zeros)] = close[np.isin(at, zeros)]
        data[c] = pd.DataFrame({"open": first, "low": np.minimum(first, close), "close": close, "coins": 1.0, "quote": (first + close) / 2}, index=at)
    data["B"] = data["B"][data["B"].index.normalize() != zeros[4]]
    k = pd.DataFrame([{"plain": s, "stamp": z, "hours": 8, "rate": rate[s], "e15": rate[s], "e135": rate[s], "rank": 0, "hs": 4.0, "date": z.normalize()} for z in zeros for s in "AB"])
    asked = []

    def bars_of(sym, d):
        asked.extend(d)
        return data[sym][data[sym].index.normalize().isin(set(d))]

    monkeypatch.setattr(lk, "bars_of", bars_of)
    monkeypatch.setattr(lk.pd, "read_parquet", lambda *a, **q: k[["plain", "stamp", "rate"]])
    monkeypatch.setattr(lk.pd, "read_csv", lambda *a, **q: pd.DataFrame({"plain": ["A"], "event": [zeros[9]], "stamp": [zeros[9]]}))
    monkeypatch.setenv("QUANTDESK_STORE", "/nowhere")
    m = lk.moves(k)
    a, b = m[m.plain == "A"], m[m.plain == "B"]
    assert a.collect_open_gross.to_numpy() == pytest.approx(40, abs=1e-6) and a.collect_open_pay.to_numpy() == pytest.approx(80, abs=1e-6)
    gone = b.stamp.isin([zeros[4], zeros[5]])            # the stamp of that day, and the next one, bought that evening
    assert b.collect_open_gross[~gone].to_numpy() == pytest.approx(0, abs=1e-6) and b.collect_open_pay[~gone].to_numpy() == pytest.approx(200, abs=1e-6)
    assert b.collect_open_gross[gone].isna().all() and b.collect_no_file.sum() == 2 and b.after_rush_no_file.sum() == 1      # no file is no contract that ended
    for w in ("b-2", "b2"):
        assert a[f"collect_open_{w}"].to_numpy() == pytest.approx(0, abs=1e-6)
    assert zeros[0] - pd.Timedelta("1D") in asked                                        # the evening before


def test_whole_way_from_files_to_result(monkeypatch):
    """Planted: every payment is given back by half; the look must say so. Two contracts, stamps every 8 hours."""
    days = pd.date_range("2022-03-01", periods=30, freq="1D")
    at = pd.date_range(days[0] - pd.Timedelta("1D"), days[-1] + pd.Timedelta("2D"), freq="1min")
    zeros = [d + pd.Timedelta("8h") for d in days]
    close = np.full(len(at), 100.0)
    for z in zeros:
        close[at >= z] *= 1 - 0.004
    first = np.r_[100.0, close[:-1]]
    first[np.isin(at, zeros)] = close[np.isin(at, zeros)]
    b = pd.DataFrame({"open": first, "low": np.minimum(first, close), "close": close, "coins": 1.0, "quote": (first + close) / 2}, index=at)
    k = pd.DataFrame([{"plain": s, "stamp": z, "hours": 8, "rate": -0.008, "e15": -0.0081, "e135": -0.007, "rank": 0, "hs": 4.0, "date": z.normalize()} for z in zeros for s in ("A", "B")])
    monkeypatch.setattr(lk, "bars_of", lambda sym, d: b[b.index.normalize().isin(set(d))])
    monkeypatch.setattr(lk.pd, "read_parquet", lambda *a, **q: k[["plain", "stamp", "rate"]])
    monkeypatch.setattr(lk.pd, "read_csv", lambda *a, **q: pd.DataFrame({"plain": ["A"], "event": [zeros[9]], "stamp": [zeros[9] - pd.Timedelta("4h") - pd.Timedelta("5D")]}))
    monkeypatch.setenv("QUANTDESK_STORE", "/nowhere")
    m = lk.moves(k)
    assert m.collect_open_gross.to_numpy() == pytest.approx(40, abs=1e-6)
    assert m.after_rush_open_gross.to_numpy() == pytest.approx(0, abs=1e-6)
    assert m["collect_open_b-2"].to_numpy() == pytest.approx(0, abs=1e-6) and m.collect_open_calm.notna().sum() == 1
