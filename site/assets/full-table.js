// Long tables of a private build: every row, one screen at a time. The rows are either given or come from the
// pages named in an index {columns, rows, page_rows, pages} (quantdesk/full_data.py); a page is loaded when it is
// first looked at.
import { esc, getJSON } from "./util.js";
import { loadNames, namedHtml, pairHtml } from "./tickers.js";
import { isNum, fNum, fPct, fSgnPct, dLong, dir, thousands, table, none } from "./lab-kit.js";

const SHOW = 50;
const text = (v) => (v == null || v === "" ? "–" : esc(String(v).replace(/_/g, " ")));
export const fPrice = (v) => (isNum(v) ? fNum(v, Math.abs(v) < 10 ? 4 : 2) : "–");
const signed = (v, f) => `<span class="${dir(v)}">${f(v)}</span>`;
const R = (v) => (isNum(v) ? `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v).toFixed(2)}R` : "–");

/** column: [heading, html of a value, left aligned] */
const COLS = {
  id: ["No.", text, 1], date: ["Date", dLong, 1], symbol: ["Symbol", (v) => (v == null ? '<span class="sec">nothing held</span>' : String(v).includes("/") ? pairHtml(v) : namedHtml(String(v))), 1],
  side: ["Side", (v) => (v === "short" || v === "sell" ? `<span class="down">${esc(v)}</span>` : text(v)), 1],
  entry_date: ["Entry", dLong, 1], exit_date: ["Exit", (v) => (v ? dLong(v) : "open"), 1], days: ["Days", (v) => (isNum(v) ? thousands(v) : "–")],
  entry_price: ["Entry price", fPrice], exit_price: ["Exit price", fPrice], stop: ["Stop", fPrice], price: ["Price", fPrice],
  a_entry_price: ["First leg, entry", fPrice], a_exit_price: ["First leg, exit", fPrice], b_entry_price: ["Second leg, entry", fPrice], b_exit_price: ["Second leg, exit", fPrice],
  weight: ["Weight", (v) => fPct(v, 1)], change: ["Change", (v) => signed(v, (x) => fSgnPct(x, 1))],
  cost: ["Cost", (v) => fPct(v, 3)], ret: ["Result", (v) => signed(v, (x) => fSgnPct(x, 2))], book_ret: ["Result for the book", (v) => signed(v, (x) => fSgnPct(x, 2))],
  r_multiple: ["In R", (v) => signed(v, R)], exit_reason: ["Exit reason", text, 1], setup: ["Setup", text, 1],
  open: ["Open", fPrice], high: ["High", fPrice], low: ["Low", fPrice], close: ["Close", fPrice], adjusted: ["Close, dividends included", fPrice],
  volume: ["Volume", (v) => thousands(v)],
};

/** On a phone: the column a figure stands under (small, with its word), or null for one that has no room there. */
const UNDER = {
  id: null, side: "symbol", days: "symbol", setup: "symbol", entry_price: "symbol", exit_price: "symbol", stop: "symbol",
  a_entry_price: "symbol", a_exit_price: "symbol", b_entry_price: "symbol", b_exit_price: "symbol", entry_date: "exit_date",
  weight: "ret", cost: "ret", book_ret: "ret", r_multiple: "ret", exit_reason: "ret",
  open: "date", volume: "date", low: "high", adjusted: "close",
};
const PLAIN = new Set(["side", "setup", "exit_reason", "r_multiple"]); // these say themselves what they are
/** The fold of lab-kit's table() for these columns; one whose place is missing stays a column. */
export function foldOf(cols) {
  const fold = {};
  cols.forEach((c, i) => {
    if (!(c in UNDER)) return;
    const to = UNDER[c] == null ? null : cols.indexOf(UNDER[c]);
    if (to === null) fold[i] = null;
    else if (to >= 0) fold[i] = [to, (v) => (PLAIN.has(c) ? v : `${COLS[c][0].toLowerCase()} ${v}`)];
  });
  return fold;
}

/** Draw the table into `host`. src: an index, or {columns, data: rows}. */
export function fullTable(host, src, { signal, label = "rows" } = {}) {
  const n = src.data ? src.data.length : src.rows, cols = src.columns;
  if (!n) { host.innerHTML = none("No rows."); return; }
  const last = Math.ceil(n / SHOW) - 1;
  host.innerHTML = `<div class="ft-body"></div><div class="ft-nav" role="group" aria-label="Pages">
    <button type="button" class="pill" data-go="first">Newest</button><button type="button" class="pill" data-go="prev">Back</button>
    <span class="ft-at mono" role="status"></span>
    <button type="button" class="pill" data-go="next">Next</button><button type="button" class="pill" data-go="last">Oldest</button></div>`;
  const body = host.querySelector(".ft-body"), nav = host.querySelector(".ft-nav"), at = host.querySelector(".ft-at");
  nav.hidden = last === 0;
  let page = 0, run = 0;
  const rowsOf = async (from, to) => {
    if (src.data) return src.data.slice(from, to);
    const first = Math.floor(from / src.page_rows), end = Math.floor((to - 1) / src.page_rows);
    const parts = await Promise.all(src.pages.slice(first, end + 1).map((p) => getJSON(`data/${p}`)));
    return parts.flat().slice(from - first * src.page_rows, to - first * src.page_rows);
  };
  const draw = async () => {
    const mine = ++run, from = page * SHOW, to = Math.min(n, from + SHOW);
    at.textContent = `${thousands(from + 1)} to ${thousands(to)} of ${thousands(n)}`;
    nav.querySelectorAll("button").forEach((b) => { b.disabled = /first|prev/.test(b.dataset.go) ? page === 0 : page === last; });
    let rows;
    try { rows = await rowsOf(from, to); } catch { rows = null; }
    if (mine !== run || signal?.aborted) return;
    const known = cols.map((c) => COLS[c] || [c.replace(/_/g, " "), text]);
    body.innerHTML = rows ? table({ fold: foldOf(cols), head: known.map((c) => c[0]), align: known.map((c) => (c[2] ? "l" : "r")), rows: rows.map((r) => ({ cells: r.map((v, i) => known[i][1](v)) })) })
      : none(`These ${label} could not be loaded.`);
  };
  nav.addEventListener("click", (e) => {
    const go = e.target.closest("button[data-go]")?.dataset.go;
    if (!go) return;
    page = { first: 0, prev: Math.max(0, page - 1), next: Math.min(last, page + 1), last }[go];
    draw();
  }, { signal });
  loadNames().then(draw); // names first, so that no row moves when they arrive
}
