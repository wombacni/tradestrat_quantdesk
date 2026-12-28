# Binance spot delisting notices: when each was announced

Collected by hand on 28 December 2026 for request `cr_delisting_notices` (department crypto). Table: `scripts/research/center/crypto/delisting_notices.csv`, one row per coin of `delisting_list.csv` (the pairs that ended in `ext/crypto_archive`).
Facts only: day or hour of the notice, coins, end of spot trading, end of Binance's perpetual. No prices. **Verdict: limits. Good for "was it announced before day D" with a day of slack; not for intraday entry, and not before the 2025/26 rows used in a test have been read page by page.**

## Columns

`notice_utc` is a date (`notice_precision = day`) or a time (`hour`). A time is when crypto.news published its report, so an **upper bound**; no time is Binance's own stamp. `kind`: delisting, renamed_or_swapped, merged, other, missing. `perp_notice_utc` is filled only where a report tied the perpetual's end to a notice.
Empty `perp_settle_utc` means **not found**, not "the perpetual stayed open". `spot_last_utc` without a time comes from the archive list.

Use a day-precision row from the next day only. Binance writes times in UTC; several reports give 06:00 or 11:00 local for a 03:00 UTC end.

## Sources and terms (robots.txt and terms read 28 December 2026)

**Opened and should not have been by the head's rule: crypto.news.** robots.txt closes only admin and search paths, but its terms say that accessing the site means agreeing to them, and use that counts as consent needs the owner first. 13 content pages were opened before that rule was applied: the delisting tag page and the reports on the notices of 2023-02-20, 2024-02-06, 2024-09-30, 2024-10-23, 2024-11-26, 2024-12-24, 2025-02-17, 2025-04-08, 2025-04-24, 2026-06-12 (TON), 2026-08-03 and 2026-10-14. Only dates, times, coin names and end dates were noted. Rows from those pages carry the address without `search result:` (or "address left out"). **No further page is to be opened there, nor on any site with such a clause, unless the owner allows it.** Terms pages (not content) were also read at decrypt, cointelegraph, The Block, cryptopotato and ambcrypto.

Everything else is marked `search result: <URL>`: what the web search tool showed. Those pages were not opened, binance.com ones included.

| Left out from direct reading | Reason |
|---|---|
| binance.com | not opened at all (request) |
| beincrypto, coingape, u.today, cryptotimes | terms page answered 403 |
| decrypt, cointelegraph, The Block | terms forbid automated collection (The Block also AI processing outside its MCP server) |
| blockchain.news, cryptobriefing | robots.txt disallows Anthropic's crawler names |
| invezz, finbold, news.bitcoin.com, fxstreet, panewslab, phemex | terms not found |
| cryptopotato, ambcrypto | terms read (ban on reuse; silent); not needed |
| odaily, chaincatcher, techflowpost | robots.txt read, terms not read |
| Telegram and its mirrors | not opened |

## Coverage

| Year the spot pair ended | Coins | Found | Missing | with a perpetual: coins / found |
|---|---|---|---|---|
| 2020 | 7 | 0 | 7 | 1 / 0 |
| 2021 | 3 | 0 | 3 | 1 / 0 |
| 2022 | 24 | 18 | 6 | 7 / 6 |
| 2023 | 15 | 11 | 4 | 4 / 4 |
| 2024 | 37 | 36 | 1 | 18 / 18 |
| 2025 | 51 | 49 | 2 | 32 / 30 |
| 2026 | 53 | 52 | 1 | 42 / 42 |
| all | 190 | 166 | 24 | 105 / 100 |

- Found: 138 delisting, 20 renamed or swapped, 7 merged, 1 other (BETH).
- 2025/26: 18 delisting notices and 12 single-coin rename or merger notices.
- Precision: 45 rows to a publication time, 121 to the day, none to a Binance stamp.
- Perpetual end dated for 52 rows; 33 tied to the same notice as the spot end. SXP: perpetual closed by an earlier notice (conflicting reports). ALPHA, BAKE, HIFI: closed after the spot end.
- Missing with a perpetual: LEND, BZRX, BTT, DAR, MKR. Several missing rows are known swaps whose announcement day was not found (see `note`).

## Conflicts and traps

- MKR: the only dated report (18 July 2025) does not fit margin steps dated 29 August; left missing.
- Pair-removal notices (BTCST, TRIBE, GTO, SRM, ANC, MIR, TORN, HNT) are not token delisting notices; some were followed by a second notice for the last pair.
- Coins named in these notices but absent from the list: VAI, IDRT, QLC, SNM. The December 2026 batch (GLMR, GNS, HEI, MOVR, end 22 December) is not in the list either. Other batches were not checked coin by coin against the notice's full text.
- GFT: the archive ends a week before the announced end.
- "Perpetual files to 2026-12" in the list does not mean the contract was still trading.

## How it was checked

- Every dated row has the notice before the spot end.
- End of spot trading against the archive: months agree for all 2025/26 rows found; days agree within one day except GFT.
- Lead time, notice to spot end: median 14 days, 3 to 41. Longest BETH (41), shortest GTO and SRM (3). Delisting batches of 2025/26: 7 to 14.
- **Not done:** the two addresses of a row were not each opened. The date comes from the search tool's summary of several results, so "two independent reports" is not proven for search-result rows. RGT has one address; FRONT's two are both Binance's. A few second addresses are another exchange and confirm the event, not Binance's day (COCOS, STG).
- Weak dates, one secondary report: STPT, LOKA, ANC/MIR/TORN, AGIX/OCEAN, KEEP/NU (may be a day earlier than shown).
- No value was compared with Binance's own page (not allowed).

## Day check of the 18 delisting notices of 2025/26 (search tool only, no page opened)

Column `day_check` (88 coins): **agrees** = two publishers' reports visibly name the day (15 notices, 78 coins); **one report only** = the day appears, no other day does, but two publishers could not be told apart (2025-12-03, 2026-04-17, 2026-06-05; 10 coins). No day was found wrong. 2025-10-29: one translated report implies 28 October; the later day is kept. The judgement rests on the search tool's summaries, not on pages read.

All 18 announced the end of the coins' spot trading in all pairs, not only a vote, a tag or single pairs. The April 2025 notice (BADGER and 13 others) states the result of a vote plus review.

`note` carries `earlier public hint: <date>`: the earliest monitoring tag found for the coin (tagged coins could also be put to a vote; second ballot 2025-04-10). Found for 81 of the 88; none found for AMB, BETA, CREAM, ELF, LINA, KDA, WAN, which is not proof that there was none. The search was not exhaustive, so an earlier tag may exist. **A test must allow for this: for most coins the risk was public weeks or months before the notice.**

## Draft row for the index (for the head)

| [coin_delistings](coin_delistings.md) | when Binance announced that a coin leaves spot; end of its perpetual where found | 190 ended pairs, 166 dated, 2022 to 2026 (none before) | limits: mostly day precision, dates from search summaries not read page by page, perpetual end dated in 52 rows only | none; `scripts/research/center/crypto/delisting_notices.csv` |
