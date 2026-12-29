"""The raw files of a day, from Binance's public archive, and which contracts are looked at.

One day needs, for every coin, the hourly and 5-minute bars of spot and perpetual, and for the
perpetual the positioning and the premium index (for the funding of the running month). No key.
Binance's live interface refuses GitHub's servers and is not used. The log names counts only.
"""

from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote as q

import numpy as np
import pandas as pd
import requests
import yaml

from ..coin_demand import fetch as cd
from . import day as dy
from . import months
from .frozen import ROOT, ca, tables

log = logging.getLogger(__name__)
CFG = yaml.safe_load((ROOT / "config" / "coin_rank.yaml").read_text(encoding="utf-8"))
U = dy.ARCHIVE["universe"]
NEW = months.Terms(CFG["tables"]["new_every_hours"])   # until its first monthly file is there
PLACES = {"spot": "data/spot/daily/klines/", "um": "data/futures/um/daily/klines/"}


# ------------------------------------------------------------------------------ which contracts
def base_of(symbol: str) -> str | None:
    p = ca.split_symbol(symbol, U["quote"])
    return ca.base_and_multiplier(p[0], U)[0] if p else None


def judge(symbol: str, market: str, bases: set, now: pd.Timestamp) -> str | None:
    """Why a symbol seen for the first time ``now`` is left out for good, or None. The rules of
    ``config/crypto_archive.yaml`` and ``crypto_base.yaml``. A perpetual without a spot pair is not
    left out here: it is kept in the tables and counts from the day it has one (``window.py``)."""
    base = base_of(symbol)
    if symbol.endswith("SETTLED"):
        return "copy of an ended contract"
    why = ca.excluded(base, market, U, bases)
    if why is None and base in tables.NOT_COINS:
        why = "not a coin"
    token = U["share_tokens_spot"]
    if why is None and market == "spot" and base.endswith(token["ending"]) and (
            f"{now:%Y-%m}" >= token["listed_from"]):
        why = "tokenised_share"
    return why


def new_symbols(archive: cd.Archive, known: dict, now: pd.Timestamp) -> int:
    seen = {m: [s for s in archive.folders(p) if base_of(s)] for m, p in PLACES.items()}
    bases, n = {ca.split_symbol(s, U["quote"])[0] for v in seen.values() for s in v}, 0
    for m, names in seen.items():
        for s in names:
            if s not in known[m]:
                why = judge(s, m, bases, now)
                known[m][s] = {"left_out": why} if why else {}
                n += why is None
    return n


# --------------------------------------------------------------------------------------- a day
def key(market: str, kind: str, symbol: str, every: str, day: pd.Timestamp) -> str:
    s, folder = q(symbol), "spot" if market == "spot" else "futures/um"
    if kind == "metrics":
        return f"{folder}/daily/metrics/{s}/{s}-metrics-{day:%Y-%m-%d}.zip"
    return f"{folder}/daily/{kind}/{s}/{every}/{s}-{every}-{day:%Y-%m-%d}.zip"


def make(day: pd.Timestamp, before: dy.Day, past: dict, archive: cd.Archive, now: pd.Timestamp,
         terms: dict) -> dy.Day:
    """The tables of ``day``. Raises NotYet while a file that must come is missing: hourly bars of
    a coin that traded to the end of the day before, the other files of a coin that has hourly bars
    (positioning and premium index only if it had them the day before)."""
    known = before.known
    late = now >= day + dy.DAY + pd.Timedelta(hours=CFG["fetch"]["wait_hours"])
    base, web = CFG["fetch"]["archive"], archive.web
    look = [(m, s) for m in PLACES for s, k in known[m].items() if "left_out" not in k]

    def ask(jobs):
        return dict(zip(jobs, pool.map(lambda j: web.get(f"{base}/{key(*j, day)}"), jobs),
                        strict=True))
    with ThreadPoolExecutor(CFG["fetch"]["workers"]) as pool:
        if web.get(f"{base}/{key('um', 'klines', 'BTCUSDT', '1h', day)}") is None:
            raise cd.NotYet(f"{day:%Y-%m-%d} is not in the archive yet")
        hour = ask([(m, "klines", s, "1h") for m, s in look])
        due = [s for (m, _, s, _), b in hour.items() if b is None
               and known[m][s].get("last") == str(day)]
        if due and not late:
            raise cd.NotYet(f"{day:%Y-%m-%d}: {len(due)} coins are still missing")
        live = [(m, s) for (m, _, s, _), b in hour.items() if b]
        um = [s for m, s in live if m == "um"]
        more = ask([(m, "klines", s, "5m") for m, s in live]
                   + [("um", "metrics", s, "") for s in um]
                   + [("um", "premiumIndexKlines", s, "1m") for s in um])
    gone = [j for j, b in more.items() if b is None and (
        j[1] == "klines" or known[j[0]][j[2]].get(j[1]))]
    if gone and not late:
        raise cd.NotYet(f"{day:%Y-%m-%d}: {len(gone)} further files are still missing")
    sizes = [len(b) for d in (hour, more) for b in d.values() if b]
    log.info("%s: %d files, %.1f MB; missing for good: %d coins, %d further files",
             f"{day:%Y-%m-%d}", len(sizes), sum(sizes) / 1e6, len(due), len(gone))
    return cut(day, before, past, look, hour, more, terms)


def estimated(premium: pd.DataFrame, day: pd.Timestamp, how: months.Terms) -> dict[int, float]:
    """Funding of a day by the exchange's formula from the premium index in bars of a minute, with
    the exchange's eight decimals: most contracts pay exactly the base rate, and the ranks must see
    them as equal. On 1,878 payments of November 2026 the mean error was 0.04 bp; with bars of five
    minutes, as the depot America has them, 0.12."""
    grid = pd.date_range(day + pd.Timedelta(minutes=1), day + dy.DAY, freq="min")
    p = ((premium["open"] + premium["close"]) / 2).reindex(grid).to_numpy(float)
    every, out, n = how.every, {}, how.every * 60
    later = np.arange(1, n + 1) if every > 1 else np.ones(n)       # later minutes count more
    for h in range(every, 25, every):
        x = p[h * 60 - n:h * 60]
        ok = np.isfinite(x)
        if ok.sum() >= n / 2:
            m = float(np.average(x[ok], weights=later[ok]))
            out[h] = round((m + min(max(how.interest - m, -5e-4), 5e-4)) * every / 8, 8)
    return out


def cut(day: pd.Timestamp, before: dy.Day, past: dict, look: list, hour: dict, more: dict,
        terms: dict) -> dy.Day:
    rows, known = {m: [] for m in PLACES}, {m: dict(before.known[m]) for m in PLACES}
    still, on = None, True
    for m, s in look:
        b, k = hour[m, "klines", s, "1h"], known[m][s]
        g = dy.Got()
        if b:
            g.hour = ca.read_klines(b, "1h")
            f = more[m, "klines", s, "5m"]
            g.five = ca.read_klines(f, "5m") if f else None
        if b and m == "um":
            x, p = more["um", "metrics", s, ""], more["um", "premiumIndexKlines", s, "1m"]
            g.metrics = ca.read_zip_csv(x) if x else None
            if p:
                g.rates = estimated(cd.bars(p, 1, traded=False), day, terms.get(s, NEW))
            k = k | {"metrics": g.metrics is not None and len(g.metrics) > 0,
                     "premiumIndexKlines": p is not None}
        got, known[m][s] = dy.one(s, m, day, g, k, past[m], CFG["tables"]["silent_days"])
        rows[m] += got
        if (m, s) == ("spot", "BTCUSDT"):
            still, on = dy.standstill(g.five, day, before.last_on)
    return dy.assemble(day, rows, known, still, on)


def missing_days(folder: Path, archive: cd.Archive, funding: Path, now: pd.Timestamp,
                 after=lambda: None) -> int:
    """The days that are missing, oldest first, each kept as soon as it is there. ``after`` is
    called before the first and after each: it takes the true funding of a month that ended."""
    have, n = dy.days_there(folder), 0
    if not have:
        raise SystemExit("no tables to go on from: the first ones come from the laptop")
    after()
    todo = pd.date_range(have[-1] + dy.DAY, now.normalize() - dy.DAY)
    if not len(todo):
        return 0
    before = dy.read(folder, have[-1])
    try:
        log.info("new symbols on the list: %d", new_symbols(archive, before.known, now))
    except (cd.Stop, RuntimeError) as exc:
        log.warning("::warning::the list of coins could not be read (%s); the known go on", exc)
    for day in todo[:CFG["fetch"]["most_days"]]:
        try:
            before = make(day, before, dy.past_spreads(folder, day), archive, now,
                          months.terms(funding, day))
        except cd.NotYet as exc:
            log.info("%s", exc)
            break
        except (cd.Stop, RuntimeError) as exc:         # what is there is kept; a later run goes on
            log.warning("::warning::%s not taken: %s", f"{day:%Y-%m-%d}", exc)
            break
        dy.write(folder, before)
        log.info("%s: %s", f"{day:%Y-%m-%d}", {m: len(v) for m, v in before.names.items()})
        n += 1
        after()
    return n


def published(archive: cd.Archive, month: str) -> pd.Timestamp:
    """When the archive got the funding of a month (all contracts within some seconds)."""
    url = f"{archive.um}/monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-{month}.zip"
    r = requests.head(url, timeout=40, headers={"User-Agent": "research-script"})
    if r.status_code != 200:
        raise cd.Stop(f"HTTP {r.status_code} for the date of a file")
    return pd.Timestamp(r.headers["Last-Modified"]).tz_convert(None)


def ended_months(folder: Path, first: str, last: pd.Timestamp, known: dict, archive: cd.Archive,
                 now: pd.Timestamp) -> list[str]:
    """True funding of the months from ``first`` on that end with the tables (``last``) or before,
    once the archive has it."""
    got = []
    for m in pd.period_range(first, (last + dy.DAY).to_period("M") - 1, freq="M"):
        if (folder / f"{m}.npz").exists():
            continue
        names = [s for s, k in known["um"].items() if "left_out" not in k and k.get("last")
                 and pd.Timestamp(k["last"]) > m.start_time]
        late = now > m.end_time + pd.Timedelta(days=20)
        true = cd.true_funding(str(m), names, archive, late)
        if true is None:
            log.info("true funding of %s is not out yet", m)
            break
        when = published(archive, str(m))
        months.note(folder, str(m), when)
        months.write(folder, str(m), true)
        log.info("true funding of %s: %d contracts", m, len(true))
        got.append(str(m))
    return got
