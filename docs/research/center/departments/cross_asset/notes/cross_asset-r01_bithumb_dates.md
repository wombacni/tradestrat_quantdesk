# cross_asset-r01: how often a coin's first won market at Bithumb came after 30 days of Binance perpetual (29 Dec 2026)

Status: DONE. Dates only. No price, return or median after a listing was computed or stored.
Code: `scripts/research/center/cross_asset/bithumb_dates.py` (`load` once, `count --list` for every case).
Data: `ext/ca_listing_dates/dates.parquet` (1,403 rows) and `provenance.jsonl` (15 requests).

## Answer
**At least 117 separate cases** (coin and day, 103 distinct days) with the perpetual at least 30 days old, 2020 to 2026.
**At least 99 of them** had no first won market at Upbit within 7 days either side (89 days); 102 if Upbit is taken from the
store's daily bars only, as the request said. These are lower bounds: **September 2021 to May 2024 is missing altogether.**
So the card's "fewer than 100 at Bithumb" is not met (117 seen); the stricter number without Upbit's cases sits on 100 before
the missing 33 months are added. To the end of 2024 alone there are only 35 non-Upbit cases; 64 are from 2025 and 2026.

| year of the Bithumb notice | perp >= 30 days | younger | none or later | of the >= 30: not at Upbit +-7 d | covered |
|---|---|---|---|---|---|
| 2020 | 3 | 0 | 30 | 3 | all year |
| 2021 | 9 | 0 | 21 | 9 | to 24 August |
| 2022 | - | - | - | - | **nothing** |
| 2023 | - | - | - | - | **nothing** |
| 2024 | 23 | 12 | 18 | 23 | from 28 May |
| 2025 | 43 | 65 | 36 | 34 | all year |
| 2026 | 39 | 18 | 45 | 30 | to 24 December |
| total | 117 | 95 | 150 | 99 | |

- Distinct days of the 117: 3, 8, -, -, 17, 41, 34. Of the 99: 89 days.
- Of the 99: to 31 December 2024 35, in 2025 and 2026 64, after 15 June 2026 24.
- Stricter still (no earlier Bithumb notice about the coin at all, so no market moved from BTC to won): 110 cases, 92 without Upbit's.

## May Bithumb be read? No
- `www.bithumb.com/robots.txt` and `apidocs.bithumb.com/robots.txt` (read 29 Dec 2026) do not bar programs. The developer pages
  read (rate limit 150 a second, overview, FAQ) carry no terms of use.
- Service terms (version applying from 19 July 2024, `feed-content.bithumb.com/cms/ceebe340-...pdf`, read in full 29 Dec 2026):
  article 14 (2) 7 restricts members for "회사의 승인 없는 자동화수단(스크립트, 에이전트, 크롤링 등) 사용 등 기타 부정한
  방법으로 회사의 시스템에 과부하" (unapproved automated means ... overloading the system); article 14 (2) 3 for using service
  information "회사의 동의 없이 영리목적으로 이용하거나, 복제 또는 유통" (without consent for profit, or **copying** or passing on).
  Article 11 (2): rights in the services belong to the company. No permission to store was found anywhere. These are members'
  terms; a newer version was not looked for after the refusal.
- `feed.bithumb.com/notice/1644920` answered **403** on 29 Dec 2026. Bithumb is finished: no address of it was asked after that.
- So: no market list, no daily bar, no notice from Bithumb. The `official_url` column holds addresses as the collections give
  them; do not open them.

## Data sheet: `ext/ca_listing_dates`
**Verdict: limits. Good for counting and for dates of 2020 to August 2021 and late May 2024 to 2026; do not use as a complete
list of Bithumb listings, nor for September 2021 to May 2024, nor for anything that needs the minute of the first trade.**

Sources (all read 29 Dec 2026, one connection, 4 s apart, client name `research-client`):

| source | used for | licence and terms | rows of Bithumb |
|---|---|---|---|
| TickListing, `ticklisting.com/api/v1/announcements` (keyless) | main list, Bithumb and Upbit | site: "Free for your own work and research, not for commercial use" (price-data page); CC BY 4.0 per its Kaggle page (search snippet, not opened); terms of 26 Dec 2026 bar reselling signals and copying "the service", nothing on storing; robots.txt allows this path by name | nearly all |
| newcoinlistings.com (pianist161 GitHub) | check | CC BY 4.0 (LICENSE.md) | 10 |
| cryptomarkets-cc, two repositories | check | MIT | 9 and 11 |
| web3coverage open data | check | CC BY 4.0 | 63 |

Columns kept: venue, coin, quote, first_day_utc, first_day_kst, notice_time_utc, time_basis, kind, source, official_url,
title. Price columns of the source files were never parsed (`usecols`); no raw file was written.

**When each value was known.** The day is that of Bithumb's notice, not of a first daily bar. Press for the cases checked has
trading the same day (30 minutes to a few hours later). `time_basis` says whether the time was detected live (2024 on) or taken
from a first report (2020, 2021). Only 2 rows fall on another day in Korea than in UTC. How Bithumb dates its own daily bar
(Korean midnight = 15:00 UTC or not) was **not established**: no bar was loaded.

**Vanished names.** Dates come from notices, not from today's market list, so ended markets are in it for the covered months.

**Matching the perpetual.** First day with a trade in the Binance daily files (time and trade count read, no price). A stretch
ends after a week without trades. Symbol first; `1000X` names only if no plain one exists; renames by a short alias table.

Checks (protocol section 7; price checks do not apply):
- Duplicates: 4 rows share venue, coin, day, kind and source (two notices on one day); the count takes one per coin.
- Gaps: **no Bithumb notice from 25 August 2021 to 27 May 2024.** Press: 426 new listings at Bithumb from 2022 to 18 Aug 2026,
  repeats counted (Herald Business, 31 Aug 2026, biz.heraldcorp.com/article/10856952); the list has 259 listing rows there.
- Published figure rebuilt: 4Pillars counts 144 won listings at Bithumb in 2025 (excerpt); the list has 146 coins. Good.
- Time zone: UTC stored, Korean date beside it.
- Second source, by hand (press through web search, no Bithumb page), notice day against the press's day:

| coin | list | press | difference |
|---|---|---|---|
| ALGO | 2020-07-30 | fintechtimes (won market not stated) | 0 |
| ATOM | 2020-11-26 | dailian, a coin data site | 0 |
| REN, CELR | 2021-06-03 | bloomingbit 9788 (moved from BTC to won) | 0 |
| RSR | 2021-06-22 | tokenpost 64368, bloomingbit 10502 | 0 |
| BAL | 2021-06-24 | bloomingbit 10606 (day given, year not shown) | 0 |
| POLYX | 2024-07-11 | bloomingbit 71405 | 0 |
| TON | 2024-11-21 | blockmedia 786967 | 0 |
| FIL | 2025-01-06 | blockmedia 837807 | 0 |
| ENA | 2025-02-25 | techm 136131, blockmedia (one outlet says the 24th) | 0 |
| LIT | 2026-02-16 | English press (year not printed) | 0 |
| MEGA | 2026-04-30 | ittimes 84585 | 0 |

  GRT (2021-02-25) and KSM (2021-05-25): no press item found. Against the other collections: 93 shared entries, all 0 days apart,
  but they read the same notices and are not independent.

**Relisting, re-denomination, moves.**
- One false first found and removed: ACE, dated 11 Dec 2026 by web3coverage alone; Bithumb has traded it since 18 Dec 2023
  (etnews 23 Nov 2026), the December entry is the restart after a halt. The gap lets such cases in: a coin first listed inside
  it and announced again later looks new. Only this one rested on a single small source.
- Moved from BTC to won: 20 coins seen (BTC notice, later won notice), 7 of them among the 117; "won pair added" titles: 5 notices.
- Restart of trading named in a title: 1 (QKC, 2025-01-23). Re-denomination: none seen.
- Quote not stated in 51 listing rows from 2020 (35 of them in 2020): counted as won. ALGO and ONT of 2020 are the weak ones.

**Doubtful matches, by name.** LIT (Litentry's symbol, now Lighter: matched to the new perpetual from 23 Dec 2025); BOB (Build
on Bitcoin, not `1000000BOB`: matched to `BOB`, young); LUNA (old and new chain; no case among the 117); BEAM = `BEAMX` and
RON = `RONIN` (taken as the same coin); NEIRO (two tokens carry the name); tickers of one or two letters (Q, IN, ON, BR, US, UB,
AT, CC) matched by symbol only; ALGO, ONT, ATOM of 2020 (quote not stated).

**Upbit.** `upbit_daily_full` starts January 2021 and holds living markets only, so an Upbit arrival of a coin since delisted
there, or of 2020, is not seen. Adding Upbit's notices from TickListing removes 3 more cases (102 to 99). Upbit's own notices
in the list are thin before 2025.

## What is missing
- 33 months of notices, the years with the fewest new coins but not none. A rough guess, not a count: of about 170 listings
  the press figure has and the list lacks, a third to a half had a perpetual 30 days old, so **perhaps 50 to 80 more cases**.
- Delisted markets: whether Bithumb's interface still answers for them was not tested (closed to us); a third party writes that
  delisted markets return no candles (jhonnyisaacc, listing-pump-study, README). Coins that left: 134 ended listings at Bithumb
  2022 to 18 Aug 2026 (Herald, all markets, not split by year); the list has 59 delisting rows in that window, 102 in all.
- Nothing free and licensed was found for the missing months. Not used because no licence: `jhonnyisaacc/listing-pump-study`,
  `jesuisjony/coins` (has a table of archived Bithumb notices), `Greenapple0/upbit-listing-feed`.

## For the head
- Coins of 2025 and 2026 carry 64 of the 99; without the written order for them there are 35 cases, under the card's own bar.
- Seen and left out: TickListing's price-data page prints medians of the price after listing posts (Upbit and Bithumb, first
  seconds to one hour), and some press summaries named a jump. None is written here or stored.

## Draft row for `docs/research/next-level/data/INDEX.md` (for the head to add)
| [ca_listing_dates](../../center/departments/cross_asset/notes/cross_asset-r01_bithumb_dates.md) | dates of exchange listing notices, Bithumb and Upbit | 2018 to 2026-12; Bithumb nothing 2021-09 to 2024-05 | limits: dates only, third-party lists, non-commercial | none; `scripts/research/center/cross_asset/bithumb_dates.py` |
