"""Second person's rebuild of step 1 of ml_coin_week_rank_unranked (2022 to 2024), from the plan.

Own code: the two holes, the list and all its conditions but the size one, the eight signals, ranks,
the neutral score, fifths. Called, as the plan says "the parent's": ``world.universe`` of
``crypto_base`` (size eligibility of the perpetuals and their beta) and ``evaluate.ordered`` of
``tests_crypto_models`` (order of equal scores). The book is the engine an earlier second
person wrote from the parent plan (``check_week_rank_v2/ck_engine.py``). Nothing dated 2025 or later
is opened; the last bar is the one that ends at 1 January 2025, 00:00.

    python r04_step1_rebuild.py <scratch folder> [--single]

``--single`` was added AFTER the builder's figures were seen (the first figures are those without
it). It makes signal values, their daily sums and the logs of the volatility in single precision, as
the programs of ``coin_neutral`` and of the parent do. Then all scores are equal to the builder's.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[5]
MODELS = ROOT / "scripts" / "research" / "center" / "models"
for p in (ROOT / "scripts" / "nl", ROOT, MODELS / "check_week_rank_v2"):
    sys.path.append(str(p))

from ck_engine import Book, Data, Rules  # noqa: E402
from crypto_base import world as wd  # noqa: E402
from tests_crypto_models import evaluate as ev  # noqa: E402

STORE = Path(os.environ["QUANTDESK_STORE"]) / "nl_results"
DEV = STORE / "crypto_base" / "dev"
ZERO = pd.Timestamp("2020-01-01")               # um row 0 is the bar that ends at 01:00
HOUR = pd.Timedelta(hours=1)
LAST_ROW_END = pd.Timestamp("2025-01-01")
FIRST, LAST = pd.Timestamp("2022-01-08"), pd.Timestamp("2024-12-31")
SINGLE = "--single" in sys.argv


# ------------------------------------------------------------------------------------- tables
def coin_table():
    return pd.read_csv(DEV / "coins.csv", dtype=str, keep_default_na=False)


def hourly(market, name):
    """hours x coins."""
    return np.ascontiguousarray(np.load(DEV / f"{market}_60" / f"{name}.npy").T)


def load_um():
    keys = ("open", "high", "low", "close", "quote", "buy", "trades", "hs", "funding")
    t = {k: hourly("um", k) for k in keys}
    times = pd.date_range(ZERO + HOUR, periods=len(t["close"]), freq="h")
    assert times[-1] == LAST_ROW_END
    return t, times


def fill_holes(um, times, um_coins, spot_coins):
    """Step 0: contracts silent through the whole span that traded in the hour before it, their coin
    trading on spot in every hour. Prices: spot bar x perpetual/spot close of the hour before."""
    spot = {k: hourly("spot", k) for k in ("open", "high", "low", "close", "trades")}
    shift = len(spot["close"]) - len(times)
    listed = []
    for start, hours in (("2022-02-26 01:00", 72), ("2022-04-01 01:00", 48)):
        a = times.get_loc(pd.Timestamp(start))
        z = a + hours
        silent = (um["trades"][a - 1] > 0) & ~(um["trades"][a:z] > 0).any(axis=0)
        whole = (spot["trades"][shift + a - 1:shift + z] > 0).all(axis=0)
        n = 0
        for k in np.flatnonzero(silent):
            j = np.flatnonzero(whole & (spot_coins["asset"] == um_coins["asset"][k]).to_numpy())
            if not len(j):
                continue
            j = j[0]
            ratio = float(um["close"][a - 1, k]) / float(spot["close"][shift + a - 1, j])
            for c in ("open", "high", "low", "close"):
                um[c][a:z, k] = spot[c][shift + a:shift + z, j] * ratio
            um["trades"][a:z, k] = 1
            um["hs"][a:z, k] = um["hs"][a - 1, k]
            n += 1
            listed.append((start, um_coins["coin"][k]))
        print(f"hole {start}: {n} contracts filled, {int(silent.sum())} silent")
    return listed


# ------------------------------------------------------------------- the parent's eligibility
def bars(market, t, times, coins, codes):
    nan = np.full(t["close"].shape, np.nan, dtype=np.float32)
    return wd.Bars(market, 60, times, list(coins["coin"]),
                   np.array([codes[a] for a in coins["asset"]]),
                   open=t["open"], high=t["high"], low=t["low"], close=t["close"],
                   quote=t["quote"], buy=t["buy"], trades=t["trades"], hs=t.get("hs", nan),
                   funding=t.get("funding"))


def size_and_beta(um, times, um_coins, spot_coins, spot_names, codes):
    """(day x contract eligible, day x contract beta, midnight that ends each day)."""
    since = pd.Timestamp("2021-06-01")                        # the parent's run-up
    a = times.searchsorted(since, side="right")
    um_cut = {k: v[a:] for k, v in um.items()}
    at = pd.Series(np.arange(len(spot_coins)), index=spot_coins["coin"])
    cols = at[spot_names].to_numpy()
    spot_times_all = pd.Timestamp("2017-08-01") + pd.to_timedelta(
        np.arange(1, np.load(DEV / "spot_60" / "close.npy", mmap_mode="r").shape[1] + 1), unit="h")
    assert spot_times_all[-1] == LAST_ROW_END
    b = spot_times_all.searchsorted(since, side="right")
    spot = {}
    for k in ("open", "high", "low", "close", "quote", "buy", "trades", "hs"):
        spot[k] = np.ascontiguousarray(hourly("spot", k)[b:][:, cols])
    w = wd.World(bars("spot", spot, spot_times_all[b:], spot_coins.iloc[cols], codes),
                 bars("um", um_cut, times[a:], um_coins, codes), list(codes), made_up=False)
    u = wd.universe(w)["um"]
    mids = times[a:][23::24]
    assert (mids.hour == 0).all()
    return u.eligible, u.beta, mids


# ------------------------------------------------------------------------- daily panels by hour
def panel(um, H, pos):
    """Days of 24 hours that end at H:00. Returns frames (days x contracts) and the end rows."""
    days = (len(um["close"]) - H) // 24
    ends = H + 24 * np.arange(days) + 23

    def total(x):
        return pd.DataFrame(x[H:H + 24 * days].astype(float).reshape(days, 24, -1).sum(axis=1))
    last24 = pd.DataFrame(um["close"]).ffill(limit=24).to_numpy()[ends]
    if SINGLE:                                   # coin x day sums of single-precision hours
        def total(x):                                                           # noqa: F811
            cut = np.ascontiguousarray(x[H:H + 24 * days].T)
            return pd.DataFrame(cut.reshape(x.shape[1], days, 24).sum(axis=2).T.astype(float))
    p = {"close": pd.DataFrame(last24.astype(float)),
         "quote": total(um["quote"]), "buy": total(um["buy"]),
         "funding": total(np.nan_to_num(um["funding"])),
         "hs": pd.DataFrame(um["hs"][ends].astype(float))}
    for k, x in pos.items():
        p[k] = pd.DataFrame(x[ends].astype(float))
    return p, ends


def sister(p):
    """coin_neutral's own filter: 60 largest by 30-day median dollars, at least 10 million, 60 daily
    closes, half-spread."""
    c, q = p["close"], p["quote"]
    med = q.rolling(30, min_periods=30).median()
    ok = (med >= 1e7) & (c.notna().cumsum() >= 60) & c.notna() & p["hs"].notna()
    ok &= med.where(ok).rank(axis=1, ascending=False) <= 60
    return ok.to_numpy()


def eight(p):
    """Larger = more long."""
    c, q = p["close"], p["quote"]
    r = c / c.shift(1) - 1
    lr = np.log(c).diff()
    vol = lr.rolling(30, min_periods=25).std()
    s = [-p["funding"].rolling(7, min_periods=7).mean(),                              # carry
         np.log(c.shift(1) / c.shift(29)) / vol,                                       # momentum
         -vol,                                                                         # low vol
         -r.rolling(28, min_periods=25).max(),                                         # no lottery
         -np.log(p["ls_all"]).rolling(3, min_periods=1).mean(),                        # no crowd
         (np.log(p["ls_top"]) - np.log(p["ls_all"])).rolling(3, min_periods=1).mean(),  # top
         -np.log(p["oi"] / p["oi"].shift(7)),                                          # oi
         2 * p["buy"].rolling(7).sum() / q.rolling(7).sum() - 1]                       # flow
    out = [x.replace([np.inf, -np.inf], np.nan).to_numpy() for x in s]
    return [v.astype(np.float32) for v in out] if SINGLE else out


NAMES = ("funding", "mom", "lowvol", "max", "crowd", "top", "oi", "flow")


def ranks(x, use):
    """-1 to 1 over the used finite values of each row, ties share the mean rank."""
    v = pd.DataFrame(np.where(use & np.isfinite(x), x, np.nan))
    r = v.rank(axis=1, method="average").to_numpy() - 1
    n = v.notna().sum(axis=1).to_numpy()[:, None]
    out = np.where(n > 1, 2 * r / np.maximum(n - 1, 1) - 1, 0.0)
    return np.where(v.notna().to_numpy(), out, np.nan).astype(np.float32)


# ------------------------------------------------------------------------------- list and score
def build(out):
    coins = coin_table()
    um_coins = coins[coins["market"] == "um"].reset_index(drop=True)
    spot_coins = coins[coins["market"] == "spot"].reset_index(drop=True)
    assets = sorted(coins["asset"].unique())
    codes = {a: i for i, a in enumerate(assets)}
    um, times = load_um()
    hole_list = fill_holes(um, times, um_coins, spot_coins)
    n = len(um_coins)

    f = np.load(STORE / "crypto_models" / "run" / "forecasts.npz")
    ftimes = pd.DatetimeIndex(f["times"])
    fnames = [str(x) for x in f["names"]]
    parent = np.zeros((len(ftimes), len(assets)), dtype=bool)
    code_of = dict(zip(spot_coins["coin"], spot_coins["asset"], strict=True))
    parent[f["m"], np.array([codes[code_of[x]] for x in fnames])[f["i"]]] = True

    first = ftimes.searchsorted(pd.Timestamp("2022-01-01"))
    dec = ftimes[first:]
    rows = ((dec - ZERO) // HOUR).to_numpy() - 1
    D = len(dec)
    print("decisions", D, dec[0], dec[-1])

    # --- size (the parent's function) and beta
    el, beta_day, mids = size_and_beta(um, times, um_coins, spot_coins, fnames, codes)
    day = mids.searchsorted(dec, side="right") - 1
    assert (dec - mids[day] < pd.Timedelta("1D")).all()
    size, beta = el[day], beta_day[day].astype(float)

    # --- age, alive, cost known
    traded = um["trades"] > 0
    alive, age = np.zeros((D, n), bool), np.zeros((D, n), bool)
    for H in range(0, 24, 4):
        k = np.flatnonzero(dec.hour == H)
        d = (len(times) - H) // 24
        some = traded[H:H + 24 * d].reshape(d, 24, n).any(axis=1)
        di = (rows[k] - H - 23) // 24
        assert ((rows[k] - H - 23) % 24 == 0).all()
        alive[k] = some[di]
        age[k] = np.cumsum(some, axis=0)[di] >= 60
    cost = np.isfinite(um["hs"][rows])

    # --- positioning at the hour: the 5-minute bar that ends then
    fine = json.loads((DEV / "um_5" / "done.json").read_text())["names"]
    col = pd.Series(np.arange(n), index=um_coins["coin"])[fine].to_numpy()
    pos = {}
    for key in ("oi", "ls_all", "ls_top"):
        a5 = np.load(DEV / "um_5" / f"{key}.npy", mmap_mode="r")
        assert a5.shape[1] == 12 * len(times)
        x = np.full((len(times), n), np.nan, dtype=np.float32)
        x[:, col] = np.asarray(a5[:, 11::12]).T
        pos[key] = x

    sis = np.zeros((D, n), bool)
    sig = [np.full((D, n), np.nan) for _ in range(8)]
    for H in range(0, 24, 4):
        k = np.flatnonzero(dec.hour == H)
        p, ends = panel(um, H, pos)
        di = (rows[k] - H - 23) // 24
        assert (ends[di] == rows[k]).all()
        sis[k] = sister(p)[di]
        for s, v in zip(sig, eight(p), strict=True):
            s[k] = v[di]
    del pos

    # --- the parent's step 1 from h - 168 h to h, both included
    count = np.vstack([np.zeros((1, len(assets))), np.cumsum(parent, axis=0)])
    hi = ftimes.searchsorted(dec, side="right")

    def held_by_parent(lo_index):
        return (count[hi] - count[lo_index]) > 0
    mates = held_by_parent(ftimes.searchsorted(dec - pd.Timedelta(hours=168), side="left"))
    mates_2022 = held_by_parent(np.maximum(
        ftimes.searchsorted(dec - pd.Timedelta(hours=168), side="left"), first))
    ucode = np.array([codes[a] for a in um_coins["asset"]])

    def the_list(m):
        x = size & age & alive & cost & ~m[:, ucode] & ~sis
        dup = 0
        for a in pd.Series(ucode)[pd.Series(ucode).duplicated()].unique():
            cols = np.flatnonzero(ucode == a)
            seen = np.zeros(D, bool)
            for c in cols:                      # two contracts of a coin: the first in the table
                dup += int((x[:, c] & seen).sum())
                x[:, c] &= ~seen
                seen |= x[:, c]
        print("second contracts dropped:", dup)
        return x
    lst = the_list(mates)
    print("cells that differ if the parent's late-2021 decisions are not read:",
          int((lst != the_list(mates_2022)).sum()))

    # --- score
    total = np.zeros((D, n), dtype=np.float32)
    one = []
    for s in sig:
        z = ranks(s, lst)
        one.append(z)
        total += np.where(np.isfinite(z), z, 0).astype(np.float32)
    known = np.where(lst, total / np.float32(8), np.nan)

    # volatility of the perpetual: hourly log returns, 720 hours, at least 240
    level = pd.DataFrame(um["close"]).ffill(limit=120).to_numpy()
    with np.errstate(invalid="ignore", divide="ignore"):
        lv = np.log(level if SINGLE else level.astype(float))
    hr = np.full(lv.shape, np.nan, dtype=lv.dtype)
    hr[1:] = lv[1:] - lv[:-1]
    ok = np.isfinite(hr)
    hr0 = np.where(ok, hr, 0.0)

    def window(v):
        c = np.vstack([np.zeros((1, n)), np.cumsum(v, axis=0, dtype=float)])
        return c[rows + 1] - c[rows + 1 - 720]
    k_, s_, q_ = window(ok.astype(float)), window(hr0), window(hr0 * hr0)
    with np.errstate(invalid="ignore", divide="ignore"):
        vol = np.where(k_ >= 240, np.sqrt(np.maximum(q_ - s_ * s_ / k_, 0) / (k_ - 1)),
                       np.nan) * np.sqrt(24)
    del level, lv, hr, hr0, ok

    y = ev.ordered(known, lst)
    v = ranks(vol, lst)
    takes = [v, v * v, ranks(beta, lst)]
    a = np.stack([np.ones((D, n)), *(np.nan_to_num(x) for x in takes)], axis=2)
    good = np.isfinite(y)
    final = np.full((D, n), np.nan)
    for i in range(D):
        m = good[i]
        if m.sum() == 0:
            continue
        X, t = a[i, m], y[i, m]
        w = np.linalg.solve(X.T @ X + 1e-8 * np.eye(4), X.T @ t)
        final[i, m] = t - X @ w
    final = final.astype(np.float32)
    print("listed cells without volatility:", int((lst & ~np.isfinite(vol)).sum()))

    np.savez_compressed(out / "inputs.npz", final=final, lst=lst, rows=rows, dec=dec.to_numpy(),
                        known=known.astype(np.float32), vol=vol.astype(np.float32),
                        beta=beta.astype(np.float32), parent=mates[:, ucode], sister=sis,
                        parent7=mates[:, ucode],
                        sig=np.stack([x.astype(np.float32) for x in sig]))
    t_i, c_i = np.nonzero(lst)
    pd.DataFrame({"time": dec[t_i], "coin": um_coins["coin"].to_numpy()[c_i],
                  "score": final[t_i, c_i]}).to_parquet(out / "list.parquet")
    pd.DataFrame(hole_list, columns=["start", "coin"]).to_csv(out / "holes.csv", index=False)
    return um, times, um_coins, dec, rows, lst, final, sig, one, parent, ftimes, assets, codes


def fifths(final, lst, strict_five):
    """Outer fifths by rank * 5 // count. ``strict_five``: as ``readings.outer``, the
    function the parent's plan names: nothing unless both fifths hold five coins (that is 25 coins,
    not 20)."""
    ok = lst & np.isfinite(final)
    order = np.argsort(np.where(ok, final, np.inf), axis=1, kind="stable")
    rank = np.argsort(order, axis=1, kind="stable")
    cnt = ok.sum(axis=1)[:, None]
    tile = np.where(ok, rank * 5 // np.maximum(cnt, 1), -1)
    top, low = tile == 4, tile == 0
    fine = cnt[:, 0] >= 20
    if strict_five:
        fine &= (top.sum(axis=1) >= 5) & (low.sum(axis=1) >= 5)
    return top & fine[:, None], low & fine[:, None]


# ------------------------------------------------------------------------------------- the book
def run_book(um, times, rows, top, low):
    r0 = int(rows[0])
    cut = {k: um[k][r0:] for k in ("open", "high", "low", "close", "trades", "hs", "funding")}
    mark = pd.DataFrame(cut["close"]).ffill().to_numpy()
    data = Data(cut["open"], cut["high"], cut["low"], mark, np.nan_to_num(cut["trades"]) > 0,
                cut["hs"], np.nan_to_num(cut["funding"]))
    orders = {int(r) - r0: (np.flatnonzero(top[i]), np.flatnonzero(low[i]))
              for i, r in enumerate(rows)}
    t = times[r0:]
    book = Book(data, orders, Rules())
    days, hours = book.run(0, np.asarray(t.hour == 0))
    label = t[days[:, 0].astype(int)] - pd.Timedelta(days=1)
    d = pd.DataFrame(days[:, 1:], index=label, columns=["e0", "e1", "cost", "funding", "traded"])
    d["ret"] = d["e1"] / d["e0"] - 1
    side = pd.DataFrame(np.array(book.side_days), index=label, columns=["long", "short"])
    side = side.diff().fillna(side.iloc[:1])
    d["long"], d["short"] = side["long"] / d["e0"], side["short"] / d["e0"]
    coin = pd.DataFrame(np.array(book.coin_days), index=label)
    coin = coin.diff().fillna(coin.iloc[:1])
    return book, d, coin, t, pd.DataFrame(hours, columns=["row", "equity", "stake", "free"])


def summary(d, book, t):
    def one(x):
        r = x["ret"]
        eq = np.r_[1.0, np.cumprod(1 + r.to_numpy())]
        return {"days": len(r), "return": float(r.mean() * 365),
                "volatility": float(r.std() * 365 ** 0.5),
                "sharpe": float(r.mean() / r.std() * 365 ** 0.5),
                "largest_loss": float(np.max(1 - eq / np.maximum.accumulate(eq)))}
    j = d.loc[FIRST:LAST]
    f = one(j)
    f["by_year"] = {int(y): one(g) for y, g in j.groupby(j.index.year)}
    f["without_2022"] = one(j[j.index.year != 2022])
    f["long_before_costs"] = float(j["long"].mean() * 365)
    f["short_before_costs"] = float(j["short"].mean() * 365)
    f["cost"] = float((j["cost"] / j["e0"]).mean() * 365)
    f["funding_paid"] = float((j["funding"] / j["e0"]).mean() * 365)
    f["traded_a_day"] = float((j["traded"] / j["e0"]).mean())
    f["sides_less_costs_minus_return"] = float(
        (j["long"] + j["short"] - j["cost"] / j["e0"] - j["ret"]).abs().max())
    lost = pd.DataFrame(book.lost, columns=["coin_no", "row", "side", "money", "money_at_open",
                                            "stake", "where"])
    when = t[lost["row"].astype(int)] - HOUR
    inj = lost[(when >= FIRST) & (when < LAST + pd.Timedelta(days=1))]
    f["stakes_lost"] = {"all_run": len(lost), "judged": len(inj),
                        "short": int((inj["side"] == "short").sum()),
                        "long": int((inj["side"] == "long").sum()),
                        "positions_opened_all_run": int(book.opened),
                        "money_at_last_mark_of_start_equity": float(inj["money"].sum())}
    f["free_below_zero"] = len(book.below)
    f["ledger_largest_error"] = book.largest_error
    f["word"] = "GOES ON" if f["return"] > 0 and f["without_2022"]["return"] > 0 else "STOPPED"
    return f, lost


def main(out):
    out.mkdir(parents=True, exist_ok=True)
    (um, times, um_coins, dec, rows, lst, final, sig, one, parent, ftimes, assets,
     codes) = build(out)
    n_day = pd.Series(lst.sum(axis=1), index=dec)
    mid = n_day[n_day.index.hour == 0]
    print("coins on the list at 00:00, middle day by quarter:",
          mid.groupby(mid.index.to_period("Q")).median().tolist())
    print("days at 00:00 below 20:", int((mid < 20).sum()), "from 20 to 24:",
          int(((mid >= 20) & (mid < 25)).sum()))
    print("decisions below 20:", int((n_day < 20).sum()), "from 20 to 24:",
          int(((n_day >= 20) & (n_day < 25)).sum()),
          n_day[(n_day >= 20) & (n_day < 25)].groupby(lambda x: x.year).size().to_dict())

    result = {"list_places": int(lst.sum())}
    for name, strict in (("primary_parent_function", True), ("text_20_coins", False)):
        top, low = fifths(final, lst, strict)
        book, d, coin, t, hours = run_book(um, times, rows, top, low)
        f, lost = summary(d, book, t)
        result[name] = f
        d.to_parquet(out / f"daily_{name}.parquet")
        lost.assign(coin=um_coins["coin"].to_numpy()[lost["coin_no"]],
                    bar_end=t[lost["row"].astype(int)]).to_csv(out / f"lost_{name}.csv",
                                                                index=False)
        print(name, json.dumps(f, indent=1), flush=True)
        if strict:
            np.savez_compressed(out / "fifths.npz", top=top, low=low)
            by_coin = coin.loc[FIRST:LAST].sum()
            tab = pd.DataFrame({"coin": um_coins["coin"], "gain_of_start_equity": by_coin})
            tab.sort_values("gain_of_start_equity").to_csv(out / "by_coin.csv", index=False)
    (out / "figures.json").write_text(json.dumps(result, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
