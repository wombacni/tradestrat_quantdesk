// One paper book (#/paper/<id>): its figures and the conditions
// for what appears before the first close. Paper trading only: no real money.
import { registerView } from "./router.js";
import { $, esc, tip, more, capCls, isNum, fNum, fPct, fSgnPct, dir, dLong, dShort, thousands, figStrip, table, card, disclose, none } from "./lab-kit.js";
import { linesChart } from "./charts.js";
import { readoutHtml } from "./charts-lab.js";
import { statusTip, fold } from "./paper-view.js";
import {
  loadPaper, PAPER_TAG, NOTE, APPROVAL, EXPLAIN, bookLabel, shortBook, isPending, hasRows, startWord, returnsOf, tone, bookSeries,
  holdingsOf, fillsOf, sourceLine, signalLine, noteLabel,
} from "./paper-data.js";
import { namedHtml, tickerHtml } from "./tickers.js";

const BUILD = "It is written by <code>python -m quantdesk.paper build</code>.";
const FILL_ROWS = 10;

function figures(b) {
  const r = returnsOf(b), sf = b.implementation_shortfall;
  const item = (k, v, s, info) => ({ k, v: fSgnPct(v, 2), klass: tone(v), s, info });
  return figStrip("pv-kf", [
    item("Model", r.model, "rules applied at each close", EXPLAIN.model),
    item("Alpaca paper", r.alpaca, b.alpaca ? "market orders before the close" : "no fills yet", EXPLAIN.alpaca),
    item(esc(b.benchmark), r.benchmark, "the yardstick", EXPLAIN.benchmark(b)),
    item("Shortfall", r.shortfall, sf && isNum(sf.avg_slippage_bp) ? `avg fill ${fNum(sf.avg_slippage_bp, 1)} bp` : "Alpaca minus model", EXPLAIN.shortfall(sf)),
  ], "k4");
}

/** Research-assumed costs: one figure, or one per symbol. */
function costs(c) {
  if (isNum(c)) return `${c} bp per side`;
  const e = Object.entries(c || {});
  return e.length ? e.map(([s, v]) => `${tickerHtml(s)} ${esc(v)} bp`).join(", ") + " per side" : "–";
}

/** Before the first close: what is already known about the book. */
function facts(b) {
  const rows = [
    ["Measured against", tickerHtml(b.benchmark)],
    ["Share of the account", isNum(b.sleeve) ? `${fPct(b.sleeve, 1)} at the start` : "–"],
    ["Costs in the model", costs(b.model?.cost_bps)],
  ];
  return `<section class="rs-card"><dl class="pv-facts">${rows.map(([k, v]) => `<div><dt>${k}</dt><dd>${v}</dd></div>`).join("")}</dl></section>`;
}

function signals(b) {
  const s = b.signals || {};
  let out = `<p class="pv-sig">${signalLine(b)}</p>`;
  if (s.signals) out += table({ cls: "pv-ibs", head: ["ETF", "IBS", "Rule says"], rows: s.signals.map((x) => ({ cells: [namedHtml(x.symbol), fNum(x.ibs, 2), x.entry ? '<span class="hot">buy (IBS below the entry level)</span>' : x.hold ? "hold" : "flat"] })) });
  else if (s.target) out += table({ head: ["Target symbol", "Weight"], rows: s.target.map((x) => ({ cells: [namedHtml(x.symbol), fPct(x.weight, 0)] })) });
  if (b.sub_sleeves?.length) out += table({ head: ["Sub-sleeve", "Share of the book"], align: ["l", "r"], rows: b.sub_sleeves.map((x) => ({ cells: [`<b>${esc(x.component)}</b>`, fPct(x.weight, 1)] })) });
  return out;
}

function holdings(b) {
  const hold = holdingsOf(b);
  return hold.length
    ? table({ cls: "pv-hold", head: ["Symbol", "Target (model)", "In the account", "Shares held"], rows: hold.map((h) => ({ cells: [namedHtml(h.symbol), fPct(h.model, 1), fold(b.alpaca && h.qty == null ? "not held" : fPct(h.alpaca, 1), b.alpaca && h.qty ? `${thousands(h.qty)} sh` : ""), thousands(b.alpaca ? h.qty ?? 0 : null)] })) })
    : none("No positions: the book is in cash.");
}

function fillTable(fills) {
  if (!fills.length) return none("No fills yet.");
  const btn = more("pv-bf", fills.length, FILL_ROWS);
  return table({
    cls: "pv-bfills", head: ["Date", "Symbol", "Side", "Qty", "How", "Slippage"], align: ["l", "l", "l", "r", "l", "r"],
    rows: fills.map((f, i) => ({ cls: capCls(i, FILL_ROWS), grp: "pv-bf", cells: [fold(dShort(f.date), esc(f.side)), namedHtml(f.symbol), esc(f.side), thousands(f.qty), f.kind === "cross" ? "crossed at the close" : "market order", fold(isNum(f.slippage_bp) ? `${fNum(f.slippage_bp, 1)} bp` : "–", f.kind === "cross" ? "crossed" : "market")] })),
  }) + (btn ? `<div class="more-wrap">${btn}</div>` : "");
}

function leaders(list) {
  return table({
    cls: "lead pv-leaders", head: ["#", "Symbol", "Momentum score", "Near 52-week high", "In the book"], align: ["l", "l", "r", "r", "r"],
    rows: list.map((l) => {
      const score = l.score ?? l.score_6_1;
      return {
        cls: l.in_book ? "pv-held" : "",
        cells: [esc(l.rank), namedHtml(l.symbol), fold(`<span class="${dir(score)}">${fSgnPct(score, 0)}</span>`, [l.in_book ? "held" : "", isNum(l.high_52w) ? `${fPct(l.high_52w, 0)} of high` : ""].filter(Boolean).join(", ")),
          `<span class="pv-hibar" aria-hidden="true"><i style="width:${Math.max(2, Math.min(100, (l.high_52w ?? 0) * 100))}%"></i></span> ${isNum(l.high_52w) ? fPct(l.high_52w, 0) : "–"}`,
          l.in_book ? '<span class="tagb">held</span>' : ""],
      };
    }),
  });
}

/** The NAV chart since the start: model, account, benchmark on the union of their days. */
function navChart(host, b, signal) {
  const s = bookSeries(b), x = s.dates;
  if (x.length < 2) { host.innerHTML = none("The chart appears after the second close."); return; }
  const series = [
    { name: "Model", values: s.model, color: "var(--s1)", width: 2 },
    ...(b.alpaca && s.alpaca ? [{ name: "Alpaca paper", values: s.alpaca, color: "var(--s2)", width: 1.75 }] : []),
    ...(s.benchmark ? [{ name: b.benchmark, values: s.benchmark, color: "var(--s8)", width: 1.5 }] : []),
  ];
  host.innerHTML = `<div class="readout pv-read" aria-live="off"></div><div class="plot pv-plot"></div>
    <div class="lg">${series.map((l) => `<span><i style="background:${l.color}" aria-hidden="true"></i>${esc(l.name)}</span>`).join("")}</div>`;
  const read = $(".pv-read", host);
  const show = (i) => {
    const at = i ?? x.length - 1;
    read.innerHTML = readoutHtml([["Date", dLong(x[at])], ...series.map((l) => [l.name, fSgnPct(l.values[at], 2), tone(l.values[at])])]);
  };
  show(null);
  linesChart($(".pv-plot", host), { x, series, xKind: "date", zero: true, fmt: (v) => fSgnPct(v, 1), label: "Return since start", signal, onRead: show });
}

/** The page of one book. */
function page(b, d, title) {
  const started = hasRows(b), al = b.alpaca, fills = fillsOf(b), n = b.model?.nav?.length || 0;
  const hold = holdingsOf(b);
  // as today: before the first close a card with nothing in it is not shown
  const show = { nav: started, hold: started || hold.length > 0, sig: started || !!b.signals || !!b.signal_source || !!b.sub_sleeves?.length, fills: started || fills.length > 0 };
  const sigInfo = [
    b.signals?.signals ? EXPLAIN.ibs : "",
    b.sub_sleeves?.length ? EXPLAIN.subSleeves : "",
    b.signal_source ? sourceLine(b.signal_source) : "",
    isPending(b) ? APPROVAL : "",
  ].filter(Boolean).map((x) => `<p>${x}</p>`).join("");
  return `<div class="pv-intro">
      ${title !== b.name ? `<p class="pv-full">${esc(b.name)}</p>` : ""}
      <div class="pv-tags">${tip(NOTE, "Paper · no real money", { title: "Paper trading", cls: "plain pv-tag" })}<span class="tag">vs ${esc(b.benchmark)}</span>${statusTip(b)}<span class="tag">${b.status === "running" ? "running" : "first close pending"}</span></div>
      <p class="pv-meta"><span>${startWord(b.start || d.start)}${started ? ` · ${n} ${n === 1 ? "close" : "closes"} · as of ${dLong(d.asof)}` : ""}</span><a class="pv-link" href="#/research/s/${encodeURIComponent(b.record)}">Research record</a></p>
    </div>
    ${started ? `<section class="pv-figs" aria-label="Return since start"><div class="rs-h"><h3>Return since start</h3></div>${figures(b)}</section>` : facts(b)}
    ${show.nav ? card("NAV since start", '<div class="pv-nav"></div>', { meta: `model, Alpaca paper, ${esc(b.benchmark)}`, info: al ? "" : `<p>${EXPLAIN.navNoAccount}</p>` }) : ""}
    ${show.hold || show.sig ? `<div class="${show.hold && show.sig ? "pv-two" : ""}">
      ${show.hold ? card("Holdings", holdings(b), { meta: "share of this book" }) : ""}
      ${show.sig ? card("Today's signals", signals(b), { meta: "after the last close", info: sigInfo }) : ""}
    </div>` : ""}
    ${show.fills ? card("Fills", fillTable(fills), { meta: "booked to this book", info: fills.length ? `<p>${EXPLAIN.fills}</p>` : "" }) : ""}
    ${b.leaders?.length ? card("Momentum leaders", leaders(b.leaders), { meta: `top ${b.leaders.length} by the book's momentum score`, info: `<p>${EXPLAIN.leaders}</p>` }) : ""}
    ${d.notes?.length ? card("Notes", d.notes.map((x, i) => disclose(esc(noteLabel(x, i)), `<p>${esc(x)}</p>`)).join("")) : ""}`;
}

async function open(el, { id }, ctx) {
  ctx.setHead({ title: "Paper book", tags: [PAPER_TAG] });
  const d = await loadPaper().catch(() => null);
  if (ctx.signal.aborted) return;
  if (!d?.books?.length) {
    el.innerHTML = `<p class="rs-none">The paper book is not in this build. ${BUILD}</p>`;
    return;
  }
  const b = d.books.find((x) => x.id === id);
  if (!b) { ctx.missing("No book called this in the paper book. It is written by python -m quantdesk.paper build."); return; }
  // a phone's head has no room for the long name beside the tag, which must stay readable
  const title = matchMedia("(max-width: 759px)").matches ? bookLabel(b) : shortBook(b.name);
  ctx.setHead({ title, tags: [PAPER_TAG] });
  el.innerHTML = `<div class="pv-book">${page(b, d, title)}</div>`;
  const nav = $(".pv-nav", el);
  if (nav) navChart(nav, b, ctx.signal);
}

export function initBook() {
  registerView({
    match: (parts) => (parts.length === 2 && parts[0] === "paper" ? { id: parts[1] } : null),
    open,
  });
}
