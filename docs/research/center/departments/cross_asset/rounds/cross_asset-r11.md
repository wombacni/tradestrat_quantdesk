# cross_asset-r11: what did the rules that held have in common before we knew?

Opened 1 January 2027, evening. Lead: `rc-lead`, with one quant; a checker for ten rows. Stage: `result_review`. No closed year is opened and no return is computed: only figures already printed.

## What I change after the last feedback

- **The question comes from our own record,** not from published rules (round 9) and not from a new data set (round 10).
- **The reading of every trait stands here before the later figures are joined,** and the traits are sealed with a check sum before the join.
- **Depth before speed** (handbook, section 4, point 8, and the head's word during this round): the work itself is a trait too, and the ideas at the end come with their foundation, not as one-liners.

Searched in the memory: traits, predictors, held later, decay, out-of-sample, own record. Nearest: `x_records_power_and_multiplicity` and `x_expected_programme_passes` (how many passes luck gives), `ml_door_lot` (does the door turn good ideas away), `ca_merit_map` (published rules). Nobody asked which traits went with holding.

---

**Everything from here to the line "Sealed" was written before any later figure was joined to a trait.**

**What I knew, openly.** I am not blind. The order names four rules that held, three of them in coins, and the handbook and lessons I had to read print the later figures of about a dozen rules. So "coins held more often" is no expectation of mine and no find: the market is shown and left out in turn, never scored. The traits are read by somebody else (below).

## 1. What a row is

[`cross_asset-r11_rows.csv`](../notes/cross_asset-r11_rows.csv), 59 rows in 15 families and 5 markets, fixed before the traits.

- **In:** every rule of the knowledge base with a figure after cost on first years and one on other years that were frozen, closed or unread when the first figure was made.
- **Joined:** same signal on the same kind of market is one row, whatever the settings, fill, breadth or version. A joined row carries the **plain mean** of its members' figures, so no member is chosen by its height. Two books inside one test with different signals are two rows.
- **Out:** overlays and risk rules on other rows (`risk_layer`, `dip_overlay`, the fear-gauge overlays), books made of other rows (`portfolio_core`, `portfolio_multi`, `x_rebuilt_books`), reruns on better data of the same years (`_d1`, `_d2`), rules with one period only (`coin_options`, `meanrev_etf_book`, `pairs_coint` and others).
- A row falls out only if a figure is not printed anywhere; it is then named here.

## 2. What "held" means

**One measure:** the t of the later lead: the yearly lead over the rule's own yardstick after normal cost, divided by its error.
- Yardstick, in this order: the one the plan names (index, like shares, like mix), as the regression against it if printed; for a book with as much long as short: T-bills.
- If only a ratio a year is printed: times the root of the years. If only a range of 95 of 100: a quarter of its width is the error. If only the lead is printed: error from printed scatter, slope and the yardstick's scatter. The form used is noted in the row.
- Every t has the same luck in it (spread 1), whether two or eight years long. That is why t and not the ratio a year is the measure; the ratio stands beside it.

**One yes/no reading:** held = t of the later lead at least 1, above zero by more than its own error. By luck alone 16 of 100 worthless rules do that, nine of 59. It is a low line on purpose: with a high one nothing would be left to compare.

## 3. The traits and how each is read

Only from what stood written before the later years were opened: the frozen plan, the development result, the card.

| Trait | Reading |
|---|---|
| market, family | from the row list |
| holding time | days a position is held, middle |
| `bets_a_year` | positions opened a year, all names together |
| `breadth` | positions held at once, middle |
| `cost_share` | cost a year over gain before cost in the first years; no gain before cost: 2 |
| `cases` | separate cases in the first years: different days or weeks with a decision, like names on one day count once |
| `t_first` | t of the lead on the first years, measured as in section 2 |
| `best_year` | share of the best year in the whole gain of the first years; gain zero or below: empty |
| `years_published` | years from the oldest source the plan names to the first later year; no source with the rule: 0 |
| `forced_payer` | 0 nobody named or only "risk" or "behaviour"; 1 a group named that pays by choice or habit; 2 a group that must trade or pay, by rule, date or margin |
| `wall` | what keeps others out, as the plan says it or the market shows it: 0 nothing; 1 small size, short sale or trouble that slows others; 2 others cannot or may not |
| `neutral` | 1 as much short as long |
| `first_odds` | the chance the plan gives beforehand that the rule beats its yardstick; else empty |
| **Our work** | |
| `foundation` | 0 own idea, or sources known from summaries only; 1 one source read in its tables and sections; 2 two or more, one of them against |
| `links` | 0 only the end result was looked at; 1 at least one step of the reason was measured by itself before the later years (does the signal rank, does the payer trade then, does the price move in that hour) |
| `forms_tried` | looks counted before the later years |
| `long_search` | 0 rule written down before its first figure; 1 chosen among settings or forms on the first years; 2 winner of a search over many rules |
| `days_worked` | days from the first look to the opening of the later years |

## 4. What I expect, and the three scores

**Card score**, five traits that an idea without a price has too, equal weight, mean of ranks:

| Trait | Sign | Why |
|---|---|---|
| `cost_share` | minus | a cost is certain, a gain fades: what is thin to begin with is below zero after a little fading. Most of our rounds died here |
| `bets_a_year` | plus | many small bets leave less to luck in the first years, so the first figure says more |
| `years_published` | minus | known rules are traded away; the payment days died around their publication |
| `forced_payer` | plus | who must trade goes on paying when he knows it |
| `wall` | plus | without a wall a known gain does not wait |

The strongest of them by my guess: cost share, then wall. The weakest: bets a year, because it also brings cost.

**Work score**, the owner's suspicion, four traits: `foundation` plus, `links` plus, `forms_tried` minus, `long_search` minus. My guess: links a little, the rest hardly, because nearly all of our tests were done within days and so differ little in care. If they do not differ, the record cannot answer him, and that will be said and not read as "care does not matter".

**First figure alone:** `t_first`, plus. Kept apart because an untested idea has none. My guess: a weak link, 0.1 to 0.3.

**My odds before the join:** that the card score tells them apart beyond luck: 1 in 4. The work score: 1 in 8. The first figure: 1 in 3.

## 5. The judgement

[`r11_judge.py`](../../../../../../scripts/research/center/cross_asset/r11_judge.py), run once.

- Link = rank correlation between a score and the later t. Chance = its place among 2,000 shuffles in which whole families move together. Range = families drawn again. Then without each family and without each market in turn.
- **"Tells them apart"** needs all of: above 98 of 100 shuffles (three scores are asked), and above zero without any one family and any one market.
- **"A hint"**: above 90 of 100, and above zero without any one family and market. Else: **"nothing tells them apart"**.
- Traits that are not scored are shown one by one and prove nothing: among a dozen one looks good by luck.
- **Guide:** only the card score, unchanged, and only if it reaches at least "a hint". With a hint it may order the ideas, not admit or refuse one. Without one, ideas are named by reasons alone, and that is said.

**What can be seen at all** (made-up records, 59 rows in 15 families, likeness inside families, true leads spread by 0.7 errors; [figures](../notes/cross_asset-r11_invented.txt)):

| True link of score and merit | Link seen on average | Above 95 of 100 shuffles | Above 98 |
|---|---|---|---|
| none | -0.01, spread 0.15 | 7 in 100 | 4 in 100 |
| 0.3 | 0.16 | 35 | 22 |
| 0.5 | 0.26 | 62 | 47 |
| 0.7 | 0.39 | 91 | 85 |
| 0.9 | 0.49 | 98 | 95 |

So only a strong link is seen reliably, and a middling one in every second case. The shuffles are a little too kind (7 for 5, 4 for 2). A link of 0.3 or more in our table would be needed to speak of a guide at all. "Nothing found" will not mean "nothing there".

## 6. How the later figures are kept from the reader of the traits

1. A program writes one file a row with the frozen plan, the development result and the first-years block of the record, and leaves out every later block; sentences that name later years in old records are cut.
2. The quant fills the traits from these files only and seals the table with its check sum on this page.
3. Only then a second program fetches the later figures, and the judgement runs once.

Weak spot: the quant too has the desk's rules and notes in front of him, which name a few rules that held. The two traits with room for taste (`forced_payer`, `wall`) are therefore read a second time by the checker on the ten rows drawn by lot.

**Sealed** the first time 1 January 2027, 15:52:50 UTC (sha256 `53960dac90658d8d`), joined 15:54.

## 7. Mended before the judgement (the judgement had not been run)

The checker read ten rows drawn by lot (order by the check sum of seal and row name) blind and found faults of a kind ([his page](../notes/cross_asset-r11_checker.md)): printed t ignored in favour of a range, some wrong yardsticks, and payers of the coin books taken from knowledge-base text that had been **written after the read**. All rows were gone through for these kinds; 127 cells in 30 rows changed ([list with reasons](../notes/cross_asset-r11_mended.csv)). Sealed again 16:08:46 UTC (`b3943c17a55aecee`).

This mending came after the later figures had been fetched, so it is not blind. Therefore, fixed before the judgement:

- The four classes (`forced_payer`, `wall`, `foundation`, `links`) were read a second time in all 59 rows by a fresh reader who saw only the files without later years. **The value used is the mean of both readings.**
- **Yardstick:** where a plan names a rival rule first, index or like shares count (`trend_factor`, `learned_weights`). `muni_january` and `tsy_eom` stay on the index on both sides, because the bond figure is printed for the first years only. `season_sectors`: the all-year mix.
- **t not of the same form on both sides:** `xa_trend`, `risk_mix`, `coin_trend_long`, `futures_eight`, `same_month`. They stay in.
- **Beside the judgement, deciding nothing:** without these five rows; with the first, unmended table; with the classes of each reader alone; only the rows with a lead above zero in the first years (the rules that looked good).

The two readers agreed on the payer in 53 of 59 rows, on the wall in 56, on the sources read in 48, on the links only in 38 (rank link 0.37): **whether a mechanism was looked at step by step cannot even be read reliably from our pages.**

**End of what was written before the judgement.** Run once, 1 January 2027: [output](../notes/cross_asset-r11_judgement.txt) on [the table](../notes/cross_asset-r11_judged.csv).

---

## 8. Result: nothing that stands on an idea card tells them apart

59 rules. **Later lead above zero: 29 of 59. Mean t of the later lead -0.05**, after 0.81 on the first years. What our rules led by when we chose them was gone afterwards, on average all of it. Held by the line of section 2: **15, where luck alone gives nine.**

| Score | Link with the later lead | 90 of 100 | Above so many of 100 shuffles | Without any one family | Without any one market | Word |
|---|---|---|---|---|---|---|
| **Card** (cost, bets, age, payer, wall) | **-0.08** | -0.29 to 0.17 | 30 | -0.16 to -0.02 | -0.13 to 0.05 | **nothing** |
| **Our work** (sources, links, forms, search) | **-0.17** | -0.41 to 0.10 | 12 | -0.27 to -0.10 | -0.18 to -0.09 | **nothing** |
| **First figure alone** | **0.24** | 0.05 to 0.39 | 96 | 0.20 to 0.31 | 0.18 to 0.25 | **a hint** |

- **My five expectations, one by one:** cost share -0.24 (the expected sign), bets a year -0.20 (wrong sign), age 0.02, payer who must 0.01, wall -0.30 (wrong sign). The two I thought strongest were cost and wall; the first is a little right, the second points the other way.
- **Beside it, deciding nothing:** card score -0.03 to -0.08 and work score -0.03 to -0.19 in all five readings (each reader alone, unmended table, five rows of unlike form left out, only rules that looked good). The first figure 0.22 to 0.26 in all five. The mending did not make the answer.
- **The first figure, in plain counts:** of twelve rules with a first t above 2.5 five held, of the other 47 ten. A strong first figure is worth a little; seven of the twelve did not hold.
- **By market:** US shares 3 of 25 held, mean t -0.59. Funds and indices 7 of 19, +0.48. Coins 3 of 11, -0.15. Currencies and futures 2 of 2. Europe 0 of 2. Not an expectation of mine and not tested; the yardsticks differ too (many fund rows stand against the index, and several of them simply hold gold, bonds or technology).
- **What can be said against a "nothing":** a link of 0.3 between score and merit would have been found in only 22 to 35 of 100 cases, one of 0.7 in 85 to 91. So no strong guide was missed; a weak one may exist.

**So there is no guide, and point 4 of the order falls away as it was meant:** the ideas below are ordered by reasons, not by the table.

[Output of the readings beside it](../notes/cross_asset-r11_beside.txt).

## 9. What I saw afterwards: the first odds

Not one of my three questions. I had listed the trait but expected nothing of it, so this is a find after the fact.

**The chance a plan wrote down before its first figure goes with what came later: 0.63 on 34 rows** (90 of 100: 0.38 to 0.76; above 99.95 of 100 in 20,000 shuffles). A second reader who had seen no result read them again: 0.53 on 31 rows, above 99 of 100; where both read one, they agree. It holds inside US shares (0.64 on 16) and without the mixes (0.49), and it is not the first figure in disguise (0.54 is left when that is taken off). [Figures](../notes/cross_asset-r11_odds.txt).

| Chance written beforehand | Rules | Ahead of their yardstick later | Held |
|---|---|---|---|
| under 20 in 100 | 8 | 2 | 1 |
| 20 to 39 | 13 | 4 | 1 |
| 40 to 49 | 5 | 4 | 0 |
| 50 and more | 8 | 7 | 5 |

**Why this is no proof of foresight.** In 43 of 59 rows the plan itself says or shows that its writer had already read something about the later years (records of the desk, public results of like funds). The writers of these plans are language models that have read about those years anyway. So the odds may be memory. Only on months to come can memory and judgement be told apart.

**What it is good for all the same:** whoever writes a plan seems to know more than he puts to use. Plans with odds under 40 in 100 took 21 reads of later years for two rules that held.

## 10. Is it our haste? (the owner's question)

**The record cannot acquit us and cannot convict us, because there is no slow work in it to compare with.**

- From the first look of a rule to the opening of its later years: in eight old records both spans were computed in one go; of the other 51 **half took under half an hour, three quarters under four hours, the longest four and a half days.** (From the register of looks and the time stamps of the reads; for 25 of the 59 partly an estimate from page dates. Reading and writing the plan came before the first look and is not in it.)
- For 27 or 28 of 59 rules no source had been read beyond a summary, by both readers. Two sources read properly, one of them against: 11 by one reader, 17 by the other.
- Rules with more reading and more links did not hold more often (-0.20 and -0.14, both within luck). That says nothing about work of a week: nobody here has done any.
- **Of 89 rejected cards 64 were closed without any return read and with the mechanism still open;** 32 fell to a count, 22 to cost, 13 to a source's figures ([list](../notes/cross_asset-r11_closings.csv), sorted by the quant from the decision texts).
- What does speak for slower work: our first figures are strong in the mean and worth nothing in the mean afterwards. Finding is not our trouble, understanding is not shown.

**To be able to answer it in some months:** every card and plan carries three things from now on, written before the first figure: the first odds, the number of sources read in full, the links looked at one by one. With some 30 new reads the question can be put again on rules whose later months nobody knew. This is a proposal to the head.

## 11. Dropped too quickly

Four, not five; for the others I looked at the reason was fair. All four were closed within a day or two of being written down.

| Idea | How it was closed | What stayed open | A fair chance would be |
|---|---|---|---|
| [`ca_shared_owners`](../../../ideas/ca_shared_owners.yaml), coins with the same owners (my own round 10; I advised closing) | by the money of the owners we can see, and because every likely answer of the gate ended the round | the map is the steadiest thing ever measured here (0.60 from month to month) and never met a price; owners or mere themes was named the main doubt and not asked | half the coins by lot, 2021 and 2022: links by owners against links by like price movement, then what a sister does after a loss, day by day, both directions shown as learning. The sign may be chosen there, once. 2023 and 2024 left alone |
| [`cr_perp_share`](../../../ideas/cr_perp_share.yaml), coins traded mostly as perpetuals | by opinion: "nobody is forced"; no source was looked for then (one search of mine tonight found none) | everything. 54 in 100 at full size, cheap to hold, data here | sources first; then who trades where: does the share rise before falls, with loans, with new listings; only then a book |
| [`cr_dilution`](../../../ideas/cr_dilution.yaml), coins whose supply grows | the release dates were bad, so the whole idea went | slow growth of supply by reward was never separated from releases | together with idea 2 below: the reward is the dilution, seen from the other side |
| [`ca_tax_sales`](../../../ideas/ca_tax_sales.yaml), staff shares sold for the tax | by arithmetic on the size of the push | 5,984 known days with a real sale, and nobody looked whether the price moves on them | first only the days known afterwards: is there a push and does it come back? If not, closed for good after one evening |

`ef_new_holders` belongs here too (closed by a count); it stands among the five below. Not on the list although tempting: `ef_deposit_rank`, `cr_low_bid`, `ef_deal_pins`, `mo_semis_close`: they had their look and a fair comparison.

## 12. Five ideas that never met a price

Ordered by reasons and first odds, **not by a guide**. Sources, chain of links, workshop, part left alone and bills of each: [`cross_asset-r11_ideas.md`](../notes/cross_asset-r11_ideas.md).

| | Idea | For | Against | First odds |
|---|---|---|---|---|
| 1 | [`ca_position_changes`](../../../ideas/ca_position_changes.yaml): each week against the hurried in goods futures | 0.30% a week after the report is out (t 3.6), stronger in later years, repeated by a second author; data here since 1992; we only ever used the level, which the source says works the other way | no cost in any source, may be last week turned round, contracts large for a small account | 1 in 5 |
| 2 | [`ca_staked_hedge`](../../../ideas/ca_staked_hedge.yaml): locked coin against its perpetual | the lock is a real wall, the payer is named, the first question needs no price | the plain trade lost in the read; reward rates are missing | 1 in 4 for 3 points above bills |
| 3 | [`ef_new_holders`](../../../ideas/ef_new_holders.yaml): coins cheap for their users | two papers for, a third now published; 172 weeks of transfers here instead of 24 blocks | small in large coins; our coin rankings fade from 2024 on | 1 in 10 |
| 4 | [`ca_index_loan_demand`](../../../ideas/ca_index_loan_demand.yaml): borrowed money crowding into index futures | good journal, 5 to 6% a year, cheap to trade | one paper by sellers, abstract only, close to the closed line of carry | 1 in 8 |
| 5 | [`ca_fallen_angels`](../../../ideas/ca_fallen_angels.yaml): bonds thrown out of the good class | the clearest forced seller of all | one fund, half a point to two points above junk bonds, no long round | 3 in 10 |

**My advice:** 1 and 2 for long rounds. Both have a first question that costs an evening and can end them. A sixth choice with equal right is `ca_shared_owners` with a fair chance.

## 13. Limits, and a slip

- The readers of the traits were not blind: desk notes name some rules that held, and the table was mended after the fetch. What speaks for the answer is that it is the same before and after.
- The later figures are not independent: same years, same markets. Families move together in the shuffles; the shuffles are a little too kind (section 5).
- t for `reversal_open_funds` is derived, `same_month` rests on published portfolios of 1932 to 1962.
- **My slip:** I asked nber.org and acfr.aut.ac.nz once each although both stand on the closed list. Both refused; nothing was read there.
- More hands than the order foresaw: one quant, the checker, and a fresh second reader, because the quant had seen results.

## What the next round should do

Idea 1, link 6 first: take last week's return out of the change of positions and see what is left, on half of the goods to 2014.

## Feedback of the head

**Closed on 1 January 2027: no guide, and the best answer to the owner's doubt that the record can give.**

- **Good:** five traits fixed before the join, whole families moved together in the shuffles, the size that could be seen at all stated first. The sentence that the first odds may be memory and not foresight. The checker's ten rows that led to 127 mended cells, and the unmended table kept beside it.
- **What I take from it:** (1) 3 of 25 rules on US shares held; a new one needs a very good reason. (2) For nearly half of our rules nobody had read a source beyond its summary, and half went from the first look to the later years within half an hour. The owner's impression was right about the way of working; whether slower work holds better nobody here can know yet. (3) A strong first figure is a hint (0.24) and no more.
- **Becomes a rule:** every card carries, written before the first figure, its first odds, the number of sources read in full, and the links of the chain looked at one by one. After some 30 new reads the question is asked again.
- **Weak:** the closed list was asked twice by mistake; a program that fetches pages should look into that list by itself.
- **Chosen for the long rounds:** `ca_position_changes` now, `ca_staked_hedge` next if its rates can be had. `ca_shared_owners` gets its fair chance after them: I had closed it on the lead's advice and mine, and the page is right that it never met a price. `ca_index_loan_demand` lies too close to the owner's closed line.

