"""Checker's own recomputation of the screen ca_club_coins (cross_asset-r02), from the plan alone.

Run `check_club.py matches`, then `check_club.py figures`.
"""

from __future__ import annotations

import datetime as dt
import math
import os
import re
import sys
import tempfile
import zipfile
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

STORE = Path(os.environ["QUANTDESK_STORE"])
RAW = STORE / "ext/ca_football/raw"
SCRATCH = Path(os.environ.get("CHECK_CLUB_OUT", Path(tempfile.gettempdir()) / "check_club"))

CLUBS = {
    "PSG": ("Paris Saint-Germain", "Paris Saint-Germain FC"),
    "BAR": ("FC Barcelona",),
    "JUV": ("Juventus", "Juventus FC"),
    "LAZIO": ("SS Lazio", "Lazio Roma", "Lazio"),
    "PORTO": ("FC Porto",),
    "SANTOS": ("Santos FC", "Santos"),
    "ACM": ("AC Milan",),
    "CITY": ("Manchester City", "Manchester City FC", "Man City"),
    "ATM": ("Club Atlético de Madrid", "Atlético Madrid", "Atlético de Madrid"),
    "ASR": ("AS Roma",),
}
NAME = {n: c for c, names in CLUBS.items() for n in names}

MONTHS = {m: i for i, m in enumerate(
    "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), 1)}
DATE = re.compile(
    r"^\s*(Mon|Tue|Wed|Thu|Fri|Sat|Sun)\s+([A-Z][a-z]{2})[ /](\d{1,2})(?:\s+(\d{4}))?\s*$")
TIME = re.compile(r"^\s*(\d{1,2}):(\d{2})\s+(.*)$")
STATUS = re.compile(r"\[(\w+)\]")
SCORE = r"(?:\d+-\d+\s+pen\.\s+)?\d+-\d+(?:\s+a\.e\.t\.)?(?:\s*\([^)]*\))?"
V_FORM = re.compile(r"^(.*?)\s+v\s+(.*?)(?:\s{2,}" + SCORE + r".*)?$")
S_FORM = re.compile(r"^(.*?)\s{1,}" + SCORE + r"\s+(.*)$")
COUNTRY = re.compile(r"\s*\(([A-Z]{3})\)$")
HOME_COUNTRY = {
    "PSG": "FRA", "BAR": "ESP", "JUV": "ITA", "LAZIO": "ITA", "PORTO": "POR",
    "SANTOS": "BRA", "ACM": "ITA", "CITY": "ENG", "ATM": "ESP", "ASR": "ITA",
}


def files(libertadores: bool = False):
    """(path, time zone, competition) for every file the plan names, seasons 2020-21 on."""
    seasons = ["2020-21", "2021-22", "2022-23", "2023-24", "2024-25"]
    out = []
    for s in seasons:
        for p in sorted((RAW / "champions-league" / s).glob("*.txt")):
            out.append((p, "Europe/Berlin", "europe"))
        for folder, tz, pats in (
            ("england", "Europe/London", ("1-*.txt", "facup.txt", "eflcup.txt")),
            ("espana", "Europe/Madrid", ("1-*.txt", "cup.txt")),
            ("italy", "Europe/Rome", ("1-*.txt", "cup.txt")),
        ):
            for pat in pats:
                for p in sorted((RAW / folder / s).glob(pat)):
                    out.append((p, tz, folder))
        for country, tz, tags in (
            ("france", "Europe/Paris", ("fr1", "frcup")),
            ("portugal", "Europe/Lisbon", ("pt1", "ptcup")),
        ):
            for tag in tags:
                p = RAW / "europe" / country / f"{s}_{tag}.txt"
                if p.exists():
                    out.append((p, tz, country))
    for y in range(2020, 2025):
        for tag in ("br1", "br2"):
            p = RAW / "south-america/brazil" / f"{y}_{tag}.txt"
            if p.exists():
                out.append((p, "America/Sao_Paulo", "brazil"))
        if libertadores:
            for tag in ("copal", "copas"):
                p = RAW / "south-america/copa-libertadores" / f"{y}_{tag}.txt"
                if p.exists():
                    out.append((p, "America/Sao_Paulo", "libertadores"))
    return [f for f in out if "-full" not in f[0].name]


def clean_team(t: str) -> tuple[str, str | None]:
    t = t.strip()
    m = COUNTRY.search(t)
    if m:
        return t[: m.start()].strip(), m.group(1)
    return t, None


def parse(path: Path, tz: str, comp: str, faults: list):
    lines = path.read_text(encoding="utf-8").splitlines()
    start = None
    for ln in lines:
        m = re.match(r"^# Date\s+\w{3} (\w{3}) (\d{1,2})(?: (\d{4}))?", ln)
        if m:
            start = (MONTHS[m.group(1)], int(m.group(3)) if m.group(3) else None)
            break
    first_month = first_year = None
    date = None
    time = None
    for n, ln in enumerate(lines, 1):
        if not ln.strip() or ln.lstrip().startswith(("#", "=", "▪", "»")):
            continue
        d = DATE.match(ln)
        if d:
            wd, mon, day, year = d.groups()
            month = MONTHS[mon]
            if first_month is None:
                first_month = month
                first_year = int(year) if year else (start[1] if start else None)
                if start and start[0] != month:
                    faults.append(f"{path.name}:{n} first date month differs from header")
            y = int(year) if year else first_year + (month < first_month)
            new = dt.date(y, month, int(day))
            if new.strftime("%a") != wd:
                faults.append(f"{path.parent.name}/{path.name}:{n} weekday {wd} does not fit {new}")
            if new != date:
                time = None
            date = new
            continue
        t = TIME.match(ln)
        body = ln.strip()
        if t:
            time = (int(t.group(1)), int(t.group(2)))
            body = t.group(3)
        status = STATUS.findall(body)
        body = STATUS.sub("", body).rstrip()
        if " v " in body:
            m = V_FORM.match(body)
        else:
            m = S_FORM.match(body)
        if not m:
            # a line with no score and no " v " (cancelled tie written "A - B" or bare names)
            if any(k in body for k in NAME):
                faults.append(f"{path.name}:{n} unread line with a club name: {ln.strip()}")
            continue
        (home, hc), (away, ac) = clean_team(m.group(1)), clean_team(m.group(2))
        for team, cc, side, other in ((home, hc, "H", away), (away, ac, "A", home)):
            coin = NAME.get(team)
            if coin is None or (cc is not None and cc != HOME_COUNTRY[coin]):
                continue
            yield {
                "coin": coin, "date": date, "time": time, "tz": tz, "comp": comp,
                "file": str(path.relative_to(RAW)), "line": n, "side": side,
                "opponent": other, "status": ",".join(status),
            }


def match_list(libertadores: bool = False):
    faults: list[str] = []
    rows = [r for f in files(libertadores) for r in parse(*f, faults)]
    for r in rows:
        if r["time"] is None:
            r["ko"] = pd.NaT
        else:
            local = dt.datetime.combine(r["date"], dt.time(*r["time"]), ZoneInfo(r["tz"]))
            r["ko"] = pd.Timestamp(local).tz_convert("UTC")
    m = pd.DataFrame(rows)
    m["ko"] = pd.to_datetime(m["ko"], utc=True)
    return m, faults


def stage_matches():
    m, faults = match_list()
    m.to_csv(SCRATCH / "matches_own.csv", index=False)
    ml, _ = match_list(libertadores=True)
    ml.to_csv(SCRATCH / "matches_own_lib.csv", index=False)
    print("faults", len(faults))
    for f in faults:
        print("  ", f)
    inw = m[(m.ko >= "2021-01-01") & (m.ko < "2025-01-01")]
    print(pd.crosstab(inw.coin, inw.ko.dt.year, margins=True))
    print("no time", len(m[m.ko.isna()]))
    print(m[m.ko.isna()][["coin", "date", "file", "line", "opponent", "status"]].to_string())
    print("status", m[m.status != ""][["coin", "date", "file", "status"]].to_string())
    d = m.dropna(subset=["ko"]).sort_values(["coin", "ko"])
    gap = d.groupby("coin").ko.diff()
    print("closer than 40h")
    print(d[gap < pd.Timedelta("40h")][["coin", "ko", "file", "line", "opponent"]].to_string())


KLINES = STORE / "ext/crypto_archive/raw/data/spot/monthly/klines"
HOUR = 12  # 5-minute bars
DAY = 24 * HOUR
STEP = 300  # seconds


class Coin:
    """5-minute bars 2020-2024 on a full grid. Files of 2025 and 2026 are locked, never opened."""

    def __init__(self, coin: str):
        folder = KLINES / f"{coin}USDT" / "5m"
        parts = []
        for p in sorted(folder.glob("*.zip")):
            year = int(p.stem.split("-")[2])
            if year > 2024:
                continue
            with zipfile.ZipFile(p) as z, z.open(z.namelist()[0]) as f:
                parts.append(pd.read_csv(f, header=None, usecols=[0, 1, 2, 3, 4, 5, 7, 8, 9, 10]))
        d = pd.concat(parts)
        self.copies = int(d.duplicated().sum())  # JUV 2022-03 holds every bar four times
        d = d.drop_duplicates().sort_values(0)
        d.columns = ["t", "o", "h", "l", "c", "v", "q", "n", "bv", "bq"]
        assert d.t.between(1.5e12, 1.8e12).all() and not d.t.duplicated().any()
        assert (d.t % (STEP * 1000) == 0).all()
        self.bars = d.reset_index(drop=True)
        sec = (d.t // 1000).to_numpy()
        self.t0 = int(sec[0])
        self.n = int((sec[-1] - self.t0) // STEP) + 1
        i = (sec - self.t0) // STEP
        v, q, bv, bq = (d[k].to_numpy(float) for k in ("v", "q", "bv", "bq"))
        both = (bv > 1e-9 * v) & (v - bv > 1e-9 * v) & (bq > 0) & (q - bq > 0)
        h = np.zeros(len(d))
        buy = bq[both] / bv[both]
        sell = (q[both] - bq[both]) / (v[both] - bv[both])
        h[both] = (buy - sell) / (buy + sell)

        def cum(x):
            g = np.zeros(self.n)
            g[i] = x
            return np.concatenate([[0.0], np.cumsum(g)])

        self.v, self.q = cum(v), cum(q)
        self.k = cum((v > 0).astype(float))
        self.h, self.hc, self.hn = cum(h), cum(np.maximum(h, 0)), cum(both.astype(float))
        year = pd.to_datetime(sec, unit="s").year.to_numpy()
        self.year_h = {y: max(0.0, h[both & (year == y)].mean()) for y in np.unique(year)}
        self.year_hc = {y: np.maximum(h[both & (year == y)], 0).mean() for y in np.unique(year)}

    def idx(self, sec: int) -> int:
        """First grid bar that opens at or after `sec`, held inside the data."""
        return min(max(-((self.t0 - sec) // STEP), 0), self.n)

    def hour(self, sec: int):
        """(average price, dollars, half-spread, the same floored per bar) of [sec, sec+1h)."""
        a, b = self.idx(sec), self.idx(sec + 3600)
        year = pd.Timestamp(sec, unit="s").year
        dollars = self.q[b] - self.q[a]
        if self.k[b] - self.k[a] < 0.5:
            return math.nan, 0.0, self.year_h.get(year, math.nan), self.year_hc.get(year, math.nan)
        price = dollars / (self.v[b] - self.v[a])
        cnt = self.hn[b] - self.hn[a]
        if cnt < 0.5:
            return price, dollars, self.year_h[year], self.year_hc[year]
        return (price, dollars, max(0.0, (self.h[b] - self.h[a]) / cnt),
                (self.hc[b] - self.hc[a]) / cnt)

    def trip(self, buy_at: int, sell_at: int):
        """Buy in the hour from buy_at; sell from sell_at, or in the next hour that trades."""
        buy = self.hour(buy_at)
        if math.isnan(buy[0]):
            return None
        end = self.t0 + self.n * STEP
        later = 0
        while sell_at + later * 3600 < end:
            sell = self.hour(sell_at + later * 3600)
            if not math.isnan(sell[0]):
                return buy, sell, later
            later += 1
        return None


def net(buy, sell, fee, col=2, additive=False):
    cb, cs = fee + buy[col], fee + sell[col]
    if additive:
        return sell[0] / buy[0] - 1 - cb - cs
    return sell[0] * (1 - cs) / (buy[0] * (1 + cb)) - 1


def cases_of(matches: pd.DataFrame, coins: dict, local_years=False, windows=True):
    out, dropped = [], []
    end2024 = int(pd.Timestamp("2025-01-01", tz="UTC").timestamp())
    kos = {c: np.sort(g.ko.map(lambda x: int(x.timestamp())).to_numpy())
           for c, g in matches.groupby("coin")}
    for r in matches.sort_values(["ko", "coin"]).itertuples():
        year = pd.Timestamp(r.date).year if local_years else r.ko.year
        if not 2021 <= year <= 2024:
            continue
        c = coins[r.coin]
        k = int(r.ko.timestamp())
        e = k - 48 * 3600
        if e < c.t0 + 9 * 86400:
            dropped.append((r.coin, r.ko, "coin under nine days"))
            continue
        trip = c.trip(e, k - 3600)
        if trip is None:
            dropped.append((r.coin, r.ko, "no trade in buying hour"))
            continue
        buy, sell, later = trip
        before = c.hour(e - 3600)[1]
        x = {
            "coin": r.coin, "ko": r.ko, "year": year, "opponent": r.opponent, "side": r.side,
            "file": r.file, "entry": e, "exit_end": k + later * 3600, "later": later,
            "buy": buy[0], "sell": sell[0], "hs_b": buy[2], "hs_s": sell[2],
            "buy_dollars": buy[1], "sell_dollars": sell[1], "before": before,
            "stake": min(5000.0, 0.1 * before),
            "gross": sell[0] / buy[0] - 1,
            "net": net(buy, sell, 0.0005), "net10": net(buy, sell, 0.001),
            "net_add": net(buy, sell, 0.0005, additive=True),
            "net_barfloor": net(buy, sell, 0.0005, col=3),
        }
        if windows:
            w_net, w_gross, w_net10 = [], [], []
            ko = kos[r.coin]
            for d in range(-60, 61):
                s = e + d * 86400
                if d == 0 or s < c.t0 + 9 * 86400 or s + 48 * 3600 > end2024:
                    continue
                a = np.searchsorted(ko, s - 24 * 3600, side="left")
                b = np.searchsorted(ko, s + 72 * 3600, side="right")
                if b > a:
                    continue
                t = c.trip(s, s + 47 * 3600)
                if t is None:
                    continue
                w_net.append(net(t[0], t[1], 0.0005))
                w_net10.append(net(t[0], t[1], 0.001))
                w_gross.append(t[1][0] / t[0][0] - 1)
            x["windows"] = len(w_net)
            x["win_net"] = np.mean(w_net) if w_net else math.nan
            x["win_net10"] = np.mean(w_net10) if w_net10 else math.nan
            x["win_gross"] = np.mean(w_gross) if w_gross else math.nan
        out.append(x)
    return pd.DataFrame(out), dropped


def lumped(x: pd.Series, when: pd.Series):
    """Mean with the error clustered by ISO calendar week, one-sided p (normal)."""
    ok = x.notna()
    x, when = x[ok].to_numpy(float), when[ok]
    iso = when.dt.isocalendar()
    g = (iso.year * 100 + iso.week).to_numpy()
    n, mean = len(x), x.mean()
    sums = pd.Series(x - mean).groupby(g).sum().to_numpy()
    weeks = len(sums)
    se = math.sqrt(weeks / (weeks - 1) * (sums**2).sum()) / n
    t = mean / se
    wk = pd.Series(x).groupby(g).mean()
    tw = wk.mean() / (wk.std(ddof=1) / math.sqrt(len(wk)))
    return {"n": n, "weeks": weeks, "mean_pct": 100 * mean, "se_pct": 100 * se, "t": t,
            "p": 0.5 * math.erfc(t / math.sqrt(2)),
            "weekly_means_mean_pct": 100 * wk.mean(), "weekly_means_t": tw}


def five_at_a_time(d: pd.DataFrame) -> pd.Series:
    open_until: list[int] = []
    take = pd.Series(False, index=d.index)
    for r in d.sort_values(["entry", "coin"]).itertuples():
        open_until = [u for u in open_until if u > r.entry]
        if r.stake > 0 and len(open_until) < 5:
            open_until.append(r.exit_end)
            take[r.Index] = True
    return take


def money(d: pd.DataFrame, col="net"):
    p = d[d.placed].sort_values(["exit_end", "coin"])
    pnl = p.stake * p[col]
    run = np.concatenate([[0.0], pnl.cumsum().to_numpy()])
    return {
        "placed": len(p), "weighted_mean_pct": 100 * pnl.sum() / p.stake.sum(),
        "weighted_all_no_cap_pct": 100 * (d.stake * d[col]).sum() / d.stake.sum(),
        "dollars_total": pnl.sum(), "dollars_a_year": pnl.sum() / 4,
        "largest_fall": (np.maximum.accumulate(run) - run).max(),
        "largest_single_loss": pnl.min(), "mean_stake": p.stake.mean(),
        "median_stake": p.stake.median(), "full_stakes": int((p.stake >= 5000).sum()),
        "stake_over_tenth_of_sale": int((p.stake > 0.1 * p.sell_dollars).sum()),
    }


def show(title, d):
    print(f"--- {title}")
    for k, v in d.items():
        print(f"  {k}: {v:.4f}" if isinstance(v, float) else f"  {k}: {v}")


def top(d, col="net"):
    out = {}
    either = d.loc[d[col].abs().sort_values(ascending=False).index]
    for name, order in (("largest gains", d.sort_values(col, ascending=False)),
                        ("largest either sign", either)):
        ten = order.head(10)
        out[name + ": mean of ten, pct"] = 100 * ten[col].mean()
        out[name + ": mean without them, pct"] = 100 * d.drop(ten.index)[col].mean()
    return out


def report(d: pd.DataFrame, dropped, full=True):
    d["placed"] = five_at_a_time(d)
    d["diff"] = d.net - d.win_net
    print("cases", len(d), "dropped", len(dropped),
          pd.Series([x[2] for x in dropped], dtype=str).value_counts().to_dict())
    print(d.groupby(["coin", "year"]).size().unstack(fill_value=0))
    show("main: net 5bp", lumped(d.net, d.ko))
    show("comparison: case minus windows, net-net", lumped(d["diff"], d.ko))
    if not full:
        show("money", money(d))
        return
    show("gross", lumped(d.gross, d.ko))
    show("net 10bp", lumped(d.net10, d.ko))
    show("comparison 10bp", lumped(d.net10 - d.win_net10, d.ko))
    show("comparison gross-gross", lumped(d.gross - d.win_gross, d.ko))
    show("comparison net case - gross windows", lumped(d.net - d.win_gross, d.ko))
    have = d[d.windows > 0]
    print("with a window", len(have), "windows total", int(d.windows.sum()),
          "median", d.windows.median(),
          "case mean", 100 * have.net.mean(), "window mean", 100 * have.win_net.mean(),
          "window gross", 100 * have.win_gross.mean())
    print("R9 additive costs", 100 * d.net_add.mean())
    print("R7 floor per bar", 100 * d.net_barfloor.mean())
    print("mean half-spread bp buy", 1e4 * d.hs_b.mean(), "sell", 1e4 * d.hs_s.mean())
    print("R15 week of buying", lumped(d.net, pd.to_datetime(d.entry, unit="s", utc=True)))
    show("R10 main over placed cases only", lumped(d[d.placed].net, d[d.placed].ko))
    show("money 5bp", money(d))
    show("money 10bp", money(d, "net10"))
    print("stake>tenth of sale, all cases", int((d.stake > 0.1 * d.sell_dollars).sum()),
          "stake 0", int((d.stake <= 0).sum()), "late sales", int((d.later > 0).sum()))
    print("by year")
    for y, g in d.groupby("year"):
        print(y, {k: round(v, 4) for k, v in lumped(g.net, g.ko).items()},
              "diff", round(100 * g["diff"].mean(), 4), "gross", round(100 * g.gross.mean(), 4),
              "placed$", round((g[g.placed].stake * g[g.placed].net).sum(), 1))
    show("ten largest", top(d))
    cols = ["coin", "ko", "opponent", "buy", "sell", "gross", "net", "stake", "diff"]
    print(d.sort_values("net", ascending=False).head(10)[cols].to_string(index=False))
    print(d.sort_values("net").head(10)[cols].to_string(index=False))
    print("by coin")
    for c, g in d.groupby("coin"):
        stats = [g.net.mean(), g["diff"].mean(), g.net.median()]
        print(c, len(g), "net, diff, median pct", [round(100 * v, 4) for v in stats])
    print("median net", 100 * d.net.median(), "share up", (d.net > 0).mean())


def stage_figures():
    coins = {c: Coin(c) for c in CLUBS}
    for c, x in coins.items():
        print(c, "first bar", pd.Timestamp(x.t0, unit="s"), "bars", len(x.bars),
              "copies dropped", x.copies, "last", pd.Timestamp(x.t0 + (x.n - 1) * STEP, unit="s"))
    for lib in (False, True):
        name = "matches_own_lib.csv" if lib else "matches_own.csv"
        m = pd.read_csv(SCRATCH / name, parse_dates=["ko"])
        d, dropped = cases_of(m, coins)
        print(f"=============== libertadores {'in' if lib else 'out (taken)'}")
        report(d, dropped, full=not lib)
        d.to_csv(SCRATCH / ("cases_own_lib.csv" if lib else "cases_own.csv"), index=False)
        if not lib:
            for x in dropped:
                print("  dropped", x)
            d2, drop2 = cases_of(m, coins, local_years=True, windows=False)
            print("R3 local years: cases", len(d2), "mean", 100 * d2.net.mean())


if __name__ == "__main__":
    stage = sys.argv[1]
    SCRATCH.mkdir(parents=True, exist_ok=True)
    if stage == "matches":
        stage_matches()
    elif stage == "figures":
        stage_figures()
