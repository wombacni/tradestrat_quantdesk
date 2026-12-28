# ruff: noqa  (one-off loader of the research center; request data_requests/ef_open_auctions.yaml)
"""Opening and closing auction prints of US stocks, 2017 to 2021, from Alpaca's market-data host. Started by the owner, once, without
arguments, in his own terminal. The key is taken from ALPACA_API_KEY / ALPACA_SECRET_KEY or asked for without echo; it stays in this
process and is written nowhere. Output: $STORE/ext/alpaca_auctions/ (raw/, state/, plan.json, sample.json, manifest.csv,
provenance.jsonl). A second start goes on where the first stopped. Tests: auctions_test.py. Which print is official: auctions_check.py."""
import datetime as dt
import fcntl
import getpass
import hashlib
import json
import logging
import os
import re
import shutil
import sys
import time
import warnings
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
STORE = Path("/Users/wombacni/Documents/tradestrat_quantdesk/data/store")
sys.path[:0] = [str(REPO), str(REPO / "scripts")]

HOST = "https://data.alpaca.markets"
PATH = "/stocks/auctions"                      # API version v2
START, END = dt.date(2017, 1, 1), dt.date(2021, 12, 31)   # nothing of 2022 on can be asked for
FEED = "sip"
RATE_PER_MINUTE = 150                          # free plan: 200; the desk's other jobs share the account
PAGE = 10_000
UNIT_SYMBOLS = 25
TIMEOUT = 60
MAX_TOTAL_GB = 5.0                             # raw and clean together
MIN_FREE_GB = 30                               # stays free on the laptop
SLEEP, CLOCK = time.sleep, time.monotonic      # replaced by the tests
SAMPLE_MONTH = (dt.date(2018, 3, 1), dt.date(2018, 3, 31))
# Nasdaq: AAPL, CELG, ESRX, CA; NYSE: IBM, TWX, MON, KBR, TRN, GME. CELG, ESRX, CA, TWX and MON are gone today.
SAMPLE = ["AAPL", "CELG", "ESRX", "CA", "IBM", "TWX", "MON", "KBR", "TRN", "GME"]
RESTART = " Einfach noch einmal starten, es geht dort weiter."


class Abort(Exception):
    """A reason to stop, in plain German, free of anything secret."""


# ------------------------------------------------------------------------------- key and client
def read_key():
    key, secret = os.environ.get("ALPACA_API_KEY"), os.environ.get("ALPACA_SECRET_KEY")
    if not (key and secret):
        if not sys.stdin.isatty():
            raise Abort("kein Schlüssel gesetzt ist und hier keiner eingegeben werden kann. Bitte im Terminal starten.")
        key = getpass.getpass("Alpaca API Key ID (Eingabe bleibt unsichtbar): ")
        secret = getpass.getpass("Alpaca Secret Key (Eingabe bleibt unsichtbar): ")
    key, secret = (key or "").strip(), (secret or "").strip()
    # anything else could end up inside an error message about a bad header
    if not (re.fullmatch(r"[A-Za-z0-9/+=_-]+", key) and re.fullmatch(r"[A-Za-z0-9/+=_-]+", secret)):
        raise Abort("die Eingabe kein gültiger Schlüssel ist (leer oder mit unerlaubten Zeichen).")
    return key, secret


def make_provider(key, secret):
    from quantdesk.providers.alpaca import AlpacaProvider, RateLimiter

    class Guarded(AlpacaProvider):
        def _raw_client(self):
            fresh = getattr(self._local, "client", None) is None
            c = super()._raw_client()
            base = getattr(c._base_url, "value", c._base_url)
            if str(base).rstrip("/") != HOST:
                raise Abort("der Rechner nicht der Marktdaten-Rechner von Alpaca wäre.")
            if fresh:
                send = c._session.request
                c._session.request = lambda *a, **k: send(*a, **{"timeout": TIMEOUT, **k})
                c._session.trust_env = False   # no netrc, no proxy from the environment
            return c

    return Guarded(api_key=key, secret_key=secret, feed=FEED, max_retries=5, sleep=SLEEP,
                   limiter=RateLimiter(RATE_PER_MINUTE, burst=2, clock=CLOCK, sleep=SLEEP))


# ------------------------------------------------------------------------------- names (no price)
def member_windows():
    """label -> (first, last) day as a member of the S&P 500, 400, 600 or Nasdaq-100 within 2017 to 2021."""
    import pandas as pd

    from quantdesk import universes, us_panel

    cal = pd.read_parquet(STORE / "ext/alpaca_minutes/sessions.parquet", columns=["date"])
    days = pd.DatetimeIndex(pd.to_datetime(cal.date)).sort_values()
    days = days[days <= pd.Timestamp(END)]
    ivs = pd.concat([universes.intervals("sp500"), universes.intervals("ndx100")])
    frames = [ivs.rename(columns={"ticker": "label"})[["label", "start", "end"]]]
    m = pd.read_parquet(STORE / "ext/us_smid_universe/clean/membership.parquet", columns=["index", "date", "label", "known_from"])
    names = us_panel.load_config()["indexes"]
    m = m[m["index"].isin([names["sp400"], names["sp600"]])]
    for sp in us_panel.member_days(m, days).values():
        frames.append(pd.DataFrame({"label": sp.label, "start": [days[a] for a in sp.start],
                                    "end": [days[b] if b < len(days) else pd.NaT for b in sp.stop]}))
    out = {}
    for label, a, b in pd.concat(frames, ignore_index=True).itertuples(index=False):
        a = max(pd.Timestamp(a).date(), START)
        b = END if pd.isna(b) else min(pd.Timestamp(b).date() - dt.timedelta(days=1), END)
        if a <= b:
            x = out.get(label)
            out[label] = (a, b) if x is None else (min(x[0], a), max(x[1], b))
    return out


def name_parts(label, today):
    """[(symbol, first, stop, asof)] as the desk's minute and daily loaders asked for this label."""
    from quantdesk.store import ticker_to_file

    f = ticker_to_file(label)
    daily = STORE / "ext/alpaca_daily/state" / f"{f}.json"
    d = json.loads(daily.read_text()) if daily.exists() else {}
    minute = STORE / "ext/alpaca_minutes/state" / f"{f}.json"
    m = json.loads(minute.read_text()) if minute.exists() else {}
    parts = m.get("parts") or [[d.get("symbol") or label.split("@")[0], "2016-01-01", ""]]
    out = []
    for symbol, a, b in parts:
        a, b = dt.date.fromisoformat(a), dt.date.fromisoformat(b) if b else dt.date.max
        fixed = d.get("asof") if m.get("group") in (None, "smid") else None
        asof = fixed or (min(b, today) - dt.timedelta(days=1)).isoformat()
        out.append((symbol, a, b, asof))
    return out


def other_spans(label, lo, hi, spans):
    """Stretches of [lo, hi] longer than a week without a part: asked for under the daily loader's symbol and asof."""
    from quantdesk.store import ticker_to_file

    daily = STORE / "ext/alpaca_daily/state" / f"{ticker_to_file(label)}.json"
    d = json.loads(daily.read_text()) if daily.exists() else {}
    gaps, at = [], lo
    for s, e, *_ in sorted(spans):
        if (s - at).days > 7:
            gaps.append((at, s - dt.timedelta(days=1)))
        at = max(at, e + dt.timedelta(days=1))
    if (hi - at).days > 7:
        gaps.append((at, hi))
    symbol = d.get("symbol") or label.split("@")[0]
    return [(a, b, symbol, d.get("asof") or b.isoformat()) for a, b in gaps]


def quarter_bounds(a, b):
    first = dt.date(a.year, 3 * ((a.month - 1) // 3) + 1, 1)
    nxt = dt.date(b.year + (b.month > 9), (3 * ((b.month - 1) // 3) + 3) % 12 + 1, 1)
    return first, nxt - dt.timedelta(days=1)


def build_plan(windows, today):
    """Units of at most ``UNIT_SYMBOLS`` symbols with one start, end and asof. Fixed at the first start."""
    groups = {}
    for label in sorted(windows):
        lo, hi = windows[label]
        lo, hi = quarter_bounds(lo, hi)
        lo, hi = max(lo, START), min(hi, END)
        spans = []
        for symbol, a, b, asof in name_parts(label, today):
            s, e = max(lo, a, START), min(hi, b - dt.timedelta(days=1) if b < dt.date.max else b, END)
            if s <= e:
                spans.append((s, e, symbol, asof))
        # member time that the minute archive's parts leave out (it stops some names when they leave the S&P 500)
        spans += other_spans(label, lo, hi, spans)
        for s, e, symbol, asof in spans:
            groups.setdefault((s.isoformat(), e.isoformat(), asof), []).append((symbol.replace("-", "."), label))
    units = []
    for (s, e, asof), names in sorted(groups.items()):
        chunk = {}
        for symbol, label in names:
            if symbol in chunk or len(chunk) >= UNIT_SYMBOLS:
                units.append({"start": s, "end": e, "asof": asof, "names": chunk})
                chunk = {}
            chunk[symbol] = label
        units.append({"start": s, "end": e, "asof": asof, "names": chunk})
    for u in units:
        u["id"] = hashlib.sha256(json.dumps([u["start"], u["end"], u["asof"], u["names"]], sort_keys=True).encode()).hexdigest()[:16]
    return units


def sessions_in(a, b):
    return max(1, round(((dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days + 1) * 252 / 365.25))


# ------------------------------------------------------------------------------- requests
COLUMNS = ["label", "symbol", "date", "side", "t", "x", "p", "s", "c", "extra"]


def check_dates(start, end):
    a, b = dt.date.fromisoformat(start), dt.date.fromisoformat(end)
    assert START <= a <= b <= END, "request outside 2017 to 2021"


def rows_of(answer, names, start, end):
    """One row per print. A row dated outside the request refuses the whole answer."""
    import pandas as pd

    rows = []
    for symbol, days in (answer.get("auctions") or {}).items():
        if symbol not in names:
            raise Abort("die Antwort einen Namen enthält, nach dem nicht gefragt war.")
        for day in days:
            d = str(day.get("d"))
            if not (start <= d <= end and START.isoformat() <= d <= END.isoformat()):
                raise Abort("die Antwort eine Zeile außerhalb des erlaubten Zeitraums 2017 bis 2021 enthält. Nichts davon wurde gespeichert.")
            rest = {k: v for k, v in day.items() if k not in ("d", "o", "c")}
            for side in ("o", "c"):
                for p in day.get(side) or []:
                    stamp = pd.Timestamp(p["t"]).tz_convert("America/New_York").date().isoformat() if p.get("t") else d
                    if not START.isoformat() <= stamp <= END.isoformat():
                        raise Abort("die Antwort eine Zeit außerhalb von 2017 bis 2021 enthält. Nichts davon wurde gespeichert.")
                    more = {**rest, **{k: v for k, v in p.items() if k not in ("t", "x", "p", "s", "c")}}
                    rows.append((names[symbol], symbol, d, side, p.get("t"), p.get("x"), p.get("p"), p.get("s"), p.get("c"),
                                 json.dumps(more, sort_keys=True) if more else ""))
    return rows


def fetch(prov, names, start, end, asof):
    """All pages of one request: (rows, pages, refused symbols). An unknown symbol makes Alpaca refuse the whole request: halve."""
    check_dates(start, end)
    params = {"symbols": ",".join(names), "start": start, "end": end, "asof": asof, "feed": FEED, "limit": PAGE, "sort": "asc"}
    rows, pages = [], 0
    try:
        while True:
            answer = prov.get_page(PATH, params)
            pages += 1
            rows += rows_of(answer, names, start, end)
            token = answer.get("next_page_token")
            if not token:
                return rows, pages, []
            params = {**params, "page_token": token}
    except Abort:
        raise
    except Exception as exc:
        if status_of(exc) not in (400, 404, 422):
            raise
    keys = list(names)
    if len(keys) == 1:
        return [], pages + 1, keys
    out, bad = [], []
    for half in (keys[: len(keys) // 2], keys[len(keys) // 2:]):
        r, n, b = fetch(prov, {k: names[k] for k in half}, start, end, asof)
        out, pages, bad = out + r, pages + n, bad + b
    return out, pages, bad


def status_of(exc):
    try:
        return int(exc.status_code)
    except Exception:
        return None


# ------------------------------------------------------------------------------- files
def write_text(path, text):
    tmp = path.with_name(f".{path.name}.tmp")
    tmp.write_text(text)
    tmp.replace(path)


def write_rows(path, rows):
    import pandas as pd

    df = pd.DataFrame(rows, columns=COLUMNS)
    df["p"] = df.p.astype("float64")
    df["s"] = df.s.astype("float64")
    for c in ("label", "symbol", "date", "side", "t", "x", "c", "extra"):
        df[c] = df[c].astype("string")
    tmp = path.with_name(f".{path.name}.tmp")
    df.to_parquet(tmp, index=False, compression="zstd")
    tmp.replace(path)


def disk(size_gb):
    import research_center

    return research_center.disk(size_gb, STORE)


def check_room():
    free = disk(0)["free"]
    if free < MIN_FREE_GB:
        raise Abort(f"nur noch {free:.0f} GB frei sind (mindestens {MIN_FREE_GB} GB sollen frei bleiben). Bitte Platz schaffen und noch einmal starten.")


def index_files(out, plan):
    """manifest.csv and provenance.jsonl, rebuilt whole from the state files."""
    lines, man = [], ["unit,start,end,asof,symbols,rows,bytes,pages,refused,sha256"]
    for u in plan:
        f = out / "state" / f"{u['id']}.json"
        if not f.exists():
            continue
        s = json.loads(f.read_text())
        man.append(f"{u['id']},{u['start']},{u['end']},{u['asof']},{len(u['names'])},{s['rows']},{s['bytes']},{s['pages']},{len(s['refused'])},{s['sha256']}")
        lines.append(json.dumps({"file": f"raw/{u['id']}.parquet", "host": HOST, "path": "/v2" + PATH, "feed": FEED, "start": u["start"],
                                 "end": u["end"], "asof": u["asof"], "symbols": sorted(u["names"]), **s}))
    write_text(out / "manifest.csv", "\n".join(man) + "\n")
    write_text(out / "provenance.jsonl", "".join(x + "\n" for x in lines))


def show(line, last=False):
    sys.stdout.write("\r" + line[:110].ljust(110) + ("\n" if last else ""))
    sys.stdout.flush()


# ------------------------------------------------------------------------------- steps
def sample_step(prov, plan, out):
    """Ten names, one month: rows and bytes a print, measured."""
    import pandas as pd

    path = out / "sample.json"
    if path.exists():
        return json.loads(path.read_text())
    lo, hi = (d.isoformat() for d in SAMPLE_MONTH)
    by_asof = {}
    for u in plan:
        for symbol, label in u["names"].items():
            if label in SAMPLE and u["start"] <= lo and u["end"] >= hi:
                by_asof.setdefault(u["asof"], {})[symbol] = label
    rows, pages, bad = [], 0, []
    for asof, names in sorted(by_asof.items()):
        show(f"Stichprobe: {len(rows)} Zeilen ...")
        r, n, b = fetch(prov, names, lo, hi, asof)
        rows, pages, bad = rows + r, pages + n, bad + b
    if not rows:
        raise Abort("die Stichprobe keine einzige Zeile geliefert hat. Bitte nicht wiederholen, sondern dem Assistenten melden.")
    write_rows(out / "sample.parquet", rows)
    asked = sorted({lab for n in by_asof.values() for lab in n.values()})
    got = sorted({r[0] for r in rows})
    s = {"month": [lo, hi], "asked": asked, "with_rows": got, "refused": bad, "rows": len(rows), "pages": pages,
         "bytes": (out / "sample.parquet").stat().st_size, "symbol_days": len({(r[0], r[2]) for r in rows})}
    write_text(path, json.dumps(s, indent=1))
    return s


def estimate(sample, plan):
    symbol_days = sum(len(u["names"]) * sessions_in(u["start"], u["end"]) for u in plan)
    per_day = sample["rows"] / max(sample["symbol_days"], 1)
    per_row = sample["bytes"] / sample["rows"]
    rows = symbol_days * per_day
    raw_gb = rows * per_row / 1e9
    # a page is assumed to hold PAGE prints, the pessimistic reading of the limit
    requests = sum(max(1, -(-int(len(u["names"]) * sessions_in(u["start"], u["end"]) * per_day) // PAGE)) for u in plan)
    minutes = requests * max(60 / RATE_PER_MINUTE, 1.5) / 60
    return {"symbol_days": symbol_days, "prints_per_symbol_day": round(per_day, 2), "bytes_per_row": round(per_row, 1),
            "rows": int(rows), "raw_gb": round(raw_gb, 3), "raw_and_clean_gb": round(2 * raw_gb, 3), "requests": requests,
            "minutes": round(minutes)}


def pull_step(prov, plan, out):
    todo = [u for u in plan if not ((out / "state" / f"{u['id']}.json").exists() and (out / "raw" / f"{u['id']}.parquet").exists())]
    done, t0, asked, refused = len(plan) - len(todo), CLOCK(), 0, 0
    for i, u in enumerate(todo):
        check_room()
        total = sum(f.stat().st_size for f in (out / "raw").glob("*.parquet"))
        if 2 * total / 1e9 > MAX_TOTAL_GB:
            raise Abort(f"die geladenen Daten die Grenze von {MAX_TOTAL_GB:.0f} GB (roh und bereinigt) erreichen. Bitte dem Assistenten melden.")
        left = (CLOCK() - t0) / i * (len(todo) - i) / 60 if i else 0
        show(f"Laden: {done + i}/{len(plan)} Pakete, {total / 1e6:.0f} MB" + (f", noch etwa {left:.0f} Minuten" if i else ""))
        rows, pages, bad = fetch(prov, u["names"], u["start"], u["end"], u["asof"])
        asked, refused = asked + len(u["names"]), refused + len(bad)
        if refused > 30 and refused > .2 * asked:
            raise Abort("Alpaca auffällig viele Namen ablehnt; das sieht nach einem Fehler im Aufruf aus. Bitte dem Assistenten melden.")
        path = out / "raw" / f"{u['id']}.parquet"
        write_rows(path, rows)
        state = {"rows": len(rows), "bytes": path.stat().st_size, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "pages": pages,
                 "refused": bad, "without_rows": sorted(set(u["names"]) - {r[1] for r in rows} - set(bad)),
                 "pulled": dt.date.today().isoformat()}
        write_text(out / "state" / f"{u['id']}.json", json.dumps(state))
        if i % 20 == 19:
            index_files(out, plan)
    index_files(out, plan)


def run():
    os.environ["QUANTDESK_STORE"] = str(STORE)
    if not (STORE / "ext/alpaca_minutes/sessions.parquet").exists():
        raise Abort("der Datenspeicher nicht gefunden wurde.")
    prov = make_provider(*read_key())          # asked for first; nothing is written before there is a key
    out = STORE / "ext/alpaca_auctions"
    for d in (out, out / "raw", out / "state"):
        d.mkdir(parents=True, exist_ok=True)
    lock = open(out / ".lock", "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        raise Abort("der Ladevorgang schon in einem anderen Fenster läuft.")
    check_room()
    plan_file = out / "plan.json"
    if plan_file.exists():
        plan = json.loads(plan_file.read_text())
    else:
        show("Namensliste wird zusammengestellt ...")
        plan = build_plan(member_windows(), dt.date.today())
        write_text(plan_file, json.dumps(plan))
    for u in plan:
        check_dates(u["start"], u["end"])
    sample = sample_step(prov, plan, out)
    if len(sample["with_rows"]) < len(sample["asked"]) - 2:
        raise Abort(f"in der Stichprobe nur {len(sample['with_rows'])} von {len(sample['asked'])} Namen Daten haben. Bitte dem Assistenten melden.")
    est = estimate(sample, plan)
    write_text(out / "estimate.json", json.dumps(est, indent=1))
    show(f"Stichprobe: {len(sample['with_rows'])} von {len(sample['asked'])} Namen mit Daten. Schätzung: {est['raw_and_clean_gb']} GB, "
         f"{est['requests']} Anfragen, {est['minutes']} Minuten.", last=True)
    if est["raw_and_clean_gb"] > MAX_TOTAL_GB:
        raise Abort(f"die Schätzung {est['raw_and_clean_gb']} GB über der Grenze von {MAX_TOTAL_GB:.0f} GB liegt. Bitte dem Assistenten melden.")
    room = disk(est["raw_gb"])
    if not room["ok"]:
        raise Abort(f"danach weniger als {MIN_FREE_GB} GB frei wären ({room['left']:.0f} GB). Bitte Platz schaffen und noch einmal starten.")
    pull_step(prov, plan, out)
    states = [json.loads(f.read_text()) for f in (out / "state").glob("*.json")]
    n = f"{sum(s['rows'] for s in states):,}".replace(",", ".")
    show(f"Fertig: {n} Auktionszeilen in {len(plan)} Paketen, {sum(s['bytes'] for s in states) / 1e6:.0f} MB; "
         f"abgelehnte Namen: {sum(len(s['refused']) for s in states)}.", last=True)


def reason(exc):
    """The German last line. Nothing of the exception but its kind and the HTTP status is used."""
    status = status_of(exc)
    if status in (401, 403):
        return f"Alpaca den Schlüssel oder den Zugriff abgelehnt hat (HTTP {status}). Bitte Schlüssel prüfen und noch einmal starten."
    if status == 429:
        return "Alpaca zu viele Anfragen meldet (HTTP 429). Etwas warten." + RESTART
    kind = type(exc).__name__
    if "Connection" in kind or "Timeout" in kind or "ChunkedEncoding" in kind:
        return f"die Verbindung abgebrochen ist ({kind})." + RESTART
    return f"ein Fehler auftrat ({kind}" + (f", HTTP {status}" if status else "") + ")." + RESTART


def main():
    logging.disable(logging.CRITICAL)          # no library may write a request into a log
    warnings.filterwarnings("ignore")
    sys.excepthook = lambda kind, *_: print(f"Abgebrochen, weil ein Fehler auftrat ({kind.__name__}).")
    if len(sys.argv) > 1:
        print("Abgebrochen, weil das Programm ohne Angaben gestartet wird (niemals einen Schlüssel dahinter schreiben).")
        return 2
    message = None
    try:
        run()
    except Abort as exc:
        message = str(exc)
    except KeyboardInterrupt:
        message = "es von Hand angehalten wurde." + RESTART
    except BaseException as exc:
        message = reason(exc)
    if message:
        print("\nAbgebrochen, weil " + message)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
