# MDAX and SDAX single stocks: is there usable free data?

24 December 2026. Sample checks only, nothing bulk-downloaded or added to the store. **[M]** measured here,
**[S]** stated by a page opened, **[J]** judgement.

## Verdict

| requirement | verdict |
|---|---|
| Membership as of date | **Good.** STOXX PDF, MDAX from 1994, SDAX from 1999, names only **[M]** |
| Prices, still listed | **Good** from about 2000 **[M]** |
| Prices, taken over or insolvent | **Fails.** Almost none **[M]** |
| Dividends, splits, volume | Adequate where a series exists **[M]** |
| Spreads | One old study only **[S]** |

**[J]** This gives a survivor panel; do not treat a full download as a test basis.

## Membership

[STOXX "Historical Index Compositions"](https://www.stoxx.com/document/Indices/Common/Indexguide/Historical_Index_Compositions.pdf):
59 pages, dated 21 December 2026, downloads without login **[M]**. It holds initial lists, then effective date,
announcement date, deletions and additions. No ISINs or tickers. Its cells are drawn as rectangles, so
`pypdf` extracts the tables reliably **[M]**.

| index | from | change dates | deletions / additions | size rebuilt from the changes |
|---|---|---|---|---|
| MDAX | April 1994 | 137 | 272 / 251 | 70, 50, 60, 50 phases: each 0 or 1 short |
| SDAX | June 1999 | 174 | 415 / 422 | 50 and 70 exact to 2023, 69 from 2024 |
| TecDAX | March 2003 | 75 | 101 / 101 | 30 in every year |
| DAX | 1987 | 53 | 59 / 68 | my parser missed 10 initial names |

Unequal totals are mostly index resizings. Changes per year **[M]**: MDAX 2 to
28 (usually 4 to 12), SDAX 3 to 42 (usually 7 to 20). **[J]** Plausible.
[German Wikipedia's MDAX history](https://de.wikipedia.org/wiki/MDAX/Zusammensetzungshistorie) starts September
1994, no ISINs **[S]**; it has the same number of MDAX change dates as STOXX in 2003, 2010 and 2019 (3, 3, 6)
**[M]**. SDAX not cross-checked.

**Catch:** spellings differ. Naive name matching leaves 5 to 17 extra names at a year-end **[M]**.
A hand alias table is needed.

## Prices

Source tried: Yahoo chart endpoint, plain request with a generic agent. Sample: 40 names drawn at random (fixed
seed) from 350 former-member names, plus 14 known insolvent members added on purpose. Categories and tickers are
my own assignment **[J]**, so a miss can be a wrong ticker.

| category | tried | full history found |
|---|---|---|
| still listed | 17 | **16** (one only on Hamburg) |
| taken over or merged (random) | 19 | **0** (Douglas: only the 2024 relisting) |
| insolvent (random) | 4 | **0** |
| insolvent (added) | 14 | **1** (Arcandor, `.HM`/`.DU`) |

Six more takeovers (Kuka, Wincor, Software AG, Osram, Demag, Tognum): 0 of 6 on `.DE` **[M]**. Some
symbols belong to another company today (`ROW`, `BVU`, `S4A.F`): check every name.

- First year: `.DE` series start 1998 to 2000, or at listing **[M]**.
- Coverage of members at a year-end, rough extrapolation **[J]**: MDAX about 85% (2005, 2010), 90% (2015); SDAX
  about 65% (2005), 70% (2010), 80% (2015).
- Arcandor continues as a cent quote to 2026: a test must end dead names itself.

Other routes: Stooq's robots.txt disallows all agents, not used **[M]**. [EODHD free](https://eodhd.com/pricing):
20 calls a day, 1 year of history **[S]**, useless here. A search found no free set with dead names (Zenodo, Dataverse). Ariva was not tested.

## Quality (15 listed names, 2008 onward)

- Missing days against a majority-vote calendar: 0 of 63,909; 65 bars on non-trading days **[M]**.
- Gaps are filled: 2,204 zero-volume bars, 1,052 of them in `ACWN.DE` **[M]**.
- Moves over 25% in a day: 7 (Berentzen, Global Fashion), none reversed next day; causes not checked.
- Splits (Merck, Brenntag, Leifheit, Stratec) show no price jump; 4 of 4 dividend factors match (one 0.04%
  off). `close` is split-adjusted, `adjclose` also dividend-adjusted; traded prices must be rebuilt.
- Against [Stratec's own page](https://www.stratec.com/investors/stock-information) (Xetra), 2020 to 2025:
  close, high and low agree on **18 of 18**. The only independent check, short of 50 stock-days.
- Xetra against Frankfurt (same vendor, so not independent), five names, about 9,400 days: median difference
  0.35 to 0.8%, within 2% on 87 to 94% of days, maximum 16%. Thin names depend on the venue.

## Liquidity and spreads

Volume is present. Median daily turnover since 2024 ran from EUR 600 (`ACWN`) to EUR 37m (Merck)
**[M]**, so a turnover filter is possible.
[Klar and van den Bongard](https://www.efmaefm.org/0EFMAMEETINGS/EFMA%20ANNUAL%20MEETINGS/2008-Athens/papers/Klar.pdf),
110 stocks, April 2003 to December 2006 **[S]**: quoted **half** spread MDAX 0.19%, SDAX 0.60%; effective half
0.12% and 0.44%. **[J]** An old, high-side guide.
[Deutsche Börse's XLM page](https://cashmarket.deutsche-boerse.com/cash-en/trading/Equities/top-liquids-xlm)
shows only ten large shares.

## Terms

STOXX: none found in the PDF, terms page refused (403). Yahoo: no licence, personal research only (the desk's
earlier note). Wikipedia: CC BY-SA. EODHD, Ariva: not read. Stooq: automated access disallowed.

## Recommended route and size

1. Membership: parse the STOXX PDF, build the alias table. Needed for any source.
2. Prices: wait for Bloomberg for dead names. If a survivor panel is wanted meanwhile: Yahoo `.DE`, then `.HM`
   and `.DU`. About 540 name strings, about 2,000 requests, about 1 hour of download at 1.5 s, about 400 MB raw
   **[J]**, plus a few hours of symbol checking.
3. Missing even then: most taken-over and insolvent companies, ISINs, an independent price check, spreads after
   2006. **[J]** The bias hides collapses and also takeover premiums, so its net
   sign for momentum is unknown.

## State on 24 Dec, before the restart

The owner asked for better routes for dead names and for the data in the archive. Stopped part way.

- **Dead names, no new source yet [M]:** Yahoo search by ISIN found 0 of 5 (3 of 3 live controls). onvista,
  Tradegate and the Hamburg group forbid automated reading in their terms; Ariva history needs a login;
  finanzen.net and Boerse Stuttgart answer 403; Wayback held single pages only and went offline; Zenodo and
  Hugging Face showed nothing. Untried: OpenFIGI, Deutsche Boerse instrument archives, London and OTC lines.
- **Archive [M]:** `data/store/ext/de_midcaps/` holds the STOXX PDF, parsed membership changes and 61 price
  series. Of 540 company entries 50 have a series, 30 have none, 460 are not asked yet. Series are not yet
  verified against company names.
- **Not done:** ISIN matching, exits table, coverage figures, quality checks, data sheet.
- **Resume:** `ext/de_midcaps/STATE.md` (order of work); `scripts/data/de_midcaps.py status`, then `download`.
