# masters-r13: the rule in words, for a second person

Written for the recount. **No figure of a result stands here.** Who recounts reads this page, the data and the list of halves, builds with own code, writes his figures down, and only then opens anything else of the round.

## Data and days
- Forms: `ext/sec_insider_trading/raw/data/transactions/knowledge_year=*/`, 2006 to 2021 only. Lines of officers or directors. First version of each `logical_transaction_id` by `accepted_at`. Time of knowing = `accepted_at` in New York time. Person = `insider_cik`; where it is empty (joint filings) the first owner in `owners` who is an officer or director. Lines whose trade date is missing, before 1995 or after the filing are dropped.
- Prices: `ext/sharadar/clean/stocks.parquet`, domestic common stock of `tickers.parquet`, company number from the link in `secfilings`. Dollars = `close` x `volume`; returns from `closeadj`; price as traded `closeunadj`.
- **Decision day t** = third session of a month m; bought and sold at the close of the fourth session. Holding month m runs from that close to the same close of month m+1.
- **Above the line** on t: median dollars of the last 63 sessions over 1 million, price as traded 5 dollars or more, a year of prices. One share a company, the most traded.
- **Halves:** `scripts/research/center/masters/r13_halves.csv`. Only returns of holding months in a half year marked `learning` may be computed. The last holding month is November 2021.
- A share that ends inside a holding month earns its last price; less all of it after a bankruptcy on file, less 55% when thrown out by the exchange, less 30% if it had halved in the month and no reason is on file (`actions.parquet`, 10 days before to 30 after). Afterwards it is out.

## The nine signs, by person, company and month of decision
A form counts in the first month whose evening t is not before it was accepted. Lines count if filed within ten business days of the trade, gifts three to sixty. "Habit of n years" = he traded here in the same calendar month of each of the n years before, all on file by then.

| Sign | Way | Rule |
|---|---|---|
| buy | + | code P, 10,000 dollars or more in the month, each line's price within 20% of that day's price as traded, footnote without 10b5, no habit of three years (purchase or sale) |
| silent | + | habit of two years of sales (code S) in the calendar month before t, no sale in that month this year on file by t, some form of his accepted after the tenth of the month that followed last year's sale, last known holding above zero |
| kept | + | options exercised (derivative line, code M or X, strike above zero) with more than 365 days to run, strike times number 10,000 dollars or more a day of exercise, and no line of his of code S, F, D or G disposing of shares from that day to ten days after; known on the later of day 14 and the filing |
| free_sale | - | code S, no plan, no word of tax or withholding in the footnote, no habit of three years, not within ten days after an exercise; 100,000 dollars or more in the month and at least a fifth of shares sold plus all he still holds (last count of each of his pots, added up) |
| sold_early | - | exercise as above with more than six years to run, 90% or more of the number sold within ten days, no plan named in the sale |
| silent_buyer | - | as silent, with purchases (code P); no holding asked |
| gift | - | code G, shares disposed of, 100,000 dollars or more at the price on t, footnote without trust, family, spouse, children, partnership or estate plan unless it names a charity, foundation or donation |
| short_plan | - | code S with 10b5 in the footnote and a day of adoption in it, 0 to 59 days before the sale |
| quiet | - | company: no line of code P or S accepted in this or the five months before, but some form in this or the eleven before |

The habit's other branch, control of `silent`: the same two years, and a sale in the month on file by t.

## Like shares
Twenty companies of the same of twelve industry groups (`GROUPS` in `r13_ground.py` is a table and may be read), above the line on t, without the sign in this and the two months before. Nearest by the sum of squared differences in place (rank from 0 to 1 among all above the line) in: dollars traded, counted double before squaring; return from 252 to 21 sessions before t; from 126 sessions before to t; from 21 before to t; daily standard deviation over 252 sessions. Chosen on t, kept to the end of the holding.

## Single signs (looks 1 to 10)
Cases of month m (first month of the sign, not the two months after unless it is shown again) are held for holding months m, m+1, m+2. Lead of a tranche = mean over its companies of own return less the mean of its like shares; the month's lead = mean of the three tranches, a tranche under five companies left out. Lead a year = 12 x mean month, in the sign's direction, before cost. Error: of the mean month, with neighbours of one and two months weighted 2/3 and 1/3, none over the gaps between halves.

## The joint book
Score = good signs less bad signs, each counted once if anybody of the company showed it in m, m-1 or m-2. Bought: every company with a score above zero; sold: every one below; weight = size of the score; renewed every month and held one holding month. Like shares as above, among companies with a score of zero. Wanted, points a year: lead of the bought, how far the sold fall behind, both together.

**Freed:** the monthly figure of both sides, less its share in (a) the mean return of all companies above the line and (b) the mean of the fifth with the largest daily standard deviation less the mean of the fifth with the smallest; shares by least squares with a constant on the learning months; wanted is the mean of what is left (the constant) and its error.

**Price book:** every month as many companies with the same weights, in the order of place in the past year less place in the last month: the highest get the highest scores, the lowest the lowest. Like shares for this book, and once more for the joint book, by industry, dollars traded (double) and daily standard deviation only, among companies not in the book.
