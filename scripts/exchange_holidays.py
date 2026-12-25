"""Write config/exchange_holidays.yaml: holidays and early closes of the exchanges the site lists.

Source: the package ``exchange_calendars`` (optional dependency ``calendars``, locked in uv.lock).
Only this script needs it; the pipeline and the paper job read the committed YAML. Regenerate once a
year, and whenever an exchange announces a change (docs/DASHBOARD.md, "Exchange holidays"):

    uv lock --upgrade-package exchange-calendars     # newest lunar and government dates
    uv run --locked --extra calendars python scripts/exchange_holidays.py

Dates and times come from the package alone. Where it has no name for a date (lunar and government
announced holidays), the name is given here by rule from the month, or is "Market holiday".
NSE (Mumbai) uses the package's XBOM (BSE) calendar: the two exchanges publish the same holidays.
"""

from __future__ import annotations

import argparse
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "config" / "exchange_holidays.yaml"
sys.path.insert(0, str(ROOT))

from quantdesk.feeds.calendar import easter  # noqa: E402

# site id (site/assets/exchanges.js) -> exchange_calendars code
CODES = {"NYSE": "XNYS", "Xetra": "XETR", "LSE": "XLON", "Euronext": "XPAR", "SIX": "XSWX",
         "JPX": "XTKS", "HKEX": "XHKG", "SSE": "XSHG", "NSE": "XBOM", "ASX": "XASX"}

RENAME = {"July 4th": "Independence Day", "Christmas": "Christmas Day",
          "Kings's Birthday": "King's Birthday", "Weekend Christmas": "Christmas Day (substitute)",
          "Weekend Boxing Day": "Boxing Day (substitute)",
          "Health and Sports Day": "Sports Day"}


def name_of(site_id: str, d: date, given: str | None, unnamed: list[date]) -> str:
    """The package's name, else a name by rule; ``unnamed``: the dates without a package name."""
    if given:
        given = given.split(" (")[0] if site_id == "JPX" else given
        return RENAME.get(given, given)
    m, md = d.month, (d.month, d.day)
    if site_id == "JPX":
        if m == 3 and 19 <= d.day <= 22:
            return "Vernal Equinox Day"
        if m == 9:                     # 22 September before a 23rd holiday is the bridge day
            return "Autumnal Equinox Day" if d.day >= 23 or d.year % 4 == 0 else "Citizens' Holiday"
    if site_id == "HKEX":
        if m in (9, 10):   # of two autumn dates the first follows Mid-Autumn, then Chung Yeung
            autumn = [u for u in unnamed if u.year == d.year and u.month in (9, 10)]
            if len(autumn) > 1:
                first = d == min(autumn)
                return "Day after Mid-Autumn Festival" if first else "Chung Yeung Festival"
            if m == 9:
                return "Day after Mid-Autumn Festival"
            return "Chung Yeung Festival" if d.day >= 10 else "Market holiday"
        if m in (1, 2):
            return "Lunar New Year"
        if m == 4 and d.day <= 10:
            return "Ching Ming Festival"
        if m in (4, 5) and not (m == 5 and d.day >= 28):
            return "Buddha's Birthday"
        return "Tuen Ng Festival" if m in (5, 6) else "Market holiday"
    if site_id == "SSE":
        by_month = {1: "New Year's Day", 2: "Spring Festival", 4: "Qingming Festival",
                    5: "Labour Day", 6: "Dragon Boat Festival", 9: "Mid-Autumn Festival",
                    10: "National Day"}
        return by_month.get(m, "Market holiday")
    if site_id == "NSE":
        fixed = {(1, 26): "Republic Day", (4, 14): "Ambedkar Jayanti", (5, 1): "Maharashtra Day",
                 (10, 2): "Gandhi Jayanti", (12, 25): "Christmas Day"}
        if d == easter(d.year) - timedelta(days=2):
            return "Good Friday"
        return fixed.get(md, "Market holiday")
    return "Market holiday"


def build(first: int, last: int) -> tuple[dict, str]:
    import exchange_calendars as ec
    import pandas as pd

    out = {}
    for site_id, code in CODES.items():
        cls = ec.calendar_utils.global_calendar_dispatcher._calendar_factories[code]
        bound = cls.bound_max()              # None: rules without an end
        through = min(last, bound.year) if bound is not None else last
        start, end = f"{first}-01-01", f"{through}-12-31"
        cal = ec.get_calendar(code, start=start, end=end)
        names = {}
        if cal.regular_holidays is not None:
            s = cal.regular_holidays.holidays(pd.Timestamp(start), pd.Timestamp(end),
                                              return_name=True)
            names = {d.date(): str(n) for d, n in s.items()}
        sessions = {d.date() for d in cal.sessions}
        closed = [d.date() for d in pd.bdate_range(start, end) if d.date() not in sessions]
        unnamed = [d for d in closed if d not in names]
        holidays = [(d, name_of(site_id, d, names.get(d), unnamed)) for d in closed]
        closes = cal.closes.loc[cal.early_closes].dt.tz_convert(cal.tz)
        early = [(d.date(), f"{t:%H:%M}") for d, t in closes.items()]
        out[site_id] = {"code": code, "through": through, "holidays": holidays, "early": early}
    return out, ec.__version__


def render(data: dict, version: str, last: int, today: date) -> str:
    q = lambda s: '"' + s.replace('"', "'") + '"'  # noqa: E731
    lines = [
        "# Holidays and early closes of the listed exchanges. GENERATED: do not edit by hand.",
        "# Regenerate: uv run --locked --extra calendars python scripts/exchange_holidays.py",
        "# Weekday dates only; early closes are local exchange time. published_through: the last",
        "# year the source knows this exchange's holidays for (later years: weekly hours only).",
        f"source: exchange_calendars {version}",
        f"generated: {today}",
        f"valid_through: {last}",
        "exchanges:",
    ]
    for site_id, x in data.items():
        lines += [f"  {site_id}:", f"    calendar: {x['code']}",
                  f"    published_through: {x['through']}", "    holidays:"]
        lines += [f"      - {{date: {d}, name: {q(n)}}}" for d, n in x["holidays"]]
        lines += ["    early_closes:" + ("" if x["early"] else " []")]
        lines += [f"      - {{date: {d}, close: {q(t)}}}" for d, t in x["early"]]
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    today = date.today()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--from-year", type=int, default=today.year)
    ap.add_argument("--through", type=int, default=today.year + (3 if today.month == 12 else 2))
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args(argv)
    data, version = build(args.from_year, args.through)
    args.out.write_text(render(data, version, args.through, today))
    for site_id, x in data.items():
        print(f"{site_id:9} through {x['through']}: {len(x['holidays'])} holidays, "
              f"{len(x['early'])} early closes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
