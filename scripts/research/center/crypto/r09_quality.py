# ruff: noqa: E501, B905
"""crypto-r09: checks of ext/cr_funding_minutes before first use (protocol section 7). Levels only, no move.

    python r09_quality.py     -> notes/crypto-r09_quality.txt
"""
import json
import os
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
STORE = Path(os.environ["QUANTDESK_STORE"])
EXT, DEV = STORE / "ext/cr_funding_minutes", STORE / "nl_results/crypto_base/dev/um_5"
NOTE = ROOT / "docs/research/center/departments/crypto/notes/crypto-r09_quality.txt"
KEEP = [0, 1, 2, 3, 4, 7]


def bars(f: Path) -> pd.DataFrame:
    with zipfile.ZipFile(f) as z:
        name = z.namelist()[0]
        head = z.open(name).read(1).isdigit()
        t = pd.read_csv(z.open(name), header=None, skiprows=0 if head else 1, usecols=KEEP)
    t.columns = ["at", "open", "high", "low", "close", "quote"]
    return t.assign(at=pd.to_datetime(t["at"], unit="ms"))


def main() -> None:
    lines = []

    def say(s: str) -> None:
        lines.append(s)
        print(s)

    led = pd.DataFrame([json.loads(x) for x in (EXT / "ledger.jsonl").read_text().splitlines()])
    led["kind"], led["month"] = led.key.str.split("/").str[4], led.key.str[-14:-7]
    say(led.groupby(["kind", "state"]).agg(files=("key", "size"), gb=("bytes", lambda x: x.sum() / 1e9)).round(3).to_string())
    gone = led[led.state == "missing"]
    say("missing by month: " + ", ".join(f"{k} {m} {n}" for (k, m), n in gone.groupby(["kind", "month"]).size().items() if n > 5))
    names = {n.split("/")[0]: i for i, n in enumerate(json.loads((DEV / "done.json").read_text())["names"])}
    store = {k: np.load(DEV / f"{k}.npy", mmap_mode="r") for k in ("open", "high", "low", "close", "quote")}
    c = dict(files=0, rows=0, twice=0, short=0, bad=0, outside=0, no_trade=0, five=0, unequal=0, no_store=0)
    for f in sorted((EXT / "raw").rglob("klines/*/1m/*.zip")):
        b = bars(f)
        c["files"] += 1
        c["rows"] += len(b)
        c["twice"] += int(b["at"].duplicated().sum())
        c["short"] += len(b) < 1440
        c["bad"] += int((b[["open", "high", "low", "close"]] <= 0).any(axis=1).sum())
        c["outside"] += int(((b.high < b[["open", "close"]].max(axis=1)) | (b.low > b[["open", "close"]].min(axis=1))).sum())
        c["no_trade"] += int((b.quote == 0).sum())
        i = names.get(f.parts[-3])
        if i is None:
            c["no_store"] += 1
            continue
        b = b[b.quote > 0].drop_duplicates("at")
        g = b.groupby(b["at"].dt.floor("5min")).agg(open=("open", "first"), high=("high", "max"), low=("low", "min"), close=("close", "last"), quote=("quote", "sum"))
        k = ((g.index - pd.Timestamp("2020-01-01")) / pd.Timedelta("5min")).astype(int)
        same = np.ones(len(g), bool)
        for x in store:
            same &= np.isclose(g[x], np.asarray(store[x][i, k[0] : k[-1] + 1])[k - k[0]], rtol=1e-5)
        c["five"] += len(g)
        c["unequal"] += int((~same).sum())
    say("minute bars: " + ", ".join(f"{k} {v}" for k, v in c.items()))
    n, holes, low, wide, off = 0, [], 0, 0, []
    for f in sorted((EXT / "quotes").glob("*.parquet")):
        q = pd.read_parquet(f)
        n += len(q)
        q = q.sort_values("transaction_time", kind="stable")
        low += int((q.best_ask_price < q.best_bid_price).sum())
        wide += int((q[["best_bid_price", "best_ask_price"]] <= 0).any(axis=1).sum())
        gap = q.transaction_time.diff() / 1000
        holes.append(gap[gap < 3000].max())
        i = names.get(f.name.split("-")[0])
        if i is None:
            continue
        end = pd.date_range(*pd.to_datetime(q.transaction_time.iloc[[0, -1]], unit="ms").dt.ceil("5min"), freq="5min")[:-1]
        ms = end.astype("datetime64[ns]").astype("int64").to_numpy() // 10**6
        at = np.searchsorted(q.transaction_time.to_numpy(), ms) - 1
        ok = (at > 0) & (ms - q.transaction_time.to_numpy()[at] < 30_000)  # not in the hole between two cut windows
        bid, ask = q.best_bid_price.to_numpy()[at[ok]], q.best_ask_price.to_numpy()[at[ok]]
        last = np.asarray(store["close"][i, ((end[ok] - pd.Timestamp("2020-01-01")) / pd.Timedelta("5min")).astype(int) - 1])
        off.append(1e4 * np.abs(last / ((bid + ask) / 2) - 1) - 1e4 * (ask - bid) / (ask + bid))
    if holes:
        say(f"best prices: files {len(holes)}, rows {n}, crossed {low}, zero {wide}, longest hole in seconds: middle {np.median(holes):.0f}, largest {max(holes):.0f}, over a minute in {sum(h > 60 for h in holes)} files")
        d = np.concatenate(off)
        say(f"last trade of the store's five-minute bar against the best prices at its end ({len(d)} bars): within the spread and 1 bp {np.mean(d < 1):.1%}, beyond it by over 5 bp {np.mean(d > 5):.1%}, over 50 bp {np.mean(d > 50):.2%}")
    NOTE.write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
