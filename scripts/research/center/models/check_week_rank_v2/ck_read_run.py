"""The forms of the read with the second person's engine, and the word, from given picks.

python ck_read_run.py <picks file in the scratch folder> <label> [forms]
"""

import json
import sys
from math import erf, sqrt

import numpy as np
import pandas as pd
from ck_engine import Book, Data, Rules
from ck_read_common import ROOT, SCRATCH, joined

FORMS = {
    "stakes": Rules(),
    "at 10 bp": Rules(fee=0.001),
    "stress": Rules(maintenance=0.10),
    "cap": Rules(cap=0.04),
    "dearer way": Rules(netted=False),
}
FIRST, LAST = pd.Timestamp("2025-01-08"), pd.Timestamp("2026-11-30")
TWO = [pd.Timestamp("2025-10-10"), pd.Timestamp("2025-10-11")]
CHECK = ROOT / "docs/research/next-level/results/ml_coin_week_rank_v2/check/result.json"


def data_and_times():
    j = joined()
    um = j.filled()
    mark = pd.DataFrame(um["close"].T).ffill().to_numpy()
    cut = {k: um[k].T for k in ("open", "high", "low", "trades", "hs", "funding")}
    return j, cut, mark


def orders_of(picks, key_top="top", key_low="low"):
    z = np.load(SCRATCH / picks)
    rows, pick = z["rows"], z["pick"]
    r0 = int(rows[0])
    top, low = z[key_top], z[key_low]
    return r0, {int(r) - r0: (pick[t, top[t]], pick[t, low[t]]) for t, r in enumerate(rows)}


def figures(x: pd.Series) -> dict:
    ann, vol = float(x.mean() * 365), float(x.std() * 365**0.5)
    eq = np.r_[1.0, np.cumprod(1 + x.to_numpy())]
    return {
        "days": len(x),
        "return": ann,
        "volatility": vol,
        "sharpe": ann / vol,
        "largest_loss": float(np.max(1 - eq / np.maximum.accumulate(eq))),
    }


def newey_west(x: np.ndarray, lags: int = 10) -> tuple[float, float]:
    """(t of the mean, one-sided p): Bartlett weights, no small-sample factor, normal tail."""
    e = x - x.mean()
    n = len(x)
    s = e @ e / n
    for k in range(1, lags + 1):
        s += 2 * (1 - k / (lags + 1)) * (e[k:] @ e[:-k]) / n
    t = x.mean() / sqrt(s / n)
    return float(t), float(0.5 * (1 - erf(t / sqrt(2))))


def one(data, orders, times, names_asset, rules):
    book = Book(data, orders, rules)
    days, hours = book.run(0, np.asarray(times.hour == 0))
    day = times[days[:, 0].astype(int)] - pd.Timedelta(days=1)
    d = pd.DataFrame(days[:, 1:], index=day, columns=["e0", "e1", "cost", "funding", "traded"])
    d["ret"] = d["e1"] / d["e0"] - 1
    on = (d.index >= FIRST) & (d.index <= LAST)
    j = d[on]
    out = figures(j["ret"])
    out["years"] = {int(y): figures(g["ret"]) for y, g in j.groupby(j.index.year)}
    out["t"], out["p"] = newey_west(j["ret"].to_numpy())
    out["without_the_two_days"] = float(j["ret"].drop(TWO).mean() * 365)
    out["cost"] = float((j["cost"] / j["e0"]).mean() * 365)
    out["funding_paid"] = float((j["funding"] / j["e0"]).mean() * 365)
    out["before_costs"] = out["return"] + out["cost"]
    out["traded_a_day"] = float((j["traded"] / j["e0"]).mean())
    # by coin: the daily gain of every coin over the equity at the start of the day
    cum = np.array(book.coin_days)
    gain = np.diff(np.vstack([np.zeros(cum.shape[1]), cum]), axis=0) / d["e0"].to_numpy()[:, None]
    assert np.abs(gain.sum(axis=1) - d["ret"].to_numpy()).max() < 1e-9, (
        "coins do not add up to the day"
    )
    asset = (
        pd.DataFrame(gain[on], index=j.index, columns=pd.Index(names_asset))
        .T.groupby(level=0)
        .sum()
        .T
    )
    total = asset.sum().sort_values(ascending=False)
    out["without_three_best_coins"] = float(
        (j["ret"] - asset[total.index[:3]].sum(axis=1)).mean() * 365
    )
    out["three_best_share_of_return"] = float(total.iloc[:3].sum() / j["ret"].sum())
    side = (
        np.diff(np.vstack([np.zeros(2), np.array(book.side_days)]), axis=0)
        / d["e0"].to_numpy()[:, None]
    )
    out["before_costs_net_long"], out["before_costs_net_short"] = (
        float(v) for v in side[on].mean(axis=0) * 365
    )
    assert (
        abs(out["before_costs_net_long"] + out["before_costs_net_short"] - out["before_costs"])
        < 1e-9
    )
    lost = pd.DataFrame(
        book.lost, columns=["coin_no", "row", "side", "money", "money_at_open", "stake", "where"]
    )
    lost["hour"] = times[lost["row"].astype(int)]
    lost["day"] = (lost["hour"] - pd.Timedelta(hours=1)).dt.normalize()
    lost = lost[(lost["day"] >= FIRST) & (lost["day"] <= LAST)]
    e0 = d["e0"].reindex(lost["day"]).to_numpy()
    out["lost"] = {
        "number": len(lost),
        "short": int((lost["side"] == "short").sum()),
        "opened": int(book.opened),
        "share": len(lost) / book.opened,
        "money_last_mark_over_equity": float((lost["money"] / e0).sum()),
        "by_year": {int(y): int(n) for y, n in lost.groupby(lost["day"].dt.year).size().items()},
    }
    h = pd.DataFrame(hours, columns=["row", "equity", "stake", "free"])
    hd = (times[h["row"].astype(int)] - pd.Timedelta(hours=1)).normalize()
    h = h[(hd >= FIRST) & (hd <= LAST)]
    out["stakes_over_equity"] = {
        "mean": float((h["stake"] / h["equity"]).mean()),
        "largest": float((h["stake"] / h["equity"]).max()),
    }
    out["days_scaled"] = len(
        {
            (times[t] - pd.Timedelta(hours=1)).normalize()
            for t, _ in book.scaled
            if FIRST <= (times[t] - pd.Timedelta(hours=1)).normalize() <= LAST
        }
    )
    out["free_below_zero"] = len(book.below)
    out["ledger_largest_error"] = book.largest_error
    out["funding_capped"] = book.funding_capped
    return out, d, lost


def main(picks: str, label: str, forms: list):
    j, cut, mark = data_and_times()
    r0, orders = orders_of(picks)
    times = j.times[r0:]
    data = Data(
        *(np.ascontiguousarray(cut[k][r0:]) for k in ("open", "high", "low")),
        np.ascontiguousarray(mark[r0:]),
        np.nan_to_num(cut["trades"][r0:]) > 0,
        np.ascontiguousarray(cut["hs"][r0:]),
        np.nan_to_num(cut["funding"][r0:]),
    )
    assets = j.coins["um"]["asset"].to_numpy()
    res = {}
    for name in forms or list(FORMS):
        res[name], d, lost = one(data, orders, times, assets, FORMS[name])
        d.to_parquet(SCRATCH / f"read_{label}_daily_{name.replace(' ', '_')}.parquet")
        lost.assign(coin=[j.coins["um"]["coin"].iloc[c] for c in lost["coin_no"]]).to_csv(
            SCRATCH / f"read_{label}_lost_{name.replace(' ', '_')}.csv", index=False
        )
        f = res[name]
        print(
            f"{name}: return {f['return']:.6f} sharpe {f['sharpe']:.4f} "
            f"loss {f['largest_loss']:.4f} "
            f"2025 {f['years'][2025]['return']:.4f} 2026 {f['years'][2026]['return']:.4f} "
            f"lost {f['lost']['number']}",
            flush=True,
        )
    if "stakes" in res and "at 10 bp" in res:
        s, ten = res["stakes"], res["at 10 bp"]
        check = json.loads(CHECK.read_text())["forms"]["stakes"]["sharpe"]
        if s["return"] <= 0:
            word = "AGAINST"
        elif s["p"] <= 0.05 and s["without_the_two_days"] > 0:
            word = "CONFIRMED"
        elif ten["return"] > 0 and s["sharpe"] >= 0.5 * check and s["without_three_best_coins"] > 0:
            word = "WORTH WATCHING"
        else:
            word = "NOT SHOWN"
        res["word"], res["sharpe_of_the_check"] = word, check
        print(
            "word",
            word,
            "p",
            round(s["p"], 5),
            "t",
            round(s["t"], 4),
            "without two days",
            round(s["without_the_two_days"], 6),
            "without three coins",
            round(s["without_three_best_coins"], 6),
        )
    (SCRATCH / f"read_{label}_figures.json").write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
