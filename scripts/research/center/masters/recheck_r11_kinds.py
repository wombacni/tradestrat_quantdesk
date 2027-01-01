# ruff: noqa: E501, B023, B905
"""Blind recount of masters-r11 for three kinds of listed funds (A, B, C), from SPEC.md alone.

Prints and saves statistics by kind only: no fund by name, no price history. Data end 2021-12-31.

Choices where the specification is open (set in READINGS, so that a gap can be traced to one):
- fault: "next day" is the fund's next traded print; SPY's move is taken over the same span as the day move;
- entry: the mean dollar volume is over all 21 sessions; checked daily, once met it stays met; out while
  fewer than 6 of the last 63 sessions had trades, back in when 6 or more again;
- life: week 1 is the first week in; fits use the weeks of life only;
- T-bill: DTB3 at the previous week end, times calendar days / 365;
- four-week sums: blocks that do not overlap, counted from the kind's first week, an incomplete tail dropped;
- halves: the first half and the second half of the blocks.

Added after the comparison (never the first figures): back=requalify, blocks=calendar, fit=in, the quant's readings.
Corrected mistake: the first run lost a closed fund's last week when it ended before the week end (and with
it the 0.5 point closing loss); lastweek=lost repeats the first figures.

Usage: python recheck_r11_kinds.py SPEC_FOLDER [reading=value ...]
"""
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import nnls

END = pd.Timestamp("2021-12-31")
NARROW = ["SPY", "IWM", "EFA", "EEM", "IEF"]
WIDE = NARROW + "XLK XLF XLE XLV XLI XLY XLP XLU XLB IYR TLT LQD HYG TIP MUB EMB GLD DBC".split()
READINGS = {"fault": "traded", "dollar": "all21", "blocks": "start", "life": "entry", "back": "trades", "fit": "life", "lastweek": "kept"}


def clean(price, spy):
    """Undo one-day jumps above 10% that are gone the next day while SPY moved under 3%."""
    p = price.to_numpy().copy()
    s = spy.reindex(price.index).to_numpy()
    n = 0
    for i in range(1, len(p) - 1):
        day = p[i] / p[i - 1] - 1
        if abs(day) > 0.10 and abs(p[i + 1] / p[i - 1] - 1) < 0.25 * abs(day) and abs(s[i] / s[i - 1] - 1) < 0.03:
            p[i] = p[i - 1]
            n += 1
    return pd.Series(p, index=price.index), n


def weights(x, y, names):
    """Least squares with means taken out; all weights >= 0 except SPY, which may have either sign."""
    xd = x - x.mean(0)
    yd = y - y.mean()
    j = names.index("SPY")
    w = nnls(np.column_stack([xd, -xd[:, j]]), yd, maxiter=1000)[0]
    out = w[:-1]
    out[j] -= w[-1]
    return out


def load(folder):
    store = Path(os.environ["QUANTDESK_STORE"])
    base = pd.read_parquet(store / "nl_results/center/ml_funds_wide/base.parquet",
                           columns=["ticker", "date", "close", "closeadj", "volume"])
    assert base.date.max() <= END
    kinds = pd.read_parquet(Path(folder) / "three_kinds.parquet")
    base = base[base.ticker.isin(set(kinds.ticker) | set(WIDE))]
    rf = pd.read_csv(store / "ext/fx_rates/raw/fred/DTB3.csv", parse_dates=["observation_date"])
    rf = rf[rf.observation_date <= END].set_index("observation_date").DTB3
    return base, kinds, pd.to_numeric(rf, errors="coerce").dropna() / 100


def run(folder, **over):
    opt = {**READINGS, **over}
    base, kinds, rf = load(folder)
    sessions = pd.DatetimeIndex(sorted(base.loc[base.ticker == "SPY", "date"].unique()))
    week = pd.Series(sessions, index=sessions).resample("W-FRI").last().dropna()
    ends = pd.DatetimeIndex(week.values)
    spy = base[base.ticker == "SPY"].set_index("date").closeadj.sort_index()

    weekly, living, last_week, faults = {}, {}, {}, 0
    for t, g in base.groupby("ticker", sort=True):
        g = g.set_index("date").sort_index()
        assert g.index.isin(sessions).all()
        cal = sessions[(sessions >= g.index[0]) & (sessions <= g.index[-1])]
        traded = g.volume > 0
        price = g.closeadj[traded]
        if opt["fault"] == "traded":
            price, n = clean(price, spy)
            price = price.reindex(cal).ffill()
        else:
            price, n = clean(price.reindex(cal).ffill(), spy)
        faults += n
        weekly[t] = price.reindex(ends)  # NaN outside the listing
        last_week[t] = int(ends.searchsorted(g.index[-1]))
        if opt["lastweek"] == "kept":  # the last listed week may end before its Friday
            weekly[t].iloc[last_week[t]] = price.iloc[-1]

        # Sessions before the listing count as sessions without a trade.
        lead_in = sessions[max(0, sessions.get_loc(cal[0]) - 62):sessions.get_loc(cal[0])]
        full = lead_in.append(cal)
        tr = traded.reindex(full, fill_value=False).astype(float)
        dv = (g.close * g.volume).where(traded).reindex(full)
        count21 = tr.rolling(21, min_periods=1).sum()
        if opt["dollar"] == "all21":
            mean = dv.fillna(0).rolling(21, min_periods=1).sum() / 21
        else:
            mean = dv.rolling(21, min_periods=1).mean()
        met = ((count21 >= 15) & (mean >= 50_000)).cummax()
        alive = tr.rolling(63, min_periods=1).sum() >= 6
        now = (count21 >= 15) & (mean >= 50_000)
        if opt["back"] == "requalify":  # after going out, in again only once the entry test is met again
            state = pd.Series(np.where(~alive, 0.0, np.where(now, 1.0, np.nan)), index=full).ffill().fillna(0)
        else:
            state = (met & alive).astype(float)
        state = state.reindex(ends, method="ffill").fillna(0)
        living[t] = (state.shift(1).fillna(0) > 0) & (ends <= ends[last_week[t]])

    weekly = pd.DataFrame(weekly, index=ends)
    # Rate of the week before, for the calendar days of the week.
    days = np.r_[7, np.diff(ends.values).astype("timedelta64[D]").astype(int)]
    cash = rf.reindex(ends, method="ffill").shift(1).to_numpy() * days / 365
    excess = weekly / weekly.shift(1) - 1
    excess = excess.sub(cash, axis=0)
    menu_all = excess[WIDE].to_numpy()

    out, short, info = {}, {}, {}
    for menu_name, menu in (("narrow", NARROW), ("wide", WIDE)):
        for row in kinds.itertuples():
            t = row.ticker
            inn = np.flatnonzero(living[t].to_numpy())
            if not len(inn):
                continue
            start, stop = inn[0], last_week[t]
            if opt["life"] == "listing":
                start = int(np.flatnonzero(weekly[t].notna().to_numpy())[0]) + 1
            y = excess[t].to_numpy()
            lead = np.full(len(ends), np.nan)
            n_life = stop - start + 1

            def fit(idx, names):
                cols = [WIDE.index(m) for m in names]
                x = menu_all[np.ix_(idx, cols)]
                ok = np.isfinite(x).all(0)
                good = np.isfinite(y[idx])
                if opt["fit"] == "in":  # only weeks in which the fund could be traded
                    good &= living[t].to_numpy()[idx]
                names_ok = [m for m, o in zip(names, ok) if o]
                return [c for c, o in zip(cols, ok) if o], weights(x[good][:, ok], y[idx][good], names_ok)

            first = np.arange(start, min(start + 26, stop + 1))
            if np.isfinite(y[first]).sum() >= 8:
                cols, w = fit(first, NARROW)
            else:
                cols, w = [0], np.array([1.0])
                short[t] = row.kind
            lead[first] = y[first] - menu_all[np.ix_(first, cols)] @ w
            for k in range(start + 26, stop + 1, 13):
                window = np.arange(max(start, k - 104), k)
                # With fit=in a window with under 26 tradable weeks keeps the weights it had.
                if opt["fit"] == "life" or (np.isfinite(y[window]) & living[t].to_numpy()[window]).sum() >= 26:
                    cols, w = fit(window, menu)
                part = np.arange(k, min(k + 13, stop + 1))
                lead[part] = y[part] - menu_all[np.ix_(part, cols)] @ w
            if row.ended:
                lead[stop] -= 0.005
            lead[~living[t].to_numpy()] = np.nan
            out.setdefault((row.kind, menu_name), {})[t] = lead
            info[t] = n_life

    rows = {}
    for (kind, menu_name), funds in sorted(out.items()):
        m = pd.DataFrame(funds, index=ends)
        m = m[ends >= pd.Timestamp("2004-01-01")]
        enough = m.count(axis=1) >= 3
        series = m[enough].mean(axis=1)
        nfunds = int(m[enough].notna().any().sum())
        v = series.to_numpy()
        n4 = len(v) // 4
        v4 = v[:n4 * 4] if opt["blocks"] == "start" else v[len(v) - n4 * 4:]
        sums = v4.reshape(n4, 4).sum(1)
        if opt["blocks"] == "calendar":  # one grid of blocks for all kinds from 2004, a block counts with 3 weeks
            full_series = m[enough].mean(axis=1).reindex(m.index).to_numpy()
            g4 = full_series[len(full_series) % 4:].reshape(-1, 4)
            sums = np.where(np.isfinite(g4).sum(1) >= 3, np.nansum(g4, 1), np.nan)
            sums = sums[np.isfinite(sums)]
            n4 = len(sums)
        scale = 365.25 / 28 * 100

        def stat(a, scale=scale):
            lead = a.mean() * scale
            err = a.std(ddof=1) / np.sqrt(len(a)) * scale
            return lead, err, lead / err

        r = rows.setdefault(kind, {"funds": nfunds, "weeks": len(series),
                                   "from": str(series.index[0].date()), "to": str(series.index[-1].date())})
        for part, a in (("all", sums), ("h1", sums[:n4 // 2]), ("h2", sums[n4 // 2:])):
            lead, err, tval = stat(a)
            r[f"{menu_name}_{part}"] = lead
            r[f"{menu_name}_{part}_err"] = err
            r[f"{menu_name}_{part}_t"] = tval
    meta = {"faults": faults, "short": dict(pd.Series(short).value_counts()) if short else {},
            "listed": kinds.kind.value_counts().sort_index().to_dict()}
    return rows, meta


def table(rows):
    lines = ["| kind | menu | all | error | t | first half | second half | funds | weeks | from |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for kind, r in sorted(rows.items()):
        for menu in ("narrow", "wide"):
            lines.append(
                f"| {kind} | {menu} | {r[menu + '_all']:.2f} | {r[menu + '_all_err']:.2f} | {r[menu + '_all_t']:.2f} "
                f"| {r[menu + '_h1']:.2f} | {r[menu + '_h2']:.2f} | {r['funds']} | {r['weeks']} | {r['from']} |")
    return "\n".join(lines)


if __name__ == "__main__":
    rows, meta = run(sys.argv[1], **dict(a.split("=") for a in sys.argv[2:]))
    print(table(rows))
    print({k: (int(v) if not isinstance(v, dict) else {a: int(b) for a, b in v.items()}) for k, v in meta.items()})
