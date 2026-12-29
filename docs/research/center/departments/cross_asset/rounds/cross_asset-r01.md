# cross_asset-r01

Stage: scouting. Lead: `rc-lead`, 29 December 2026. No return of any rule has been computed.

## What I change after the last feedback

First round of the department. How I read the charter, and the faults of last night's rounds that I do not repeat:

- **A rule that earns, not one that loses less.** Trend filters, volatility sizing, second keys and fund rotations are covered (57 rotations, about 130 rules within the day). They are not proposed again, in any costume.
- **A payer first, then a market.** I look for people who must trade, or trade late for a reason of their own, in one market, and are met by somebody in another.
- **Power before love** (lessons 41 to 43). Each card counts its cases, takes the scatter from the event's own kind of cases or multiplies by 1.5 to 2, and says when the sample cannot decide it.
- **Every exclusion is asked when it is known** (lesson 44). A first sight, from a vendor or a paper, is no evidence before it is cut by year and by case.

## Sources read

Five scouts, two at a time at most, five questions. Notes: [money into funds](../notes/cross_asset-r01_fund_flows.md), [coins at new places](../notes/cross_asset-r01_new_places.md), [forced trades of leveraged funds](../notes/cross_asset-r01_forced_leverage.md),
[slow links and closed home markets](../notes/cross_asset-r01_slow_links.md), [bond sales abroad](../notes/cross_asset-r01_bond_sales.md). The lead read the source of the first card himself (page summary). Refused and finished for everybody: nber.org, sciencedirect.com, direxion.com, dmo.gov.uk, aft.gouv.fr, dt.mef.gov.it,
help.coinbase.com, marketvector.com; BlackRock's terms forbid programs.

## Ideas and decisions

**In one sentence: I found no rule across markets that can be expected to earn clearly more than the index and that the sample at hand can decide.** One idea has the size and may get the cases, if new data show them.

| Order | Card | Who pays | Expected a year, fully paid; largest loss | Can the sample decide? | Lead's advice |
|---|---|---|---|---|---|
| 1 | [`ca_korea_arrival`](../../../ideas/ca_korea_arrival.yaml): short a coin after Korean buyers rushed into it | Korean private buyers on the first days | about 15% at a fifth of the account a coin, 30% if the source's figure holds in full; 25 to 35% | On Upbit no (14 to 44 of 100). With 150 cases at Bithumb: 80 of 100 at the full size, 35 at half | first count the cases at Bithumb, then decide |
| 2 | [`ca_bond_sales`](../../../ideas/ca_bond_sales.yaml): long bonds after the treasury's sale, on top of the index | the treasury, index-bound funds | 4 to 5 points beside the index with a loan, 1 to 2 fully paid; as the index, 34% or more | Japan's own dates: a US-sized effect yes, half of it hardly. The US claim: no | only if the head wants the US find `ev20` settled |
| 3 | [`ca_home_market_closed`](../../../ideas/ca_home_market_closed.yaml): country fund on a home holiday | US holders of the fund | 2 to 4%; about 10% | partly (22 to 84 of 100) | too small for the aim |
| 4 | [`ca_gambler_index`](../../../ideas/ca_gambler_index.yaml): money into doubled funds as a contrary sign | speculators | 2 to 5 points beside the index; 40 to 50% | no | reject, or owner's word on the data |
| 5 | [`ca_coin_shares_gap`](../../../ideas/ca_coin_shares_gap.yaml): coin shares against Bitcoin | buyers bound to a share account | unknown; about 50% | no | reject until the missing and dead shares are there |
| 6 | [`ca_forced_leverage_payback`](../../../ideas/ca_forced_leverage_payback.yaml) | holders of leveraged funds | none to expect | no data | reject |
| 7 | [`ca_slow_links`](../../../ideas/ca_slow_links.yaml): five forms of slow news between markets | investors who watch one market | none to expect | nothing claimed that lives on | reject |

Looked up and not carded: funding between Binance and Bybit (screened already, `x_coin_venues`); ranking sectors and countries by fund flows (0.19% a month, not significant, before costs).

**What was computed.** Counts and scatter only: `scripts/research/center/cross_asset/r01_listing_counts.py`, `r01_scatter.py` (coins to 2024, funds to 2021; deviations centred within the year, no mean printed), `r01_bond_scatter.py` (all days, no auction date). No return of a rule was computed or printed. The listing counts read
the first dates of the Upbit, Coinbase and Kraken files up to 2026; those files were loaded whole, but only their dates were used.

**What I would do if only one were allowed:** `ca_korea_arrival`, in steps that can each end it. (1) Find dates of won listings at Bithumb in a source that allows it, and count those with a Binance perpetual 30 days old, without a price. Under 100 separate cases: stop. (2) Freeze the
published rule unchanged and judge it on Bithumb alone, on cases Upbit did not list in the same week. (3) Upbit to 2024 only to try the code. My odds that it holds after costs: **about 15 in 100**, and lower that it still pays in 2027, since the first-day jump at Upbit has shrunk since June 2026.

**What stays uncertain.** The expected 2.8% comes from one pseudonymous blog without code. The number of Bithumb cases is unknown. Upbit's file holds living markets only. The money figures are arithmetic on assumptions, not results.

## The head's order on the first card (29 December 2026)

1. Count first won markets at Bithumb with a Binance perpetual at least 30 days old, by year; separate cases (one a day and coin), how many the same week at Upbit, how many after June 2026; say what is missing. Under 100 separate cases the idea ends.
2. From 100 on a plan before any price is joined: published rule unchanged, one form; hedged seven-day hold described only; judge is Bithumb without the cases Upbit listed in the same week; exact times of notice, first trade and entry; stop booked at the price really there after the touch, worst single stake shown; compared with
coins that jumped as far without such news; funding hour by hour; fixed stake, several arrivals in a week settled; scatter from like cases or enlarged; each exclusion with the time it is known; years and single cases in the first table; few gates, each with its cost in power. Development to 31 December 2024; 2025 and 2026 only after the freeze by the head's written order.
3. The other six cards are rejected.

## What the next round should do

- If the head approves step 1 of `ca_korea_arrival`: `rc-data` reads Bithumb's terms and counts cases. Nothing else before that figure.
- If he does not: this question has been searched widely (57 fund rotations, 45 published ideas, five scouts now). Another search of papers for links between funds is unlikely to bring more; a new data set would.

## Feedback of the head
