# High-return line: evidence (23 Dec 2026)

**Second round of the work the owner asked for on 23 Dec 2026. After the first round (`../high_beta/`) he asked
for high-return strategies with a more sophisticated engine than a leveraged index fund, including engines
outside the Nasdaq and outside equities. Eight directions were researched. Nothing was backtested.** Every
figure is quoted from a published source or the desk's records, or is a researcher's arithmetic on such figures
and marked so in the notes. Sources, URLs and read depth: the eight notes in `notes/`. Brief: `notes/00_brief.md`.
Proposals: `PROPOSAL.md`.

## 1. The finding in one paragraph

No direction produced an engine with published evidence of a high return that is recent, net of costs and tradable
by a retail account in Germany. What the evidence does support: market exposure and more of it; a few known premia
with a small expected excess; cheaper and safer instruments for exposure; and sleeves that do not depend on the
Nasdaq, with modest returns. Live records say the same as the papers.

## 2. Direction by direction

**Stacked book** (`notes/stacked_book.md`). A stack is a container, not an engine: it earns the second source's
excess return minus financing of 0.3 to 0.8 points (1.4 at the December 2024 peak). No live stack beat its index:
PIMCO StocksPLUS 10.70% a year against 10.91% for the index fund since 1995 (2008: -45.3% against -37.0%); the
90/60 stock and bond fund 11.64% against 13.74% since 2018; a stock and trend stack 16.78% against 17.89% since
2023. Levered risk parity led the market by 4.15% a year at T-bill financing and by -0.51% after realistic
borrowing and trading costs (Anderson, Bianchi, Goldberg 2012). The desk's own premia book stacked on the index
would add 0.6 to 1.9 points a year before tax (arithmetic). It is recorded as "unproven, not for trading" and
holds US funds a German retail client cannot buy. Futures margin must be met from free cash.

**Options** (`notes/options_engine.md`). Bought options are not a return engine: nobody pays the buyer. Short-dated
and out-of-the-money calls are the dearest leverage (delta-hedged -8% to -34% a month at one month, Frazzini and
Pedersen). Calls on momentum stocks are rejected. Index calls of 12 months or more, deep in the money, cost about
zero above financing at mid quotes (1996 to 2010); the financing implied in index options is Treasury plus about
0.35 points. So long-dated index calls are an instrument: exposure with the loss capped at the premium. German tax
on each roll may cancel the saving.

**Learned price and volume models** (`notes/learned_models.md`). No published positive figure is at once in large
stocks, after 2004, net of costs, long-only and on price and volume alone. On the long side a neural network barely
beats a linear model on three signals: top-decile Sharpe 0.81 against 0.79, with the higher return coming from more
volatile stocks (Gu, Kelly, Xiu 2020, tables read by the panel's academic). Chart-image networks work in the
largest 500 stocks only at a weekly horizon, at 640% to 720% turnover a month (Jiang, Kelly, Xiu 2023). Without the
smallest stocks the learned alpha falls from 0.92% to 0.31% a month (Avramov, Cheng, Metzker 2023, slides). Expected
on the long side in liquid stocks: 0 to 1.5 points a year over the index at equal beta, and nothing over an
equal-weight mix of the same signals. Survivorship is worse for a learner than for a rule: it learns the survivors.

**Crypto** (`notes/crypto.md`). No supported engine beyond owning the coins. The desk's frozen trend rule (Sharpe
1.57 in development, 0.54 in the locked years) is worth about 10% a year on the sleeve by arithmetic. The basis
between spot and futures is about 3%, below the T-bill rate; it was about 10% in 2019 to 2022. Correlation with
world stocks is 0.39 since 2020.

**Earnings and events** (`notes/earnings_events.md`). Drift after earnings is gone outside the smallest stocks since
2006 and survives there for no more than five days (Martineau 2022, tables read). Top-decile surprise against the
middle: 1.35% per event gross in the smallest stocks (arithmetic). The top surprise quintile earned 0.16% in 63
sessions in 2010 to 2019. The store's earnings calendar is usable: 63,212 events with a surprise value and a price
from 2019, about 56 top-decile events a quarter in stocks trading USD 1M to 20M a day. An event test on 2019 to
2026 has about 34% power for the published effect. The store also holds published portfolios sorted on earnings
surprise, built with dead firms, whose top deciles nobody has read. Buyback announcements: dead. Insider purchases:
no test after publication found.

**Momentum beyond US mega caps** (`notes/momentum_beyond_megacaps.md`). Europe's winner-third alpha was 6.0% a year
(t 4.2) against 3.7% in the US, gross, 1974 to 2011. Live: the MSCI Europe Momentum index beat its parent by 2.9
points a year in 2014 to 2025 and trails by 6.8 in 2026 to November. In Germany one study finds momentum only in
the smallest index. A German mid-cap book has no free prices of dead names and no paper route.

**Instruments from Germany** (`notes/instruments_germany.md`). Futures are the cheapest index exposure and coarse:
one micro Nasdaq-100 contract is about USD 55,800. A UCITS fund with twice the daily index move has no margin call.
Knock-out certificates and CFDs: 74.2% of German retail clients lost money in turbos in 2019 to 2023 (BaFin, via
ESMA). Loan interest is not deductible.

**Outside view: live records** (`notes/outside_view.md`). Best: a rules-based S&P 500 momentum fund, 17.2% a year
against 14.1% for the index fund since October 2015, beta about 1.14, one survivor among weaker siblings and below
the Nasdaq-100. Funds with 1.5 to 2 times the S&P 500 since 1999: 9.6% to 9.9% against 8.3%, with losses of 77% to
89%. A 2x Nasdaq fund lost 99% in 2000 to 2002. Bad records: funds picked by learned models, thematic funds, buffer
funds, option selling as an index-beater. Backtests chosen from platforms lose most of their Sharpe ratio live.

## 3. What limits this evidence

- Several papers were read as abstracts, slides or summaries; each note lists them. The panel's academic re-read
  the deciding tables of Gu, Kelly and Xiu, Jiang, Kelly and Xiu, and Martineau.
- Fund records come mostly from one third-party site. German tax statements were not checked at a tax source.
- Not verified: access of a German retail client to US index options and their spreads; the financing inside UCITS
  2x funds; retail access to a catastrophe-bond fund; a same-day source for the earnings figure; prices of dead
  German stocks.
- Expected returns marked as arithmetic rest on assumptions named in the notes.
