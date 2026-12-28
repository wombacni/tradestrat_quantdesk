# ruff: noqa  (tests of the one-off loader; made-up answers, made-up key, temporary store, no network)
"""Run: python auctions_test.py. Every case starts the loader's real ``main()`` in its own process, through the desk's provider and the
vendor's client; only ``requests.Session.request`` is replaced. Also tests auctions_check.py on made-up data."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from collections import namedtuple
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
KEY, SECRET = "PKMADEUPKEY0123456789", "madeUpSecretZZ9876543210abcdefXY"
LABELS = ["AAPL", "CELG", "ESRX", "CA", "IBM", "TWX", "MON", "KBR", "TRN", "GME"] + [f"X{i:02d}" for i in range(40)]


# ------------------------------------------------------------------------------- child: the real program, fake transport
def child(store, scenario):
    import getpass

    import requests

    sys.path.insert(0, str(HERE))
    import auctions_pull as a

    a.STORE = Path(store)
    a.SLEEP = lambda s: None
    a.UNIT_SYMBOLS, a.PAGE = 25, 10_000
    calls = {"n": 0, "429": 0, "conn": 0}

    def answer(status, body, headers=None):
        r = requests.Response()
        r.status_code, r._content = status, json.dumps(body).encode()
        r.headers.update(headers or {})
        r.url = a.HOST + "/v2/stocks/auctions"
        return r

    def fake(self, method, url, **kw):
        calls["n"] += 1
        h, p = kw["headers"], kw.get("params") or {}
        echo = {"message": f"echo {dict(h)}"}                      # the worst a server could do
        assert method == "GET" and url == "https://data.alpaca.markets/v2/stocks/auctions", url
        assert h["APCA-API-KEY-ID"] == KEY and h["APCA-API-SECRET-KEY"] == SECRET
        assert kw.get("timeout") and self.trust_env is False
        assert "2017-01-01" <= p["start"] <= p["end"] <= "2021-12-31", p
        with open(Path(store) / "requests.log", "a") as f:
            f.write(json.dumps(p) + "\n")
        if scenario in ("401", "403"):
            return answer(int(scenario), echo)
        if scenario == "429" and calls["429"] < 3:
            calls["429"] += 1
            return answer(429, echo, {"x-ratelimit-reset": "0"})
        if scenario == "429forever":
            return answer(429, echo)
        if scenario == "drop" and calls["n"] > 6:
            raise requests.ConnectionError(f"connection lost, headers were {dict(h)}")
        if scenario == "boom" and calls["n"] > 3:
            raise RuntimeError(f"{dict(h)} {url} {p}")
        if scenario == "ctrlc" and calls["n"] > 6:
            raise KeyboardInterrupt(str(dict(h)))
        symbols = p["symbols"].split(",")
        if "X07" in symbols and scenario != "empty":
            return answer(400, echo)                               # an unknown symbol refuses the whole request
        days = [d.date().isoformat() for d in pd.bdate_range(p["start"], p["end"])][:6]
        if scenario == "row2022" and calls["n"] > 4:
            days = days + ["2022-01-03"]
        if scenario == "time2022" and calls["n"] > 4:
            days = days[:1]
        if scenario == "empty":
            return answer(200, {"auctions": {}, "next_page_token": None})
        rows = []
        for s in symbols:
            for d in days:
                t = "2022-01-03T14:30:00Z" if scenario == "time2022" and calls["n"] > 4 else f"{d}T14:30:00.1Z"
                rows.append((s, {"d": d, "o": [{"t": t, "x": "Q", "p": 10.0, "s": 500, "c": "O"}, {"t": t, "x": "P", "p": 10.01, "s": 7, "c": "Q"}],
                                 "c": [{"t": f"{d}T21:00:00Z", "x": "Q", "p": 10.5, "s": 900, "c": "6", "z": "C"}]}))
        at, size = int(p.get("page_token") or 0), 40                # several pages
        out = {}
        for s, row in rows[at:at + size]:
            out.setdefault(s, []).append(row)
        return answer(200, {"auctions": out, "next_page_token": str(at + size) if at + size < len(rows) else None})

    requests.Session.request = fake
    usage = namedtuple("u", "total used free")
    free = {"full": 20e9, "little": 30.0001e9}.get(scenario, 70e9)
    calls_disk = {"n": 0}

    def disk_usage(path):
        calls_disk["n"] += 1
        return usage(5e11, 0, 25e9 if scenario == "fills" and calls_disk["n"] > 5 else free)

    shutil.disk_usage = disk_usage
    if scenario == "little":
        real = a.estimate
        a.estimate = lambda s, p: {**real(s, p), "raw_gb": 1.0, "raw_and_clean_gb": 2.0}
    if scenario == "big":
        real = a.estimate
        a.estimate = lambda s, p: {**real(s, p), "raw_gb": 2.6, "raw_and_clean_gb": 5.2}
    if scenario in ("typed", "typedbad", "notty"):
        typed = iter([KEY, SECRET] if scenario == "typed" else [KEY + "\nX: y", SECRET])
        getpass.getpass = lambda prompt="": next(typed)
        sys.stdin.isatty = lambda: scenario != "notty"
    sys.argv = [str(HERE / "auctions_pull.py")] + (["--key", KEY] if scenario == "args" else [])
    sys.exit(a.main())


# ------------------------------------------------------------------------------- parent
def make_store(root):
    (root / "meta").mkdir(parents=True)
    (root / "ext/alpaca_minutes/state").mkdir(parents=True)
    (root / "ext/us_smid_universe/clean").mkdir(parents=True)
    days = pd.bdate_range("2016-01-04", "2023-12-29")
    pd.DataFrame({"date": days}).to_parquet(root / "ext/alpaca_minutes/sessions.parquet")
    pd.DataFrame({"ticker": LABELS[:10], "start": "2010-01-01", "end": [""] * 9 + ["2019-06-03"]}).to_csv(root / "meta/sp500_membership.csv", index=False)
    pd.DataFrame({"ticker": ["AAPL"], "start": ["2010-01-01"], "end": [""]}).to_csv(root / "meta/ndx100_membership.csv", index=False)
    m = [{"index": "S&P MidCap 400", "date": pd.Timestamp("2016-12-31"), "label": x, "known_from": pd.Timestamp("2016-12-31")} for x in LABELS[10:30]]
    m += [{"index": "S&P SmallCap 600", "date": pd.Timestamp("2016-12-31"), "label": x, "known_from": pd.Timestamp("2016-12-31")} for x in LABELS[30:]]
    pd.DataFrame(m).to_parquet(root / "ext/us_smid_universe/clean/membership.parquet")
    for i, x in enumerate(LABELS):
        parts = [["OLD" + x, "2016-01-01", "2019-01-01"], [x, "2019-01-01", ""]] if x == "X01" else [[x, "2016-01-01", "2018-07-01" if i % 7 == 6 else ""]]
        (root / f"ext/alpaca_minutes/state/{x}.json").write_text(json.dumps({"parts": parts, "group": "smid", "months": {}}))


def start(store, scenario, env_key=True):
    env = {k: v for k, v in os.environ.items() if not k.startswith("ALPACA")}
    if env_key:
        env |= {"ALPACA_API_KEY": KEY, "ALPACA_SECRET_KEY": SECRET}
    r = subprocess.run([sys.executable, str(HERE / "auctions_test.py"), "--child", str(store), scenario], env=env, capture_output=True,
                       text=True, cwd=tempfile.gettempdir(), stdin=subprocess.DEVNULL, timeout=300)
    text = r.stdout + r.stderr
    for secret in (KEY, SECRET):
        assert secret not in text, f"{scenario}: key in the output"
        for f in store.rglob("*"):
            if f.is_file():
                raw = f.read_bytes()
                if f.suffix == ".parquet":
                    raw += pd.read_parquet(f).to_csv().encode()
                assert secret.encode() not in raw, f"{scenario}: key in {f.name}"
    assert "Traceback" not in text, f"{scenario}: {text[-2000:]}"
    return r.returncode, text.replace("\r", "\n").strip().splitlines()[-1].strip(), text


def rows(store):
    f = sorted((store / "ext/alpaca_auctions/raw").glob("*.parquet"))
    if not f:
        return pd.DataFrame(columns=["label", "symbol", "date", "side", "x", "c"])
    return pd.concat([pd.read_parquet(x) for x in f], ignore_index=True)


def main():
    tmp = Path(tempfile.mkdtemp(prefix="auctions_test_"))
    base = tmp / "base"
    make_store(base)

    def fresh(name):
        shutil.copytree(base, tmp / name)
        return tmp / name

    try:
        s = fresh("ok")
        code, last, text = start(s, "ok")
        assert code == 0 and last.startswith("Fertig:"), text[-2000:]
        full = rows(s)
        key = ["label", "symbol", "date", "side", "x", "c"]
        assert len(full) and not full.duplicated(key).any() and full.date.max() <= "2021-12-31" and full.date.min() >= "2017-01-01"
        assert set(full.side) == {"o", "c"} and set(full.x) == {"Q", "P"} and full.extra.str.contains('"z"').any()
        assert "OLDX01" in set(full.symbol) and "X07" not in set(full.symbol) and len(set(full.label)) == len(LABELS) - 1
        out = s / "ext/alpaca_auctions"
        for name in ("plan.json", "sample.json", "estimate.json", "manifest.csv", "provenance.jsonl"):
            assert (out / name).exists(), name
        assert sum(json.loads(x)["rows"] for x in (out / "provenance.jsonl").read_text().splitlines()) == len(full)
        assert not list(out.rglob("*.tmp"))
        print("normal run, paging, refused symbol, renamed name:", last)
        n = len((s / "requests.log").read_text().splitlines())
        code, last, _ = start(s, "ok")
        assert code == 0 and len((s / "requests.log").read_text().splitlines()) == n and len(rows(s)) == len(full)
        print("second start asks nothing:", last)

        for sc, want in (("401", "HTTP 401"), ("403", "HTTP 403"), ("429forever", "HTTP 429"), ("full", "GB frei"), ("little", "GB frei"),
                         ("big", "Grenze"), ("boom", "RuntimeError"), ("empty", "keine einzige"), ("args", "ohne Angaben"),
                         ("row2022", "außerhalb"), ("time2022", "außerhalb")):
            s = fresh(sc)
            code, last, text = start(s, sc)
            assert code != 0 and last.startswith("Abgebrochen, weil") and want in text, f"{sc}: {text[-1500:]}"
            got = rows(s)
            assert not len(got) or (got.date.max() <= "2021-12-31"), sc
            if sc in ("401", "403"):
                assert len((s / "requests.log").read_text().splitlines()) == 1, "a refused key is not tried again"
            if sc == "little":
                assert not list((s / "ext/alpaca_auctions/raw").glob("*.parquet"))
            print(f"{sc}: {last}")

        s = fresh("429")
        code, last, text = start(s, "429")
        assert code == 0 and len(rows(s)) == len(full)
        print("429 three times, then on:", last)

        for sc in ("drop", "ctrlc", "fills"):
            s = fresh(sc)
            code, last, _ = start(s, sc)
            part = len(rows(s))
            assert code != 0 and last.startswith("Abgebrochen") and part < len(full), (sc, last, part)
            code, again, text = start(s, "ok")
            r = rows(s)
            assert code == 0 and len(r) == len(full) and not r.duplicated(key).any(), (sc, len(r), len(full))
            pd.testing.assert_frame_equal(r.sort_values(key).reset_index(drop=True)[key], full.sort_values(key).reset_index(drop=True)[key])
            print(f"{sc}: {last} -> restart: {part} then {len(r)} rows, none twice")

        s = fresh("typed")
        code, last, _ = start(s, "typed", env_key=False)
        assert code == 0 and len(rows(s)) == len(full)
        print("key typed with getpass:", last)
        for sc, want in (("typedbad", "kein gültiger"), ("notty", "Terminal")):
            s = fresh(sc)
            code, last, _ = start(s, sc, env_key=False)
            assert code != 0 and want in last and not (s / "ext/alpaca_auctions").exists(), last
            print(f"{sc}: {last}")

        # the unchanged command line, without a key and without a terminal: stops before anything is written
        r = subprocess.run([sys.executable, str(HERE / "auctions_pull.py")], capture_output=True, text=True, cwd=tempfile.gettempdir(),
                           stdin=subprocess.DEVNULL, env={k: v for k, v in os.environ.items() if not k.startswith("ALPACA")})
        assert r.returncode == 1 and "Terminal" in r.stdout and "Traceback" not in r.stderr, r.stdout + r.stderr
        print("real command line without key:", r.stdout.strip())

        check_test(fresh("check"))
    finally:
        shutil.rmtree(tmp)
    print("ALL TESTS PASSED")


def check_test(s):
    """auctions_check.py against made-up crosses: exchange Q, condition O must come out as the official opening print."""
    days = pd.bdate_range("2019-01-02", periods=5)
    (s / "ext/databento").mkdir(parents=True)
    cx = pd.DataFrame({"date": days, "ticker": "AAPL", "open_cross": 10.0, "open_size": 500.0, "close_cross": 10.5, "close_size": 900.0,
                       "official": True, "split_factor": 1.0, "segment": 0})
    cx.to_parquet(s / "ext/databento/crosses.parquet")
    (s / "ext/alpaca_auctions/raw").mkdir(parents=True)
    pr = []
    for d in days.strftime("%Y-%m-%d"):
        for lab in ("AAPL", "IBM"):
            pr += [(lab, d, "o", "Q", 10.0, 500.0, "O"), (lab, d, "o", "P", 10.03, 7.0, "Q"), (lab, d, "c", "Q", 10.5, 900.0, "6")]
    pd.DataFrame(pr, columns=["label", "date", "side", "x", "p", "s", "c"]).to_parquet(s / "ext/alpaca_auctions/raw/a.parquet")
    (s / "nl_results/center/ef_r01").mkdir(parents=True)
    pd.DataFrame({"date": days, "label": "IBM", "big_vwap": 10.03}).to_parquet(s / "nl_results/center/ef_r01/day.parquet")
    pd.Series({"IBM": "NYSE", "AAPL": "NASDAQ"}).to_csv(s / "nl_results/center/ef_r01/exchange.csv")
    r = subprocess.run([sys.executable, str(HERE / "auctions_check.py")], capture_output=True, text=True, env={**os.environ, "QUANTDESK_STORE": str(s)})
    assert r.returncode == 0 and "Fertig" in r.stdout, r.stdout + r.stderr
    t = pd.read_csv(s / "ext/alpaca_auctions/check.csv")
    nd = t[t.reference == "Nasdaq-100 opening cross"].iloc[0]
    ny = t[t.reference == "NYSE, largest minute 9:30-9:44"].iloc[0]
    assert (nd.x, nd.c, nd["equal %"]) == ("Q", "O", 100.0) and (ny.x, ny.c) == ("P", "Q")
    print("auctions_check.py on made-up data: right print found")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--child"]:
        child(sys.argv[2], sys.argv[3])
    else:
        main()
