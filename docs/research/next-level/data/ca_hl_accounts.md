# ca_hl_accounts: what every account on Hyperliquid holds, once a day

Loaded 29 December 2026 for request `ca_hl_accounts` (department cross_asset). Store: `data/store/ext/ca_hl_accounts/`: `holdings/<day>.parquet`, `checks.csv` (one line a day), `provenance.jsonl` (file, size, SHA-256, rows). Code: `scripts/research/center/cross_asset/hl_holdings.py`; the proof `hl_step1_check.py`.

**Verdict: good as a record of who held what at midnight UTC. UNREAD AND LOCKED: every day lies in 2025 or 2026; no price is joined and no gain computed before the head of research orders it in writing.**

| | |
|---|---|
| Source | hourly table `funding_payments` in Amazon's open bucket "AWS Public Blockchain Data", kept by Amazon from the exchange's own node; no account, no key |
| Terms (read 29 December 2026) | registry page: "No AWS account required", no restriction stated; no licence named for these tables. **So nothing of them is published or passed on: no row, no table by account, no chart of single accounts, only finished statistics over many** |
| Rows | one an account and market: `time`, `coin` (a colon in the name marks markets on shares, goods and currencies set up by others), `account` (a number), `size` (coins; above zero long, below zero short), `funding_rate` of that hour, `own_vault` (four addresses of the exchange's own vault, from memory) |
| Accounts | a number by keyed hash; addresses are written nowhere. The key lies in `~/.config/quantdesk/ca_hl_accounts.key`, outside store and repository. **Without it later days cannot get the same numbers: it belongs in the owner's own backup** |
| Known when | the file of an hour appears 1 to 2 hours later, by the bucket's own list |
| Span | 28 September 2025 to 28 December 2026, 457 days without a gap, one file a day, picture taken within 0.3 seconds after 00:00 UTC. 27 September 2025 has no midnight file (the table begins later that day). 5.29 GB read, 1.08 GB kept |
| Dead accounts and markets | in, whatever became of them |

## Why it is a full picture

Tested at 08:00 on 15 December 2025, 15 June and 15 November 2026 ([output](../../center/departments/cross_asset/notes/cross_asset-r02_hl_proof.txt)):

1. Longs equal shorts in all 214, 316 and 347 markets, to the last digit.
2. Both sides added equal the open interest stated by the exchange in all 179 coins (15 November only).
3. The position before an account's first fill after the picture equals the picture in 99.96, 99.93 and 99.90% of 20,202, 39,431 and 41,799 account-markets.

Every day of the store has been put to the first test: **457 of 457 pass** (largest gap 4 parts in 10^16), no double rows, no empty sizes. [Output](../../center/departments/cross_asset/notes/cross_asset-r02_hl_daily.txt).
On 11 October 2025, the day after the crash, 140,208 rows instead of the usual 190,000 to 215,000: accounts closed out, not a fault, since longs equal shorts there too. It is the only day on which the number of rows moves by more than a tenth.
200 coins in all, 23 of them gone by the end; 307 other markets. Accounts at midnight: 69,000 in October 2025, 129,000 in December 2026, 146,532 at most

## Gaps and traps

- **A market whose funding is exactly zero in that hour has no row at all.** Seen in euro, pound and yen markets and small share markets; no coin among them in the three tests. A market that is missing on one day is not a market without holders: eight markets on goods and currencies are missing on 52 single days between two days on which they are there. **No coin is.**
- **A daily picture does not see what is opened and closed between two midnights.** Measured against the pictures of 08:00 on six days: 1.9 to 3.1% of the holdings there stand in neither midnight picture, but only 0.0 to 0.2% of the money in the middle coin; 92 to 95% (98 to 99% of the money) had stood on the same side at midnight before. 85 to 91% of midnight holdings are still there a day later, 61 to 71% with unchanged size. So the picture is nearly complete for holdings; it says nothing about how often somebody trades within the day, and a gain made that way is not seen. Within a single hour 4 to 7% of the traded money belongs to positions that are flat before and after.
- Isolated and cross holdings are both in and cannot be told apart. Vaults other than the exchange's own, market makers and several addresses of one person cannot be told either.
- The ten largest accounts hold 60 to 64% of the money in the middle coin (three days of step 1): weighed by money the table shows a few accounts.
- Sizes are in coins. Coins whose name begins with k count thousands.
- Order within the file: coin, account. The number of an account says nothing.

- No second party was asked for the same days: the raw node files in the same bucket would be one. The equality with the open interest is the strongest check there is.

## Not loaded

Fills (since 25 May 2025), funding and transfers by account, market state by minute (since May 2023), order book (since April 2023): same bucket, each needs the head's word. Later days: raise `LAST` in the program, run `load`, then `check`.
