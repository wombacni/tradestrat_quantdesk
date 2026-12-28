// The sector radar: loading, formats, sentences and the choices shared by its three views.
// End-of-day data from data/radar/ (contract: docs/SECTOR_RADAR.md). Monitoring only, no advice.
import { getJSON, esc, longDate, HOME_TZ } from "./util.js";
import { loadRadar } from "./market-data.js";
import { tickerHtml } from "./tickers.js";

export const HZ = ["1d", "1w", "1m", "3m", "1y"];
export const HZL = ["1D", "1W", "1M", "3M", "1Y"];
export const SESSIONS = [1, 5, 21, 63, 252];
const OVER = ["in the last session", "over the past week", "over the past month", "over the past 3 months", "over the past year"];
const SPAN = ["1 day", "1 week", "month", "3 months", "year"];
export const LTABS = [["unusual", "Unusual"], ["leaders", "Leaders"], ["laggards", "Laggards"], ["largest", "Largest"]];
export const FAR = 2; // beyond 2x its usual size = unusual
export const CAP = 20, CAP_PHONE = 10; // rows of a stock list before "Show all N"

/** What the reader last chose; kept while moving between the views. */
export const state = { h: 2, abs: false, out: "unusual", vsSector: "sector", vsMarket: "market", scat: "sector", sort: null };

// ------------------------------------------------------------------ small formatting
export const signed = (v, d = 1) => {
  if (v == null) return "–";
  const r = v.toFixed(d), n = Number(r);
  return n > 0 ? `+${r}` : n < 0 ? `−${r.slice(1)}` : r.replace("-", "");
};
const places = (v) => (Math.abs(v) >= 1 ? 0 : 1); // from 100 up no decimal, so figures keep to their column
export const pts = (v) => (v == null ? "–" : signed(v * 100, places(v))); // a difference, in percentage points
export const chg = (v) => (v == null ? "–" : `${signed(v * 100, places(v))}%`);
export const whole = (v) => (v == null ? "–" : `${Math.round(v * 100)}%`);
export const fixed = (v, d = 2) => (v == null ? "–" : v.toFixed(d));
export const dir = (v) => (v == null || Math.abs(v) < 0.0005 ? "" : v > 0 ? "up" : "down");
export const far = (z) => z != null && Math.abs(z) >= FAR;
export const usual = (z) => `${Math.abs(z).toFixed(1)}× its usual size`;
export const signedTimes = (z) => (z == null ? "–" : `${signed(z)}×`);
export const less = (a, b) => (a == null || b == null ? null : a - b);
export const day = (iso) => longDate(iso).replace(/ \d{4}$/, "");

// how a typed or addressed name is compared: BRK.B = BRK B = brk-b, McDonald's = mcdonalds
const norm = (s) => String(s).toLowerCase().replace(/[\s.\-'’]/g, "");
/** Position of a ticker in the index; a merged share class (GOOG) leads to the one kept. */
export function byTicker(idx, q) {
  const s = norm(q);
  if (!s) return -1;
  const i = idx.stocks.t.findIndex((t) => norm(t) === s);
  if (i >= 0) return i;
  const kept = Object.entries(idx.alias || {}).find(([k]) => norm(k) === s)?.[1];
  return kept ? idx.stocks.t.indexOf(kept) : -1;
}

// ------------------------------------------------------------------ addresses
export const SECTORS_HREF = "#/markets/sectors";
export const stockHref = (t) => `#/markets/stock/${encodeURIComponent(t)}`;
export const sectorHref = (id, tab, h) => `#/markets/sector/${encodeURIComponent(id)}${tab ? `/${tab}/${HZ[h]}` : ""}`;

// ------------------------------------------------------------------ data
/** Positions by ticker and the stocks of each sector, added once. */
export function prepare(d) {
  if (d.at) return d;
  d.at = new Map(d.stocks.t.map((t, i) => [t, i]));
  d.members = d.sectors.map(() => []);
  d.stocks.s.forEach((s, i) => d.members[s]?.push(i));
  return d;
}
/** The index, or null when this build has no radar. */
export const loadIndex = () => loadRadar().then((d) => (d ? prepare(d) : null));
export const loadFile = (id) => getJSON(`data/radar/${id}.json`).catch(() => null);

/** Daily bars of a stock or fund; only a private build has them (idx.prices). */
export const loadBars = (t) => getJSON(`data/radar/prices/${encodeURIComponent(t)}.json`).catch(() => null);

/** The relative lines drawn from the daily prices, on every session of the past year; unchanged without them. */
export function withLines(file, row, bars, fund, bench) {
  if (!file || !row || !bars || !fund || !bench) return { file, row };
  const at = (b) => new Map(b.dates.map((d, i) => [d, b.a[i]]));
  const own = at(bars), sector = at(fund), market = at(bench);
  const all = bench.dates.filter((d) => d <= bars.dates.at(-1));
  const line = (a, b, dates) => rebase(dates.map((d) => (a.get(d) > 0 && b.get(d) > 0 ? a.get(d) / b.get(d) : null)));
  const both = (a, b) => ({ d: line(a, b, all.slice(-(SESSIONS[3] + 1))), w: line(a, b, all.slice(-(SESSIONS[4] + 1))) });
  return {
    file: { ...file, days: all.slice(-(SESSIONS[3] + 1)), weeks: all.slice(-(SESSIONS[4] + 1)), line: both(sector, market) },
    row: { ...row, line: both(own, sector) },
  };
}

/** "over the past month"; old data names its date instead of "the last session" and "the past". */
export const over = (idx, h) => (idx.stale ? `${["on", "in the week to", "in the month to", "in the 3 months to", "in the year to"][h]} ${day(idx.asof)}` : OVER[h]);
export const was = (idx) => (idx.stale ? "was" : "is");

// ------------------------------------------------------------------ shared pieces of html
export const synthTag = (idx) => (idx?.synthetic ? ['<span class="synth">Synthetic data</span>'] : []);
export const codeTag = (code) => `<span class="tag">${tickerHtml(code)}</span>`;

/** `info` is the id of a hidden .info block. */
export const infoButton = (info, label, title) =>
  `<button type="button" class="info-btn" data-info="${info}"${title ? ` data-info-title="${esc(title)}"` : ""} aria-label="${esc(label)}">i</button>`;

/** A switch of real buttons. items: [key, label]. `swipe`: its lists are tabs, which a finger changes too. */
export function seg(id, items, active, label, cls = "", swipe = false) {
  return `<div class="seg rd-seg${cls ? ` ${cls}` : ""}" id="${id}"${swipe ? " data-swipe-tabs" : ""} role="group" aria-label="${esc(label)}">${items.map(([k, l]) =>
    `<button type="button" data-k="${k}" aria-pressed="${String(k) === String(active)}"><span>${l}</span></button>`).join("")}</div>`;
}
/** Tell `onPick` the chosen key and mark it. */
export function bindSeg(root, id, onPick, signal) {
  const el = root.querySelector(`#${id}`);
  el?.addEventListener("click", (e) => {
    const b = e.target.closest("button[data-k]");
    if (!b) return;
    el.querySelectorAll("button[data-k]").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
    onPick(b.dataset.k);
  }, { signal });
}
export const hzItems = HZL.map((l, i) => [i, l]);

/** Where a percentile sits in its past year. */
export function gauge(p) {
  const out = p >= 0.95 || p <= 0.05;
  return `<span class="rd-gg" role="img" aria-label="${Math.round(p * 100)}th percentile of the past year"><u></u><i class="${out ? "far" : ""}" style="left:${(Math.max(0, Math.min(1, p)) * 100).toFixed(1)}%"></i></span>`;
}

/** A quiet text in place of a view that has nothing to show, with the way back. */
export const noneHtml = (text) =>
  `<div class="none rd-none"><p>${esc(text)}</p><a class="pill" href="${SECTORS_HREF}">Back to sectors and stocks</a></div>`;

/** Which close these figures come from, for a reader who has just seen live prices elsewhere. */
export function closeNote(idx, now = new Date()) {
  const age = Math.round((Date.parse(`${now.toLocaleDateString("en-CA", { timeZone: HOME_TZ })}T12:00:00Z`) - Date.parse(`${idx.asof}T12:00:00Z`)) / 864e5);
  const which = age <= 0 ? "Today’s" : age === 1 ? "Yesterday’s" : "Last";
  const rest = idx.stale ? "A newer close is missing: the last update failed." : "Not live. All moves are measured up to this close and update once a day, about 45 minutes after the US close.";
  const tail = idx.stale ? `<span>${rest}</span>`
    : `<button type="button" class="info-btn" data-tip="${esc(rest)}" data-tip-title="${which} closing prices" aria-label="About these closing prices">i</button>`;
  return `<p class="rd-close${idx.stale ? " old" : ""}"><b>${which} closing prices · ${day(idx.asof)}</b>${tail}</p>`;
}

// ------------------------------------------------------------------ sentences
/** Headline of the sectors view. */
export function sectorsLine(idx, h) {
  const top = idx.sectors.filter((s) => s.rel[h] != null).sort((a, b) => b.rel[h] - a.rel[h])[0];
  if (!top) return "US sectors against the S&P\u00a0500";
  if (top.rel[h] <= 0) return `No sector beat the S&P\u00a0500 ${over(idx, h)}.`;
  return `${top.name} beat the S&P\u00a0500 by ${(top.rel[h] * 100).toFixed(1)} points ${over(idx, h)}.`;
}

/** Headline of a sector, or of the whole market. */
export function sectorLine(idx, sec, isMkt, h) {
  if (isMkt) {
    const r = sec.ret[h];
    return r == null ? "The whole market: no figure for this span yet." :
      `The S&P 500 ${was(idx)} ${r >= 0 ? "up" : "down"} ${Math.abs(r * 100).toFixed(1)}% ${over(idx, h)}. ${whole(sec.beat?.[h])} of ${sec.n} stocks did better than the index.`;
  }
  const d = sec.rel[h], n = d == null ? null : Math.abs(d * 100).toFixed(1);
  return d == null ? `${sec.name}: no figure for this span yet.` :
    `${sec.name} ${was(idx)} ${n === "0.0" ? "level with" : `${n} points ${d > 0 ? "ahead of" : "behind"}`} the S&P 500 ${over(idx, h)}. ${whole(sec.ahead?.[h])} of its stocks kept up with the sector.`;
}

/** Headline of a stock. row: from the sector file; ret: the sector's returns. */
export function stockLine(idx, name, row, ret, h) {
  const d = less(row.ret[h], ret[h]), n = d == null ? null : Math.abs(d * 100).toFixed(1), z = row.z?.[h];
  let t = d == null ? `${name}: no figure for this span.` :
    `${name} ${was(idx)} ${n === "0.0" ? "level with" : `${n} points ${d > 0 ? "ahead of" : "behind"}`} its sector ${over(idx, h)}.`;
  // the size belongs to the own move, which can differ from the plain difference, even in sign
  if (d != null && far(z)) t += Math.sign(z) === Math.sign(d) ? ` Its own move ${was(idx)} ${usual(z)}.` :
    ` Allowing for how it usually moves with the sector, that ${was(idx)} ${z > 0 ? "better" : "worse"} than expected, by ${Math.abs(z).toFixed(1)}× its usual size.`;
  return t;
}

/** "On the lists: leader over 1 year, laggard over 1 week; in the whole market: unusual." */
export function onLists(entries) {
  const words = (list) => {
    const out = [];
    if (list.includes("unusual")) out.push("unusual");
    for (const [key, word] of [["leaders", "leader"], ["laggards", "laggard"]]) {
      const spans = HZ.filter((h) => list.includes(`${key}:${h}`)).map((h) => ["1 day", "1 week", "1 month", "3 months", "1 year"][HZ.indexOf(h)]);
      if (spans.length) out.push(`${word} over ${spans.length > 1 ? `${spans.slice(0, -1).join(", ")} and ${spans.at(-1)}` : spans[0]}`);
    }
    if (list.includes("largest")) out.push("among the largest");
    return out.join(", ");
  };
  const home = words(entries.filter((e) => !e.startsWith("market:")));
  const market = words(entries.filter((e) => e.startsWith("market:")).map((e) => e.slice(7)));
  return [home && `On the lists: ${home}`, market && `${home ? "in" : "In"} the whole market: ${market}`].filter(Boolean).join("; ") + ".";
}

/** Why a stock is shown: on Leaders and Laggards the size of its move for that very list and span, else its reason. */
export function reasonText(note, listed, z) {
  const why = listed ? (z == null ? "" : usual(z)) : note?.why || "", tag = note?.tags?.[0] || "";
  return [why, tag && tag !== why ? tag : ""].filter(Boolean).join(" · ");
}

/** "N of M stocks unusual" and the full comparison behind its (i), or null. */
export function chanceText(idx, h) {
  const c = idx.chance || {}, found = c.found?.[h], typ = c.typical?.[h];
  const used = idx.universe?.used ?? idx.stocks.t.length;
  if (found == null || c.theory == null) return null;
  return {
    short: `${found} of ${used} stocks unusual`,
    full: `${found} of ${used} stocks moved more than twice their usual size against their sector ${over(idx, h)}; ${typ == null ? "" : `${Math.round(typ)} on a typical day, `}about ${Math.round(c.theory)} if moves followed a bell curve. Some always look unusual by chance.`,
  };
}

// ------------------------------------------------------------------ lines
/** The dates and the slice of a {d, w} line that a span shows; short spans show the last month with the span marked. */
export function shownSpan(h, file, idx) {
  const weekly = h === 4;
  const all = weekly ? file.weeks : file.days;
  const n = weekly || h === 3 ? all.length : Math.min(all.length, 21 + 1); // a month at the least
  const from = all.length - n;
  const dates = all.slice(from);
  // indices into the shown dates
  const span = h < 2 ? { from: Math.max(0, dates.length - 1 - SESSIONS[h]), to: dates.length - 1 } : null;
  return {
    dates, span, words: `${idx.stale ? `the ${h < 2 ? "month" : SPAN[h]} to ${day(idx.asof)}` : `the past ${h < 2 ? "month" : SPAN[h]}`}${h < 2 ? `, ${SPAN[h]} marked` : ""}`,
    of: (l) => (l ? (weekly ? l.w : l.d)?.slice(from) : null),
  };
}
export function rebase(vals) {
  const first = vals?.find((v) => v != null);
  if (!first) return null;
  return vals.map((v) => (v == null ? null : (v / first) * 100));
}
/** Axis figures of a relative line: a decimal only when the line stays close to where it started. */
export function levels(vals) {
  const v = vals.filter((x) => x != null);
  const d = Math.max(...v) - Math.min(...v) < 4 ? 1 : 0;
  return (x) => x.toFixed(d);
}
/** stock/market = stock/sector x sector/market */
export const times2 = (a, b) => (a && b ? a.map((v, i) => (v == null || b[i] == null ? null : (v * b[i]) / 100)) : null);

// ------------------------------------------------------------------ span tables
/** One column per time span, the chosen one marked. rows: [label, i => [class, html], extra row class] */
export function spanTable(rows, h, caption) {
  return `<table class="rd-tbl mono"><caption class="sr">${esc(caption)}</caption><thead><tr><td></td>${HZL.map((l, i) => `<th scope="col" class="${i === h ? "on" : ""}">${l}</th>`).join("")}</tr></thead><tbody>${rows.map(([label, cell, extra = ""]) =>
    `<tr class="${extra}"><th scope="row">${label}</th>${HZL.map((_, i) => { const [c, html] = cell(i); return `<td class="${c}${i === h ? " on" : ""}">${html}</td>`; }).join("")}</tr>`).join("")}</tbody></table>`;
}
/** The row "own move" for a benchmark, only when the data carries it. */
export const ownRow = (own) => (own ? [["Own move", (i) => [dir(own[i]), pts(own[i])]]] : []);
/** The explanation under both span tables. */
export const howSized = (bench) => `The difference is a simple subtraction. The own move is what is left after allowing for how strongly it usually moves with ${bench}. × usual is the size of the own move, with its sign: 1× is one standard deviation of it (about two of three spans stay within that), beyond 2× (blue) is unusual.`;
