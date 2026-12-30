# momentum-r05: the source of the page views

Data engineer, 30 December 2026. All pages read that day. Nothing loaded. No call to the page view interface, Wikidata query or MediaWiki api.php.
Short names: WT = https://wikitech.wikimedia.org/wiki/ , AQS = https://doc.wikimedia.org/generated-data-platform/aqs/analytics-api/ ,
FW = https://foundation.wikimedia.org/wiki/Policy: . "Summary" = read through a fetch tool that paraphrases; "full" = the page text itself.

## Verdict
**Blocked for now (contact detail), and usable with limits afterwards.** Not good enough to prove anything live on 2025-26 (history rewritten).
The data index has no page views or other attention series (searched: wiki, pageview, attention).

## 1. Terms, robots, licence, limits
- Licence: CC0 for all analytics datasets (dumps.wikimedia.org/legal.html, full; AQS documentation/access-policy.html, full).
- Contact. FW Wikimedia_Foundation_User-Agent_Policy (full): bots "please send" an agent "supplying some way of contacting you" (mail, website or wiki user).
  FW Wikimedia_Foundation_API_Usage_Guidelines (full): operators "must: Follow the User-Agent policy". AQS access policy (full): header required, contact "can" be in it.
  dumps.wikimedia.org front page (full): "we are now enforcing" that policy for dump downloads; 3 connections per IP; violators may be blocked.
  **So a contact is a written condition of both routes. Not worked around. Owner decides.**
- Limits (mediawiki.org/wiki/Wikimedia_APIs/Rate_limits, full): 200 requests a minute with a compliant agent, 10 unidentified, at most 3 at a time.
- Robot policy (WT Robot_policy, full): use dumps where possible, one connection on other wikimedia.org services, "Honor every directive in our robots.txt".
- robots.txt: wikimedia.org redirects to www.wikimedia.org/robots.txt, which is 404 (no rule). dumps: 404. **en.wikipedia.org: disallows /w/, /api/, /wiki/Special:.**
  **query.wikidata.org: disallows /sparql.** The robot policy also gives rates for api.php, so the two texts disagree. Under our rule the ban holds.
- For the map: no api.php, no SPARQL, no Special:Log. Use dumps (page, redirect, logging tables; Wikidata entity dumps). Sizes not read.
  The front page says the old XML dumps end in January 2027 ("MediaWiki Content File Exports" replaces them).

## 2. When is day D known?
- Interface (AQS documentation/troubleshooting.html, full): loaded after the day ends, "usually done within a few hours, but can take 24 hours or more".
- Dump files, time in the listing: user file of 22 to 29 Dec 2026 written 03:03 to 04:26 UTC of D+1. June 2021 files: about 01:00 of D+1.
- Seen only in listings; worst case not measured. No delay list found; the docs name the analytics mailing list.

## 3. Are past figures corrected later? Yes.
| Days | What | Repaired? | Source (WT unless said) |
|---|---|---|---|
| from 2015-05-01 | current page view definition starts; underscore fix backfilled 2015-08-31 | yes | Data_Platform/Data_Lake/Traffic/Pageview_hourly (summary) |
| before 2020-04-29 | no "automated" class: such traffic is inside "user"; not applied back | no | AQS changelog.html (full); no automated file in 2015-07 and 2018-06 listings |
| 2016-07-20 to mid-Aug 2016 | main pages inflated (Chrome 41) | no | phabricator T141506 (summary) |
| 2016-10 on | some 200 answers became 404, about 6 million views a month fewer | no | Pageview_hourly |
| until 2019-04-23 | titles with a plus sign not counted (start not stated) | not stated | Pageview_hourly |
| 2019-04-01 | one hour partly lost | not stated | Pageview_hourly |
| from 2020-05-18 | views from new app versions missed; definition fixed July/Aug 2020 | no | phabricator T256516; Pageview_hourly |
| 2021-06-04 to 2022-01-27 | loss: world 2 to 4%, later 5 to 8%; **US 5 to 9%, later 15 to 21%** | no | .../Data_Issues/2021-06-04_Traffic_Data_Loss (summary) |
| 2023-01-08, 08-14 UTC | loss at one site, about 3% of its traffic | no | .../Data_Issues/2023-01-08_Webrequest_Data_Loss |
| 2024-10 | a webrequest loss is listed; its page gave 404 | not found | .../Data_Issues |
| 2025-03-20 to 2025-08 | bot flood; user views lowered up to 15.5% (May) | rewritten Aug to Oct 2025 | .../Data_Issues/2025-06-03_May_2025_spike_in_bot_traffic |
| 2025-05-11 to 2025-07-23 | two servers silent, about 2% lost | no | .../Data_Issues/2025-06-30_Haproxykafka... |
| 2025-11 | bot flood, up to 10% | **no, raw data deleted** | .../Data_Issues/2026-06-10_Nov_2025_spike_in_bot_traffic |
| 2025-12 to 2026-03 | same flood | rewritten April/May 2026 | same |
| 2026-06-20 to 2026-10-26 | new bot detector (KAPOW) applied back | rewritten November 2026 | .../Data_Lake/Traffic/BotDetection (summary) |
| 2026-07 | Wikidata only, bot flood | no | .../Data_Issues/2026-10-16_Jul_2026_spike_in_Wikidata_bot_traffic |
- Monthly dumps follow the rewrites by their file dates: June 2025 dated 3 Oct 2025, June 2026 dated 19 Nov 2026. Whether daily files are redone: not found.
- Days with missing files: not checked (needs every month's listing). https switch (June 2015) lies before the series.

## 4. Redirects and renames (from documentation; not tested, no call made)
- A view counts for the title asked for; a redirect's views are not added to the target (AQS concepts/page-views.html, summary).
- A move leaves a redirect. So the history before the move sits under the old title, and the new title starts at the move. A series breaks at each rename.
- Old titles: move log and redirect table, from dumps (see 1). The redirect table alone has other spellings too and no dates.
- The dumps carry a page id per row (pageview_complete/readme.html, full). A page keeps its id when moved, so summing by id may join the two. **Untested.**
  Limits: some rows have no id (readme's known issue); apps had none before March 2026; delete and re-create gives a new id.
- The planned test on two or three known renames was not run.

## 5. Zero views
- Troubleshooting page (full): zeros are left out; "404 means zero or not loaded"; the interface cannot tell them apart.
- So "no article", "no views" and "not loaded" look alike. Existence must come from page creation and move dates. In the dumps a missing row is assumed zero only on a day whose file exists.

## 6. Size, and agent=user
- **No article sample was taken** (contact condition). No bytes per article or seconds measured.
- Listing: daily user file 443 to 500 MB; monthly user file 2.47 GB (July 2015), 2.63 (June 2018), 2.39 (June 2021), 4.41 (June 2025), 5.44 (June 2026).
  All 138 months: roughly 500 GB streamed (from five months, an estimate). One file at a time, about 6 GB in flight.
- Kept: 6,000 articles x 4,200 days = 25 million rows at most; under 1 GB (arithmetic). `disk 8`: enough (98 GB free).
- Whether monthly files hold the figure of each day: the readme describes only the daily format. Check before step 2.
- By interface instead: 6,000 titles = 6,000 calls (more with old titles), about 30 minutes at 200 a minute if compliant.
- agent=user is the right filter (spider = self-declared bots, automated = heuristics). It is not one thing over time (see 3).
  Automated file beside user file: 0.14 against 0.48 GB (1 June 2021), 1.86 against 0.49 GB (29 Dec 2026). File sizes, not views per article.
- Mobile and app views are inside all-access; keep all-access.

## 7. Second source
- Not done. A daily file is above 300 MB, so none was loaded.
- Proposal after a yes: stream one daily file through a filter that keeps only about 30 titles (nothing large on disk), compare with the interface.
  Same maker: this tests our reading, not the truth of the count.

## 8. Delay rule for a backtest
- A rule trading at 00:00 to 01:00 UTC on day T must use views **up to day T-2 only**. Day T-1 has just ended and is not out (first files about 03:00).
- T-2 was out on T-1 unless loading took more than about a day. Show T-3 as a check.
- A US share rule filled at the close of T (signal through T-1, lag 1): T-1 is out early on T, normally.
- Even with this delay, a backtest reads today's version of the figures, not the one of that day.

## Faults to carry into the round
1. History is rewritten and its "user" class changes meaning (April 2020; 2025-26). A level or a jump against the past can be the filter, not the crowd.
2. The June 2021 to January 2022 loss is large for the US and hits the last year of the share window.
3. A rename splits the series; the map must hold titles by date.
