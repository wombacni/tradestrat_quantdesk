"""Municipal closed-end funds and MUB for the pre-registration ``muni_cef_january``.

Prices come from the main daily store (read only). This module adds the corrections found by the
data check of 22 December 2026 (see ``docs/research/next-level/data/muni_cef.md``). Only the
dividend-adjusted prices are touched: ``close_raw`` and ``volume`` are passed through unchanged,
so eligibility and the ``ytd_losers`` ranking are the same with and without the corrections.

The corrections and the issue list were written with hindsight. Use them to repair or remove bad
input, never as information a strategy could have had. Nothing here computes performance.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[3]))

from common import ext_root  # noqa: E402

from quantdesk import store  # noqa: E402

PRIMARY = (
    "AFB BMN BTT DMB DSM DTF EIM EOT ETX EVN FMN IIM IQI LEO MFM MHD MHF MMD MMU MQY MUA MYI NAD "
    "NBH NDMO NEA NIM NMCO NMI NMZ NUV NUW NVG NXP NZF OIA PML PMM PMO RFM RFMZ RMI RMM RMMZ SBI "
    "VGM VKI VKQ VMO"
).split()
SINGLE_STATE = (
    "BHV CEV MIY MPA MUC MUJ MYN NAC NAN NAZ NCA NKX NMS NMT NNY NPV NRK PCQ PNI VCV VPV VTN"
).split()
HEDGE = ["MUB"]
TICKERS = PRIMARY + SINGLE_STATE + HEDGE

FIELDS = ("open", "high", "low", "close", "volume", "close_raw")
ADJUSTED = ("open", "high", "low", "close")

_BR = "BlackRock distribution release (blackrock.com)"
_SA = "stockanalysis.com dividend page"
_ONE = f"{_SA} only, not confirmed by the sponsor (nuveen.com refuses automated access)"
_YF = "Yahoo dividend list of 22 Dec 2026, not reflected in the stored adjusted close"

# (ticker, ex-date, amount in USD per share, source)
CORRECTIONS: tuple[tuple[str, str, float, str], ...] = (
    ("BMN", "2025-09-15", 0.09375, f"{_BR} of 2 Sep 2025; {_SA}"),
    ("BMN", "2025-10-15", 0.09375,
     f"amount: {_BR} of 3 Nov 2025 (unchanged from the month before); ex-date: {_SA} only"),
    ("BMN", "2025-11-14", 0.09375, f"{_BR} of 3 Nov 2025; {_SA}"),
    ("BMN", "2025-12-22", 0.09375, f"{_BR} of 12 Dec 2025; {_SA}"),
    ("BMN", "2026-01-20", 0.09375, f"{_BR} of 2 Jan 2026; {_SA}"),
    ("NDMO", "2025-09-15", 0.062, _ONE),
    ("NDMO", "2025-10-15", 0.062, _ONE),
    ("NDMO", "2025-11-14", 0.062, _ONE),
    ("NDMO", "2025-12-15", 0.062, _ONE),
    ("NDMO", "2026-01-15", 0.062, _ONE),
    ("LEO", "2001-09-17", 0.051, _YF),
    ("MFM", "2005-09-08", 0.045, _YF),
    ("MHF", "2005-05-20", 0.039, _YF),
    ("MHF", "2005-07-22", 0.034, _YF),
    ("OIA", "2006-08-02", 0.045, _YF),
    ("MUB", "2026-12-18", 0.3049, _SA),
)

FLAG_COLS = ["ticker", "date", "amount", "status", "source"]


def apply_distributions(panels: dict[str, pd.DataFrame], corrections=CORRECTIONS
                        ) -> tuple[dict[str, pd.DataFrame], pd.DataFrame]:
    """Back-adjust for distributions the store lacks (Yahoo's method). Pure function.

    ``panels`` holds wide frames for ``close``, ``close_raw`` and any other fields. For a missing
    distribution ``D`` with ex-date ``d`` all adjusted prices before ``d`` are multiplied by
    ``1 - D / close_raw[d-1]``. A distribution that the data already imply (at least half of
    ``D``, for example after a refreshed download) is not applied again. Returns the new panels
    and the flag table (``status``: applied, already_in_data or not_in_panel).
    """
    close, raw = panels["close"], panels["close_raw"]
    out = {f: df.copy() for f, df in panels.items()}
    flags = []
    for ticker, date, amount, source in corrections:
        d = pd.Timestamp(date)
        status = "not_in_panel"
        if ticker in close.columns:
            c = close[ticker].dropna()
            if d in c.index and c.index.get_loc(d) > 0:
                p = c.index[c.index.get_loc(d) - 1]
                prev_raw = raw.at[p, ticker]
                implied = prev_raw * (1.0 - (c[p] / prev_raw) / (c[d] / raw.at[d, ticker]))
                if implied >= 0.5 * amount:
                    status = "already_in_data"
                else:
                    k = 1.0 - (amount - max(implied, 0.0)) / prev_raw
                    for f in ADJUSTED:
                        if f in out:
                            out[f].loc[out[f].index < d, ticker] *= k
                    status = "applied"
        flags.append((ticker, d, amount, status, source))
    return out, pd.DataFrame(flags, columns=FLAG_COLS)


def load_muni_cef(field: str = "close", *, store_root=None, corrected: bool = True
                  ) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Wide frame (date x ticker, float64) of one store field for the 71 funds and MUB.

    ``field``: open, high, low, close (split and dividend adjusted; USD), volume (shares) or
    close_raw (unadjusted close, USD). A value of day t may be used from the close of day t.
    Returns ``(panel, flags)``; ``flags`` lists what each correction did (empty when
    ``corrected=False``). ``store_root`` defaults to the store beside ``ext``.
    """
    if field not in FIELDS:
        raise ValueError(f"field must be one of {FIELDS}")
    root = Path(store_root) if store_root else ext_root().parent
    wanted = list(dict.fromkeys([field, "close", "close_raw"]))
    panels = store.read_daily(TICKERS, fields=wanted, store=root)
    if not corrected:
        return panels[field], pd.DataFrame(columns=FLAG_COLS)
    panels, flags = apply_distributions(panels)
    return panels[field], flags


ISSUE_COLS = ["ticker", "start", "end", "issue", "evidence", "action"]


def muni_cef_issues() -> pd.DataFrame:
    """Known problems: ticker (``*`` = many), first and last date, issue, evidence, action.

    ``action``: ``correct`` (done by :func:`load_muni_cef`), ``exclude`` (leave the fund out of
    the named window; the loader does NOT do this) or ``keep`` (known, not changed).
    """
    rows = [
        ("BMN", "2025-09-15", "2026-01-20", "5 monthly distributions of 0.09375 missing",
         "3 in BlackRock releases, all 5 on stockanalysis.com", "correct"),
        ("NDMO", "2025-09-15", "2026-01-15", "5 monthly distributions of 0.062 missing",
         "stockanalysis.com only (sponsor site refused)", "correct"),
        ("LEO", "2001-09-17", "2001-09-17", "listed distribution not in adjusted close",
         "store factor unchanged on the ex-date", "correct"),
        ("MFM", "2005-09-08", "2005-09-08", "listed distribution not in adjusted close",
         "store factor unchanged on the ex-date", "correct"),
        ("MHF", "2005-05-20", "2005-07-22", "2 listed distributions not in adjusted close",
         "store factor unchanged on the ex-dates", "correct"),
        ("OIA", "2006-08-02", "2006-08-02", "listed distribution not in adjusted close",
         "store factor unchanged on the ex-date", "correct"),
        ("MUB", "2026-12-18", "2026-12-18", "second December distribution not yet in Yahoo",
         "stockanalysis.com 0.3049; before the entry date", "correct"),
        ("PNI", "2022-12-01", "2022-12-31", "December 2022 distribution missing, amount unknown",
         "PIMCO declared one (ex 9 Dec, search excerpt); before the entry date", "keep"),
        ("VPV", "2005-12-01", "2005-12-31", "December 2005 distribution missing, amount unknown",
         "monthly gap; state funds are not used before December 2007", "keep"),
        ("*", "2001-09-01", "2001-09-30", "no September 2001 distribution for many funds",
         "monthly gaps around the 11 September closure; outside every window", "keep"),
        ("DTF", "2020-12-30", "2020-12-30", "special distribution of 0.00016 missing",
         "Virtus release; immaterial", "keep"),
        ("NMCO", "2020-04-14", "2026-08-14", "distributions about 3 percent below the declared "
         "amounts (Yahoo rescaled them after the 2026 rights offering)",
         "stockanalysis.com 0.0685 against 0.06641; about 0.02 percent of price a month", "keep"),
        ("NMCO", "2026-09-08", "2026-10-07", "rights offering (record date 8 Sep 2026): raw price "
         "not adjusted, enters the ytd_losers ranking", "filing titles in web search", "keep"),
        ("NMZ", "2026-11-02", "2026-12-02", "rights offering (record date 2 Nov 2026): raw price "
         "not adjusted, enters the ytd_losers ranking", "filing titles in web search", "keep"),
        ("SBI", "2027-01-01", "2027-01-29", "approved merger into MMU, expected effective early "
         "January 2027: the fund cannot be held through the window", "release in web search",
         "exclude"),
        ("BHV", "2002-04-26", "2026-12-11", "very thin trading, 719 zero-volume days",
         "store volume column; rarely or never eligible", "keep"),
        ("*", "2000-12-01", "2001-01-31", "store starts 3 Jan 2000: no fund has 250 returns at the "
         "fifth-last session of December 2000 and ytd_losers has no 1999 base price",
         "eligibility count", "keep"),
    ]
    out = pd.DataFrame(rows, columns=ISSUE_COLS)
    out["start"] = pd.to_datetime(out["start"])
    out["end"] = pd.to_datetime(out["end"])
    return out


DEAD_COLS = ["ticker", "kind", "gone", "fate", "into", "evidence", "source"]

_BR26 = "BlackRock release of 2 Jan 2026"
_INV = "Invesco completion release on PR Newswire"
_EV = "Eaton Vance release of 3 Dec 2018 on PR Newswire"
_SAD = "stockanalysis.com delisted list"
_WS = "web search result text"


def dead_muni_funds() -> pd.DataFrame:
    """Municipal closed-end funds that are gone. NOT complete: see the data sheet.

    ``evidence``: ``opened`` (page or file read for this check) or ``excerpt`` (only the text of a
    web search result). ``gone`` is the last trading or effective date, approximate where the
    release gave an expected date. ``into`` is empty where the source did not name it.
    """
    rows: list[tuple] = []
    for t in "BFK BLE BYM MUE".split():
        rows.append((t, "national", "2026-02-06", "merged at NAV", "", "opened", _BR26))
    for t in "BFZ BNY MHN".split():
        rows.append((t, "state", "2026-02-06", "merged at NAV", "", "opened", _BR26))
    for t in "BKN BTA MQT MVF MVT MYD".split():
        rows.append((t, "national", "2026-02-20", "merged at NAV", "", "opened", _BR26))
    for t, kind, into in (
        ("IMC", "national", "IIM"), ("IMS", "national", "IIM"), ("IMT", "national", "IIM"),
        ("IQT", "national", "IQI"), ("IQM", "national", "IQI"), ("PIA", "national", "VMO"),
        ("VKL", "national", "VMO"), ("VIM", "national", "VMO"), ("VMV", "state", "VKQ"),
        ("VOQ", "state", "VKQ"), ("VTJ", "state", "VKQ"),
    ):
        rows.append((t, kind, "2012-10-15", "merged at NAV", into, "opened", _INV))
    for t, kind, into in (
        ("IIC", "state", "VCV"), ("ICS", "state", "VCV"), ("IQC", "state", "VCV"),
        ("OIB", "national", "OIA"), ("OIC", "national", "OIA"), ("IQN", "state", "VTN"),
    ):
        rows.append((t, kind, "2012-08-27", "merged at NAV", into, "opened", _INV))
    for t, into in (("EIA", "EVM"), ("MAB", "EIM"), ("MIW", "EIM"), ("EMI", "EVN"),
                    ("NYH", "ENX")):
        rows.append((t, "state", "2018-12-14", "merged", into, "opened", _EV))
    rows.append(("KTF", "national", "2026-11-13", "delisted, fate not read", "", "opened", _SAD))
    for t in "CMU CXE CXH".split():
        rows.append((t, "national", "2026-06-05", "delisted, fate not read", "", "opened", _SAD))
    # the delisted list (opened) gives the date; the merger into NXP is search text only
    rows.append(("NXC", "state", "2026-01-09", "merged", "NXP", "excerpt", _WS))
    rows.append(("NXN", "state", "2026-01-09", "merged", "NXP", "excerpt", _WS))
    for t, kind in (("NOM", "state"), ("NXJ", "state"), ("NQP", "state")):
        rows.append((t, kind, "2026-04-27", "merged", "NMZ", "excerpt", _WS))
    rows.append(("VFL", "national", "2026-07-13", "merged", "MFM", "excerpt", _WS))
    rows.append(("PMX", "national", "2025-08-31", "merged", "PML", "excerpt", _WS))
    for t in "BSD MFT BBF".split():
        rows.append((t, "national", "2021-04-12", "merged", "BLE", "excerpt", _WS))
    for t in "BBK BAF MUH MUS".split():
        rows.append((t, "national", "2021-03-31", "merger approved", "MHD", "excerpt", _WS))
    for t in "NPI NPM NQS NQM NMO".split():
        rows.append((t, "national", "2016-09-12", "merged", "", "excerpt", _WS))
    out = pd.DataFrame(rows, columns=DEAD_COLS)
    out["gone"] = pd.to_datetime(out["gone"])
    return out.sort_values(["gone", "ticker"]).reset_index(drop=True)
