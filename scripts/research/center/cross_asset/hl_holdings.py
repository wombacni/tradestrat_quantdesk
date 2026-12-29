# ruff: noqa: E501
"""Request `ca_hl_accounts`, step 2: every account's holdings on Hyperliquid once a day, at 00:00 UTC, into the store.

    QUANTDESK_STORE=... python hl_holdings.py load     # goes on where it stopped; a day that is there is not asked again
    QUANTDESK_STORE=... python hl_holdings.py check    # one line a day in checks.csv, faults listed
    QUANTDESK_STORE=... python hl_holdings.py missed <folder of hl_step1_load.py>   # what a daily picture does not see

One file at a time from Amazon's open bucket, a broken connection is tried again, a refusal stops the program. Addresses become numbers by
a keyed hash in memory and are never written. The key lies outside the store and outside every repository (KEY); without it later days
cannot be given the same numbers. No price is joined, no gain computed. All days lie in months locked for coins.
"""

import hashlib
import io
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

BASE = "https://aws-public-blockchain.s3.us-east-2.amazonaws.com/v1.1/hyperliquid/parquet/funding_payments/"
OUT = Path(os.environ["QUANTDESK_STORE"], "ext/ca_hl_accounts")
KEY = Path.home() / ".config/quantdesk/ca_hl_accounts.key"
FIRST, LAST = "2025-09-27", "2026-12-28"
VAULT = {  # the exchange's own vault and its parts, from memory
    "0xdfc24b077bc1425ad1dea75bcb6f8158e10df303", "0x010461c14e146ac35fe42271bdc1134ee31c703a",
    "0x2e3d94f0562703b25c83308a05046ddaf9a8dd14", "0x31ca8395cf837de08b24da3f660e77761dfb974b",
}


def fetch(url):
    for n in range(8):
        try:
            with urllib.request.urlopen(url, timeout=180) as a:
                x = a.read()
                if len(x) == int(a.headers["Content-Length"]):
                    return x
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            raise SystemExit(f"refused: {e.code} {url}") from e
        except (urllib.error.URLError, ConnectionError, TimeoutError, OSError):
            pass
        time.sleep(5 * (n + 1))
    raise SystemExit(f"no connection: {url}")


def load():
    key = bytes.fromhex(KEY.read_text().strip())
    known = {}
    (OUT / "holdings").mkdir(parents=True, exist_ok=True)
    log = OUT / "provenance.jsonl"
    for d in pd.date_range(FIRST, LAST).strftime("%Y-%m-%d"):
        target = OUT / "holdings" / f"{d}.parquet"
        if target.exists():
            continue
        name = f"date={d}/00.parquet"
        raw = fetch(BASE + name)
        if raw is None:
            print(d, "no file", flush=True)
            continue
        t = pq.read_table(io.BytesIO(raw), columns=["time", "coin", "user", "szi", "funding_rate"]).to_pandas()
        for a in set(t.user.unique()) - known.keys():
            known[a] = int.from_bytes(hashlib.blake2b(a.lower().encode(), digest_size=7, key=key).digest())
        own = t.user.str.lower().isin(VAULT)
        out = pd.DataFrame({"time": t.time, "coin": t.coin.astype("category"), "account": t.user.map(known).astype("int64"),
                            "size": t.szi.astype(float), "funding_rate": t.funding_rate.astype(float), "own_vault": own})
        part = target.with_suffix(".part")
        out.sort_values(["coin", "account"]).to_parquet(part, compression="zstd", index=False)
        part.rename(target)
        with log.open("a") as f:
            f.write(json.dumps({"file": BASE + name, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(), "rows": len(t), "loaded": time.strftime("%Y-%m-%dT%H:%M:%S")}) + "\n")
        time.sleep(0.5)
        if d.endswith(("-01", "-15")):
            print(d, len(t), flush=True)


def check():
    rows = []
    for d in pd.date_range(FIRST, LAST).strftime("%Y-%m-%d"):
        p = OUT / "holdings" / f"{d}.parquet"
        if not p.exists():
            rows.append({"day": d, "fault": "no file"})
            continue
        t = pd.read_parquet(p)
        g = t.groupby("coin", observed=True)["size"]
        gap = (g.sum().abs() / g.apply(lambda x: x.abs().sum())).max()
        off = (t.time - pd.Timestamp(d, tz="UTC")).dt.total_seconds()
        fault = [w for w, bad in (("long and short differ", gap > 1e-9), ("more than one picture", t.time.nunique() > 1), ("not at 00:00", off.abs().max() > 60),
                                  ("double rows", t.duplicated(["coin", "account"]).any()), ("empty size", (t["size"].isna() | (t["size"] == 0)).any())) if bad]
        rows.append({"day": d, "rows": len(t), "accounts": t.account.nunique(), "markets": t.coin.nunique(), "coins": int((~t.coin.cat.categories.str.contains(":")).sum()),
                     "largest gap": gap, "times": t.time.nunique(), "second": round(off.max(), 1), "fault": "; ".join(fault)})
    c = pd.DataFrame(rows)
    c.to_csv(OUT / "checks.csv", index=False)
    print("days", len(c), "with a file", int(c.rows.notna().sum()), "with a fault", int((c.fault != "").sum()))
    print(c[c.fault != ""].to_string())
    step = c.rows.pct_change().abs()
    print("days whose number of rows moves by more than a tenth:", c[step > 0.1][["day", "rows", "accounts", "markets"]].to_string())
    m = c.groupby(c.day.str[:7])[["rows", "accounts", "markets", "coins"]].median()
    print(m.round().astype("Int64").to_string())
    print("gigabytes kept", round(sum(f.stat().st_size for f in (OUT / "holdings").iterdir()) / 1e9, 2), "largest gap of all", np.nanmax(c["largest gap"]))


def missed():
    """The 08:00 pictures of step 1 against the pictures at midnight before and after."""
    for f in sorted(Path(sys.argv[2]).glob("h_*.pq")):
        d = pd.Timestamp(f.stem[2:])
        mid = pd.read_parquet(f).rename(columns={"user": "account", "szi": "size"})[["coin", "account", "size"]]
        a, b = (pd.read_parquet(OUT / "holdings" / f"{x:%Y-%m-%d}.parquet").astype({"coin": str})[["coin", "account", "size"]] for x in (d, d + pd.Timedelta(days=1)))
        t = mid.merge(a, on=["coin", "account"], how="left", suffixes=("", "_a")).merge(b, on=["coin", "account"], how="left", suffixes=("", "_b"))
        t["weight"] = t["size"].abs() / t.groupby("coin")["size"].transform(lambda x: x.abs().sum())
        side = np.sign(t["size"])
        none = t.size_a.isna() & t.size_b.isna()
        before = np.sign(t.size_a) == side
        both = a.merge(b, on=["coin", "account"], how="inner", suffixes=("", "_b"))
        print(f"{d:%Y-%m-%d}", "holdings at 08:00", len(t), "| in neither midnight picture", round(none.mean() * 100, 1), "% of them, median coin", round(t.weight.where(none, 0).groupby(t.coin).sum().median() * 100, 1),
              "% of its open size | same side at midnight before", round(before.mean() * 100, 1), "%, median coin", round(t.weight.where(before, 0).groupby(t.coin).sum().median() * 100, 1),
              "% | of the midnight holdings still there a day later", round(len(both) / len(a) * 100, 1), "%, unchanged in size", round(np.isclose(both["size"], both.size_b).sum() / len(a) * 100, 1), "%")


if __name__ == "__main__":
    {"load": load, "check": check, "missed": missed}[sys.argv[1]]()
