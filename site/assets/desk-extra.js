// The extra depot "Coin demand from America": its tile on the Paper board and its view (#/paper/extra[/positions|rules]).
// It stands apart from our account: other money, one day behind, no part of any total. Reads data/desk_extra.json
// (quantdesk/coin_demand, docs/DESK_ACCOUNT.md, "The extra depot"), which holds no price. Simulated money only.
import { registerView } from "./router.js";
import { tile } from "./tiles.js";
import { viz } from "./viz.js";
import { $, esc, isNum, fPct, fSgnPct, dLong, dShort, figStrip, card, none } from "./lab-kit.js";
import { PAPER_TAG, tone } from "./paper-data.js";
import { courseLine } from "./charts-paper.js";
import { loadDeskExtra } from "./market-data.js";
import { loadKinds, fUsd, fUsdSg, whenText, nameFor } from "./desk-account-data.js";
import { tabbed, listBox, returnChart } from "./desk-account-kit.js";

const TABS = [["overview", "Overview"], ["positions", "Positions"], ["rules", "Rules"]];
export const extraHref = (tab = "") => `#/paper/extra${tab ? `/${tab}` : ""}`;
export const NO_EXTRA = "The extra depot has no figures in this build.";
const LATE = 50 * 36e5; // ms after the last day's end: a day comes out about 12 hours after it ends, so 38 hours are usual

// ------------------------------------------------------------------ figures and words, without DOM
/** Daily values as returns since the start: { dates, value }. */
export function courseOf(d) {
  const rows = (d?.daily || []).filter((r) => isNum(r[1])), first = rows[0]?.[1];
  return first ? { dates: rows.map((r) => r[0]), value: rows.map((r) => r[1] / first - 1) } : { dates: [], value: [] };
}
/** What stands above the figures: "" when all is as usual. */
export function stateOf(d, now = Date.now()) {
  if (!d) return NO_EXTRA;
  if (d.status !== "running") return d.start ? `It begins on ${dLong(d.start)}. The first figures come the day after.` : "It has not begun yet.";
  return now - Date.parse(d.asof) > LATE ? `New figures are late. These are from the end of ${dLong(d.through)}.` : "";
}
/** The value of now, worked out between two days of the archive, or null when it is missing or older than the closed day. */
export const nowOf = (d) => (isNum(d?.estimate?.equity) && d.estimate.time > d.asof ? d.estimate : null);
/** The funding of the running month and the last correction, in one or two sentences. */
export function fundingText(d) {
  const [month, usd] = (d.corrections || []).at(-1) || [];
  const name = month && new Date(`${month}-15T12:00:00Z`).toLocaleDateString("en-US", { month: "long", year: "numeric", timeZone: "UTC" });
  return `The funding of the current month is provisional. We work it out from an index that Binance publishes. The true payments come early next month and then replace it.${month ? ` The last correction was ${fUsdSg(usd)} for ${name}.` : ""}`;
}
const received = (v) => (!isNum(v) || Math.abs(v) < 0.005 ? "none" : `${fUsd(Math.abs(v))} ${v > 0 ? "received" : "paid"}`);

export const TEXT = {
  apart: "Simulated money of its own. It is not part of our account.",
  rule: "Buys the coins that Americans begin to trade more and pay more for, and sells short the others. Both sides are about equally large, so the market as a whole should not matter. It compares Coinbase with Binance once a day.",
  proof: "This rule is not proven. In 2025 and 2026 the test gave a Sharpe ratio of 1.07 after costs. That was not enough to rule out luck.",
  faded: "Its signal has faded. Until 2023 the ranking of the coins said something about the next days. In 2026 it said almost nothing. A fair expectation is little or no gain.",
  now: "Between two days the positions are valued about every 30 minutes at the spot prices of Binance. Coins that are not traded there without a futures contract keep their last price. Nothing is decided from it, and the next closed day replaces it.",
  behind: "The figures are one day behind. Binance publishes the prices of a day around noon UTC of the next day.",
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
  const c = courseOf(d), said = stateOf(d), run = d?.status === "running";
  const stat = (k, v) => `<div><dt>${esc(k)}</dt><dd class="mono ${tone(v)}">${fSgnPct(v, 2)}</dd></div>`;
  const body = !run ? `<p class="pb-none">${esc(said)}</p>` : `<div class="da-top"><p class="da-eq mono">${fUsd(d.equity)}</p><dl>${stat("Last day", d.last_day)}${stat(`Since ${dShort(d.start)}`, d.ret)}</dl></div>
      ${c.value.length > 2 ? viz((w, h) => courseLine(w, h, c.value, { base: 0, label: "Extra depot since the start" }), "da-line") : '<div class="da-line"></div>'}
      <p class="da-split">${nowOf(d) ? `<span>Now about <b class="mono">${fUsd(nowOf(d).equity)}</b></span>` : ""}<span>Long <b class="mono">${fUsd(d.long)}</b></span><span>Short <b class="mono">${fUsd(d.short_)}</b></span><span>${d.positions.length} coins</span></p>`;
  const label = run ? `Extra depot, paper money, end of ${dShort(d.through)}: ${fUsd(d.equity)}, last day ${fSgnPct(d.last_day, 2)}, ${fSgnPct(d.ret, 2)} since the start` : `Extra depot: ${said}`;
  return `<section class="pb-sec dx" aria-labelledby="pb-extra"><header class="pb-h"><h2 id="pb-extra">Extra depot</h2><p>${esc(`${TEXT.apart} The rule is not proven, and the figures are one day behind.${run && said ? ` ${said}` : ""}`)}</p></header>
    <div class="grid">${tile({ key: "desk-extra", title: "Coin demand from America", href: extraHref(), label, size: "wide", at: [1, 1], phone: [2, run ? 3 : 2], cls: "da-over dx-tile", right: run ? `<span class="mono">end of ${dShort(d.through)}</span>` : "", body }).replace(/--w:\d+;--h:\d+/, `--w:12;--h:${run ? 3 : 2}`)}</div></section>`;
}

// ------------------------------------------------------------------ the view
const line = (t) => `<p class="pv-line">${esc(t)}</p>`;
const facts = (rows) => `<dl class="pv-facts">${rows.map(([k, v]) => `<div><dt>${esc(k)}</dt><dd>${v}</dd></div>`).join("")}</dl>`;

function overview(box, d, signal) {
  const now = nowOf(d), c = courseOf(d), said = stateOf(d), n = (side) => d.positions.filter((p) => p.side === side).length;
  box.innerHTML = `${said ? `<p class="pv-line dk-note">${esc(said)}</p>` : ""}${figStrip("dx-f", [
    { k: `Value, end of ${dShort(d.through)}`, v: fUsd(d.equity), s: `started with ${fUsd(d.initial)}` },
    ...(now ? [{ k: "Now, estimated", v: fUsd(now.equity), s: `${esc(whenText(now.time))}, ${Math.round(now.live * 100)}% of the money at prices of now` }] : []),
    { k: "Last day", v: fSgnPct(d.last_day, 2), klass: tone(d.last_day), s: `${fUsdSg(d.last_day_usd)} on ${dShort(d.through)}` },
    { k: "Since the start", v: fSgnPct(d.ret, 2), klass: tone(d.ret), s: `${fUsdSg(d.equity - d.initial)} since ${dShort(d.start)}` },
    { k: "Long", v: fUsd(d.long), s: `${n("long")} coins` }, { k: "Short", v: fUsd(d.short_), s: `${n("short")} coins` },
    { k: "Costs", v: fUsd(d.costs), s: `funding ${received(d.funding)}` },
  ], "k3")}
    ${card("What to expect", line(TEXT.proof) + line(TEXT.faded))}
    <section class="rs-card dk-course"><div class="dk-chart"></div>${line("Nothing before the start is filled in. The rule aims at no market exposure, so there is no benchmark.")}</section>
    ${card("The depot", facts([["Money", esc(TEXT.apart)], ["Rule", esc(TEXT.rule)], ["Figures of", `${esc(whenText(d.asof))}. ${esc(TEXT.behind)}`], ...(now ? [["Estimate", esc(TEXT.now)]] : []), ["Trades", d.n_trades.toLocaleString("en-US")], ["Funding", `${received(d.funding)}, of it provisional: ${received(d.funding_provisional)}. ${esc(fundingText(d))}`]]), { cls: "dk-rule" })}`;
  returnChart($(".dk-chart", box), { x: c.dates, signal, label: "Return since the start", none: "The chart appears after the second day.", lines: [{ name: "Extra depot", values: c.value, color: "var(--text)", width: 2 }] });
}

function positionLine(p) {
  const moved = Math.abs(p.change) >= 0.0005;
  return `<li class="dk-row"><div class="dk-sum dk-t"><span class="dk-id"><b class="mono">${esc(p.symbol)}</b><small>${p.side === "short" ? '<i class="dk-short">short</i> ' : ""}${esc(p.name)}</small></span>
    <span class="dk-n mono"><b>${fUsd(p.value)}</b><small>${fPct(Math.abs(p.weight), 1)}${moved ? `, ${Math.abs(p.weight) - Math.abs(p.weight - p.change) > 0 ? "larger" : "smaller"} than the day before` : ""}</small></span></div></li>`;
}
function positions(box, d, signal) {
  box.innerHTML = card("Positions", '<div class="dx-list"></div>', { meta: `bought or sold ${esc(whenText(d.filled))}` }) +
    line("Dollars and shares of the depot as they were set at the last trades. Prices and gains of single coins are not shown, because the exchange does not allow its data to be passed on.");
  listBox($(".dx-list", box), {
    items: d.positions.map((p) => ({ ...p, kind: "coin" })).map((p) => ({ ...p, name: nameFor(p) })), signal, first: 20, label: "Positions", empty: "No position.",
    text: (p) => `${p.symbol} ${p.name}`, filters: [["long", "Long", (p) => p.side === "long"], ["short", "Short", (p) => p.side === "short"]], row: positionLine,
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
  const [d] = await Promise.all([loadDeskExtra(), loadKinds()]);
  if (ctx.signal.aborted) return;
  if (d?.status !== "running") { el.innerHTML = `<section class="rs-card">${none(stateOf(d))}</section><div class="pv-tab dx-rules"></div>`; rules($(".dx-rules", el), d || {}); return; }
  tabbed(el, {
    tabs: TABS, tab, label: "Extra depot", signal: ctx.signal, onTab: (k) => ctx.replace(extraHref(k === "overview" ? "" : k)),
    draw: (box, k, s) => ({ overview: () => overview(box, d, s), positions: () => positions(box, d, s), rules: () => rules(box, d) })[k](),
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
