// Parts that the paper views share: rows with two lines that never need sideways scrolling (positions, trades),
// lists with search, filter and "Show more", a return chart with its readout, and a view made of tabs.
import { $, esc, isNum, fPct, fSgnPct, dLong } from "./lab-kit.js";
import { icon } from "./icons.js";
import { linesChart } from "./charts.js";
import { mountViz } from "./viz.js";
import { swipeTabs, tabDeck } from "./swipe-tabs.js";
import { readoutHtml } from "./charts-lab.js";
import { isoHome } from "./util.js";
import { tickerHtml } from "./tickers.js";
import { tone } from "./paper-data.js";
import { fPrice, fQty, fUsd, fUsdSg, homeDay, whenText, strange } from "./desk-account-data.js";

/** A tab bar. tabs: [[key, label]]. `main`: the view's own tabs, which a swipe changes. */
export const segHtml = (tabs, cur, label, { main = false, cls = "" } = {}) =>
  `<div class="seg${cls ? ` ${cls}` : ""}"${main ? " data-swipe-tabs" : ""} role="group" aria-label="${esc(label)}">${tabs.map(([k, l]) => `<button type="button" data-k="${esc(k)}" aria-pressed="${k === cur}"><span>${esc(l)}</span></button>`).join("")}</div>`;
/** Calls onPick(key) when another button of the bar is pressed. */
export function bindSeg(bar, onPick, signal) {
  bar?.addEventListener("click", (e) => {
    const b = e.target.closest("button[data-k]");
    if (!b || b.getAttribute("aria-pressed") === "true") return;
    bar.querySelectorAll("button").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
    onPick(b.dataset.k);
  }, { signal });
}

/**
 * A view of tabs below `el`: the bar, and the tabs kept drawn so that a swipe brings the neighbour in under the
 * finger (swipe-tabs.js). draw(box, key, signal) fills one; onTab(key) follows a change with the address.
 */
export function tabbed(el, { tabs, tab, label, draw, onTab, signal }) {
  el.innerHTML = `${segHtml(tabs, tab, label, { main: true, cls: "pv-seg" })}<div class="pv-body"></div>`;
  const deck = tabDeck($(".pv-body", el), tabs.map(([k]) => k), (box, key, own) => {
    box.classList.add("pv-tab");
    draw(box, key, own);
    mountViz(box);
  }, { signal });
  bindSeg($(".pv-seg", el), (k) => { onTab(k); deck.show(k); }, signal);
  deck.show(tab);
  swipeTabs(el, { signal, deck });
}

// ------------------------------------------------------------------ positions
/** Today's course of one position against the close before, as a small line, green when it earns (a falling short). */
export function spark(p, w = 92, h = 24) {
  const now = (p.course || []).map((c) => c[1]).filter(isNum);
  if (now.length < 2 || !isNum(p.before)) return "";
  const v = [p.before, ...now], lo = Math.min(...v), hi = Math.max(...v), span = hi - lo || 1;
  const x = (i) => (1 + (i * (w - 2)) / (v.length - 1)).toFixed(1);
  const y = (q) => (h - 2 - ((q - lo) * (h - 4)) / span).toFixed(1);
  const said = `${p.symbol} today from ${fPrice(p.before)} to ${fPrice(v.at(-1))}, low ${fPrice(lo)}, high ${fPrice(hi)}`;
  return `<svg class="pl-spark ${tone(isNum(p.today) ? p.today : p.side === "short" ? p.before - v.at(-1) : v.at(-1) - p.before)}" viewBox="0 0 ${w} ${h}" role="img" aria-label="${esc(said)}"><line x1="1" x2="${w - 1}" y1="${y(p.before)}" y2="${y(p.before)}"/><polyline points="${v.map((q, i) => `${x(i)},${y(q)}`).join(" ")}"/></svg>`;
}

const pair = (main, sub, cls = "") => `<span class="dk-n mono"><b${cls ? ` class="${cls}"` : ""}>${main}</b><small${cls && sub ? ` class="${cls}"` : ""}>${sub}</small></span>`;
const symbolHtml = (x) => (strange(x) ? `<b class="mono">${esc(x.symbol)}</b>` : tickerHtml(x.symbol));
const facts = (rows) => `<dl class="dk-dl">${rows.filter(([, v]) => v !== "" && v != null).map(([k, v]) => `<div><dt>${k}</dt><dd>${v}</dd></div>`).join("")}</dl>`;

/** The head of the columns, from 760 px. `day`: what the change is of, `course`: whether the rows have a small line. */
export const positionHead = (close = false, { day = "today", course = true } = {}) => `<div class="dk-row dk-head${close ? " has-x" : ""}" aria-hidden="true"><div class="dk-sum"><span>Position</span><span>${course ? "Today" : ""}</span><span>Price</span><span>Change ${esc(day)}</span><span>Since entry</span><span>Value</span></div></div>`;

/**
 * One position as a row that opens: name and value above, today and since entry below. p: { symbol, name, side,
 * qty, price, before, value, weight, today, today_usd, pnl, pnl_usd, entry, entry_date, group, course }.
 * `note` stands after the name, `extra`: more facts [[label, html]], `close`: address of its closing form.
 */
export function positionRow(p, { note = "", extra = [], close = "" } = {}) {
  const short = p.side === "short";
  return `<li class="dk-row${close ? " has-x" : ""}"><details><summary class="dk-sum">
      <span class="dk-id"><b class="mono">${esc(p.symbol)}</b><small>${short ? '<i class="dk-short">short</i> ' : ""}${esc(p.name || "")}${note ? `<span class="dk-wi">${p.name ? " · " : ""}${esc(note)}</span>` : ""}</small></span>
      <span class="dk-sp">${spark(p)}</span>
      ${pair(fPrice(p.price), `<span class="dk-p ${tone(p.today)}">${fSgnPct(p.today, 2)}</span>`)}
      <span class="dk-n mono dk-w"><b class="${tone(p.today)}">${fSgnPct(p.today, 2)}</b><small>${fUsdSg(p.today_usd)}</small></span>
      <span class="dk-n mono dk-w"><b class="${tone(p.pnl)}">${fSgnPct(p.pnl, 2)}</b><small>${fUsdSg(p.pnl_usd)}</small></span>
      ${pair(fUsd(p.value), `<span class="dk-p ${tone(p.today_usd)}">${fUsdSg(p.today_usd)}</span>${isNum(p.weight) ? `<span class="dk-w">${fPct(p.weight, 1)}</span>` : ""}`)}
      ${icon("chev-down", 16)}</summary>
    ${facts([
      ["Symbol", `${symbolHtml(p)}${p.name ? ` ${esc(p.name)}` : ""}`],
      ["Since entry", isNum(p.pnl) ? `<span class="${tone(p.pnl)}">${fSgnPct(p.pnl, 2)} · ${fUsdSg(p.pnl_usd)}</span>` : ""],
      ["Entry", isNum(p.entry) ? `${fPrice(p.entry)}${p.entry_date ? ` on ${dLong(p.entry_date)}` : ""}` : ""],
      ["Last close", isNum(p.before) ? fPrice(p.before) : ""],
      ["Quantity", fQty(p.qty)],
      ["Share of the book", isNum(p.weight) ? fPct(p.weight, 1) : ""],
      ["Held by", p.group ? esc(p.group) : ""],
      ...extra,
    ])}</details>${close ? `<a class="pill dk-x" href="${esc(close)}" aria-label="Close ${esc(p.symbol)}">Close</a>` : ""}</li>`;
}

// ------------------------------------------------------------------ trades
export function tradeRow(t, { note = "" } = {}) {
  const buy = t.side === "buy";
  return `<li class="dk-row"><details><summary class="dk-sum dk-t">
      <span class="dk-id"><b><span class="dk-side">${buy ? "Buy" : "Sell"}</span> <span class="mono">${esc(t.symbol)}</span></b><small>${esc([isoHome(t.time), t.name, note].filter(Boolean).join(" · "))}</small></span>
      <span class="dk-why dk-w">${esc(t.why || "")}</span>
      ${pair(fUsd(t.value), `${fQty(t.qty)} at ${fPrice(t.price)}`)}
      ${icon("chev-down", 16)}</summary>
    ${facts([["Symbol", `${symbolHtml(t)}${t.name ? ` ${esc(t.name)}` : ""}`], ["Why", esc(t.why || "")], ["Quantity", fQty(t.qty)], ["Price", fPrice(t.price)], ["Cost", fUsd(t.cost)]])}</details></li>`;
}
/** A heading for every new day (Berlin) in a list of trades. */
export const tradeDay = (t) => dLong(homeDay(t.time));

/** A trade that waits for its price. */
export const waitingRow = (t) => `<li class="dk-row"><div class="dk-sum dk-t"><span class="dk-id"><b><span class="dk-side">${t.side === "buy" ? "Buy" : t.side === "close" ? "Close" : "Sell"}</span> <span class="mono">${esc(t.symbol)}</span></b><small>sent ${esc(whenText(t.time))}</small></span>${pair(Number(t.usd) > 0 ? fUsd(Number(t.usd)) : "all of it", t.stage === "sent" ? "tap Create on GitHub" : t.stage === "taken" ? "taken, being booked" : "waiting")}</div></li>`;

// ------------------------------------------------------------------ lists
/**
 * A long list, drawn a part at a time. opts: { items, row(item) -> <li> html, first, step, text(item) -> what the
 * search looks in (no search field without it), filters: [[key, label, test]], group(item) -> heading, head: html,
 * empty, label, signal }. Search and filter appear only when the list is longer than its first part.
 */
export function listBox(host, { items, row, first = 12, step = 30, text = null, filters = null, group = null, head = "", empty = "Nothing here yet.", label = "List", signal }) {
  if (!items.length) { host.innerHTML = `<p class="rs-none">${esc(empty)}</p>`; return; }
  const long = items.length > first, kinds = filters?.filter(([, , test]) => items.some(test)) || [];
  let shown = first, find = "", kind = "";
  const bar = kinds.length > 1 ? segHtml([["", "All"], ...kinds], "", `${label}: which`, { cls: "dk-filter" }) : "";
  const field = long && text ? `<input type="search" class="dk-find" placeholder="Find a symbol" aria-label="${esc(label)}: find a symbol" autocomplete="off" autocapitalize="characters" spellcheck="false" enterkeyhint="search">` : "";
  host.innerHTML = `${bar || field ? `<div class="dk-tools">${bar}${field}</div>` : ""}${head}<ul class="dk-list" aria-label="${esc(label)}"></ul><p class="rs-none" role="status" hidden>Nothing found.</p><button type="button" class="more-btn dk-more" hidden></button>`;
  const ul = $(".dk-list", host), btn = $(".dk-more", host), miss = $(".rs-none", host), top = $(".dk-head", host);
  const draw = () => {
    const test = kinds.find(([k]) => k === kind)?.[2], q = find.trim().toLowerCase();
    const list = items.filter((x) => (!test || test(x)) && (!q || text(x).toLowerCase().includes(q)));
    let last = null;
    ul.innerHTML = list.slice(0, shown).map((x) => {
      const g = group?.(x), h = g && g !== last ? `<li class="dk-day">${esc(g)}</li>` : "";
      last = g;
      return h + row(x);
    }).join("");
    miss.hidden = list.length > 0;
    if (top) top.hidden = !list.length;
    const rest = list.length - shown;
    btn.hidden = rest <= 0;
    btn.textContent = rest > step ? `Show ${step} more of ${rest}` : `Show the other ${rest}`;
  };
  btn.addEventListener("click", () => {
    const from = ul.children.length;
    shown += step;
    draw();
    ul.children[from]?.querySelector("summary")?.focus({ preventScroll: true });
  }, { signal });
  $(".dk-find", host)?.addEventListener("input", (e) => { find = e.target.value; shown = first; draw(); }, { signal });
  bindSeg($(".dk-filter", host), (k) => { kind = k; shown = first; draw(); }, signal);
  draw();
}

// ------------------------------------------------------------------ the chart
/** A return chart with its readout and key. lines: [{ name, short?, values, color, width?, dash? }]; time: x are instants. */
export function returnChart(host, { x, lines, time = false, label, none: empty, signal }) {
  const drawn = lines.filter((l) => l.values.filter(isNum).length >= 2);
  if (x.length < 2 || !drawn.length) { host.innerHTML = `<p class="rs-none">${esc(empty)}</p>`; return; }
  const at = time ? x.map(isoHome) : x;
  host.innerHTML = `<div class="readout pv-read" aria-live="off"></div><div class="plot dk-plot"></div>${drawn.length > 1 ? `<div class="lg">${drawn.map((l) => `<span><i${l.dash ? ` class="dash" style="color:${l.color}"` : ` style="background:${l.color}"`} aria-hidden="true"></i>${esc(l.name)}</span>`).join("")}</div>` : ""}`;
  const read = $(".pv-read", host);
  const show = (i) => { // without a finger on the chart: the newest figure of every line
    const k = i ?? x.length - 1, of = (l) => (i == null ? l.values.findLast(isNum) : l.values[k]);
    read.innerHTML = readoutHtml([[time ? at[k] : dLong(at[k])], ...drawn.map((l) => [l.name, fSgnPct(of(l), 2), tone(of(l))])]);
  };
  show(null);
  linesChart($(".dk-plot", host), { x: at, xKind: time ? "time" : "date", series: drawn, zero: true, fmt: (v) => fSgnPct(v, 2), label, signal, onRead: show });
}
