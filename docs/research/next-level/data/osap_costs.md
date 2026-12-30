# osap_costs: turnover of published portfolios (Chen, Zimmermann; spreads by Chen and Velikov), release of July 2020

- Source: https://huggingface.co/datasets/OpenSourceAP/CrossSection, branch `2020.07`, `PortCosts/allportretdeccost.parquet`. Loaded 30 December 2026, public file, no account. Licence CC BY 4.0; cite Chen and Zimmermann (2022), Critical Finance Review.
- On disk: `ext/osap_costs/raw/allportretdeccost.parquet` (50,710,404 bytes, sha256 7dcf21a411fd...), `clean/turnover.parquet`: `signalname`, `port` (1 to 10), `date`, `turn`, `Nstocks`. **The columns `ret`, `nret` and `cost` were not read.**
- 1,315,995 rows, 181 signals, tenths, August 1926 to December 2017. No double rows, no empty turnover.
- `turn` is the share of **one side** renewed in a month, in per cent: tenths by last month's return (`Mom1m`) stand at 74, by the largest day at 66. Counted over two sides they would pass 100. No halving.
- All CRSP shares with the smallest ones, weights as published. It says nothing about 2018 on.
- 145 of the 212 names of the 2026 release occur; others were renamed (last month's return, seasonal returns, long reversals). The rest are missing.
- **Trap:** the 2020 release renews some signals less often than the 2026 release. Same-month returns (`MomSeas...`) stand at 25 to 37 although the signal is new every month. Take such figures only where both releases renew alike.
- Use: a cost rate. Not a signal, not known in time by month.
