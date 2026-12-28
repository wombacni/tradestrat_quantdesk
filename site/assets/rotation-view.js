// The Rotation full view. The map and the lines are drawn in charts.js.
import { registerView } from "./router.js";
import { $, esc, cls, num, sgn, sgnPct, longDate, tzParts, zonedToUtc, toHome, homeZone, HOME_TZ } from "./util.js";
import { loadMarket, dataMoment, srcMark, srcFlags, flagText } from "./market-data.js";
import { priceTime } from "./lead.js";
import { rotationMap, linesChart, legendToggles } from "./charts.js";
import { failed } from "./tiles.js";
import { reveal } from "./reveal.js";
import { tickerHtml } from "./tickers.js";

const MAP_INFO = "Right = the sector is beating the S&P 500 on trend. Up = that lead is growing. Sectors usually cycle clockwise: Improving → Leading → Weakening → Lagging. The faint trail shows the past weeks. Tap a sector to hold its tooltip.";
const FLOW_INFO = "Ranked by the return of the last session vs the S&P 500 plus the change in share of sector dollar volume (percentage points vs 20-day average). Activity = volume vs normal for this time of day.";
const DAY_INFO = "Each sector's return since yesterday's close minus the S&P 500's, for today's three leaders and three laggards. Refreshed every 30 minutes during US trading hours.";
const RISK_INFO = "Long/short spreads. The bar shows how unusual the 5-day move is compared with the past year (centre = typical, ends = 3σ). Beyond 2σ is rare.";
// three leaders, then three laggards: strength by colour (rotation.css), rank by dash
const DASH = ["", "7 3", "2 3"];
// which corner of the map a quadrant is, for the marker
const CORNER = { Improving: 0, Leading: 1, Lagging: 2, Weakening: 3 };

let chosen = ""; // the sector picked on the map, kept while the page is open

const tk = (t) => t.replace("^", "");
const fullName = (m, t) => m.assets?.find((a) => a.ticker === t)?.name || tk(t);
const shortName = (m, t) => m.short_names?.[t] || fullName(m, t);

/** The headline sentence, as escaped html. */
export function rotationLine(m) {
  const s = [...(m?.sectors || [])].sort((a, b) => b.score - a.score);
  if (s.length < 4) return "Sector rotation";
  const n = (x) => esc(shortName(m, x.ticker));
  return `${n(s[0])} and ${n(s[1])} lead; ${n(s.at(-1))} and ${n(s.at(-2))} lag.`;
}

// ------------------------------------------------------------------ small pieces
const info = (text, title) =>
  `<button type="button" class="info-btn" data-tip="${esc(text)}" data-tip-title="${esc(title)}" aria-label="${esc(`Explain ${title}`)}">i</button>`;
const head = (title, text, meta = "") =>
  `<div class="rt-h"><h3>${esc(title)}</h3>${info(text, title)}${meta ? `<span class="rt-meta">${esc(meta)}</span>` : ""}</div>`;
/** A small map of four squares with the sector's quadrant filled. */
function marker(quadrant) {
  const at = CORNER[quadrant];
  const color = quadrant === "Leading" ? "var(--up)" : quadrant === "Lagging" ? "var(--down)" : "var(--text)";
  return `<svg class="rt-q" width="11" height="11" viewBox="0 0 11 11" aria-hidden="true">${[0, 1, 2, 3].map((i) =>
    `<rect x="${(i % 2) * 6}" y="${i > 1 ? 6 : 0}" width="5" height="5" rx="1.5" fill="${i === at ? color : "var(--press)"}"/>`).join("")}</svg>`;
}
/** Centre = typical, ends = 3σ. */
function zbar(z) {
  if (z == null) return "";
  const w = (Math.min(Math.abs(z), 3) / 3) * 50;
  return `<span class="rt-z"><i style="left:${z >= 0 ? 50 : 50 - w}%;width:${w}%;background:var(${z >= 0 ? "--up" : "--down"})"></i></span>`;
}

// ------------------------------------------------------------------ the parts
/** Everything the tooltip of today's map says about the selected sector, and the ways on. */
function pickedHtml(m, ticker) {
  const p = (m.rotation || []).find((x) => x.ticker === ticker);
  if (!p) return "";
  const src = m.assets?.find((a) => a.ticker === ticker)?.src;
  const flags = srcFlags(src);
  return `<div class="rt-pick-h">${marker(p.quadrant)}<b>${esc(fullName(m, ticker))}</b><span class="sec">${esc(tk(ticker))}</span>${srcMark(src)}</div>
    <div class="readout rt-figs"><span>Phase <b>${esc(p.quadrant)}</b></span><span>Rel. strength <b>${(p.x - 100).toFixed(2)}</b></span><span>Momentum <b>${(p.y - 100).toFixed(2)}</b></span></div>
    ${flags.length ? `<p class="flag-note">${esc(flags.map((f) => flagText(src, f)).join(" · "))}</p>` : ""}
    <div class="plain"><a class="pill" href="#/markets/sector/${encodeURIComponent(ticker)}">Sector and stocks</a><a class="pill" href="#/markets/${encodeURIComponent(ticker)}">Price and volatility</a></div>`;
}

function flowsHtml(m) {
  const rows = [...(m.sectors || [])].sort((a, b) => b.score - a.score);
  if (!rows.length) return `<p class="none">No sector flows in this build.</p>`;
  return `<div class="rt-cols rt-flow" aria-hidden="true"><span>Sector</span><span>vs S&amp;P</span><span>Share</span><span>Activity</span></div>
    <div class="list">${rows.map((s) => {
      const act = s.tod_rvol ?? s.rvol;
      return `<a class="lrow rt-flow" href="#/markets/${encodeURIComponent(s.ticker)}">
        <span class="rt-nm">${marker(s.quadrant)}<span><span class="nm">${esc(shortName(m, s.ticker))}</span><span class="sub mono">${tickerHtml(s.ticker)} · ${esc(s.quadrant)}</span></span></span>
        <span class="n mono ${cls(s.rel_1d)}">${sgnPct(s.rel_1d, 2)}<small><span class="sr">5 days </span><span aria-hidden="true">5D </span>${sgnPct(s.rel_5d)}</small></span>
        <span class="n mono ${s.shift != null && Math.abs(s.shift * 100) >= 0.05 ? cls(s.shift) : ""}"><span class="sr">share </span>${s.shift == null ? "–" : `${sgn(s.shift * 100)}pp`}</span>
        <span class="n mono ${act >= 1.5 ? "rt-busy" : "sec"}"><span class="sr">activity </span>${num(act, 1)}×</span></a>`;
    }).join("")}</div>`;
}

function riskHtml(m) {
  const leg = (list) => (list.length > 3 ? (list.includes("XLV") ? "Defensives" : "Cyclicals") : list.map((t) => fullName(m, t)).join(" + "));
  if (!m.spreads?.length) return `<p class="none">No spreads in this build.</p>`;
  return `<div class="list">${m.spreads.map((s) => {
    const z = Math.abs(s.z5 ?? 0);
    return `<div class="lrow rt-risk">
      <span><span class="rt-risk-nm">${esc(s.name)}</span><span class="rt-legs">${esc(leg(s.long))} vs ${esc(leg(s.short))}</span></span>
      <span class="n mono ${cls(s.d5)}">${sgnPct(s.d5)}<small>1D ${sgnPct(s.d1)}</small></span>
      <span class="rt-gauge">${zbar(s.z5)}<span class="rt-word${z >= 2 ? " note" : ""}">${z >= 2 ? "rare" : z >= 1 ? "notable" : "typical"}</span></span></div>`;
  }).join("")}</div>`;
}

/** The bars arrive in New York time; they are shown in Berlin time. */
function intraday(m) {
  const intra = m.intraday;
  if (!intra?.times?.length || !intra.session || !intra.last_bar) return null;
  const [y, mo, d] = intra.session.split("-").map(Number), [h, mi] = intra.last_bar.slice(-5).split(":").map(Number);
  const barMs = zonedToUtc(y, mo, d, h, mi, "America/New_York");
  const day = (ms) => { const p = tzParts(ms, HOME_TZ); return `${p.y}-${String(p.mo).padStart(2, "0")}-${String(p.d).padStart(2, "0")}`; };
  const old = day(barMs) !== day(Date.now());
  const zone = homeZone(Date.parse(intra.session));
  const picks = [...(intra.leaders || []), ...(intra.laggards || [])].filter((t) => intra.rel?.[t]);
  const n = (intra.leaders || []).length;
  return {
    title: old ? "Last session vs S&P 500" : "Today vs S&P 500",
    meta: `${old ? `${longDate(day(barMs))} · ` : ""}${toHome(intra.session, intra.last_bar.slice(-5))} ${zone}`,
    zone,
    times: intra.times.map((t) => toHome(intra.session, t)),
    series: picks.map((t, i) => {
      const lead = i < n, k = (lead ? i : i - n) % 3;
      return { ticker: t, name: shortName(m, t), short: tk(t), values: intra.rel[t], color: `var(--rt-${lead ? "up" : "down"}${k + 1})`, dash: DASH[k], width: 1.8 };
    }),
  };
}

/** Legend and readout in one: a button per line, which also hides and shows it. Filled by `showRead`. */
function legendHtml(day) {
  return `<span class="rt-time mono"></span>${day.series.map((s) =>
    `<button type="button" class="rt-key" data-line="${esc(s.name)}" aria-pressed="true"><svg width="18" height="6" viewBox="0 0 18 6" aria-hidden="true"><line x1="0" y1="3" x2="18" y2="3" stroke="${s.color}" stroke-width="2"${s.dash ? ` stroke-dasharray="${s.dash}"` : ""}/></svg>${esc(s.name)} <b></b></button>`).join("")}`;
}

/** The six values at bar `i` (the last bar at rest). Only the texts change, so a button keeps its focus. */
function showRead(root, day, i) {
  const at = i ?? day.times.length - 1;
  $(".rt-time", root).textContent = `${day.times[at] ?? "–"} ${day.zone}`;
  root.querySelectorAll(".rt-key b").forEach((b, k) => {
    const v = day.series[k].values[at];
    b.textContent = sgnPct(v, 2);
    b.className = cls(v);
  });
}

// ------------------------------------------------------------------ the view
async function open(el, _params, ctx) {
  let m;
  try {
    m = await loadMarket();
  } catch (e) {
    console.warn("rotation", e);
    if (!ctx.signal.aborted) el.innerHTML = failed("No market data in this build yet.");
    return;
  }
  if (ctx.signal.aborted) return;
  ctx.setHead({ title: "Rotation", tags: m.synthetic ? ['<span class="synth">Synthetic data</span>'] : [] });

  const points = m.rotation || [];
  if (!points.some((p) => p.ticker === chosen)) {
    const best = [...(m.sectors || [])].sort((a, b) => b.score - a.score)[0]?.ticker;
    chosen = points.some((p) => p.ticker === best) ? best : points[0]?.ticker || "";
  }
  const sectorAsset = m.assets?.find((a) => a.group === "Sectors");
  const day = intraday(m);
  el.innerHTML = `<p class="say rt-say">${rotationLine(m)}</p>
    <div class="rt">
      <section class="rt-block rt-mapbox">${head("Rotation map", MAP_INFO, "vs S&P 500 · 8 weeks")}
        ${points.length ? `<div class="rt-map"></div><div class="well rt-pick" aria-live="polite">${pickedHtml(m, chosen)}</div>` : `<p class="none">No rotation data in this build.</p>`}</section>
      <section class="rt-block">${head("Flows", FLOW_INFO, (sectorAsset && priceTime(sectorAsset).label) || "ranked")}${flowsHtml(m)}</section>
      <section class="rt-block">${head(day?.title || "Today vs S&P 500", DAY_INFO, day?.meta || "")}
        ${day ? `<div class="rt-day"></div><div class="readout rt-read">${legendHtml(day)}</div>` : `<p class="none">No intraday bars in this build.</p>`}</section>
      <section class="rt-block">${head("Risk appetite", RISK_INFO, "5 days")}${riskHtml(m)}</section>
    </div>
    <p class="rt-foot">Updated ${esc(dataMoment(m).text)}</p>`;

  if (points.length) {
    rotationMap($(".rt-map", el), {
      points, name: (t) => shortName(m, t), selected: chosen, signal: ctx.signal,
      onSelect: (t) => {
        chosen = t;
        const pick = $(".rt-pick", el);
        pick.innerHTML = pickedHtml(m, t);
        reveal(pick, { from: $(".rt-map", el), back: "Back to map", signal: ctx.signal });
      },
    });
  }
  if (day) {
    const read = $(".rt-read", el);
    showRead(read, day, null);
    const chart = linesChart($(".rt-day", el), {
      x: day.times, xKind: "time", series: day.series, base: 0, fmt: (v) => sgnPct(v, 2), endLabels: true,
      label: `${day.title}, three leaders and three laggards`, signal: ctx.signal,
      onRead: (i) => showRead(read, day, i),
    });
    legendToggles(read, chart, { signal: ctx.signal });
  }
}

export function initRotation() {
  registerView({
    match: (parts) => (parts.length === 2 && parts[0] === "markets" && parts[1] === "rotation" ? {} : null),
    open,
  });
}
