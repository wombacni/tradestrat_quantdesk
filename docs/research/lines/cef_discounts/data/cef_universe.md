# Data sheet: cef_universe

- **Location:** `data/store/ext/cef_universe/` in the main checkout (never committed), about 50 MB.
- **Source:** Nasdaq Trader `mfundslist.txt`, `otherlisted.txt`, `nasdaqlisted.txt`, Internet Archive snapshots 2009 to 2025 and the current listing files (https://www.nasdaqtrader.com/dynamic/SymDir/). Tiingo `supported_tickers.zip` (https://apimedia.tiingo.com/docs/tiingo/daily/supported_tickers.zip). The desk's `dead_muni_funds()` list.
- **Terms as stated:** the Nasdaq definitions page states no file-specific terms. Tiingo data is internal use only; its terms page returned 404 and was not read. Internet Archive terms page was not read. Nothing here is to be republished.
- **Fetched:** 22 December 2026. URLs and checksums in `provenance.jsonl`.
- **Files:** `living.csv` (313), `gone.csv` (542), `nav_symbols_archive.csv`, `probe_candidates.csv`, `raw/`, `code/` (our own scripts: `fetch_lists.py`, `candidates.py`, `download.py`, `build.py`, run in that order; `match.py` is shared).
- **Method:** closed-end = category code C (code Y in the 2011 and 2012 files) with a 5-letter `X…X` symbol; ETFs and share classes dropped by name. Tickers matched by name similarity (`ticker_match`: `name_match` or `symbol_only`). Living = current NAV and current price with volume.
- **Coverage:** funds listed in the NAV directory 2009 to 2022, plus 3 found by probing current listings.
- **Survivorship:** funds dead before September 2009 are absent. Funds that lived and died between two snapshots (gaps up to 4 years, 2012 to 2015 and 2019 to 2022) are absent.
- **Known errors and limits:** `symbol_only` rows (104 of the gone) may be unlisted funds. 12 flagged possible renames; more are likely. 11 confirmed "gone" rows still have a current NAV (likely living, unmatched). TY, RMT, CET and others are missing from `living.csv`. Asset class is guessed from the name. Exit type unknown for 491. Tiingo-based exit dates are not name-checked, so a reused ticker can give a wrong date. The `yahoo_nav_*` columns of gone rows may describe stale series.
- **Checks:** counts against ICI (2020: 511 listed against 483 traditional CEFs; 2005: 334 against 633). No random sample was checked against filings.
- **Do not use for:** selecting a test universe, or event studies on exits.
