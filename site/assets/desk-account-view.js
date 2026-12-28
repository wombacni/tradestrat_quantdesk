// The full views of our own paper account: the account (#/paper/desk[/positions|trades|rules]) and one book
// (#/paper/desk/<book>[/positions|trades]). Figures and words come from desk-account-data.js. Simulated money only.
import { registerView } from "./router.js";
import { $, esc, isNum, fSgnPct, dLong, figStrip, card, none } from "./lab-kit.js";
import { icon } from "./icons.js";
import { viz } from "./viz.js";
import { loadDeskAccount } from "./market-data.js";
import { loadNames, tickerHtml } from "./tickers.js";
import { PAPER_TAG, tone } from "./paper-data.js";
import { courseLine } from "./charts-paper.js";
import {
  AFTERWARDS, deskHref, tradeHref, fUsd, fUsdSg, whenText, asofOf, bookOf, splitOf, positionsOf, tradesOf, waitingOf, aheadOf,
  winLoss, wholePercents, sinceStart, duringToday, onOneAxis, kindOf, kindInNames, loadKinds, roomOf, nameFor, nextText,
} from "./desk-account-data.js";
import { tabbed, segHtml, bindSeg, positionHead, positionRow, tradeRow, tradeDay, waitingRow, listBox, returnChart } from "./desk-account-kit.js";

const TABS = [["overview", "Overview"], ["positions", "Positions"], ["trades", "Trades"], ["rules", "Rules"]];
const BOOK_TABS = TABS.slice(0, 3);
export const NO_DESK = "Our own account is not in this build.";
const HUES = ["var(--s1)", "var(--s2)", "var(--s7)", "var(--note)", "var(--s8)"];

const fig = (v) => `<span class="${tone(v)}">${fSgnPct(v, 2)}</span>`;
const dl = (rows) => `<dl class="pv-facts">${rows.filter(([, v]) => v).map(([k, v]) => `<div><dt>${k}</dt><dd>${v}</dd></div>`).join("")}</dl>`;
const marketWord = (b) => (b.kind === "own" ? "" : `market ${b.market === "open" ? "open" : "closed"}`);
const nextWord = (b) => esc(nextText(b.next));
const addBtn = (text = "Add a trade") => `<a class="pill dk-add" href="${tradeHref()}">${icon("plus", 16)}${text}</a>`;
/** Short messages of the last run, such as a book that was not updated: under the figures they concern. */
const runNotes = (d) => (d.notes || []).map((x) => `<p class="pv-line dk-note">${esc(x)}</p>`).join("");

/** Received or paid since the start, in words. */
const fundingWord = (v) => (!isNum(v) || Math.abs(v) < 0.005 ? "none" : `${fUsd(Math.abs(v))} ${v > 0 ? "received" : "paid"}`);

// ------------------------------------------------------------------ overview
/** The strip of figures. `words`: { value, day, since } for a book whose figures are of another time than now. */
export function figures(x, id, words = {}) {
  const s = splitOf(x), ahead = aheadOf(x);
  const list = positionsOf(x), count = (side) => { const n = list.filter((p) => (p.side === "short") === (side === "short")).length; return `${n} ${n === 1 ? "position" : "positions"}`; };
  return figStrip(id, [
    { k: words.value || "Value", v: fUsd(x.equity), s: `started with ${fUsd(x.initial)}` },
    { k: words.day || "Today", v: fSgnPct(x.today, 2), klass: tone(x.today), s: isNum(x.today_usd) ? `${fUsdSg(x.today_usd)} ${words.since || "since the last daily close"}` : "no last daily close to compare with" },
    { k: "Since the start", v: fSgnPct(x.ret, 2), klass: tone(x.ret), s: x.benchmark ? `${esc(x.benchmark)} ${fSgnPct(x.bench_ret, 2)}${ahead == null ? "" : `, ${ahead >= 0 ? "ahead" : "behind"} by ${fSgnPct(Math.abs(ahead), 2).slice(1)}`}` : fUsdSg(x.equity - x.initial) },
    ...(s.short < 0 ? [{ k: "Long", v: fUsd(s.long), s: count("long") }, { k: "Short", v: fUsd(s.short), s: count("short") }] : []),
    { k: "Cash", v: fUsd(s.cash), s: s.short < 0 ? "with the proceeds of short sales" : `${fUsd(s.long)} in positions` },
  ], s.short < 0 ? "k3" : "k4");
}

/** The chart with its switch between today and the time since the start. */
function chartCard(box, x, books, signal) {
  const start = sinceStart(x), day = duringToday(x), hasDay = day.times.length >= 2;
  const host = $(".dk-chart", box), bar = $(".dk-span", box);
  let own = null;
  const draw = (span) => {
    own?.abort();
    own = new AbortController();
    if (span === "today") {
      const one = onOneAxis([{ x: day.times, v: day.value }, ...books.map((b) => { const t = duringToday(b); return { x: t.times, v: t.value }; })]);
      return returnChart(host, {
        x: one.x, time: true, signal: own.signal, none: "No course of today yet.", label: "Today against the last daily close",
        lines: [{ name: x.short || "Account", values: one.values[0], color: "var(--text)", width: 2 }, ...books.map((b, i) => ({ name: b.short, values: one.values[i + 1], color: HUES[i % HUES.length], width: 1.5 }))],
      });
    }
    const all = [start, ...books.map(sinceStart)], dates = [...new Set(all.flatMap((s) => s.dates))].sort();
    const on = (s, key = "value") => { const m = new Map(s.dates.map((k, i) => [k, s[key]?.[i]])); return dates.map((k) => m.get(k) ?? null); };
    return returnChart(host, {
      x: dates, signal: own.signal, none: "The chart appears after the second day.", label: "Return since the start",
      lines: [{ name: x.short || "Account", values: on(start), color: "var(--text)", width: 2 },
        ...(start.bench ? [{ name: x.benchmark, values: on(start, "bench"), color: "var(--s8)", width: 1.5, dash: "4 3" }] : []),
        ...books.map((b, i) => ({ name: b.short, values: on(all[i + 1]), color: HUES[i % HUES.length], width: 1.5 }))],
    });
  };
  signal.addEventListener("abort", () => own?.abort());
  bindSeg(bar, draw, signal);
  if (!hasDay && bar) bar.hidden = true;
  draw("start");
}
const chartHtml = () => `<section class="rs-card dk-course">${segHtml([["start", "Since the start"], ["today", "Today"]], "start", "Time shown", { cls: "dk-span" })}<div class="dk-chart"></div><p class="pv-line">${AFTERWARDS}</p></section>`;

/** One book as a row that leads to it. */
function bookRow(b) {
  const day = duringToday(b), s = sinceStart(b), today = day.value.length >= 2;
  const values = today ? day.value : s.value;
  return `<a class="lrow dk-book" href="${esc(deskHref(b.id))}"><span class="nm">${esc(b.short)}<small class="sub">${marketWord(b) || `${(b.positions || []).length} ${(b.positions || []).length === 1 ? "position" : "positions"}`}</small></span>
    <span class="dk-bl">${viz((w, h) => courseLine(w, h, values, { base: 0, label: `${b.short} ${today ? "today" : "since the start"}` }))}</span>
    <span class="dk-n mono"><b>${fUsd(b.equity)}</b><small class="${tone(b.today)}">${isNum(b.today) ? `${fSgnPct(b.today, 2)} today` : ""}</small></span>
    <span class="dk-n mono"><b class="${tone(b.ret)}">${fSgnPct(b.ret, 2)}</b><small>${b.benchmark && isNum(b.bench_ret) ? `${esc(b.benchmark)} ${fSgnPct(b.bench_ret, 2)}` : "since start"}</small></span></a>`;
}

function accountOverview(box, d, signal) {
  const next = d.books.filter((b) => b.next);
  box.innerHTML = `${figures(d, "dk-f")}${winBar(d)}${runNotes(d)}
    ${card("Books", `<div class="list">${d.books.map(bookRow).join("")}</div>`, { meta: `since the start · prices of ${whenText(asofOf(d))}` })}
    ${chartHtml()}
    <div class="pv-two">${next.length ? card("Next decisions", dl(next.map((b) => [esc(b.short), nextWord(b)])), { cls: "dk-rule" }) : ""}
    ${card("Costs since the start", dl(d.books.map((b) => [esc(b.short), `<span class="mono">${fUsd(b.costs)}</span>${b.kind === "coins" ? `<small class="dk-sub">funding ${fundingWord(b.funding)}</small>` : ""}`])), { info: "<p>Costs are the assumed fees and spreads of all simulated trades; they are already taken off the values. Funding is what holders of coin futures pay each other every few hours.</p>" })}</div>`;
  chartCard(box, d, d.books, signal);
}

/** Long, short and cash as shares of the book. */
export function splitBar(b) {
  const s = splitOf(b), rows = [["long", "Long", s.long], ["short", "Short", Math.abs(s.short)], ["cash", "Not invested", roomOf(b)]].filter(([, , v]) => v > 0.005);
  const label = rows.map(([, l, v]) => `${l} ${fUsd(v)}`).join(", ");
  return `<div class="dk-split" role="img" aria-label="${esc(label)}">${rows.map(([k, , v]) => `<i class="${k}" style="flex:${v.toFixed(2)}"></i>`).join("")}</div>
    <p class="dk-key">${rows.map(([k, l, v]) => `<span><i class="${k}"></i>${l} <b class="mono">${fUsd(v)}</b></span>`).join("")}</p>`;
}

/** One slim bar: how many positions stand above their entry and how many below. */
export function winBar(x) {
  const w = winLoss(x);
  if (!w) return "";
  const [up, down, flat] = wholePercents([w.up, w.down, w.flat]);
  const side = (k, n, pct, usd, word) => `<span class="wl-${k}"><b class="mono">${pct}%</b><span>${n} ${word}${n ? ` <small class="mono">${fUsdSg(usd)}</small>` : ""}</span></span>`;
  const seg = (k, n) => (n ? `<i class="${k}" style="flex:${n}"></i>` : "");
  return `<section class="dk-wl" role="img" aria-label="${w.up} of ${w.n} positions in profit, ${up}%, ${esc(fUsdSg(w.upUsd))}; ${w.down} at a loss, ${down}%, ${esc(fUsdSg(w.downUsd))}${w.flat ? `; ${w.flat} unchanged` : ""}">
    <p>${side("up", w.up, up, w.upUsd, "in profit")}${side("down", w.down, down, w.downUsd, "at a loss")}</p>
    <div class="dk-wlb">${seg("up", w.up)}${seg("flat", w.flat)}${seg("down", w.down)}</div>${w.flat ? `<p class="dk-wlf">${w.flat} unchanged, ${flat}%</p>` : ""}</section>`;
}

const waitingCard = (x) => {
  const list = waitingOf(x);
  return list.length ? card("Waiting", `<ul class="dk-list">${list.map(waitingRow).join("")}</ul>`, { meta: "filled at the next price" }) : "";
};

function bookOverview(box, b, d, signal) {
  const own = b.kind === "own", empty = own && !(b.positions || []).length && !(b.trades || []).length;
  box.innerHTML = `${own ? `<div class="dk-act">${addBtn()}</div>` : ""}${waitingCard(b)}
    ${empty ? `<section class="rs-card">${none("No trades yet. The first one is filled at the first price after you send it.")}</section>` : ""}
    ${figures(b, "dk-f")}${winBar(b)}${runNotes(d)}
    ${empty ? "" : chartHtml()}
    <div class="pv-two">${empty ? "" : card("Money", splitBar(b), { meta: "simulated" })}
    ${card("The book", dl([
      ["Rule", esc(b.rule || "")],
      ["Next decision", nextWord(b)],
      ["Prices of", `${whenText(b.asof)}${marketWord(b) ? `, ${marketWord(b)}` : ""}`],
      ["Trades", String(b.n_trades ?? (b.trades || []).length)],
      ["Costs", fUsd(b.costs)],
      ["Funding", b.kind === "coins" ? fundingWord(b.funding) : ""],
    ]), { cls: "dk-rule" })}</div>`;
  if (!empty) chartCard(box, b, [], signal);
}

// ------------------------------------------------------------------ positions, trades, rules
/** Positions of the account or a book. `extra(p)`: more facts of a position [[label, html]], `note(p)`: a word after its
 *  name, `head`: the head of the columns. */
export function positionsTab(box, x, d, signal, { extra = () => [], note = () => "", head = positionHead() } = {}) {
  const all = positionsOf(x), many = !!x.books, own = all.filter((p) => p.book.kind === "own"), rest = all.filter((p) => p.book.kind !== "own");
  const list = (host, items, opts) => listBox(host, {
    items, signal, first: 15, text: (p) => `${p.symbol} ${nameFor(p)}`,
    filters: [["long", "Long", (p) => p.side !== "short"], ["short", "Short", (p) => p.side === "short"]], ...opts,
  });
  const sums = (items) => { // both totals, because single coins are small
    const sum = (short) => items.filter((p) => (p.side === "short") === short).reduce((s, p) => s + (p.value || 0), 0);
    return [[false, "long"], [true, "short"]].filter(([k]) => sum(k)).map(([k, l]) => `<span class="dk-nb">${l} ${fUsd(sum(k))}</span>`).join(" · ");
  };
  // own positions stand apart: they are the ones that can be closed here
  const mine = many ? own.length > 0 : x.kind === "own", others = many ? rest.length > 0 || !own.length : !mine;
  box.innerHTML = `${x.kind === "own" ? `<div class="dk-act">${addBtn()}</div>` : ""}${waitingCard(x)}
    ${mine ? card("Own trades", '<div class="dk-mine"></div>', { meta: own.length ? "Close sends the closing trade" : "" }) : ""}
    ${others ? card(many ? "Strategies" : "Positions", '<div class="dk-rest"></div>', { meta: sums(rest) }) : ""}`;
  if (mine) {
    list($(".dk-mine", box), own, {
      label: "Own positions", empty: "No position yet.", head: positionHead(true),
      row: (p) => positionRow({ ...p, name: nameFor(p) }, { close: tradeHref("close", p.symbol, kindOf(p, d, kindInNames)) }),
    });
  }
  if (others) {
    list($(".dk-rest", box), rest, {
      label: "Positions", empty: "No position: the book is in cash.", head,
      row: (p) => positionRow({ ...p, name: nameFor(p) }, { note: many ? p.book.short : note(p), extra: [...(many ? [["Book", esc(p.book.short)]] : []), ...extra(p)] }),
    });
  }
}

/** Trades of the account or a book. `group(t)`: the heading of a day, `foot`: what stands below instead of the count. */
export function tradesTab(box, x, d, signal, { group = tradeDay, foot = null } = {}) {
  const items = tradesOf(x), total = (x.books || [x]).reduce((s, b) => s + (b.n_trades || 0), 0);
  box.innerHTML = `${x.kind === "own" ? `<div class="dk-act">${addBtn()}</div>` : ""}${waitingCard(x)}<section class="rs-card dk-tr"></section>${foot != null ? foot : total > items.length ? `<p class="pv-line">${total.toLocaleString("en-US")} trades since the start; the newest ${items.length} are listed.</p>` : ""}`;
  listBox($(".dk-tr", box), {
    items, signal, first: 20, label: "Trades", empty: "No trades yet.", text: (t) => `${t.symbol} ${nameFor(t)}`,
    filters: [["buy", "Buys", (t) => t.side === "buy"], ["sell", "Sells", (t) => t.side === "sell"]], group,
    row: (t) => tradeRow({ ...t, name: nameFor(t) }, { note: x.books ? t.book.short : "" }),
  });
}

function rulesTab(box, d) {
  box.innerHTML = `${d.books.map((b) => card(b.short, `${b.name !== b.short ? `<p class="dk-name">${esc(b.name)}</p>` : ""}${dl([
    ["Rule", esc(b.rule || "")],
    ["Measured against", b.benchmark ? tickerHtml(b.benchmark) : "nothing"],
    ["Next decision", nextWord(b)],
    ["Started with", `${fUsd(b.initial)} on ${dLong(d.start)}`],
  ])}`, { cls: "dk-rule", right: `<a class="pv-link" href="${esc(deskHref(b.id))}">Open</a>` })).join("")}
  ${card("How the account works", `<p class="pv-line">All money here is simulated. No order leaves this site and no broker is connected.</p>
    <p class="pv-line">The account is valued again about every ${esc(d.every_minutes ?? 30)} minutes. While a market is closed its last closing prices stand; coins trade day and night.</p><p class="pv-line">${AFTERWARDS}</p>${runNotes(d)}`)}`;
}

// ------------------------------------------------------------------ the views
async function open(el, { id, tab }, ctx) {
  ctx.setHead({ title: "Our account", tags: [PAPER_TAG] });
  const [d] = await Promise.all([loadDeskAccount(), loadNames(), loadKinds()]);
  if (ctx.signal.aborted) return;
  if (!d) { el.innerHTML = none(NO_DESK); return; }
  if (!id) {
    tabbed(el, {
      tabs: TABS, tab, label: "Our account", signal: ctx.signal, onTab: (k) => ctx.replace(deskHref("", k === "overview" ? "" : k)),
      draw: (box, k, s) => ({ overview: () => accountOverview(box, d, s), positions: () => positionsTab(box, d, d, s), trades: () => tradesTab(box, d, d, s), rules: () => rulesTab(box, d) })[k](),
    });
    return;
  }
  const b = bookOf(d, id);
  if (!b) { ctx.missing("No book called this in our account."); return; }
  ctx.setHead({ title: b.short, tags: [PAPER_TAG] });
  tabbed(el, {
    tabs: BOOK_TABS, tab, label: b.short, signal: ctx.signal, onTab: (k) => ctx.replace(deskHref(id, k === "overview" ? "" : k)),
    draw: (box, k, s) => ({ overview: () => bookOverview(box, b, d, s), positions: () => positionsTab(box, b, d, s), trades: () => tradesTab(box, b, d, s) })[k](),
  });
}

/** What stands behind #/paper/desk: { id, tab }, or null. A tab's name is never a book's. */
export function deskRoute(parts) {
  const [a, b, c, e] = parts, has = (list, k) => list.some(([x]) => x === k);
  if (a !== "paper" || b !== "desk" || parts.length > 4 || c === "trade") return null;
  if (!c) return { id: "", tab: "overview" };
  if (has(TABS, c)) return e ? null : { id: "", tab: c };
  return !e ? { id: c, tab: "overview" } : has(BOOK_TABS, e) ? { id: c, tab: e } : null;
}

export function initDeskAccount() {
  registerView({ match: deskRoute, open });
}
