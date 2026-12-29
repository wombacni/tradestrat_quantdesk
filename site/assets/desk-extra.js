// The extra depots, "Coin demand from America" (#/paper/extra[/positions|trades|rules]) and below it "Coins ranked a
// week ahead" (#/paper/extra/coin_rank[/...]): a tile each on the Paper board and a view each, drawn with the parts of
// our own books (desk-account-view.js). They stand apart from our account: other money, closed days one day behind, no
// part of any total. Reads data/desk_extra.json (quantdesk/coin_demand/publish.py, docs/DESK_ACCOUNT.md, "The extra
// depot"), which only the private site has. What is said of one depot alone stands in DEPOTS. Simulated money only.
import { registerView } from "./router.js";
import { tile } from "./tiles.js";
import { viz } from "./viz.js";
import { $, esc, isNum, fPct, fSgnPct, dLong, dShort, card, none } from "./lab-kit.js";
import { PAPER_TAG, tone } from "./paper-data.js";
import { courseLine } from "./charts-paper.js";
import { loadDeskExtra } from "./market-data.js";
import { loadNames } from "./tickers.js";
import { loadKinds, fUsd, fUsdSg, whenText } from "./desk-account-data.js";
import { tabbed, returnChart, tradeDay, positionHead } from "./desk-account-kit.js";
import { figures, winBar, splitBar, positionsTab, tradesTab } from "./desk-account-view.js";

const TABS = [["overview", "Overview"], ["positions", "Positions"], ["trades", "Trades"], ["rules", "Rules"]];
const FIRST = "coin_demand"; // its address is the short one, as when it was the only one
export const extraHref = (tab = "", id = FIRST) => `#/paper/extra${id === FIRST ? "" : `/${id}`}${tab ? `/${tab}` : ""}`;
export const NO_EXTRA = "This depot has no figures in this build.";
const LATE = 50 * 36e5; // ms after the last day's end: a day comes out about 12 hours after it ends, so 38 hours are usual

// ------------------------------------------------------------------ figures and words, without DOM
/** The value of now, worked out between two days of the archive, or null when it is missing or older than the closed day. */
export const nowOf = (d) => (isNum(d?.estimate?.equity) && d.estimate.time > d.asof ? d.estimate : null);
/**
 * The depot in the form of a book of our account, at the prices of now where there are any: today is then the time since
 * the last closed day. Without an estimate it stands at the end of the last day, and today is that day.
 * A position without a price of now keeps its last one (`stale`) and has no figure for today.
 */
export function asBook(d) {
  const e = nowOf(d), book = { ...d, short: about(d).title, kind: "coins", benchmark: null, market: "open", waiting: [], course: [] };
  if (!e) return book;
  const positions = d.positions.map((p, i) => {
    const q = e.positions?.[i], now = q ? { ...p, ...q, before: p.price } : { ...p, before: p.price, today: null, today_usd: null, stale: true };
    return { ...now, weight: now.value / e.equity };
  });
  return { ...book, positions, equity: e.equity, ret: e.ret, before: d.equity, today: e.today, today_usd: e.today_usd, long: e.long, short_: e.short_, asof: e.time };
}
/** Returns since the start by day: the closed days, and the estimate as the last point: { dates, value, now }. */
export function courseOf(d) {
  const rows = (d?.daily || []).filter((r) => isNum(r[1])), first = rows[0]?.[1], e = nowOf(d);
  if (!first) return { dates: [], value: [], now: false };
  const dates = rows.map((r) => r[0]), value = rows.map((r) => r[1] / first - 1), day = e?.time.slice(0, 10);
  const more = !!e && day > dates.at(-1);
  return more ? { dates: [...dates, day], value: [...value, e.ret], now: true } : { dates, value, now: false };
}
/** The day of the start, before its own prices are out: what is held is known, the entry prices are provisional. */
export const isFirst = (d) => d?.status === "running" && d.through < d.start;
const closeOf = (d) => (isFirst(d) ? `start of ${dShort(d.start)}` : `end of ${dShort(d.through)}`);
const nextDay = (day) => new Date(Date.parse(`${day}T00:00:00Z`) + 864e5).toISOString().slice(0, 10);
const about = (d) => DEPOTS[d?.id] || DEPOTS[FIRST];
/** What stands above the figures: "" when all is as usual. */
export function stateOf(d, now = Date.now()) {
  if (!d) return NO_EXTRA;
  if (d.status !== "running") return d.start ? about(d).waiting(d.start) : "It has not begun yet.";
  return !d.awaits_models && now - Date.parse(d.asof) > LATE ? `New figures are late. These are from the end of ${dLong(d.through)}.` : "";
}
/** The funding of the running month and the last correction, in one or two sentences. */
export function fundingText(d) {
  const [month, usd] = (d.corrections || []).at(-1) || [];
  const name = month && new Date(`${month}-15T12:00:00Z`).toLocaleDateString("en-US", { month: "long", year: "numeric", timeZone: "UTC" });
  return `The funding of the current month is provisional. We work it out from an index that Binance publishes. The true payments come early next month and then replace it.${month ? ` The last correction was ${fUsdSg(usd)} for ${name}.` : ""}`;
}
/** What the small trades of a day were, which are not listed one by one; "" on a day without any. */
export function smallText(d, day) {
  const r = (d.small || []).find((x) => x[0] === day);
  return r ? `and ${r[1]} small ${r[1] === 1 ? "trade" : "trades"}${about(d).small}: ${fUsd(r[2])}, cost ${fUsd(r[3])}` : "";
}
const received = (v) => (!isNum(v) || Math.abs(v) < 0.005 ? "none" : `${fUsd(Math.abs(v))} ${v > 0 ? "received" : "paid"}`);

// ------------------------------------------------------------------ words
const APART = "Simulated money of their own, in none of our sums.";
const NOW_TEXT = "Between two days the positions are valued about every 30 minutes at the spot prices of Binance. Coins that are not traded there without a futures contract keep their last price, and each position says so. Funding and costs are not in it. Nothing is decided from it, and the next closed day replaces it.";
const BEHIND = "Closed days come one day late. Binance publishes the prices of a day around noon UTC of the next day.";
/** On the day of the start, when both depots buy all their positions at once. */
const boughtFirst = (d) => `The depot bought on ${dShort(d.start)}. The entry prices are provisional: they are those of 00:00 UTC, an hour before the purchase. The true ones come around noon UTC on ${dShort(nextDay(d.start))} and replace them.`;
const COSTS = "Costs are 0.05% of each trade and half of the measured gap between buying and selling price. Funding is what holders of coin futures pay each other every few hours.";
const PROVISIONAL = "The funding of the current month is provisional. In the test it was the true one.";
const longMonth = (day) => new Date(`${day}T12:00:00Z`).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });

/** What is said of one depot and not of the other, by id, in the order of the page. */
export const DEPOTS = {
  coin_demand: {
    title: "Coin demand from America",
    money: "Simulated money of its own. It is not part of our account.",
    rule: "Buys the coins that Americans begin to trade more and pay more for, and sells short the others. Both sides are about equally large, so the market as a whole should not matter. It compares Coinbase with Binance once a day.",
    source: "Prices of Binance. Coinbase is compared with it.",
    decides: "Every day at 00:00 UTC, trades at 01:00 UTC",
    how: ["It decides at 00:00 UTC and trades at 01:00 UTC. Each day it goes a fifth of the way to the new target, and only for coins that are clearly off target.", COSTS],
    expect: [
      "This rule is not proven. In 2025 and 2026 the test gave a Sharpe ratio of 1.07 after costs. That was not enough to rule out luck.",
      "Its signal has faded. Until 2023 the ranking of the coins said something about the next days. In 2026 it said almost nothing. A fair expectation is little or no gain.",
    ],
    different: [
      "The rule itself is the tested one, with the same coins, prices and sizes.",
      "The test kept every position at its share of the money for free. Here the small trades for that are paid for each day, so the costs are higher.",
      PROVISIONAL,
      "A coin that is new at Binance only counts if it can also be bought there without a futures contract. This keeps out futures on shares.",
      "The depot is only worked out from prices. It says nothing about orders that are not filled or about an exchange that fails.",
    ],
    waiting: (start) => `It begins on ${dLong(start)}. The first figures come the day after.`,
    notes: () => [],
    began: " and bought the position that the rule held at that time",
    first: boughtFirst,
    entry: "Entry is the average price paid. It moves when a position is added to, which can happen every day. Gains are before costs and funding.",
    small: " back to the shares",
    listed: (n) => `${n === 300 ? "The newest 300" : `Those ${n}`} that the rule decided itself, of a dollar or more, are listed. Every day all positions are also brought back to their shares, because prices have moved them. These small trades are added up beside the day. They are paid for like all others.`,
  },
  coin_rank: {
    title: "Coins ranked a week ahead",
    money: "Simulated money, 10,000 dollars of its own, in none of the other sums.",
    rule: "Three learning models rank coins by how they should do over the next week. The depot buys the best fifth and sells short the worst fifth. Every position is fully paid, nothing is borrowed.",
    source: "Prices, trading and funding of Binance.",
    decides: "Six times a day, every four hours from 00:00 UTC, trades an hour later",
    how: ["Six times a day a small part of the money is renewed, and each part is held for a week. It decides every four hours from 00:00 UTC and trades an hour later.",
      "Each position has its own money behind it. A short position is closed and its money is lost when the coin has about doubled. No position can lose more than its own.", COSTS],
    expect: [
      "Confirmed once, on 2025 and 2026, years it had not been tried on: 21.9% a year after costs, with a largest loss of 11.1%.",
      "It is a thin yes. Three coins brought more than half of the gain, and it is not shown that the learning matters.",
      "A fair expectation is 6 to 7% a year, not 22.",
      "It needs at least 25 coins to choose from. In December 2026 there were 31 to 35. With fewer it buys nothing new until there are enough again.",
    ],
    different: [
      "The test began with nothing and filled over seven days. The depot bought all its positions at once when it started.",
      "The start was set back to 29 December 2026 in the evening of that day. The rule chose the coins from data up to 28 December, but the first hours were already past.",
      "The test filled orders of any size. At 10,000 dollars about half of the orders are smaller than the exchange takes. Together they are about a fifth of the money traded, so a real account of this size would come out differently.",
      "The models of 2026 are the ones of the test. Those of 2027 are fitted at the turn of the year and have not been tried.",
      PROVISIONAL,
      "The ranking uses funding too. With the provisional figures about one place in 17 in the best and worst fifth comes out differently, and a decision is not made again when the final figures are there.",
      "The depot is only worked out from prices. It says nothing about orders that are not filled or about an exchange that fails.",
    ],
    waiting: (start) => `Starts on ${longMonth(start)}. Closed days appear about a day later.`,
    notes: (d) => (d.awaits_models ? ["The models for 2027 are being fitted. Until they are ready the depot stands at its last closed day; the missing days are then worked out in order."] : []),
    began: " and bought at once the positions that the rule held at that time",
    first: boughtFirst,
    entry: "Entry is the average price paid. It moves when a position is added to, which can happen six times a day. Gains are before costs and funding.",
    small: "",
    listed: (n) => `${n === 300 ? "The newest 300" : `Those ${n}`} of a dollar or more are listed. Smaller ones are added up beside their day. All are paid for.`,
  },
};

/** The figures that only some depots have, as rows of facts: [] without any. */
export function moreFacts(d) {
  const n = (v) => (isNum(v) ? v.toLocaleString("en-US") : "");
  return [["Coins ranked", n(d.coins_ranked)], ["Stakes lost", n(d.stakes_lost)],
    ["Too small", isNum(d.below_minimum) ? `${fPct(d.below_minimum, 0)} of the orders are below the smallest the exchange takes` : ""],
    ["Models", d.models ? `of ${dLong(d.models)}` : ""]].filter(([, v]) => v);
}

// ------------------------------------------------------------------ the tile
/** A tile's height in rows: one more when something is said under the figures, so that the line keeps its room. */
const tileRows = (d) => (d?.status !== "running" ? 2 : about(d).notes(d).length || stateOf(d) ? 4 : 3);
function depotTile(id, d, row) {
  const say = DEPOTS[id], run = d?.status === "running", x = run ? asBook(d) : null, now = nowOf(d), c = courseOf(d), said = stateOf(d && { ...d, id });
  const stat = (k, v) => `<div><dt>${esc(k)}</dt><dd class="mono ${tone(v)}">${fSgnPct(v, 2)}</dd></div>`;
  const when = !run ? "" : now ? `estimated, ${whenText(now.time)}` : closeOf(d), day = now ? "Today" : "Last day";
  const notes = run ? [said, ...say.notes(d)].filter(Boolean) : [];
  const body = !run ? `<p class="pb-none">${esc(said)}</p>` : `<div class="da-top"><p class="da-eq mono">${fUsd(x.equity)}</p><dl>${stat(day, x.today)}${stat(`Since ${dShort(d.start)}`, x.ret)}</dl></div>
      ${c.value.length > 2 ? viz((w, h) => courseLine(w, h, c.value, { base: 0, label: `${say.title} since the start` }), "da-line") : '<div class="da-line"></div>'}
      <p class="da-split"><span>Long <b class="mono">${fUsd(x.long)}</b></span><span>Short <b class="mono">${fUsd(x.short_)}</b></span><span>${x.positions.length} coins</span></p>${notes.map((t) => `<p class="dx-note">${esc(t)}</p>`).join("")}`;
  const label = run ? `${say.title}, paper money, ${when}: ${fUsd(x.equity)}, ${day.toLowerCase()} ${fSgnPct(x.today, 2)}, ${fSgnPct(x.ret, 2)} since the start` : `${say.title}: ${said}`;
  const h = tileRows(d);
  return tile({ key: `desk-extra-${id}`, title: say.title, href: extraHref("", id), label, size: "wide", at: [1, row], phone: [2, h], cls: "da-over dx-tile", right: run ? `<span class="mono">${esc(when)}</span>` : "", body }).replace(/--w:\d+;--h:\d+/, `--w:12;--h:${h}`);
}
/** The part of the Paper board. all: the depots by id (market-data.js), or null. */
export function extraSection(all) {
  let row = 1;
  const tiles = Object.keys(DEPOTS).map((id) => {
    const d = all?.[id], html = depotTile(id, d, row);
    row += tileRows(d && { ...d, id });
    return html;
  });
  return `<section class="pb-sec dx" aria-labelledby="pb-extra"><header class="pb-h"><h2 id="pb-extra">Extra depots</h2><p>${esc(`${APART} Neither rule is proven. Closed days come one day late, and in between the value is an estimate.`)}</p></header>
    <div class="grid">${tiles.join("")}</div></section>`;
}

// ------------------------------------------------------------------ the view
const line = (t) => `<p class="pv-line">${esc(t)}</p>`;
const facts = (rows) => `<dl class="pv-facts">${rows.map(([k, v]) => `<div><dt>${esc(k)}</dt><dd>${v}</dd></div>`).join("")}</dl>`;
const usd = (v) => `<span class="mono ${tone(v)}">${fUsdSg(v)}</span>`;

/** Above the figures of a tab: what is late, and which time and which prices they are of. */
function timeNote(d) {
  const now = nowOf(d), said = stateOf(d), old = now ? now.positions.filter((p) => !p).length : 0, end = closeOf(d);
  const what = now ? `Estimated at ${whenText(now.time)} with the spot prices of Binance. ${old ? `${old} ${old === 1 ? "coin has" : "coins have"} no such price and ${old === 1 ? "keeps" : "keep"} the one from the ${end}. ` : ""}${isFirst(d) ? "" : `The last closed day is ${dShort(d.through)}: ${fUsd(d.equity)}.`}`
    : `Prices from the ${end} (UTC). There is no estimate of now in this build.`;
  return `${[said, ...about(d).notes(d)].filter(Boolean).map((t) => `<p class="pv-line dk-note">${esc(t)}</p>`).join("")}${isFirst(d) ? `<p class="pv-line dk-note">${esc(about(d).first(d))}</p>` : ""}<p class="pv-line dk-note">${esc(what)}</p>`;
}

function overview(box, d, signal) {
  const say = about(d), x = asBook(d), now = nowOf(d), c = courseOf(d), end = closeOf(d);
  box.innerHTML = `${timeNote(d)}${figures(x, "dx-f", now ? { value: "Value, estimated", since: `since the ${end}` } : { value: `Value, ${end}`, day: "Last day", since: isFirst(d) ? "costs of the purchase" : `on ${dShort(d.through)}` })}${winBar(x)}
    <section class="rs-card dk-course"><div class="dk-chart"></div>${line(`${c.now ? "The last point is the estimate of now. " : ""}Nothing before the start is filled in. The rule aims at no market exposure, so there is no benchmark.`)}</section>
    <div class="pv-two"><div class="pv-tab">${card("Money", splitBar(x), { meta: "simulated" })}${card("What to expect", say.expect.map(line).join(""))}</div>
    ${card("Result", facts([["Closed parts", usd(d.realised)], ["Open positions", usd(d.open_result)], ["Funding", usd(d.funding)], ["Costs", usd(-d.costs)], ["Together", usd(d.equity - d.initial)]]), { cls: "dk-rule", meta: isFirst(d) ? "at the purchase" : `closed days, to the ${end}`, info: "<p>Closed parts: price gains of everything that was sold or bought back, against the average entry. Open positions: the same for what is still held. Costs and funding stand apart, as in our other books.</p>" })}</div>
    ${card("The depot", facts([["Money", esc(say.money)], ["Rule", esc(say.rule)], ["Source", esc(say.source)], ["Decides", esc(say.decides)], ...moreFacts(d).map(([k, v]) => [k, esc(v)]), ["Closed days", esc(BEHIND)], ["Estimate", esc(NOW_TEXT)], ["Trades", d.n_trades.toLocaleString("en-US")], ["Funding", `${received(d.funding)}, of it provisional: ${received(d.funding_provisional)}. ${esc(fundingText(d))}`]]), { cls: "dk-rule" })}`;
  returnChart($(".dk-chart", box), { x: c.dates, signal, label: "Return since the start", none: "The chart appears after the second day.", lines: [{ name: say.title, values: c.value, color: "var(--text)", width: 2 }] });
}

function positions(box, d, signal) {
  const now = nowOf(d), end = closeOf(d), x = asBook(d), at = now && `${whenText(now.time)}, estimated`;
  box.innerHTML = `${timeNote(d)}<div class="pv-tab"></div>${line(about(d).entry)}`;
  positionsTab($(".pv-tab", box), x, x, signal, {
    head: positionHead(false, { day: now ? "today" : "last day", course: false }), note: (p) => (p.stale ? `price from the ${end}` : ""),
    extra: (p) => [["Price of", now && !p.stale ? at : `${end}${now ? ", no spot price" : ""}`], ["Share set by the rule", fPct(Math.abs(p.share), 1)]],
  });
}

function trades(box, d, signal) {
  const x = asBook(d), listed = d.trades.length, seen = new Set(d.trades.map((t) => t.time.slice(0, 10)));
  const quiet = (d.small || []).filter((r) => !seen.has(r[0])).map((r) => line(`${dLong(r[0])}: ${smallText(d, r[0]).replace(/^and /, "")}.`)).join("");
  tradesTab(box, x, x, signal, {
    group: (t) => [tradeDay(t), smallText(d, t.time.slice(0, 10))].filter(Boolean).join(", "),
    foot: `${isFirst(d) ? line(about(d).first(d)) : ""}${quiet}${line(`${d.n_trades.toLocaleString("en-US")} trades since the start. ${about(d).listed(listed)}`)}`,
  });
}

function rules(box, d) {
  const say = about(d), begun = d.status === "running";
  const money = !d.start || !isNum(d.initial) ? "" : begun ? `It started with ${fUsd(d.initial)} on ${dLong(d.start)}${say.began}.` : `It starts with ${fUsd(d.initial)} on ${dLong(d.start)}.`;
  box.innerHTML = card("The rule", [say.rule, ...say.how].map(line).join(""), { cls: "dk-rule" }) +
    card("How far it can be trusted", say.expect.map(line).join("")) +
    card("What differs from the test", say.different.map(line).join("")) +
    card("How it works", [say.money, "No order leaves this site and no broker is connected.", money, say.source, BEHIND, fundingText(d)].filter(Boolean).map(line).join(""));
}

async function open(el, { id, tab }, ctx) {
  const say = DEPOTS[id];
  ctx.setHead({ title: say.title, tags: [PAPER_TAG] });
  const [all] = await Promise.all([loadDeskExtra(), loadNames(), loadKinds()]);
  if (ctx.signal.aborted) return;
  const d = all?.[id];
  if (d?.status !== "running") { el.innerHTML = `<section class="rs-card">${none(stateOf(d))}</section><div class="pv-tab dx-rules"></div>`; rules($(".dx-rules", el), d || { id }); return; }
  tabbed(el, {
    tabs: TABS, tab, label: say.title, signal: ctx.signal, onTab: (k) => ctx.replace(extraHref(k === "overview" ? "" : k, id)),
    draw: (box, k, s) => ({ overview: () => overview(box, d, s), positions: () => positions(box, d, s), trades: () => trades(box, d, s), rules: () => rules(box, d) })[k](),
  });
}

/** What stands behind #/paper/extra and #/paper/extra/coin_rank: { id, tab }, or null. */
export function extraRoute(parts) {
  if (parts[0] !== "paper" || parts[1] !== "extra") return null;
  const own = parts[2] !== FIRST && Object.hasOwn(DEPOTS, parts[2] ?? ""), rest = parts.slice(own ? 3 : 2);
  const tab = rest[0] || "overview";
  return rest.length < 2 && TABS.some(([k]) => k === tab) ? { id: own ? parts[2] : FIRST, tab } : null;
}
export function initDeskExtra() {
  registerView({ match: extraRoute, open });
}
