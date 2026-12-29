"""Checker's own recomputation of masters-r03 step 1: cost of a round trip, costs only.

No price of an entry day is ever related to a price of the exit day. No price after 2021 is loaded.
Plan: docs/research/center/departments/masters/rounds/masters-r03.md, "Plan of step 1".

Run: python scripts/research_center.py run -- python scripts/research/center/masters/check_cost.py
Output (per side and per case) goes to the scratch folder given by CHECK_OUT.
"""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.dataset as ds

from quantdesk import minute_store, store

STORE = Path(os.environ["QUANTDESK_STORE"])
SCRATCH = Path("/private/tmp/claude-501/s/348917095205/scratchpad/masters-r03")
CASES = SCRATCH / "cost" / "cases.csv"
OUT = Path(os.environ.get("CHECK_OUT", SCRATCH / "check"))
END = pd.Timestamp("2021-12-31")
CLASSES = ["under 0.5", "0.5 to 1", "1 to 2", "2 to 5"]
CENT_HALF, COMMISSION = 0.005, 0.0035


def panel(name: str, labels: list[str]) -> pd.DataFrame:
    """One field of the checked daily panel, rows to 2021 only (filtered while reading)."""
    d = ds.dataset(STORE / "ext" / "us_panel" / f"{name}.parquet")
    df = d.to_table(columns=["date", *labels], filter=ds.field("date") <= END).to_pandas()
    if "date" in df.columns:
        df = df.set_index("date")
    assert df.index.max() <= END
    return df


def closing_prints() -> pd.DataFrame:
    """Largest closing print 6 of a label and day, else the largest M."""
    d = ds.dataset(STORE / "ext" / "alpaca_auctions" / "raw")
    flt = (ds.field("side") == "c") & (ds.field("date") <= "2021-12-31")
    df = d.to_table(columns=["label", "date", "c", "p", "s"], filter=flt).to_pandas()
    df = df[df["c"].isin(["6", "M"])]
    df["rank"] = (df["c"] == "M").astype(int)
    df = df.sort_values(["label", "date", "rank", "s"], ascending=[True, True, True, False])
    df = df.drop_duplicates(["label", "date"])
    df["date"] = pd.to_datetime(df["date"])
    return df.set_index(["label", "date"])[["p", "s", "c"]]


def spread_estimate(high: pd.Series, low: pd.Series, close: pd.Series, day: pd.Timestamp,
                    last_uses_day: bool = False, terms: int = 42) -> tuple[float, int]:
    """Abdi and Ranaldo over 42 sessions before ``day``; a term t needs the middle of t+1.

    Headline: both t and t+1 are before ``day``. ``last_uses_day``: t runs to the day before.
    """
    i = close.index.searchsorted(day)
    end = i + 1 if last_uses_day else i                 # rows [.., end) may be used
    sl = slice(max(end - terms - 1, 0), end)
    c = np.log(close.iloc[sl].to_numpy(float))
    m = (np.log(high.iloc[sl].to_numpy(float)) + np.log(low.iloc[sl].to_numpy(float))) / 2
    term = 4 * (c[:-1] - m[:-1]) * (c[:-1] - m[1:])
    term = term[np.isfinite(term)]
    if not len(term):
        return np.nan, 0
    return float(np.sqrt(max(term.mean(), 0.0))), len(term)


def minute_sides(label: str, days: list[pd.Timestamp], cal: pd.DataFrame) -> dict:
    """Per day: reference price, its five-minute average, and the minute-to-minute cost."""
    try:
        bars = minute_store.read_bars(label, start=min(days), end=max(days), source="alpaca",
                                      adjusted=False)
    except KeyError:
        return {}
    assert bars.empty or bars.index.max() <= END + pd.Timedelta(days=1)
    by_day = dict(tuple(bars.groupby(bars.index.normalize())))
    out = {}
    for day in days:
        b = by_day.get(day)
        if b is None or not len(b):
            continue
        close = cal.at[day, "close"]
        t, px = b.index, b["close"]
        last30 = px[(t >= close - pd.Timedelta(minutes=30)) & (t < close)]
        first, stop = close - pd.Timedelta(minutes=60), close - pd.Timedelta(minutes=10)
        window = px[(t >= first) & (t < stop)]
        how, use = "window", window
        if len(use) < 3:
            how, use = "session", px
        r = {"day_bars": len(px), "last": float(px.iloc[-1]), "move": np.nan, "move_from": ""}
        if len(use) >= 3:
            r["move"] = float((use / use.shift(1) - 1).abs().iloc[1:].mean())
            r["move_from"] = how
        if len(last30):
            r["ref"] = float(last30.iloc[-1])
            r["ref5"] = float(last30.iloc[-5:].mean())
        out[day] = r
    return out


def measure(keys: pd.DataFrame, stake: float, auc: pd.DataFrame, mins: dict, daily: dict,
            ref_col: str = "ref") -> pd.DataFrame:
    """One row per (label, day): raw cost of a covered side, or NaN with the reason."""
    rows = []
    for label, day in keys.itertuples(index=False):
        d = daily[label, day]
        m = mins.get(label, {}).get(day)
        a = auc.loc[(label, day)] if (label, day) in auc.index else None
        cost, rule, price = np.nan, "no minute bars", d["price"]
        big = a is not None and a["p"] * a["s"] >= 10 * stake
        if m is not None and big and ref_col in m:
            cost, rule, price = abs(a["p"] / m[ref_col] - 1), "auction", m[ref_col]
        elif m is not None:
            price = m["last"]
            if np.isfinite(m["move"]):
                cost, rule = m["move"], "move " + m["move_from"]
            else:
                rule = "under 3 trades"
        rows.append({"label": label, "day": day, "raw": cost, "rule": rule, "px": price,
                     "auc_p": np.nan if a is None else a["p"],
                     "auc_s": np.nan if a is None else a["s"],
                     "auc_c": "" if a is None else a["c"],
                     "ref": np.nan if m is None else m.get("ref", np.nan),
                     "day_bars": 0 if m is None else m["day_bars"], **d})
    return pd.DataFrame(rows)


def sides_of(cases: pd.DataFrame, meas: pd.DataFrame) -> pd.DataFrame:
    """Two sides per case (an empty exit: the entry side twice)."""
    out = []
    for which, col in (("entry", "entry"), ("exit", "exit_used")):
        x = cases[["case", "label", "cls", col, "exit"]].rename(columns={col: "day"})
        x["side"] = which
        x["copy"] = (which == "exit") & x["exit"].isna()
        out.append(x.drop(columns="exit"))
    return pd.concat(out).merge(meas, on=["label", "day"], how="left", validate="m:1")


# companies of the case list whose bars sit under a later symbol (found by matching daily closes,
# and by the name changes of the action feed). Used in the reconciliation only.
SUCCESSOR = {"BIOS": "OPCH", "SLD": "RC", "BDGE": "DCOM", "NCBS": "NIC", "CTRA@2020": "AMR"}


def with_successors(mins: dict, keys: pd.DataFrame, cal: pd.DataFrame, names: list[str]) -> dict:
    out = dict(mins)
    for old in names:
        days = list(keys[keys.label == old].day)
        out[old] = minute_sides(SUCCESSOR[old], days, cal)
    return out


def price_sides(s: pd.DataFrame, mode: str = "plan",
                est: str = "s") -> tuple[pd.DataFrame, pd.DataFrame]:
    """Rules 5 and 6. mode: plan, upper (half the estimate), attack (ratio even under 30 sides),
    class (one ratio a class, the quant's cheaper reading), class-attack (both)."""
    s = s.copy()
    s["covered"] = s["raw"].notna()
    floor = CENT_HALF / s["px"]
    s["cost"] = np.where(s["covered"], np.maximum(s["raw"], floor), np.nan)
    info = []
    for cls in CLASSES:
        inside = s["cls"] == cls
        cov, unc = inside & s["covered"], inside & ~s["covered"]
        n, mean_cost, mean_s = int(cov.sum()), s.loc[cov, "cost"].mean(), s.loc[cov, est].mean()
        own = s.loc[unc, est]
        half = mode == "upper" or (mode in ("plan", "class") and n < 30)
        if half:
            val = own / 2
        elif mode.startswith("class"):
            val = mean_cost * max(own.mean() / mean_s, 1.0)
        else:
            val = mean_cost * np.maximum(own / mean_s, 1.0).fillna(1.0)
        s.loc[unc, "cost"] = val
        info.append({"cls": cls, "covered_sides": n, "uncovered_sides": int(unc.sum()),
                     "mean_covered_cost": mean_cost, "mean_covered_s": mean_s,
                     "mean_uncovered_s": own.mean(), "no_estimate": int(own.isna().sum()),
                     "rule": "half" if half else "ratio"})
    s["cost"] = np.maximum(s["cost"], floor)
    return s, pd.DataFrame(info)


def per_case(s: pd.DataFrame) -> pd.DataFrame:
    g = s.assign(comm=COMMISSION / s["px"]).groupby("case")
    out = pd.DataFrame({"cost": g["cost"].sum() + g["comm"].sum(), "both": g["covered"].all(),
                        "n_unc": 2 - g["covered"].sum(), "cls": g["cls"].first(),
                        "label": g["label"].first(), "year": g["day"].min().dt.year,
                        "entry": g["day"].min()})
    return out


def show(title: str, s: pd.DataFrame, info: pd.DataFrame) -> pd.DataFrame:
    c = per_case(s)
    print(f"\n== {title}")
    print(f"mean {100 * c.cost.mean():.3f}%  median {100 * c.cost.median():.3f}%  cases {len(c)}")
    b = c[c.both]
    print(f"cases with both sides covered: {len(b)}, mean {100 * b.cost.mean():.3f}%, "
          f"median {100 * b.cost.median():.3f}%")
    print(f"uncovered sides {100 * (~s.covered).mean():.1f}% ({(~s.covered).sum()} of {len(s)})")
    t = c.groupby("cls")["cost"].agg(["size", "mean", "median"]).reindex(CLASSES)
    print((t.assign(mean=100 * t["mean"], median=100 * t["median"])).round(3).to_string())
    print(info.round(5).to_string(index=False))
    return c


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    cases = pd.read_csv(CASES, parse_dates=["entry", "exit"], dtype={"label": str},
                        keep_default_na=False, na_values={"exit": "", "early_end": ""})
    assert len(cases) == 1441 and cases.entry.max() <= END
    assert not (cases.exit > END).any()
    cases["exit_used"] = cases.exit.fillna(cases.entry)
    labels = sorted(cases.label.unique())
    price, high, low, close = (panel(n, labels) for n in ("price", "high", "low", "close"))
    cal = minute_store.sessions(end=END, source="alpaca")
    keys = pd.concat([cases[["label", "entry"]].rename(columns={"entry": "day"}),
                      cases[["label", "exit_used"]].rename(columns={"exit_used": "day"})])
    keys = keys.drop_duplicates().sort_values(["label", "day"]).reset_index(drop=True)

    daily = {}
    for label, day in keys.itertuples(index=False):
        p = price[label].loc[:day].dropna()
        s0, n0 = spread_estimate(high[label], low[label], close[label], day)
        s1, _ = spread_estimate(high[label], low[label], close[label], day, last_uses_day=True)
        s41, _ = spread_estimate(high[label], low[label], close[label], day, terms=41)
        daily[label, day] = {"price": float(p.iloc[-1]), "stale": bool(p.index[-1] != day),
                             "s": s0, "s_alt": s1, "s41": s41, "n_terms": n0}

    auc = closing_prints()
    have = {p.name for p in (STORE / "ext" / "alpaca_minutes" / "bars").iterdir()}
    mins = {}
    for label, g in keys.groupby("label"):
        if store.ticker_to_file(label) in have:
            mins[label] = minute_sides(label, list(g.day), cal)

    def run(stake=1700.0, ref_col="ref", mode="plan", est="s"):
        meas = measure(keys, stake, auc, mins, daily, ref_col)
        return price_sides(sides_of(cases, meas), mode, est)

    s, info = run()
    c = show("MAIN, stake 1700", s, info)
    s.to_csv(OUT / "my_sides.csv", index=False)
    c.to_csv(OUT / "my_case_costs.csv")
    print("\nrules of the sides:", s.rule.value_counts().to_dict())
    print("uncovered by rule:", s[~s.covered].rule.value_counts().to_dict())
    print("half-cent floor binds on", int((s.cost <= CENT_HALF / s.px * 1.000001).sum()), "sides")
    print("commission, mean round trip %:",
          round(100 * (COMMISSION / s.px).groupby(s.case).sum().mean(), 4))
    print("sides on a day without a panel price:", int(s.stale.sum()),
          " without estimate:", int(s.s.isna().sum()),
          " under 20 terms:", int((s.n_terms < 20).sum()))
    off = s[s.ref.notna() & ((s.ref / s.price - 1).abs() > 0.03)]
    print("minute reference over 3% from the panel price:", len(off))
    print(off[["label", "day", "ref", "price", "rule"]].drop_duplicates().to_string(index=False))
    far = s[(s.rule == "auction") & (s.raw > 0.10)]
    print("auction distances over 10%:", len(far))
    cv = s[s.covered]
    print("covered sides: mean cost by rule %:",
          (100 * cv.groupby("rule").cost.mean()).round(3).to_dict())
    codes = s[s.rule == "auction"].auc_c.value_counts().to_dict()
    print("auction code used on auction sides:", codes)

    print("\nby year:", (100 * c.groupby("year").cost.mean()).round(3).to_dict())
    mar = c[~((c.entry.dt.year == 2020) & (c.entry.dt.month == 3))]
    ex = s[(s.day.dt.year == 2020) & (s.day.dt.month == 3)].case.unique()
    print(f"without March 2020: by entry {100 * mar.cost.mean():.3f}%, "
          f"by either side {100 * c.drop(index=ex).cost.mean():.3f}%")

    for title, kw in (("stake 170", {"stake": 170.0}),
                      ("reference = mean of last five", {"ref_col": "ref5"}),
                      ("upper: uncovered at half the estimate", {"mode": "upper"}),
                      ("ATTACK: ratio also under 30 covered sides", {"mode": "attack"}),
                      ("alternative: estimate's last term uses the side day", {"est": "s_alt"})):
        sx, ix = run(**kw)
        cx = show(title, sx, ix)
        if title.startswith("ATTACK"):
            u = cx[cx.cls == "under 0.5"]
            print("attack, class under 0.5 mean:", round(100 * u.cost.mean(), 3))
            cov = sx[(sx.cls == "under 0.5") & sx.covered]
            days = len(cov[["label", "day"]].drop_duplicates())
            print("rests on covered sides:", len(cov), "(distinct label-days", days,
                  ", labels", cov.label.nunique(), ")")

    # the copy of an entry side counted once in the class means
    meas = measure(keys, 1700.0, auc, mins, daily)
    allsides = sides_of(cases, meas)
    s2, _ = price_sides(allsides[~allsides["copy"]])
    once = allsides[allsides["copy"]].merge(s2[s2.side == "entry"][["case", "cost", "covered"]],
                                            on="case")
    print("\ncopied sides counted once in the class means: mean",
          round(100 * per_case(pd.concat([s2, once])).cost.mean(), 3))

    def once_counted(use_mins, est="s", daily_price=False, mode="plan"):
        a = sides_of(cases, measure(keys, 1700.0, auc, use_mins, daily))
        if daily_price:                     # half cent and commission on the daily close
            a["px"] = a["price"]
        sx, _ = price_sides(a[~a["copy"]], mode=mode, est=est)
        cp = a[a["copy"]].merge(sx[sx.side == "entry"][["case", "cost", "covered"]], on="case")
        return per_case(pd.concat([sx, cp]))

    two = with_successors(mins, keys, cal, ["BIOS", "SLD"])
    print("\n== bridge to the quant's readings (each step added to the ones before)")
    for title, kw in (("copy once", {"use_mins": mins}),
                      ("+ BIOS and SLD from the successor", {"use_mins": two}),
                      ("+ estimate over 41 terms", {"use_mins": two, "est": "s41"}),
                      ("+ half cent and commission on the daily close",
                       {"use_mins": two, "est": "s41", "daily_price": True})):
        cx = once_counted(**kw)
        print(f"{title}: mean {100 * cx.cost.mean():.4f}%  median {100 * cx.cost.median():.4f}%")
        cx.to_csv(OUT / "my_case_costs_bridge.csv")

    every = with_successors(mins, keys, cal, list(SUCCESSOR))
    for mode in ("plan", "attack", "class", "class-attack"):
        cx = once_counted(every, est="s41", daily_price=True, mode=mode)
        print(f"quant's readings, all five renamed, {mode}: mean {100 * cx.cost.mean():.3f}%")
    sx, ix = price_sides(sides_of(cases, measure(keys, 1700.0, auc, every, daily)))
    show("all five renamed companies measured (my readings)", sx, ix)
    sx, ix = price_sides(sides_of(cases, measure(keys, 1700.0, auc, every, daily)), "attack")
    show("the same, ratio also under 30 covered sides", sx, ix)


if __name__ == "__main__":
    main()
