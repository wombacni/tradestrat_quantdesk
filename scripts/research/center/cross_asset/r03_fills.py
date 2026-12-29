"""Part B of the request `ca_nonstock_perps`: fills of xyz in 24 two-hour windows of Amazon's table.

    python r03_fills.py load <folder>
    python r03_fills.py check <folder>

The folder is scratch and is deleted after the recomputation. Nothing here prints a price, a
direction of a price or a gain: the output is names of columns and counts. The account column is
never read,
and of a forced closing only the method and mark price (the address beside them is not read).
"""

import hashlib
import io
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[4]
BASE = "https://aws-public-blockchain.s3.us-east-2.amazonaws.com/"
TABLE = "v1.1/hyperliquid/parquet/fills/date={day}/node_fills_by_block-{hour:02d}.parquet"
# Sunday, closing day, first hour of the opening window (the plan on the round page)
DRAWN = [
    ("2025-12-07", "2025-12-08", 16), ("2026-01-11", "2026-01-12", 16),
    ("2026-02-08", "2026-02-09", 16), ("2026-03-29", "2026-03-30", 14),
    ("2026-04-19", "2026-04-20", 14), ("2026-05-31", "2026-06-01", 14),
    ("2026-06-14", "2026-06-15", 14), ("2026-07-12", "2026-07-13", 14),
    ("2026-08-02", "2026-08-03", 14), ("2026-09-06", "2026-09-08", 14),
    ("2026-10-04", "2026-10-05", 14), ("2026-11-29", "2026-11-30", 16),
]
WINDOWS = [w for sun, day, hour in DRAWN for w in ((sun, 20), (day, hour))]
COLUMNS = ["time", "coin", "side", "px", "sz", "crossed", "dir", "fee", "fee_token", "builder_fee",
           "deployer_fee", "oid", "tid", "liquidation.method", "liquidation.mark_px"]
STOP = 1.5e9
sent = 0


def opened(url, headers=None):
    """A broken connection is tried again; a refusal (HTTP error) ends the program."""
    request = urllib.request.Request(url, headers={"User-Agent": "research-script/1.0",
                                                   **(headers or {})})
    for n in range(5):
        try:
            with urllib.request.urlopen(request, timeout=120) as a:
                return a.read(), a.headers
        except urllib.error.HTTPError:
            raise
        except (urllib.error.URLError, ConnectionError, TimeoutError):
            time.sleep(5 * (n + 1))
    raise SystemExit("no connection")


class Remote(io.RawIOBase):
    """Reads exact parts of a file on the bucket."""

    def __init__(self, key):
        self.url, self.at = BASE + key, 0
        _, headers = opened(self.url, {"Range": "bytes=-8"})
        self.size = int(headers["Content-Range"].split("/")[1])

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
        x = opened(self.url, {"Range": f"bytes={self.at}-{end}"})[0]
        sent += len(x)
        time.sleep(0.1)
        b[: len(x)] = x
        self.at += len(x)
        return len(x)


def exists(key):
    x = opened(BASE + "?list-type=2&prefix=" + urllib.parse.quote(key))[0]
    return f"<Key>{key}</Key>".encode() in x


def part(key):
    """The xyz rows of one hourly file, from the row groups whose names can hold xyz."""
    f = pq.ParquetFile(Remote(key), pre_buffer=True)
    groups = []
    for i in range(f.metadata.num_row_groups):
        g = f.metadata.row_group(i)
        leaves = {g.column(j).path_in_schema: g.column(j) for j in range(g.num_columns)}
        s = leaves["coin"].statistics
        if s is None or (s.max >= "xyz:" and s.min <= "xyz:~"):
            groups.append(i)
    if not groups:
        return None, 0
    t = f.read_row_groups(groups, columns=COLUMNS)
    liq = t.column("liquidation").combine_chunks()
    method = liq.field("method")
    mark = liq.field("mark_px")
    t = t.drop_columns(["liquidation"])
    for name in ("px", "sz", "fee", "builder_fee", "deployer_fee"):
        t = t.set_column(t.schema.get_field_index(name), name, t.column(name).cast(pa.float64()))
    d = t.to_pandas()
    d["forced_method"] = method.to_pandas()
    d["forced_mark_px"] = mark.cast(pa.float64()).to_pandas()
    return d[d.coin.str.startswith("xyz:")], len(groups)


def beat(what):
    a = subprocess.run([sys.executable, str(ROOT / "scripts/research_center.py"), "beat",
                        "cross_asset/data", what], capture_output=True, text=True, cwd=ROOT)
    return "SAVE" in a.stdout


def load(out):
    global sent
    out.mkdir(parents=True, exist_ok=True)
    ledger = out / "ledger.jsonl"
    done = [json.loads(x) for x in ledger.read_text().splitlines()] if ledger.exists() else []
    have = {x["file"] for x in done}
    before = sum(x["bytes"] for x in done)
    for n, (day, hour) in enumerate(WINDOWS):
        name = f"{day}_{hour:02d}.parquet"
        if name in have:
            continue
        start = pd.Timestamp(f"{day} {hour:02d}:00", tz="UTC")
        end = start + pd.Timedelta(hours=2)
        at, parts, sources, missing, groups = sent, [], [], [], 0
        # the third hour holds fills stamped just before the window's end
        for h in (hour, hour + 1, hour + 2):
            key = TABLE.format(day=day, hour=h)
            if not exists(key):
                missing.append(key)
                continue
            d, k = part(key)
            sources.append(key)
            groups += k
            if d is not None:
                inside = d[(d.time >= start) & (d.time < end)].copy()
                inside["file_hour"] = h
                parts.append(inside)
            if before + sent > STOP:
                raise SystemExit(f"STOP: {round((before + sent) / 1e6)} MB through")
        d = pd.concat(parts, ignore_index=True)
        d.to_parquet(out / name, index=False)
        line = {"file": name, "source": sources, "missing": missing, "row_groups": groups,
                "bytes": sent - at, "rows": len(d),
                "rows_from_third_hour": int((d.file_hour == hour + 2).sum()),
                "sha256": hashlib.sha256((out / name).read_bytes()).hexdigest()}
        with ledger.open("a") as f:
            f.write(json.dumps(line) + "\n")
        print(n + 1, name, "rows", len(d), "third hour", line["rows_from_third_hour"], "MB",
              round(line["bytes"] / 1e6, 1), "so far", round((before + sent) / 1e6),
              "missing", missing, flush=True)
        if beat(f"fills B {n + 1}/24"):
            print("SAVE: stopped after", name)
            break


def check(out):
    bars = Path(os.environ["QUANTDESK_STORE"]) / "ext/ca_nonstock_perps/bars_2h"
    every = []
    for day, hour in WINDOWS:
        d = pd.read_parquet(out / f"{day}_{hour:02d}.parquet")
        d["window"] = pd.Timestamp(f"{day} {hour:02d}:00", tz="UTC")
        every.append(d)
    d = pd.concat(every, ignore_index=True)
    print("windows", d.window.nunique(), "rows", len(d), "contracts", d.coin.nunique())
    print("empty values", {c: int(d[c].isna().sum()) for c in d.columns if d[c].isna().any()})
    print("px or sz not above zero", int(((d.px <= 0) | (d.sz <= 0)).sum()))
    print("full duplicate rows", int(d.duplicated().sum()))

    print("\n## two rows a trade")
    d["buy"] = d.side == "B"
    g = d.groupby(["window", "coin", "tid"], sort=False).agg(
        rows=("oid", "size"), crossed=("crossed", "sum"), buys=("buy", "sum"), px=("px", "nunique"),
        sz=("sz", "nunique"), time=("time", "nunique"), forced=("forced_method", "count"))
    print("trades (tid)", len(g), "rows per tid", g.rows.value_counts().to_dict())
    print("crossed rows per tid", g.crossed.value_counts().to_dict())
    two = g[g.rows == 2]
    print("of pairs: not one buy and one sell", int((two.buys != 1).sum()), "; price differs",
          int((two.px != 1).sum()), "; size differs", int((two.sz != 1).sum()), "; time differs",
          int((two.time != 1).sum()))

    print("\n## fills against the bars of part A")
    d["dollars"] = d.px * d.sz
    taker = d[d.crossed].groupby(["coin", "window"]).agg(
        takers=("sz", "size"), contracts=("sz", "sum"), dollars=("dollars", "sum"))
    taker["rows"] = d.groupby(["coin", "window"]).size()
    got = []
    for w in sorted(d.window.unique()):
        for path in bars.glob("*.parquet"):
            b = pd.read_parquet(path)
            b = b[(b.start == w) & (b.trades > 0)]
            if len(b):
                r = b.iloc[0]
                middle = (r.open + r.high + r.low + r.close) / 4
                got.append({"coin": path.stem.replace("_", ":", 1), "window": w,
                            "n": int(r.trades), "v": float(r.volume), "open": r.open,
                            "high": r.high, "low": r.low, "close": r.close,
                            "approx": float(r.volume * middle)})
    m = pd.DataFrame(got).set_index(["coin", "window"]).join(taker, how="outer")
    print("contract-windows: bars with trades", int(m.n.notna().sum()), "; fills",
          int(m.takers.notna().sum()), "; only bars", int(m.takers.isna().sum()), "; only fills",
          int(m.n.isna().sum()))
    both = m.dropna()
    for label, a in (("crossed rows", both.takers), ("all rows", both.rows)):
        diff = both.n - a
        print(f"bar trades - {label}: equal in {int((diff == 0).sum())} of {len(both)};",
              "sum bars", int(both.n.sum()), "sum fills", int(a.sum()),
              "ratio", round(both.n.sum() / a.sum(), 5))
    rel = (both.v - both.contracts).abs() / both.contracts
    print("volume against contracts of crossed rows: within 1e-9 in", int((rel < 1e-9).sum()),
          "; within 0.1% in", int((rel < 1e-3).sum()), "; over 1% in", int((rel > 0.01).sum()),
          "; largest", f"{rel.max():.2e}", "; sum ratio bars/fills",
          round(both.v.sum() / both.contracts.sum(), 6))
    print("dollars: fills bn", round(both.dollars.sum() / 1e9, 4), "bars, approximate, bn",
          round(both.approx.sum() / 1e9, 4))
    per = both.approx / both.dollars - 1
    print("dollars bars/fills - 1 by contract-window: median size", f"{per.abs().median():.1e}",
          "; over 1% in", int((per.abs() > 0.01).sum()))
    w = both.assign(diff=(both.takers - both.n)).groupby("window")[["diff", "takers", "n"]].sum()
    print("windows where the count differs:", {str(k): int(v) for k, v in w["diff"].items() if v})

    # yes or no only: is each of the bar's four prices the one of the fills?
    # the order of fills inside one millisecond is unknown: open and close may be any of them
    t = d[d.crossed]
    at = t.groupby(["coin", "window"]).time
    high_low = t.groupby(["coin", "window"]).px.agg(["max", "min"]).reindex(both.index)
    for c, edge in (("open", at.transform("min")), ("close", at.transform("max"))):
        x = t[t.time == edge].join(both[c], on=["coin", "window"])
        same = ((x.px - x[c]).abs() <= 1e-9 * x[c]).groupby([x.coin, x.window]).any()
        print(f"bar {c} equal to a fill of that millisecond in {int(same.sum())} of {len(same)}")
    for c, col, sign in (("high", "max", 1), ("low", "min", -1)):
        off = sign * (both[c] - high_low[col])
        differs = off.abs() > 1e-9 * both[c]
        print(f"bar {c} equal to the fills in {int((~differs).sum())} of {len(both)};",
              "bar wider", int((differs & (off > 0)).sum()), "; bar narrower",
              int((differs & (off < 0)).sum()), "; off over 0.1%",
              int((off.abs() > 1e-3 * both[c]).sum()))

    print("\n## fees (rates in percent of px x sz)")
    print("fee_token", d.fee_token.value_counts().to_dict())
    for c in ("fee", "builder_fee", "deployer_fee"):
        x = d[c].fillna(0)
        print(c, "rows above 0:", int((x > 0).sum()), "below 0:", int((x < 0).sum()),
              "empty:", int(d[c].isna().sum()))
    t = d[d.crossed & d.forced_method.isna()].copy()
    t["builder"] = t.builder_fee.fillna(0)
    t["deployer"] = t.deployer_fee.fillna(0)
    dear = {"xyz:BMNR", "xyz:GOLD", "xyz:MSTR", "xyz:PURRDAT", "xyz:STRC", "xyz:WULF"}
    plateaus = [0.0, 0.0018, 0.0027, 0.0036, 0.0045, 0.0054, 0.0063, 0.0072, 0.0081, 0.0086, 0.009,
                0.018, 0.027, 0.036, 0.045, 0.054, 0.063, 0.072, 0.081, 0.086, 0.09]
    big = t.dollars >= 100  # rounding of small fees blurs the rate
    for label, x in (("fee", t.fee), ("fee - builder_fee", t.fee - t.builder)):
        rate = (x / t.dollars * 100)[big]
        near = np.full(len(rate), "other", dtype=object)
        for p in plateaus:
            tol = max(p * 0.01, 0.00005)
            near[np.abs(rate.values - p) <= tol] = str(p)
        for group, mask in (("growth list", ~t.coin[big].isin(dear)),
                            ("six dear names", t.coin[big].isin(dear))):
            for has, hm in (("no builder", t.builder[big] == 0), ("builder", t.builder[big] > 0)):
                sel = near[(mask & hm).values]
                s = pd.Series(sel).value_counts()
                print(label, "|", group, "|", has, "| rows", len(sel), "|",
                      {k: int(v) for k, v in s.head(9).items()})
        below = rate < 0.03
        mask = ~t.coin[big].isin(dear)
        print(label, "below 0.03: growth list", int((below & mask).sum()), "of", int(mask.sum()),
              "; six dear", int((below & ~mask).sum()), "of", int((~mask).sum()))
    paid = t[t.fee > 0]
    for has, x in (("no builder", paid[paid.builder == 0]), ("builder", paid[paid.builder > 0])):
        r = (x.deployer / x.fee).round(2)
        r2 = (x.deployer / (x.fee - x.builder)).round(2)
        print("deployer_fee / fee", has, r.value_counts().head(5).to_dict())
        print("deployer_fee / (fee - builder_fee)", has, r2.value_counts().head(5).to_dict())
    print("builder_fee > fee in rows:", int((t.builder > t.fee + 1e-9).sum()), "of",
          int((t.builder > 0).sum()), "with a builder")
    mk = d[~d.crossed]
    print("fee below 0: resting rows", int((mk.fee < 0).sum()), "; crossing rows",
          int((d[d.crossed].fee < 0).sum()))
    print("maker rows with deployer_fee above 0:", int((mk.deployer_fee > 0).sum()), "of", len(mk))

    # fee mode by contract and window: the highest rate shows it, the plan asks the middle
    u = t.assign(raw=t.fee / t.dollars * 100, net=(t.fee - t.builder) / t.dollars * 100)
    mode = u.groupby(["window", "coin"])[["raw", "net"]].median()
    mode["top"] = u[u.dollars >= 100].groupby(["window", "coin"]).net.max()
    high = mode.top > 0.0095
    print("contract-windows", len(mode), "dear by highest rate", int(high.sum()), "by name",
          mode[high].reset_index().coin.value_counts().to_dict())
    for c in ("raw", "net"):
        print(c, "middle rate: dear read as cheap", int((high & (mode[c] < 0.03)).sum()),
              "; cheap read as dear", int((~high & (mode[c] >= 0.03)).sum()))

    print("\n## forced closings")
    f = d[d.forced_method.notna()]
    print("rows", len(f), "methods", f.forced_method.value_counts().to_dict())
    print("by crossed", {str(k): int(v) for k, v in f.crossed.value_counts().items()})
    fg = g[g.forced > 0]
    print("trades with a marked row", len(fg), "marked rows per trade",
          fg.forced.value_counts().to_dict())

    def kind(x):  # the long or short of a position is not printed
        return x.str.replace("Long", "X").str.replace("Short", "X")

    print("dir of marked crossed rows", kind(f[f.crossed].dir).value_counts().to_dict())
    print("dir of marked resting rows", kind(f[~f.crossed].dir).value_counts().head(8).to_dict())
    print("dir of all rows", kind(d.dir).value_counts().to_dict())
    odd = d[d.dir.str.contains("Liquidat|Delever", regex=True)]
    print("rows with such a dir but no mark", int(odd.forced_method.isna().sum()), "of", len(odd))

    print("\n## the plan's orders")
    o = d[d.crossed & d.forced_method.isna()]
    o = o.groupby(["window", "coin", "oid", "time"], sort=False).agg(
        dollars=("dollars", "sum"), buys=("buy", "sum"), rows=("buy", "size")).reset_index()
    mixed = (o.buys > 0) & (o.buys < o.rows)
    print("orders", len(o), "; with rows on both sides", int(mixed.sum()),
          "; below 1,000 dollars", int((o.dollars < 1000).sum()))
    edge = ((o.time - o.window < pd.Timedelta(minutes=5))
            | (o.window + pd.Timedelta(hours=2) - o.time < pd.Timedelta(minutes=5)))
    print("orders within 5 minutes of a window edge", int(edge.sum()))
    o["buy"] = o.buys > 0
    small = o[o.dollars < 1000].groupby(["window", "coin", "buy"]).size().unstack(fill_value=0)
    ok = (small.reindex(columns=[True, False], fill_value=0) >= 5).all(axis=1)
    print("contract-windows with a trade", d.groupby(["window", "coin"]).ngroups,
          "; with 5 small orders each way", int(ok.sum()))


if __name__ == "__main__":
    what, folder = sys.argv[1], Path(sys.argv[2])
    load(folder) if what == "load" else check(folder)
