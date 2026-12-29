"""Load Coin Metrics community data to 31 December 2024 (request cr_coinmetrics_supply, CC BY-NC 4.0).

Stages: catalog, series, vintages. Writes only into $QUANTDESK_STORE/ext/cr_coinmetrics/. No row after
2024-12-31 is asked for or written; nothing fetched is committed. One connection, at most 5 requests in
6 seconds (the stated limit is 10), generic client name, no key.
"""
# ruff: noqa: E501
import csv
import hashlib
import io
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import pandas as pd

STORE = Path(os.environ["QUANTDESK_STORE"])
OUT = STORE / "ext" / "cr_coinmetrics"
API = "https://community-api.coinmetrics.io/v4/"
GH = "https://api.github.com/repos/coinmetrics/data/"
RAW = "https://raw.githubusercontent.com/coinmetrics/data/"
END = "2024-12-31"
MAX_BYTES = 0.29e9
UA = {"User-Agent": "research-client/1.0"}
# Measures kept beside the four asked for, where the catalogue shows them as free and daily.
METRICS = [
    "CapMrktEstUSD", "CapMrktCurUSD", "PriceUSD", "ReferenceRateUSD", "SplyCur", "AssetEODCompletionTime",
    "AdrActCnt", "TxCnt", "TxTfrCnt", "TxTfrValAdjUSD", "FlowInExUSD", "FlowOutExUSD", "FlowInExNtv",
    "FlowOutExNtv", "SplyExNtv", "IssTotNtv", "IssTotUSD", "FeeTotNtv", "SplyFF", "volume_reported_spot_usd_1d", "AdrBalCnt", "CapMVRVCur",
]
_last = [0.0]


def fetch(url, pause=1.2):
    """One request, spaced. 401 and 403 end the run; 429 waits as told."""
    for attempt in range(6):
        wait = _last[0] + pause - time.time()
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180) as r:
                return r.read(), dict(r.headers)
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                raise SystemExit(f"refused {e.code} at {url}: {e.read()[:300]!r}") from e
            if e.code == 429:
                time.sleep(float(e.headers.get("Retry-After") or 30))
                continue
            if e.code >= 500:
                time.sleep(10 * (attempt + 1))
                continue
            raise
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            time.sleep(10 * (attempt + 1))
    raise SystemExit(f"gave up at {url}")


def size():
    return sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file())


def note(**rec):
    with open(OUT / "provenance.jsonl", "a") as f:
        f.write(json.dumps({"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), **rec}) + "\n")


def catalog():
    url = API + "catalog-v2/asset-metrics?page_size=1000"
    rows, n, total = [], 0, 0
    while url:
        body, _ = fetch(url)
        total += len(body)
        n += 1
        j = json.loads(body)
        for a in j["data"]:
            for m in a["metrics"]:
                for fr in m["frequencies"]:
                    if fr["frequency"] == "1d" and fr.get("community"):
                        rows.append((a["asset"], m["metric"], fr["min_time"][:10], fr["max_time"][:10]))
        url = j.get("next_page_url")
    c = pd.DataFrame(rows, columns=["asset", "metric", "first", "last"])
    c.to_csv(OUT / "catalog_1d_community.csv.gz", index=False)
    note(stage="catalog", requests=n, bytes=total, rows=len(c), assets=int(c.asset.nunique()))
    s = c.groupby("metric").agg(assets=("asset", "nunique"), first=("first", "min"), last=("last", "max"))
    s.sort_values("assets", ascending=False).to_csv(OUT / "catalog_by_metric.csv")
    print(n, "requests", total, "bytes", c.asset.nunique(), "assets")
    print(s.sort_values("assets", ascending=False).to_string())


def series():
    c = pd.read_csv(OUT / "catalog_1d_community.csv.gz", keep_default_na=False, na_values=[])
    c = c[c.metric.isin(METRICS) & (c["first"] <= END)]
    have = c.groupby("asset").metric.apply(set)
    wanted = sorted(a for a, m in have.items() if m & {"CapMrktEstUSD", "CapMrktCurUSD", "SplyCur", "PriceUSD"})
    metrics = [m for m in METRICS if m in set(c.metric)]
    print(len(wanted), "assets", metrics)
    rows, stats = [], {"requests": 0, "bytes": 0}
    for i in range(0, len(wanted), 40):
        part = wanted[i:i + 40]
        q = {"assets": ",".join(part), "metrics": ",".join(metrics), "frequency": "1d", "end_time": END,
             "page_size": 10000, "paging_from": "start", "ignore_forbidden_errors": "true",
             "ignore_unsupported_errors": "true"}
        url = API + "timeseries/asset-metrics?" + urllib.parse.urlencode(q)
        got = 0
        while url:
            body, _ = fetch(url)
            j = json.loads(body)
            stats["requests"] += 1
            stats["bytes"] += len(body)
            data = j["data"]
            assert all(r["time"][:10] <= END for r in data), "a row after the end date"
            rows.extend(data)
            got += len(data)
            url = j.get("next_page_url")
        note(stage="series", batch=i // 40, assets=len(part), rows=got, first=part[0], last=part[-1])
        print(i // 40, got, stats, flush=True)
    d = pd.DataFrame(rows)
    d["day"] = pd.to_datetime(d.pop("time").str[:10])
    for col in d.columns.difference(["asset", "day"]):
        if col.endswith("-status") or col.endswith("-status-time"):
            continue
        d[col] = pd.to_numeric(d[col], errors="raise")
    d = d[["asset", "day"] + [x for x in d.columns if x not in ("asset", "day")]].sort_values(["asset", "day"])
    d.to_parquet(OUT / "daily.parquet", compression="zstd", index=False)
    note(stage="series_done", rows=len(d), assets=int(d.asset.nunique()), columns=list(d.columns), **stats)
    print(len(d), d.asset.nunique(), d.day.min(), d.day.max(), list(d.columns), size())


# The repository's history was cut on 26 March 2026 ("Initial commit"); public forks keep the old daily commits.
VINTAGES = {
    "2021-06-30": "jedsonpinto/data", "2021-12-31": "li294151664/data", "2022-06-30": "slowcoder-fastsleeper/data",
    "2022-12-31": "shivam7207/data", "2023-06-30": "shivam7207/data", "2023-12-31": "shivam7207/data",
    "2024-06-30": "croque-m/coinmetrics-data", "2024-12-31": "wds33817/data",
}
COINS = """apt arb op sui dydx ape axs imx sei tia strk eigen avax sol near flow gal ldo 1inch uni aave crv sand mana
gmt pyth jup wld blur id altlayer alt manta matic pol ftm luna lunc cocos srm perp hnt
btc eth bnb xrp doge ada dot ltc bch link xlm etc trx atom fil icp ftt algo grt snx comp mkr yfi sushi zec xtz
ens rndr inj fet enj chz theta egld kava waves lrc""".split()
KEEP = ["CapMrktEstUSD", "CapMrktCurUSD", "PriceUSD", "ReferenceRateUSD", "SplyCur"]


def vintages():
    d = OUT / "vintages"
    d.mkdir(exist_ok=True)
    heads = []
    for day, repo in VINTAGES.items():
        api = f"https://api.github.com/repos/{repo}/"
        body, _ = fetch(f"{api}commits?per_page=1&until={day}T23:59:59Z", 2.0)
        c = json.loads(body)[0]
        sha, when = c["sha"], c["commit"]["committer"]["date"]
        body, _ = fetch(f"{api}git/trees/{sha}?recursive=1", 2.0)
        tree = json.loads(body)
        files = {t["path"]: t.get("size", 0) for t in tree["tree"] if t["type"] == "blob"}
        names = sorted(p[4:-4] for p in files if p.startswith("csv/") and p.endswith(".csv"))
        heads.append({"vintage": day, "repo": repo, "sha": sha, "committed": when,
                      "author": c["commit"]["committer"]["name"], "files": len(names),
                      "truncated": tree.get("truncated"), "names": names})
        (d / "commits.json").write_text(json.dumps(heads))
        print(day, repo, sha[:10], when, c["commit"]["committer"]["name"], len(names), flush=True)
    for h in heads:
        out = d / f"{h['vintage']}.parquet"
        if out.exists():
            continue
        want = [n for n in h["names"] if n in COINS or (n.split("_")[0] in COINS and "_" in n)]
        frames, got = [], 0
        for n in want:
            url = f"https://raw.githubusercontent.com/{h['repo']}/{h['sha']}/csv/{urllib.parse.quote(n)}.csv"
            body, _ = fetch(url, 1.0)
            got += len(body)
            r = csv.DictReader(io.StringIO(body.decode("utf-8", "replace")))
            tcol = r.fieldnames[0]
            cols = [k for k in KEEP if k in r.fieldnames]
            rows = [[x[tcol][:10]] + [x[k] for k in cols] for x in r if x[tcol][:10] <= END]
            f = pd.DataFrame(rows, columns=["day"] + cols)
            f.insert(0, "asset", n)
            frames.append(f)
            note(stage="vintage_file", vintage=h["vintage"], asset=n, bytes=len(body),
                 sha256=hashlib.sha256(body).hexdigest()[:16], rows=len(f), time_column=tcol, columns=len(r.fieldnames))
        v = pd.concat(frames, ignore_index=True)
        v["day"] = pd.to_datetime(v.day)
        for k in KEEP:
            if k in v:
                v[k] = pd.to_numeric(v[k].replace("", None), errors="raise")
        v.to_parquet(out, compression="zstd", index=False)
        print(h["vintage"], len(want), "files", got, "bytes", len(v), "rows", list(v.columns), size(), flush=True)
        assert size() < MAX_BYTES


def dropped():
    """Assets that the vintages carry and today's interface gives no price for: the free data lost them.

    Taken from the last vintage that has each file (31 December 2024, else an older one).
    """
    d = OUT / "vintages"
    heads = json.loads((d / "commits.json").read_text())
    now = pd.read_parquet(OUT / "daily.parquet", columns=["asset", "PriceUSD"])
    have = set(now.dropna().asset)
    where = {}
    for h in heads:
        for n in h["names"]:
            if n not in have:
                where[n] = h
    out = d / "dropped.parquet"
    frames, got, without = [], 0, []
    for i, (n, h) in enumerate(sorted(where.items())):
        url = f"https://raw.githubusercontent.com/{h['repo']}/{h['sha']}/csv/{urllib.parse.quote(n)}.csv"
        body, _ = fetch(url, 0.8)
        got += len(body)
        r = csv.DictReader(io.StringIO(body.decode("utf-8", "replace")))
        tcol = r.fieldnames[0]
        cols = [k for k in KEEP if k in r.fieldnames]
        note(stage="dropped_file", vintage=h["vintage"], asset=n, bytes=len(body), columns=len(r.fieldnames),
             kept=cols, sha256=hashlib.sha256(body).hexdigest()[:16])
        if not cols:
            without.append(n)
            continue
        rows = [[x[tcol][:10]] + [x[k] for k in cols] for x in r if x[tcol][:10] <= END]
        f = pd.DataFrame(rows, columns=["day"] + cols)
        f.insert(0, "asset", n)
        f.insert(1, "vintage", h["vintage"])
        frames.append(f)
        if i % 100 == 0:
            print(i, len(where), got, flush=True)
    v = pd.concat(frames, ignore_index=True)
    v["day"] = pd.to_datetime(v.day)
    for k in KEEP:
        if k in v:
            v[k] = pd.to_numeric(v[k].replace("", None), errors="raise")
    v = v.dropna(subset=[k for k in KEEP if k in v], how="all")
    v.to_parquet(out, compression="zstd", index=False)
    print(len(where), "files", got, "bytes;", v.asset.nunique(), "assets kept", len(v), "rows;",
          len(without), "files without any of the columns;", size())
    assert size() < MAX_BYTES


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    {"catalog": catalog, "series": series, "vintages": vintages, "dropped": dropped}[sys.argv[1]]()
