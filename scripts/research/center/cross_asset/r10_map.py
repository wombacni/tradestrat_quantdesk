# ruff: noqa: E501, E741
"""cross_asset-r10: do two coins share their owners, and do the links of one month foretell those of the next?
No return and no price change is read or computed: of the perpetuals only the dollars traded and the presence of a bar are opened.

    r10_map.py people <scratch>   transfers of every complete day -> who moved what (numbers instead of addresses, scratch only)
    r10_map.py trial  <scratch>   the whole map on invented people, with and without a map in them
    r10_map.py run    <scratch>   the four lines on the real windows, once

Definitions and lines: docs/research/center/departments/cross_asset/rounds/cross_asset-r10.md, written before this program ran."""
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / "scripts/research/center/events_flow")]
STORE = Path(os.environ["QUANTDESK_STORE"])
OLD, NEW = STORE / "ext/ef_eth_flows", STORE / "ext/ef_eth_flows_weeks"
STABLE = {"USDCUSDT", "BUSDUSDT", "TUSDUSDT", "FDUSDUSDT", "USDTUSDT", "DAIUSDT", "USDPUSDT", "USTUSDT"}
DAY = pd.Timedelta(days=1)
PARTNERS, BUSY, COINS, DUST, DEPOSIT = 100, 25, 20, 1e-3, .9  # the page, "What a person is"
FLOOR, LEAST = 10e6, 50
GROUP, APART = 4, 60


def code(col) -> np.ndarray:
    """20 bytes -> a 64-bit number (the last eight bytes)."""
    d = col.combine_chunks().dictionary_encode() if not hasattr(col.combine_chunks(), "dictionary") else col.combine_chunks()
    v = np.array([int.from_bytes(b[-8:], "little", signed=True) for b in d.dictionary.to_pylist()], np.int64)
    return v[d.indices.to_numpy(zero_copy_only=False)]


def number(hexa: str) -> int:
    return int.from_bytes(bytes.fromhex(hexa[-40:])[-8:], "little", signed=True)


def lists():
    from r05_load import contracts
    c = contracts()
    c["n"] = [number(a) for a in c.contract]
    w = pd.read_csv(OLD / "exchange_wallets.csv")
    X = {number(a.lower()) for a in w.address}
    return c, X


def one_day(f: Path, c: pd.DataFrame) -> pd.DataFrame:
    """Transfers of the day without dust: coin (row of the contract list), a (from), b (to), second."""
    t = pq.read_table(f)
    m = f.stem[:7]
    now = c[(c["from"].isna() | (c["from"] <= m)) & (c["to"].isna() | (c["to"] >= m)) & ~c.symbol.isin(STABLE)]
    sym = dict(zip(now.n, now.symbol, strict=True))
    x = pd.DataFrame({"coin": pd.Series(code(t["token"])).map(sym), "a": code(t["from"]), "b": code(t["to"]), "v": t["value"].to_numpy(), "s": t["second"].to_numpy()})
    x = x[x.coin.notna() & (x.v > 0) & (x.a != x.b)]
    return x[x.v >= DUST * x.groupby("coin").v.transform("median")]


def whole(folder: Path) -> set[str]:
    led = pd.DataFrame([json.loads(s) for s in (folder / "ledger.jsonl").read_text().splitlines()])
    ok = (led["first"].str[11:16] <= "00:10") & (led["last"].str[11:16] >= "23:50") & (led["first"].str[:10] == led.day) & (led["last"].str[:10] == led.day) & (led.kept > 0)
    return set(led.day[ok])


def windows() -> dict[str, list[dict]]:
    """month: groups of four drawn weeks in order of time; old: the 24 blocks. days = all files, d = the days whose list of coins counts."""
    have = whole(NEW)
    w = pd.to_datetime(pd.read_csv(ROOT / "docs/research/center/departments/events_flow/notes/events_flow-r10_weeks.csv").day)
    w = sorted(d for d in w if {f"{d:%Y-%m-%d}", f"{d - DAY:%Y-%m-%d}"} <= have)
    month = [{"d": w[i:i + GROUP], "files": [NEW / "days" / f"{q:%Y-%m-%d}.parquet" for d in w[i:i + GROUP] for q in (d - DAY, d)]} for i in range(0, len(w) - GROUP + 1, GROUP)]
    o = [pd.Timestamp(s) for s in (OLD / "drawn_days.txt").read_text().split()]
    old = [{"d": o[i:i + 4], "files": [OLD / "days" / f"{q:%Y-%m-%d}.parquet" for q in o[i:i + 4]]} for i in range(0, len(o), 4)]
    return {"month": month, "old": old}


def who(x: pd.DataFrame, X: set[int], mine: set[int]) -> tuple[pd.DataFrame, dict]:
    """Rows (who, coin, side) of the people of a window; x has a column day."""
    sent = x.groupby(["a", "coin"]).v.sum()
    toex = x[x.b.isin(X)].groupby(["a", "coin"]).v.sum()
    dep = set((toex / sent.reindex(toex.index)).loc[lambda s: s >= DEPOSIT].index.get_level_values(0))
    ends = pd.concat([x[["a", "b", "coin", "day", "s"]].assign(side=1), x[["b", "a", "coin", "day", "s"]].set_axis(["a", "b", "coin", "day", "s"], axis=1).assign(side=0)], ignore_index=True)
    partners = ends[["a", "b"]].drop_duplicates().groupby("a").size()
    hub = set(partners.index[partners >= PARTNERS])
    busy = ends.groupby(["a", "day"]).size()
    busy = set(busy.index[busy > BUSY].get_level_values(0))
    k = ends[["a", "coin", "day", "s", "side"]].drop_duplicates().groupby(["a", "coin", "day", "s"]).size()
    through = set(k.index[k == 2].get_level_values(0))
    many = ends[["a", "coin"]].drop_duplicates().groupby("a").size()
    many = set(many.index[many > COINS])
    drop = X | dep | hub | busy | through | many | mine | {0}
    p = ends[["a", "coin", "side"]].drop_duplicates()
    depo = x[x.b.isin(dep - X)][["b", "coin"]].drop_duplicates().set_axis(["a", "coin"], axis=1).assign(side=2)  # what one deposit address got
    out = pd.concat([p[~p.a.isin(drop)], depo[~depo.a.isin(hub | many | busy)]], ignore_index=True).rename(columns={"a": "who"})
    return out, {"ends": ends.a.nunique(), "exchange": len(X & set(partners.index)), "deposit": len(dep), "hub": len(hub), "busy": len(busy), "through": len(through), "many": len(many), "people": int(p[~p.a.isin(drop)].a.nunique())}


def people(scratch: Path) -> None:
    c, X = lists()
    mine = set(c.n)
    assert not (scratch / "run.json").exists(), "the load goes on: new weeks would group the windows anew. Take another folder"
    (scratch / "people").mkdir(exist_ok=True)
    for kind, ws in windows().items():
        for i, w in enumerate(ws):
            o = scratch / "people" / f"{kind}_{w['d'][0]:%Y-%m-%d}_{w['d'][-1]:%Y-%m-%d}.parquet"
            if o.exists():
                continue
            x = pd.concat([one_day(f, c).assign(day=n) for n, f in enumerate(w["files"])], ignore_index=True)
            p, info = who(x, X, mine)
            p["coin"] = p.coin.astype("category")
            p.to_parquet(o)
            (o.with_suffix(".json")).write_text(json.dumps(info | {"kind": kind, "d": [str(q.date()) for q in w["d"]]}))
            print(kind, i, o.stem, info, flush=True)


def links(s: pd.DataFrame, coins: list[str]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Shared owners O, what the counts alone give E, people with two or more coins m. s: rows who, coin, side."""
    n = len(coins)
    s = s[s.coin.isin(coins)]
    j = pd.Categorical(s.coin, categories=coins).codes.astype(int)
    _, row = np.unique(np.column_stack([s.who.to_numpy(), s.side.to_numpy()]), axis=0, return_inverse=True)
    row = row.ravel()
    side = np.zeros(row.max() + 1, int)
    side[row] = s.side.to_numpy()
    M = np.zeros((row.max() + 1, n), np.float32)
    M[row, j] = 1
    k = M.sum(axis=1)
    M, side, k = M[k >= 2], side[k >= 2], k[k >= 2]
    O, E = np.zeros((n, n)), np.zeros((n, n))
    for z in np.unique(side):
        A = M[side == z]
        q = (A / (k[side == z][:, None] - 1)).T @ A
        np.fill_diagonal(q, 0)
        O += q
        E += chance(A.sum(axis=0).astype(float))
    return O, E, M.sum(axis=0)


def chance(m: np.ndarray) -> np.ndarray:
    """a_i a_j with an empty diagonal and the row sums m (m_i m_j / sum m, mended for the diagonal)."""
    a = m / np.sqrt(max(m.sum(), 1))
    for _ in range(200):
        a = np.where(m > 0, np.sqrt(a * m / np.maximum(a.sum() - a, 1e-12)), 0)
    e = np.outer(a, a)
    np.fill_diagonal(e, 0)
    return e


def left(O, E, f: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    """What size and age leave of the links (matrix), and the links they explain as fitted owners."""
    n = len(f)
    i, j = np.triu_indices(n, 1)
    y = np.log((O + 1) / (E + 1))[i, j]
    cols = [np.ones(len(i))]
    for k in ("people", "trade", "age"):
        v = f[k].to_numpy(float)
        cols += [v[i] + v[j], np.abs(v[i] - v[j])]
    h = f.home.to_numpy()
    cols += [((h[i] == 1) & (h[j] == 1)).astype(float), (h[i] != h[j]).astype(float)]
    A = np.column_stack(cols)
    fit = A @ np.linalg.lstsq(A, y, rcond=None)[0]
    R, F = np.zeros((n, n)), np.zeros((n, n))
    R[i, j] = R[j, i] = y - fit
    F[i, j] = F[j, i] = np.maximum(np.exp(fit) * (E[i, j] + 1) - 1, 0)
    return R, F


def tilt(O, F) -> np.ndarray:
    """Weights of the other coins by shared owners less those that size and age would give; rows add to zero."""
    w, v = (q / np.maximum(q.sum(axis=1, keepdims=True), 1e-9) for q in (O, F))
    return w - v


def rho(a, b) -> float:
    return float(pd.Series(a).corr(pd.Series(b), method="spearman"))


def pair(u: dict, v: dict, rng, shuffles=200, draws=400) -> dict:
    """Map u against map v on the coins both have. Maps are built anew on these coins."""
    both = sorted(set(u["coins"]) & set(v["coins"]))
    a, b = build(u, both), build(v, both)
    i, j = np.triu_indices(len(both), 1)
    r = rho(a["R"][i, j], b["R"][i, j])
    nul = []
    ra = pd.Series(a["R"][i, j]).rank().to_numpy()
    Rb = np.zeros_like(b["R"])
    Rb[i, j] = Rb[j, i] = pd.Series(b["R"][i, j]).rank().to_numpy()
    for _ in range(shuffles):
        p = rng.permutation(len(both))
        nul.append(np.corrcoef(ra, Rb[np.ix_(p, p)][i, j])[0, 1])
    z = rng.standard_normal((len(both), draws))
    da, db = a["D"] @ z, b["D"] @ z
    use = float(np.mean([np.corrcoef(da[:, q], db[:, q])[0, 1] for q in range(draws)]))
    half = {}
    for name, x, y in (("same", 0, 0), ("same", 1, 1), ("other", 0, 1), ("other", 1, 0)):
        half.setdefault(name, []).append(rho(a["H"][x][i, j], b["H"][y][i, j]))
    return {"coins": len(both), "steady": r, "raw": rho(a["L"][i, j], b["L"][i, j]), "shuffled": nul, "use": use, "size": float(da.std(axis=0).mean()), "same": float(np.mean(half["same"])), "other": float(np.mean(half["other"])),
            "again": len(a["who"] & b["who"]) / max(1, min(len(a["who"]), len(b["who"]))), "depo": rho(a["R"][i, j], a["Z"][i, j]) if a["Z"] is not None else np.nan}


def build(w: dict, coins: list[str]) -> dict:
    s, f = w["s"], w["f"].loc[coins].copy()
    p = s[s.side < 2]
    f["people"] = np.log(p.drop_duplicates(["who", "coin"]).groupby("coin", observed=True).size().reindex(coins).fillna(0).to_numpy() + 1)
    O, E, _ = links(p, coins)
    R, F = left(O, E, f)
    half = p.who.to_numpy() % 2
    H = [left(*links(p[half == h], coins)[:2], f)[0] for h in (0, 1)]
    Z = None
    if (s.side == 2).sum() > 1000:
        Oz, Ez, _ = links(s[s.side == 2], coins)
        Z = left(Oz, Ez, f)[0]
    k = p[p.coin.isin(coins)].drop_duplicates(["who", "coin"]).groupby("who").size()
    return {"R": R, "D": tilt(O, F), "L": np.log((O + 1) / (E + 1)), "H": H, "Z": Z, "who": set(k.index[k >= 2]), "O": O}


def facts() -> tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
    """Usual trade (30-day middle) and whether the perpetual stands on the list, by day (the day itself); first bar; home. Dollars traded and presence of a bar only."""
    from r05_count import D, ct, homes
    t = ct.grid("um", 60)
    c = pd.read_csv(D / "coins.csv").query("market == 'um'").reset_index(drop=True)
    q = np.load(D / "um_60/quote.npy", mmap_mode="r")
    mid = np.flatnonzero(t.hour == 0)
    mid = mid[mid >= 24]
    cq = np.cumsum(np.nan_to_num(np.asarray(q, float)), axis=1)
    dq = pd.DataFrame((cq[:, mid] - cq[:, mid - 24]).T, t[mid] - DAY, c.symbol)
    dq = dq.loc[:, ~dq.columns.duplicated(keep="first")]
    med = dq.where(dq > 0).rolling(30, min_periods=20).median()
    ok = (med >= FLOOR) & ((dq > 0).cumsum() >= 30) & (dq > 0)
    first = pd.to_datetime(c.groupby("symbol")["first"].min())
    return med, ok, first, homes()


def load(scratch: Path, kind: str) -> list[dict]:
    med, ok, first, home = facts()
    out = []
    for o in sorted((scratch / "people").glob(f"{kind}_*.json")):
        info = json.loads(o.read_text())
        d = pd.DatetimeIndex(info["d"])
        s = pd.read_parquet(o.with_suffix(".parquet"))
        s["coin"] = s.coin.astype(str)
        mine = home.index[home.isin(["A Ethereum", "B several chains"])]
        lst = [k for k in ok.columns[ok.reindex(d).fillna(False).mean() >= .5] if k in set(mine) and k not in STABLE]
        out.append({"d": d, "mid": d[0] + (d[-1] - d[0]) / 2, "listed": len(lst), "s": s, "info": info, "f": pd.DataFrame({"trade": np.log(med.reindex(d)[lst].mean()), "age": np.log(((d[-1] - first[lst]).dt.days).clip(lower=1)), "home": (home[lst] == "A Ethereum").astype(int)}, index=lst)})
    return out


def admit(w: dict) -> dict:
    """The coins of a window with at least 50 people who have two or more of them (repeated until it stands still)."""
    c = list(w["f"].index)
    p = w["s"][w["s"].side < 2]
    while True:
        q = p[p.coin.isin(c)].drop_duplicates(["who", "coin"])
        k = q.groupby("who").size()
        m = q[q.who.isin(k.index[k >= 2])].groupby("coin").size().reindex(c).fillna(0)
        keep = list(m.index[m >= LEAST])
        if len(keep) == len(c):
            break
        c = keep
    return w | {"coins": c, "m": m, "two": int((k >= 2).sum()), "k": k[k >= 2]}


def judge(ws: list[dict], seed: int, apart: int) -> tuple[pd.DataFrame, dict]:
    rng = np.random.default_rng(seed)
    ws = [admit(w) for w in ws]
    rows = [{"a": u["mid"], "days": (v["mid"] - u["mid"]).days} | pair(u, v, rng) for u, v in zip(ws[:-1], ws[1:], strict=True) if (v["mid"] - u["mid"]).days <= apart and len(set(u["coins"]) & set(v["coins"])) >= 12]
    t = pd.DataFrame(rows)
    nul = np.mean(np.array(t.shuffled.tolist()), axis=0)
    early = t.a < "2023-01-01"
    r = {"windows": len(ws), "pairs": len(t), "enough coins": float(np.mean([len(w["coins"]) >= 25 for w in ws])), "steady": t.steady.mean(), "steady error": t.steady.std() / np.sqrt(len(t)), "shuffled, highest 5 in 100": float(np.quantile(nul, .95)),
         "2021-22": t.steady[early].mean(), "2023-24": t.steady[~early].mean(), "use": t.use.mean(), "use error": t.use.std() / np.sqrt(len(t)), "same half": t["same"].mean(), "other half": t["other"].mean(), "size of the tilt": t["size"].mean(), "people again": t.again.mean(), "before size and age": t.raw.mean(), "deposit addresses": t.depo.mean()}
    r["lines"] = [bool(r["enough coins"] >= .8), bool(r["steady"] >= .2 and r["steady"] > r["shuffled, highest 5 in 100"] and min(r["2021-22"], r["2023-24"]) > 0), bool(r["use"] >= .5), bool(r["other half"] > 0 and r["other half"] >= .5 * r["same half"])]
    return t, r


def invented(ws: list[dict], strength: float, seed: int) -> list[dict]:
    """The same coins, people and number of coins a person in each window, but who has what is drawn by lot by the coins' sizes; with strength > 0 each person belongs to one of six
    circles (the same coins every month) and takes coins of his circle exp(strength) times as often."""
    rng = np.random.default_rng(seed)
    allc = sorted({c for w in ws for c in w["f"].index})
    circle = dict(zip(allc, rng.integers(0, 6, len(allc)), strict=True))
    out = []
    for w in ws:
        p = w["s"][(w["s"].side < 2) & w["s"].coin.isin(w["f"].index)]
        rows = []
        for z in (0, 1):
            q = p[p.side == z]
            size = q.groupby("coin").size()
            names, pr = size.index.to_numpy(), size.to_numpy() / size.sum()
            k = q.groupby("who").size().to_numpy()
            c = rng.integers(0, 6, len(k))
            g = np.log(pr)[None, :] + strength * (np.array([circle[x] for x in names])[None, :] == c[:, None]) + rng.gumbel(size=(len(k), len(names)))
            rank = (-g).argsort(axis=1).argsort(axis=1)
            i, j = np.nonzero(rank < k[:, None])
            rows.append(pd.DataFrame({"who": i * 2 + rng.integers(0, 2, len(k))[i] + z * 10**9, "coin": names[j], "side": z}))
        out.append(w | {"s": pd.concat(rows, ignore_index=True)})
    return out


def show(r: dict) -> None:
    for k, v in r.items():
        print(f"  {k}: {v if isinstance(v, list | int) else round(v, 3)}")


def trial(scratch: Path) -> None:
    ws = load(scratch, "month")[:12]
    for s in (0, .5, 1.0, 2.0, 3.0):
        print("invented people, pull of the circle", s)
        show(judge(invented(ws, s, 5), 1, APART)[1])


def run(scratch: Path) -> None:
    done = scratch / "run.json"
    assert not done.exists(), "looked already"
    out = {}
    for kind, apart in (("month", APART), ("old", 120)):
        ws = [admit(w) for w in load(scratch, kind)]
        print(f"\n== {kind} ==")
        c = pd.DataFrame([{"middle": w["mid"].date(), "days": len(w["d"]) * (2 if kind == "month" else 1), "people": w["info"]["people"], "with two or more": w["two"], "three or more": int((w["k"] >= 3).sum()), "listed": w["listed"], "on the map": len(w["coins"]), "middle coin": int(w["m"].median())} for w in ws])
        print(c.to_string(index=False))
        print("left out, mean a window:", {k: round(float(np.mean([w["info"][k] for w in ws]))) for k in ("ends", "exchange", "deposit", "hub", "busy", "through", "many", "people")})
        t, r = judge(ws, 20270101, apart)
        print(t.drop(columns="shuffled").assign(a=t.a.dt.date).round(2).to_string(index=False))
        show(r)
        out[kind] = r
        t.drop(columns="shuffled").to_csv(scratch / f"pairs_{kind}.csv", index=False)
    print("\nlines 1 to 4, month to month:", out["month"]["lines"], "->", "MAP" if all(out["month"]["lines"]) else "NO MAP")
    done.write_text(json.dumps(out, default=float, indent=1))


if __name__ == "__main__":
    {"people": people, "trial": trial, "run": run}[sys.argv[1]](Path(sys.argv[2]))
