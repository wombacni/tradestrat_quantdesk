# ruff: noqa: E501
"""Step 1 of the request `ca_hl_accounts`: a few hourly files of Hyperliquid from Amazon's open bucket.

    python hl_step1_load.py <folder>

Only the files named in the request. An address becomes a number by a keyed hash as the file is read, the file as sent is deleted
at once; four addresses of the exchange's own vault (from memory) get a mark first. No price of another source, no gain is kept.
"""

import hashlib
import io
import json
import secrets
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

BASE = "https://aws-public-blockchain.s3.us-east-2.amazonaws.com/v1.1/hyperliquid/parquet/"
FILLS = [(d, h) for d in ("2025-08-15", "2025-12-15", "2026-06-15", "2026-11-15") for h in ("08", "20")]
LATER = {"2025-08-15": "2025-09-15", "2025-12-15": "2026-01-15", "2026-06-15": "2026-07-15", "2026-11-15": "2026-12-15"}
HELD = ("2025-12-15", "2026-01-15", "2026-06-15", "2026-07-15", "2026-11-15", "2026-12-15")
STATE = ("2025-08-15", "2026-11-15")
KEEP = ["time", "coin", "user", "side", "dir", "px", "sz", "crossed", "start_position", "liquidation", "twap_id", "tid"]
VAULT = {  # the exchange's own vault and its parts, from memory
    "0xdfc24b077bc1425ad1dea75bcb6f8158e10df303", "0x010461c14e146ac35fe42271bdc1134ee31c703a",
    "0x2e3d94f0562703b25c83308a05046ddaf9a8dd14", "0x31ca8395cf837de08b24da3f660e77761dfb974b",
}
sent = 0


def opened(request):
    """A broken connection is tried again; an answer that refuses (HTTP error) stops the program."""
    for n in range(5):
        try:
            return urllib.request.urlopen(request, timeout=120)
        except urllib.error.HTTPError:
            raise
        except (urllib.error.URLError, ConnectionError):
            time.sleep(5 * (n + 1))
    raise SystemExit("no connection")


class Remote(io.RawIOBase):
    """Reads parts of a file on the bucket, so that one column can be fetched alone."""

    def __init__(self, url):
        self.url, self.at = url, 0
        with opened(urllib.request.Request(url, method="HEAD")) as a:
            self.size = int(a.headers["Content-Length"])

    def seekable(self):
        return True

    def readable(self):
        return True

    def tell(self):
        return self.at

    def seek(self, n, how=0):
        self.at = n if how == 0 else (self.at if how == 1 else self.size) + n
        return self.at

    def readinto(self, b):
        global sent
        if self.at >= self.size or not len(b):
            return 0
        end = min(self.at + len(b), self.size) - 1
        with opened(urllib.request.Request(self.url, headers={"Range": f"bytes={self.at}-{end}"})) as a:
            x = a.read()
        sent += len(x)
        time.sleep(0.2)
        b[: len(x)] = x
        self.at += len(x)
        return len(x)


def main():
    global sent
    out = Path(sys.argv[1])
    path = out / "key"
    if not path.exists():
        path.touch(mode=0o600)
        path.write_text(secrets.token_hex(32))
    key = bytes.fromhex(path.read_text())

    def number(users):
        u = pd.Series(users.unique())
        n = u.map(lambda a: int.from_bytes(hashlib.blake2b(a.lower().encode(), digest_size=7, key=key).digest()))
        return users.map(dict(zip(u, n, strict=True)))

    def whole(name, target):
        global sent
        raw = out / target
        if not raw.exists():
            with opened(BASE + name) as a:
                raw.write_bytes(a.read())
            sent += raw.stat().st_size
            time.sleep(0.5)
        return raw

    for d, h in FILLS:
        done = out / f"f_{d}_{h}.pq"
        if not done.exists():
            raw = whole(f"fills/date={d}/node_fills_by_block-{h}.parquet", f"fills_{d}_{h}.parquet")
            t = pq.read_table(raw, columns=KEEP).to_pandas()
            t["vault"] = t.user.str.lower().isin(VAULT)
            t["user"] = number(t.user)
            gone = t.liquidation.map(lambda x: x["liquidated_user"] if x else None)
            t["forced"] = gone.notna()
            t["forced_user"] = number(gone.dropna()).reindex(t.index).astype("Int64")
            for c in ("px", "sz", "start_position"):
                t[c] = t[c].astype(float)
            t.drop(columns="liquidation").to_parquet(done)
            raw.unlink()
        late = out / f"u_{LATER[d]}_{h}.pq"
        if not late.exists():
            with io.BufferedReader(Remote(BASE + f"fills/date={LATER[d]}/node_fills_by_block-{h}.parquet"), 65536) as f:
                u = pq.ParquetFile(f).read(columns=["user"]).to_pandas().user
            pd.DataFrame({"user": number(u).unique()}).to_parquet(late)
        print("fills", d, h, "bytes so far", sent, flush=True)
    for d in HELD:
        done = out / f"h_{d}.pq"
        if not done.exists():
            files = "funding_payments/date=" + d + "/"
            raw = whole(files + "08.parquet", f"held_{d}.parquet")
            t = pq.read_table(raw, columns=["time", "coin", "user", "szi", "funding_rate", "block_time", "extra_json"]).to_pandas()
            t["vault"] = t.user.str.lower().isin(VAULT)
            t["user"] = number(t.user)
            for c in ("szi", "funding_rate"):
                t[c] = t[c].astype(float)
            t["extra"] = t.extra_json.notna()
            print("extra", t.extra_json.dropna().str.replace(r"0x[0-9a-fA-F]+", "0x", regex=True).head(2).tolist())
            t.drop(columns="extra_json").to_parquet(done)
            raw.unlink()
        print("held", d, sent, flush=True)
    for d in STATE:
        done = out / f"c_{d}.pq"
        if not done.exists():
            whole(f"asset_ctxs/date={d}/data.parquet", f"c_{d}.pq")
    print(json.dumps({"bytes this run": sent}))


if __name__ == "__main__":
    main()
