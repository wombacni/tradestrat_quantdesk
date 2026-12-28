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


def checks(m: pd.DataFrame, folder) -> dict:
    """Section 4, before any return. (1) Nasdaq-100 days without a gap against the cross; (2, 3) soundness; the cases over 40%."""
    x = gl.openings(m)
    x = x.assign(base=od.base_price(x))[od.eligible(x)].reset_index(drop=True)
    x["gap"] = (x.open / x.base - 1) / x.atr
    q = x[x.ndx & x.cross.notna() & x.open.notna() & (x.gap.abs() <= g.CFG["yardstick"]["no_order_and_gap_under_atr"])]
    e = (q.open / q.cross - 1).abs() * g.BP
    o = od.orders(x)
    o["xi"] = o.index
    s = gc.soundness({"x": x, "orders": o})
    hand = x[(x.open / x.base - 1).abs() > g.CFG["signal"]["largest_move_seen"]][["date", "label", "base", "open", "lex"]].assign(verdict="")
    s.to_csv(folder / "check_soundness.csv", index=False)
    if not (folder / "over40.csv").exists():
        hand.to_csv(folder / "over40.csv", index=False)
    ny = s[(s.lex == "NYSE") & (s.grp == 0)].unsound
    r = {"Nasdaq-100 days without a gap": len(q), "within half a bp of the cross": float((e <= .5).mean()), "median difference, bp": float(e.median()),
         "no official opening, share of order days": float(x.open.iloc[o.xi].isna().mean()), "unsound on the NYSE": float(ny.iloc[0]) if len(ny) else np.nan,
         "NYSE may be frozen": bool(len(ny) and ny.iloc[0] <= g.CFG["false_prices"]["most_unsound_nyse"]), "openings over 40% to look at": len(hand),
         "unsound on the NYSE by the other rules": {k: float((~pr.sound(z, k)).mean()) for z in [x.iloc[o.xi][lambda v: (v.lex == "NYSE") & v.open.notna()]] for k in ("and", "largest")}}
    (folder / "checks.json").write_text(json.dumps(clean(r), indent=1))
    return r


def hand_list(folder) -> pd.DataFrame:
    """Every opening over 40% must have been looked at: `keep` or `out` in the column verdict."""
    f = folder / "over40.csv"
    if not f.exists():
        raise SystemExit("run `checks` first: the openings over 40% have not been listed")
    h = pd.read_csv(f, parse_dates=["date"], dtype={"verdict": str, "label": str})
    if not h.verdict.isin(["keep", "out"]).all():
        raise SystemExit(f"{(~h.verdict.isin(['keep', 'out'])).sum()} openings over 40% have no verdict (keep or out) in {f}")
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
    rf = rf(t["days"]) if callable(rf) else rf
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
    v = st.days_of(t["cases"], "net", len(t["days"]))
    daily = pd.DataFrame({"date": t["days"], "ret": p.net.to_numpy(), "ret_2x": p.net_2x.to_numpy(), "ret_gross": p.gross.to_numpy(), "exposure": (p.long + p.short).to_numpy(),
                          "net_exposure": (p.long - p.short).to_numpy(), "n_pos": p.n_pos.to_numpy(int), "rf": 0. if rf is None else rf, "lead_net_bp": v[0], "lead_long_bp": v[g.LONG], "lead_short_bp": v[g.SHORT]})
    daily.to_csv(store_folder / "daily.csv", index=False)
    rows = [("verdict", j["verdict"], f"cost at which the lead is zero {j['cost at which the lead is zero, bp']:.1f} bp")]
    rows += [(f"{r.group}: {r.cut}", text(r._asdict() | s7.iloc[i].to_dict()), "") for i, r in enumerate(s7.rename(columns=lambda c: c.replace(" ", "_")).itertuples(index=False))]
    rows += [(f"account, {r['form']}, cost {r['cost']}", text(r), "") for r in table.to_dict("records")]
    rows += [(f"Nasdaq-100, price: {k}", text(j["cross"][k] | {"net": j["cross"][k]["mean"]}), "") for k in ("official", "cross")]
    rows += [(f"NYSE, {k}, before cost", text(j["nyse"][k] | {"net": j["nyse"][k]["mean"]}), "") for k in ("sound", "unsound", "print is the largest", "the rest")]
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
