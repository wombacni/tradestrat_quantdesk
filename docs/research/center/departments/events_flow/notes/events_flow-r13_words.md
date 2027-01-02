# events_flow-r13: looks 1 to 3 in words, for a second person

Written for the recount. **No figure of a result stands here.** Who recounts reads this page and the data, builds with own code, writes his five figures down, and only then opens anything else of the round.

## Prices
- Only door: `bars(name, year)` in `scripts/research/center/momentum/r12_bars.py` (load it by path). One-minute bid bars, UTC, stamped with the END of the minute. It gives learning years only (2000, 02, 04, 07, 09, 11, 13, 14, 16, 18, 21) and refuses the rest. Never go round it.
- **Mark** at a moment that is a multiple of five minutes: the natural logarithm of the last close at or before it, no mark if that close is older than ten minutes. Marks are laid within each year's file, from its first to its last bar.
- **Eight markets.** Currencies, all turned so that up means the foreign currency rises against the dollar: EURUSD; USDCHF with the sign changed; AUDUSD = AUDJPY less USDJPY; USDCAD = USDJPY less CADJPY, with the sign changed (marks of both legs needed). Indices: JPXJPY, AUXAUD, ETXEUR. Oil: BCOUSD. NSXUSD is read only as a relative of the indices. The yen is no market and no relative.

## The day
- All clock times are New York. **Evening** of a weekday = mark at 15:40. Weekdays without one are left out.
- **Move** of a day = its evening less the evening before it on the list. If more than four calendar days lie between them, or there is none before, there is no move, and everything that looks back begins anew there ("run").
- **Usual day** = mean size of the last 60 moves of the run before this day, this day not counted; 40 at least.
- **Large** = size of the move more than twice the usual day. S = its sign, M its size.

## Six words for each large day (+1, 0, -1)
"Within the day" = marks every five minutes from the evening before to the evening; where a mark is missing the last one before it counts as the level.
- **burst:** the largest rise in direction S over 30 minutes, among the 30-minute stretches whose seven marks all exist, is 0.4 M or more: +1, else -1.
- **news:** -1 if the move in direction S made in the hours after releases is 0.25 M or more, else 0. Releases: `ext/calendars/clean/events.parquet`, kinds CPI, EMPLOYMENT, PPI, RETAIL_SALES, PCE, GDP_ADVANCE, GDP_SECOND, GDP_THIRD, FOMC_SCHEDULED, FOMC_MINUTES, FOMC_PRESSCONF, ECB_DECISION at `release_ts`, and 45 minutes after each ECB_DECISION; for oil also every Wednesday 10:30 (if the day is a Wednesday). Only releases strictly between the two evenings; the hour = the five-minute steps that end after the release and not later than an hour after it; overlapping hours count once.
- **late:** the move in direction S from the level at 12:30 to the evening is 0.15 M or more: +1, else -1.
- **alone:** relatives = the other currencies of the four, or for an index the other two and NSXUSD. Each relative's move of the same day over its own usual day; mean of those that have one, times S, over (M / own usual day). Below 0.5: +1, else -1. Fewer than two relatives with a figure, or oil: 0.
- **with:** evening before the day less the evening twenty list days earlier still, over (1.25 x usual day x square root of 20), times S. 1.4 or more: +1, -1.4 or less: -1, else 0; also 0 if the day is among the first 21 evenings of its run.
- **fear:** last close of VIX before the day (`ext/cboe_indices/clean/indices.parquet`; nothing of 2022 or later may be read) above the mean of the 250 closes that end with it: +1, else -1.

## What follows
- **Fill** = mark at 15:50 of the large day. **Exits:** the next weekday 3:00 (morning), the next weekday 15:50 (evening), the third weekday after 15:50 (third). None if fill or exit has no mark or the exit lies in another calendar year.
- **Back** = -S x (exit less fill) / usual day, cut at -5 and +5. Above zero the price came back.

## The five figures, and nothing else
1. Evening: mean of `back` over the cases of each date, then the mean over dates.
2. Morning, the same. 3. Third, the same.
4. **The set,** exit evening, cases that have it. Take from `back` the mean of its group (currencies, indices, oil), and from each word the mean of its group. For each word: slope = sum(word x back) / sum(word x word); error = square root of the sum over dates of (sum over the date's cases of word x (back - slope x word)) squared, over sum(word x word); ratio = slope / error. Figure 4 = mean of the six ratios.
5. **Its place:** 1,000 worthless worlds: the group-freed `back` of all cases of a calendar week (Monday to Sunday) gets one sign by lot, +1 or -1; figure 4 anew. Place = worlds in 100 that lie below the true figure 4.

**Do not compute, print or look at:** any return by market, group, year, side, trace, size or single case, the ratio of a single word, any other exit. Counts (large days, dates, how often a word falls) may be printed.
