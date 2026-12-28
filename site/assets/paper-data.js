// The paper book as figures and words, without DOM: every reading of data/paper.json (schema in docs/DASHBOARD.md,
// "Paper book") that the Paper board, its views and the Desk share. Paper trading only: no real money.
import { esc, isNum, fPct, fSgnPct, dLong } from "./lab-kit.js";
import { loadPaper as loadBook, loadPaperLive } from "./market-data.js";
import { loadNames, tickerHtml } from "./tickers.js";

/** paper.json with the ticker names ready, so that no row moves when they arrive; the account during the day is `live`. */
export const loadPaper = () => Promise.all([loadBook(), loadPaperLive(), loadNames()]).then(([d, live]) => (d ? { ...d, live } : d));

export const NOTE = "Paper trading: simulated and paper-account results only, no real money.";
export const APPROVAL = "Awaiting approval: this version is recorded as a model shadow; no orders go to Alpaca until the owner approves it (docs/PAPER_WORKFLOW.md).";
/** The tag that stays visible on the board and in every paper view. */
export const PAPER_TAG = '<span class="tag">Paper money</span>';

// ------------------------------------------------------------------ names and status
const LABEL = { portfolio_core: "Core", meanrev_etf_opt: "Reversal", meanrev_etf_opt_1540: "Reversal", mom_rot_ndx100: "NDX mom.", mom_rot_sp500: "S&P mom.", mom_rot_sectors: "Sectors", dual_momentum_etf: "Dual mom." };
/** One or two words for charts and small tiles (plain text). */
export const bookLabel = (b) => LABEL[b.id] || String(b.name || b.id).split(/[:,]/)[0];
/** The name as html: the short label on a phone, the full one from 760 px (w-long, w-short in style.css). */
export const nameHtml = (b, full = shortBook(b.name)) => (full === bookLabel(b) ? esc(full) : `<span class="w-long" aria-hidden="true">${esc(full)}</span><span class="w-short">${esc(bookLabel(b))}</span>`);
/** The name as in the list (plain text). */
export const shortBook = (n) => String(n || "").replace(/^Index-ETF reversal.*/, "Index-ETF reversal").replace(/^Core book:.*/, "Core book").replace(/ members as of each date$/, "").replace(/^Dual momentum, .*/, "Dual momentum");
export const bookHref = (b) => `#/paper/${encodeURIComponent(b.id)}`;
export const isPending = (b) => !!b.approval && b.approval !== "active";
export const hasRows = (b) => (b.model?.nav?.length || 0) > 0;
export const startWord = (day) => `${String(day) > new Date().toISOString().slice(0, 10) ? "Starts" : "Started"} ${dLong(day)}`;
/** "v1 · active" or "v1 · awaiting approval" (html). */
export const statusPill = (b) => `<span class="vt pb-st${isPending(b) ? " wait" : ""}"><i></i>v${esc(b.version ?? 1)} · ${isPending(b) ? "awaiting approval" : "active"}</span>`;

/** "missing" (no file or no books), "waiting" (no book has a close), "running". */
export const stateOf = (d) => (!d?.books?.length ? "missing" : d.books.every((b) => !hasRows(b)) ? "waiting" : "running");
/** The number of closes recorded: the longest model series. */
export const closesOf = (d) => Math.max(0, ...(d?.books || []).map((b) => b.model?.nav?.length || 0));

const COUNT = ["none", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"];
const word = (n) => COUNT[n] || String(n);
/** The sentence above the board (plain text). */
export function headline(d) {
  const state = stateOf(d), n = d?.books?.length || 0, sets = `${word(n)} rule ${n === 1 ? "set" : "sets"}`;
  if (state === "missing") return "The paper book is not in this build.";
  if (state === "waiting") return `First close pending for ${sets}.`;
  // unfilled orders come first: a return of the model says nothing about an account that holds little
  const held = heldOf(d), waiting = d.account?.open?.shares;
  if (held && isNum(waiting) && waiting > 0) {
    const have = held.rows.length;
    return `The account holds ${have ? `${word(have)} ${have === 1 ? "stock" : "stocks"}` : "no stock"}; ${waiting.toLocaleString("en-US")} ordered shares are not filled.`;
  }
  const closes = closesOf(d), rows = d.books.map(returnsOf).filter((r) => r.ahead != null);
  if (closes < 2) return `First close recorded${d.asof ? ` on ${dLong(d.asof)}` : ""}. Returns count from here.`;
  if (!rows.length) return `${closes} closes recorded, no benchmark prices to compare with yet.`;
  const ahead = rows.filter((r) => r.ahead).length;
  return `After ${closes} closes, ${word(ahead)} of ${word(rows.length)} rule sets ${ahead === 1 ? "is" : "are"} ahead of ${ahead === 1 ? "its" : "their"} benchmark.`;
}

// ------------------------------------------------------------------ returns, series, shortfall (decimals: 0.012 is 1.2%)
/** Colour class of a figure shown with two decimals: none when it reads 0.00% (dir() would also grey −0.05%). */
export const tone = (v) => (!isNum(v) || fSgnPct(v, 2) === "0.00%" ? "" : v > 0 ? "up" : "down");
/** Returns since start; `ahead`: model above benchmark, null when one of the two is missing. */
export function returnsOf(b) {
  const r = b.return_since_start || {}, sf = b.implementation_shortfall;
  const v = (x) => (isNum(x) ? x : null);
  return {
    model: v(r.model), alpaca: v(r.alpaca), benchmark: v(r.benchmark),
    shortfall: v(sf?.cumulative), slippage: v(sf?.avg_slippage_bp), since: sf?.since || null,
    ahead: isNum(r.model) && isNum(r.benchmark) ? r.model > r.benchmark : null,
  };
}
/** The three lines of a book since start on the union of their days; a missing day is null. */
export function bookSeries(b) {
  const nav = (a) => new Map((a || []).map((x) => [x.date, x.nav / 100 - 1]));
  const m = nav(b.model?.nav), a = nav(b.alpaca?.nav), k = nav(b.benchmark_nav);
  const dates = [...new Set([...m.keys(), ...a.keys(), ...k.keys()])].sort();
  const on = (x) => dates.map((d) => x.get(d) ?? null);
  return { dates, model: on(m), alpaca: a.size ? on(a) : null, benchmark: k.size ? on(k) : null };
}
/** The model lines of all books with closes on common days: { dates, books: [{ b, values }] }. */
export function allSeries(d) {
  const list = d.books.filter(hasRows), maps = list.map((b) => new Map(b.model.nav.map((x) => [x.date, x.nav / 100 - 1])));
  const dates = [...new Set(maps.flatMap((m) => [...m.keys()]))].sort();
  return { dates, books: list.map((b, i) => ({ b, values: dates.map((x) => maps[i].get(x) ?? null) })) };
}
/** Model and account over the days both have (so their distance is exactly the shortfall), or null without fills. */
export function gapOf(b) {
  const sf = b.implementation_shortfall, end = sf?.series?.at(-1);
  if (!isNum(sf?.cumulative)) return null;
  const r = returnsOf(b);
  return {
    model: end && isNum(end.model_nav) ? end.model_nav / 100 - 1 : r.model, alpaca: end && isNum(end.alpaca_nav) ? end.alpaca_nav / 100 - 1 : r.alpaca,
    shortfall: sf.cumulative, slippage: r.slippage, since: sf.since || null, fills: sf.n_fills_with_reference ?? null,
  };
}
/** Share of the book that is invested, in the model and in the account (null: no closes, no account). */
export function investedOf(b) {
  const total = (a) => (a || []).reduce((s, h) => s + (isNum(h.weight) ? h.weight : 0), 0);
  // a holding without a recorded share makes the account figure unknown, never zero
  const known = (b.alpaca?.holdings || []).every((h) => isNum(h.weight));
  return { model: hasRows(b) ? total(b.model?.holdings) : null, alpaca: b.alpaca && known ? total(b.alpaca.holdings) : null };
}

// ------------------------------------------------------------------ holdings, fills, account
/** [{ symbol, model, alpaca, qty }] by model weight, the union of both layers. */
export function holdingsOf(b) {
  const hold = new Map();
  (b.model?.holdings || []).forEach((h) => hold.set(h.symbol, { symbol: h.symbol, model: h.weight }));
  (b.alpaca?.holdings || []).forEach((h) => hold.set(h.symbol, { ...(hold.get(h.symbol) || { symbol: h.symbol }), alpaca: h.weight, qty: h.qty }));
  return [...hold.values()].sort((x, y) => (y.model ?? 0) - (x.model ?? 0));
}
/** Newest first. */
export const fillsOf = (b) => (b.alpaca?.fills || []).slice().reverse();
/** The bookings of all books, newest day first, each with its book. */
export const allFills = (d) => (d?.books || []).flatMap((b) => fillsOf(b).map((f) => ({ ...f, book: b }))).sort((x, y) => String(y.date).localeCompare(String(x.date)));
/** Shares the books ordered and did not get yet, in words ("" when every book is complete). */
export function missingText(d) {
  const n = d?.account?.open?.shares;
  return isNum(n) && n > 0 ? `${n.toLocaleString("en-US")} ordered ${n === 1 ? "share" : "shares"} not filled yet` : "";
}
/** "$1,247". */
export const usd = (v) => (isNum(v) ? `$${Math.round(v).toLocaleString("en-US")}` : "–");
export const shares = (n) => `${n.toLocaleString("en-US")} ${Math.abs(n) === 1 ? "share" : "shares"}`;
/** What the account really holds (broker record at the close of `asof`), or null in a build without it. */
export const heldOf = (d) => d?.account?.held || null;
/** Ordered and not filled, per symbol: [{ symbol, qty, books: {id: qty} }], most shares first. */
export function openOf(d) {
  const by = new Map();
  for (const [book, list] of Object.entries(d?.account?.open?.books || {})) {
    for (const [symbol, qty] of Object.entries(list)) {
      const row = by.get(symbol) || { symbol, qty: 0, books: {} };
      row.qty += qty;
      row.books[book] = qty;
      by.set(symbol, row);
    }
  }
  return [...by.values()].sort((x, y) => Math.abs(y.qty) - Math.abs(x.qty) || x.symbol.localeCompare(y.symbol));
}
/** Shares one book still waits for. */
export const openShares = (d, id) => Object.values(d?.account?.open?.books?.[id] || {}).reduce((s, q) => s + Math.abs(q), 0);

/** Calls `run` once, when `el` comes into view again after having been out of it (a board left and reopened). */
export function whenShownAgain(el, run) {
  if (typeof IntersectionObserver === "undefined") return;
  let gone = false;
  const seen = new IntersectionObserver((entries) => {
    if (!entries.at(-1).isIntersecting) gone = true;
    else if (gone) { seen.disconnect(); run(); }
  });
  seen.observe(el);
}

/** The shared account: what the books target together (`net`, model), names of several books, crossed shares, unallocated shares, equity. */
export function accountOf(d) {
  const a = d?.account || {};
  return {
    net: a.net || [], overlap: a.overlap || [], crossed: (a.crossing_last_run || []).filter((c) => c.crossed > 0),
    unallocated: a.unallocated || [], unallocatedValue: isNum(a.unallocated_value) ? a.unallocated_value : null,
    positions: new Map((a.positions || []).map((p) => [p.symbol, p])), asof: a.ledger_asof || null,
    equity: isNum(a.equity) ? a.equity : null, initial: isNum(a.initial_equity) ? a.initial_equity : null,
    ret: isNum(a.equity) && isNum(a.initial_equity) && a.initial_equity ? a.equity / a.initial_equity - 1 : null,
  };
}

// ------------------------------------------------------------------ words (html)
export const componentName = (c) => String(c).replace(/^mom_rot_/, "").replace(/^meanrev_etf_opt$/, "ETF reversal");
export const sourceLine = (src) => src ? `Reversal signals come from the ${esc(src.time)} snapshot (${esc(String(src.feed).toUpperCase())}), not the official close.${src.days_without ? ` ${src.days_without} ${src.days_without === 1 ? "day" : "days"} had no snapshot; the reversal holding was left unchanged.` : ""}` : "";
export function signalLine(b) {
  const s = b.signals || {};
  if (s.weights) {
    const w = s.weights.map((x) => `${esc(componentName(x.component))} ${fPct(x.weight, 0)}`).join(", ");
    return `${s.rebalance_today ? "Month end: weights reset." : "Weights drift."} Inverse-volatility mix: ${w || "building history"}.`;
  }
  if (s.target) {
    const t = s.target.map((x) => tickerHtml(x.symbol)).join(", ") || "cash";
    return s.rebalance_today ? `Rebalance today. Target: ${t}.` : `No trade today. Next rebalance about ${s.next_rebalance ? dLong(s.next_rebalance) : "at month end"}.`;
  }
  if (s.signals) {
    if (s.source === "none") return "No 15:38 ET snapshot for the last close: no decision, holdings unchanged.";
    const ent = s.signals.filter((x) => x.entry).map((x) => x.symbol), held = s.signals.filter((x) => x.weight > 0).map((x) => x.symbol);
    const list = (l) => l.map((t) => tickerHtml(t)).join(", ");
    return `${held.length ? `Long ${list(held)}.` : "Flat."}${ent.length ? ` New entry signal: ${list(ent)}.` : " No new entry signal."}`;
  }
  return "No signal information yet.";
}
/** Before the second close there is no line to draw: the books ranked by return, each with a bar around zero. */
export function rankList(books) {
  const rows = books.map((b) => ({ b, r: returnsOf(b) }))
    .sort((x, y) => (y.r.model ?? -Infinity) - (x.r.model ?? -Infinity)); // books without a close come last
  const max = Math.max(0, ...rows.map(({ r }) => Math.abs(r.model ?? 0)));
  const item = ({ b, r }) => {
    const name = `<span class="pb-rn">${esc(bookLabel(b))}</span>`;
    if (r.model == null) return `<li>${name}<span class="pb-rnone">no close yet</span></li>`;
    const way = tone(r.model), width = way && max ? ((Math.abs(r.model) / max) * 50).toFixed(1) : null;
    return `<li>${name}<span class="pb-zero" aria-hidden="true">${width ? `<i class="${way}" style="width:${width}%"></i>` : ""}</span>` +
      `<span class="pb-rv mono ${way}">${fSgnPct(r.model, 2)}</span>` +
      `<span class="pb-rb mono">${b.benchmark ? `${esc(b.benchmark)} ${fSgnPct(r.benchmark, 2)}` : ""}</span></li>`;
  };
  return `<ol class="pb-rank">${rows.map(item).join("")}</ol>`;
}
/** The label of a note's closed section (plain text). */
export const noteLabel = (x, i) => /^([^:=.]{3,28}?)\s*[:=]/.exec(x)?.[1] || (/account/i.test(x) ? "One shared account" : `Note ${i + 1}`);
/** What the paper book is: the text of the (i) beside "Paper book". */
export const aboutHtml = (d) => `<p>${NOTE}</p><p>${startWord(d.start)}${stateOf(d) === "waiting" ? ", first close pending" : ""}.</p><p>Six frozen research results are run forward from ${dLong(d.start)} (generation ${esc(d.generation ?? 2)}), with nothing tuned afterwards; a change needs a new research record, a pull request and the owner's approval before it reaches Alpaca, and a book awaiting approval is only modelled. The six share <b>one account</b>, with equal sleeves at the start; their orders are netted per symbol, and a virtual ledger gives each book its own shares. The <b>model</b> applies the rules exactly at each close from free data. The <b>Alpaca paper</b> account sends the same signals as real market orders, about 20 minutes before the close, to a paper account. Their gap is the <b>implementation shortfall</b>: what fills, slippage and timing cost compared with the rules on paper.</p>`;

export const EXPLAIN = {
  model: "The strategy's rules applied exactly at each daily close from free data, with research-assumed costs and no execution risk.",
  alpaca: "The same signals sent as market orders to an Alpaca paper account, valued from the actual fills. Paper money only. Orders go in about 20 minutes before the close; shares that are not filled are ordered again in the next session.",
  benchmark: (b) => `Simply holding ${esc(b.benchmark)} over the same days.`,
  shortfall: (sf) => `Implementation shortfall: the Alpaca book minus the model book over the same days. Negative means the paper account trailed the rules on paper, because of fills, slippage and timing.${sf && isNum(sf.cumulative) && sf.since ? ` Measured since ${dLong(sf.since)}.` : ""}`,
  navNoAccount: "The Alpaca line starts with its first fill.",
  ibs: "IBS = where the 15:38 ET price sits in the day's range so far (0 = at the low). The rule buys when it is below 0.15 and sells above 0.5.",
  subSleeves: "The core book holds each component as its own sub-sleeve: the shares drift with the components' returns and are reset to inverse-volatility weights at each month end.",
  fills: "Slippage is positive when the fill was worse than the official close (a buy above it, a sell below). Shares that this book swapped with another book on the same day cross inside the ledger at the official close, with no market order and 0 bp.",
  leaders: "At each month-end rebalance the strategy buys the best-ranked names by its score (the 6-1 month return: the past six months, skipping the latest one; the sector book uses the plain six-month return). 52-week-high proximity (100% = at the high) is shown for context and is not part of the score.",
};
