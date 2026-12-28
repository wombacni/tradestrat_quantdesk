// The Market full view: one asset or yield with every figure of its volatility detail.
import { registerView } from "./router.js";
import { $, $$, esc, cls, pct, sgn, sgnPct, price, level, longDate } from "./util.js";
import {
  loadMarket, loadHistory, findMarket, selectedSentence, sectorSentence, dataMoment,
  pm, fmtLevel, srcLines, srcFlags, srcMark, flagText,
} from "./market-data.js";
import { linkedCharts, rangesChart, movesChart, normalChart, seriesChart, readAt, horizonBars } from "./charts.js";
import { viz, mountViz } from "./viz.js";
import { tickerHtml } from "./tickers.js";
import { failed } from "./tiles.js";
import { reveal } from "./reveal.js";

const RANGE_INFO = "Grey bands: 20-day average ±1σ and ±2σ (Bollinger). Shaded cone to the right: where price should stay over the next month with 68% (inner) and 95% (outer) probability, based on today's volatility.";
const MOVES_INFO = "Each bar is that day's move divided by the normal daily move at the time. Blue bars are beyond 2× normal: about 1 day in 20 if markets behaved normally.";
const NORMAL_INFO = "Typical daily move (20-day realized volatility, shown per day) against its 1-year average (dashed) and normal range of ±2 standard deviations (band). Above the band = unusually turbulent.";
const CONE_INFO = "Normal daily move measured over different windows, past 5 years. Line = min–max, box = middle half, tick = median, dot = now.";
const MEASURE_INFO = "The 1-day move divided by the normal daily move for this market. 1× is an ordinary day; beyond 2× normal is unusual: about 1 day in 20 if markets behaved normally.";
const NO_HISTORY = "No price history in this build.";
const RANGES = [[126, "6M"], [252, "1Y"], [504, "2Y"]];
const PERIODS = [["1d", "1 day"], ["5d", "1 week"], ["20d", "1 month"], ["ytd", "This year"]];
const REL = [["1d", "1 day", "rel_1d"], ["5d", "5 days", "rel_5d"], ["20d", "20 days", "rel_20d"]];
const SQ252 = Math.sqrt(252);

let days = 0; // the chosen range, kept while the page is open

// ------------------------------------------------------------------ small pieces
const px = (v) => (v == null ? "–" : Math.abs(v) >= 10 ? fmtLevel(v) : price(v));
const span = (lo, hi, fmt) => (lo == null || hi == null ? "–" : `${fmt(lo)}–${fmt(hi)}`);
const times = (v) => (v == null ? "–" : `${Math.abs(v).toFixed(1)}×`);
const yieldPct = (v) => (v == null ? "–" : `${v.toFixed(2)}%`);
const info = (text, title) =>
  `<button type="button" class="info-btn" data-tip="${esc(text)}" data-tip-title="${esc(title)}" aria-label="${esc(`Explain ${title}`)}">i</button>`;
const head = (title, text, right = "") =>
  `<div class="mv-h"><h3>${title}</h3>${text ? info(text, title) : ""}${right}</div>`;
const cell = (label, value, sub = "", klass = "") =>
  `<div class="cell${klass ? ` ${klass}` : ""}"><small>${label}</small><b>${value}</b>${sub ? `<span class="mv-sub">${sub}</span>` : ""}</div>`;
const readCell = (id, key, label) =>
  `<div class="cell mv-read"><small><i class="mv-key k-${key}" aria-hidden="true"></i><span data-l="${id}">${label}</span></small><b data-v="${id}">–</b></div>`;

/** Low and high of the values shown; empty when there are none. */
function extremes(values) {
  const v = (values || []).filter((x) => Number.isFinite(x));
  return v.length ? [Math.min(...v), Math.max(...v)] : null;
}

// ------------------------------------------------------------------ head, hero, sentence
export function headTags(m, item) {
  const code = item.kind === "yield" ? item.sub : item.ticker.replace("^", "");
  return [code ? `<span class="tag">${item.ticker ? tickerHtml(item.ticker, { label: code }) : esc(code)}</span>` : "", m.synthetic ? '<span class="synth">Synthetic data</span>' : ""].filter(Boolean);
}

function heroHtml(item) {
  const big = item.x != null && item.x >= 2;
  const lines = srcLines(item.src);
  const flags = srcFlags(item.src);
  const t = item.t;
  const when = t.label ? `<span>${t.live ? '<i class="dot mv-live" aria-hidden="true"></i>' : ""}${esc(t.label)}</span>` : "";
  const source = lines.length
    ? `<button type="button" class="mv-link q" data-info="mv-src" data-info-title="Source">Source</button><div class="info" id="mv-src">${lines.map((l) => `<p>${esc(l)}</p>`).join("")}</div>`
    : "";
  return `<div class="mv-id">
    <div class="hero"><span class="p mono">${item.kind === "yield" ? esc(item.last) : px(item.a.last)}</span><span class="d mono ${cls(item.d1)}">${item.d1Text}</span>
      <button type="button" class="mv-x${big ? " note" : ""}" data-tip="${esc(MEASURE_INFO)}" data-tip-title="A normal day"><span class="q">${times(item.x)} a normal day</span></button></div>
    ${when || source ? `<div class="mv-when">${when}${source}</div>` : ""}
    ${flags.length ? `<p class="flag-note">${srcMark(item.src)} ${esc(flags.map((f) => flagText(item.src, f)).join(" · "))}</p>` : ""}
  </div>`;
}

/** The sentence of the "Selected" panel; for the S&P 500 the volatility headline comes first. */
export function sentence(m, item) {
  const a = item.a;
  const bench = item.kind === "price" && (item.key === m.benchmark || item.key === "^GSPC") && a.sigma_move != null
    ? `S&P 500 volatility is ${level(m.regime?.bench_rv_pct_1y)[1].toLowerCase()}: a typical day is ${pm(a.sigma_day, 1)}. ` : "";
  return `${bench}${selectedSentence(item)}`;
}

// ------------------------------------------------------------------ charts (markup only; filled once the history is there)
const priceBlock = () => `<section class="mv-block mv-price">
  ${head("Expected range", RANGE_INFO, '<span class="mv-r mono" data-v="date"></span>')}
  <div class="mv-reads">${readCell("close", "close", "Close")}${readCell("mid", "dash", "20-day average")}${readCell("s1", "s1", "±1σ")}${readCell("s2", "s2", "±2σ")}</div>
  <div class="mv-plot mv-p1 wait"></div>
  <div class="mv-under"><span data-v="extremes"></span><span><i class="mv-key k-cone" aria-hidden="true"></i>Next-month cone</span></div>
</section>`;
const movesBlock = () => `<section class="mv-block">
  ${head("Against a normal day", MOVES_INFO, '<span class="mv-r">vs normal <b class="mono" data-v="move">–</b></span>')}
  <div class="mv-plot mv-p2 wait"></div>
</section>`;
const normalBlock = () => `<section class="mv-block">
  ${head("Normal daily move", NORMAL_INFO)}
  <div class="mv-legend"><span><i class="mv-key k-close" aria-hidden="true"></i>Normal day <b data-v="rv">–</b></span><span><i class="mv-key k-dash" aria-hidden="true"></i>1y avg <b data-v="mean">–</b></span><span><i class="mv-key k-s1" aria-hidden="true"></i>Normal range <b data-v="range">–</b></span></div>
  <div class="mv-plot mv-p3 wait"></div>
</section>`;

/** The 60 stored days of a yield, or of a price whose history file is missing. */
function sparkBlock(item) {
  const fmt = item.kind === "yield" ? yieldPct : px;
  const e = extremes(item.spark);
  const lowHigh = e ? `Low ${fmt(e[0])} · High ${fmt(e[1])}` : "";
  if (item.spark.length < 2) return "";
  return `<section class="mv-block mv-spark">
  ${head("Last 60 trading days", "", '<b class="mv-r mono" data-v="spark"></b>')}
  <div class="mv-plot mv-p1"></div>
  <div class="mv-under"><span>${lowHigh}</span></div>
</section>`;
}

// ------------------------------------------------------------------ the figures
export function figuresHtml(item) {
  const a = item.a;
  if (item.kind === "yield") {
    return `<section class="mv-block"><h3 class="sr">Figures</h3><div class="cells mv-figs">${cell("A normal day", a.sigma_day == null ? "–" : `±${a.sigma_day.toFixed(1)} bp`, "", "mv-wide")}</div></section>`;
  }
  const big = item.x != null && item.x >= 2;
  const r1 = a.range_month_1s || [], r2 = a.range_month_2s || [];
  const rvDay = a.rv == null ? null : a.rv / SQ252;
  let vsNormal = "";
  if (a.rv != null && a.rv_mean != null) {
    const diff = Math.round((a.rv / a.rv_mean - 1) * 100);
    vsNormal = a.rv > a.rv_high ? "above its normal range" : a.rv < a.rv_low ? "below its normal range" : `${diff >= 0 ? "+" : "−"}${Math.abs(diff)}% vs 1-year average`;
  }
  const lastSub = [item.t.label, item.x == null ? "" : big ? "beyond 2× a normal day" : "an ordinary day"].filter(Boolean).join(" · ");
  const levelSub = [`${pm(rvDay, 2)} a day`, vsNormal, `${pct(a.rv, 0)} a year`].filter(Boolean).join(" · ");
  const fat = (a.two_sigma_days_1y ?? 0) > 1.5 * (a.two_sigma_days_expected ?? 99);
  return `<section class="mv-block"><h3 class="sr">Figures</h3><div class="cells mv-figs">
    ${cell("Last move", `<span${big ? ' class="note"' : ""}>${times(a.sigma_move)}</span>`, esc(lastSub))}
    ${cell("A normal day", pm(a.sigma_day, 2), `week ${pm(a.sigma_week, 1)} · month ${pm(a.sigma_month, 1)}`)}
    ${cell("Next month, 68% likely", span(r1[0], r1[1], px), r2.length ? `95% likely: ${span(r2[0], r2[1], px)}` : "", "mv-wide")}
    ${cell("Volatility level", level(a.rv_pct_1y)[1], levelSub)}
    ${cell("Big days in a year", `${a.two_sigma_days_1y ?? "–"}`, `about ${a.two_sigma_days_expected ?? "–"} expected${fat ? " · fat tails" : ""}`)}
  </div></section>`;
}

export function changesHtml(item) {
  return `<section class="mv-block">${head("Changes", "")}<div class="mv-four">${PERIODS.map(([k, label]) =>
    cell(label, `<span class="${cls(item.chg[k])}">${item.chgText(k)}</span>`)).join("")}</div></section>`;
}

export function horizonHtml(cone) {
  if (!cone?.length) return "";
  const max = Math.max(...cone.flatMap((c) => [c.max, c.current]).filter((v) => Number.isFinite(v)), 0) * 1.05 || 1;
  return `${head("Volatility by horizon", CONE_INFO)}<div class="mv-rows">${cone.map((c) => {
    // the dot says where "now" sits: above the middle half, inside it or below
    const where = c.current > c.p75 ? "above" : c.current < c.p25 ? "below" : "inside";
    return `<div class="mv-hz ${where}"><span class="mono">${c.window}d</span>${viz((w, h) => horizonBars(w, h, [c], { max }), "mv-bar")}<span class="mono mv-n">${pm(c.current == null ? null : c.current / SQ252, 2)}</span><span class="mv-n sec">${c.percentile == null ? "–" : `${Math.round(c.percentile * 100)}th pct`}</span></div>`;
  }).join("")}</div>`;
}

export function sectorHtml(m, item) {
  const s = (m.sectors || []).find((x) => x.ticker === item.key);
  if (!s) return "";
  const rel = REL.map(([k, label, field]) =>
    `<button type="button" class="cell" data-rel="${k}" aria-pressed="${k === "1d"}"><small>${label}</small><b class="${cls(s[field])}">${sgnPct(s[field], 2)}</b></button>`).join("");
  return `<section class="mv-block">${head("Against the S&amp;P 500", "")}
    <div class="mv-three">${rel}</div>
    <div class="cells">${cell("Share of volume", s.shift == null ? "–" : `${sgn(s.shift * 100, 1)} pp`, "against its 20-day average")}${cell("Phase", esc(s.quadrant || "–"), "on the rotation map")}</div>
    <p class="mv-text" data-v="sector" aria-live="polite">${esc(sectorSentence(m, item.key, "1d"))}</p>
  </section>`;
}

/** The whole view as html, without anything that needs the history file. */
export function viewHtml(m, item) {
  const yld = item.kind === "yield";
  const stamp = dataMoment(m);
  const range = yld ? "" : `<div class="seg mv-range" role="group" aria-label="Range">${RANGES.map(([n, label]) =>
    `<button type="button" data-days="${n}" aria-pressed="${n === days}"><span>${label}</span></button>`).join("")}</div>`;
  return `<div class="mv-top">${heroHtml(item)}<p class="mv-say">${esc(sentence(m, item))}</p>${range}</div>
  <div class="mv-cols">
    <div class="col mv-main">${yld ? sparkBlock(item) : priceBlock() + movesBlock() + normalBlock()}</div>
    <div class="col mv-side">${figuresHtml(item)}${changesHtml(item)}${yld ? "" : `<section class="mv-block mv-horizon wait"></section>`}${sectorHtml(m, item)}</div>
  </div>
  <p class="mv-foot">Updated ${esc(stamp.text)}${m.synthetic ? ' <span class="synth">Synthetic data</span>' : ""}</p>`;
}

// ------------------------------------------------------------------ behaviour
const put = (el, id, value) => {
  const n = $(`[data-v="${id}"]`, el);
  if (n) n.textContent = value;
};

/** The three linked charts, their readouts and the range switch. */
function drawHistory(el, item, hist, signal) {
  const series = hist.series;
  const len = series.dates.length;
  const isSector = item.a.group === "Sectors";

  const readout = (i) => {
    const latest = Math.min(days, len) - 1;
    const r = readAt(hist, days, i ?? latest);
    if (!r) return;
    const ahead = r.future;
    // at rest the heading says how far the closes go; under the finger, which day is read
    const day = r.date ? longDate(r.date).replace(/^\S+ /, "") : "";
    put(el, "date", day && i == null ? `daily closes to ${day}` : day);
    put(el, "close", px(r.close));
    put(el, "mid", px(r.mid));
    $('[data-l="s1"]', el).textContent = ahead ? "68% range" : "±1σ";
    $('[data-l="s2"]', el).textContent = ahead ? "95% range" : "±2σ";
    put(el, "s1", span(r.lo1, r.up1, px));
    put(el, "s2", span(r.lo2, r.up2, px));
    const move = $('[data-v="move"]', el);
    move.textContent = r.move == null ? "–" : `${r.move.toFixed(1).replace("-", "−")}×`;
    move.classList.toggle("note", r.move != null && Math.abs(r.move) >= 2);
    put(el, "rv", pct(r.rv, 1));
    put(el, "mean", pct(r.rvMean, 1));
    put(el, "range", span(r.rvLow, r.rvHigh, (v) => pct(v, 1)));
  };
  const extremesLine = () => {
    // the last 90 trading days
    const e = extremes(series.close.slice(-90));
    const what = isSector ? `${item.ticker} fund price · ` : "";
    put(el, "extremes", e ? `${what}90 trading days: Low ${px(e[0])} · High ${px(e[1])}` : "");
  };

  const group = linkedCharts({ onPoint: (i) => readout(i) });
  const label = isSector ? `${item.ticker} fund price` : item.name;
  $$(".wait.mv-plot", el).forEach((n) => n.classList.remove("wait"));
  const charts = [
    rangesChart($(".mv-p1", el), { hist, days, group, signal, label: `${label} with expected ranges` }),
    movesChart($(".mv-p2", el), { hist, days, group, signal, label: `${label}, each day against a normal day` }),
    normalChart($(".mv-p3", el), { hist, days, group, signal, dates: true, label: `${label}, normal daily move over time` }),
  ];
  readout(null);
  extremesLine();

  $(".mv-range", el).addEventListener("click", (e) => {
    const b = e.target.closest("[data-days]");
    if (!b || +b.dataset.days === days) return;
    days = +b.dataset.days;
    $$(".mv-range button", el).forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
    charts.forEach((c) => c.redraw({ days }));
    readout(null);
  }, { signal });
}

function drawSpark(el, item, signal) {
  const box = $(".mv-spark .mv-plot", el);
  if (!box) return;
  const fmt = item.kind === "yield" ? yieldPct : px;
  const show = (i) => put(el, "spark", fmt(item.spark[i ?? item.spark.length - 1]));
  seriesChart(box, { values: item.spark, dates: null, fmt, signal, onPoint: show, label: `${item.name}, last 60 trading days` });
  show(null);
}

function bindSector(el, m, item, signal) {
  const buttons = $$("[data-rel]", el);
  buttons.forEach((b) => b.addEventListener("click", () => {
    buttons.forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
    put(el, "sector", sectorSentence(m, item.key, b.dataset.rel));
    reveal($('[data-v="sector"]', el), { from: b, signal });
  }, { signal }));
}

/** The history file is not in this build: say so, and keep what the figures and the 60 stored days can show. */
function noHistory(el, item, signal) {
  $(".mv-main", el).innerHTML = `<p class="none">${NO_HISTORY}</p>${sparkBlock(item)}`;
  $(".mv-range", el)?.remove();
  $(".mv-horizon", el)?.remove();
  drawSpark(el, item, signal);
}

async function open(el, { key }, ctx) {
  let m;
  try {
    m = await loadMarket();
  } catch (e) {
    console.warn("market", e);
    if (!ctx.signal.aborted) el.innerHTML = failed("No market data in this build yet.");
    return;
  }
  if (ctx.signal.aborted) return;
  const item = findMarket(m, key);
  if (!item) return ctx.missing(`No market called “${key}”.`);
  days ||= matchMedia("(max-width: 759px)").matches ? 126 : 252;
  ctx.setHead({ title: item.name, tags: headTags(m, item) });
  el.innerHTML = viewHtml(m, item);
  bindSector(el, m, item, ctx.signal);
  if (item.kind === "yield") return drawSpark(el, item, ctx.signal);

  const hist = await loadHistory(item.ticker);
  if (ctx.signal.aborted) return;
  if (!hist?.series?.dates?.length) return noHistory(el, item, ctx.signal);
  const horizon = $(".mv-horizon", el);
  horizon.innerHTML = horizonHtml(hist.vol_cone);
  horizon.classList.remove("wait");
  if (!horizon.innerHTML) horizon.remove();
  else mountViz(horizon);
  drawHistory(el, item, hist, ctx.signal);
}

export function initMarketView() {
  registerView({
    match: (parts) => (parts.length === 2 && parts[0] === "markets" && parts[1] !== "hours" ? { key: parts[1] } : null),
    open,
  });
}
