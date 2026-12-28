# ruff: noqa: E501
"""The program of `ef_gap_auction`.

python gap_run.py checks    before the freeze: the three checks of section 4 on the loaded auctions, and the list of openings over 40% to look at by
                            hand. Opening prints, crosses and sizes only; no price after an opening.
python gap_run.py run       after the freeze, once: everything of the plan. Stops without the head's freeze record.
"""

import hashlib
import json
import sys
import time

import gap_common as g
import gap_controls as gc
import gap_load as gl
import gap_morning as gm
import gap_orders as od
import gap_prints as pr
import gap_show as sh
import gap_stats as st
import numpy as np
import pandas as pd

RESULT = g.ROOT / "docs/research/next-level/results" / g.ID


def clean(v):
    """For JSON: plain numbers, rounded; the daily path stays out."""
    if isinstance(v, dict):
        return {str(k): clean(a) for k, a in v.items() if k != "path"}
    if isinstance(v, list | tuple):
        return [clean(a) for a in v]
    if isinstance(v, np.bool_ | bool):
        return bool(v)
    if isinstance(v, np.integer | int):
        return int(v)
    if isinstance(v, float | np.floating):
        return None if not np.isfinite(v) else round(float(v), 5)
    return v


def text(f: dict) -> str:
    keep = ("cases", "days", "before cost", "net", "error", "t", "return a year", "volatility", "largest loss")
    return ", ".join(f"{k} {f[k]:.4g}" for k in keep if k in f and isinstance(f[k], float | int) and np.isfinite(f[k]))


def losses(x: pd.DataFrame) -> pd.DataFrame:
    """What the repairs take out of the order days, in their order, as far as it can be known without a price after the print's own minute:
    (i), (ii) and (iii) whole; (iv) only for the close of the day before."""
    f = g.CFG["false_prices"]
    tol, opened = f["outside_minute_range_bp"] / g.BP, x.open.notna().to_numpy()
    with np.errstate(invalid="ignore"):
        steps = {"no auction data": x.no_data.to_numpy(bool), "no opening auction": ~opened & ~x.no_data.to_numpy(bool), "(i) print under a quarter of the usual one": opened & pr.small(x),
                 "(ii) outside its own minute and the one before": ((x.open < x.lo2 * (1 - tol)) | (x.open > x.hi2 * (1 + tol))).to_numpy(),
                 "(iii) raw step and panel step apart": ((x.raw_open / (x.raw_before - x["div"]) - 1 - x.gap_panel).abs() > f["overnight_step_points"] / 100).to_numpy(),
                 "(iv) closes of the day before apart": (x.apart_before > f["close_apart"]).to_numpy()}
    left, rows = np.ones(len(x), bool), []
    for name, bad in steps.items():
        gone = left & bad
        rows.append({"step": name, "order days": int(gone.sum()), "alone": int(bad.sum()), **{e: int((gone & (x.lex == e).to_numpy()).sum()) for e in ("NYSE", "NASDAQ")},
                     **{str(y): int((gone & (x.date.dt.year == y).to_numpy()).sum()) for y in sorted(x.date.dt.year.unique())}})
        left &= ~bad
    rows.append({"step": "left", "order days": int(left.sum()), "alone": len(x), **{e: int((left & (x.lex == e).to_numpy()).sum()) for e in ("NYSE", "NASDAQ")},
                 **{str(y): int((left & (x.date.dt.year == y).to_numpy()).sum()) for y in sorted(x.date.dt.year.unique())}})
    return pd.DataFrame(rows)


def checks(m: pd.DataFrame, folder) -> dict:
    """Section 4, before any return. (1) Nasdaq-100 days without a gap against the cross; (2, 3) size of the print against the usual one; what the repairs take
    out; the openings over 40%. Nothing later than the print's own minute is read except volumes to 9:44. Fills are not counted."""
    folder.mkdir(parents=True, exist_ok=True)
    x = gl.openings(m)
    x = x.assign(base=od.base_price(x))[od.eligible(x)].reset_index(drop=True)
    x["gap"] = (x.open / x.base - 1) / x.atr
    q = x[x.ndx & x.cross.notna() & x.open.notna() & (x.gap.abs() <= g.CFG["yardstick"]["no_order_and_gap_under_atr"])]
    e = (q.open / q.cross - 1).abs() * g.BP
    o = od.orders(x)
    o["xi"] = o.index
    s = gc.soundness({"x": x, "orders": o})
    s.to_csv(folder / "check_soundness.csv", index=False)
    over = (x.open / x.base - 1).abs() > g.CFG["signal"]["largest_move_seen"]
    need = np.unique(np.r_[o.xi.to_numpy(int), np.flatnonzero(over)])
    y = x.iloc[need]
    y = y.assign(apart_before=gl.closes_apart(y), **{c: v.to_numpy() for c, v in gl.night_steps(y).items()}, **{c: v.to_numpy() for c, v in gl.own_minutes(y).items()})
    y["order"] = np.isin(need, o.xi)
    lost = losses(y[y.order])
    lost.to_csv(folder / "check_repairs.csv", index=False)
    # the cases of repair (iii): does the step come from the close of the evening before (panel price against raw close) or from the factor of the day?
    z = y[y.order & ((y.raw_open / (y.raw_before - y["div"]) - 1 - y.gap_panel).abs() > g.CFG["false_prices"]["overnight_step_points"] / 100)]
    pd.DataFrame({"date": z.date, "label": z.label, "exchange": z.lex, "raw_step": z.raw_open / (z.raw_before - z["div"]) - 1, "panel_step": z.gap_panel, "second_source_step": z.gap_second, "official_step": z.open / z.base - 1,
                  "raw_close_before_over_panel_price": z.raw_before / z["last"] - 1, "closes_before_apart": z.apart_before}).round(4).to_csv(folder / "check_steps.csv", index=False)
    h = y[over.to_numpy()[need]]
    hand = pd.DataFrame({"date": h.date, "label": h.label, "list": h.grp, "exchange": h.lex, "order": h.order, "last_close": h["last"], "dividend": h["div"], "opening": h.open, "code": h.o_code, "size": h.o_size, "minute": h.o_min,
                         "share_of_usual_size": h.o_size / h.usual, "gap": h.open / h.base - 1, "gap_raw_daily": h.raw_open / (h.raw_before - h["div"]) - 1, "gap_panel": h.gap_panel, "gap_second_source": h.gap_second,
                         "gap_premarket_927": h.pre_927 / h.base - 1, "results_known": h.res_known, "other_filing": h.other_8k, "verdict": "", "second_source": "", "reason": ""}).round(4)
    f = folder / "over40.csv"
    if f.exists() and pd.read_csv(f).get("verdict", pd.Series(dtype=str)).notna().any():
        f = folder / "over40_new.csv"                                                     # decisions already made are not overwritten
    hand.to_csv(f, index=False)
    by = s[s.by == "exchange"].set_index("lex")
    r = {"Nasdaq-100 days without a gap": len(q), "of them more than half a bp from the cross": int((e > .5).sum()), "order days": len(o),
         "print under a quarter of the usual one, order days": {k: int(by["print under a quarter of the usual"][k]) for k in by.index}, "no usual size known": int(by["no usual size"].sum()),
         "neither the print's minute nor the one before has a bar": int((y[y.order].lo2.isna() & y[y.order].open.notna()).sum()), "more traded later (description), share": {k: float(by["more traded later, %"][k]) / 100 for k in by.index},
         "openings over 40%, all eligible stocks": len(h), "of them order days": int(h.order.sum()), "list for the hand": f.name}
    (folder / "checks.json").write_text(json.dumps(clean(r), indent=1))
    return r


def hand_list(folder) -> pd.DataFrame:
    """Every opening over 40% must have been looked at: `keep` or `out` in the column verdict; `out` only where a second source shows a fault of the
    data, with the reason in the file (point 13)."""
    f = folder / "over40.csv"
    if not f.exists():
        raise SystemExit("run `checks` first: the openings over 40% have not been listed")
    h = pd.read_csv(f, parse_dates=["date"], dtype={"verdict": str, "label": str})
    if not h.verdict.isin(["keep", "out"]).all():
        raise SystemExit(f"{(~h.verdict.isin(['keep', 'out'])).sum()} openings over 40% have no verdict (keep or out) in {f}")
    if (h.reason.isna() | (h.reason.astype(str).str.strip() == ""))[h.verdict == "out"].any():
        raise SystemExit(f"an opening is taken out without a reason in {f}")
    return h[h.verdict == "out"]


def versions() -> list[str]:
    """State of the data the run read. The auctions are not in config/datasets.yaml yet: their code is made here from names and contents."""
    from quantdesk import data_version

    h = hashlib.sha256()
    for f in sorted((g.store() / "ext/alpaca_auctions/raw").glob("*.parquet")):
        h.update(f.name.encode() + hashlib.sha256(f.read_bytes()).digest())
    return [f"alpaca_auctions@{h.hexdigest()[:8]}", *[data_version.current(n).code for n in ("alpaca_daily", "us_panel", "databento", "alpaca_minutes")]]


def full(x: pd.DataFrame, store_folder, result_folder, spy=None, rf=None, log=None) -> dict:
    """The whole output for one market table: tables, result.json, daily series, a log row a look."""
    result_folder.mkdir(parents=True, exist_ok=True)
    store_folder.mkdir(parents=True, exist_ok=True)
    t = gc.test(x)
    j = gc.judge(t)
    rf = rf(t["calendar"]) if callable(rf) else rf
    s7, n, a = sh.section7(t), sh.counts(t), sh.accounts(t, spy, rf)
    table, paths = a
    y = s7[s7.group == "year"]
    j["years"] = {"above zero, net": int((y["net"] > 0).sum()), "of": len(y)}
    j["names"], j["soundness"] = sh.names(t), gc.soundness(t).to_dict("records")
    s7.round(3).to_csv(result_folder / "cuts.csv", index=False)
    n.round(3).to_csv(result_folder / "counts.csv", index=False)
    table.round(4).to_csv(result_folder / "account.csv", index=False)
    (result_folder / "result.json").write_text(json.dumps(clean(j), indent=1))
    p = paths[g.CFG["account"]["sizes_usd"][0]]
    v = {k: pd.Series(q, t["days"]).reindex(t["calendar"]).to_numpy() for k, q in st.days_of(t["cases"], "net", len(t["days"])).items()}
    daily = pd.DataFrame({"date": t["calendar"], "ret": p.net.to_numpy(), "ret_2x": p.net_2x.to_numpy(), "ret_gross": p.gross.to_numpy(), "exposure": (p.long + p.short).to_numpy(),
                          "net_exposure": (p.long - p.short).to_numpy(), "n_pos": p.n_pos.to_numpy(int), "rf": 0. if rf is None else rf, "lead_net_bp": v[0], "lead_long_bp": v[g.LONG], "lead_short_bp": v[g.SHORT]})
    daily.to_csv(store_folder / "daily.csv", index=False)
    rows = [("verdict", j["verdict"], f"cost at which the lead is zero {j['cost at which the lead is zero, bp']:.1f} bp")]
    rows += [(f"{r.group}: {r.cut}", text(r._asdict() | s7.iloc[i].to_dict()), "") for i, r in enumerate(s7.rename(columns=lambda c: c.replace(" ", "_")).itertuples(index=False))]
    rows += [(f"account, {r['form']}, cost {r['cost']}", text(r), "") for r in table.to_dict("records")]
    rows += [(f"Nasdaq-100, price: {k}", text(j["cross"][k] | {"net": j["cross"][k]["mean"]}), "") for k in ("official", "cross")]
    if log:
        log(rows)
    j["looks"], j["rows"] = len(rows), rows
    return j


def main(argv) -> int:
    t0 = time.time()
    if argv[:1] == ["checks"]:
        print(json.dumps(clean(checks(gm.build(), g.out())), indent=1))
    elif argv[:1] == ["run"]:
        row = g.require_freeze()
        out = hand_list(g.out())
        m = gm.build()
        m = m[~pd.MultiIndex.from_frame(m[["date", "label"]]).isin(pd.MultiIndex.from_frame(out[["date", "label"]]))]
        x = gl.market_table(m.reset_index(drop=True))
        x.to_parquet(g.out() / "market.parquet", compression="zstd", index=False)
        codes = versions()
        j = full(x, g.out(), RESULT, gl.spy(), gl.tbills, lambda rows: g.log(rows, "development, frozen plan", dataset=", ".join(codes)))
        (RESULT / "versions.json").write_text(json.dumps(codes, indent=1))
        print("frozen at", row["commit"][:10], "|", j["verdict"], "|", j["looks"], "looks")
    else:
        print(__doc__)
        return 1
    print("seconds", round(time.time() - t0))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
