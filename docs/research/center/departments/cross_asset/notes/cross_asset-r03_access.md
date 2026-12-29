# cross_asset-r03, step A: which sites a program may read (perpetuals on shares, indices, metals, oil, currencies)

29 December 2026. Plain curl, agent `research-script/1.0`. robots.txt first, then the terms page; no data loaded. Terms pages were found by web search.
"Copy" means a private copy, never committed. "Publish" means finished figures of our own, never a price series (handbook).
The terms were searched for the clauses on automated access, storing and use, not read line by line (Binance Vision terms: read in full).

## Table

| Site | robots.txt | Terms (quoted, read 29 Dec) | Program may read | Copy | Publish |
|---|---|---|---|---|---|
| data.binance.vision | none (404) | Vision Dataset Terms 1.1, 21 Dec 2026: CC BY-NC-SA 4.0 plus "personal trading on your own account"; 7.2 no scripts "designed to circumvent rate restrictions" | yes | yes, non-commercial or own trading, never passed on | charts and aggregates, per FAQ 15 (desk reading, not reread) |
| github.com/binance/binance-public-data | `*`: `/raw/`, `/tree/`, `/commits/`, archives barred; `/blob/` open | the repository's TERMS_AND_CONDITIONS.md is the same version 1.1 | yes, single `/blob/` pages | terms text only | - |
| www.binance.com | `*`: `/bapi/`, `/api/`, `/fapi/` barred | terms page answered **202 with an AWS WAF challenge** (captcha): not read | **no, closed** | no | no |
| developers.binance.com | none (404) | not read | **no**: same site as above (my ruling) | no | no |
| fapi.binance.com | bars `/` for named search engines only, no `*` group | not read | **no**: same ruling. The head may see it otherwise | no | no |
| hyperliquid.gitbook.io | open; content signal ai-input=yes, ai-train=yes | no terms page of the docs found | yes | yes, notes and pages | facts, with source |
| api.hyperliquid.xyz | none (404) | not reread. Desk reading of masters (masters-r02): use is consent, "bots only beyond reasonable use" barred; crypto-r03 could not read app.hyperliquid.xyz/terms (script-built) | yes, under the stated rate limits | yes (as the desk already does) | finished statistics only |
| docs.trade.xyz (xyz) | `*` allowed, but **ClaudeBot, anthropic-ai, Claude-Web barred from `/`**; content signal ai-train=no, use=reference | trade.xyz/terms (6 Sep 2026) 4.1.5 bars "data mining, robots, scraping" of the "Interface", defined as app.trade.xyz | **no**, by the desk's habit of treating a bar on Claude bots as closed | no | no |
| app.trade.xyz | not fetched | as above | **no** | no | no |
| docs.entropy.io (io) | open; ai-input=yes | none found | yes, single pages | notes only | facts, with source |
| docs.ventuals.com (vntl) | open; ai-input=yes | app.ventuals.com/terms is script-built, not readable | yes, single pages | notes only | facts, with source |
| kinetiq.xyz (km, mkts) | open | /legal/terms (15 Sep 2026): licence "for personal, non-commercial purposes only"; "unauthorized bots" listed as harmful | yes, single pages | notes only | facts, with source |
| paragon.trade, docs.paragon.trade (para) | open | paragon.trade/legal/terms-of-service (21 Dec 2026): no "robot, spider, crawler, scraper"; content may not be "stored in any retrieval system" | **no, closed** (only the terms pages read) | no | no |
| usefelix.gitbook.io/docs (flx) | open | none looked for; a search excerpt says Felix perpetuals were shut in June 2026 | yes, single pages | notes only | facts, with source |
| hyna, cash | - | operators' documentation not looked up | not judged | - | - |
| registry.opendata.aws, bucket aws-public-blockchain | none (404 both) | not reread: ca_hl_accounts, 29 Dec: "No AWS account required", no licence for the tables | yes | yes | finished statistics only |
| arxiv.org | `/abs`, `/pdf`, `/html` open, delay 15 s; `/search`, `/api` barred | API terms: "Retrieve, store, and use the content of arXiv e-prints for your own personal use, or for research purposes"; Robots Beware: no "indiscriminate automated downloads" | yes, single papers | yes | cite; e-prints not passed on |
| www.pyth.network, docs.pyth.network | all allowed | terms-of-use answered 404: not read | yes, single pages | notes only | facts, with source |
| www.blockscholes.com | `/api/` barred; ai-input=yes, ai-train=no | /legal/terms-conditions is a subscriber contract ("solely for your own personal use"); no clause on scraping the public site found | yes, public articles only | notes only | facts, with source |
| research.4pillars.io | `/api/`, `/ko/ir`, `/en/ir` barred | none found | yes, single pages | notes only | facts, with source |
| talos.com, financefeeds.com | open (financefeeds: search, feeds, `?p=` barred) | none found | yes, single pages | notes only | facts, with source |
| crypto.com, onekey.so | `*` open for articles | not read (OneKey has terms on help.onekey.so, not opened) | head to rule; I would read single articles | no copy | facts, with source |
| ideas.repec.org | `/cgi-bin/` barred | none found | yes, abstracts | notes only | facts, with source |
| www.bis.org | paper and terms pages open, `/search/`, `/sites/default/files/` barred | "download, display, print out, photocopy or redistribute any BIS Material for non-commercial purposes" | yes, not under the barred paths | yes, non-commercial | yes, non-commercial, BIS cited |
| www.federalreserve.gov | none (404) | "in the public domain and may be copied and distributed without permission" (third-party material excepted) | yes | yes | yes |
| www.theblock.co | open for `*` | no "systematic or automated data collection" except by their MCP server, results "only to answer that user's request", no database | **no, closed** | no | no |
| dune.com | open for `*` | terms page answered **403** | **no, closed** | no | no |
| risingcap.substack.com | bars Claude bots from `/` | substack terms bar scraping (crypto-r03) | **no, closed** | no | no |
| papers.ssrn.com | `*` delay 5 s | 403 in crypto-r01 | **no, closed earlier** | no | no |
| messari.io, blockworks | - | 429 in crypto-r02 | **no, closed earlier** | no | no |
| cryptoslate.com | open | a page answered 403 in crypto-r01 | **no, closed earlier** | no | no |
| www.bitmex.com | none (404) | unreadable in crypto-r03 | **no, closed earlier** | no | no |

## Binance terms of 21 December on shares and metals

Nothing names shares, metals or TradFi contracts. 2.2 describes the sets as "public digital asset trading records"; 5.2: third-party data "may be subject to separate proprietary rights". Whether the files of TSLAUSDT or XAUUSDT fall under the grant is therefore not said either way.
1.2 and 1.4: using the archive counts as accepting the general Binance Terms of Use, which stay unread (now closed by the challenge). This holds for the archive the desk already uses; the head may want the owner to know.

## Closed

binance.com (www, developers, fapi), app.trade.xyz and docs.trade.xyz, paragon.trade and docs.paragon.trade, theblock.co, dune.com, risingcap.substack.com, papers.ssrn.com, messari.io, blockworks, cryptoslate.com, bitmex.com.

## Open

data.binance.vision, github (`/blob/` only), hyperliquid.gitbook.io, api.hyperliquid.xyz, the AWS bucket, arxiv.org, bis.org, federalreserve.gov, ideas.repec.org, and for single pages: entropy, ventuals, kinetiq, felix, pyth, blockscholes, 4pillars, talos, financefeeds. crypto.com and onekey.so: head to rule.

## Slips

- robots.txt asked of sites earlier rounds had closed (messari.io and the two blockworks hosts, papers.ssrn.com, cryptoslate.com, risingcap.substack.com, www.bitmex.com): I did not check the earlier rounds first. No page of them was opened.
- One page of docs.trade.xyz (General Disclaimer) was fetched although its robots.txt bars Claude bots; I saw the list and judged it by the `*` line before checking the desk's habit. Nothing of it is used beyond the link to the terms.
- Web search (not a fetch from the site by us) showed excerpts from closed sites; none is used as evidence.
- No page asked a reader to do anything that was followed (GitBook pages offer an assistant and `.md` copies; not used).
