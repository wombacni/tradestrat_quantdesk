# eu_funds: daily prices of European index funds (Yahoo)

Fetched 28 December 2026 for `europe_smallcap_filter`. **To 2021-12-30 only** (end fixed at 2021-12-31 in the call; the provider's end is exclusive, and Xetra is shut on 31 December). Later years are fetched once, by
the frozen run of that test, into `judged/`. Until then nobody at the desk may fetch them for a filter question.

- **Source:** Yahoo Finance through `quantdesk/providers/yahoo.py` (closes adjusted for splits and distributions). Unofficial, its terms were not read by this agent; local use, never into the repository.
- **Place:** `$QUANTDESK_STORE/ext/eu_funds/dev/<ticker>.parquet`. Loader with the repairs below: `scripts/nl/tests_europe_smallcap_filter/funds.py`. SHA-256 of each file: `config/research/europe_smallcap_filter.yaml`.
- Eight tickers were asked for; `MEUD.PA` (Amundi STOXX Europe 600) was not served.

| Ticker | Fund, ISIN | Bars from | Income | Growth a year, largest loss 2010-21 |
|---|---|---|---|---|
| `XXSC.DE` | Xtrackers MSCI Europe Small Cap, LU0322253906 | 2008-01-17 | accumulating | 12.5%, -41% |
| `SMC.PA` | SPDR MSCI Europe Small Cap, IE00BKWQ0M75 | 2008-01-02 | accumulating | 12.4%, -42% |
| `EXSE.DE` | iShares STOXX Europe Small 200, DE000A0D8QZ7 | 2008-01-02 | distributing | 10.2%, -38% (too low, see faults) |
| `SXRJ.DE` | iShares MSCI EMU Small Cap, IE00B3VWMM18 | 2009-11-27 | accumulating | 11.0%, -39% |
| `XMEU.DE` | Xtrackers MSCI Europe, LU0274209237 | 2008-01-02 | accumulating | 8.3%, -35% |
| `EUNK.DE` | iShares Core MSCI Europe, IE00B4K48X80 | 2009-10-20 | accumulating | 8.3%, -35% |
| `XEON.DE` | Xtrackers II EUR Overnight Rate Swap, LU0290358497 | 2008-01-02 | accumulating | about -0.2% a year |

## Faults found

1. **Two lines are in dollars until the end of 2008.** `XXSC.DE` and `XMEU.DE` drop by 26% to 28% in the first days of 2009 although markets rose. The gap to the published portfolios followed the euro-dollar rate month by month from August to
   December 2008. Converted at the ECB rate the lines agree with their sisters (2009: +57.8% against +56.7%; market +31.7% against +30.4% published). Nothing in the file says so.
2. **Broken prints in `XXSC.DE`:** February to April 2009 (jumps of 25% there and back, 41 unchanged closes in the year) and 18 November 2010; `XMEU.DE` and `EUNK.DE` 6 November 2014. The loader drops prices more than 7% off the trailing median ratio to a
   sister fund. January 2009 of `XXSC.DE` is still 5.5 points low and February as much too high.
3. **`EXSE.DE` has no distributions before June 2013,** so its growth to then is too low by the dividends. Do not compare its level with the others before 2014.
4. `SMC.PA` shows no volume on half of its days: closes are probably quotes or fund values, not trades. Its history before December 2014 is older than the fund's present form (not checked).
5. Yahoo's volume is no guide to what could be traded. No spread was measured.

## Checks

- Duplicates none; no gap longer than ten days; largest moves after repair are those of March 2020.
- **Against the published portfolios** (`ext/french`, euro, months): `XMEU.DE` and the market 0.99 from 2010; `XXSC.DE` and `SMC.PA` 0.97 with the second size fifth, 0.98 to 0.99 with the third; each other 0.997. The real funds hold somewhat larger companies than the second fifth.
- `XXSC.DE` less the reconstructed fund (second fifth less 0.3%): +0.6 points a year 2010 to 2021 (12.5% against 11.9%); single years differ by -9 (2016) to +7 (2010).
- A second download on the same day gave the same returns.

**Do not use for:** intraday or spread questions, cross-sections of funds (the list was chosen by hand and holds living funds only), anything after 2021 outside the frozen test.
