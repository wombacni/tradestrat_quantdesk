// The extra depot "Coin demand from America": its tile on the Paper board and its view
// (#/paper/extra[/positions|trades|rules]), drawn with the parts of our own books (desk-account-view.js). It stands
// apart from our account: other money, closed days one day behind, no part of any total. Reads data/desk_extra.json
// (quantdesk/coin_demand, docs/DESK_ACCOUNT.md, "The extra depot"), which only the private site has. Simulated money only.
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
export const extraHref = (tab = "") => `#/paper/extra${tab ? `/${tab}` : ""}`;
export const NO_EXTRA = "The extra depot has no figures in this build.";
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
  const e = nowOf(d), book = { ...d, short: "Extra depot", kind: "coins", benchmark: null, market: "open", waiting: [], course: [] };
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
const firstText = (d) => `The depot bought on ${dShort(d.start)}. The entry prices are provisional: they are those of 00:00 UTC, an hour before the purchase. The true ones come around noon UTC on ${dShort(nextDay(d.start))} and replace them.`;
/** What stands above the figures: "" when all is as usual. */
export function stateOf(d, now = Date.now()) {
  if (!d) return NO_EXTRA;
  if (d.status !== "running") return d.start ? `It begins on ${dLong(d.start)}. The first figures come the day after.` : "It has not begun yet.";
  return now - Date.parse(d.asof) > LATE ? `New figures are late. These are from the end of ${dLong(d.through)}.` : "";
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
  return r ? `and ${r[1]} small ${r[1] === 1 ? "trade" : "trades"} back to the shares: ${fUsd(r[2])}, cost ${fUsd(r[3])}` : "";
}
const received = (v) => (!isNum(v) || Math.abs(v) < 0.005 ? "none" : `${fUsd(Math.abs(v))} ${v > 0 ? "received" : "paid"}`);

export const TEXT = {
  apart: "Simulated money of its own. It is not part of our account.",
  rule: "Buys the coins that Americans begin to trade more and pay more for, and sells short the others. Both sides are about equally large, so the market as a whole should not matter. It compares Coinbase with Binance once a day.",
  proof: "This rule is not proven. In 2025 and 2026 the test gave a Sharpe ratio of 1.07 after costs. That was not enough to rule out luck.",
  faded: "Its signal has faded. Until 2023 the ranking of the coins said something about the next days. In 2026 it said almost nothing. A fair expectation is little or no gain.",
  now: "Between two days the positions are valued about every 30 minutes at the spot prices of Binance. Coins that are not traded there without a futures contract keep their last price, and each position says so. Funding and costs are not in it. Nothing is decided from it, and the next closed day replaces it.",
  behind: "Closed days come one day late. Binance publishes the prices of a day around noon UTC of the next day.",
};
const DIFFERENT = [
  "The rule itself is the tested one, with the same coins, prices and sizes.",
  "The test kept every position at its share of the money for free. Here the small trades for that are paid for each day, so the costs are higher.",
  "The funding of the current month is provisional. In the test it was the true one.",
  "A coin that is new at Binance only counts if it can also be bought there without a futures contract. This keeps out futures on shares.",
  "The depot is only worked out from prices. It says nothing about orders that are not filled or about an exchange that fails.",
];

// ------------------------------------------------------------------ the tile
export function extraSection(d) {
  const said = stateOf(d), run = d?.status === "running", x = run ? asBook(d) : null, now = nowOf(d), c = courseOf(d);
  const stat = (k, v) => `<div><dt>${esc(k)}</dt><dd class="mono ${tone(v)}">${fSgnPct(v, 2)}</dd></div>`;
  const when = !run ? "" : now ? `estimated, ${whenText(now.time)}` : closeOf(d), day = now ? "Today" : "Last day";
  const body = !run ? `<p class="pb-none">${esc(said)}</p>` : `<div class="da-top"><p class="da-eq mono">${fUsd(x.equity)}</p><dl>${stat(day, x.today)}${stat(`Since ${dShort(d.start)}`, x.ret)}</dl></div>
      ${c.value.length > 2 ? viz((w, h) => courseLine(w, h, c.value, { base: 0, label: "Extra depot since the start" }), "da-line") : '<div class="da-line"></div>'}
      <p class="da-split"><span>Long <b class="mono">${fUsd(x.long)}</b></span><span>Short <b class="mono">${fUsd(x.short_)}</b></span><span>${x.positions.length} coins</span></p>`;
  const label = run ? `Extra depot, paper money, ${when}: ${fUsd(x.equity)}, ${day.toLowerCase()} ${fSgnPct(x.today, 2)}, ${fSgnPct(x.ret, 2)} since the start` : `Extra depot: ${said}`;
  return `<section class="pb-sec dx" aria-labelledby="pb-extra"><header class="pb-h"><h2 id="pb-extra">Extra depot</h2><p>${esc(`${TEXT.apart} The rule is not proven. Closed days come one day late, and in between the value is an estimate.${run && said ? ` ${said}` : ""}`)}</p></header>
    <div class="grid">${tile({ key: "desk-extra", title: "Coin demand from America", href: extraHref(), label, size: "wide", at: [1, 1], phone: [2, run ? 3 : 2], cls: "da-over dx-tile", right: run ? `<span class="mono">${esc(when)}</span>` : "", body }).replace(/--w:\d+;--h:\d+/, `--w:12;--h:${run ? 3 : 2}`)}</div></section>`;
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
  return `${said ? `<p class="pv-line dk-note">${esc(said)}</p>` : ""}${isFirst(d) ? `<p class="pv-line dk-note">${esc(firstText(d))}</p>` : ""}<p class="pv-line dk-note">${esc(what)}</p>`;
}

function overview(box, d, signal) {
  const x = asBook(d), now = nowOf(d), c = courseOf(d), end = closeOf(d);
  box.innerHTML = `${timeNote(d)}${figures(x, "dx-f", now ? { value: "Value, estimated", since: `since the ${end}` } : { value: `Value, ${end}`, day: "Last day", since: isFirst(d) ? "costs of the purchase" : `on ${dShort(d.through)}` })}${winBar(x)}
    <section class="rs-card dk-course"><div class="dk-chart"></div>${line(`${c.now ? "The last point is the estimate of now. " : ""}Nothing before the start is filled in. The rule aims at no market exposure, so there is no benchmark.`)}</section>
    <div class="pv-two"><div class="pv-tab">${card("Money", splitBar(x), { meta: "simulated" })}${card("What to expect", line(TEXT.proof) + line(TEXT.faded))}</div>
    ${card("Result", facts([["Closed parts", usd(d.realised)], ["Open positions", usd(d.open_result)], ["Funding", usd(d.funding)], ["Costs", usd(-d.costs)], ["Together", usd(d.equity - d.initial)]]), { cls: "dk-rule", meta: isFirst(d) ? "at the purchase" : `closed days, to the ${end}`, info: "<p>Closed parts: price gains of everything that was sold or bought back, against the average entry. Open positions: the same for what is still held. Costs and funding stand apart, as in our other books.</p>" })}</div>
    ${card("The depot", facts([["Money", esc(TEXT.apart)], ["Rule", esc(TEXT.rule)], ["Decides", "Every day at 00:00 UTC, trades at 01:00 UTC"], ["Closed days", esc(TEXT.behind)], ["Estimate", esc(TEXT.now)], ["Trades", d.n_trades.toLocaleString("en-US")], ["Funding", `${received(d.funding)}, of it provisional: ${received(d.funding_provisional)}. ${esc(fundingText(d))}`]]), { cls: "dk-rule" })}`;
  returnChart($(".dk-chart", box), { x: c.dates, signal, label: "Return since the start", none: "The chart appears after the second day.", lines: [{ name: "Extra depot", values: c.value, color: "var(--text)", width: 2 }] });
}

function positions(box, d, signal) {
  const now = nowOf(d), end = closeOf(d), x = asBook(d), at = now && `${whenText(now.time)}, estimated`;
  box.innerHTML = `${timeNote(d)}<div class="pv-tab"></div>${line("Entry is the average price paid. It moves when a position is added to, which can happen every day. Gains are before costs and funding.")}`;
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
    foot: `${isFirst(d) ? line(firstText(d)) : ""}${quiet}${line(`${d.n_trades.toLocaleString("en-US")} trades since the start. ${listed === 300 ? "The newest 300" : `Those ${listed}`} that the rule decided itself, of a dollar or more, are listed. Every day all positions are also brought back to their shares, because prices have moved them. These small trades are added up beside the day. They are paid for like all others.`)}`,
  });
}

function rules(box, d) {
  box.innerHTML = card("The rule", line(TEXT.rule) + line("It decides at 00:00 UTC and trades at 01:00 UTC. Each day it goes a fifth of the way to the new target, and only for coins that are clearly off target.") + line("Costs are 0.05% of each trade and half of the measured gap between buying and selling price. Funding is what holders of coin futures pay each other every few hours."), { cls: "dk-rule" }) +
    card("How far it can be trusted", line(TEXT.proof) + line(TEXT.faded)) +
    card("What differs from the test", DIFFERENT.map(line).join("")) +
    card("How it works", [`All money here is simulated. No order leaves this site and no broker is connected.`, d.start ? `It started with ${fUsd(d.initial)} on ${dLong(d.start)} and bought the position that the rule held at that time.` : "", TEXT.behind, fundingText(d)].filter(Boolean).map(line).join(""));
}

async function open(el, { tab }, ctx) {
  ctx.setHead({ title: "Coin demand from America", tags: [PAPER_TAG] });
  const [d] = await Promise.all([loadDeskExtra(), loadNames(), loadKinds()]);
  if (ctx.signal.aborted) return;
  if (d?.status !== "running") { el.innerHTML = `<section class="rs-card">${none(stateOf(d))}</section><div class="pv-tab dx-rules"></div>`; rules($(".dx-rules", el), d || {}); return; }
  tabbed(el, {
    tabs: TABS, tab, label: "Extra depot", signal: ctx.signal, onTab: (k) => ctx.replace(extraHref(k === "overview" ? "" : k)),
    draw: (box, k, s) => ({ overview: () => overview(box, d, s), positions: () => positions(box, d, s), trades: () => trades(box, d, s), rules: () => rules(box, d) })[k](),
  });
}

/** What stands behind #/paper/extra: { tab }, or null. */
export function extraRoute(parts) {
  if (parts[0] !== "paper" || parts[1] !== "extra" || parts.length > 3) return null;
  const tab = parts[2] || "overview";
  return TABS.some(([k]) => k === tab) ? { tab } : null;
}
export function initDeskExtra() {
  registerView({ match: extraRoute, open });
}
