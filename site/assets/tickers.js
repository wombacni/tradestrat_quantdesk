// What a ticker stands for: data/names.json (quantdesk/names.py), one tappable way to print a ticker, and the
// small popover that opens on it. The listener is delegated, so anything rendered later works too.
import { esc, getJSON, openInfo, closeInfo } from "./util.js";

const KIND = { stock: "Stock", etf: "ETF", index: "Index", fx: "Currency pair", crypto: "Crypto", future: "Future", other: "Other" };
let book = {};

/** The lookup, loaded once. Never rejects: without it tickers stay readable and clickable. */
export const loadNames = () => getJSON("data/names.json").then((d) => (book = d?.names || {})).catch(() => book);
export const nameOf = (symbol) => book[symbol]?.name || "";

/** A ticker as a small button. `label` (plain text) replaces the shown ticker; `tab` false keeps it out of the tab order. */
export function tickerHtml(symbol, { label = symbol, cls = "", tab = true } = {}) {
  const s = String(symbol ?? "");
  if (!s) return "";
  return `<span role="button" tabindex="${tab ? 0 : -1}" class="tk${cls ? ` ${cls}` : ""}" data-symbol="${esc(s)}" aria-haspopup="dialog" aria-expanded="false" aria-label="${esc(label === s ? s : `${label} (${s})`)}, what it is">${esc(label)}</span>`;
}
/** Ticker with its name in the secondary colour, cut with an ellipsis where the row is narrow. */
export function namedHtml(symbol, opts = {}) {
  const name = nameOf(symbol);
  return `<span class="tkn">${tickerHtml(symbol, opts)}${name ? `<span class="tk-nm">${esc(name)}</span>` : ""}</span>`;
}
/** "KO/PEP": both legs tappable. */
export const pairHtml = (pair) => String(pair).split("/").map((s) => tickerHtml(s.trim())).join(" / ");

/** Title and body of the popover (our own html). */
export function popoverOf(symbol, e = book[symbol]) {
  const rows = [
    `<p class="tk-full">${e?.name ? esc(e.name) : "No name on file"}</p>`,
    e?.kind ? `<p class="tk-kind">${esc(KIND[e.kind] || e.kind)}</p>` : "",
    e?.about ? `<p>${esc(e.about)}</p>` : "",
    e?.listed ? '<p class="tk-kind">Who trades under this ticker today.</p>' : "",
    e?.page ? `<p><a href="${esc(e.page.replace(/[^#/]+$/, encodeURIComponent))}">Open its page</a></p>` : "",
  ];
  return { title: symbol, html: rows.join("") };
}

async function show(el) {
  if (el.getAttribute("aria-expanded") === "true") { closeInfo(); return; }
  await loadNames();
  if (el.isConnected) openInfo({ ...popoverOf(el.dataset.symbol), anchor: el, anchored: true });
}

const hit = (e) => e.target.closest?.(".tk[data-symbol]");

/** Bind once (app.js), after initSwipe: the swipe cancels the click it leaves behind, and that one is not ours. */
export function initTickers() {
  loadNames();
  document.addEventListener("click", (e) => {
    const el = hit(e);
    if (!el || e.defaultPrevented) return;
    e.preventDefault(); // inside a link or a row: the first tap explains, the popover has the link
    e.stopPropagation();
    show(el);
  }, true);
  document.addEventListener("keydown", (e) => {
    const el = hit(e);
    if (!el || (e.key !== "Enter" && e.key !== " ")) return;
    e.preventDefault();
    e.stopPropagation();
    show(el);
  }, true);
}
