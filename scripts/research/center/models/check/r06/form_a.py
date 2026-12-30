"""Independent rebuild of models-r06, form A, from the written rule alone.

Every market read is cut at 2021-12-31 inside the read call. Readings where the rule left
something open are marked CHOICE and listed in notes/models-r06_checker.md.
"""

import json
import os
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

STORE = Path(os.environ["QUANTDESK_STORE"]) / "ext"
CUT = pd.Timestamp("2021-12-31")
YEARS = range(2005, 2022)
FUNDS = (
    "Beta BetaFP BetaLiquidityPS BidAskSpread CoskewACX Coskewness DolVol High52 IdioVol3F "
    "IdioVolAHT Illiquidity MaxRet PriceDelayRsq PriceDelaySlope PriceDelayTstat RealizedVol "
    "ResidualMomentum ReturnSkew ReturnSkew3F VolMkt VolSD VolumeTrend betaVIX zerotrade1M "
    "zerotrade6M zerotrade12M"
).split()
SAME_MONTH = (
    "MomSeasonShort MomSeason MomSeason06YrPlus MomSeason11YrPlus MomSeason16YrPlus".split()
)


def read(path, filters=(), columns=None):
    return pd.read_parquet(
        STORE / path, columns=columns, filters=[("date", "<=", CUT), *filters]
    )


def load():
    doc = pd.read_parquet(STORE / "osap/clean/signaldoc.parquet")
    doc = doc[doc["Cat.Signal"] == "Predictor"].set_index("Acronym")
    p = read("osap/clean/ports_liqscreen_me_gt_nyse20pct.parquet", [("port", "==", "LS")])
    assert p.date.max() <= CUT

    def wide(col):
        return p.pivot(index="date", columns="signalname", values=col).set_axis(
            p.date.drop_duplicates().sort_values().dt.to_period("M"), axis=0
        )

    ret, nl, ns = wide("ret"), wide("Nlong"), wide("Nshort")
    good = (nl >= 20) & (ns >= 20) & ret.notna()
    return doc, ret.where(good), nl, ns, good


def first_day(name, months):
    """Long less short on the first date of each month in the daily file."""
    d = read(f"osap/clean/{name}.parquet",
             [("port", "==", "LS"), ("date", ">=", pd.Timestamp("2005-01-01"))])
    d["m"] = d.date.dt.to_period("M")
    d = d[d.date == d.groupby("m").date.transform("min")]
    return d.pivot(index="m", columns="signalname", values="ret").reindex(months)


def turnover(doc):
    """Share of one side renewed a month, by signal (a fraction)."""
    t = read("osap_costs/clean/turnover.parquet",
             [("date", ">=", pd.Timestamp("2005-01-01")), ("port", "in", ["1", "10"])])
    by_name = t.groupby("signalname").turn.mean() / 100
    period = doc["Portfolio Period"].fillna(1)
    kind = doc["Cat.Data"]

    def cls(s):
        if period[s] == 1:
            return "m_price" if kind[s] in ("Price", "Trading", "Options", "Event") else "m_other"
        return "quarter" if period[s] in (3, 6) else "year"

    found = {s: by_name[s] for s in doc.index if s in by_name.index}
    middle = pd.Series(found).groupby(cls).median()
    out = {}
    for s in doc.index:
        if s == "STreversal" or s in SAME_MONTH:
            out[s] = by_name["Mom1m"]
        else:
            out[s] = found.get(s, middle[cls(s)])
    out = pd.Series(out)
    info = {"found_by_name": len(found), "mom1m": float(by_name["Mom1m"]),
            "middle_signal": float(out.median()), "class_middle": middle.to_dict()}
    if not 0.05 <= out.median() <= 0.20:
        sys.exit("middle signal not between 5 and 20 per cent: stop")
    return out, info


def half_spread(year):
    if year <= 2005:
        return 0.0012
    if year <= 2007:
        return 0.0009
    if year <= 2009:
        return 0.0017
    return 0.0009


def ratio(x):
    return float(x.mean() / x.std(ddof=1) * np.sqrt(12))


def largest_loss(x):
    w = np.concatenate([[1.0], np.cumprod(1 + x.to_numpy())])
    s = np.concatenate([[0.0], np.cumsum(x.to_numpy())])
    return (float((w / np.maximum.accumulate(w) - 1).min()),
            float((s - np.maximum.accumulate(s)).min()))


def main(out_dir):
    doc, ret, nl, ns, good = load()
    months = pd.period_range("2005-01", "2021-12", freq="M")
    monthly = [s for s in ret.columns if doc["Portfolio Period"].fillna(1)[s] == 1]
    delayed = {}
    missing_day = {}
    for tag, name in (("delay", "daily_predictorvw"), ("delay_all", "daily_predictor")):
        d1 = first_day(name, months).reindex(columns=ret.columns)
        r = ret.loc[months].copy()
        missing_day[tag] = int((r[monthly].notna() & d1[monthly].isna()).sum().sum())
        r[monthly] = r[monthly] - d1[monthly].fillna(0)
        delayed[tag] = r
    delayed["published"] = ret.loc[months]

    turn, tinfo = turnover(doc)
    rf = read("french/clean/f-f_research_data_factors__factors_monthly.parquet",
              [("series", "==", "RF")])
    rf = pd.Series(rf.value.to_numpy(), index=pd.DatetimeIndex(rf.index).to_period("M"))
    size_n = nl["Size"] + ns["Size"]
    names = nl + ns

    book = pd.DataFrame(0.0, index=months, columns=list(delayed))
    gross = pd.Series(0.0, index=months)
    trade = pd.Series(0.0, index=months)
    kyear, years, maxshare = {}, {}, []
    for y in YEARS:
        hist = ret.loc[f"{y - 5}-01":f"{y - 1}-12"]
        assert len(hist) == 60
        sel = [s for s in ret.columns
               if doc.Year[s] <= y - 1 and s not in FUNDS and hist[s].count() >= 36]
        swing = hist[sel].std(ddof=1) * np.sqrt(12)
        size = np.minimum(0.10 / swing, 2.5)
        w = size / len(sel)
        in_y = months[months.year == y]
        live = good.loc[in_y, sel]
        weights = live.astype(float) * w
        for tag, r in delayed.items():
            book.loc[in_y, tag] = (r.loc[in_y, sel].fillna(0) * w).sum(axis=1)
        gross.loc[in_y] = weights.sum(axis=1)
        trade.loc[in_y] = 4 * half_spread(y) * 0.35 * (weights * (turn[sel] + 0.045)).sum(axis=1)
        contrib = (delayed["published"].loc[in_y, sel].fillna(0) * w).abs()
        maxshare.append(float((contrib.div(contrib.sum(axis=1), axis=0)).max().max()))

        # K: CHOICE M and n are read in December of the year before
        past_book = (hist[sel].fillna(0) * w).sum(axis=1)
        over = past_book.std(ddof=1) * np.sqrt(12) / float((size * swing).mean())
        dec = pd.Period(f"{y - 1}-12", "M")

        def k_of(m_names, roots, over=over):
            return float(0.8 * np.sqrt(m_names / roots.stack().mean() ** 2) * over)

        roots = np.sqrt(names[sel]).where(good[sel])
        kyear[y] = k_of(size_n[dec], roots.loc[[dec]])
        alt = {
            "june": k_of(size_n[pd.Period(f"{y}-06", "M")], roots.loc[[pd.Period(f"{y}-06", "M")]]),
            "year_mean": k_of(size_n.loc[in_y].mean(), roots.loc[in_y]),
            "sixty": k_of(size_n.loc[hist.index].mean(), roots.loc[hist.index]),
        }
        years[y] = {"signals": len(sel), "monthly": len(set(sel) & set(monthly)),
                    "live_mean": float(live.sum(axis=1).mean()), "K": kyear[y],
                    "book_over_parts": float(over),
                    "M": int(size_n[dec]), "n": float(roots.loc[dec].mean() ** 2),
                    "gross_mean": float(weights.sum(axis=1).mean()), **{"K_" + a: v
                                                                       for a, v in alt.items()}}

    k = pd.Series([kyear[m.year] for m in months], index=months)
    lefts = {"K": k, "max_K_055": k.clip(lower=0.55), "l025": k * 0 + 0.25,
             "june": pd.Series([years[m.year]["K_june"] for m in months], index=months),
             "year_mean": pd.Series([years[m.year]["K_year_mean"] for m in months], index=months),
             "sixty": pd.Series([years[m.year]["K_sixty"] for m in months], index=months)}
    short = (0.012 / 12 + rf.reindex(months)) * gross
    assert short.notna().all()

    series = pd.DataFrame(index=months)
    for tag in delayed:
        series[f"gross_{tag}"] = book[tag]
        for name, left in lefts.items():
            series[f"net_{name}_{tag}"] = book[tag] - trade - left * short
    series["dollars_short"] = gross
    series["trading_cost"] = trade
    series["short_cost_full"] = short
    series["K"] = k

    res = {}
    for col in series.columns[series.columns.str.startswith(("gross_", "net_"))]:
        x = series[col]
        late = x[x.index.year >= 2013]
        dd, dd_add = largest_loss(x)
        res[col] = {"ratio": ratio(x), "ratio_2013": ratio(late), "mean": float(x.mean() * 12),
                    "swing": float(x.std(ddof=1) * np.sqrt(12)), "largest_loss": dd,
                    "largest_loss_sum": dd_add, "n": int(x.count())}

    low = lambda stem, key: min(res[f"{stem}_published"][key], res[f"{stem}_delay"][key])  # noqa: E731
    before = low("gross", "ratio") >= 1.0 and low("gross", "ratio_2013") >= 0.75
    if not before or low("net_l025", "ratio") < 0.7:
        answer = "closed"
    elif low("net_max_K_055", "ratio") >= 0.7:
        answer = "open"
    else:
        answer = "hangs on the cancelling"

    meta = {
        "fixed_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "answer": answer, "before_conditions_hold": bool(before),
        "years": years, "turnover": tinfo, "monthly_signal_months_without_first_day": missing_day,
        "cost_a_year": {"trading": float(trade.mean() * 12), "short_full": float(short.mean() * 12),
                        "dollars_short_mean": float(gross.mean())},
        "largest_share_of_abs_parts": max(maxshare),
        "results": res,
    }
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    out_series = series.copy()
    out_series.index = series.index.to_timestamp(how="end").normalize()
    out_series.to_parquet(out / "form_a_monthly.parquet")
    (out / "form_a.json").write_text(json.dumps(meta, indent=1, default=float))
    print(json.dumps(meta, indent=1, default=float))


if __name__ == "__main__":
    main(sys.argv[1])
