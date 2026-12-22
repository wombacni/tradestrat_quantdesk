// The two readings of market.json the Markets board brings back: the signals (notes) and the backdrop.
// Labels, sub lines and texts are those of the overview before 22 Dec 2026.
import { registerView } from "./router.js";
import { esc, num, pct, level } from "./util.js";
import { loadMarket, findMarket, pm } from "./market-data.js";
import { gauge } from "./charts-markets.js";
import { failed } from "./tiles.js";

const SIGNALS_INFO = "Only shown when a statistic crosses a threshold: sector flows, unusual spread moves (beyond 1.5σ), VIX curve inversion, extreme correlation, heavy volume for the time of day.";
const BACKDROP_INFO = "Each line shows today's reading as a dot on the range of the past year: far left is the lowest day, far right the highest, and the grey band is the middle half of days. A blue dot means it sits in the top or bottom 5%. Readings without a range are shown as a number only.";
export const QUIET = "Quiet tape. Nothing unusual.";

/** Where a note of each kind can be seen. */
const SEEN = {
  rotation: ["#/markets/rotation", "Rotation"], spread: ["#/markets/rotation", "Rotation"],
  vol: ["#/markets/%5EVIX", "VIX"], corr: ["#/markets/backdrop", "Backdrop"], volume: ["#/markets/sectors", "Sectors"],
};

const KIND = { vol: "volatility", corr: "correlation" };
/** A note's kind written out. Plain text. */
export const kindWord = (k) => KIND[k] || String(k || "");

const lvlWord = (p) => level(p)[1].toLowerCase();

/** The backdrop readings the data has. `p` is the place in the past year, null when there is no range. */
export function readings(m) {
  const r = m.regime || {}, spx = (findMarket(m, "^GSPC") || findMarket(m, m.benchmark))?.a || {};
  const rows = [];
  if (spx.sigma_day != null) {
    rows.push({ label: "Typical S&P 500 day", short: "Typical S&P day", value: pm(spx.sigma_day, 2), p: r.bench_rv_pct_1y, href: "#/markets/%5EGSPC", sub: `${lvlWord(r.bench_rv_pct_1y)} · a normal month is ${pm(spx.sigma_month, 1)}` });
  }
  if (r.vix != null) {
    rows.push({ label: "Expected volatility (VIX)", short: "VIX", value: num(r.vix, 1), p: r.vix_pct_1y, href: "#/markets/%5EVIX", sub: `implies ${pm(r.vix / 100 / Math.sqrt(252), 1)} a day${r.vix_term > 1 ? " · curve inverted" : ""}` });
  }
  const c = r.avg_corr_pct_1y;
  if (c != null) rows.push({ label: "Sectors moving together", short: "Moving together", value: level(c)[1], p: c, sub: c >= 0.8 ? "macro drives prices" : c <= 0.2 ? "a stock picker's market" : "usual co-movement" });
  const b = r.breadth_50;
  if (b != null) rows.push({ label: "Above 50-day average", short: "Above 50-day", value: pct(b, 0), p: null, sub: b >= 0.7 ? "a broad rally" : b <= 0.3 ? "broad weakness" : "mixed participation" });
  return rows;
}

const infoBlock = (id, title, text) =>
  `<button type="button" class="info-btn" data-info="${id}" data-info-title="${title}" aria-label="Explain ${title}">i</button><div class="info" id="${id}">${text}</div>`;

/** A well that is a link where there is somewhere to go. */
const well = (cls, href, body) => (href ? `<a class="well ${cls}" href="${href}">${body}</a>` : `<div class="well ${cls}">${body}</div>`);

function noteHtml(n) {
  const to = SEEN[n.kind];
  return well("mk-note", to?.[0], `<b>${esc(n.title)}</b><span class="mk-note-d">${esc(n.detail)}</span>` +
    `<span class="mk-note-f"><span class="tag">${esc(kindWord(n.kind))}</span>${to ? `<span class="mk-note-to">${to[1]} →</span>` : ""}</span>`);
}

function signalsHtml(m) {
  const notes = m.notes || [];
  return `<div class="mk-h"><h3>What stands out</h3>${infoBlock("mk-i-sig", "What stands out", SIGNALS_INFO)}<span class="mk-r mono">${notes.length}</span></div>` +
    (notes.length ? `<div class="mk-notes">${notes.map(noteHtml).join("")}</div>` : `<p class="none">${QUIET}</p>`);
}

function factHtml(x) {
  return well("mk-fact", x.href, `<span class="mk-fact-k">${esc(x.label)}<small>${esc(x.sub)}</small></span><b class="mono">${esc(x.value)}</b>` +
    (x.p == null ? "" : `<span class="mk-fact-g">${gauge(x.p)}<span class="mk-ends" aria-hidden="true"><span>lowest in a year</span><span>highest</span></span></span>`));
}

function backdropHtml(m) {
  const rows = readings(m);
  return `<div class="mk-h"><h3>Against the past year</h3>${infoBlock("mk-i-back", "Backdrop", BACKDROP_INFO)}</div>` +
    (rows.length ? `<div class="mk-facts">${rows.map(factHtml).join("")}</div>` : '<p class="none">No readings in this build.</p>');
}

const PAGES = { signals: ["Signals", signalsHtml], backdrop: ["Backdrop", backdropHtml] };

export function initReadings() {
  registerView({
    match: (parts) => (parts.length === 2 && parts[0] === "markets" && Object.hasOwn(PAGES, parts[1]) ? { page: parts[1] } : null),
    async open(el, { page }, ctx) {
      const [title, html] = PAGES[page];
      ctx.setHead({ title });
      const m = await loadMarket().catch(() => null);
      if (ctx.signal.aborted) return;
      if (!m) { el.innerHTML = failed("No market data in this build yet."); return; }
      ctx.setHead({ title, tags: m.synthetic ? ['<span class="synth">Synthetic data</span>'] : [] });
      el.innerHTML = html(m);
    },
  });
}
