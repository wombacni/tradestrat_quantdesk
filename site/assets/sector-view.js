// One sector, or the whole market: five time spans, two charts and the four lists with every column.
import { registerView, openView } from "./router.js";
import { esc, clamp, capCls, more } from "./util.js";
import { icon } from "./icons.js";
import { linesChart } from "./charts.js";
import { tickerHtml } from "./tickers.js";
import { miniLine, scatterChart } from "./charts-radar.js";
import {
  HZ, HZL, LTABS, FAR, CAP, CAP_PHONE, state, signed, pts, chg, whole, dir, far, usual, signedTimes, less, over, loadIndex, loadFile, loadBars,
  SECTORS_HREF, sectorHref, stockHref, synthTag, codeTag, infoButton, seg, bindSeg, hzItems, gauge, noneHtml, closeNote,
  sectorLine, shownSpan, rebase, levels, times2, spanTable, ownRow, howSized,
} from "./radar-data.js";
import { pricesHtml, drawPrices } from "./stock-view.js";
import { reveal } from "./reveal.js";
import { swipeTabs } from "./swipe-tabs.js";

const FIVE_MKT = "1D, 1W, 1M, 3M and 1Y are 1, 5, 21, 63 and 252 trading days. Returns include dividends. “Rose” is the share of stocks with a gain, “beat the index” the share that did better than the S&amp;P 500 fund.";
const FIVE_SEC = `1D, 1W, 1M, 3M and 1Y are 1, 5, 21, 63 and 252 trading days. Returns include dividends. Differences and own moves are in percentage points. ${howSized("the market")}`;
const LINE_INFO = "The sector fund divided by the S&amp;P 500 fund, set to 100 at the start of the span shown. Rising means the sector did better than the index. It compounds day by day, so it can differ slightly from the simple difference in the table.";
const SCAT_INFO = "Each dot is a stock: to the right, ahead over 3 months; up, ahead over the past week. Both as the difference in percentage points. A dot is blue when the stock’s own move in one of the two spans is more than twice its usual size. Point at or tap a dot, then tap again to open the stock.";
const LIST_COLUMNS = `<dl>
  <dt>Stock</dt><dd>Company name and ticker, with up to two tags. A row opens the stock.</dd>
  <dt>vs sector or vs market line</dt><dd>The price relative to the sector fund or to the S&amp;P 500, as chosen above, over the span shown. The dashed rule is its starting value.</dd>
  <dt>1D to 1Y</dt><dd>Differences to the sector or the market, in percentage points, over 1, 5, 21, 63 and 252 trading days.</dd>
  <dt>Volume</dt><dd>Volume of the past week against the 3 months before.</dd>
  <dt>Volatility</dt><dd>Where today’s volatility sits in its past year.</dd>
  <dt>Why listed</dt><dd>The signal that put the stock on the list; for leaders and laggards, the size of its move over the span.</dd>
  <dt>Blue</dt><dd>A move beyond twice its usual size.</dd>
</dl>`;
const QUADS = ["strong week, weak quarter", "strong week, strong quarter", "weak week, weak quarter", "weak week, strong quarter"];

// ------------------------------------------------------------------ what the view shows
const bySector = (idx) => Object.fromEntries(idx.sectors.map((s) => [s.id, s]));
const isMarket = (sec) => sec.id === "market";
const vsKey = (sec) => (isMarket(sec) ? "vsMarket" : "vsSector");

/** The market first, then the sectors: the order of previous, next and the select. */
export function neighbours(idx, id) {
  const ids = ["market", ...idx.sectors.map((s) => s.id)];
  const name = (x) => (x === "market" ? "Whole market" : idx.sectors.find((s) => s.id === x).name);
  const at = ids.indexOf(id);
  return { ids, name, prev: ids[(at - 1 + ids.length) % ids.length], next: ids[(at + 1) % ids.length] };
}

export function fiveHtml(sec, file, h) {
  const rows = isMarket(sec)
    ? [["S&amp;P 500", (i) => [dir(sec.ret[i]), chg(sec.ret[i])]],
      ["Rose", (i) => ["", whole(sec.up?.[i])]],
      ["Beat index", (i) => ["", whole(sec.beat?.[i])]]]
    : [["Sector", (i) => [dir(sec.ret[i]), chg(sec.ret[i])]],
      ["S&amp;P 500", (i) => [dir(file.mret?.[i]), chg(file.mret?.[i])]],
      ["Difference", (i) => [dir(sec.rel[i]), pts(sec.rel[i])]],
      ...ownRow(sec.own || file.own),
      ["× usual", (i) => [far(sec.z?.[i]) ? "note" : "sec", signedTimes(sec.z?.[i])]]];
  return spanTable(rows, h, isMarket(sec) ? "The market over five time spans" : `${sec.name} and the S&P 500 over five time spans`);
}

/** Every stock of the view with its 3-month and 1-week difference; the whole market comes from the index. */
export function dots(idx, sec, file, market) {
  const sectors = bySector(idx);
  return (isMarket(sec)
    ? idx.stocks.t.map((t, i) => {
      const home = idx.sectors[idx.stocks.s[i]], r = idx.stocks.r[i], b = market ? sec.ret : home?.ret;
      // bits: 0-4 unusual against the sector, 5-9 against the market; bit 1 = a week, 3 = three months
      return b && { t, n: idx.stocks.n[i], x: less(r[3], b[3]), y: less(r[1], b[1]), odd: (idx.stocks.u[i] >> (market ? 5 : 0)) & 0b1010 };
    })
    : file.rows.map((r) => {
      const b = market ? file.mret : sectors[r.s]?.ret, z = market ? r.zm : r.z;
      return b && { t: r.t, n: r.n, x: less(r.ret[3], b[3]), y: less(r.ret[1], b[1]), odd: far(z?.[1]) || far(z?.[3]) };
    })).filter((p) => p && p.x != null && p.y != null);
}

/** Points, the named ones and the text for screen readers. */
export function scatterData(idx, sec, file, market) {
  const rows = dots(idx, sec, file, market);
  const against = market ? "market" : "sector";
  // name the unusual ones; among hundreds of stocks only the furthest out
  const reach = (p) => Math.hypot(p.x / 3, p.y);
  const odd = rows.filter((p) => p.odd).sort((a, b) => reach(b) - reach(a)).slice(0, 12);
  const named = new Set(isMarket(sec) ? odd : rows.filter((p) => p.odd));
  const many = rows.length > 150;
  const points = rows.map((p) => ({
    x: p.x * 100, y: p.y * 100, color: p.odd ? "var(--note)" : "var(--faint)",
    r: p.odd ? (many ? 3.6 : 5) : many ? 2.4 : 3.6, label: named.has(p) ? p.t : "", accent: !!p.odd, stock: p,
  }));
  const said = `${rows.length} stocks, 3-month and 1-week difference to the ${against} in points. ${odd.length ? `Unusual, furthest out first: ${odd.map((p) => `${p.t} ${pts(p.x)} and ${pts(p.y)}`).join("; ")}.` : "None is unusual."}`;
  return { points, many, against, text: said };
}

/** The line above the plot: the pointed or tapped stock with a link to it, or the legend. */
export function dotReadout(p) {
  if (!p) return `<span><i class="dot rd-odd" aria-hidden="true"></i>unusual</span><span><i class="dot rd-even" aria-hidden="true"></i>its stocks</span>`;
  const s = p.stock;
  return `<span>${esc(s.n)} · ${tickerHtml(s.t)}</span><span>3 months <b>${pts(s.x)}</b></span><span>1 week <b>${pts(s.y)}</b></span><a class="rd-open" href="${stockHref(s.t)}">Open</a>`;
}

// ------------------------------------------------------------------ the list
export function listRows(file, tab, h) {
  const L = file.lists || {};
  const tickers = (tab === "leaders" || tab === "laggards" ? L[tab]?.[HZ[h]] : L[tab]) || [];
  const at = new Map(file.rows.map((r) => [r.t, r]));
  return tickers.map((t) => at.get(t)).filter(Boolean);
}
const baseOf = (idx, sec, file, r) => (state[vsKey(sec)] === "market" ? file.mret : bySector(idx)[r.s]?.ret) || [];
const zOf = (sec, r) => (state[vsKey(sec)] === "market" ? r.zm : r.z) || [];

/** Rows in the order the reader chose; without a choice as listed. Missing values come last. */
export function sortRows(idx, sec, file, rows, sort) {
  if (!sort) return rows;
  const val = (r) => (sort.key === "nm" ? r.n : sort.key === "rv" ? r.rv : sort.key === "volp" ? r.volp : less(r.ret[+sort.key], baseOf(idx, sec, file, r)[+sort.key]));
  return [...rows].sort((a, b) => {
    const x = val(a), y = val(b);
    if (x == null || y == null) return (x == null) - (y == null);
    return (typeof x === "string" ? x.localeCompare(y) : x - y) * sort.dir;
  });
}

export function relLine(idx, sec, file, r, h) {
  if (!r.line) return null;
  const s = shownSpan(h, file, idx);
  let vals = s.of(r.line);
  // stock/market = stock/sector x sector/market; the market file already holds stock/market
  if (!isMarket(sec) && state[vsKey(sec)] === "market") vals = times2(vals, s.of(file.line));
  return rebase(vals);
}

/** The first paragraph of the (i) of the list. */
export function listNote(idx, sec, tab, h) {
  const note = {
    unusual: "Behaving unlike themselves: a large move, heavy volume or a jump in volatility.",
    leaders: `Furthest ahead of the ${isMarket(sec) ? "S&P 500" : "sector"} ${over(idx, h)}, by at least their usual swing.`,
    laggards: `Furthest behind the ${isMarket(sec) ? "S&P 500" : "sector"} ${over(idx, h)}, by at least their usual swing.`,
    largest: "The largest companies by index weight.",
  }[tab];
  return `${note} Figures are differences to the ${state[vsKey(sec)]} in points.`;
}

/** Why a row is listed: a leader or laggard is described by its own list, span and benchmark. */
export function whyText(sec, r, tab, h) {
  if (tab !== "leaders" && tab !== "laggards") return r.why || "";
  const home = isMarket(sec) ? "market" : "sector", vs = state[vsKey(sec)];
  const z = (isMarket(sec) ? r.zm : r.z)?.[h];
  return z == null ? "" : `${usual(z)}${vs === home ? "" : ` against the ${home}`}`;
}

export function tableHtml(idx, sec, file, tab, h) {
  const sort = state.sort;
  const rows = sortRows(idx, sec, file, listRows(file, tab, h), sort);
  if (!rows.length) return `<p class="none">No stock ${isMarket(sec) ? "in the index" : "in this sector"} meets this ${over(idx, h)}.</p>`;
  const lineVs = isMarket(sec) ? "market" : state[vsKey(sec)];
  const th = (key, label, cls) => {
    const on = sort?.key === key;
    return `<span role="columnheader" class="${cls}" aria-sort="${on ? (sort.dir > 0 ? "ascending" : "descending") : "none"}"><button type="button" data-sort="${key}">${label}<em aria-hidden="true">${on ? (sort.dir > 0 ? "↑" : "↓") : ""}</em></button></span>`;
  };
  // a phone shows the name, the line, the chosen time span and one more: what it is sorted by, else the volume
  const more1 = sort && sort.key !== "nm" && sort.key !== String(h) ? sort.key : "rv";
  const ex = (key) => (key === more1 ? " ex" : "");
  const head = `<div role="row" class="rd-tr rd-th">${th("nm", "Stock", "c-nm")}<span role="columnheader" class="c-line">vs ${lineVs}</span>${HZL.map((l, i) => th(String(i), l, `c-h${i === h ? " cur" : ""}${ex(String(i))}`)).join("")}${th("rv", "Volume", `c-rv${ex("rv")}`)}${th("volp", "Volatility", `c-vol${ex("volp")}`)}<span role="columnheader" class="c-why">Why listed</span></div>`;
  const body = rows.map((r, k) => {
    const cut = capCls(k, CAP, CAP_PHONE);
    const b = baseOf(idx, sec, file, r), z = zOf(sec, r);
    const tags = (r.tags || []).filter((t) => t !== r.why).slice(0, 2), why = whyText(sec, r, tab, h);
    return `<div role="row" class="rd-tr${cut ? ` ${cut}` : ""}" data-grp="rd-list">
      <span role="cell" class="c-nm"><a href="${stockHref(r.t)}">${esc(r.n)}</a><span class="rd-sub">${tickerHtml(r.t, { cls: "rd-tk mono" })}${tags.map((t) => `<span class="rd-tag">${esc(t)}</span>`).join("")}</span></span>
      <span role="cell" class="c-line">${miniLine(relLine(idx, sec, file, r, h))}</span>
      ${HZL.map((l, i) => { const v = less(r.ret[i], b[i]); return `<span role="cell" class="mono c-h${i === h ? " cur" : ""}${ex(String(i))} ${far(z[i]) ? "note" : dir(v)}">${pts(v)}${far(z[i]) ? '<span class="sr"> unusual</span>' : ""}</span>`; }).join("")}
      <span role="cell" class="mono c-rv${ex("rv")}${r.rv >= FAR ? " note" : ""}">${r.rv == null ? "–" : `${r.rv.toFixed(1)}×`}</span>
      <span role="cell" class="c-vol${ex("volp")}">${r.volp == null ? '<span class="mono sec">–</span>' : `${gauge(r.volp)}<span class="rd-vp mono" aria-hidden="true">percentile ${Math.round(r.volp * 100)}</span>`}</span>
      <span role="cell" class="c-why${why || tags.length ? "" : " none-why"}">${tags.length ? `<span class="rd-wt">${esc(tags.join(" · "))}${why ? " · " : ""}</span>` : ""}<span>${esc(why)}</span></span></div>`;
  }).join("");
  const label = `${sec.name}: ${tab}`;
  return `<div class="rd-scroll" tabindex="0" role="region" aria-label="${esc(label)}"><div class="rd-t" role="table" aria-label="${esc(label)}" data-tab="${tab}"><div role="rowgroup">${head}</div><div role="rowgroup">${body}</div></div></div>${rows.length > CAP_PHONE ? `<div class="more-wrap">${more("rd-list", rows.length, CAP, { phone: CAP_PHONE })}</div>` : ""}`;
}

// ------------------------------------------------------------------ the view
export function sectorViewHtml(idx, sec, file, tab) {
  const isMkt = isMarket(sec);
  const { ids, name, prev, next } = neighbours(idx, sec.id);
  const scatPick = isMkt && state.scat === "sector" ? "market" : state.scat; // the whole market starts against the market
  const block = (id, title, right, info, body) => `<section class="rd-block" aria-label="${esc(title)}">
    <div class="rd-h"><h3>${esc(title)}</h3>${infoButton(id, title === "Five time spans" ? "Explain these figures" : "Explain this chart", title)}${right}</div>
    <div class="info" id="${id}"><p>${info}</p></div>${body}</section>`;
  return `<p class="say rd-title" data-v="line">${esc(sectorLine(idx, sec, isMkt, state.h))}</p>
    <div class="rd-meta">${closeNote(idx)}<span class="rd-links"><a class="rd-all" href="${SECTORS_HREF}">All sectors${icon("arrow", 14)}</a></span></div>
    <div class="rd-bar">
      ${seg("rd-hz", hzItems, state.h, "Time span", "rd-wide")}
      <nav class="rd-pick" aria-label="Choose a sector">
        <a class="round rd-step" data-step="${esc(prev)}" href="${sectorHref(prev, tab, state.h)}" aria-label="Previous: ${esc(name(prev))}">${icon("chev-left", 18)}</a>
        <span class="rd-sel"><select id="rd-sel" aria-label="Sector">${ids.map((x) => `<option value="${esc(x)}"${x === sec.id ? " selected" : ""}>${esc(name(x))}</option>`).join("")}</select></span>
        <a class="round rd-step" data-step="${esc(next)}" href="${sectorHref(next, tab, state.h)}" aria-label="Next: ${esc(name(next))}">${icon("chev-right", 18)}</a>
      </nav>
    </div>
    ${block("rd-i-five", "Five time spans", `<span class="rd-r">${isMkt ? `${sec.n} stocks` : `${esc(sec.etf || sec.id)} against SPY`}</span>`, isMkt ? FIVE_MKT : FIVE_SEC, `<div data-v="five">${fiveHtml(sec, file, state.h)}</div>`)}
    <div class="rd-pair${isMkt ? " rd-one" : ""}">
      ${isMkt ? "" : block("rd-i-line", "Against the S&P 500", '<span class="rd-r" data-v="linemeta"></span>', LINE_INFO, '<div class="readout" data-v="read"></div><div class="rd-plot" data-v="plot"></div>')}
      ${block("rd-i-scat", "Short against long", seg("rd-scat", [["sector", isMkt ? "own sector" : "sector"], ["market", "market"]], scatPick, "Compare against", "rd-scat"), SCAT_INFO, '<div class="readout" data-v="dot" aria-live="polite"></div><div class="rd-plot" data-v="scatter"></div><p class="sr" data-v="scattext"></p>')}
    </div>
    <section class="rd-block rd-list" aria-label="Stocks">
      <div class="rd-ctl">${seg("rd-tab", LTABS, tab, "Which stocks", "rd-wide", true)}${seg("rd-vs", [["sector", "against sector"], ["market", "against market"]], state[vsKey(sec)], "Compare against", "rd-wide")}</div>
      <div class="rd-lnote">${infoButton("rd-i-list", "How to read this list", "How to read this list")}
        <span class="rd-sel"><select id="rd-sort" aria-label="Order of the list"><option value="">As listed</option>${HZL.map((l, i) => `<option value="${i}">By ${l}</option>`).join("")}<option value="rv">By volume</option><option value="volp">By volatility</option><option value="nm">By name</option></select></span></div>
      <div class="info" id="rd-i-list"><p data-v="note">${esc(listNote(idx, sec, tab, state.h))}</p>${LIST_COLUMNS}</div>
      <div data-v="table" data-swipe-body>${tableHtml(idx, sec, file, tab, state.h)}</div>
    </section>`;
}

/** Draw one sector into the view and wire it. `go(id)` changes the sector in place. */
function show(el, idx, sec, file, tab, ctx, signal, go) {
  const isMkt = isMarket(sec);
  const $ = (k) => el.querySelector(`[data-v="${k}"]`);
  el.innerHTML = sectorViewHtml(idx, sec, file, tab);
  let chart = null, plot = null;
  let scatPick = isMkt && state.scat === "sector" ? "market" : state.scat;
  const address = () => ctx.replace(sectorHref(sec.id, tab, state.h));

  const line = () => {
    const box = $("plot");
    if (!box) return;
    chart?.dispose();
    chart = null;
    const s = shownSpan(state.h, file, idx);
    const vals = rebase(s.of(file.line));
    $("linemeta").textContent = vals ? s.words : "";
    if (!vals) { box.innerHTML = `<p class="none">No line in this build.</p>`; $("read").innerHTML = ""; return; }
    const last = vals.filter((v) => v != null).at(-1);
    const name = sec.short || sec.name;
    const read = (i) => {
      const k = i ?? vals.length - 1;
      $("read").innerHTML = `<span>${esc(shortDate(s.dates[k]))}</span><span>${esc(name)} <b>${vals[k] == null ? "–" : vals[k].toFixed(1)}</b></span>`;
    };
    box.innerHTML = "";
    chart = linesChart(box, {
      x: s.dates, xKind: "date", base: 100, span: s.span, fmt: levels(vals), endLabels: true, signal, onRead: read,
      label: `${sec.name} against the S&P 500 over ${s.words}: from 100 to ${last.toFixed(1)}.`,
      series: [{ name, values: vals, color: "var(--text)", width: 1.8 }],
    });
    read(null);
  };

  const scatter = () => {
    const box = $("scatter");
    plot?.dispose();
    plot = null;
    const d = scatterData(idx, sec, file, scatPick === "market");
    if (!d.points.length) { box.innerHTML = `<p class="none">No figures in this build.</p>`; $("dot").innerHTML = ""; return; }
    const read = (p) => { $("dot").innerHTML = dotReadout(p); };
    box.innerHTML = "";
    read(null);
    plot = scatterChart(box, d.points, {
      quads: QUADS, xLabel: `3 months vs ${d.against}, points →`, yLabel: `1 week vs ${d.against}, points ↑`,
      fmt: (v) => signed(v, 0), hit: d.many ? 7 : 17, label: d.text, signal, onSelect: (p) => { read(p); if (p) reveal($("dot"), { from: box, signal }); },
      onOpen: (p) => openView(stockHref(p.stock.t)),
    });
    $("scattext").textContent = d.text;
  };

  const table = () => {
    const box = $("table");
    // a list opened with "Show all" stays open while it is sorted or redrawn, and keeps its sideways position
    const open = box.querySelector(".rd-t")?.dataset.tab === tab && box.querySelector("[data-more]")?.getAttribute("aria-expanded") === "true";
    const x = box.querySelector(".rd-scroll")?.scrollLeft || 0;
    box.innerHTML = tableHtml(idx, sec, file, tab, state.h);
    if (open) box.querySelector("[data-more]")?.click();
    const scroller = box.querySelector(".rd-scroll");
    if (scroller) scroller.scrollLeft = x;
    $("note").textContent = listNote(idx, sec, tab, state.h);
    el.querySelector("#rd-sort").value = state.sort ? state.sort.key : "";
  };

  const links = () => {
    el.querySelectorAll("[data-step]").forEach((a) => a.setAttribute("href", sectorHref(a.dataset.step, tab, state.h)));
  };
  const redraw = () => {
    $("line").textContent = sectorLine(idx, sec, isMkt, state.h);
    links();
    $("five").innerHTML = fiveHtml(sec, file, state.h);
    line();
    table();
    address();
  };

  bindSeg(el, "rd-hz", (k) => { state.h = +k; redraw(); }, signal);
  bindSeg(el, "rd-tab", (k) => { tab = k; state.sort = null; links(); table(); address(); }, signal);
  swipeTabs(el, { signal });
  bindSeg(el, "rd-vs", (k) => { state[vsKey(sec)] = k; table(); }, signal);
  bindSeg(el, "rd-scat", (k) => { state.scat = scatPick = k; scatter(); }, signal);
  el.querySelector("#rd-sel").addEventListener("change", (e) => go(e.target.value, tab, true), { signal });
  // previous and next change the sector in place, so Back does not walk through them
  el.querySelectorAll("[data-step]").forEach((a) => a.addEventListener("click", (e) => {
    if (e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    e.preventDefault();
    go(a.dataset.step, tab, false, a.getAttribute("aria-label").split(":")[0]);
  }, { signal }));
  el.querySelector("#rd-sort").addEventListener("change", (e) => {
    const k = e.target.value;
    state.sort = k ? { key: k, dir: k === "nm" ? 1 : -1 } : null;
    table();
  }, { signal });
  $("table").addEventListener("click", (e) => {
    const b = e.target.closest("button[data-sort]");
    if (b) {
      const key = b.dataset.sort;
      state.sort = state.sort?.key === key ? { key, dir: -state.sort.dir } : { key, dir: key === "nm" ? 1 : -1 };
      table();
      el.querySelector(`[data-sort="${key}"]`)?.focus({ preventScroll: true });
      return;
    }
    // the whole row opens the stock, through its own link
    if (!e.target.closest("a, button")) e.target.closest('.rd-tr[data-grp]')?.querySelector("a")?.click();
  }, { signal });

  line();
  scatter();
  address();
  if (idx.prices?.n) loadBars(sec.etf || sec.id).then((bars) => { // the fund's own prices, private build only
    if (signal.aborted || !bars) return;
    const code = sec.etf || sec.id;
    el.insertAdjacentHTML("beforeend", pricesHtml(bars, (id, title, label, right, info, body) => `<section class="rd-block" aria-label="${title} of ${esc(code)}">
      <div class="rd-h"><h3>${title} of ${esc(code)}</h3>${infoButton(id, label, title)}${right}</div><div class="info" id="${id}">${info}</div>${body}</section>`));
    drawPrices(el, bars, signal);
  });
}

const shortDate = (iso) => new Date(`${iso}T12:00:00Z`).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });

async function open(el, { id, tab: tabArg, hz }, ctx) {
  const idx = await loadIndex();
  if (ctx.signal.aborted) return;
  const none = (title, message, tags = []) => { ctx.setHead({ title, tags }); el.innerHTML = noneHtml(message); };
  if (!idx) return none("Not in this build", "The sector radar is not in this build.");
  if (HZ.includes(hz)) state.h = HZ.indexOf(hz);

  let life = null; // listeners and charts of the sector on screen
  ctx.signal.addEventListener("abort", () => life?.abort());
  let wanted = "";
  const go = async (to, tabWanted, fromSelect, focus = "") => {
    wanted = to;
    const sec = to === "market" ? idx.market : idx.sectors.find((s) => s.id === to);
    if (!sec) return none("Unknown sector", to ? `No sector called “${to}” in the radar.` : "This address names no sector.", synthTag(idx));
    const file = await loadFile(sec.id);
    if (ctx.signal.aborted || wanted !== to) return; // a later choice wins over a slow file
    life?.abort();
    life = new AbortController();
    const title = isMarket(sec) ? "Whole market" : sec.name;
    const tags = [...(sec.etf || !isMarket(sec) ? [codeTag(sec.etf || sec.id)] : []), ...synthTag(idx)];
    if (!file) {
      ctx.replace(sectorHref(sec.id, tabWanted, state.h));
      return none(title, `The details for ${sec.name} are not in this build.`, tags);
    }
    state.sort = null;
    ctx.setHead({ title, tags });
    show(el, idx, sec, file, tabWanted, ctx, life.signal, go);
    // the control that was used was drawn again: give it back the focus
    if (fromSelect) el.querySelector("#rd-sel")?.focus({ preventScroll: true });
    else if (focus) el.querySelector(`.rd-step[aria-label^="${focus}"]`)?.focus({ preventScroll: true });
  };
  await go(id, LTABS.some(([k]) => k === tabArg) ? tabArg : "unusual");
}

export function initSector() {
  registerView({
    match: (parts) => (parts[0] === "markets" && parts[1] === "sector" && parts.length <= 5
      ? { id: parts[2] || "", tab: parts[3], hz: parts[4] } : null),
    open,
  });
}
