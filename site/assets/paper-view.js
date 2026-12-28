// The full views of the paper book: one view "Paper book" with four tabs, each with its own address
// (#/paper/performance, shortfall, positions, fills). Figures and texts come from paper-data.js.
// Paper trading only: no real money.
import { registerView } from "./router.js";
import { $, esc, tip, more, capCls, isNum, fNum, fPct, fSgnPct, dLong, dShort, thousands, figStrip, table, card, infoBtn, none } from "./lab-kit.js";
import { linesChart, legendToggles } from "./charts.js";
import { readoutHtml } from "./charts-lab.js";
import { viz } from "./viz.js";
import { gapRows, workColumns, fillDots } from "./charts-paper.js";
import {
  loadPaper, PAPER_TAG, APPROVAL, EXPLAIN, bookLabel, shortBook, nameHtml, bookHref, isPending, statusPill,
  stateOf, closesOf, returnsOf, tone, allSeries, gapOf, investedOf, allFills, accountOf, usd, heldOf, openOf,
} from "./paper-data.js";
import { tickerHtml, namedHtml, nameOf } from "./tickers.js";
import { liveHtml, mountLive } from "./paper-live.js";
import { loadPaperLive } from "./market-data.js";
import { tabbed } from "./desk-account-kit.js";

const TABS = [["performance", "Performance"], ["shortfall", "Shortfall"], ["positions", "Positions"], ["fills", "Fills"]];
const PENDING = "First close pending";
const NO_FILLS = "No fills yet.";
const NO_BUILD = "The paper book is not in this build.";
const ROWS = 15;

const bookLink = (b) => `<a class="pv-link" href="${esc(bookHref(b))}" aria-label="${esc(shortBook(b.name))}">${nameHtml(b)}</a>`;
/** A cell of two lines on a phone: below the figure stands what a wider table shows in columns of its own. */
export const fold = (main, ...below) => `${main}<small class="pv-sub">${below.filter(Boolean).join(" · ")}</small>`;
const fig = (v, d = 2) => `<span class="${tone(v)}">${fSgnPct(v, d)}</span>`;
const bp = (v) => (isNum(v) ? `${fNum(v, 1)} bp` : "–");
const showAll = (id, n) => {
  const b = more(id, n, ROWS);
  return b ? `<div class="more-wrap">${b}</div>` : "";
};

/** The status of a book; awaiting approval opens what that means. */
export const statusTip = (b) => (isPending(b) ? tip(APPROVAL, statusPill(b), { title: "Awaiting approval", cls: "plain" }) : statusPill(b));

// ------------------------------------------------------------------ performance
const columnsInfo = `<p>Model: ${EXPLAIN.model}</p><p>Alpaca paper: ${EXPLAIN.alpaca}</p><p>Benchmark: simply holding the benchmark over the same days.</p><p>${EXPLAIN.shortfall(null)}</p>`;
const booksCard = (d) => card("Return since start", booksTable(d), { info: columnsInfo });
/** A hue per book; books behind their benchmark are greyed, but keep their hue. */
const lineStyle = (i, ahead) => {
  const hue = `var(--pv-c${(i % 6) + 1})`;
  return ahead ? { color: hue, width: 2.2 } : { color: `color-mix(in srgb, ${hue} 45%, var(--faint))`, width: 1.4, ...(i >= 6 ? { dash: "4 3" } : {}) };
};

function booksTable(d) {
  return table({
    cls: "pv-books",
    head: ["Book", "Model", '<span class="w-long">Alpaca paper</span><span class="w-short" aria-hidden="true">Alpaca</span>', "Benchmark", "Shortfall", "Status"],
    rows: d.books.map((b) => {
      const r = returnsOf(b);
      return { cells: [fold(bookLink(b), `${esc(b.benchmark)} ${fSgnPct(r.benchmark, 2)}`, isPending(b) ? '<span class="note">awaiting approval</span>' : ""), fig(r.model), fig(r.alpaca), `<span class="sec pv-bm">${esc(b.benchmark)}</span> ${fig(r.benchmark)}`, fig(r.shortfall), statusTip(b)] };
    }),
  });
}

function performance(box, d, signal) {
  const all = allSeries(d), x = all.dates;
  if (x.length < 2) {
    box.innerHTML = `${none("The chart appears after the second close.")}${booksCard(d)}`;
    return;
  }
  const seen = new Set();
  const series = all.books.map(({ b, values }, i) => {
    let name = bookLabel(b);
    if (seen.has(name)) name = `${name} ${i + 1}`; // the legend keys lines by name
    seen.add(name);
    return { name, short: name, values, ...lineStyle(i, returnsOf(b).ahead === true) };
  }).filter((s) => s.values.filter(isNum).length >= 2); // no line from one close; the table below has every book
  box.innerHTML = `<section class="rs-card pv-perf">
    <div class="readout pv-read" aria-live="off"></div>
    <div class="plot pv-plot"></div>
    <div class="lg pv-legend" role="group" aria-label="Lines">${series.map((s) => `<button type="button" data-line="${esc(s.name)}" aria-pressed="true"><i style="background:${s.color}" aria-hidden="true"></i>${esc(s.name)}</button>`).join("")}</div>
    <p class="pv-line">Bold: ahead of its benchmark</p>
  </section>${booksCard(d)}`;
  const read = $(".pv-read", box);
  let hidden = new Set(), at = null;
  const show = () => {
    const i = at ?? x.length - 1;
    read.innerHTML = readoutHtml([["Date", dLong(x[i])], ...series.filter((s) => !hidden.has(s.name)).map((s) => [s.name, fSgnPct(s.values[i], 2), tone(s.values[i])])]);
  };
  show();
  const chart = linesChart($(".pv-plot", box), {
    x, series, xKind: "date", zero: true, endLabels: true, fmt: (v) => fSgnPct(v, 1),
    label: "Model return of every book since the start", signal, onRead: (i) => { at = i; show(); },
  });
  legendToggles($(".pv-perf", box), chart, { signal, onChange: (h) => { hidden = new Set(h); show(); } });
}

// ------------------------------------------------------------------ shortfall
function shortfall(box, d) {
  const gaps = d.books.map((b) => ({ b, g: gapOf(b) }));
  const rows = gaps.filter((x) => x.g).map(({ b, g }) => ({ label: bookLabel(b), name: shortBook(b.name), model: g.model, alpaca: g.alpaca, shortfall: g.shortfall }));
  const work = d.books.map((b) => ({ b, ...investedOf(b) }));
  let main;
  if (!rows.length) main = none(NO_FILLS);
  else {
    const open = d.account?.open?.shares;
    const why = open ? `<p class="pv-line">${thousands(open)} ordered shares are not filled, so the account is mostly cash: the gap mainly shows that, not slippage.</p>` : "";
    const key = (cls, text, title, inner) => tip(text, `<i class="${cls}" aria-hidden="true"></i>${inner}`, { title, cls: "plain pv-key" });
    const chart = closesOf(d) < 2 ? none("The chart appears after the second close.") : `<section class="rs-card">
      <div class="pv-keys">${key("m", EXPLAIN.model, "Model", "Model")}${key("a", EXPLAIN.alpaca, "Alpaca paper", "Account")}${key("s", EXPLAIN.shortfall(null), "Shortfall", "Shortfall")}</div>
      <div class="pv-gap" style="height:${Math.max(200, rows.length * 58 + 44)}px">${viz((w, h) => gapRows(w, h, rows, { big: true }))}</div>
    </section>`;
    main = `${why}${chart}${card("By book", table({
      cls: "pv-sf",
      head: ["Book", "Model", "Account", "Shortfall", "Average fill", "Fills with a reference", "Since"],
      rows: gaps.map(({ b, g }) => ({ cells: [fold(bookLink(b), g?.fills ? `${thousands(g.fills)} ${g.fills === 1 ? "fill" : "fills"}, average ${bp(g.slippage)}` : "no fills"), fig(g?.model), fig(g?.alpaca), fig(g?.shortfall), bp(g?.slippage), g ? thousands(g.fills) : "–", dLong(g?.since)] })),
    }), { meta: "over common days" })}`;
  }
  const cols = work.map(({ b, model, alpaca }) => ({ label: bookLabel(b), model, alpaca }));
  box.innerHTML = `${main}<section class="well pv-work"><h3><span>Money at work</span></h3>
    <div class="pv-cols">${viz((w, h) => workColumns(w, h, cols, { big: true }))}</div>
    ${table({ cls: "pv-worked", head: ["Book", "Model invested", "Account invested"], rows: work.map(({ b, model, alpaca }) => ({ cells: [bookLink(b), fPct(model, 0), fPct(alpaca, 0)] })) })}
  </section>`;
}

// ------------------------------------------------------------------ positions: the account, then the targets
function positions(box, d, signal) {
  const a = accountOf(d), h = heldOf(d), byId = new Map(d.books.map((b) => [b.id, b]));
  const bookName = (k) => (byId.has(k) ? bookLabel(byId.get(k)) : k);
  const held = h?.rows || [], waiting = openOf(d);
  if (!a.net.length && !held.length && !waiting.length && !a.crossed.length && !a.unallocated.length && a.equity == null) {
    box.innerHTML = liveHtml(d) || none(stateOf(d) === "waiting" ? PENDING : "No account positions yet.");
    mountLive(box, d, signal);
    return;
  }
  const over = new Set(a.overlap.map((o) => o.symbol));
  const day = h?.asof || a.asof;
  const figs = a.equity == null ? "" : figStrip("pv-acc", [
    { k: "Account value", v: usd(a.equity), s: `close of ${dLong(day)}${h?.broker_equity != null ? ` · Alpaca reported ${usd(h.broker_equity)}` : ""}` },
    ...(h ? [{ k: "Stocks held", v: usd(h.invested), s: `${fPct(h.equity ? h.invested / h.equity : null, 1)} of the account` }, { k: "Cash", v: usd(h.cash), s: "not invested" }] : []),
    { k: "Account return", v: fSgnPct(a.ret, 2), klass: tone(a.ret), s: a.initial != null ? `since the start at ${usd(a.initial)}` : "since the start" },
  ], h ? "k4" : "");
  const un = !a.unallocated.length ? "" : `<section class="rs-card pv-un"><p>Unallocated (broker minus books): <b class="down">${a.unallocated.map((u) => `${tickerHtml(u.symbol)} ${u.qty > 0 ? "+" : ""}${thousands(u.qty)}`).join(", ")}</b>.</p>${a.unallocatedValue == null ? "" : `<p class="pv-line">Value <b class="down mono">${usd(a.unallocatedValue)}</b></p>`}</section>`;
  const split = (symbol, books, fmt) => {
    const e = Object.entries(books || {});
    if (!e.length) return "–";
    const short = e.map(([k, v]) => `${esc(bookName(k))} ${fmt(v)}`).join(" · ");
    return tip(e.map(([k, v]) => `${bookName(k)} ${fmt(v)}`).join("\n"), short, { title: `${nameOf(symbol) ? `${symbol} · ${nameOf(symbol)}` : symbol}, split by book`, cls: "plain pv-split" });
  };
  const booksOf = (books, fmt) => Object.entries(books || {}).map(([k, v]) => `<span class="dk-nb">${esc(bookName(k))} ${fmt(v)}</span>`).join(", ");
  const inAccount = !h ? "" : card("Held in the account", held.length ? table({
    cls: "pv-held-t",
    head: ["Symbol", "Shares", "Close price", "Value", "Share of account", "Books"], align: ["l", "r", "r", "r", "r", "l"],
    rows: held.map((p) => ({ cells: [fold(namedHtml(p.symbol), booksOf(p.books, thousands)), fold(thousands(p.qty), isNum(p.price) ? `at ${fNum(p.price, 2)}` : ""), isNum(p.price) ? fNum(p.price, 2) : "–", fold(usd(p.value), fPct(p.weight, 1)), fPct(p.weight, 1), split(p.symbol, p.books, thousands)] })),
  }) : none("No stock held."), { meta: `broker record, close of ${dLong(day)}` });
  const unfilled = !waiting.length ? "" : card("Ordered, not filled", table({
    cls: "pv-open",
    head: ["Symbol", "Shares", "Books"], align: ["l", "r", "l"],
    rows: waiting.map((o, i) => ({ cls: capCls(i, ROWS), grp: "pv-open", cells: [fold(namedHtml(o.symbol), booksOf(o.books, thousands)), thousands(o.qty), split(o.symbol, o.books, thousands)] })),
  }) + showAll("pv-open", waiting.length), { meta: "not owned; ordered again in the next session" });
  const lines = [
    a.net.length ? `What the rules want the account to be, not what it holds. ${a.net.length} names after netting.` : "",
    a.overlap.length ? `Overlap: ${a.overlap.length} names are wanted by several books, whose shares stand with the name; one net order per name is sent.` : a.net.length ? "No name is wanted by more than one book." : "",
  ].filter(Boolean).map((x) => `<p class="pv-line">${x}</p>`).join("");
  const targets = !a.net.length ? "" : card("What the books target (model)", lines + table({
    cls: "pv-net",
    head: ["Symbol", "Target share of account", "Shares held", "Books"], align: ["l", "r", "r", "l"],
    rows: a.net.map((o, i) => ({
      cls: capCls(i, ROWS), grp: "pv-net",
      cells: [fold(`${namedHtml(o.symbol)}${over.has(o.symbol) ? '<span class="tagb">overlap</span>' : ""}`, booksOf(o.books, (v) => fPct(v, 1))), fPct(o.total, 1), thousands(a.positions.get(o.symbol)?.qty ?? 0), split(o.symbol, o.books, (v) => fPct(v, 1))],
    })),
  }) + showAll("pv-net", a.net.length), { meta: "model, not holdings" });
  const crossedNow = a.crossed.length ? `<p class="pv-line">${a.crossed.map((c) => `${tickerHtml(c.symbol)} ${thousands(c.crossed)} sh`).join(", ")} crossed between books at the last close without a market order.</p>` : "";
  const crossed = !a.crossed.length ? "" : card("Crossed orders", table({
    cls: "pv-cross",
    head: ["Symbol", "Bought", "Sold", "Crossed", "Net to market"],
    rows: a.crossed.map((c) => ({ cells: [namedHtml(c.symbol), thousands(c.buy), thousands(c.sell), fold(thousands(c.crossed), `${thousands(c.buy)} in, ${thousands(c.sell)} out`), thousands(c.net)] })),
  }), { meta: "last close" });
  const live = liveHtml(d);
  const official = live && figs ? '<h3 class="pl-h">Official record of the last close</h3>' : "";
  box.innerHTML = `${live}${official}${figs}${un}${inAccount}${unfilled}${targets}${crossedNow}${crossed}`;
  mountLive(box, d, signal);
}

// ------------------------------------------------------------------ fills
/** What only a private build adds: the broker's fills with time and reference price, every order, the model's costs. */
function accountHtml(d) {
  const f = d.full;
  if (!f) return "";
  const part = (id, title, head, align, list, cells, info, cls = "") => `<section class="rs-card"><div class="rs-h"><h3>${title}</h3>${infoBtn(id, title)}<span class="rs-meta">newest first</span></div><div class="info" id="${id}"><p>${info}</p></div>
    ${list.length ? table({ cls, head, align, rows: list.map((x, i) => ({ cls: capCls(i, ROWS), grp: `${id}-r`, cells: cells(x) })) }) + showAll(`${id}-r`, list.length) : none("Nothing on file yet.")}</section>`;
  const name = (id) => { const b = d.books.find((k) => k.id === id); return b ? bookLink(b) : esc(id); };
  const how = { day: "market", cls: "market-on-close" }, px = (v) => (isNum(v) ? fNum(v, 2) : "–");
  return part("pv-i-bf", "Fills at the broker", ["Date", "Time", "Symbol", "Side", "Qty", "Fill price", "Official close", "Slippage"], ["l", "l", "l", "l", "r", "r", "r", "r"], f.fills,
    (x) => [fold(dShort(x.date), esc(x.fill_time || "")), esc(x.fill_time || "–"), namedHtml(x.symbol), esc(x.side), thousands(x.qty), fold(px(x.fill_price), bp(x.slippage_bp)), px(x.ref_close), bp(x.slippage_bp)],
    "One line per fill of the shared account, before it is split between the books. Times are New York. Slippage is measured against the official close of the day. The paper account charges no commission.", "pv-broker")
    + part("pv-i-or", "Orders", ["Date", "Symbol", "Side", "Ordered", "Filled", "How it ended", "Type"], ["l", "l", "l", "r", "r", "l", "l"], f.orders,
      (x) => [dShort(x.date), fold(namedHtml(x.symbol), esc(x.status || "")), esc(x.side), thousands(x.qty), thousands(x.filled_qty), esc(x.status || "–"), esc(how[x.time_in_force] || x.time_in_force || "–")],
      "Every order sent to the paper account and how it ended.", "pv-orders")
    + part("pv-i-mc", "Costs of the model books", ["Date", "Book", "Traded", "Before costs", "Cost", "After costs"], ["l", "l", "r", "r", "r", "r"], f.model_costs,
      (x) => [dShort(x.date), name(x.book), fPct(x.turnover, 1), fPct(x.gross_ret, 2), fPct(x.cost, 3), fold(fPct(x.ret, 2), `cost ${fPct(x.cost, 3)}`)],
      "What the rules are charged on paper: the share of the book that was traded that day, the day's return before and after the assumed cost.", "pv-mc");
}

function fills(box, d) {
  const all = allFills(d);
  if (!all.length) { box.innerHTML = none(stateOf(d) === "waiting" ? PENDING : NO_FILLS) + accountHtml(d); return; }
  const drawn = all.filter((f) => isNum(f.slippage_bp)).map((f) => f.slippage_bp);
  const counts = d.books.map((b) => b.implementation_shortfall?.n_fills_with_reference).filter(isNum);
  const mean = drawn.length ? drawn.reduce((s, v) => s + v, 0) / drawn.length : null;
  const figs = figStrip("pv-ff", [
    { k: "Bookings", v: thousands(all.length), s: "all books" },
    { k: "With a reference", v: counts.length ? thousands(counts.reduce((s, v) => s + v, 0)) : "–", s: "a close to compare with" },
    { k: "Average slippage", v: bp(mean), s: `mean of ${thousands(drawn.length)} ${drawn.length === 1 ? "booking" : "bookings"}` },
  ], "k3");
  const dots = !drawn.length ? "" : `<section class="well"><h3><span>Distance from the closing price</span></h3><div class="pv-dots">${viz((w, h) => fillDots(w, h, drawn, { big: true }))}</div></section>`;
  const rows = all.map((f, i) => ({
    cls: capCls(i, ROWS), grp: "pv-fills",
    cells: [fold(dShort(f.date), esc(f.side)), fold(namedHtml(f.symbol), esc(bookLabel(f.book))), bookLink(f.book), esc(f.side), thousands(f.qty), fold(isNum(f.fill_price) ? fNum(f.fill_price, 2) : "–", f.kind === "cross" ? "crossed" : bp(f.slippage_bp)), f.kind === "cross" ? "crossed at the close" : "market order", bp(f.slippage_bp)],
  }));
  box.innerHTML = `${figs}${dots}<section class="rs-card"><div class="rs-h"><h3>Fills</h3>${infoBtn("pv-i-fills", "Fills")}<span class="rs-meta">newest first</span></div>
    <div class="info" id="pv-i-fills"><p>${EXPLAIN.fills}</p></div>
    ${table({ cls: "pv-fills-t", head: ["Date", "Symbol", "Book", "Side", "Qty", "Fill price", "How", "Slippage"], align: ["l", "l", "l", "l", "r", "r", "l", "r"], rows })}${showAll("pv-fills", all.length)}</section>${accountHtml(d)}`;
}

const DRAW = { performance, shortfall, positions, fills };

// ------------------------------------------------------------------ the view
async function open(el, { tab }, ctx) {
  ctx.setHead({ title: "Paper book", tags: [PAPER_TAG] });
  const [d, live] = await Promise.all([loadPaper().catch(() => null), loadPaperLive()]);
  if (ctx.signal.aborted) return;
  if (stateOf(d) === "missing") { // the account during the day may be there without the books
    el.innerHTML = `${liveHtml({ live })}${none(NO_BUILD)}`;
    mountLive(el, { live }, ctx.signal);
    return;
  }
  tabbed(el, {
    tabs: TABS, tab, label: "Paper book", signal: ctx.signal, onTab: (k) => ctx.replace(`#/paper/${k}`),
    draw(box, k, signal) {
      box.classList.add(`pv-${k}`);
      if (stateOf(d) === "waiting" && k !== "positions") box.innerHTML = none(PENDING);
      else DRAW[k](box, d, signal);
    },
  });
}

export function initPaperViews() {
  registerView({
    match: (parts) => (parts.length === 2 && parts[0] === "paper" && TABS.some(([k]) => k === parts[1]) ? { tab: parts[1] } : null),
    open,
  });
}
