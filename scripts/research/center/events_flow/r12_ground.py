# ruff: noqa: E501, E741
"""events_flow-r12, the ground: the map of shared owners drawn anew with the shared contracts mended.

    r12_ground.py people <scratch>   transfers -> who moved what (numbers instead of addresses, scratch only)
    r12_ground.py nolist <scratch>   the same without any list of exchange wallets
    r12_ground.py map <scratch>      the four lines of cross_asset-r10 again; counts of people and links, no return

The fault: six pairs of tickers share one contract (MATIC and POL, GAL and G, DODO and DODOX, TLM and its
settled line, KEEP and T, NU and T). `r05_flows.block` and `cross_asset/r10_map.one_day` both gave every transfer
to the LATER row of the contract list, so the coin that was trading had none. Here the contract goes to the ticker
whose perpetual traded that day (the one with more trade, if both did); nobody traded: the first row.
The two old programs stay as they ran, so that their results can be repeated. Touched by the fault: events_flow-r05
(counts), models-r10 and events_flow-r10 (`ef_deposit_rank`), cross_asset-r10 (the map)."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "cross_asset")]
import r10_map as m  # noqa: E402


def traded() -> pd.DataFrame:
    """Dollars traded by day and ticker (row = the day itself). No price."""
    from r05_count import D, ct
    t = ct.grid("um", 60)
    c = pd.read_csv(D / "coins.csv").query("market == 'um'").reset_index(drop=True)
    q = np.load(D / "um_60/quote.npy", mmap_mode="r")
    days = q.shape[1] // 24
    lead = int(np.flatnonzero(t.hour == 1)[0])  # bars carry their end: the day runs from 01:00 to 00:00
    days = (q.shape[1] - lead) // 24
    x = np.nan_to_num(np.asarray(q[:, lead:lead + days * 24], float)).reshape(len(c), days, 24).sum(axis=2)
    d = pd.DataFrame(x.T, t[lead:lead + days * 24:24].normalize(), c.symbol)
    return d.T.groupby(level=0).max().T


def whose(c: pd.DataFrame, day: pd.Timestamp, trade: pd.DataFrame) -> dict[int, str]:
    """Contract number -> the one ticker that owns it on this day."""
    month = f"{day:%Y-%m}"
    now = c[(c["from"].isna() | (c["from"] <= month)) & (c["to"].isna() | (c["to"] >= month)) & ~c.symbol.isin(m.STABLE)]
    row = trade.loc[day] if day in trade.index else pd.Series(dtype=float)
    v = np.nan_to_num(row.reindex(now.symbol).to_numpy(float))
    now = now.assign(v=v, nr=np.arange(len(now))).sort_values(["v", "nr"], ascending=[False, True], kind="stable")
    now = now.drop_duplicates("n")
    return dict(zip(now.n, now.symbol, strict=True))


def one_day(f: Path, c: pd.DataFrame, trade: pd.DataFrame) -> pd.DataFrame:
    """As r10_map.one_day, with `whose` instead of the last row."""
    t = pq.read_table(f)
    sym = whose(c, pd.Timestamp(f.stem), trade)
    x = pd.DataFrame({"coin": pd.Series(m.code(t["token"])).map(sym), "a": m.code(t["from"]), "b": m.code(t["to"]), "v": t["value"].to_numpy(), "s": t["second"].to_numpy()})
    x = x[x.coin.notna() & (x.v > 0) & (x.a != x.b)]
    return x[x.v >= m.DUST * x.groupby("coin").v.transform("median")]


def people(scratch: Path, lists: bool = True) -> None:
    """lists False: no address is left out by the lists of exchange wallets, which were written from August 2022 on."""
    trade = traded()
    plain, m.one_day = m.one_day, lambda f, c: one_day(f, c, trade)
    old, m.lists = m.lists, (m.lists if lists else lambda: (old()[0], set()))
    try:
        m.people(scratch)
    finally:
        m.one_day, m.lists = plain, old


def draw(scratch: Path) -> None:
    out = {}
    for kind, apart in (("month", m.APART), ("old", 120)):
        ws = [m.admit(w) for w in m.load(scratch, kind)]
        c = pd.DataFrame([{"middle": w["mid"].date(), "with two or more": w["two"], "listed": w["listed"], "on the map": len(w["coins"]), "MATIC or POL": int(w["m"].reindex(["MATICUSDT", "POLUSDT"]).max() if {"MATICUSDT", "POLUSDT"} & set(w["coins"]) else 0)} for w in ws])
        print(f"== {kind} ==\n" + c.to_string(index=False))
        t, r = m.judge(ws, 20270101, apart)
        m.show(r)
        out[kind] = r
    print("lines 1 to 4:", out["month"]["lines"])


if __name__ == "__main__":
    {"people": people, "nolist": lambda p: people(p, False), "map": draw}[sys.argv[1]](Path(sys.argv[2]))
    print(json.dumps({"done": sys.argv[1]}))
