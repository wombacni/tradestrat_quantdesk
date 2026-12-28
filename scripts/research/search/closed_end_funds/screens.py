# ruff: noqa: E501
"""First screen, all ideas; at most three variants each, fixed here before the first run (27 Dec 2026).

Weekly = signal on the last session of the week, traded at the close of the next session (lag 1).
cf01 discount z-score against own history, lowest fifth within class: (a) 252 d weekly (b) 252 d
     monthly
     (c) raw discount level monthly
cf02 short reversal of the discount (largest widening): (a) 5 d weekly (b) 21 d monthly (c) 5 d
     change over its own
     126 d standard deviation, weekly
cf03 siblings (same sponsor and class, 3 or more): discount less sibling mean: (a) z 252 d weekly
     (b) level monthly
     (c) z 63 d weekly
cf11 NAV momentum, highest fifth within class: (a) 126 d monthly (b) 252 d less 21 d, monthly (c) 21
     d weekly
cf05 premium: (a) all but premium funds (b) only premium above 10% (c) only z 252 d above +1.5;
     monthly
cf10 timing of the whole group by the median discount (else the index funds of the same classes):
     (a) in when z756
     below -1, out above 0 (b) in while z756 below 0 (c) in while median below -10%; weekly
cf12 new funds: held (a) sessions 1-126 (b) 22-252 (c) 253-756 after listing; monthly
cf06 regular distribution change of 8% to 60%, entry at the close after the ex-date, held 63
     sessions:
     (a) after a cut (b) after a raise (c) after a cut with discount z252 below -1
cf04 December tax selling, funds outside the municipal class (munis were tested: muni_cef_january),
     sold at the
     end of January: (a) losers' half, last session (b) all, last session (c) losers' third, fifth
     last session
"""

import lib
import numpy as np
import pandas as pd

d = lib.load()
cal, disc, elig, cls = d["cal"], d["disc"], d["elig"], d["cls"]
W, M = lib.rebal_days(cal, "W"), lib.rebal_days(cal, "M")


def z(x, n):
    r = x.rolling(n, min_periods=n * 3 // 4)
    return (x - r.mean()) / r.std()


def ew_targets(mask, days):
    out = {}
    for t in days:
        s = mask.loc[t]
        k = s[s].index
        out[t] = pd.Series(1.0 / len(k), index=k) if len(k) else pd.Series(dtype=float)
    return out


ew_out, ew_n = lib.run(d, ew_targets(elig, M))
EW = ew_out.net
EW2 = lib.run(d, ew_targets(elig, M), cost_mult=2)[0].net
RESULTS = {}


def screen(idea, var, targets, **kw):
    out, n = lib.run(d, targets)
    s = lib.summary(d, out, EW)
    o2 = lib.run(d, targets, cost_mult=2)[0]
    s2 = lib.summary(d, o2, EW2)
    o3 = lib.run(d, targets, lag=2)[0]
    s3 = lib.summary(d, o3, EW)
    txt = (
        f"{lib.fmt(s)} | names {n:.0f} | 2x cost ret {s2['ret']:.1%} vsEW {s2['vs_ew']:+.1%} | "
        f"lag2 vsEW {s3['vs_ew']:+.1%} (t {s3['t_ew']:.1f})"
    )
    print(idea, var, txt, flush=True)
    lib.log(idea, var, "2003-2021", txt)
    RESULTS[idea, var] = out


s = lib.stats(d, EW)
txt = f"ret {s['ret']:.1%} vol {s['vol']:.1%} SR {s['sr']:.2f} DD {s['dd']:.0%} names {ew_n:.0f}"
print(
    "EW of eligible funds",
    txt,
    "| index mix ret",
    f"{lib.stats(d, ew_out.bench)['ret']:.1%} SR {lib.stats(d, ew_out.bench)['sr']:.2f}",
)
lib.log(
    "cf00",
    "ew_all_eligible",
    "2003-2021",
    txt + f" | index mix {lib.stats(d, ew_out.bench)['ret']:.1%}",
)
print("eligible by year-end", elig.loc[[t for t in lib.rebal_days(cal, "Y")]].sum(axis=1).to_dict())

z252 = z(disc, 252)
screen("cf01", "a_z252_weekly", lib.quantile_weights(d, z252, W))
screen("cf01", "b_z252_monthly", lib.quantile_weights(d, z252, M))
screen("cf01", "c_level_monthly", lib.quantile_weights(d, disc, M))
d5, d21 = disc - disc.shift(5), disc - disc.shift(21)
screen("cf02", "a_chg5_weekly", lib.quantile_weights(d, d5, W))
screen("cf02", "b_chg21_monthly", lib.quantile_weights(d, d21, M))
screen(
    "cf02",
    "c_chg5_scaled_weekly",
    lib.quantile_weights(d, d5 / d5.rolling(126, min_periods=90).std(), W),
)
key = d["sponsor"] + "|" + cls
sib = disc.where(elig)
count = sib.T.groupby(key).transform("count").T
rel = (disc - sib.T.groupby(key).transform("mean").T).where(count >= 3)
screen(
    "cf03",
    "a_relz252_weekly",
    lib.quantile_weights(d, z(rel, 252), W, groups=key.map(lambda _: "all")),
)
screen("cf03", "b_rel_monthly", lib.quantile_weights(d, rel, M, groups=key.map(lambda _: "all")))
screen(
    "cf03",
    "c_relz63_weekly",
    lib.quantile_weights(d, z(rel, 63), W, groups=key.map(lambda _: "all")),
)
lnav = np.log1p(d["navret"].fillna(0)).cumsum().where(d["nav"].ffill(limit=3).notna())
screen("cf11", "a_nav126_monthly", lib.quantile_weights(d, -(lnav - lnav.shift(126)), M))
screen(
    "cf11", "b_nav252_21_monthly", lib.quantile_weights(d, -(lnav.shift(21) - lnav.shift(252)), M)
)
screen("cf11", "c_nav21_weekly", lib.quantile_weights(d, -(lnav - lnav.shift(21)), W))
screen("cf05", "a_no_premium", ew_targets(elig & (disc <= 0), M))
screen("cf05", "b_premium_over_10", ew_targets(elig & (disc > 0.10), M))
screen("cf05", "c_z_above_1.5", ew_targets(elig & (z252 > 1.5), M))

med = disc.where(elig).median(axis=1).where(elig.sum(axis=1) >= 30)
mz = (med - med.rolling(756, min_periods=252).mean()) / med.rolling(756, min_periods=252).std()


def timing(idea, var, inside):
    """In: EW of the funds. Out: the index funds of the same classes (ETF cost 3 bp a side on the switch)."""
    flag = inside.reindex(W).astype(float)
    base = d["ret"]
    full, _ = lib.run(d, ew_targets(elig, M))
    on = flag.reindex(cal).ffill().shift(2).fillna(0)
    half = (d["half"].where(elig)).mean(axis=1).fillna(0.002)
    sw = on.diff().abs().fillna(0)
    r = (
        on.reindex(full.index) * full.net
        + (1 - on.reindex(full.index)) * full.bench
        - (sw * (half + 0.0003)).reindex(full.index)
    )
    out = pd.DataFrame({"net": r, "bench": full.bench, "turn": sw.reindex(full.index)})
    s = lib.summary(d, out, EW)
    r2 = r - (sw * (half + 0.0003)).reindex(full.index)
    txt = (
        f"{lib.fmt(s)} | share in {on.loc[lib.START :].mean():.0%} switches {int(sw.loc[lib.START :].sum())} | "
        f"2x switch cost ret {lib.stats(d, r2)['ret']:.1%}"
    )
    del base
    print(idea, var, txt, flush=True)
    lib.log(idea, var, "2003-2021", txt)
    RESULTS[idea, var] = out


state = (
    pd.Series(np.where(mz < -1, 1.0, np.where(mz > 0, 0.0, np.nan)), index=cal).ffill().fillna(0)
)
timing("cf10", "a_z_below_-1_until_0", state.astype(bool))
timing("cf10", "b_z_below_0", mz < 0)
timing("cf10", "c_median_below_-10pct", med < -0.10)

age = d["close"].notna().cumsum()
first = d["close"].apply(pd.Series.first_valid_index)
new = first > pd.Timestamp("1999-06-01")  # a listing inside the data, not the start of the file
adv_ok = (d["adv"] >= 250_000) | (age < 40)
for var, lo, hi in (("a_1_126", 1, 126), ("b_22_252", 22, 252), ("c_253_756", 253, 756)):
    mask = (age >= lo) & (age <= hi) & d["close"].notna() & adv_ok
    mask = mask.T[new].T.reindex(columns=d["close"].columns, fill_value=False)
    screen("cf12", var, ew_targets(mask, M))

events = {"cut": [], "raise": [], "cutz": []}
for t in d["close"].columns:
    x = d["div"][t]
    x = x[x > 0]
    prev = x.shift()
    med6 = x.shift().rolling(6, min_periods=6).median()
    gap = x.index.to_series().diff().dt.days
    ch = x / prev - 1
    reg = (gap < 100) & (x < 1.6 * med6) & (prev < 1.6 * med6)
    for day, c in ch[reg].items():
        if -0.6 <= c <= -0.08:
            events["cut"].append((t, day))
            if z252.at[day, t] < -1:
                events["cutz"].append((t, day))
        elif 0.08 <= c <= 0.6:
            events["raise"].append((t, day))
for var, k in (("a_after_cut", "cut"), ("b_after_raise", "raise"), ("c_cut_and_wide", "cutz")):
    hold = np.zeros(d["close"].shape, bool)
    col = {c: j for j, c in enumerate(d["close"].columns)}
    for t, day in events[k]:
        i = cal.get_loc(day)
        hold[i : i + 63, col[t]] = True
    mask = pd.DataFrame(hold, index=cal, columns=d["close"].columns) & elig
    # weekly book of the names inside their window
    print(k, "events 2003-2021:", sum(day >= lib.START for _, day in events[k]))
    screen("cf06", var, ew_targets(mask, W))

# cf04: December to January, one bet a year
non_muni = cls != "municipal"
years = range(2003, 2021)


def january(var, back, share):
    targets = {}
    for y in years:
        dec = cal[(cal.year == y) & (cal.month == 12)]
        jan = cal[(cal.year == y + 1) & (cal.month == 1)]
        entry = dec[-back]
        sig = cal[cal.get_loc(entry) - 1]
        base = cal[cal.year == y - 1][-1]
        k = elig.loc[sig] & non_muni
        k = k[k].index
        if share is not None:
            chg = (d["adj"].loc[sig, k] / d["adj"].loc[base, k] - 1).dropna()
            k = chg.nsmallest(int(len(chg) * share)).index
        if len(k):
            targets[sig] = pd.Series(1.0 / len(k), index=k)
        targets[cal[cal.get_loc(jan[-1]) - 1]] = pd.Series(dtype=float)
    out, n = lib.run(d, targets)
    o2 = lib.run(d, targets, cost_mult=2)[0]
    rows = []
    for y in years:
        sig_days = [t for t in targets if t.year == y and t.month == 12]
        if not sig_days:
            continue
        a, b = cal[cal.get_loc(sig_days[0]) + 1], cal[(cal.year == y + 1) & (cal.month == 1)][-1]
        win = (cal > a) & (cal <= b)
        held = cal[(cal >= a) & (cal <= b)]
        cum = lambda s, h=held: (1 + s.reindex(h)).prod() - 1  # noqa: E731
        idx = out.bench.copy()
        idx.loc[a] = 0.0
        e = EW.copy()
        rows.append(
            (
                y + 1,
                cum(out.net),
                cum(o2.net),
                cum(out.net) - cum(idx),
                cum(out.net) - ((1 + e.reindex(cal[win])).prod() - 1),
            )
        )
    r = pd.DataFrame(rows, columns=["jan", "net", "net2", "vs_idx", "vs_ew"]).set_index("jan")
    t = lambda x: x.mean() / x.std() * len(x) ** 0.5  # noqa: E731
    txt = (
        f"mean window {r.net.mean():.2%} (t {t(r.net):.1f}) 2x cost {r.net2.mean():.2%} | less index "
        f"{r.vs_idx.mean():+.2%} (t {t(r.vs_idx):.1f}) | less EW {r.vs_ew.mean():+.2%} (t {t(r.vs_ew):.1f}) | "
        f"2003-12 {r.vs_idx.loc[:2012].mean():+.2%} 2013-21 {r.vs_idx.loc[2013:].mean():+.2%} | without 2009 "
        f"{r.vs_idx.drop(2009, errors='ignore').mean():+.2%} | positive {int((r.vs_idx > 0).sum())}/{len(r)} "
        f"names {n:.0f}"
    )
    print("cf04", var, txt)
    lib.log("cf04", var, "Januaries 2004-2021", txt)


january("a_losers_half_last", 1, 0.5)
january("b_all_last", 1, None)
january("c_losers_third_fifth_last", 5, 1 / 3)
