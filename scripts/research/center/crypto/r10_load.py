# ruff: noqa: E501
"""crypto-r10: fetch the single trades of the drawn fills, cut them to two windows, compare them with the five-minute bars.

    python r10_load.py load      the files of notes/crypto-r10_draw.csv; can be stopped and started again
    python r10_load.py compare   low and dollars of every bar in the windows against the store; no served share, no price

Request: docs/research/center/data_requests/cr_low_bid_trades.yaml. Target <store>/ext/cr_low_bid_trades: cut/ stays, the
zip and the table of the whole day are deleted once the cut is written. Downloader and checks of a zip: r06_load.py."""
import datetime as dt
import fcntl
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import r06_load as old
import r10_look as r

ROOT = r.STORE / "ext/cr_low_bid_trades"
DRAW = r.NOTES / "crypto-r10_draw.csv"
END = dt.datetime(2027, 1, 1, 11, 30, tzinfo=dt.UTC)
MINUTE, BAR_MS, EPOCH = 60_000, 300_000, 1_577_836_800_000        # 2020-01-01 00:00 UTC in milliseconds
AGREE = 0.001


def ms(bar) -> int:
    """Milliseconds at which bar number `bar` of the store starts."""
    return EPOCH + int(bar) * BAR_MS


def fills() -> pd.DataFrame:
    """The drawn fills with bid, fill bar, moment of the sale and result of the look."""
    d = pd.read_csv(DRAW)
    f = pd.concat([pd.read_parquet(r.OUT / f"look{h}.parquet").assign(half=h) for h in (1, 2)], ignore_index=True)
    f["symbol"] = f.name.str.split("/").str[0]
    f["hour_utc"] = (r.ZERO + pd.to_timedelta(f.hour * 5, unit="min")).dt.strftime("%Y-%m-%d %H:%M")
    x = d.merge(f.drop(columns="in_hour"), on=["half", "hour_utc", "symbol"], how="left", validate="1:1")
    if x.bid.isna().any() or len(x) != len(d):
        raise SystemExit("a drawn fill is not in the look")
    return x.assign(due=x.bar + 1 + r.CFG["hold_bars"])


def windows(x: pd.DataFrame) -> dict[tuple[str, str], list[tuple[int, int]]]:
    """(symbol, day) -> pieces to keep: 10 minutes before the hour of the bid to 5 after its end; 1 minute before the sale
    to 15 after."""
    out: dict = {}
    for q in x.itertuples():
        for a, b in ((ms(q.hour) - 10 * MINUTE, ms(q.hour) + 65 * MINUTE), (ms(q.due) - MINUTE, ms(q.due) + 15 * MINUTE)):
            for day in {f"{pd.Timestamp(t, unit='ms'):%Y-%m-%d}" for t in (a, b)}:
                out.setdefault((q.symbol, day), []).append((a, b))
    return out


def files(x: pd.DataFrame) -> list[tuple[str, str]]:
    """Only the files of the approved draw; a window that reaches into another day is cut at midnight."""
    return sorted({(s, d) for s, d in zip(x.symbol, x.day, strict=True)} | {(s, d) for s, d in zip(x.symbol, x.sale_day, strict=True)})


def cut_path(symbol: str, day: str) -> Path:
    return ROOT / "cut" / f"{symbol}-{day}.parquet"


def cut(t: pd.DataFrame, pieces: list[tuple[int, int]]) -> pd.DataFrame:
    keep = np.zeros(len(t), bool)
    for a, b in pieces:
        keep |= ((t.time >= a) & (t.time < b)).to_numpy()
    return t[keep]


def load() -> None:
    x = fills()
    todo, keep = files(x), windows(x)
    if any(d >= "2025" for _, d in todo):
        raise SystemExit("a file of a closed year")
    ROOT.mkdir(parents=True, exist_ok=True)
    if (ROOT / "refused.txt").exists():
        raise SystemExit("the server refused an earlier run: not tried again")
    http, count = old.Http(old.RPS), {}
    with open(ROOT / "lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        ledger = old.ca.Ledger(ROOT)
        for n, (s, d) in enumerate(todo, 1):
            if cut_path(s, d).exists():
                count["kept"] = count.get("kept", 0) + 1
                continue
            if dt.datetime.now(dt.UTC) >= END:
                raise SystemExit("stopped: 1 January, 11:30 UTC")
            old.room(ROOT)
            key = old.key_of(s, "aggTrades", d)
            try:
                state = old.load_one(ROOT, key, d, "aggTrades", http, ledger)
            except old.Stop as e:
                if "HTTP " in str(e) or "no checksum" in str(e):
                    (ROOT / "refused.txt").write_text(f"{dt.datetime.now(dt.UTC):%F %T} {e}\n")
                raise
            count[state] = count.get(state, 0) + 1
            whole = old.reduced_path(ROOT, key)
            if state in ("new", "kept") and whole.exists():
                part = cut_path(s, d).with_suffix(".part")
                part.parent.mkdir(parents=True, exist_ok=True)
                cut(pd.read_parquet(whole), keep[(s, d)]).to_parquet(part, index=False)
                part.replace(cut_path(s, d))
                whole.unlink()
            if n % 20 == 0 or state not in ("new", "kept"):
                print(f"{n}/{len(todo)} {s} {d}: {state}", flush=True)
    print("done", count)


def trades(symbol: str, a: int, b: int) -> pd.DataFrame:
    """The cut trades of a contract from a to b (ms), in time order; empty if no file."""
    days = pd.date_range(pd.Timestamp(a, unit="ms").normalize(), pd.Timestamp(b - 1, unit="ms").normalize())
    got = [pd.read_parquet(cut_path(symbol, f"{d:%Y-%m-%d}")) for d in days if cut_path(symbol, f"{d:%Y-%m-%d}").exists()]
    if not got:
        return pd.DataFrame({"time": np.empty(0, np.int64), "price": np.empty(0), "quantity": np.empty(0), "buyer_is_maker": np.empty(0, bool), "id": np.empty(0, np.int64)})
    t = pd.concat(got, ignore_index=True)
    return t[(t.time >= a) & (t.time < b)].sort_values(["time", "id"], kind="stable").reset_index(drop=True)


def bars_agree(t: pd.DataFrame, first: int, low: np.ndarray, quote: np.ndarray) -> bool:
    """Every bar from number `first` on: low and dollars of the trades within 0.1% of the store's; a bar without a trade
    must be empty in both."""
    k = (t.time.to_numpy() - ms(first)) // BAR_MS
    for i in range(len(low)):
        x = t[k == i]
        live = np.nan_to_num(quote[i]) > 0
        if live != (len(x) > 0):
            return False
        if live and (abs(x.price.min() / low[i] - 1) > AGREE or abs((x.price * x.quantity).sum() / quote[i] - 1) > AGREE):
            return False
    return True


def agreement(x: pd.DataFrame) -> pd.DataFrame:
    """For each drawn fill: do the bars of the hour, and the bar of the sale, agree with the store?"""
    names = json.loads((r.DEV / "um_5/done.json").read_text())["names"]
    low, quote = (np.load(r.DEV / f"um_5/{k}.npy", mmap_mode="r") for k in ("low", "quote"))
    rows = []
    for q in x.itertuples():
        if q.name not in names:                                    # one of the 29 added contracts
            j = json.loads((r.OUT / "extra.json").read_text()).index(q.name)
            lo, qu = (np.load(r.OUT / f"extra_{j}_{k}.npy", mmap_mode="r") for k in ("low", "quote"))
        else:
            lo, qu = low[names.index(q.name)], quote[names.index(q.name)]
        a = trades(q.symbol, ms(q.hour), ms(q.hour + 12))
        b = trades(q.symbol, ms(q.due), ms(q.due + 1))
        rows.append((bars_agree(a, q.hour, np.array(lo[q.hour : q.hour + 12]), np.array(qu[q.hour : q.hour + 12])),
                     bars_agree(b, q.due, np.array(lo[q.due : q.due + 1]), np.array(qu[q.due : q.due + 1]))))
    return pd.DataFrame(rows, columns=["hour_agrees", "sale_agrees"], index=x.index)


def main() -> None:
    if sys.argv[1:] == ["load"]:
        return load()
    if sys.argv[1:] != ["compare"]:
        raise SystemExit(__doc__)
    x = fills()
    a = agreement(x)
    print(len(files(x)), "files wanted,", sum(cut_path(s, d).exists() for s, d in files(x)), "there")
    print("bars of the hour agree", int(a.hour_agrees.sum()), "of", len(a), "; bar of the sale", int(a.sale_agrees.sum()))
    for i in np.flatnonzero(~(a.hour_agrees & a.sale_agrees)):
        print("  differs:", x.group[i], x.symbol[i], x.hour_utc[i], a.hour_agrees[i], a.sale_agrees[i], "ended" if x.ended[i] else "")


if __name__ == "__main__":
    main()
