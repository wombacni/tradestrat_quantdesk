# momentum-r03, step 1: access only

29 December 2026 (date as given to the session). Plain curl, agent `research-script/1.0`, one request to a host at a time: robots.txt first, then the terms
page where one was found (by web search). No paper page or PDF was requested. Questions: A (spreads of smaller US shares 1998-2015;
Nasdaq volume double counting), B (momentum by size, long side, few names).

## Hosts: proposed open

| Host | robots.txt | Terms (read 29 Dec) | Decision | Paper expected there (from search result lists, none opened) |
|---|---|---|---|---|
| mysimon.rochester.edu | `*`: allows `/novy-marx` and favicon, bars all else | none found; no other path on this host may be requested | open, **`/novy-marx/` only** | Novy-Marx, Velikov, taxonomy of anomaly trading costs (draft of August 2015) |
| pages.stern.nyu.edu | `*`: bars only one recruiters folder | no site-wide terms found (program pages only) | open | Hasbrouck, effective costs from daily data (JF 2009 / 2006 draft) |
| site.warrington.ufl.edu | `*`: bars wp-admin and two news folders | none found for the college (a UF privacy policy only, not opened) | open | Ritter, IPO turnover file with the Nasdaq volume divisors after Gao and Ritter 2010 |
| www.bauer.uh.edu | `*`: bars calendar, directory and some other folders, not faculty pages | none found (university computing policies, not opened) | open | Lesmond, Schill, Zhou 2004, momentum after costs; Gibson, Singh, Yerramilli on decimals |
| www.johnhcochrane.com | one group for named AI bots (incl. ClaudeBot, anthropic-ai) **and** `*`, same rules: bars /config, /search, /api, /static and query forms; files not barred. So AI agents are not treated worse than others | none looked for (personal page) | open | Fama, French 2008, Dissecting anomalies |
| www.kellogg.northwestern.edu | `*`: bars some folders, none of the faculty htm pages | `/policies.aspx` redirects to `/the-experience/policies/`: an empty heading page, only a privacy link | open | Korajczyk, Sadka 2004, are momentum profits robust to trading costs |
| www.lehigh.edu (terms on www2.lehigh.edu) | lehigh: `*` all allowed. www2: names ClaudeBot and allows it | www2 `/about/service-agreement`: use for lawful purposes; download "for User's personal use only"; no copying, redistribution or publication beyond that; use counts as consent. Nothing on programs seen in a keyword search | open (consent by use) | Xu and coauthor, idiosyncratic volatility and momentum (volatility within winners) |
| host.kelley.iu.edu | none (404) | none found for this host | open | Holden and coauthors, how well daily spread measures match trade data |
| leiq.bus.umich.edu | `*` with no rule: all allowed | none found | open, low priority | Dittmar, Kaul, Lei on momentum |

Cleared in earlier rounds, no second look (cross_asset-r03_access, masters-r03): **www.federalreserve.gov** (Chen, Velikov FEDS 2020-039, effective spreads),
**arxiv.org** (`/abs`, `/pdf`, `/html`, 15 s delay; recent work on few names and extreme winners), **ideas.repec.org** (abstracts only).

## Hosts: closed

| Host | Why |
|---|---|
| authors.library.caltech.edu | robots.txt bars ClaudeBot, anthropic-ai and Claude-Web from `/` (Chordia, Roll, Subrahmanyam 2011 lost) |
| pureadmin.qub.ac.uk | robots.txt answered 403 with a Cloudflare challenge. Closed for good, no retry |
| www.aqr.com | robots.txt answered 302 to `/` (not readable). Terms: use counts as consent, but no reproducing or copying any information from the site without written consent. My proposal is closed, by the desk's reading of paragon.trade (storing forbidden). Lead may rule otherwise, on the terms only. The copy of the terms page in scratch was deleted |

Also closed from before and not touched: nber.org, papers.ssrn.com, alphaarchitect.com, sciencedirect.com, the rest of the lead's list.

## What no cleared host gives (abstract only, from ideas.repec.org)

Jegadeesh and Titman 1993 and 2001; Hong, Lim, Stein 2000; Israel, Moskowitz 2013; Frazzini, Israel, Moskowitz; Bessembinder 2003;
Corwin, Schultz 2012 (NBER copy closed); Abdi, Ranaldo 2017 (alexandria.unisg.ch: robots open in masters-r03, terms never read; not asked here).
Unofficial copies of Jegadeesh and Titman 1993 show up in search (a document-sharing site, a regulator's filing); I propose not to use them.

## Notes

- Search result lists showed text from closed sites (nber.org, alphaarchitect.com, repositorio.ucp.pt). None of it is used as evidence.
- "None found" for terms means a web search did not show a page; it is not proof that none exists.
- No page carried instructions to the reader that I noticed.
