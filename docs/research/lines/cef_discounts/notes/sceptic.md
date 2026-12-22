# Closed-end fund discounts: the case against

Sceptic's note for research line `cef_discounts`, 22 December 2026. No backtest run. Bracketed numbers are sources; "excerpt" means a search result only.

**Bottom line.** Spend no more than the two checks in section 7. A long-only sleeve is unlikely to be uncorrelated, probably cannot be tested with free data, may not be buyable from Germany, and could not pass the bar even if the edge were real at the expected size.

## 1. The desk's own result

`muni_cef_january` scored a Sharpe of 1.10 in development (2008-2019) and 0.48 [-0.67, 1.54] in 2020-2026. The hedged January gain fell from 3.13% to 0.61% [1].

- January 2009 (18.7%) is half the development total. Without it the development mean is about 1.7% (my arithmetic on the table in [1]). The faded effect was partly one crash rebound.
- **Where this objection is weak:** the decay is not proof of arbitrage. The two means differ by roughly 1.3 standard errors (my approximation from the published t values), on 12 and 7 Januaries.

Arbitrage pressure has grown, though. Proxy contests at US closed-end funds rose to 29 in 2020, the most since 2008, all from two activists [2]. The industry body, an interested party, reports falling fund numbers and that three activists held over half the market at end-2023 (excerpt) [3]. Activist attempts to open-end funds cut discounts to about half on average (1988-2003; excerpt) [4]. Activists can force the exit; a screen cannot. I found no study that measures crowding or post-publication decay of the discount signal itself.

## 2. It is probably not uncorrelated

A long-only discount book is long the fund's assets (equity, high yield, leveraged bonds) and long the discount. Both fall together in a sell-off.

- Average discount: **27.4%** in October 2008, the record; **21.6%** on 18 March 2020 [2]. Morningstar's figure went from 2.6% to 20.4% between 20 February and 18 March 2020 (excerpt) [5].
- PCEF, a passive fund of closed-end funds: worst three months **-23.0%** (market price, Q1 2020) [6]; 2022 NAV return **-18.4%** (excerpt, year mapping not confirmed) [7].
- 2022: the average fund was at -22.9% year to date by 30 September and discounts had widened from 5.6% to 7.5% in that quarter (excerpt) [8]. 

The desk's daily correlation of 0.08 with SPY [1] is for a sleeve that sits in T-bills outside January. A year-round book is **short liquidity**: it buys what others are forced to sell and loses while they keep selling. The fast 2020 rebound [2] favours a crisis-event version over a diversifier.

## 3. Do the specialists make money?

End dates and bases differ; read roughly.

| Vehicle | What it does | Return a year | Comparison |
|---|---|---|---|
| PCEF | passive basket of funds | 3.9% over 5 years, 6.5% since 2010 (market price, to Nov 2026) [6] | moderate allocation index 9.2%, S&P 500 11.5% over 5 years [6] |
| RNCOX (RiverNorth) | fund of funds, discount trading | 7.53% over 10 years to June 2025 [9] | Vanguard Balanced (about 60/40) 9.5% over 10 years to Dec 2025 [11] |
| MDCEX (Matisse) | discounted funds | about 10.2% over 10 years (excerpt) [10] | S&P 500 about 12.2% [10] |
| CEFS (Saba) | activist, 17.6% of assets pledged for borrowing, hedged | NAV 13.53% over 5 years, 11.23% since 2017, to Nov 2025 [12] | S&P 500 14.86% since 2017 [12]; Vanguard Balanced 7.75% over 5 years [11] |

**Be fair:** CEFS has clearly beaten a balanced fund, and FOF (Cohen & Steers) reports 9.75% over 5 years (excerpt) [13]. So "specialists do not beat 60/40" is false as a general claim. But the standout record belongs to a manager who can force the discount closed. PCEF, RNCOX and MDCEX trail their comparisons. All carry market beta, so none isolates a discount edge.

The best academic number, 14.9% a year for a simple discount sort (18.2% refined), is **long-short**, gross as far as the accessible page shows, ends in 2011 and predates publication [14]. The desk would hold only the long leg.

## 4. Data

- The store holds only live muni funds: at most about half of those listed in 2011. Of 58 dead funds listed, Yahoo serves no usable history for any [15].
- It has no net asset values; CEFConnect and Nuveen refused automated access [15].
- CRSP's survivor-bias-free fund database covers open-end funds [16]. An academic study using Bloomberg and Morningstar reports that dead closed-end funds get new identifiers, and found gaps and back-filling in NAV series (excerpt) [17].
- **Bias runs both ways.** Survivors miss the pay-off when a discounted fund was liquidated or merged at NAV (result understated). Survivors also drop the funds that activists targeted, and may keep wide-discount funds that later recovered simply because they lasted (overstated). The desk rules that the sign is unknown [15]. For this strategy the exits are events, so the gap matters.
- Other traps: stale NAVs make false discounts; rights offerings and return of capital distort price series.

**Independent bets.** Discounts move together: this is a central finding of the sentiment literature [18], and later work names co-movement as a driver of discounts [19]. With N funds and average correlation r, the effective number is N / (1 + (N-1) r). With 400 funds and an assumed r of 0.3 to 0.5 that is **2 to 3**. I found no published estimate of r, so measure it before believing any count.

## 5. Frictions and access

- **Spreads:** median 0.68% in the academic sample (1984-2011; excerpt) [20]. Three turns a year cost about 2% [20]. The authors say this cannot explain their long-short returns.
- **Volume:** the median national muni fund trades about 1.1m USD a day [15]. Enough for this account size; I expect spreads to widen in stress (not sourced).
- **Access from Germany:** EU retail clients generally cannot buy US funds without a key information document; German guides say brokers block US closed-end funds (blogs, excerpts; **not verified** with any broker) [21]. If true, the line cannot be traded at all.
- **Tax:** US withholding applies to distributions, with limited credit. Return of capital is generally taxable in Germany as a distribution (excerpt; treatment of US closed-end funds **not verified**) [22].
- **Hedging** by shorting an ETF was not verified at Alpaca [1].

## 6. Power

A Sharpe estimate has a t of about SR x sqrt(years). The chance of an interval above zero (t > 1.96) is about Phi(SR x sqrt(T) - 1.96).

| True Sharpe | Power with 20 years | Years for 80% power |
|---|---|---|
| 0.3 | 27% | 87 |
| 0.4 | 43% | 49 |
| 0.5 | 61% | 31 |

That is only criterion 2 of the bar [23], which also asks for:

- an alpha t of 2, or for a diversifier a proven Sharpe gain for SPY/T-bill or core (the desk's review put the smallest detectable gain near 0.85 [24]);
- a deflated Sharpe of 0.95: with about 10 independent trials the hurdle on 20 years is near 0.7 (rough, my arithmetic; fewer effective trials lower it);
- a locked period at half the development Sharpe, on perhaps 7 years, where noise alone is about +/-0.4 (one standard error);
- replication on unused data at t 1.5.

So a real edge of 0.3 to 0.5 would **most likely fail Tier A**. Fat tails and stale prices lower power further. More funds add little (section 4).

## 7. What would convince me, and the cheapest kill

I would change my view with all of these:

1. A broker confirms in writing that the owner's account can buy US closed-end funds.
2. A daily price and NAV history that keeps dead funds, with their terminal events.
3. A published or independent long-only result after 2015, net of spreads, out of sample, that beats a blend of the funds' own asset indices at equal exposure.
4. Low correlation on the worst 5% of SPY days for a year-round version.

**Cheapest checks, in order:**

1. **Access (one hour, owner):** look up five US closed-end fund tickers at the brokers the owner would use. No order or new account. Blocked: stop.
2. **Dead funds (half a day, when a terminal exists):** take 20 names from `dead_muni_funds()` and ask Bloomberg for daily price and NAV to their last day. Fewer than about 18 complete: stop. Without a terminal, this line already meets Team G's stop rule ("stops if no history with dead funds exists" [25]) on everything checked so far. Paid vendors such as CEFData advertise history from 1990, but I found nothing saying they keep dead funds (excerpt) [26].

## Sources

| # | Source, year | URL or path | Read |
|---|---|---|---|
| 1 | Desk, muni_cef_january RESULT, 2026 | `docs/research/next-level/results/muni_cef_january/RESULT.md` | full |
| 2 | Gottfried (Morgan Lewis), Harvard Law Forum, 2021 | https://corpgov.law.harvard.edu/2021/01/03/shareholder-activism-at-closed-end-funds-in-the-wake-of-covid-19/ | page via fetch summary |
| 3 | ICI, CEF activism, 2024 | https://ici.org/files/2024/cef-activism.pdf ; https://www.ici.org/news-release/24-news-cef-update | excerpt |
| 4 | Bradley, Brav, Goldstein, Jiang, J. Financial Economics 95(1), 2010 | https://econpapers.repec.org/RePEc:eee:jfinec:v:95:y:2010:i:1:p:1-19 | excerpt |
| 5 | Morningstar figures quoted in commentary, 2020 | https://seekingalpha.com/article/4334560-massive-carnage-in-the-cef-space | excerpt |
| 6 | Schwab research page, PCEF, data to 30 Nov 2026 (its 1- and 3-year rows look inconsistent; not used) | https://www.schwab.wallst.com/Prospect/Research/etfs/performance.asp?symbol=pcef | page via fetch summary |
| 7 | AAII, PCEF | https://www.aaii.com/etf/ticker/PCEF | excerpt |
| 8 | First Trust, third quarter 2022 | https://www.ftportfolios.com/Commentary/Insights/2022/10/21/third-quarter-2022 | excerpt |
| 9 | RiverNorth, RNCOX, data to June 2025 | https://www.rivernorth.com/investments/rncox/ | excerpt (tables not on fetched page) |
| 10 | YCharts, MDCEX | https://ycharts.com/mutual_funds/M:MDCEX | excerpt, end date unknown |
| 11 | Vanguard Balanced Index, shareholder report 2025 | https://www.sec.gov/Archives/edgar/data/889519/000110465926021508/tm263123d4_ncsr.htm | excerpt |
| 12 | Saba CEFS, N-CSR, year to 30 Nov 2025 | https://www.sec.gov/Archives/edgar/data/1547950/000121390026008248/ea0272650-01_ncsr.htm | page via fetch summary |
| 13 | Cohen & Steers FOF, 19(a) notice | https://www.stocktitan.net/news/FOF/ | excerpt, date of window uncertain |
| 14 | Patro, Piccotti, Wu, J. Financial Research 40(2), 2017, as summarised by CXO | https://www.cxoadvisory.com/mutual-hedge-funds/enhanced-exploitation-of-closed-end-fund-discounts/ | opening summary only (paywall) |
| 15 | Desk data sheet `muni_cef.md`, 2026 (read in worktree `tech`) and `dead_probe.csv` | `docs/research/next-level/data/muni_cef.md` | full |
| 16 | CRSP mutual fund database | https://www.crsp.org/products/research-products/crsp-survivor-bias-free-us-mutual-funds | excerpt |
| 17 | Shao and Ritter, internet appendix, 2018 | https://site.warrington.ufl.edu/ritter/files/2018/06/CEF_IPOs_internet-appendix_June15_2018.pdf | excerpt |
| 18 | Lee, Shleifer, Thaler, J. Finance 46(1), 1991 | https://econpapers.repec.org/RePEc:bla:jfinan:v:46:y:1991:i:1:p:75-109 | abstract/excerpt |
| 19 | Bleaney, Smith, Review of Accounting and Finance 12(2), 2013 | https://www.emerald.com/insight/content/doi/10.1108/14757701311327713/full/html | excerpt |
| 20 | Patro, Piccotti, Wu, draft of December 2016 | https://assets.super.so/e46b77e7-ee08-445e-b43f-4ffd88ae0a0e/files/064a578b-4119-4462-b8db-cf040f35580a.pdf | excerpt |
| 21 | finanzen.net and broker guides | https://www.finanzen.net/nachricht/etf/us-fonds-in-de-verbotene-frucht-oder-cleverer-steuertrick-das-nuechterne-fazit-zum-us-etf-kauf-00-15714387 | excerpt |
| 22 | German fund tax pages (InvStG) | https://www.gesetze-im-internet.de/invstg_2018/BJNR173010016.html ; https://www.finanzamt.nrw.de/en/node/478 | excerpt |
| 23 | Desk protocol, section 6 | `docs/research/next-level/PROTOCOL.md` | full section |
| 24 | Department review, Team B, 2026 | `docs/research/department-review-2026-12/teams/B_programme/REPORT.md` | relevant lines |
| 25 | Department review, Team G, 2026 | `docs/research/department-review-2026-12/teams/G_scan/REPORT.md` | full |
| 26 | CEFData data page | https://cefdata.com/data-page | excerpt |
