"""Development figures on real European funds and on the reconstructed series, to 2021-12-31 only.
Writes ``development.csv`` and ``development_falls.csv`` (statistics, no prices).
    python scripts/nl/tests_europe_smallcap_filter/develop.py"""

import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from tests_europe_smallcap_filter import funds, rules  # noqa: E402
from tests_europe_smallcap_filter.claims import boot, months  # noqa: E402
from tests_europe_smallcap_filter.select_form import EPISODES, episode, lib  # noqa: E402

CFG = funds.CFG
UNIT, DOUBLE = CFG["costs"]["unit"], CFG["costs"]["double"]
FORMS = (*CFG["forms"].values(), *CFG["beside"])


def series():
    """{line: (fund, signal frame, cash)} in daily euro returns. The signal of the real funds has
    the published market and overnight rate in front of their first day, from February 1999."""
    table, dropped = funds.development()
    pub = funds.published(funds.DEV_END)
    r = table.pct_change(fill_method=None)
    signal = funds.signal(r)
    out = {
        t: (r[t].dropna(), signal, r[CFG["cash"]].dropna())
        for t in CFG["funds"]
        if t != CFG["cash"]
    }
    both, charge = pub[["market", "cash"]], 0.003 / 252
    out["reconstructed"] = (pub["small"] - charge, both, pub["cash"])
    out["reconstructed market"] = (pub["market"] - 0.001 / 252, both, pub["cash"])
    return out, dropped


def figures(fund, whole, cash, form, a, z, bps=UNIT):
    b = fund.loc[a:z]
    c = cash.reindex(b.index).fillna(0.0)
    p = whole.reindex(b.index).ffill()
    e = p.mean(axis=1)
    net, years = rules.book(b, c, e, bps), rules.years(b.index)
    const = e.mean() * b + (1 - e.mean()) * c
    m, se, lo, hi = boot(months(net - const))
    s = rules.spells(p, b, c)
    done = s[~s["open"]]
    yearly = net.groupby(net.index.year).apply(lambda x: (1 + x).prod() - 1)
    high, low = rules.loss_dates(net)
    return {
        "from": b.index[0].date(),
        "to": b.index[-1].date(),
        "cagr": rules.cagr(net),
        "loss": rules.largest_loss(net),
        "high": high.date(),
        "low": low.date(),
        "worst_year": f"{yearly.idxmin()} {yearly.min():+.0%}",
        "share": e.mean(),
        "gain": m,
        "lo": lo,
        "hi": hi,
        "t": m / se,
        "const_cagr": rules.cagr(const),
        "const_loss": rules.largest_loss(const),
        "exits": s["weight"].sum() / years,
        "order_days": (e.diff().abs() > 1e-9).sum() / years,
        "higher": done.loc[done["fund"] > 0, "weight"].sum() / max(done["weight"].sum(), 1e-9),
        "false_cost": 100
        * ((done["fund"] - done["cash"]).clip(lower=0) * done["weight"]).sum()
        / years,
    }, net


def main():
    lines, dropped = series()
    print("dropped prints", {k: len(v) for k, v in dropped.items()})
    rows, falls, known = [], [], []
    for line, (fund, signal, cash) in lines.items():
        shares = next((s for held, s in known if held is signal), None)  # one shared signal
        if shares is None:
            shares = {f: rules.parts(signal, f) for f in FORMS}
            known.append((signal, shares))
        spans = [("2008", "2021"), ("2010", "2021"), ("2010", "2015"), ("2016", "2021")]
        if line.startswith("recon"):
            spans = [("2000", "2021"), ("2000", "2009"), *spans]
        for a, z in spans:
            if a == "2008" and fund.index[0] > pd.Timestamp("2008-03-01"):
                continue
            b = fund.loc[a:z]
            high, low = rules.loss_dates(b)
            y = b.groupby(b.index.year).apply(lambda x: (1 + x).prod() - 1)
            rows.append(
                {
                    "line": line,
                    "span": f"{a}-{z}",
                    "form": "held",
                    "bps": 0,
                    "from": b.index[0].date(),
                    "to": b.index[-1].date(),
                    "cagr": rules.cagr(b),
                    "loss": rules.largest_loss(b),
                    "high": high.date(),
                    "low": low.date(),
                    "worst_year": f"{y.idxmin()} {y.min():+.0%}",
                }
            )
            for form in FORMS:
                for bps in (UNIT, DOUBLE, 10):
                    rows.append(
                        {
                            "line": line,
                            "span": f"{a}-{z}",
                            "form": form,
                            "bps": bps,
                            **figures(fund, shares[form], cash, form, a, z, bps)[0],
                        }
                    )
        if line in (CFG["fund"], "reconstructed"):
            for form in FORMS:
                e = shares[form].mean(axis=1)
                net = rules.book(
                    fund, cash.reindex(fund.index).fillna(0.0), e.reindex(fund.index).ffill(), UNIT
                )
                for tag, (a, z) in EPISODES.items():
                    if fund.index[0] < pd.Timestamp(a):
                        x = episode(signal["market"], e, a, z)
                        out = e.loc[x["high"] : z]
                        back = out.index[(out > out.cummin()) & (out.cummin() < 1)]
                        q = net[(net.index > x["high"]) & (net.index <= x["low"])]
                        f = fund[(fund.index > x["high"]) & (fund.index <= x["low"])]
                        falls.append(
                            {
                                "line": line,
                                "form": form,
                                "episode": tag,
                                **x,
                                "share_at_high": e.loc[x["high"]],
                                "least_share": out.min(),
                                "first_back": back[0] if len(back) else pd.NaT,
                                "fund_to_low": (1 + f).prod() - 1,
                                "book_to_low": (1 + q).prod() - 1,
                                "fund_window": (1 + fund.loc[a:z]).prod() - 1,
                                "book_window": (1 + net.loc[a:z]).prod() - 1,
                            }
                        )
    m = lib.market()  # the US market, for the crash of 1987 (no European fund is that old)
    us = m.rename(columns={"mkt": "market", "rf": "cash"})
    for form in FORMS:
        e = rules.exposure(us, form)
        for tag, (a, z) in EPISODES.items():
            x = episode(us["market"], e, a, z)
            high = e.loc[x["high"]]
            falls.append({"line": "US", "form": form, "episode": tag, **x, "share_at_high": high})
    d, g = pd.DataFrame(rows), pd.DataFrame(falls)
    d.to_csv(HERE / "development.csv", index=False, float_format="%.4f")
    g.to_csv(
        HERE / "development_falls.csv", index=False, float_format="%.4f", date_format="%Y-%m-%d"
    )
    pd.set_option("display.width", 280, "display.max_columns", 60, "display.max_rows", 500)
    x = d[d["bps"].isin([0, UNIT])].drop(columns=["bps"])
    print(x.round(3).to_string(index=False))
    print(
        d[d["line"].isin([CFG["fund"], "reconstructed"]) & d["bps"].isin([DOUBLE, 10])][
            ["line", "span", "form", "bps", "cagr", "loss", "gain", "t"]
        ]
        .round(3)
        .to_string(index=False)
    )
    print(g.to_string(index=False, float_format="{:.3f}".format))


if __name__ == "__main__":
    main()
