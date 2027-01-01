# masters-r11: the skeptic on the plan

1 January 2027, before the run. No mean lead, t-value or return of a real fund or kind was computed or seen. Every figure below was computed by me unless marked *read* or *suspected*. Real leads: swings only, mean out first. Made-up funds: a known mix of plain funds plus 10% own swing a year, real launch and end dates, true lead zero.

**Verdict: stands with these limits. Do not run before faults 1 to 4 are mended.** The arithmetic is sound; the sorting of one kind, the first half year and the alarm are not.

## Faults, by weight

**1. "Bought with a floor" is mostly another kind.** `r11_kinds.py` line 27, `(?<!MSCI )HEDGED EQUITY`, catches funds protected against a *currency*. 29 of its 204 lines say "hedged equity", 22 of them with a region or the word currency. Currency-protected funds are about 65% of the kind's weight to 2018 and 54% over its life. `PROTECT` also draws in 4 inflation-protected bond funds. Without these lines the kind starts in October 2015 and not 2008, and has 6.2 years and not 13.2.
*Repair:* take `HEDGED EQUITY` out of line 27 when the name has a region or currency word; put `(?<!INFLATION[- ])` before `PROTECT`. Rerun sorting, counts and luck.

**2. The first half year compares with the wrong amount of market.** `word_mix` (`r11_leads.py` 36-53) gives every US name 100% SPY, also target-date, floor, hedge-fund and low-swing funds. Made-up funds holding half the market get -7.8 points a year in those weeks, 60/40 funds -3.8. In the real swings, at an assumed 12% a year for the market, this moves a kind's whole-life lead by:

| Kind | Points a year |
|---|---|
| bought with a floor | -0.8 |
| hedge fund copies | -0.7 |
| low swing, picked by a manager | -0.6 |
| fixed mixes, trend filter | -0.5 |
| currency-protected shares | **+0.9** |
| volatility sold | **+3.3** |

So the page's reason ("they held less market than their past said") is wrong for low swing: after the first half year the narrow menu leaves +0.02 there, the first half year alone -0.08. It hits the one kind for which the literature has hope.
*Repair:* for the first 26 weeks, fit the fund's own swings in those same weeks, mean out, on the **narrow** menu, for both menus. No lead enters. On made-up funds the error falls from -7.8 to +1.1 and from -3.8 to +1.5. **Not on the wide menu:** 24 funds on 26 weeks gave -3 to -6. It is a yardstick for judging, not a mix one could have held then; say so.

**3. The yardstick flatters US kinds by about half a point, and the alarm cannot hear it.** After week 26 made-up US funds with no lead show +0.5 to +1.1 (error 0.1 to 0.4), funds abroad 0 to -0.4. Thin trading adds to it: real leads lean on *last* week's market (0.02 to 0.04 for most kinds, 0.07 for options sold), about +0.2 to +0.8 a year; bouncing prices in a weekly equal average add at most 0.1 to 0.4 for most, 0.8 for high income.
The "7 of 100 by luck" holds only without this. **If all kinds are flattered by 0.5, some kind passes in 20 of 100 draws; by 1.0, in 46.** The control "a plain kind passes" sounds in 1 of 100 cases at 1.0 and 8 at 1.5 (fee of 0.4 assumed).
*Repair:* (a) a kind must also lead by 2 points over the average lead of four plain kinds (bonds, country, sector, size), same weeks, whenever that average is above zero; (b) alarm with a number: if that average is above +0.5, nothing passes; (c) the check on funds above one million dollars a day belongs in the pass rule, not after it.

**4. 2.25 is a little low for skewed kinds.** The coin keeps the error fixed and makes losses and gains alike. Drawing blocks with replacement and measuring the error anew, the best of 30 passes 2.25 in 14.8 of 100 draws, not 10; the line is 2.46, or 2.38 without volatility sold. Volatility sold alone: 3.2 in 100 against 0.5 by the coin.
*Repair:* line 2.5. Count volatility sold (error 12 points) but do not judge it.

**5. One block can make a kind.** Four weeks of October 2008 are 61% of all the scatter of "picked by a manager" and move its yearly lead by 1.2 points; 7 funds lived then. The mending of faults is switched off on wild days (line 69), so a faulty price there would stay (*suspected*; I did not find out whether this block is one).
*Repair:* a pass must hold without the kind's largest block.

**6. Other wrong names.** In my 44 judged names 6 are clearly in the wrong kind (14 in 100; range 5 to 27) and about 5 arguable: a carbon price fund under good conscience, an "ex-dividend" fund under high dividend, a cash-flow rule under managers, a bond fund and a several-factor fund elsewhere. 8 carbon price lines have 10% of the weight of "good conscience" and lift its weekly scatter from 0.93 to 1.27. Of 14 names on the plain side about 5 belong to a kind.
*Repair:* carbon prices to raw materials; `EX-DIVIDEND` out of dividends. The rest is noise: leave it and say it.

**7. (b) and (c) decide nothing.** If (a) is no the round stops, whatever they say; one of the three says yes by luck in 23 of 100 draws. Write them as description, or name the decision.
**A pass at 2 points decides little too:** 2022 to 2026 would see it in 27 of 100 cases (*read*, page). Say now: no closed year is opened for a kind whose chance there is under 50 in 100 at half the lead shown.

**8. The step `real` is not written** (`r11_luck.py` 129). The code that gives the verdict has been seen by nobody. Write it, run it on made-up kinds with a planted lead of 0 and 4, then ask for the word.

## Checked, in order

1. *Time.* All prices after 26 June 2015 changed at random: 0 of 38,257 earlier fund weeks moved. The fit stops the week before; the bill rate is the week before's; a fund enters on the past week's trading. 4.7% of week ends have no trade that day, so a few first prices are a day or more old: small. The closing cost is charged once, on the last week.
2. *Pay-outs* are inside: 11.6 a year for the middle plain bond fund, 4.0 high dividend, 11.7 options sold; no step downwards.
3. *Worse of two menus* is treated alike in luck and in truth; a planted 2 points reads back as 2.00. Halves are cut by the same function. The narrow menu alone would hand technology +4.8; the wide one +0.9. That guard works.
4. *Four weeks a block* is long enough: at 12 and 24 weeks the line is 2.14 and 2.24. Nature and energy themes remember longer (variance three times at a year, wide menu).
5. *Attack that failed:* thin trading as a main cause. Only 4.4% of fund days have no trade; at that share made-up leads hardly move.

## Not checked

Funds that changed their rule or name; the 1,030 mended faults one by one; whether the mixed-up kinds change the other kinds' counts; the papers; the plain and unsorted side beyond 14 names. 12% a year for the market is my assumption. All names seen: 58. While looking for price faults I saw about 30 single fund weeks beyond 20 points, own mean removed, by kind and without names.
