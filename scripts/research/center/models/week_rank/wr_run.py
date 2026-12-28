"""ml_coin_week_rank, step 1: all 28 forms, the figures, the nine hurdles, the verdict.

    P="python scripts/research_center.py run -- <python>"
    $P scripts/research/center/models/week_rank/wr_run.py --made-up <new folder> [--edge 0.004]
    $P scripts/research/center/models/week_rank/wr_run.py --real [--again "<fault that was mended>"]

--made-up writes a store of its own into the folder and walks the same path on it; nothing of it
reaches the repository. --real stops unless the plan is frozen as it stands and settings and code
are those of the frozen commit. It runs once. A row "run started" goes into trials.csv before the
first figure is computed, the rows of the 28 forms before any figure is printed or saved. A repeat
needs --again; its reason stands in every row, and the files of the run before are set aside.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import shutil
import time
from pathlib import Path

import numpy as np
import pandas as pd
import wr_engine as we
import wr_figures as wf
import wr_inputs as wi
import wr_madeup as mu
import wr_settings as st
import wr_sister as ws
from crypto_base import tables
from tests_crypto_models.features import ranks

OUT = st.ROOT / "docs" / "research" / "next-level" / "results" / st.ID
TRIALS = st.HERE.parent / "trials.csv"
TEAM = "research center, models (quant)"
ROUND = "models-r02"
DATASET = "stored forecasts of crypto_models; ext/crypto_archive (Binance USD-margined perpetuals)"

# number -> (name, what it is, role); the list of section 5, nothing more
FORMS = {
    1: ("published, yearly", "published spread again, yearly fits; by year", "hurdle 9; described"),
    2: ("published, monthly", "published spread again, monthly fits; by year",
        "hurdle 9; described"),
    3: ("main", "main form", "hurdles 1, 3, 6, 8"),
    4: ("main, 10 bp", "main form at 10 bp", "hurdle 1"),
    5: ("main, 10 bp, twice the spread", "main form at 10 bp and twice the half-spread",
        "described"),
    6: ("safe form", "net positions, cap 4%, margin 40%, forced closing, free cash", "hurdle 2"),
    7: ("cap alone", "main form with the cap", "described"),
    8: ("forced closing alone", "main form with margins and forced closing", "described"),
    9: ("monthly fits", "main form on the monthly fits", "described"),
    **{10 + i: (f"{h:02d}:00 alone", "seven parts of one decision hour", "hurdle 7")
       for i, h in enumerate((0, 4, 8, 12, 16, 20))},
    16: ("60 largest", "main form on the 60 largest perpetuals", "hurdle 4"),
    17: ("rest book", "eight signals taken out one by one", "hurdle 5"),
    18: ("known part", "mean rank of the eight signals", "described"),
    19: ("B", "our forecasts, common coins, our form", "ladder"),
    20: ("C daily", "our forecasts, common coins, her construction, daily", "ladder, hurdle 9"),
    21: ("C half way", "the same, half of the way a day", "ladder, hurdle 9"),
    22: ("D daily", "her trees, common coins, her construction, daily", "ladder, hurdle 9"),
    23: ("D half way", "the same, half of the way a day", "ladder, hurdle 9"),
    24: ("D0 daily", "her trees, her 60 coins, her span, daily", "hurdle 9"),
    25: ("D0 half way", "the same, half of the way a day", "hurdle 9"),
    26: ("E", "her trees, common coins, our form", "ladder"),
    27: ("filled 24 hours later", "main form, every fill a day later", "hurdle 9"),
    28: ("trees alone", "main form on the forecasts of the trees", "described"),
}


# ----------------------------------------------------------------------------------- the gate
def gate() -> dict | None:
    """THE GATE. Books and outcomes exist only on a made-up store or under a frozen plan."""
    return None if mu.is_made_up() else st.require_go()


def started(row: dict, again: str | None) -> None:
    """A real run leaves its row before it computes anything, also if it dies later."""
    mark = f"run started: {st.ID}"
    with TRIALS.open(newline="") as f:
        before = sum(x["params"] == mark for x in csv.DictReader(f))
    if before and not again:
        raise SystemExit(f"{before} real run(s) started before (--again <reason> to repeat)")
    with TRIALS.open("a", newline="") as f:
        csv.writer(f, lineterminator="\n").writerow(
            [pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S"), ROUND, "quant", st.ID, mark, DATASET,
             "2022-01-01 to 2024-12-31", "dev", "none",
             f"code {row['commit'][:10]}; run {before + 1}; {again or 'first run'}"])


def set_aside(folder: Path) -> None:
    """Move the files of an earlier run into a folder of their own; nothing is written over."""
    old = [p for p in folder.glob("*") if p.is_file()] if folder.exists() else []
    if old:
        n = 1 + sum(p.is_dir() and p.name.startswith("run_") for p in folder.glob("*"))
        (folder / f"run_{n}").mkdir()
        for p in old:
            p.rename(folder / f"run_{n}" / p.name)


def rules(cfg: dict, **more) -> we.Rules:
    r = {"parts": len(cfg["hours"]) * cfg["hold_days"], "hold": 24 * cfg["hold_days"],
         "wait": 1 + cfg["fill_after_hours"], "fee": cfg["fee_bp"] / 1e4,
         "no_spread": cfg["half_spread_missing_bp"] / 1e4, "end_times": cfg["end_cost_times"]}
    return we.Rules(**(r | more))


def safe_rules(cfg: dict, cap: bool, closing: bool) -> we.Rules:
    s = cfg["safe"]
    more = {"cap": s["cap_of_equity"]} if cap else {}
    if closing:
        more |= {"margin": s["margin_of_value"], "close_at": s["close_at_move"]}
    if cap and closing:
        more |= {"free": s["most_margin_of_equity"]}
    return rules(cfg, **more)


# --------------------------------------------------------------------------------- everything
def measure(cfg: dict, work: Path, say=print, again: str | None = None) -> tuple[dict, dict]:
    """(result, daily series by form). ``work``: a new scratch folder in the store."""
    row = gate()
    if row is not None:
        started(row, again)
    a, z = cfg["evaluate"]["start"], cfg["evaluate"]["end"]
    sis = cfg["sister"]
    start = pd.Timestamp("2021-12-31 01:00")
    frames, books, res = {}, {}, {"forms": {}, "checks": {}}

    def keep(name, frame, first=a, last=z):
        frames[name] = frame
        res["forms"][name] = wf.figures(frame, first, last)

    # ------------------------------------------ the unfilled tables: checks 1 and 2, her own span
    um = wi.unfilled()
    s = wi.steps(cfg, um)
    res["checks"]["published"] = {x: wf.published(s, x) for x in cfg["fits"].values()}
    top, low = wi.fifths(s.score(s.mix(cfg["fits"]["main"])), s.step4, cfg)
    m = wi.market(um, start)
    o = wi.orders(s, top, low, m, [0])
    b = we.run(m, o, rules(cfg, parts=cfg["hold_days"]))
    res["checks"]["parts"] = wf.parts_against_published(b, m, o, s, top, low)
    say("unfilled tables: published spreads and parts")
    del s, m, o, b, top, low
    panels = ws.Panels(None, work / "unfilled")
    p = panels.get(0)
    t = ws.trees(p, sis["start"][:7], sis["end"][:7])
    for k, x in ws.her_way(t["pred"], t["ok"], t, p, sis["start"][:7]).items():
        keep(f"D0 {k}", x, sis["start"], sis["end"])
    panels.close()
    say("her trees on her own span")

    # --------------------------------------------------------------------- the filled tables
    um = wi.filled(cfg)
    s = wi.steps(cfg, um)
    m = wi.market(um, start)
    days = pd.date_range("2022-01-01", z)
    main_fits, hours = cfg["fits"]["main"], cfg["hours"]
    mix = s.mix(main_fits)
    final = s.score(mix)

    def book(name, score, use=None, r=None, at=hours, first=a, last=z):
        t_, l_ = wi.fifths(score, s.step4 if use is None else use, cfg)
        books[name] = b = we.run(m, wi.orders(s, t_, l_, m, at), r or rules(cfg))
        keep(name, b.frame(), first, last)
        return b
    main = book("main", final)
    say("main form")
    harsh = cfg["fee_bp_harsh"] / 1e4
    book("main, 10 bp", final, r=rules(cfg, fee=harsh))
    book("main, 10 bp, twice the spread", final, r=rules(cfg, fee=harsh, spread_times=2.0))
    for name, cap, closing in (("safe form", True, True), ("cap alone", True, False),
                               ("forced closing alone", False, True)):
        b = book(name, final, r=safe_rules(cfg, cap, closing))
        on = b.days >= a
        res.setdefault("safe", {})[name] = {
            "forced_closings": len(b.forced), "money_lost_in_them": float(sum(
                x[2] / b.equity[(b.days <= (m.times[x[0]] - wi.HOUR)).sum()] for x in b.forced)),
            "closings_owed_to_an_old_entry_price": sum(not x[3] for x in b.forced),
            "money_lost_in_those": float(sum(
                x[2] / b.equity[(b.days <= (m.times[x[0]] - wi.HOUR)).sum()]
                for x in b.forced if not x[3])),
            "days_scaled": len(set(b.scaled)), "margin_mean": float(b.margins[on, 0].mean()),
            "margin_largest": float(b.margins[on, 1].max()),
            "largest_short": float(b.short[on].max()), "counts": b.counts}
    book("monthly fits", s.score(s.mix(cfg["fits"]["beside"])))
    alone = rules(cfg, parts=cfg["hold_days"])
    for h in hours:
        book(f"{h:02d}:00 alone", final, r=alone, at=[h])
    book("60 largest", final, s.largest(cfg["largest_perpetuals"]))
    book("filled 24 hours later", final, r=rules(cfg, wait=1 + cfg["fill_after_hours"]
                                                 + cfg["filled_late_hours"]))
    book("trees alone", s.score(s.mix(main_fits, ("M1",))))
    say("forms from the forecasts alone")

    # -------------------------------------------------------------- the sister on filled tables
    panels = ws.Panels(um, work / "filled")
    eight = ws.eight(panels, s, hours)
    ranked = [ranks(x, s.step4) for x in eight.values()]
    book("rest book", s.score(mix, s.step4, ranked))
    known = np.where(s.step4, np.mean([np.nan_to_num(x) for x in ranked], axis=0), np.nan)
    book("known part", s.score(known, s.step4))
    res["missing_signals"] = {k: float(np.isnan(x[s.step4]).mean()) for k, x in eight.items()}
    say("rest book, known part")
    p = panels.get(0)
    t = ws.trees(p, a[:7], z[:7])
    ends = ("2022-01-08", sis["end"])
    hers = ws.from_perpetuals(t["pred"], s)
    common = s.step4 & (ws.from_perpetuals(t["ok"].astype(float), s) > 0) & np.isfinite(hers)
    on_her = ws.onto_perpetuals(np.where(common, 1.0, np.nan), s, p["close"].index,
                                p["close"].columns).notna()
    ours = ws.onto_perpetuals(mix, s, p["close"].index, p["close"].columns)
    for k, x in ws.her_way(ours, on_her, t, p, "2022-01-01").items():
        keep(f"C {k}", x, *ends)
    for k, x in ws.her_way(t["pred"], on_her, t, p, "2022-01-01").items():
        keep(f"D {k}", x, *ends)
    book("B", final, common, alone, [0], *ends)
    book("E", s.score(hers, common), common, alone, [0], *ends)
    rungs = {k: res["forms"][k] for k in ("B", "C daily", "C half way", "D daily", "D half way",
                                          "E")}
    res["ladder"] = wf.ladder(rungs | {"A": wf.figures(frames["00:00 alone"], *ends)})
    res["ladder"]["common_coins_a_day"] = float(common[s.times.hour == 0].sum(axis=1).mean())
    res["checks"]["ranking"] = wf.rank_difference(s, mix, hers, common, cfg)
    say("the ladder")
    two, _ = ws.two_books(panels, um)
    panels.close()

    # ----------------------------------------------------------------- beside the main form
    mean = wf.mean_coin(s, m, days)
    assets = wi.coins("um")["asset"].to_numpy()
    net = main.frame()["net"]
    res["interval"] = wf.interval(net.loc[a:z], cfg)
    res["inside"] = wf.inside(main, s, mean, assets, cfg)
    res["beyond"] = wf.beyond(net, two, mean, cfg)
    _, after = wf.week_later(s)
    res["ranking_by_year"] = wf.by_year(s, wf.correlation(final, after, s.step4))
    res["worst_fifth_had_fallen"] = wf.fallen(s, wi.fifths(final, s.step4, cfg)[1])
    res["beside"] = beside(s, m, two["trend"], a, z)
    sizes = pd.DataFrame({"n": s.step4.sum(axis=1), "side": wi.fifths(final, s.step4, cfg)[0].sum(
        axis=1)}).groupby(np.asarray(s.times.year)).mean()
    res["coins_a_decision"] = {int(y): {"step 4": float(r.n), "a side": float(r.side)}
                               for y, r in sizes.iterrows()}
    res["hurdles"] = wf.hurdles(res, cfg)
    res["verdict"] = wf.verdict(res["hurdles"], cfg["gate"])
    say("done")
    return res, frames


def beside(s: wi.Steps, m: we.Market, trend: pd.Series, a, z) -> dict:
    """Bitcoin (spot), the coin trend and SPY over the same days."""
    from quantdesk import store

    w = s.grid.w
    level = w.spot.level[:, w.spot.col(w.code("BTC"))]
    at = pd.Series(level, w.spot.times)
    at = at[at.index.hour == 0]
    btc = at.pct_change().shift(-1).dropna()
    path = store.daily_path("SPY")
    spy = pd.read_parquet(path, columns=["close"], filters=[("date", "<=", pd.Timestamp(z))])
    st.refuse_late(spy.index, "SPY")
    spy = spy["close"].sort_index().pct_change().dropna()
    out = {}
    for name, x, n in (("Bitcoin", btc, 365), ("coin trend", trend, 365), ("SPY", spy, 252)):
        x = x.loc[a:z]
        out[name] = {"days": len(x), "return": float(x.mean() * n),
                     "volatility": float(x.std() * n**0.5),
                     "sharpe": float(x.mean() / x.std() * n**0.5),
                     "largest_loss": wf.largest_loss(x)}
    return out


# ------------------------------------------------------------------------------ what is written
def plain(x):
    """JSON without NaN: a missing number is null."""
    if isinstance(x, dict):
        return {str(k): plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [plain(v) for v in x]
    if isinstance(x, (bool, np.bool_)):
        return bool(x)
    if isinstance(x, (int, np.integer)):
        return int(x)
    if isinstance(x, (float, np.floating)):
        return float(x) if math.isfinite(x) else None
    return x


def small_tables(res: dict) -> dict[str, pd.DataFrame]:
    """Statistics only: no price and no daily value."""
    f = pd.DataFrame(res["forms"]).T.rename_axis("form").reset_index()
    number = {v[0]: k for k, v in FORMS.items()}
    f.insert(0, "number", f["form"].map(number))
    h = pd.DataFrame([{"hurdle": x["hurdle"], "name": x["name"], "met": x["met"], **c}
                      for x in res["hurdles"] for c in x["conditions"]])
    months = pd.Series(res["inside"]["months"], name="net").rename_axis("month").reset_index()
    return {"forms": f.sort_values("number"), "hurdles": h, "months": months}


def rows_of(res: dict) -> list[tuple[int, str, float, str]]:
    """(number, name, Sharpe ratio, note) of the 28 forms."""
    out = []
    for n, (name, what, role) in FORMS.items():
        if n <= 2:
            x = res["checks"]["published"][name.split(", ")[1]]
            out.append((n, name, math.nan, f"{what}; {x['spread']:.2f} bp a week; {role}"))
        else:
            x = res["forms"][name]
            out.append((n, name, x["sharpe"], f"{what}; return {x['return']:.4f} a year, largest "
                        f"loss {x['largest_loss']:.4f}; {role}"))
    return out


def register(res: dict, cfg: dict, row: dict) -> None:
    """28 rows in the bench's register and in the department's trials.csv."""
    from bench import registry
    from bench.engine import RunInfo

    rows, span = rows_of(res), (cfg["evaluate"]["start"], cfg["evaluate"]["end"])
    own = {"code": row["commit"][:10], "plan": row["sha256"][:10]}
    if res.get("again"):
        own["again"] = res["again"]
        rows = [(n, name, x, f"{note}; again: {res['again']}") for n, name, x, note in rows]
    registry.record_many([(RunInfo(TEAM, st.ID, f"form {n}", "dev", {"form": name, **own}),
                           res["dataset"], span, x, note) for n, name, x, note in rows])
    today = pd.Timestamp.now().strftime("%Y-%m-%d")
    with TRIALS.open("a", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows(
            [today, ROUND, "quant", st.ID, f"form {n}: {name}", res["dataset"],
             f"{span[0]} to {span[1]}", "dev", "" if math.isnan(x) else f"{x:.3f}", note]
            for n, name, x, note in rows)


def daily_series(res: dict, frames: dict, cfg: dict) -> pd.DataFrame:
    """For the strategy record: net, at double cost, T-bill rate, exposure; main and safe form. The
    capital behind the perpetuals earns nothing in ``net``: its Sharpe ratio is that of the
    positions, as with the other books on margin."""
    a, z = cfg["evaluate"]["start"], cfg["evaluate"]["end"]
    rf = tables.bills("2024-12-31")
    out = []
    for name in ("main", "safe form"):
        f = frames[name].loc[a:z]
        out.append(pd.DataFrame({"date": f.index, "form": name, "net": f["net"].to_numpy(),
                                 "net_2x": (f["net"] - f["cost"]).to_numpy(),
                                 "gross": (f["net"] + f["cost"]).to_numpy(),
                                 "rf": rf.reindex(f.index).to_numpy(),
                                 "exposure": f["exposure"].to_numpy()}))
    return pd.concat(out, ignore_index=True)


def save(res: dict, frames: dict, cfg: dict, out: Path, series: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    series.mkdir(parents=True, exist_ok=True)
    (out / "result.json").write_text(json.dumps(plain(res), indent=1, allow_nan=False) + "\n")
    for name, t in small_tables(res).items():
        t.to_csv(out / f"{name}.csv", index=False, float_format="%.6f")
    daily_series(res, frames, cfg).to_parquet(series / "daily.parquet", index=False)
    pd.DataFrame({k: f["net"] for k, f in frames.items()}).to_parquet(series / "all_forms.parquet")


def files_read(cfg: dict) -> dict[str, str]:
    """The code of the development tables and the hash of the forecasts. Stops if the tables are
    not those the forecasts were made from."""
    from crypto_base.settings import CONFIG as BASE

    version = tables.version()
    if version != BASE["data_version"]:
        raise SystemExit(f"the development tables are {version}, not {BASE['data_version']}")
    with (st.store() / cfg["forecasts"]).open("rb") as f:
        return {"tables": version, "forecasts": hashlib.file_digest(f, "sha256").hexdigest()}


def tell(res: dict) -> None:
    v = res["verdict"]
    print(f"{res['data']} | {v['verdict']}: {v['said']} | missed {v['missed'] or 'none'}")
    for name in ("main", "safe form", "rest book"):
        x = res["forms"][name]
        print(f"  {name}: {x['return']:.1%} a year, largest loss {x['largest_loss']:.1%}, "
              f"Sharpe ratio {x['sharpe']:.2f}, volatility {x['volatility']:.1%}")
    for h in res["hurdles"]:
        print(f"  {h['hurdle']} {'yes' if h['met'] else 'NO '} {h['name']}: " + "; ".join(
            f"{c['what']} {c['value']:.3f} ({c['needed']})" for c in h["conditions"]))


# ------------------------------------------------------------------------------- command line
def made_up_config(cfg: dict) -> dict:
    """The settings of the plan with one change: a made-up market has 45 perpetuals, so its
    "largest" are 25. The published figures are not those of this market: hurdle 9 must fail."""
    return cfg | {"largest_perpetuals": 25}


def main(argv: list[str] | None = None) -> dict:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    what = ap.add_mutually_exclusive_group(required=True)
    what.add_argument("--real", action="store_true")
    what.add_argument("--made-up", type=Path, metavar="FOLDER")
    ap.add_argument("--edge", type=float, default=0.004, help="made up: drift a day of the score")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--coins", type=int, default=46, help="made up: size of the market")
    ap.add_argument("--again", help="real: the fault that was mended; both rows are kept")
    a = ap.parse_args(argv)
    st.quiet()
    began, cfg = time.time(), st.config()

    def say(text):
        now, most = st.memory()
        print(f"{time.time() - began:5.0f} s  {now:.1f} GB (most {most:.1f})  {text}", flush=True)
    if a.real:
        row = st.require_go()
        if mu.is_made_up():
            raise SystemExit("this store is made up")
        if not a.again:
            st.stop_if_done(OUT)
        series = st.store() / cfg["out"]
        if (series / "work").exists() or ((series / "daily.parquet").exists() and not a.again):
            raise SystemExit(f"{series} holds the files of a run")
        files = files_read(cfg)
        say("the plan is frozen, the tables are those of the forecasts")
    else:
        mu.write(a.made_up, edge=a.edge, seed=a.seed, coins=a.coins)
        cfg, row, files = made_up_config(cfg), None, {}
        series = a.made_up / "series"
        say("made-up store written")
    try:
        res, frames = measure(cfg, series / "work", say, a.again)
    finally:
        shutil.rmtree(series / "work", ignore_errors=True)
    res |= {"id": st.ID, "data": "real, 2022 to 2024" if a.real else "MADE UP", "files": files,
            "dataset": f"{DATASET} [{files.get('tables', 'made up')}]", "again": a.again,
            "seconds": time.time() - began, "memory_gb": st.memory()[1]}
    if a.real:
        res["frozen"] = {k: row[k] for k in ("sha256", "commit", "time") if k in row}
        register(res, cfg, row)
        for folder in (OUT, series):
            set_aside(folder)
    save(res, frames, cfg, OUT if a.real else a.made_up / "results", series)
    tell(res)
    say("written")
    return res


if __name__ == "__main__":
    st.give_memory_back()
    main()
