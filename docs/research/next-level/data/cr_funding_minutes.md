# cr_funding_minutes: minutes around large funding stamps, Binance USDT perpetuals

**Verdict (31 Dec 2026): good for the minutes around the stamps of 2021 to 2024 it was drawn for. January to March 2021 lacks much of the premium index. Best prices only May 2023 to March 2024.**

Request `docs/research/center/data_requests/cr_funding_minutes.yaml`. Used by `crypto-r09`. Store: `data/store/ext/cr_funding_minutes/` (`raw/`, `quotes/`, `ledger.jsonl`), 1.4 GB. In `scripts/research/center/crypto/`: list of files `r09_draw.py`,
loader `r09_load.py`, checks `r09_quality.py` ([output](../../center/departments/crypto/notes/crypto-r09_quality.txt)). Terms, origin and traps as in [crypto_archive](crypto_archive.md): private use, never in git, never on the site.

| What | Holds |
|---|---|
| Minute bars of the price | 13,832 coin-days (17 not in the archive), 19.9 million rows: stamps from 0.1% that can be traded, and a calm stamp of the same coin and hour |
| Premium index by the minute | 9,953 coin-days; 1,257 not in the archive, 1,238 of them January to March 2021 |
| Best prices | 71 coin-days of 60 stamps from 0.3% (59 negative), 42 contracts, 18 May 2023 to 27 March 2024; cut to 65 minutes before and 60 after, raw files not kept; 23.8 million rows |

- **Checks:** checksum of every file. No bar twice, none at zero or below, none with a high under its open or close. 96 days shorter than 1,440 minutes and 25,408 minutes without a trade; causes not looked at.
- **Second source:** put together to five minutes the bars equal the store's in 3,968,644 of 3,969,006 (open, high, low, close, dollars); the 362 others were not looked into. Best prices: never crossed, longest hole 24 seconds; the last trade of the store's bars lies within the spread and 1 bp of them in 93%, over 5 bp off in 0.3%.
- **Published number reproduced:** the paid funding rate, rebuilt from the premium index: middle difference 0.1 to 0.3 bp for contracts paid every 4 or 8 hours. The formula without hours/8 is the one that was paid until the end of 2024.
- **When known:** a bar when it ends. **Lock:** premium bars after a stamp show the price; `r09_known.py` drops them on reading.
- **A drawn set, by what was PAID:** the days were chosen by the paid rate and the dollars of the last five minutes, both known only at the stamp. Of 2,437 stamps paid at -0.3% or lower and active 20 minutes ahead 42 have no premium index here. A test needs these days added first.
- **What has been read:** price moves over large stamps of 2021 to 2023 (the one look of `crypto-r09`); of 2024 only scatter without a sign.
- **Supplement of 31 December 2026:** 37 files more (`r09_draw2.py`; two missing days of ROSE and HNT). 52 stamps from -0.2% cannot be rebuilt: no premium index in the archive (2021) or first interval of a new contract.
- **Ended contracts:** in it, as far as the archive has funding; missing are the first listings of ICP, TLM and BNX.
