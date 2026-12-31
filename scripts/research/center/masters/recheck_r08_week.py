# ruff: noqa: E501
"""Checker's own recomputation of masters-r08 (ma_week_a_year_ago), written from the plan alone
(docs/research/center/departments/masters/notes/masters-r08_plan.md). Statistics only; the daily leads go to
the scratch folder given as the first argument, nothing else is written."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "scripts/research/sharadar"))
import panel  # noqa: E402

CFG = yaml.safe_load((ROOT / "config/research/ma_week_a_year_ago.yaml").read_text())
WEEKS = {"w52": 0, "w45": -35, "w48": -20, "w54": 10, "w57": 25}
HOLD = CFG["hold"]
SPIKE, HUGE, NOVOL, OTC = 2, 4, 8, 16
LOAD_FROM = {"step0": "2015-01-01", "A": str(CFG["panel_from"]), "B": "2019-01-01"}


def matrices(name, end):
    """Session x line matrices of one span, loaded year by year, nothing after the span's last day."""
    lines = pd.read_parquet(panel.folder() / "lines.parquet").sort_values("sec")
    cand = lines[lines.common & ~lines.unit & ~lines.blank_cheque]
    keep = set(cand.sec)
    start = pd.Timestamp(LOAD_FROM[name])
    parts = []
    for y in range(start.year, end.year + 1):
        x = panel.load(["ret", "price", "usd", "mark", "primary"], str(max(start, pd.Timestamp(y, 1, 1)).date()), str(min(end, pd.Timestamp(y, 12, 31)).date()))
        parts.append(x[x.sec.isin(keep)])
    d = pd.concat(parts, ignore_index=True)
    cal = np.sort(d.date.unique())
    secs = np.sort(d.sec.unique())
    i = np.searchsorted(cal, d.date.to_numpy())
    j = np.searchsorted(secs, d.sec.to_numpy())
    shape = (len(cal), len(secs))
    out = {}
    for col, typ, fill in [("ret", "float64", np.nan), ("price", "float64", np.nan), ("usd", "float64", np.nan), ("mark", "uint8", 0), ("primary", bool, False)]:
        m = np.full(shape, fill, dtype=typ)
        m[i, j] = d[col].to_numpy()
        out[col] = m
    on = np.zeros(shape, bool)
    on[i, j] = True
    out["on"] = on
    out["cal"] = pd.DatetimeIndex(cal)
    info = cand.set_index("sec").loc[secs]
    sic = info.sic.astype("string").str.zfill(4).str[:2]
    out["sic2"] = pd.factorize(sic)[0]  # missing = -1
    out["secs"] = secs
    return out


def holding_returns(m):
    """Daily returns for a holder: the ending by reason on the session after the last price, then cash."""
    ends = pd.read_parquet(panel.folder() / "ends.parquet").set_index("sec")
    on, ret = m["on"], m["ret"]
    n = len(m["cal"])
    last = n - 1 - np.argmax(on[::-1], axis=0)
    out = ret.copy()
    missing = 0
    for c, sec in enumerate(m["secs"]):
        k = last[c]
        if k >= n - 1:
            continue
        if sec in ends.index:
            out[k + 1, c] = ends.at[sec, CFG["ending"]]
            out[k + 2:, c] = 0.0
        else:
            missing += 1
    return out, missing


def third(values, size):
    n = len(values)
    place = np.empty(n)
    place[np.argsort(values, kind="stable")] = np.arange(n)
    return np.minimum((size * (place + 0.5) / n).astype(int), size - 1)


def span(name):
    first, end = (pd.Timestamp(v) for v in CFG["spans"][name])
    m = matrices(name, end)
    cal, on, ret, mark = m["cal"], m["on"], m["ret"], m["mark"]
    hr, missing = holding_returns(m)
    e = CFG["eligible"]
    usd = pd.DataFrame(np.where(on, m["usd"], np.nan))
    med = usd.rolling(e["window"], min_periods=e["at_least"]).median().to_numpy()
    swing = pd.DataFrame(ret).rolling(e["window"], min_periods=e["at_least"]).std().to_numpy()
    with np.errstate(invalid="ignore"):
        elig = (on & m["primary"] & ((mark & (NOVOL | OTC)) == 0) & (m["price"] >= e["price"] - 1e-9) & (med >= e["dollars"]) & np.isfinite(swing))
    buy_ok = on & ((mark & (NOVOL | OTC)) == 0)
    rnd = np.random.default_rng(11).random(len(m["secs"]))  # tie break, one fixed number a line
    bad = (mark & (SPIKE | HUGE | NOVOL)) != 0
    days = [t for t in range(len(cal)) if first <= cal[t] <= end and t + 1 + HOLD <= len(cal) - 1]
    rows = []
    for t in days:
        assert not (pd.Timestamp("2016-04-01") <= cal[t] <= pd.Timestamp("2016-12-29")) and cal[t] <= pd.Timestamp("2021-12-31")
        el = np.flatnonzero(elig[t])
        fwd = np.prod(1.0 + hr[t + 2:t + 2 + HOLD][:, el], axis=0) - 1.0
        can = buy_ok[t + 1, el]
        assert np.isfinite(fwd[can]).all()
        row = {"date": cal[t], "span": name}
        for week, shift in WEEKS.items():
            near = CFG["signal"]["near"] + shift
            a, b = t - near - CFG["signal"]["days"] + 1, t - near
            assert a - 1 >= 0, "not enough history"
            has = on[a - 1:b + 1][:, el].all(axis=0) & ~bad[a - 1:b + 1][:, el].any(axis=0)
            sel = np.flatnonzero(has)
            if len(sel) == 0:
                continue
            cols = el[sel]
            sig = np.prod(1.0 + ret[a:b + 1][:, cols], axis=0) - 1.0
            cell = 3 * third(med[t, cols], 3) + third(swing[t, cols], 3)
            f, ok = fwd[sel], can[sel]
            diff = np.full(len(sel), np.nan)
            low = np.zeros(len(sel), bool)
            high = np.zeros(len(sel), bool)
            for c in range(9):
                g = np.flatnonzero(cell == c)
                if len(g) < CFG["cells"]["least"]:
                    continue
                order = g[np.lexsort((rnd[cols[g]], sig[g]))]
                q = (np.arange(len(g)) + 0.5) / len(g)
                low[order[q < CFG["share"]]] = True
                high[order[q > 1 - CFG["share"]]] = True
                buy = g[ok[g]]
                if len(buy):
                    diff[buy] = f[buy] - f[buy].mean()
            bought = low & np.isfinite(diff)
            n = int(bought.sum())
            if n >= CFG["least_cases"]:
                row[week] = diff[bought].mean()
            if week != "w52":
                continue
            row["cases"] = n
            top = high & np.isfinite(diff)
            if top.sum() >= CFG["least_cases"]:
                row["top"] = diff[top].mean()
            # inside the industry
            have = np.flatnonzero(np.isfinite(diff))
            code = m["sic2"][cols[have]]
            tot = pd.Series(diff[have]).groupby(code).agg(["sum", "count"])
            vals, out_n = [], 0
            for k in np.flatnonzero(bought):
                s = m["sic2"][cols[k]]
                others = (tot.at[s, "count"] - 1) if s >= 0 else 0
                if others >= CFG["industry"]["others"]:
                    vals.append(diff[k] - (tot.at[s, "sum"] - diff[k]) / others)
                else:
                    out_n += 1
            row["ind_left_out"] = out_n
            row["ind_cases"] = len(vals)
            if n >= CFG["least_cases"] and len(vals) >= CFG["least_cases"]:
                row["ind"] = np.mean(vals)
        rows.append(row)
    df = pd.DataFrame(rows)
    for c in [*WEEKS, "top", "ind"]:
        if c not in df:
            df[c] = np.nan
    print(name, "signal days", len(df), str(df.date.min().date()), str(df.date.max().date()), "lines without an ending", missing, flush=True)
    return df


def error(frames, col):
    """Standard error of the mean over days: months drawn in circular blocks inside each span; the larger of blocks 1 and 3."""
    out = []
    for b in CFG["error"]["blocks"]:
        rng = np.random.default_rng([CFG["error"]["seed"], b])
        total = np.zeros(CFG["error"]["draws"])
        count = np.zeros(CFG["error"]["draws"])
        for df in frames:
            x = df.dropna(subset=[col])
            g = x.groupby(x.date.dt.to_period("M"))[col].agg(["sum", "count"])
            n = len(g)
            starts = rng.integers(0, n, size=(CFG["error"]["draws"], int(np.ceil(n / b))))
            pick = ((starts[:, :, None] + np.arange(b)) % n).reshape(CFG["error"]["draws"], -1)[:, :n]
            total += g["sum"].to_numpy()[pick].sum(axis=1)
            count += g["count"].to_numpy()[pick].sum(axis=1)
        out.append(float((total / count).std(ddof=1)))
    return max(out), out


def stat(frames, col):
    x = pd.concat(frames)[col].dropna()
    se, each = error(frames, col)
    return {"bp": 1e4 * x.mean(), "se": 1e4 * se, "se_blocks": [1e4 * v for v in each], "t": x.mean() / se, "days": int(len(x)),
            "months": int(sum(f.dropna(subset=[col]).date.dt.to_period("M").nunique() for f in frames))}


def main(out_dir):
    out = Path(out_dir)
    s0 = span("step0")
    res = {"step0": stat([s0], "w52")}
    res["step0"]["pass"] = bool(res["step0"]["bp"] > CFG["gate"]["step0_bp"])
    s0.to_parquet(out / "step0.parquet")
    if not res["step0"]["pass"]:
        print(json.dumps(res, indent=1))
        return
    a, b = span("A"), span("B")
    ab = pd.concat([a, b], ignore_index=True)
    ab.to_parquet(out / "ab.parquet")
    res["L"] = stat([a, b], "w52")
    res["A"] = stat([a], "w52")
    res["B"] = stat([b], "w52")
    com = ab.dropna(subset=list(WEEKS))
    w = {k: 1e4 * com[k].mean() for k in WEEKS}
    c = np.mean([w[k] for k in ("w45", "w48", "w54", "w57")])
    d = np.mean([w[k] for k in ("w54", "w57")])
    res["old"] = {"days": len(com), **w, "C": c, "D": d, "L_minus_C": w["w52"] - c, "L_minus_D": w["w52"] - d, "half_L": w["w52"] / 2}
    res["industry"] = stat([a, b], "ind")
    used = ab.dropna(subset=["w52"])
    res["industry"]["left_out_share"] = float(used.ind_left_out.sum() / used.cases.sum())
    res["top"] = stat([a, b], "top")
    res["years"] = {int(y): [round(1e4 * g.w52.mean(), 2), int(g.w52.count())] for y, g in ab.groupby(ab.date.dt.year)}
    res["a_day"] = {"signal_days": int(len(used)), "days_without_lead": int(len(ab) - len(used)), "chosen": float(used.cases.mean()),
                    "A": [int(a.w52.count()), float(a.dropna(subset=["w52"]).cases.mean())], "B": [int(b.w52.count()), float(b.dropna(subset=["w52"]).cases.mean())]}
    L = res["L"]
    res["conditions"] = {"1_lead_and_t": bool(L["bp"] > 9 and L["t"] > 2), "2_after_7bp": bool(L["bp"] - 7 > 0),
                         "3_A_and_B": bool(res["A"]["bp"] > 0 and res["B"]["bp"] > 0),
                         "4_old_weeks": bool(res["old"]["L_minus_C"] > res["old"]["half_L"] and res["old"]["L_minus_D"] > res["old"]["half_L"]),
                         "5_industry": bool(res["industry"]["bp"] > 9)}
    text = json.dumps(res, indent=1, default=float)
    (out / "figures.json").write_text(text)
    print(text)


if __name__ == "__main__":
    main(sys.argv[1])
