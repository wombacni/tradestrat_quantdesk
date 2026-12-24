# worldbank_pinksheet: World Bank commodity prices, monthly, all commodities

Store: `data/store/ext/worldbank_pinksheet/`. Build: `build_archive.py download:commodities clean:commodities
check:commodities`. Loader: `loaders_archive.load_commodity_prices_monthly()`. Retrieved 2026-12-24. Status: limits
(monthly averages).

## Source and terms
`CMO-Historical-Data-Monthly.xlsx` (updated 2026-12-02) linked on
https://www.worldbank.org/en/research/commodity-markets. World Bank terms for datasets: non-commercial use with
attribution where no separate dataset licence applies; the data catalogue names CC BY 4.0. Do not redistribute.

## What it holds
Sheet "Monthly Prices": 71 series, USD, 1960-01 to 2026-11 (803 months), `monthly_wide` and `monthly_long` (with unit).
The "Monthly Indices" sheet is not tidied. Zeros (Thai 25% rice, 2008) are set to missing.

## Checks
No missing or duplicate month. 96 monthly moves above 50% over all series (not checked one by one). Missing latest
month: barley, sorghum, Mexican shrimps, US tobacco. Gold equals the copy in `long_history` exactly. WTI against the
monthly mean of FRED `DCOILWTICO`: median gap 0.21%, largest 7.1% (1993-12). Copper against FRED `PCOPPUSDM`: 0.05%,
largest 1.2%.

## Do not use for
Trend or momentum timing as if month-end prices (averages create autocorrelation); tradable returns (spot, no roll, no
storage).
