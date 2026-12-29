# masters-r03: US companies too small for institutions (insider purchases; drift after good results)

Scout, 29 December 2026. No returns computed. "Read in full / abstract / excerpt (search result)" is stated per source; "from memory" is marked.

## Access table

Terms: where the column says "not read", only robots.txt was read before the page (a gap against the rule "both first").

| site | robots.txt | terms | decision |
|---|---|---|---|
| arxiv.org | /abs /pdf /html allowed, delay 15 s | not read | used |
| cfr.ivo-welch.org | open | not read | used (Martineau draft). Note for the lead: the journal's other host cfr.pub bars ClaudeBot; cfr.pub was not opened |
| federalreserve.gov | no robots file | US government work, from memory | used |
| ideas.repec.org | open (only /cgi-bin) | not read | used (one abstract page) |
| sciencepublishinggroup.com, anderson-review.ucla.edu, guptagaurav.info | open | not read (guptagaurav has no terms page) | used |
| lsvasset.com | open | terms page read, nothing on programs found | PDF is encrypted, text not obtained: NOT READ |
| repositorio.ucp.pt | bars AI agents | - | closed. BREACH: I requested one PDF in the same command that fetched robots.txt; the reply was an HTML page, not opened, deleted |
| run.unl.pt | open for `*` | - | bot check (Anubis): closed. One PDF request before that returned no text |
| interactivebrokers.com | open | - | 403 on the article: closed |
| nber.org, mdpi.com | 403 | - | closed |
| alphaarchitect.com, acfr.aut.ac.nz | bot check | - | closed |
| sciencedirect.com | reserves text and data mining | - | not opened |
| equibles.com | open | terms forbid scraping/crawling | not opened |
| meketa.com, cfr.pub | bar ClaudeBot | - | not opened |
| papers.ssrn.com | bars named AI bots | - | not opened |
| quiverquant.com | allows Claude-User | no terms page found at /terms/ | not opened; search excerpt only |
| irf.fhnw.ch, alexandria.unisg.ch, cicfconf.org, mbwintoki.github.io, leiq.bus.umich.edu | open for `*` | not read | papers on spread estimators and insider prices opened; nothing used |

## Sources

### S1. Zhao, H. (2026). Insider Purchases Far Below the 52-Week High: Decomposing the Disclosure Reaction in Microcap Equities. arXiv 2602.06198v2, 24 Sep 2026. https://arxiv.org/abs/2602.06198 . READ IN FULL (52 pages). Single author, not peer reviewed.
- Sample: Form 4 code-P lines 2018-2024, cap $30m-500m, dollar volume above $200k; 13,534 lines, 1,192 tickers, median cap $210m, median volume $910k/day. Prices Yahoo: SURVIVOR ONLY (34.7% of lines lost because the ticker no longer resolves; 48% in 2018, 14% in 2024). Abnormal = three-factor loadings, no intercept.
- Gross mean, days 1-30 from the filing-day close: 3.6% (median 1.3%). Starting one day later for after-close filings (60% of lines): 2.0% (median 0.2%). 60 days: 4.6% (median 2.1%).
- Calendar-time, all filings, per month: days 1-30 EW 2.14% (t 5.5), VW 1.81%; SKIPPING DAY 1: EW 0.68% (t 1.78), VW 0.53% (t 1.60).
- Far below 52-week high (bottom fifth): first day 4.13%, days 2-30 4.52% but concentrated in March-April 2020 (26.5% then, 2.3% otherwise). Price >= $5 and volume >= $1m, same fifth: skip-day-1 portfolio -0.28% a month (t -0.16).
- Filed after close, all: overnight gap 1.96% of a 2.81% first-day abnormal return; the close-of-next-day buyer gets none of day 1.
- Clusters (another insider bought in prior 30 days): 4.4% against 2.7% per 30 days (t 2.5; from the filing-day close, survivor sample). CFO 6.0%, CEO 3.4%, director only 3.4%, 10% owner 2.7%, routine buyers -1.8%.
- Costs: Corwin-Schultz high-low spread median 1.33% (all events) before the filing. Author charges 1-5% a round trip; net of 3% buy-every-filing 2024 = +0.3% (interval -1.4 to +2.2). His verdict: no profitable rule established.
- His liquid-name extension (Mar 2025-Jun 2026, buys >= $100k, 20 sessions): matched-control gates fail; cluster excess at 50 bp near zero; 85% of profit from one quarter.

### S1b. Cited in S1, NOT opened by this scout (second hand)
- Kang, Kim, Wang (2018, working paper), Cluster trading of corporate insiders: clustered purchases 1986-2016 predict higher returns than lone ones.
- Ahn (2026), SSRN 7178138: survivor-free 2015-2025, 38,261 cluster events, 5-day long book net Sharpe 1.77 at 25 bp round trip (25 bp is far below microcap spreads).
- Oenschläger and Möllenhoff (2025), Finance Research Letters 72: returns to copying filings vanish and turn negative once the dollar amount per signal is capped; negatively related to liquidity.
- Kong, Wei, Zhang (2025), SSRN 5967134: tree model on Form 4, effect strongest in the smallest stocks.

### S2. Martineau, C. (2022). Rest in Peace Post-Earnings Announcement Drift. Critical Finance Review. https://cfr.ivo-welch.org/forthcoming/papers/martineau2021rest.pdf . READ IN PART (draft: introduction, conclusion, table and figure captions; table values not extracted). Peer reviewed.
- US, 1973/1984-2019. Microcap = below the NYSE 20th percentile. Buy-and-hold abnormal returns from day 2.
- Analyst surprises: no drift over 60 days outside microcaps since 2006, in microcaps since 2016.
- Random-walk surprises (no analysts needed): nothing outside microcaps since 1990; microcaps still positive (table: days 2-60), but in recent years the figure shows nothing beyond five days. Delisting and costs: not found in the text I searched.

### S3. Subrahmanyam, A. (2026). Keeping It Simple: how post-earnings return drift can exist and not exist. Journal of Investment and Management. https://www.sciencepublishinggroup.com/article/10.11648/j.jim.20261501.11 . READ: page summary by the fetch tool only. Low-rank journal.
- Feb 2001-Dec 2024, signal = 4-day announcement return, held next month, long-short, gross. With microcaps 0.28% a month (t 2.18); without 0.19% (t 1.43). Delisting, costs: not discussed.
- The Anderson Review page (21 Jan 2026, excerpt, https://anderson-review.ucla.edu/is-post-earnings-announcement-drift-a-thing-again): the two 2025 papers "against" Martineau (Dickerson-Julliard-Mueller JFE; Hirshleifer-Peng-Wang RFS) use announcement-return factors that keep microcaps.

### S4. Gupta, G. (2026). Is post-earnings drift still tradable? 43,000 announcements, 2023-2026. https://guptagaurav.info/articles/earnings-drift . Practitioner blog, code on GitHub (not opened). READ: page summary by the fetch tool. Experience, not evidence.
- Price >= $5 and >= $1m a day; entry close of day +1; 60 days; some failed companies missing.
- Top minus bottom fifth of seasonal EPS surprise: micro (< $300m, 1,830 events) +6.2 pp (t 1.8); small +1.1 (t 2.1). All sizes +2.6 pp in 2023-24, +0.5 in 2025-26. Micro book 28.6% a year gross, 20.8% after 50 bp a side, worst fall -31%, "often only a handful of names". Long leg alone not given. Announcement return as signal: +1.3 pp (t 1.4).

### S5. Chen, A., Velikov, M. (2020 FEDS 2020-039; JFQA 2023). Zeroing in on the expected returns of anomalies. https://www.federalreserve.gov/econres/feds/files/2020039pap.pdf . READ: introduction and passages of the 2020 draft.
- 120 anomalies, half the effective spread per trade: average net after publication and after 2005 about 8 bp a month (4 bp in the journal version, search excerpt). The spread they actually pay after publication averages 111 bp. Not specific to micro caps or to events.

### S6. Lakonishok, J., Lee, I. (2001). Are insider trades informative? Review of Financial Studies 14(1). https://ideas.repec.org/a/oup/rfinst/v14y2001i1p79-111.html . ABSTRACT only. 1975-1995: little price movement at filing; cross-sectional prediction mainly in small firms; purchases only.

### Search excerpts only (not read; do not build on the figures)
- Alldredge, Blank (2019), J. of Financial Research: clustered purchases about 2.1% the next month, 0.9 points above lone ones. https://onlinelibrary.wiley.com/doi/abs/10.1111/jfir.12172 . Probably from the trade date (from memory).
- Ozlen, Batumoglu (SSRN 5966834, 2025/26): 70-80% of the insider return accrues before the filing is public.
- Aalto master's thesis (site closed to the desk): Cohen-Malloy-Pomorski opportunistic effect 2008-2024 about 0.3-0.4% a month against 0.8% published.
- Portuguese master's thesis (site closed): 841,071 purchases; realistic execution costs remove the alpha.
- Jeng, Metrick, Zeckhauser (2003): purchase portfolio 37-47 bp a month, from the trade date; small and large firms not different (working-paper excerpt). From memory: trade dates, so not reachable for an outsider.
- Ng, Rusticus, Verdi (2008) and Chordia et al. (2009): costs take most of the drift profit (the latter 70-100%); drift sits in illiquid shares. Samples before 2010.
- Retail limit orders (older order data): about 10 bp cheaper than marketable ones, fill rate about 60% in small caps. Says nothing about which orders fail to fill.

## Table 1: size of the return for a buyer after the filing / announcement

| source, sample | who | entry and horizon | EW | VW | dead names | costs |
|---|---|---|---|---|---|---|
| S1 2018-24 | insider buys, cap $30-500m, > $200k/day | filing-day close, 30 sessions, abnormal | +3.6% (median 1.3) | - | no | before |
| S1 | same | after-close filings start one day later, 30 sessions | +2.0% (median 0.2) | - | no | before |
| S1 | same | SKIP DAY 1, calendar-time, a month | +0.68% (t 1.8) | +0.53% (t 1.6) | no | before |
| S1 | same, filed after close | overnight gap after filing (not obtainable) | 1.96% of 2.81% day-1 | - | no | - |
| S1 | deep fallers, price >= $5, >= $1m/day | skip day 1, a month | -0.28% (t -0.2) | +0.13% | no | before |
| S1 | cluster vs lone | filing close, 30 sessions | 4.4% vs 2.7% | - | no | before |
| S1 | 60 sessions, all | filing close | +4.6% (median 2.1) | - | no | before |
| S4 2023-26 | earnings, micro < $300m, >= $1m/day | day +1 close, 60 sessions, long-short | +6.2 pp (t 1.8) | - | partly | before |
| S3 2001-24 | earnings, all vs without microcaps | next month, long-short | 0.28 vs 0.19% | ? | ? | before |
| desk ev02 2016-21 | three insiders, >= $5m/day | day after filing, 60 sessions | +122 bp (t 1.0) | - | yes | see events.md |

NOT FOUND anywhere: a sample with dead companies, split at $5m and at $1m a day, entering a day after the filing, net of measured costs. No post-day-1 figure for clusters. Nothing by dollar volume under $1m for the drift.

## Table 2: cost of a round trip

| source | what | figure | standing |
|---|---|---|---|
| S1 | Corwin-Schultz high-low estimate, microcap insider events 2018-24, median | 1.33% (flagged 1.73%) | estimator, biased and noisy (from memory) |
| S1 | range charged, after Lesmond et al. 2004 and Novy-Marx/Velikov 2016 | 1% to 5% | old samples |
| S5 | effective spread paid by anomaly books after publication | 1.11% average | all sizes |
| desk x_cost_check (quotes 2018-26) | small stocks $5-100m/day, quoted half-spread at the close, median / 75th | 4.4 / 7.8 bp | measured, ABOVE the range asked about |
| desk x_cost_check | same group at 09:35 | 29.5 bp half-spread | measured |

No openly readable measured spreads for micro caps by size or volume since 2015 were found. The desk can measure them itself (Alpaca historical quotes, as in x_cost_check) for names under $5m and under $1m: that is the cheapest missing number. No source on closing-auction size or fill rates in such names.

## Decay and live records
- No peer-reviewed test of insider purchases after 2010 split by size, with dead names, was found. S1 (2018-2024) is the nearest: by year mean CAR30 1.8 / 4.9 / 7.8 / 2.5 / 1.4 / 2.9 / 3.3% (2018-2024), survivor-only with 48% of lines missing in 2018 and 14% in 2024, so the trend cannot be read.
- Excerpts point down (Aalto thesis 60-70% lower; most return before filing).
- Funds: Guggenheim Insider Sentiment (NFO) and Direxion All Cap Insider Sentiment (KNOW) were not small-company funds (NFO's index from 2016 is large/mid cap, search excerpt of its filings). Closure dates and record against a small-company index: NOT ESTABLISHED (search results contradict each other). From memory both are closed. They are no test of this question either way.
- Forum and practitioner: no account statement or first-hand loss report found.
- Drift after results: S2 ends it for analyst surprises by 2016 even in microcaps; S4 falls from +2.6 pp (2023-24) to +0.5 pp (2025-26) across sizes.

## Strongest arguments against
1. The reaction is in the first night and day. S1: after-close filings are 60%; the gap is most of day 1 and day 1 is half of 30-day return and about 70% of the calendar-time alpha.
2. Bunching in crashes: S1's drift in deep fallers was 26.5% for March-April 2020 lines against 2.3% for the rest; calendar-time (each day equal) loses significance. The desk's own entries show the same (most of it 2020).
3. Survivors: S1 loses 34.7% of lines; acquired and failed both vanish, direction unknown. Delisting returns (Shumway 1997, from memory) bias small-cap means upward.
4. Bid-ask bounce (Blume and Stambaugh 1983, from memory and as cited by S1): equal-weighted daily-compounded returns of cheap shares are too high; in S1 drift sits in shares under $5.
5. Right tail: S1 2024 flagged lines, without the 56 trades above +50% the mean falls from 5.2% to 1.6%, below any realistic micro-cap round trip.
6. Benchmark: S1 shows that keeping the pre-event intercept supplies 57% of the 30-day gradient for fallen shares; the same trap awaits any "buy after a fall" version.
7. Code P is not proof of an open-market buy (S1 audit of 50 filings: only 2 say so; some are placements).

## Promising ideas (only one worth a form, and weakly)
**Insider clusters in names under $5m a day.** Rule: two or more officers/directors with code-P filings within 30 days, placements and routine buyers out, price >= $2; buy at the close of the session after the second filing is public, hold 20 and 60 sessions; group = same size and volume. Who pays: holders who sell into an uncovered share without reading filings; keeps paying because no institution can size in. Data: Form 4 acceptance time (known that evening), daily prices with delisted names, quotes at the close. Frequency: the desk must count; S1 had about 1,900 purchase lines a year, many in one stock. Effect after publication: not measured; upper guide 0.5-0.7% a month before costs (S1, survivors). Objection: that guide is below one round trip for a one-month hold, and t under 2.
**Buying good results in micro caps:** no form. Peer-reviewed evidence says five days at most or gone; the only positive recent figure is a blog's long-short at t 1.8 and falling.

## Judgement
1. A buyer at the close of the day after the filing gets no proven edge net of costs.
2. Best figure: about 0.5-0.7% a month over factors before costs, survivor sample, t about 1.7 (S1).
3. A round trip in such shares is plausibly about 1% or more (estimate, not measured by quotes here).
4. Fair expectation: about zero over 20 sessions; over 60 perhaps 0 to +1% above a matched small-company group, not distinguishable from zero.
5. Clusters probably a little better; no figure after day 1 says how much.
6. Under $1m a day: unknown, costs higher; assume negative.
7. Drift after results: assume zero net for a long-only buyer.
8. Confidence low: one single-author preprint carries the insider figures.
