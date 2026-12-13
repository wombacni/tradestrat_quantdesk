// Market (home): Overview · Rotation · Volatility.
// Volatility is shown the way a trader uses it: "how big is a normal day / month, and is today unusual?"
// Annualized numbers stay available as secondary detail.
import { lineChart, rotationChart, cssVar, fmtDate } from "./charts.js";
import { $, $$, getJSON, pct, sgnPct, num, sgn, cls, esc, price, stat, head, bindInfo, seg, bindSeg, chips, level, spark, heatStyle, zbar, toHome, homeZone, homeTime, tzParts, zonedToUtc, HOME_TZ } from "./util.js";

const state = { days: 252, group: "All", window: "1d", asset: null, per: "1d" };
const TABS = [["overview", "Overview"], ["rotation", "Rotation"], ["vol", "Volatility"]];
const SQ252 = Math.sqrt(252);
const QCOLOR = () => ({ Leading: cssVar("--up"), Weakening: cssVar("--s4"), Lagging: cssVar("--down"), Improving: cssVar("--s1") });
const ICON = {
  rotation: '<path d="M4 12a8 8 0 0 1 14-5.3M20 12a8 8 0 0 1-14 5.3"/><path d="M18 3v4h-4M6 21v-4h4"/>',
  spread: '<path d="M4 18l6-6 4 3 6-8"/>',
  vol: '<path d="M3 12h3l3-7 4 14 3-7h5"/>',
  corr: '<circle cx="8" cy="12" r="5"/><circle cx="16" cy="12" r="5"/>',
  volume: '<path d="M6 20V10M12 20V4M18 20v-7"/>',
};
const icon = (k) => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${ICON[k] || ICON.spread}</svg>`;

let M = null; // current payload, for name lookups
const tk = (t) => t.replace("^", "");
const fullName = (t) => M?.assets.find((a) => a.ticker === t)?.name || tk(t);
const shortName = (t) => M?.short_names?.[t] || fullName(t);
const pm = (v, d = 1) => (v == null ? "–" : `±${(v * 100).toFixed(d)}%`);
const volHref = (t) => `#/m/vol/${encodeURIComponent(t)}`;
const volColor = (p) => (p == null ? cssVar("--accent") : p >= 0.95 ? cssVar("--down") : p >= 0.8 ? cssVar("--warn") : cssVar("--accent"));
const lvlBadge = (p) => { const [k, l] = level(p); return `<span class="lvl ${k}">${l}</span>`; };
const xNormal = (v) => (v == null ? "–" : `${Math.abs(v).toFixed(1)}×`);
const nameCell = (t, name = fullName(t)) => `<div style="min-width:0"><div class="nm-main">${esc(name)}<span class="tk">${esc(tk(t))}</span></div></div>`;

export async function marketView(view, sub = "overview", arg = null) {
  let m;
  try { m = await getJSON("data/market.json"); }
  catch (e) { view.innerHTML = `<div class="empty">No market data in this build yet.</div>`; return; }
  M = m;
  if (!TABS.some(([k]) => k === sub)) sub = "overview";
  const intra = m.intraday;
  if (intra && !intra.home) {
    // bars arrive in New York time; show them in Berlin time
    intra.home = { last: toHome(intra.session, intra.last_bar.slice(-5)), times: intra.times.map((x) => toHome(intra.session, x)), zone: homeZone(Date.parse(intra.session)) };
  }
  const fresh = intra ? `${intra.home.last} ${intra.home.zone}` : fmtDate(m.asof);
  $("#status").innerHTML = `${m.synthetic ? '<span class="pill-warn">Synthetic</span>' : ""}<span class="live-dot ${intra ? "" : "stale"}"></span><span>${intra ? fmtDate(intra.session).replace(/ \d{4}$/, "") + " · " + fresh : fresh}</span>`;
  const [rk, rl] = level(m.regime.bench_rv_pct_1y);

  view.innerHTML = `
    ${m.synthetic ? `<div class="banner"><b>Synthetic data</b> · offline test build</div>` : ""}
    <div class="page-head"><div><div class="eyebrow">${fmtDate(m.asof)}</div><h1>Market</h1></div><span class="lvl ${rk}" style="font-size:12px;padding:4px 10px" title="S&P 500 volatility vs its past year">${rl} volatility</span></div>
    <div class="subnav">${seg("mk-tabs", TABS, sub)}</div>
    <div id="mk-body"></div>`;
  bindSeg("mk-tabs", (k) => { location.hash = k === "overview" ? "#/" : `#/m/${k}`; });
  const body = $("#mk-body");
  if (sub === "overview") overview(body, m);
  else if (sub === "rotation") rotation(body, m);
  else volatility(body, m, arg || state.asset || m.benchmark);
  bindInfo(body);
}

// ------------------------------------------------------------------ trading hours
// Regular cash sessions (local exchange time). Holidays are not modelled.
const EXCHANGES = [
  { id: "NYSE", city: "New York", tz: "America/New_York", s: [["09:30", "16:00"]] },
  { id: "Xetra", city: "Frankfurt", tz: "Europe/Berlin", s: [["09:00", "17:30"]] },
  { id: "LSE", city: "London", tz: "Europe/London", s: [["08:00", "16:30"]] },
  { id: "Euronext", city: "Paris", tz: "Europe/Paris", s: [["09:00", "17:30"]] },
  { id: "SIX", city: "Zurich", tz: "Europe/Zurich", s: [["09:00", "17:30"]] },
  { id: "JPX", city: "Tokyo", tz: "Asia/Tokyo", s: [["09:00", "11:30"], ["12:30", "15:30"]] },
  { id: "HKEX", city: "Hong Kong", tz: "Asia/Hong_Kong", s: [["09:30", "12:00"], ["13:00", "16:00"]] },
  { id: "SSE", city: "Shanghai", tz: "Asia/Shanghai", s: [["09:30", "11:30"], ["13:00", "15:00"]] },
  { id: "NSE", city: "Mumbai", tz: "Asia/Kolkata", s: [["09:15", "15:30"]] },
  { id: "ASX", city: "Sydney", tz: "Australia/Sydney", s: [["10:00", "16:00"]] },
];
const DAY = 86400000;
let hoursTimer = null;

/** Session intervals [open, close] in ms for an exchange's local dates around `ms`. */
function sessionsNear(x, ms, back = 1, ahead = 8) {
  const p = tzParts(ms, x.tz);
  const out = [];
  for (let k = -back; k <= ahead; k++) {
    const day = new Date(Date.UTC(p.y, p.mo - 1, p.d) + k * DAY);
    const wd = day.getUTCDay();
    if (wd === 0 || wd === 6) continue;
    for (const [o, c] of x.s) {
      const [oh, om] = o.split(":").map(Number), [ch, cm] = c.split(":").map(Number);
      const y = day.getUTCFullYear(), mo = day.getUTCMonth() + 1, d = day.getUTCDate();
      out.push([zonedToUtc(y, mo, d, oh, om, x.tz), zonedToUtc(y, mo, d, ch, cm, x.tz)]);
    }
  }
  return out;
}
const dur = (ms) => { const m = Math.round(ms / 60000), h = Math.floor(m / 60); return h ? `${h}h ${String(m % 60).padStart(2, "0")}m` : `${m}m`; };

function drawHours() {
  const box = document.getElementById("xh");
  if (!box) return;
  const now = Date.now();
  const b = tzParts(now, HOME_TZ);
  const d0 = zonedToUtc(b.y, b.mo, b.d, 0, 0, HOME_TZ), d1 = zonedToUtc(b.y, b.mo, b.d + 1, 0, 0, HOME_TZ);
  const pos = (t) => ((t - d0) / (d1 - d0)) * 100;
  const rows = EXCHANGES.map((x) => {
    const ss = sessionsNear(x, now);
    const cur = ss.find(([o, c]) => o <= now && now < c);
    const next = ss.find(([o]) => o > now);
    const today = ss.filter(([o, c]) => c > d0 && o < d1).map(([o, c]) => [Math.max(o, d0), Math.min(c, d1)]);
    const sameDay = (t) => { const q = tzParts(t, HOME_TZ); return q.d === b.d && q.mo === b.mo; };
    const when = (t) => (sameDay(t) ? homeTime(t) : `${tzParts(t, HOME_TZ).wd} ${homeTime(t)}`);
    return { x, cur, next, today, when, start: today.length ? today[0][0] : Infinity };
  }).sort((a, c) => a.start - c.start || a.x.id.localeCompare(c.x.id));
  const open = rows.filter((r) => r.cur).length;
  const nowPct = pos(now);
  $("#xh-now").textContent = `${open} open · ${homeTime(now)} ${homeZone(now)}`;
  box.innerHTML = `<div class="xh">
    <div class="xh-axis"><span></span><div class="xh-ticks">${[0, 6, 12, 18].map((h) => `<i style="left:${(h / 24) * 100}%">${String(h).padStart(2, "0")}</i>`).join("")}</div><span></span></div>
    ${rows.map((r) => `<div class="xh-row ${r.cur ? "on" : ""}" title="${r.today.map(([o, c]) => `${homeTime(o)}–${homeTime(c)}`).join(", ") || "closed today"} ${homeZone(now)}">
      <div class="xh-nm"><span class="xh-dot"></span><div style="min-width:0"><div class="nm-main">${r.x.id}</div><div class="sub">${r.x.city}</div></div></div>
      <div class="xh-track">${r.today.map(([o, c]) => `<b style="left:${pos(o)}%;width:${Math.max(0.6, pos(c) - pos(o))}%"></b>`).join("")}<u style="left:${nowPct}%"></u></div>
      <div class="xh-st">${r.cur ? `<div class="up">Open</div><div class="sub">closes ${homeTime(r.cur[1])}</div>` : `<div class="faint">Closed</div><div class="sub">${r.next ? (r.when(r.next[0]).length > 5 ? r.when(r.next[0]) : `opens ${r.next && homeTime(r.next[0])}`) : ""}</div>`}</div>
    </div>`).join("")}</div>`;
}

// ------------------------------------------------------------------ overview
function overview(root, m) {
  const by = Object.fromEntries(m.assets.map((a) => [a.ticker, a]));
  const r = m.regime;
  const spy = by["^GSPC"] || by[m.benchmark] || {};
  const vixDay = r.vix == null ? null : r.vix / 100 / SQ252;
  const corrWord = r.avg_corr_pct_1y == null ? "" : r.avg_corr_pct_1y >= 0.8 ? "Moving together: macro drives prices" : r.avg_corr_pct_1y <= 0.2 ? "Moving independently: stock picker's market" : "Usual co-movement";
  const breadthWord = r.breadth_50 == null ? "" : r.breadth_50 >= 0.7 ? "Broad rally" : r.breadth_50 <= 0.3 ? "Broad weakness" : "Mixed participation";
  const unusual = [...m.assets].filter((a) => a.sigma_move != null)
    .sort((a, b) => Math.abs(b.sigma_move) - Math.abs(a.sigma_move)).slice(0, 6);
  root.innerHTML = `
    ${m.world?.length ? `<div class="card">${head("Markets", { right: seg("wb-per", [["1d", "1D"], ["5d", "1W"], ["20d", "1M"], ["ytd", "YTD"]], state.per, true), info: "Major indices, commodities (front-month futures) and 2/10/30-year government bond yields. Changes for yields are in basis points (0.01 percentage points). An orange badge marks a move beyond 2× the asset's normal day. US 2Y and Bund yields are official end-of-day values and can lag by a day; their date is shown when older." })}<div class="wboard" id="wboard"></div></div>` : ""}
    <div class="card mt">${head("Trading hours", { right: `<span class="meta" id="xh-now"></span>`, info: "Regular cash sessions of the main exchanges, in Berlin time, for today. The line marks now. Lunch breaks in Asia are shown as gaps. Public holidays are not included, so an exchange can show open on a holiday." })}<div id="xh"></div></div>
    <div class="stats mt">
      ${stat("S&P 500 normal day", pm(spy.sigma_day, 2), `${level(r.bench_rv_pct_1y)[1]} · month ${pm(spy.sigma_month, 1)}`, { meter: r.bench_rv_pct_1y, meterColor: volColor(r.bench_rv_pct_1y) })}
      ${r.vix != null ? stat("VIX", num(r.vix, 1), `implies ${pm(vixDay, 1)}/day${r.vix_term > 1 ? " · curve inverted" : ""}`, { meter: r.vix_pct_1y, meterColor: volColor(r.vix_pct_1y), klass: r.vix_term > 1 ? "down" : "" }) : ""}
      ${stat("Sector correlation", level(r.avg_corr_pct_1y)[1], corrWord, { meter: r.avg_corr_pct_1y })}
      ${stat("Breadth", pct(r.breadth_50, 0), `${breadthWord} · above 50-day avg`, { meter: r.breadth_50, meterColor: cssVar("--up") })}
    </div>
    <div class="split mt">
      <div class="card">${head("Signals", { meta: `${m.notes.length}`, info: "Only shown when a statistic crosses a threshold: sector flows, unusual spread moves (beyond 1.5σ), VIX curve inversion, extreme correlation, heavy volume for the time of day." })}
        ${m.notes.length ? `<div class="signals">${m.notes.map((n) => `<div class="signal"><span class="ico">${icon(n.kind)}</span><div style="min-width:0"><div class="t">${esc(n.title)}</div><div class="d">${esc(n.detail)}</div></div></div>`).join("")}</div>` : `<div class="empty">Quiet tape. Nothing unusual.</div>`}
      </div>
      <div class="card">${head("Sectors vs S&P 500", { right: seg("ov-win", [["1d", "1D"], ["5d", "5D"], ["20d", "20D"]], state.window, true), info: "Big number and colour = sector return minus S&P 500 return. Small line = change in the sector's share of traded dollar volume vs its 20-day average: where trading activity is moving." })}
        <div class="tiles" id="ov-tiles"></div>
      </div>
    </div>
    <div class="card mt">${head("Unusual moves today", { meta: "vs normal day", info: "Today's move divided by the asset's normal daily move (EWMA volatility). 1× is an ordinary day; beyond 2× happens on roughly 1 day in 20. Tap for ranges and history." })}
      <div class="rows">${unusual.map((a) => `<a class="row link" href="${volHref(a.ticker)}" style="grid-template-columns:minmax(0,1fr) auto 64px">
        <div style="min-width:0"><div class="nm-main">${esc(a.name)}<span class="tk">${esc(tk(a.ticker))}</span></div><div class="sub">normal day ${pm(a.sigma_day, 1)}</div></div>
        <div class="r">${Math.abs(a.sigma_move) >= 2 ? `<span class="sig">${xNormal(a.sigma_move)}</span>` : xNormal(a.sigma_move)}</div>
        <div class="r ${cls(a.ret_1d)}">${sgnPct(a.ret_1d, 2)}</div></a>`).join("")}</div>
    </div>`;
  const drawTiles = () => {
    const key = { "1d": "rel_1d", "5d": "rel_5d", "20d": "rel_20d" }[state.window];
    const scale = { "1d": 0.015, "5d": 0.035, "20d": 0.07 }[state.window];
    $("#ov-tiles").innerHTML = [...m.sectors].sort((a, b) => (b[key] ?? 0) - (a[key] ?? 0)).map((s) => `
      <a class="tile" href="${volHref(s.ticker)}" style="${heatStyle(s[key], scale)}">
        <div style="min-width:0"><div class="nm-main">${esc(shortName(s.ticker))}</div><div class="sym" style="font-size:10.5px;opacity:.7">${s.ticker}</div></div>
        <div><div class="v">${sgnPct(s[key], 2)}</div><div class="flow">${s.shift == null ? "" : `volume ${s.shift > 0 ? "+" : "−"}${Math.abs(s.shift * 100).toFixed(1)}pp`}</div></div></a>`).join("");
  };
  drawHours();
  clearInterval(hoursTimer);
  hoursTimer = setInterval(() => (document.getElementById("xh") ? drawHours() : clearInterval(hoursTimer)), 30000);
  drawTiles();
  bindSeg("ov-win", (k) => { state.window = k; drawTiles(); });
  if (m.world?.length) {
    drawBoard(m);
    bindSeg("wb-per", (k) => { state.per = k; drawBoard(m); });
  }
}

// ------------------------------------------------------------------ world board
const fmtLevel = (v) => (v == null ? "–" : v.toLocaleString("en-US", { minimumFractionDigits: v >= 10000 ? 0 : 2, maximumFractionDigits: v >= 10000 ? 0 : 2 }));
const sgnBp = (v) => (v == null ? "–" : `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v).toFixed(Math.abs(v) >= 10 ? 0 : 1)} bp`);
function drawBoard(m) {
  const k = state.per;
  const shortDate = (d) => fmtDate(d).replace(/ \d{4}$/, "");
  $("#wboard").innerHTML = m.world.map((c) => `<div class="wcat"><div class="wcat-h">${esc(c.name)}</div><div class="rows">${c.items.map((i) => {
    if (i.missing) return `<div class="wrow"><div style="min-width:0"><div class="nm-main">${esc(i.name)}</div><div class="sub">${esc(i.sub)} · no data</div></div><span></span><span class="r faint">–</span><span class="r faint">–</span></div>`;
    const y = i.kind === "yield";
    const v = y ? i[{ "1d": "chg_1d", "5d": "chg_5d", "20d": "chg_20d", ytd: "chg_ytd" }[k]] : i[{ "1d": "ret_1d", "5d": "ret_5d", "20d": "ret_20d", ytd: "ret_ytd" }[k]];
    const stale = i.date && i.date < m.asof ? ` · ${shortDate(i.date)}` : "";
    const big = k === "1d" && Math.abs(i.sigma_move ?? 0) >= 2;
    const sp = i.spark || [];
    const col = (sp.at(-1) ?? 0) >= (sp[0] ?? 0) ? cssVar("--up") : cssVar("--down");
    const tag = y ? "div" : "a";
    return `<${tag} class="wrow ${y ? "" : "link"}" ${y ? "" : `href="${volHref(i.ticker)}"`}>
      <div style="min-width:0"><div class="nm-main">${esc(i.name)}</div><div class="sub">${esc(i.sub)}${stale}</div></div>
      <span class="wspark">${spark(sp, col, 22)}</span>
      <span class="r mono">${y ? `${i.last.toFixed(2)}%` : fmtLevel(i.last)}</span>
      <span class="r mono ${cls(v)}">${y ? sgnBp(v) : sgnPct(v, k === "1d" ? 2 : 1)}${big ? `<small><span class="sig">${xNormal(i.sigma_move)}</span></small>` : ""}</span></${tag}>`;
  }).join("")}</div></div>`).join("");
}

// ------------------------------------------------------------------ rotation
function rotation(root, m) {
  const qc = QCOLOR();
  const intra = m.intraday;
  const sectors = [...m.sectors].sort((a, b) => b.score - a.score);
  const cols = "minmax(0,1fr) 68px 56px 44px";
  const leg = (list) => (list.length > 3 ? (list.includes("XLV") ? "Defensives" : "Cyclicals") : list.map(fullName).join(" + "));
  root.innerHTML = `
    <div class="split-wide">
      <div class="card">${head("Rotation map", { meta: "vs S&P 500 · 8 weeks", info: "Right = the sector is beating the S&P 500 on trend. Up = that lead is growing. Sectors usually cycle clockwise: Improving → Leading → Weakening → Lagging. The faint trail shows the past weeks." })}
        <div class="legend" style="margin:-4px 0 6px">${Object.entries(qc).map(([k, c]) => `<span><i style="background:${c}"></i>${k}</span>`).join("")}</div>
        <div id="rt-map"></div></div>
      <div class="card">${head("Flows", { meta: "ranked", info: "Ranked by return vs the S&P 500 plus the change in share of sector dollar volume (percentage points vs 20-day average). Activity = volume vs normal for this time of day. Dot colour = rotation phase." })}
        <div class="rows-head" style="grid-template-columns:${cols}"><span>Sector</span><span class="r">vs S&P</span><span class="r">Share</span><span class="r">Activity</span></div>
        <div class="rows">${sectors.map((s) => `<a class="row link" href="${volHref(s.ticker)}" style="grid-template-columns:${cols}">
          <div class="title-row" style="min-width:0"><span class="dot" style="background:${qc[s.quadrant] || cssVar("--ink-3")}"></span><div style="min-width:0"><div class="nm-main">${esc(shortName(s.ticker))}</div><div class="sub mono">${s.ticker} · ${s.quadrant}</div></div></div>
          <div class="r ${cls(s.rel_1d)}">${sgnPct(s.rel_1d, 2)}<small>5D ${sgnPct(s.rel_5d)}</small></div>
          <div class="r ${cls(s.shift)}">${s.shift == null ? "–" : `${sgn(s.shift * 100)}pp`}</div>
          <div class="r ${(s.tod_rvol ?? s.rvol) >= 1.5 ? "hot" : ""}">${num(s.tod_rvol ?? s.rvol, 1)}×</div></a>`).join("")}</div>
      </div>
    </div>
    <div class="card mt">${head("Today vs S&P 500", { meta: intra ? `${intra.home.last} ${intra.home.zone}` : "", info: "Each sector's return since yesterday's close minus the S&P 500's, for today's three leaders and three laggards. Refreshed hourly during US trading hours." })}<div id="rt-intra"></div></div>
    <div class="card mt">${head("Risk appetite", { meta: "5 days", info: "Long/short spreads. The bar shows how unusual the 5-day move is compared with the past year (centre = typical, ends = 3σ). Beyond 2σ is rare." })}
      <div class="rows">${m.spreads.map((s) => `<div class="row" style="grid-template-columns:minmax(0,1fr) 62px 60px">
        <div style="min-width:0"><div class="nm-main">${esc(s.name)}</div><div class="sub">${esc(leg(s.long))} vs ${esc(leg(s.short))}</div></div>
        <div class="r ${cls(s.d5)}">${sgnPct(s.d5)}<small>1D ${sgnPct(s.d1)}</small></div>
        <div>${zbar(s.z5)}<div class="sub r ${Math.abs(s.z5 ?? 0) >= 2 ? "hot" : ""}" style="text-align:center;margin-top:3px">${Math.abs(s.z5 ?? 0) >= 2 ? "rare" : Math.abs(s.z5 ?? 0) >= 1 ? "notable" : "typical"}</div></div></div>`).join("")}</div>
    </div>`;
  rotationChart($("#rt-map"), {
    height: 420, colors: qc,
    points: m.rotation.map((p) => ({ ...p, label: shortName(p.ticker), name: fullName(p.ticker), color: qc[p.quadrant] })),
  });
  if (intra) {
    const pick = [...intra.leaders, ...intra.laggards];
    lineChart($("#rt-intra"), {
      dates: intra.home.times, timeAxis: true, timeSuffix: intra.home.zone, height: 240, zeroLine: true, endLabels: true, yFormat: (v) => sgnPct(v, 2),
      series: pick.map((t, i) => ({ name: shortName(t), values: intra.rel[t], color: cssVar(`--s${i + 1}`) })),
    });
  } else $("#rt-intra").innerHTML = `<div class="empty">No intraday bars in this build.</div>`;
}

// ------------------------------------------------------------------ volatility
function volatility(root, m, ticker) {
  if (!m.assets.some((a) => a.ticker === ticker)) ticker = m.benchmark;
  state.asset = ticker;
  root.innerHTML = `
    <div class="card" id="vd">
      <div class="card-head" style="align-items:flex-start"><div style="min-width:0"><div class="eyebrow" id="vd-name"></div><h2 style="font-size:18px;letter-spacing:-.02em;margin-top:2px" id="vd-title"></h2></div>${seg("vd-days", [[126, "6M"], [252, "1Y"], [504, "2Y"]], state.days, true)}</div>
      <div class="stats" id="vd-stats"></div>
      <div class="mt">${headInline("Price with expected ranges", "Blue bands: 20-day average ±1σ and ±2σ (Bollinger). Orange cone: where price should stay over the next month with 68% (inner) and 95% (outer) probability, based on today's volatility.")}<div id="vd-price"></div></div>
      <div class="split mt">
        <div>${headInline("Each day vs a normal day", "Each bar is that day's move divided by the normal daily move at the time. Orange bars are beyond 2× normal: about 1 day in 20 if markets behaved normally.")}<div id="vd-moves"></div></div>
        <div>${headInline("Normal daily move over time", "Typical daily move (20-day realized volatility, shown per day) against its 1-year average (dashed) and normal range of ±2 standard deviations (band). Above the band = unusually turbulent.")}<div id="vd-rv"></div></div>
      </div>
      <details class="more mt"><summary>Volatility by horizon</summary><div id="vd-cone"></div></details>
    </div>
    <div class="card mt">
      ${head("All assets", { info: "Line 1: today's move and how big it is compared with a normal day. Line 2: bar = normal range of volatility over the past year, tick = average, dot = now (orange above, blue below). Right: normal daily move." })}
      <div style="margin:-2px 0 12px">${chips("vm-group", [["All", "All"], ...m.groups.map((g) => [g, g])], state.group)}</div>
      <div class="rows" id="vm-rows"></div>
    </div>`;
  bindSeg("vd-days", (k) => { state.days = +k; detail(m, state.asset); });
  bindSeg("vm-group", (k) => { state.group = k; rowsList(m); });
  rowsList(m);
  detail(m, ticker);
}

let hid = 0;
function headInline(title, info) {
  const id = `hi-${++hid}`;
  return `<div class="title-row" style="margin-bottom:8px"><h2>${title}</h2><button class="info-btn" data-info="${id}" aria-label="Explain">i</button></div><div class="info" id="${id}">${info}</div>`;
}

function rowsList(m) {
  const rows = m.assets.filter((a) => state.group === "All" || a.group === state.group);
  $("#vm-rows").innerHTML = rows.map((a) => `<div class="vrow ${a.ticker === state.asset ? "sel" : ""}" data-a="${esc(a.ticker)}">
    <div class="l1"><div class="nm-main">${esc(a.name)}<span class="tk">${esc(tk(a.ticker))}</span>${lvlBadge(a.rv_pct_1y)}</div>
      <div class="r"><span class="${cls(a.ret_1d)}">${sgnPct(a.ret_1d, 2)}</span> <span class="faint">·</span> ${Math.abs(a.sigma_move ?? 0) >= 2 ? `<span class="sig">${xNormal(a.sigma_move)}</span>` : xNormal(a.sigma_move)}</div></div>
    <div class="l2">${rangeBar(a)}<span class="cap">${pm(a.sigma_day, 2)}/day</span></div></div>`).join("");
  $$("#vm-rows .vrow").forEach((r) => (r.onclick = () => {
    history.replaceState(null, "", volHref(r.dataset.a));
    detail(m, r.dataset.a);
    $("#vd").scrollIntoView({ behavior: "smooth", block: "start" });
  }));
}

function rangeBar(a) {
  if (a.rv == null || a.rv_mean == null) return "<span></span>";
  const max = Math.max(a.rv_high, a.rv) * 1.1;
  const pos = (v) => `${Math.max(0, Math.min(100, (v / max) * 100))}%`;
  const st = a.rv > a.rv_high ? "above" : a.rv < a.rv_low ? "below" : "inside";
  const lo = Math.max(a.rv_low, 0);
  return `<span class="rangebar"><span class="rb-band" style="left:${pos(lo)};width:calc(${pos(a.rv_high)} - ${pos(lo)})"></span><span class="rb-mean" style="left:${pos(a.rv_mean)}"></span><span class="rb-dot ${st}" style="left:${pos(a.rv)}"></span></span>`;
}

async function detail(m, ticker) {
  state.asset = ticker;
  $$("#vm-rows .vrow").forEach((r) => r.classList.toggle("sel", r.dataset.a === ticker));
  const a = m.assets.find((x) => x.ticker === ticker);
  const d = await getJSON(`data/market/${ticker.replace("^", "_")}.json`);
  $("#vd-name").textContent = tk(a.ticker);
  $("#vd-title").innerHTML = `${esc(a.name)} <span class="mono" style="font-weight:500">${price(a.last)}</span> <span class="mono ${cls(a.ret_1d)}" style="font-size:13px">${sgnPct(a.ret_1d, 2)}</span>`;
  const big = Math.abs(a.sigma_move ?? 0) >= 2;
  const r1 = a.range_month_1s || [], r2 = a.range_month_2s || [];
  const rvDay = a.rv == null ? null : a.rv / SQ252;
  const lv = level(a.rv_pct_1y)[1];
  const vsNormal = a.rv == null || a.rv_mean == null ? "" : a.rv > a.rv_high ? "above normal range" : a.rv < a.rv_low ? "below normal range" : `${Math.round((a.rv / a.rv_mean - 1) * 100) >= 0 ? "+" : "−"}${Math.abs(Math.round((a.rv / a.rv_mean - 1) * 100))}% vs 1y avg`;
  $("#vd-stats").innerHTML = `
    ${stat("Today", xNormal(a.sigma_move), big ? "a big day: beyond 2× normal" : "an ordinary day", { klass: big ? "hot" : "" })}
    ${stat("Normal move", pm(a.sigma_day, 2), `per day · week ${pm(a.sigma_week, 1)} · month ${pm(a.sigma_month, 1)}`)}
    ${stat("Next month, 68%", r1.length ? `${price(r1[0])}–${price(r1[1])}` : "–", r2.length ? `95%: ${price(r2[0])}–${price(r2[1])}` : "")}
    ${stat("Volatility level", lv, `${pm(rvDay, 2)}/day · ${vsNormal} · ${pct(a.rv, 0)} p.a.`, { meter: a.rv_pct_1y, meterColor: volColor(a.rv_pct_1y) })}
    ${stat("Big days · 1y", `${a.two_sigma_days_1y ?? "–"}`, `vs ~${a.two_sigma_days_expected ?? "–"} expected${(a.two_sigma_days_1y ?? 0) > 1.5 * (a.two_sigma_days_expected ?? 99) ? " · fat tails" : ""}`)}`;

  const s = d.series;
  const n = Math.min(state.days, s.dates.length), st = s.dates.length - n;
  const cut = (arr) => arr.slice(st);
  const fut = d.cone.dates.length;
  const pad = (arr) => [...arr, ...Array(fut).fill(null)];
  const lead = (arr) => [...Array(n - 1).fill(null), cut(s.close).at(-1), ...arr];
  const daily = (arr) => arr.map((v) => (v == null ? null : v / SQ252));
  const accent = cssVar("--accent"), orange = cssVar("--hot");
  lineChart($("#vd-price"), {
    dates: [...cut(s.dates), ...d.cone.dates], height: 300, yFormat: price, legend: false,
    ranges: [
      { name: "±2σ band", upper: pad(cut(s.up2)), lower: pad(cut(s.lo2)), color: accent, opacity: 0.07 },
      { name: "±1σ band", upper: pad(cut(s.up1)), lower: pad(cut(s.lo1)), color: accent, opacity: 0.11 },
      { name: "95% next month", upper: lead(d.cone.up2), lower: lead(d.cone.lo2), color: orange, opacity: 0.10 },
      { name: "68% next month", upper: lead(d.cone.up1), lower: lead(d.cone.lo1), color: orange, opacity: 0.16 },
    ],
    series: [
      { name: a.name, values: pad(cut(s.close)), color: cssVar("--ink"), width: 1.75 },
      { name: "20-day avg", values: pad(cut(s.mid)), color: accent, width: 1, dash: "3 4" },
    ],
  });
  lineChart($("#vd-moves"), {
    dates: cut(s.dates), height: 180, legend: false, yFormat: (v) => `${v.toFixed(0)}×`,
    bands: [{ y: 2, label: "+2×" }, { y: -2, label: "−2×" }],
    series: [{ name: "vs normal", values: cut(s.move), bars: true, color: cssVar("--axis"), colorFn: (v) => (Math.abs(v) >= 2 ? orange : cssVar("--axis")) }],
  });
  lineChart($("#vd-rv"), {
    dates: cut(s.dates), height: 180, legend: false, yFormat: (v) => pct(v, 1), yMin: 0,
    ranges: [{ name: "Normal range", upper: daily(cut(s.rv_high)), lower: daily(cut(s.rv_low)), color: accent, opacity: 0.13 }],
    series: [
      { name: "Normal day", values: daily(cut(s.rv)), color: accent },
      { name: "1y avg", values: daily(cut(s.rv_mean)), color: cssVar("--ink-3"), width: 1, dash: "3 4" },
    ],
  });
  cone(d.vol_cone);
}

function cone(c) {
  if (!c?.length) { $("#vd-cone").innerHTML = ""; return; }
  const dd = (v) => v / SQ252;
  const max = Math.max(...c.map((x) => Math.max(x.max, x.current))) * 1.05;
  const pos = (v) => `${(v / max) * 100}%`;
  $("#vd-cone").innerHTML = `<p class="faint" style="font-size:12px;margin:0 0 8px">Normal daily move measured over different windows, past 5 years. Line = min–max, box = middle half, tick = median, dot = now.</p><div class="rows">${c.map((x) => `
    <div class="row" style="grid-template-columns:44px minmax(0,1fr) 60px">
      <span class="sym">${x.window}d</span>
      <span class="cone"><span class="c-range" style="left:${pos(x.min)};width:calc(${pos(x.max)} - ${pos(x.min)})"></span><span class="c-iqr" style="left:${pos(x.p25)};width:calc(${pos(x.p75)} - ${pos(x.p25)})"></span><span class="c-med" style="left:${pos(x.median)}"></span><span class="rb-dot ${x.current > x.p75 ? "above" : x.current < x.p25 ? "below" : "inside"}" style="left:${pos(x.current)}"></span></span>
      <span class="r">${pm(dd(x.current), 2)}<small>${Math.round(x.percentile * 100)}th pct</small></span></div>`).join("")}</div>`;
}
