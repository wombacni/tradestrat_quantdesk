// One stock: who it is, its relative line, five time spans and ten risk figures.
import { registerView } from "./router.js";
import { esc, price, clamp, capCls, more } from "./util.js";
import { icon } from "./icons.js";
import { linesChart, legendToggles } from "./charts.js";
import { fullTable, fPrice } from "./full-table.js";
import { tickerHtml } from "./tickers.js";
import {
  HZ, FAR, state, signed, pts, chg, whole, fixed, dir, far, signedTimes, less, loadIndex, loadFile, loadBars, withLines, byTicker, SECTORS_HREF,
  sectorHref, stockHref, synthTag, codeTag, infoButton, seg, bindSeg, hzItems, gauge, noneHtml, closeNote, stockLine, onLists,
  shownSpan, rebase, levels, times2, spanTable, howSized,
} from "./radar-data.js";

const REL_INFO = "The share price divided by the sector fund (solid) and by the S&amp;P 500 fund (dashed), both set to 100 at the start of the span shown. Rising means the stock did better. It compounds day by day, so it can differ from the simple differences in the table.";
const FIVE_INFO = `1D, 1W, 1M, 3M and 1Y are 1, 5, 21, 63 and 252 trading days; returns include dividends. Differences and own moves are in percentage points. ${howSized("its sector (or the market)")} The small bar runs to 4×, with marks at 2×.`;
const RISK_INFO = "<p><b>A normal day</b>: the typical swing from one close to the next over the past month, against the past year. <b>Volatility</b>: where the past month’s swings sit among the past year’s. <b>Beta</b>: how far it usually moves when the market (or sector) moves 1%. <b>Drawdown</b>: distance below the highest close of the past year. <b>Daily range</b>: from the day’s low to its high (an overnight gap counts too), average of 14 days. <b>95% one-day loss</b>: on 19 days in 20 the loss was smaller. <b>Volume</b>: the past week against the 3 months before. <b>Averages</b>: distance to the 50 and 200 day average price, also counted in daily ranges. <b>52-week range</b>: 0% is the low, 100% the high.</p>";
export const NO_LINE = "No price line today: lines are published only for stocks on one of the sector’s lists.";

const NO_BARS = "No daily prices for this stock in this build: they come with the next update of the radar, after the US close.";

/** The price block of a private build: chart, volume and every daily bar. */
export const pricesHtml = (bars, block) => block("rd-i-px", "Price", "Explain these prices", "", `<p>Daily prices as traded, adjusted for later splits${bars ? ` (${esc(bars.source)})` : ""}. The last column of the table also counts dividends as reinvested; returns are calculated with it.</p>`,
  bars ? '<div class="readout" data-v="pxread"></div><div class="rd-plot rd-tall" data-v="px"></div><div class="rd-plot" data-v="vol"></div><div data-v="bars"></div>' : `<p class="sec">${NO_BARS}</p>`);

/** Close with the day's high and low, the volume under it, and the table of all days. */
export function drawPrices(el, bars, signal) {
  const $ = (k) => el.querySelector(`[data-v="${k}"]`);
  if (!bars || !$("px")) return;
  const n = bars.dates.length, vol = (v) => (v == null ? "–" : v.toLocaleString("en-US"));
  const read = (i) => {
    const k = i ?? n - 1;
    $("pxread").innerHTML = [["", shortDate(bars.dates[k])], ["Open", fPrice(bars.o[k])], ["High", fPrice(bars.h[k])], ["Low", fPrice(bars.l[k])], ["Close", fPrice(bars.c[k])], ["Volume", vol(bars.v[k])]]
      .map(([a, b]) => `<span>${a ? `${a} ` : ""}<b>${b}</b></span>`).join("");
  };
  read(null);
  linesChart($("px"), { x: bars.dates, xKind: "date", fmt: fPrice, signal, onRead: read, label: "Daily close with the high and low of the day", series: [
    { name: "Close", values: bars.c, color: "var(--text)", width: 1.6 },
    { name: "High", values: bars.h, color: "var(--faint)", width: 1 }, { name: "Low", values: bars.l, color: "var(--faint)", width: 1 },
  ] });
  linesChart($("vol"), { x: bars.dates, xKind: "date", zero: true, fmt: (v) => `${+(v / 1e6).toPrecision(3)}M`, signal, onRead: read, label: "Shares traded a day, in millions", series: [{ name: "Volume", values: bars.v, color: "var(--sec)", area: true, width: 1 }] });
  const data = bars.dates.map((d, i) => [d, bars.o[i], bars.h[i], bars.l[i], bars.c[i], bars.v[i], bars.a[i]]).reverse();
  fullTable($("bars"), { columns: ["date", "open", "high", "low", "close", "volume", "adjusted"], data }, { signal, label: "prices" });
}

export function fiveHtml(name, row, file, h) {
  const zCell = (z) => {
    if (z == null) return ["sec", "–"];
    const w = (Math.min(Math.abs(z), 4) / 4) * 50;
    return [far(z) ? "note" : "", `${signedTimes(z)}<span class="rd-z" aria-hidden="true"><i class="${far(z) ? "far" : ""}" style="left:${z >= 0 ? 50 : 50 - w}%;width:${w}%"></i></span>`];
  };
  const diff = (base) => (k) => { const d = less(row.ret[k], base?.[k]); return [dir(d), pts(d)]; };
  const own = (v, z) => (v ? [["Own move", (k) => [far(z?.[k]) ? "note" : dir(v[k]), pts(v[k])]]] : []);
  return spanTable([
    ["Stock", (k) => [dir(row.ret[k]), chg(row.ret[k])]],
    ["Sector", (k) => [dir(file.ret[k]), chg(file.ret[k])]],
    ["vs sector", diff(file.ret)],
    ...own(row.own, row.z),
    ["× usual", (k) => zCell(row.z?.[k])],
    ["S&amp;P 500", (k) => [dir(file.mret?.[k]), chg(file.mret?.[k])], "rule"],
    ["vs market", diff(file.mret)],
    ...own(row.ownm, row.zm),
    ["× usual", (k) => zCell(row.zm?.[k])],
  ], h, `${name}, its sector and the S&P 500 over five time spans`);
}

/** Ten figures; a phone shows six until "All figures (10)". */
export function riskHtml(row) {
  const pos = (v) => `${Math.max(0, Math.min(1, v)) * 100}%`;
  const hot = (on) => (on ? " note" : "");
  const list = [
    ["A normal day now", row.vol21 == null ? "–" : `±${(row.vol21 * 100).toFixed(1)}%`, `close to close, past month${row.vol252 == null ? "" : ` · usually ±${(row.vol252 * 100).toFixed(1)}%`}`, { cls: hot(row.vol252 != null && row.vol21 >= FAR * row.vol252) }],
    ["Volatility, past year", row.volp == null ? "–" : whole(row.volp), "percentile of its own past year", { extra: row.volp == null ? "" : gauge(row.volp) }],
    ["Beta to the market", fixed(row.betam), `to the sector ${fixed(row.beta)}`],
    ["Drawdown now", chg(row.dd), `worst of the year ${chg(row.mdd)}`],
    ["Average daily range", row.atr == null ? "–" : `${(row.atr * 100).toFixed(1)}%`, "from the day’s low to its high, average of 14 days"],
    ["95% one-day loss", row.var95 == null ? "–" : `${(row.var95 * 100).toFixed(1)}%`, row.var95 == null ? "" : `on 1 day in 20 it lost more than ${(row.var95 * 100).toFixed(1)}%`],
    ["Relative volume", row.rv == null ? "–" : `${row.rv.toFixed(1)}×`, "past week against usual", { cls: hot(row.rv >= FAR) }],
    ["50-day average", chg(row.d50), row.a50 == null ? "" : `${signed(row.a50)} daily ranges`],
    ["200-day average", chg(row.d200), row.a200 == null ? "" : `${signed(row.a200)} daily ranges`],
    ["52-week range", whole(row.p52), "", { extra: row.p52 == null ? "" : `<span class="rd-range" aria-hidden="true"><i style="left:${pos(row.p52)}"></i></span><span class="rd-ends"><span>low</span><span>high</span></span>` }],
  ];
  return `<div class="rd-risk">${list.map(([k, v, s, o = {}], i) => {
    const cut = capCls(i, 10, 6);
    return `<div class="cell${cut ? ` ${cut}` : ""}" data-grp="rd-risk"><small>${k}</small><b class="${(o.cls || "").trim()}">${v}</b>${s ? `<span class="rd-s">${s}</span>` : ""}${o.extra || ""}</div>`;
  }).join("")}</div><div class="more-wrap">${more("rd-risk", 10, 10, { phone: 6, label: "All figures (10)", less: "Fewer figures" })}</div>`;
}

/** Name, last close, weight, what it does, its tags and the lists it is on. */
export function aboutHtml(name, t, row) {
  return `<div class="rd-about">
    <p class="rd-id"><b>${esc(name)}</b> ${tickerHtml(t, { cls: "rd-tk mono" })}${row.last == null ? "" : ` <span class="sec">last close</span> <span class="mono">$${price(row.last)}</span>`}${row.w == null ? "" : ` <span class="sec">${row.w.toFixed(row.w < 1 ? 2 : 1)}% of the index</span>`}</p>
    ${row.say ? clamp(esc(row.say), { lines: 3, cls: "rd-say" }) : ""}
    ${row.tags?.length ? `<p class="rd-tags">${row.tags.map((x) => `<span class="rd-tag">${esc(x)}</span>`).join("")}</p>` : ""}
    ${row.in?.length ? `<p class="rd-onlists">${esc(onLists(row.in))}</p>` : ""}
  </div>`;
}

/** The readout of the two lines, which is also their legend: drawn once, only its texts change. */
function readHtml(withMarket) {
  const key = (name, ln, k) => `<button type="button" class="rd-leg" data-line="${name}" aria-pressed="true"><i class="rd-ln ${ln}" aria-hidden="true"></i>${name} <b data-v="${k}"></b></button>`;
  return `<div class="readout" data-v="read"><span data-v="date"></span>${key("against sector", "solid", "vsec")}${withMarket ? key("against S&amp;P 500", "dash", "vmkt") : ""}</div>`;
}

export function stockViewHtml(idx, t, name, sec, file, row, bars = null) {
  const h = state.h;
  const block = (id, title, label, right, info, body) => `<section class="rd-block" aria-label="${esc(title)}">
    <div class="rd-h"><h3>${esc(title)}</h3>${infoButton(id, label, title)}${right}</div>
    <div class="info" id="${id}">${info}</div>${body}</section>`;
  return `<p class="say rd-title" data-v="line">${esc(stockLine(idx, name, row, file.ret, h))}</p>
    <div class="rd-meta">${closeNote(idx)}<span class="rd-links"><a class="rd-all" href="${sectorHref(sec.id)}"><span class="rd-long">${esc(sec.name)}</span><span class="rd-short">${esc(sec.short || sec.name)}</span>${icon("arrow", 14)}</a><a class="rd-all" href="${SECTORS_HREF}">All sectors${icon("arrow", 14)}</a></span></div>
    ${aboutHtml(name, t, row)}
    <div class="rd-bar">${seg("rd-hz", hzItems, h, "Time span", "rd-wide")}</div>
    ${block("rd-i-rel", "Relative line", "Explain this chart", '<span class="rd-r" data-v="linemeta"></span>', `<p>${REL_INFO}</p>`,
    row.line ? `${readHtml(!!file.line)}<div class="rd-plot rd-tall" data-v="plot"></div>` : `<p class="sec">${idx.prices ? NO_BARS : NO_LINE}</p>`)}
    ${idx.prices ? pricesHtml(bars, block) : ""}
    <div class="rd-pair">
      ${block("rd-i-five", "Five time spans", "Explain these figures", '<span class="rd-r">differences in points</span>', `<p>${FIVE_INFO}</p>`, `<div data-v="five">${fiveHtml(name, row, file, h)}</div>`)}
      ${block("rd-i-risk", "Risk", "Short definitions", "", RISK_INFO, riskHtml(row))}
    </div>`;
}

const shortDate = (iso) => new Date(`${iso}T12:00:00Z`).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });

/** The two relative lines; `hidden` are the names of the lines the reader switched off. */
function drawLine(el, idx, name, row, file, signal, hidden) {
  const $ = (k) => el.querySelector(`[data-v="${k}"]`);
  const s = shownSpan(state.h, file, idx);
  const vsSec = rebase(s.of(row.line)), vsMkt = rebase(times2(s.of(row.line), s.of(file.line)));
  $("linemeta").textContent = s.words;
  const box = $("plot");
  box.innerHTML = "";
  $("read").hidden = !vsSec;
  if (!vsSec) { box.innerHTML = `<p class="none">No line in this build.</p>`; return null; }
  const end = (v) => v?.filter((x) => x != null).at(-1);
  const read = (i) => {
    const k = i ?? s.dates.length - 1;
    const put = (key, text) => { const n = $(key); if (n) n.textContent = text; };
    const at = (v) => (v?.[k] == null ? "–" : v[k].toFixed(1));
    put("date", shortDate(s.dates[k]));
    put("vsec", at(vsSec));
    put("vmkt", at(vsMkt));
  };
  const chart = linesChart(box, {
    x: s.dates, xKind: "date", base: 100, span: s.span, fmt: levels([...vsSec, ...(vsMkt || [])]), endLabels: true, signal, onRead: read, hidden: new Set(hidden),
    label: `${name} relative line over ${s.words}: against the sector from 100 to ${fixed(end(vsSec), 1)}${vsMkt ? `, against the S&P 500 from 100 to ${fixed(end(vsMkt), 1)}` : ""}.`,
    series: [
      { name: "against sector", short: "vs sector", values: vsSec, color: "var(--text)", width: 1.8 },
      ...(vsMkt ? [{ name: "against S&P 500", short: "vs S&P", values: vsMkt, color: "var(--sec)", dash: "4 4", width: 1.5 }] : []),
    ],
  });
  read(null);
  return chart;
}

async function open(el, { ticker, hz }, ctx) {
  const idx = await loadIndex();
  if (ctx.signal.aborted) return;
  const none = (title, message) => { ctx.setHead({ title, tags: synthTag(idx) }); el.innerHTML = noneHtml(message); };
  if (!idx) return none("Not in this build", "The sector radar is not in this build.");
  const i = idx.at.get(ticker) ?? byTicker(idx, ticker);
  if (i < 0) return none("Unknown stock", ticker ? `No stock called “${ticker}” in the radar.` : "This address names no stock.");
  const t = idx.stocks.t[i], name = idx.stocks.n[i], sec = idx.sectors[idx.stocks.s[i]];
  const [own, bars, fund, bench] = await Promise.all([loadFile(sec.id), ...[t, sec.id, idx.market.etf].map((x) => (idx.prices?.n ? loadBars(x) : null))]);
  if (ctx.signal.aborted) return;
  // with the daily prices every stock has its lines, not only those on a list
  const { file, row } = withLines(own, own?.rows.find((r) => r.t === t), bars, fund, bench);
  if (!row) return none(name, `The details for ${name} are not in this build.`);
  if (HZ.includes(hz)) state.h = HZ.indexOf(hz);

  ctx.setHead({ title: name, tags: [codeTag(t), ...synthTag(idx)] });
  el.innerHTML = stockViewHtml(idx, t, name, sec, file, row, bars);
  drawPrices(el, bars, ctx.signal);
  ctx.replace(`${stockHref(t)}/${HZ[state.h]}`);
  let chart = null, toggles = null;
  const line = () => {
    if (!row.line) return;
    chart?.dispose();
    chart = drawLine(el, idx, name, row, file, ctx.signal, toggles?.hidden);
  };
  line();
  // bound once: the chart is drawn anew for each span
  const read = el.querySelector('[data-v="read"]');
  if (read) toggles = legendToggles(read, { redraw: (patch) => chart?.redraw(patch) }, { signal: ctx.signal });
  bindSeg(el, "rd-hz", (k) => {
    state.h = +k;
    el.querySelector('[data-v="line"]').textContent = stockLine(idx, name, row, file.ret, state.h);
    el.querySelector('[data-v="five"]').innerHTML = fiveHtml(name, row, file, state.h);
    line();
    ctx.replace(`${stockHref(t)}/${HZ[state.h]}`);
  }, ctx.signal);
}

export function initStock() {
  registerView({
    match: (parts) => (parts[0] === "markets" && parts[1] === "stock" && parts.length <= 4 ? { ticker: parts[2] || "", hz: parts[3] } : null),
    open,
  });
}
