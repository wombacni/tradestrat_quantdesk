# Closed-end fund discounts: decision note and terminal check

**DRAFT for the owner's approval, 22 Dec 2026. Nothing here has been run and nothing runs before approval.**
Reasons and sources: `EVIDENCE.md` in this folder. This is a research note, not investment advice.

## 1. Recommendation

**Park the line. No pre-registration now, no further data work, no paid data.**

- No free source gives a dead fund with both price and net asset value (NAV). The living-fund files in the
  store are survivors only and must not be used for any test.
- A US closed-end fund very likely needs an EU key information document, which US sponsors do not publish. No
  broker or regulator page names these funds, so this is unproven either way.
- Without a hedge the book is credit, duration or equity exposure with leverage, not the "uncorrelated,
  modest" part.
- It is not stopped, because the published effect was large. If half of it survives costs, 15 years of sound
  data would detect it with about 77% power (`EVIDENCE.md`, section 5).

## 2. Reopening condition (both gates, in this order)

**Gate 1, access. Owner, about 30 minutes, no terminal.** At the broker intended for live trading, open an
order preview for 100 shares of each of PDI, NEA, ADX, UTF and ETY (five large funds of different types, all
in `living.csv`). Send no order, open no account, accept no new terms.

- Pass: at least 4 of 5 previews are accepted for the retail account as it is.
- Fail: 2 or more are refused for a missing key information document. Then the US form is research-only at
  best. Professional-client status would lift the block and remove protections; I do not recommend it.

**Gate 2, data. One sitting at a Bloomberg terminal, about 2 hours.** Checklist in section 3.

The line reopens with a proposal for a pre-registration only if both gates pass. If Gate 2 fails, **stop** and
record the line as closed for lack of data.

## 3. Terminal check

**Every function and field name below is unverified.** They come from general knowledge; confirm each with
`FLDS` and `DES` and write down what the terminal really calls it.

Before the sitting (no terminal, describes data only): draw 40 funds from the 427 confirmed dead entries of
`cef_universe/gone.csv` with a fixed random seed, 30 with exit before 2017 and 10 after, and add 5 living funds.
Save the list with the seed. No substitutions afterwards.

| # | Step | Function or field (unverified) | Record | Pass | Fail |
|---|---|---|---|---|---|
| 1 | Find the dead funds | `SRCH` or `EQS`, closed-end funds, US, inactive included; search by name, not old ticker | found or not, identifier | 36 of 40 found | fewer than 32 |
| 2 | Daily NAV to the end | `BDH` `FUND_NET_ASSET_VAL` on the fund, or `PX_LAST` on its NAV ticker | first and last NAV date, last price date, gaps | 36 of 40 have daily NAV to within 10 trading days of the last price; 27 of the 30 older ones | fewer than 32 of 40 |
| 3 | Price to the end | `BDH` `PX_LAST` unadjusted, `PX_VOLUME` | last trading day | 38 of 40 | fewer than 34 |
| 4 | Exit type, date, terms | `CACS`, `DES` | liquidation, merger, open-ending or tender; cash or exchange ratio | type and date for 36 of 40 | fewer than 30: plan filings work, not a stop |
| 5 | Payouts with type | `BDS` `DVD_HIST_ALL` on 10 of the 40 | ex-date, amount, income or return of capital | 9 of 10 | record only |
| 6 | Whole-universe count | the step 1 screen, by year of listing | funds alive at the ends of 2005 and 2020 | at least 570 and 435 (90% of ICI's 633 and 483; the 2005 figure is from a search excerpt) | below 475 or 360 |
| 7 | Agreement with the store | NAV of the 5 living funds on 10 dates each | difference to the Yahoo NAV | 48 of 50 within 0.5% | fewer than 45 |
| 8 | Quotes | `PX_BID`, `PX_ASK` daily history | first year available | from 2008 or earlier | record only |
| 9 | Download limits | `WAPI` | daily and monthly limits | about 1,800 identifiers fit in two months | record only |

Reading the result:

- **Pass** on steps 1, 2, 3, 6 and 7: the data gate is met.
- **Fail** on step 1, 2 or 6: stop.
- **Between pass and fail** on step 1 or 2 (32 to 35 of 40): draw a second sample of 40 once, same rule, and
  judge the 80 together at 90%.
- What a pass means: 36 of 40 shows true coverage above about 79% with 95% confidence (my arithmetic). A set
  with 85% true coverage would pass about one time in four. The bulk pull must therefore confirm 90% on all 427
  names before any test is specified in detail.

## 4. What would be pre-registered if both gates pass

A sketch, not a frozen text. Details in `notes/literature.md`, section 6.

- **Claim.** Net of costs, the funds with the widest discounts relative to their peer group and their own
  past year beat the same peer group held in full.
- **Universe.** US-listed taxable bond and municipal funds, dead ones included, as known at each date. Equity
  funds as the replication set.
- **Signal and timing.** NAV through t-1, order for the close of t. Monthly, widest fifth, 20 to 30 positions.
- **Headline.** The version hedged with the peer basket, at measured spreads or at least 0.7% a round trip, and
  at double cost. The unhedged version is reported beside a blend of its asset indices at equal exposure and is
  named as asset exposure.
- **Periods.** Development 2005 to 2019, locked 2020 onwards. Discount levels of living funds have been
  described by year; no returns have been computed.
- **Falsifiers, in draft.** Hedged net Sharpe interval not above zero; locked period below half of development;
  result gone when funds that exited at NAV are removed; no positive result in equity funds.
- **Power line.** Smallest detectable hedged Sharpe on 15 years: 0.72. A true 0.3 would pass about one time in
  five; a "not significant" result would then say little.
- **Not included.** Tenders, rights offerings, activism, January.

## 5. Decisions for the owner

1. Accept the verdict: park, with the two gates as the only way back?
2. Run Gate 1 now? Which broker counts as "the intended live broker"? (Open decision 4 of `DECISION.md`.)
3. If Gate 1 fails: close the line, or keep it as research without a paper book?
4. Approve the terminal checklist and its thresholds as written, so they cannot be moved after the sitting?
5. Tiingo (30 USD a month, account needed, dead NAVs from 2017 only) falls under "no paid data". Confirm it
   stays closed.
6. Two specialist notes cite pages on sec.gov as read, against `DECISION.md` section 8. Strike the figures
   that rest only on them, or allow them?
7. London investment trusts: not proposed. Confirm no new line.
