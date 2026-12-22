# Data sheet: cef_daily

- **Location:** `data/store/ext/cef_daily/` in the main checkout (never committed), about 420 MB.
- **Source:** Yahoo Finance through yfinance 1.8.0, `history(period="max", auto_adjust=False, actions=True)`, one request a second.
- **Terms:** Yahoo attaches no licence; the default yfinance session imitates a browser. Local use only, publish no series.
- **Fetched:** 22 December 2026. `download_status.jsonl` holds every request, its result, the Yahoo name and a checksum.
- **Files:** `raw/price/<ticker>.csv` (418), `raw/nav/<symbol>.csv` (346); `quality_by_fund.csv`, `nav_split_fixes.csv`, `discount_level_by_year.csv`. Raw files include some securities that are not in the final universe (failed name matches, ETFs). **Use only the pairs in `../cef_universe/living.csv`.**
- **Coverage:** 313 living funds; first price and NAV dates from 1998 or earlier to 21 December 2026. NAV history of 10 years or more: 89%; 20 years: 55%. No dead fund has both series.
- **Survivorship:** survivors only. Unfit for any test of a rule.
- **Adjustments:** `Close` is split-adjusted but not distribution-adjusted; `Adj Close` is both. NAV series are often **not** restated for splits. `build.py` repairs 13 cases in memory (`nav_split_fixes.csv`); raw files are untouched.
- **Known errors:**
  - rows dated 2026-12-22 are intraday and unfinished: drop them;
  - BANX: the NAV series repeats the price on 84% of days; excluded from the discount description;
  - 27 funds have some days with an absolute premium or discount above 50%. Several are real premiums (GUT, PGP, PHK); SRV, GGT, RCS and HFRO were not checked;
  - 74 one-day NAV moves above 25% over 312 funds, not investigated;
  - NAV unchanged for 10 days on 0.12% of fund-days;
  - distributions carry no type, and the NAV files hold far fewer distribution entries than the price files; use the price file.
- **Checks:** NAV missing on price days 0.08% on average (BCAT, DLY about 6 to 7%), longest gap 9 days. No second daily source for NAV; year-end mean discounts are close to ICI's (see `../notes/data_access.md`). Price was not compared with a second source for this set. Vendor restatements of NAV are possible and cannot be detected from one download.
- **Do not use for:** backtests, published figures, or any cross-sectional result.
