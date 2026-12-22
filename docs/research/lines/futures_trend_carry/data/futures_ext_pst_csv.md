# futures_ext, part 1: pst-csv-data (contract-level files to September 2025)

Store: `data/store/ext/futures_ext/raw/pst_csv_data/{multiple_prices_csv,adjusted_prices_csv}/` (main checkout).
Provenance with SHA-256 per file: `futures_ext/provenance.jsonl`. No clean table and no loader yet.

| item | value |
|---|---|
| Source | `https://github.com/bug-or-feature/pst-csv-data`, commit `ef27b05c5d33` (only commit, 2025-09-25) |
| Fetched | 2026-12-22, plain HTTPS, no account, data files only (nothing from `bin/`) |
| Licence | **None stated.** The GitHub API reports no licence. The README says the files are provided to help new users start and gives no warranty. Upstream price vendor not named |
| Use | Treat like `futures_proxies`: private local use in pre-registered tests; never publish or commit series. **The owner should decide whether a repository without a licence may be used** (the earlier data team listed it as not downloaded for that reason) |
| Content | 40 markets: held, carry and next contract (price and contract month). Not the full curve |
| Coverage | first dates 1975 to 2014 by market; all 40 end 2025-09-23; largest gap between days from 2024-01 is 7 days |
| Survivorship | chosen list of markets that are liquid today |
| Sampling | intraday samples, several per day (MXP about 98,000 rows); no exchange settlement. A daily value must be built (last sample of the day, as in the old set) |

Markets: AEX, AUD_micro, BOBL, BTP, BUND, CAC, COPPER-micro, CORN, CRUDE_W_micro, EUROSTX, EUR_micro, GAS_US_mini,
GBP, GOLD_micro, HEATOIL, JPY, KOSPI_mini, KR10, KR3, LEANHOG, LIVECOW, MXP, NASDAQ_micro, NIKKEI, NZD, OAT, PALLAD,
PLAT, SMI, SOFR, SOYBEAN_mini, SP500_micro, US10, US2, US20, US30, US5, V2X, VIX, WHEAT.
Contract month and price of a micro or mini file are not always those of the full-size file.

## Checks (no returns computed)
- Duplicate time stamps: 0. Price missing after 2024-03-28: GOLD_micro 10 days, CRUDE_W_micro 5, others 0.
- Non-positive daily prices: none.
- Roll rows from 2024-03: every roll can be linked through the previous `FORWARD` except one (CRUDE_W_micro).
- Carry price missing after 2024-03-28: up to 17% (KR10), 10% (EUR_micro), 7% (AUD_micro), below 6% elsewhere.
- Against the older pysystemtrade files (`futures_proxies`), same day and same held contract: median difference
  0 to 34 basis points. Share within 0.5%: 94 to 100% for US2, US5, US10, AUD, EUR, GBP, JPY, GOLD, SP500, NASDAQ.
  Weak: US20 54%, V2X 61%, US30 63%, HEATOIL 65%, NIKKEI 71%, VIX 77%, CRUDE_W_micro 80%.
- **US20 before 2000 is a different scale**: old divided by new is about 1.20 (bond factor convention, cause not
  confirmed). Never splice levels from the two sources; splice only same-contract returns after checking the overlap.
- The held contract differs from the old files on many days for CRUDE_W_micro (same on 26%), LEANHOG (23%),
  LIVECOW (32%), SOYBEAN_mini (39%), NIKKEI (45%): roll calendars differ or were regenerated.
- After 2024-03-28 the held price was compared with Yahoo `=F` levels (front contract, not necessarily the same
  contract): US2/5/10/20, GBP, EUR within 0.5% on 94 to 100% of days; commodities differ as expected from other
  contract months. This is a sanity check, not a second-source verification. **Data after 2024-03 has no
  same-contract second source** (expired Yahoo contracts are gone; EIA futures stop 2024-04).

## Do not use for
Anything after 2025-09-23; a different roll rule than the source's (only three contracts per day); publication.
