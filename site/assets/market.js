// Market (home): Overview · Rotation · Volatility. Details live behind tabs and (i) toggles.
import { lineChart, rotationChart, cssVar, fmtDate } from "./charts.js";
import { $, $$, getJSON, pct, sgnPct, num, sgn, cls, esc, price, stat, head, bindInfo, seg, bindSeg, spark, heatStyle, zbar } from "./util.js";

const state = { days: 252, group: "All", window: "1d", asset: null };
const PULSE = ["SPY", "QQQ", "IWM", "^VIX", "TLT", "GLD"];
const TABS = [["overview", "Overview"], ["rotation", "Rotation"], ["vol", "Volatility"]];
const QCOLOR = () => ({ Leading: cssVar("--up"), Weakening: cssVar("--s4"), Lagging: cssVar("--down"), Improving: cssVar("--s1") });
const ICON = {
  rotation: '<path d="M4 12a8 8 0 0 1 14-5.3M20 12a8 8 0 0 1-14 5.3"/><path d="M18 3v4h-4M6 21v-4h4"/>',
  spread: '<path d="M4 18l6-6 4 3 6-8"/>',
  vol: '<path d="M3 12h3l3-7 4 14 3-7h5"/>',
  corr: '<circle cx="8" cy="12" r="5"/><circle cx="16" cy="12" r="5"/>',
  volume: '<path d="M6 20V10M12 20V4M18 20v-7"/>',
};
const icon = (k) => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${ICON[k] || ICON.spread}</svg>`;

function regimeOf(p) {
  if (p == null) return ["normal", "–"];
  if (p < 0.25) return ["calm", "Calm"];
  if (p < 0.65) return ["normal", "Normal"];
  if (p < 0.85) return ["elevated", "Elevated"];
  return ["stress", "Stressed"];
}

export async function marketView(view, sub = "overview", arg = null) {
  let m;
  try { m = await getJSON("data/market.json"); }
  catch (e) { view.innerHTML = `<div class="empty">No market data in this build yet.</div>`; return; }
  if (!TABS.some(([k]) => k === sub)) sub = "overview";
  const intra = m.intraday;
  const fresh = intra ? `${intra.last_bar} ET` : fmtDate(m.asof);
  $("#status").innerHTML = `${m.synthetic ? '<span class="pill-warn">Synthetic</span>' : ""}<span class="live-dot ${intra ? "" : "stale"}"></span><span>${intra ? fmtDate(intra.session).replace(/ \d{4}$/, "") + " · " + fresh : fresh}</span>`;
  const [rk, rl] = regimeOf(m.regime.bench_rv_pct_1y);

  view.innerHTML = `
    ${m.synthetic ? `<div class="banner"><b>Synthetic data</b> · offline test build</div>` : ""}
    <div class="page-head"><div><div class="eyebrow">${fmtDate(m.asof)}</div><h1>Market</h1></div><span class="badge ${rk}" title="S&P 500 realized-volatility regime">${rl} volatility</span></div>
    <div class="subnav">${seg("mk-tabs", TABS, sub)}</div>
    <div id="mk-body"></div>`;
  bindSeg("mk-tabs", (k) => { location.hash = k === "overview" ? "#/" : `#/m/${k}`; });
  const body = $("#mk-body");
  if (sub === "overview") overview(body, m);
  else if (sub === "rotation") rotation(body, m);
  else volatility(body, m, arg || state.asset || m.benchmark);
  bindInfo(body);
}

const ord = (p) => (p == null ? "–" : `${Math.round(p * 100)}th pct`);
const volColor = (p) => (p == null ? cssVar("--accent") : p > 0.85 ? cssVar("--down") : p > 0.65 ? cssVar("--warn") : cssVar("--accent"));
const sigma = (v) => (v == null ? "–" : Math.abs(v) >= 2 ? `<span class="sig">${sgn(v)}σ</span>` : `${sgn(v)}σ`);
const volHref = (t) => `#/m/vol/${encodeURIComponent(t)}`;

// ------------------------------------------------------------------ overview
function overview(root, m) {
  const by = Object.fromEntries(m.assets.map((a) => [a.ticker, a]));
  const r = m.regime;
  const unusual = [...m.assets].filter((a) => a.sigma_move != null)
    .sort((a, b) => Math.abs(b.sigma_move) - Math.abs(a.sigma_move)).slice(0, 6);
  root.innerHTML = `
    <div class="pulse">${PULSE.filter((t) => by[t]).map((t) => tickCard(by[t])).join("")}</div>
    <div class="stats mt">
      ${stat("S&P vol", pct(r.bench_rv, 0), `${ord(r.bench_rv_pct_1y)} of past year`, { meter: r.bench_rv_pct_1y, meterColor: volColor(r.bench_rv_pct_1y) })}
      ${r.vix != null ? stat("VIX", num(r.vix, 1), r.vix_term > 1 ? "curve inverted · stress" : "curve normal", { meter: r.vix_pct_1y, meterColor: volColor(r.vix_pct_1y), klass: r.vix_term > 1 ? "down" : "" }) : ""}
      ${stat("Correlation", num(r.avg_corr), `${ord(r.avg_corr_pct_1y)} · sectors 60d`, { meter: r.avg_corr_pct_1y })}
      ${stat("Breadth", pct(r.breadth_50, 0), `above 50d · ${pct(r.breadth_200, 0)} above 200d`, { meter: r.breadth_50, meterColor: cssVar("--up") })}
    </div>
    <div class="split mt">
      <div class="card">${head("Signals", { meta: `${m.notes.length}`, info: "Generated only when a statistic crosses a threshold: sector flows, unusual spread moves (|z| ≥ 1.5), VIX curve inversion, extreme correlation, heavy volume for the time of day." })}
        ${m.notes.length ? `<div class="signals">${m.notes.map((n) => `<div class="signal"><span class="ico">${icon(n.kind)}</span><div style="min-width:0"><div class="t">${esc(n.title)}</div><div class="d">${esc(n.detail)}</div></div></div>`).join("")}</div>` : `<div class="empty">Quiet tape. Nothing unusual.</div>`}
      </div>
      <div class="card">${head("Sectors vs S&P", { right: seg("ov-win", [["1d", "1D"], ["5d", "5D"], ["20d", "20D"]], state.window, true), info: "Tile colour = sector return minus S&P 500 return. Small number = change in the sector's share of traded dollar volume vs its 20-day average: where trading activity is moving." })}
        <div class="tiles" id="ov-tiles"></div>
      </div>
    </div>
    <div class="card mt">${head("Biggest moves vs normal", { meta: "σ · EWMA", info: "Today's return divided by yesterday's expected daily volatility. Beyond ±2σ is unusual: a normal distribution puts ~4.6% of days there. Tap a row for bands and history." })}
      <div class="rows">${unusual.map((a) => `<a class="row link" href="${volHref(a.ticker)}" style="grid-template-columns:minmax(0,1fr) 72px 72px">
        <div style="min-width:0"><div class="sym">${esc(a.ticker.replace("^", ""))}</div><div class="nm">${esc(a.name)}</div></div>
        <div class="r">${sigma(a.sigma_move)}</div>
        <div class="r ${cls(a.ret_1d)}">${sgnPct(a.ret_1d, 2)}</div></a>`).join("")}</div>
    </div>`;
  const drawTiles = () => {
    const key = { "1d": "rel_1d", "5d": "rel_5d", "20d": "rel_20d" }[state.window];
    const scale = { "1d": 0.015, "5d": 0.035, "20d": 0.07 }[state.window];
    $("#ov-tiles").innerHTML = [...m.sectors].sort((a, b) => (b[key] ?? 0) - (a[key] ?? 0)).map((s) => `
      <a class="tile" href="${volHref(s.ticker)}" style="${heatStyle(s[key], scale)}">
        <div style="min-width:0"><div class="sym">${s.ticker}</div><div class="nm">${esc(s.name)}</div></div>
        <div><div class="v">${sgnPct(s[key], 2)}</div><div class="flow">${s.shift == null ? "" : `vol ${s.shift > 0 ? "+" : "−"}${Math.abs(s.shift * 100).toFixed(1)}pp`}</div></div></a>`).join("");
  };
  drawTiles();
  bindSeg("ov-win", (k) => { state.window = k; drawTiles(); });
}

function tickCard(a) {
  const c = (a.ret_1d ?? 0) >= 0 ? cssVar("--up") : cssVar("--down");
  return `<a class="tick-card" href="${volHref(a.ticker)}">
    <div class="t-top"><span class="sym">${esc(a.ticker.replace("^", ""))}</span>${Math.abs(a.sigma_move ?? 0) >= 2 ? `<span class="sig">${sgn(a.sigma_move)}σ</span>` : `<span class="chg ${cls(a.ret_1d)}">${sgnPct(a.ret_1d, 2)}</span>`}</div>
    <div class="nm">${esc(a.name)}</div>
    <div class="px">${price(a.last)}</div>
    ${spark(a.spark || [], c, 26)}</a>`;
}

// ------------------------------------------------------------------ rotation
function rotation(root, m) {
  const qc = QCOLOR();
  const intra = m.intraday;
  const sectors = [...m.sectors].sort((a, b) => b.score - a.score);
  const cols = "minmax(0,1fr) 70px 62px 50px";
  root.innerHTML = `
    <div class="split-wide">
      <div class="card">${head("Rotation map", { meta: "vs SPY · 8w", info: "RRG-style map. x: is the sector's relative strength vs the S&P 500 trending up (right) or down (left)? y: is that trend accelerating (up) or fading (down)? Sectors typically move clockwise: Improving → Leading → Weakening → Lagging." })}<div id="rt-map"></div></div>
      <div class="card">${head("Flows", { meta: "ranked", info: "Ranked by relative return plus change in share of sector dollar volume (pp vs 20-day average). RVOL = volume vs normal; intraday it is compared with the same time of day. Dot colour = rotation quadrant." })}
        <div class="rows-head" style="grid-template-columns:${cols}"><span>Sector</span><span class="r">vs SPY</span><span class="r">Share</span><span class="r">RVOL</span></div>
        <div class="rows">${sectors.map((s) => `<a class="row link" href="${volHref(s.ticker)}" style="grid-template-columns:${cols}">
          <div class="title-row"><span class="dot" style="background:${qc[s.quadrant] || cssVar("--ink-3")}"></span><div style="min-width:0"><div class="sym">${s.ticker}</div><div class="nm">${esc(s.name)}</div></div></div>
          <div class="r ${cls(s.rel_1d)}">${sgnPct(s.rel_1d, 2)}<small>5D ${sgnPct(s.rel_5d)}</small></div>
          <div class="r ${cls(s.shift)}">${s.shift == null ? "–" : `${sgn(s.shift * 100)}pp`}</div>
          <div class="r ${(s.tod_rvol ?? s.rvol) >= 1.5 ? "hot" : ""}">${num(s.tod_rvol ?? s.rvol, 1)}×</div></a>`).join("")}</div>
      </div>
    </div>
    <div class="card mt">${head("Intraday vs S&P 500", { meta: intra ? `${intra.last_bar} ET` : "", info: "Each sector's return since the prior close minus the S&P 500's, for today's three leaders and three laggards. Refreshed hourly during US trading hours." })}<div id="rt-intra"></div></div>
    <div class="card mt">${head("Risk appetite", { meta: "5D · z vs 1y", info: "Long-short spreads. The z-score compares the spread's 5-day move with its distribution over the past year; beyond ±2 is unusual." })}
      <div class="rows">${m.spreads.map((s) => `<div class="row" style="grid-template-columns:minmax(0,1fr) 64px 64px 36px">
        <div style="min-width:0"><div>${esc(s.name)}</div><div class="nm mono">${s.long.length > 3 ? "cyclicals" : s.long.join("+")} / ${s.short.length > 3 ? "defensives" : s.short.join("+")}</div></div>
        <div class="r ${cls(s.d5)}">${sgnPct(s.d5)}<small>1D ${sgnPct(s.d1)}</small></div>
        ${zbar(s.z5)}
        <div class="r ${Math.abs(s.z5 ?? 0) >= 2 ? "hot" : ""}">${sgn(s.z5)}</div></div>`).join("")}</div>
    </div>`;
  rotationChart($("#rt-map"), {
    height: 400, colors: qc,
    points: m.rotation.map((p) => ({ ...p, label: p.ticker, name: m.sectors.find((s) => s.ticker === p.ticker)?.name, color: qc[p.quadrant] })),
  });
  if (intra) {
    const pick = [...intra.leaders, ...intra.laggards];
    lineChart($("#rt-intra"), {
      dates: intra.times, timeAxis: true, height: 240, zeroLine: true, endLabels: true, yFormat: (v) => sgnPct(v, 2),
      series: pick.map((t, i) => ({ name: t, values: intra.rel[t], color: cssVar(`--s${i + 1}`) })),
    });
  } else $("#rt-intra").innerHTML = `<div class="empty">No intraday bars in this build.</div>`;
}

// ------------------------------------------------------------------ volatility
function volatility(root, m, ticker) {
  if (!m.assets.some((a) => a.ticker === ticker)) ticker = m.benchmark;
  state.asset = ticker;
  const cols = "minmax(0,1fr) 58px minmax(64px,1.1fr) 48px";
  root.innerHTML = `
    <div class="card" id="vd">
      <div class="card-head" style="align-items:flex-start"><div style="min-width:0"><div class="eyebrow" id="vd-name"></div><h2 style="font-size:18px;letter-spacing:-.02em;margin-top:2px" id="vd-title"></h2></div>${seg("vd-days", [[126, "6M"], [252, "1Y"], [504, "2Y"]], state.days, true)}</div>
      <div class="stats" id="vd-stats"></div>
      <div class="mt">${headInline("Price · σ bands · 21d cone", "Blue bands: 20-day mean ±1σ and ±2σ of price (Bollinger). Orange cone: the range price would stay within with 68% (1σ) and 95% (2σ) probability over the next 21 trading days, from today's EWMA volatility, if returns were normal.")}<div id="vd-price"></div></div>
      <div class="split mt">
        <div>${headInline("Daily move in σ", "Each bar is the day's return in units of the previous day's EWMA volatility. Orange = beyond ±2σ.")}<div id="vd-moves"></div></div>
        <div>${headInline("Volatility vs normal", "20-day realized volatility (line) against its 1-year mean (dashed) ± 2 standard deviations (band). Outside the band = an unusual volatility regime.")}<div id="vd-rv"></div></div>
      </div>
      <details class="more mt"><summary>Volatility cone</summary><div id="vd-cone"></div></details>
    </div>
    <div class="card mt">
      ${head("All assets", { info: "Bar = normal range of 20-day realized volatility (1-year mean ± 2 SD), tick = mean, dot = now (orange above, blue below). Move = today's return in σ. Vol = realized vol and its 1-year percentile." })}
      <div style="margin:-2px 0 10px">${seg("vm-group", [["All", "All"], ...m.groups.map((g) => [g, g])], state.group, true)}</div>
      <div class="rows-head" style="grid-template-columns:${cols}"><span>Asset</span><span class="r">Move</span><span>Vol range</span><span class="r">Vol</span></div>
      <div class="rows" id="vm-rows"></div>
    </div>`;
  bindSeg("vd-days", (k) => { state.days = +k; detail(m, state.asset); });
  bindSeg("vm-group", (k) => { state.group = k; rowsList(m, cols); });
  rowsList(m, cols);
  detail(m, ticker);
}

let hid = 0;
function headInline(title, info) {
  const id = `hi-${++hid}`;
  return `<div class="title-row" style="margin-bottom:8px"><h2>${title}</h2><button class="info-btn" data-info="${id}" aria-label="Explain">i</button></div><div class="info" id="${id}">${info}</div>`;
}

function rowsList(m, cols) {
  const rows = m.assets.filter((a) => state.group === "All" || a.group === state.group);
  $("#vm-rows").innerHTML = rows.map((a) => `<div class="row link ${a.ticker === state.asset ? "sel" : ""}" data-a="${esc(a.ticker)}" style="grid-template-columns:${cols}">
    <div style="min-width:0"><div class="sym">${esc(a.ticker.replace("^", ""))}</div><div class="nm">${esc(a.name)}</div></div>
    <div class="r">${sigma(a.sigma_move)}</div>
    ${rangeBar(a)}
    <div class="r">${pct(a.rv, 0)}<small>${a.rv_pct_1y == null ? "" : Math.round(a.rv_pct_1y * 100) + "p"}</small></div></div>`).join("");
  $$("#vm-rows .row").forEach((r) => (r.onclick = () => {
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
  $$("#vm-rows .row").forEach((r) => r.classList.toggle("sel", r.dataset.a === ticker));
  const a = m.assets.find((x) => x.ticker === ticker);
  const d = await getJSON(`data/market/${ticker.replace("^", "_")}.json`);
  $("#vd-name").textContent = a.name;
  $("#vd-title").innerHTML = `${esc(a.ticker.replace("^", ""))} <span class="mono" style="font-weight:500">${price(a.last)}</span> <span class="mono ${cls(a.ret_1d)}" style="font-size:13px">${sgnPct(a.ret_1d, 2)}</span>`;
  const daily = a.ewma_vol == null ? null : a.ewma_vol / Math.sqrt(252);
  const rvState = a.rv == null ? "" : a.rv > a.rv_high ? "above normal" : a.rv < a.rv_low ? "below normal" : "normal";
  $("#vd-stats").innerHTML = `
    ${stat("Today", a.sigma_move == null ? "–" : `${sgn(a.sigma_move, 2)}σ`, Math.abs(a.sigma_move ?? 0) >= 2 ? "outside 2σ" : "inside 2σ", { klass: Math.abs(a.sigma_move ?? 0) >= 2 ? "hot" : "" })}
    ${stat("Exp. range", daily == null ? "–" : `±${(daily * 100).toFixed(2)}%`, daily == null ? "" : `1σ/day · 2σ ±${(2 * daily * 100).toFixed(1)}%`)}
    ${stat("Realized vol", pct(a.rv, 1), `${rvState} · z ${sgn(a.rv_z)}`, { meter: a.rv_pct_1y, meterColor: volColor(a.rv_pct_1y) })}
    ${stat("2<span style=\"text-transform:none\">σ</span> days · 1y", `${a.two_sigma_days_1y}`, `${pct(a.two_sigma_rate_1y, 1)} vs 4.6%`)}`;

  const s = d.series;
  const n = Math.min(state.days, s.dates.length), st = s.dates.length - n;
  const cut = (arr) => arr.slice(st);
  const fut = d.cone.dates.length;
  const pad = (arr) => [...arr, ...Array(fut).fill(null)];
  const lead = (arr) => [...Array(n - 1).fill(null), cut(s.close).at(-1), ...arr];
  const accent = cssVar("--accent"), orange = cssVar("--hot");
  lineChart($("#vd-price"), {
    dates: [...cut(s.dates), ...d.cone.dates], height: 300, yFormat: price, legend: false,
    ranges: [
      { name: "±2σ band", upper: pad(cut(s.up2)), lower: pad(cut(s.lo2)), color: accent, opacity: 0.07 },
      { name: "±1σ band", upper: pad(cut(s.up1)), lower: pad(cut(s.lo1)), color: accent, opacity: 0.11 },
      { name: "2σ cone", upper: lead(d.cone.up2), lower: lead(d.cone.lo2), color: orange, opacity: 0.10 },
      { name: "1σ cone", upper: lead(d.cone.up1), lower: lead(d.cone.lo1), color: orange, opacity: 0.16 },
    ],
    series: [
      { name: a.ticker.replace("^", ""), values: pad(cut(s.close)), color: cssVar("--ink"), width: 1.75 },
      { name: "20d mean", values: pad(cut(s.mid)), color: accent, width: 1, dash: "3 4" },
    ],
  });
  lineChart($("#vd-moves"), {
    dates: cut(s.dates), height: 180, legend: false, yFormat: (v) => `${v.toFixed(0)}σ`,
    bands: [{ y: 2, label: "+2" }, { y: -2, label: "−2" }],
    series: [{ name: "Move", values: cut(s.move), bars: true, color: cssVar("--axis"), colorFn: (v) => (Math.abs(v) >= 2 ? orange : cssVar("--axis")) }],
  });
  lineChart($("#vd-rv"), {
    dates: cut(s.dates), height: 180, legend: false, yFormat: (v) => pct(v, 0), yMin: 0,
    ranges: [{ name: "Normal", upper: cut(s.rv_high), lower: cut(s.rv_low), color: accent, opacity: 0.13 }],
    series: [
      { name: "Realized", values: cut(s.rv), color: accent },
      { name: "1y mean", values: cut(s.rv_mean), color: cssVar("--ink-3"), width: 1, dash: "3 4" },
    ],
  });
  cone(d.vol_cone);
}

function cone(c) {
  if (!c?.length) { $("#vd-cone").innerHTML = ""; return; }
  const max = Math.max(...c.map((x) => Math.max(x.max, x.current))) * 1.05;
  const pos = (v) => `${(v / max) * 100}%`;
  $("#vd-cone").innerHTML = `<p class="faint" style="font-size:12px;margin:0 0 8px">Realized vol per horizon, past 5 years: line = min–max, box = middle 50%, tick = median, dot = now.</p><div class="rows">${c.map((x) => `
    <div class="row" style="grid-template-columns:44px minmax(0,1fr) 52px">
      <span class="sym">${x.window}d</span>
      <span class="cone"><span class="c-range" style="left:${pos(x.min)};width:calc(${pos(x.max)} - ${pos(x.min)})"></span><span class="c-iqr" style="left:${pos(x.p25)};width:calc(${pos(x.p75)} - ${pos(x.p25)})"></span><span class="c-med" style="left:${pos(x.median)}"></span><span class="rb-dot ${x.current > x.p75 ? "above" : x.current < x.p25 ? "below" : "inside"}" style="left:${pos(x.current)}"></span></span>
      <span class="r">${pct(x.current, 0)}<small>${Math.round(x.percentile * 100)}p</small></span></div>`).join("")}</div>`;
}
