# Panel round 1: risk and execution practitioner (23 Dec 2026)

Nothing was run. Arithmetic uses figures from the notes. "Web" marks facts I checked today.

## Votes

| | Vote | Reason | Change required |
|---|---|---|---|
| C1 Leaders board | ADVANCE-IF | The owner's request, tradable at 1x. The existing book fell 45% (52% in 2008) on data with 40 of 98 members missing in 2007. Five names above 1x is how accounts end. | No loan on the stock book. At least 10 names, 15% per name, long horizons only, a stated beta cap. |
| C2 Beta target | PARK | It adds exposure after falls, when volatility is high and stock betas carry an error near 0.18. No published test shows a benefit. | Keep the measurement: report ex-ante beta and cap it, inside C1. |
| C3 Conditional index leverage | ADVANCE-IF | One liquid index, no single-name gap, history through 1929, 1987 and 2000-02. But the published 2x rule still fell 78.7%, without financing or lag. | Instrument, sleeve size and stated loss in the definition. Comparator: constant leverage at equal average exposure. |
| C4 State-conditional | REJECT | The state effect sits in the loser leg. A long-only switch swaps one equity exposure for another and realises taxable gains. | None. |
| C5 Day and night | PARK | It changes the ranking, not the risk. Opens are doubtful before 2008. | Later, as one fixed variant inside C1. |
| C6 Levered calm winners | PARK | Needs a margin loan on single stocks, the dearest and most dangerous instrument. Large-cap evidence is modest and assumes T-bill financing. | If ever: calm winners at 1x, extra beta from the index sleeve. |
| C7 Breadth dial | REJECT | A leverage dial must be checked on crashes. Member prices start in 2007 (58 of 98), so 1987 and 2000-02 are out of reach. The literature is anecdote. | Dashboard monitor only. |
| C8 Earnings-backed | PARK | Selects names around announcements: overnight gaps a close-based rule cannot act on. Large-cap drift is reported gone since 2006. | 1x only, if tested. |
| C9 Volume-conditioned | REJECT | The form with evidence replaces the book monthly, so every gain is taxed at once. The desk's rebuild is flat since 2018. | None. |

## Ranking

1. **Index leverage sleeve** (C3 reshaped).
2. **Leaders board at 1x with a beta cap** (C1 plus C2's measurement).
3. **Constant 1.3x Nasdaq-100**: the plain baseline, proposed in its own right. Nothing in the notes shows it can be beaten.

Beta above 1 comes from 1 and 2 held together, not from a loan against stocks.

## Proposal 1: index leverage sleeve

- **Instrument:** UCITS 2x daily fund (Amundi LQQ; Xtrackers for the S&P 500), mixed with the 1x fund and a money market fund. Loss is limited to the stake: no margin call, no forced sale, no recourse. Financing sits inside the fund price, so it lowers the taxable gain. Micro futures are second choice: cheap, but coarse, and the broker closes positions when margin runs short.
- **Financing:** headline T-bill plus 2.5% on the borrowed half, plus the 0.60% fee. The fund's index charges Fed funds plus a spread reset monthly (web, excerpt only). The futures roll was SOFR plus 0.81% in June 2026, double the year before.
- **Limits:** sleeve at 0, 1 or 2 times, no 3x products. Sleeve at most half the account. Account look-through exposure at most 1.5x.
- **Worst loss:** the published 2x trend rule (S&P 500) lost 78.7%; with lag and financing, assume more. In one day: US trading stops at a 20% fall of the S&P 500 (web), which costs a 2x fund 40% before any rule acts. Half the account at 2x and half at 1x: about 30% in a day.
- **Not testable on paper:** Alpaca holds no UCITS funds; QLD is a stand-in the owner cannot buy live. European hours (Xetra closes about 11:30 New York time), spreads, the euro-dollar rate, tax at each exit (26.375%, or 18.46% if the fund counts as an equity fund: unverified).

## Proposal 2: leaders board at 1x

- **Instrument:** stocks, no loan. Financing: none.
- **Limits:** gross 1.0x, 10 to 15 names, 15% per name, beta cap (for example 1.5), excess into T-bills.
- **Worst loss:** 45% on record and 52% in 2008, on data missing failed companies: plan for 60%. At beta 1.3 a 35% index fall is 46% before stock-specific losses.
- **Not testable on paper:** closing-auction fills, single-name gaps at real size, German loss offsetting (share losses offset only share gains: my knowledge, check).

## Proposal 3: constant 1.3x

- **Instrument:** 70% 1x fund, 30% 2x fund, rebalanced in bands. Financing as in proposal 1. Limit: 1.3x, fixed.
- **Worst loss:** the S&P 500 at 1x fell 86.2% in 1929-32 and constant 2x 98.8%; 1.3x lies between. A 35% index fall is about 46%.
- **Not testable on paper:** as proposal 1.

## Where I expect to disagree

The portfolio manager will want a margin loan on the concentrated stock book at 1.5x, because the return looks highest there. The arithmetic says no. Repeat the 52% fall of 2008 at 1.5x with a fixed loan: assets go from 1.50 to 0.72, the loan stays 0.50, equity is 0.22. That is a 78% loss. Equity is then 30.6% of assets, and Alpaca's maintenance line is 30%: the broker sells at the low. The 52% comes from data without the failed companies. Margin interest is not deductible in Germany, so 6.75% paid needs 9.2% earned before tax. Leverage belongs on the index, in an instrument that cannot call.
