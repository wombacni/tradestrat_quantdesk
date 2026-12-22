# Futures trend and carry: data and access

Data analyst note, 22 December 2026. Coverage only: **no return, Sharpe or equity curve of any rule was computed.**

## Short answer
- Free contract-level history that was checked against something ends **2024-03-28** (pysystemtrade, `futures_proxies`).
- A second free set, downloaded today, carries 40 markets to **2025-09-23** (`pst-csv-data`, no licence, not independently verified).
- From October 2025 to today there is **no free contract-level source** that needs no account.
- Cheapest sound route to the present: Norgate futures, USD 148.50 for six months (price read on the vendor page), which needs Windows.

## 1. What is in the store already (`ext/futures_proxies`)
pysystemtrade `multiple_prices_csv`: 252 markets, 1970 to 2024-03-29, 80 starting before 2000. Per day: the held,
the carry and the next contract. Daily value is the last intraday sample, not the settlement. Repository licence
GPL-3.0; the right to reuse the prices themselves is unclear. Allowed use: pre-registered tests only. Also: EIA
energy contracts 1 to 4 to 2024-04, CFTC COT to 2026-12-16, Yahoo `=F` (not usable for returns).

Important limit: with three contracts per day, the source's roll rule is baked in. A different roll or a full-curve
carry signal cannot be tested.

### 25-market proposal (chosen on history and liquidity only)

| sector | markets (start in old set) | extended to 2025-09 by pst-csv | notes |
|---|---|---|---|
| Equity (3) | SP500 (1982), NASDAQ (1999), EUROSTX (2014) | all 3 | thin: EUROSTX starts 2014 (pst-csv file from 1999); DAX carry missing 78% since 2000; spares NIKKEI, FTSE100 (1984) |
| Bonds (7) | US2 (2000), US5 (1989), US10 (1982), US20 (1978), BUND (2006), GILT (1983), JGB (2001) | 5 (not GILT, JGB) | US5/10/20 are one bet; SHATZ, BTP, OAT lack carry on 33 to 51% of days since 2000 |
| Currencies (6) | EUR (1999), JPY (1977), GBP (1975), AUD (1987), CAD (1972), CHF (1972) | 4 (not CAD, CHF) | good; spares NZD (2003), MXP (1995) |
| Energy and metals (5) | CRUDE_W (1990), GAS_US (1990), GOLD (1975), SILVER (1970), COPPER (1995) | 4 (not SILVER) | SILVER: 21 unlinkable rolls, carry missing 31%; spares BRENT_W, HEATOIL, GASOILINE, PLAT |
| Farm (4) | CORN (1972), SOYBEAN (1985), SUGAR11 (1970), LIVECOW (1971) | 3 (not SUGAR11) | thinnest sector for diversification; spares WHEAT, COCOA, COFFEE (2007), COTTON2, LEANHOG |

So 19 of the 25 reach 2025-09; 23 can be had by adding NZD, MXP, WHEAT, PLAT from the pst-csv list. In these 25,
rolls that cannot be linked are at most one per market except SILVER (21). SOYOIL and SOYMEAL have 80 to 90.
Micros in the old set: SP500, NASDAQ, GOLD, CRUDE, AUD, EUR, GBP, COPPER and a few more; for several the history
is that of the full-size contract before the micro existed, so micro **tradability** starts much later than the file.

## 2. Free sources assessed

| source | level | history, currency | terms as seen | result |
|---|---|---|---|---|
| pysystemtrade GitHub | contract (3 per day) | price files last updated by commit of 2024-05-01, data end 2024-03-28 (checked today: SP500, US10, CRUDE_W, GOLD, EUR) | GPL-3.0 | **not updated** |
| bug-or-feature/pst-csv-data | contract (3 per day) | 40 markets to 2025-09-23; one-off upload | no licence | downloaded |
| Yahoo dated symbols | contract, full bars | only contracts still listed; expired gone | none attached | downloaded 395 contracts |
| Yahoo `=F` | unadjusted front | from about 2000, daily | none attached | snapshot only; not for returns |
| CME settlements | contract | bulletins current; long history sold (DataMine) | website terms forbid scripts and bulk copying | **stopped** (below) |
| Eurex statistics | contract | search excerpt: offline file covers 20 days; history sold | file-service agreement | not downloaded |
| ICE report center | contract | not examined beyond the landing page | not read | not downloaded |
| Stooq | continuous | not checked | browser verification; key behind CAPTCHA (excerpt) | not passed, nothing downloaded |
| Nasdaq Data Link CHRIS | continuous | API answered 403 (bot protection) | account/key | discontinuation **not confirmed** either way |
| TurtleTrader archive | unclear, no expiry handling stated | from 1970s, "not updated" | not read | not downloaded |
| CFTC COT | positions | to 2026-12-16, weekly | US government | in store |
| LBMA | spot benchmark | tables moved to members (Nov 2025); IBA licence | licence needed (excerpt) | not downloaded |

**CME incident.** I sent one scripted request to `cmegroup.com/ftp/settle/`. It returned 403 with the text that the
IP address is blocked for suspected web scraping and that scripts are prohibited by CME's data terms. I sent nothing
further. The owner's own browser on the same connection could see the same block for a while. No project job should
touch cmegroup.com.

**Rates for carry** (`fx_rates`): DTB3, DGS2, DGS10 current; OECD 3-month and 10-year rates mostly to 2026-11, but
3-month euro area and UK stop at 2026-01 (euro members DE, FR, IT continue). Monthly, two-month publication lag.
For currency and bond carry, prefer the futures curve itself (held against carry contract); it is available at
decision time and needs no rate series. Where the carry price is missing, a rate series is a second choice and a
different signal. No new central-bank series were downloaded.

## 3. Tradable substitutes and benchmarks
Daily prices for DBMF, KMLM, CTA, WTMF, FMF were in `etf_daily`; 23 more funds and UCITS listings are now in
`trend_benchmarks` (longest: RYMTX 2007, AQR 2010, AlphaSimplex 2010, Winton 2011). UCITS ETFs have under two
years. Several funds show what look like unrecorded December distributions. SG indices are not publicly
downloadable. Details in `data/trend_benchmarks.md`.

## 4. Paid routes (prices as seen 22 Dec 2026; net or gross of tax not checked)

| vendor | price | content | caveat |
|---|---|---|---|
| Norgate futures | USD 148.50 / 6 months, 270 / 12 months (vendor page) | about 100 markets, 11 exchange groups, from about 1980, individual and continuous | updater runs on Windows 10/11 only (vendor FAQ, excerpt); licence and use after expiry not read |
| Portara (CQG) | one-off per commodity USD 330, offer 220 (vendor page) | full daily history; 25 markets about USD 5,500 before discount | quote needed |
| CSI Unfair Advantage | Silver USD 37/month (third-party list, unverified); 30-year "Gold" yearly, price not shown | long contract history | quote needed |
| Databento | usage based from USD 0.50/GB; CME plan USD 199/month (excerpts) | CME group from 2010; ICE and Eurex separate | too short for a long test alone |
| Barchart Premier | price not seen | per-contract download, daily from 2000, 250 or 1,000 files a day (pages disagree) | manual, account |
| FirstRate Data | not shown | 130 contracts, about 15 years, intraday bars | short |
| IBKR | with account and data subscription | **expired contracts only up to 2 years past expiry** (IBKR docs, excerpt) | could close 2025-09 to today if the owner has an account; subscription terms not checked |

## 5. Bloomberg route
Verified only by web excerpts (marked E) or from general knowledge (marked M). Nothing was tried on a terminal.

- **Generic against individual.** `ES1 Index`, `CL1 Comdty` are generics: the contract behind them changes by a roll
  rule set in the terminal. `ESH7 Index` is one contract (March 2027 today); expired ones are addressed with a
  two-digit year, `ESH17 Index` (M). Individual contracts are safer: same-contract returns, explicit rolls, no
  dependence on a user setting, and the export can be reproduced.
- **GFUT / roll settings.** Generics can be rolled by notice or expiry date with offsets and shown with difference or
  ratio adjustment; ticker suffixes such as `R:00_0_R` encode this (M, not found in search). Adjusted levels must
  never give percentage returns (difference adjustment can even go negative). Do not export adjusted series.
- **List all contracts:** `BDS("ES1 Index","FUT_CHAIN","INCLUDE_EXPIRED_CONTRACTS=Y")`, optionally `CHAIN_DATE` (E).
- **Per contract (BDP):** `LAST_TRADEABLE_DT`, `FUT_NOTICE_FIRST` (E); `FUT_FIRST_TRADE_DT`, `FUT_VAL_PT`,
  `FUT_TICK_SIZE`, `CRNCY` (M).
- **History (BDH):** `PX_SETTLE`, `PX_LAST`, `OPEN_INT`, `PX_VOLUME`; `FUT_CUR_GEN_TICKER` on the generic gives the
  contract behind it on each date (M). Check whether open interest of day t is published only on t+1 and lag it.
- **Size.** The brief's 25 roots x 100 contracts = 2,500 securities. Full listed months since about 1998 are more,
  roughly 3,500 to 4,000 (my estimate from contract counts). At 250 to 500 trading days and 4 fields that is 2.5 to
  8 million values, about 0.6 to 2 million rows in long form.
- **Limits (E, university library guides):** 500,000 security-field hits a day; a monthly cap on unique identifiers,
  one library advises not more than 5,000 to 7,000. So one export fits a month but uses most of it, and Excel by hand
  means about 25 workbooks. Cut it: start at 1998, quarterly cycle for financials, main months for farm and metals,
  and only the last 12 months of each contract's life. Export as values, one file per root, keep request dates.
- `quantdesk/providers/bloomberg.py` has no futures support: it maps equity and index tickers and drops settlement
  and open interest. A futures adapter is new work.

## 6. Recommendation
1. **Free, now:** pre-register on `futures_proxies` to 2024-03, splicing `pst-csv-data` by same-contract returns to
   2025-09 for the markets it covers, if the owner accepts an unlicensed source. That gives a period after March 2024
   that the old team never held.
2. **To the present:** one Norgate half-year (USD 148.50, plus a Windows virtual machine) replaces both and gives a
   licensed, maintained second source. Buy it after the pre-registration is written, so the months after 2025-09 stay
   unseen until the confirming run. Alternative: Bloomberg export when access exists.
3. Keep the funds as a comparison book: if the own book does not beat what DBMF-like funds deliver, the fund is the
   cheaper way to hold trend.

## 7. Not done, not verified
No Bloomberg, Norgate or IBKR test. ICE and Eurex terms not read. No clean table or loader for the new files.
The micro contracts' own liquidity and listing dates were not checked. Which of these a German retail account may
trade is another open question.

## Sources (opened, or search excerpt where marked E)
- GitHub API and raw files: `github.com/pst-group/pysystemtrade`, `github.com/bug-or-feature/pst-csv-data` (full).
- `norgatedata.com/futurespackage.php` (page), `norgatedata.com/ndu-faq.php` (E).
- `portaracqg.com/?p=3311` (page), `firstratedata.com/it/futures` (page), `apps.csidata.com/OrderUA` and
  `nexusfi.com` (E), `databento.com/blog/updates-to-subscription-pricing` (E).
- `interactivebrokers.com/docs/general/contracts/futures/expired-futures` (E); Barchart historical-download pages (E).
- `cmegroup.com/trading/market-data-explanation-disclaimer.html` (E); `eurex.com/ex-en/data/trading-files` (E).
- `cib.societegenerale.com/en/prime-services-indices/` (page); `lbma.org.uk` notice of 12 Nov 2025 (E).
- Bloomberg: WU Vienna student manual and FarawayTech article (E); Columbia, HBS, SDU library guides on limits (E).
