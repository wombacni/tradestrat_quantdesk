// Market: Overview · Sectors & stocks (radar.js, closing prices) · Rotation · Volatility.
// Overview = a headline sentence, a strip of tiles, ONE market table at a time (tabs) beside a Selected panel
// (a plain sentence and a chart, both panes the same height), then the Nasdaq 100 price with expected ranges.
// Volatility is shown the way a trader uses it: "how big is a normal day / month, and is today unusual?";
// its three charts are stacked on one shared timeline.
import { lineChart, chartGroup, rotationChart, miniChart, cssVar, fmtDate } from "./charts.js";
import { mountTicker, unmountTicker } from "./ticker.js";
import { sectorsHead, sectorsBody, radarView, loadIndex } from "./radar.js";
import { leadCandidates, leadLine, pickLead, priceTime } from "./lead.js";
import { $, $$, getJSON, pct, sgnPct, num, sgn, cls, esc, price, stat, head, seg, bindSeg, chips, level, zbar, spark, toHome, homeZone, homeTime, tzParts, zonedToUtc, HOME_TZ, pageHead, longDate } from "./util.js";
import { more, capCls } from "./lab-kit.js";
import { icon } from "./icons.js";

const state = { days: 252, group: "All", window: "1d", asset: null, per: "1d", tab: "unusual", ndxDays: null };
const TABS = [["overview", "Overview"], ["sectors", "Sectors & stocks"], ["rotation", "Rotation"], ["vol", "Volatility"]];
const SQ252 = Math.sqrt(252);
const QCOLOR = () => ({ Leading: cssVar("--up"), Weakening: cssVar("--s3"), Lagging: cssVar("--down"), Improving: cssVar("--s2") });
const PER = [["1d", "1 day"], ["5d", "1 week"], ["20d", "1 month"], ["ytd", "This year"]];
const WIN = [["1d", "1 day"], ["5d", "5 days"], ["20d", "20 days"]];
const SUB = { Equities: "index", Commodities: "futures", Sectors: "sector", "US ETFs": "fund", "Cross-asset": "fund", Style: "fund", Volatility: "volatility" };

let M = null; // current payload, for name lookups
let ctx = null; // the rendered overview, for keyboard control and find
let pendingFind = null;
const tk = (t) => t.replace("^", "");
const fullName = (t) => M?.assets.find((a) => a.ticker === t)?.name || tk(t);
const shortName = (t) => M?.short_names?.[t] || fullName(t);
const pm = (v, d = 1) => (v == null ? "–" : `±${(v * 100).toFixed(d)}%`);
const volHref = (t) => `#/m/vol/${encodeURIComponent(t)}`;
const xNormal = (v) => (v == null ? "–" : `${Math.abs(v).toFixed(1)}×`);
const fmtLevel = (v) => (v == null ? "–" : v.toLocaleString("en-US", { minimumFractionDigits: v >= 10000 ? 0 : 2, maximumFractionDigits: v >= 10000 ? 0 : 2 }));
const sgnBp = (v) => (v == null ? "–" : `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v).toFixed(Math.abs(v) >= 10 ? 0 : 1)} bp`);
const lvlWord = (p) => level(p)[1].toLowerCase();
const safeFile = (t) => t.replace("^", "_");
const whole = (v) => (v >= 1000 ? Math.round(v).toLocaleString("en-US") : price(v));
const goLink = (href, label) => `<a class="go" href="${href}">${label}${icon("arrow", 14)}</a>`;
const RANGE_INFO = "Grey bands: 20-day average ±1σ and ±2σ (Bollinger). Shaded cone to the right: where price should stay over the next month with 68% (inner) and 95% (outer) probability, based on today's volatility.";
const NDX = "^NDX";

// ------------------------------------------------------------------ data provenance (quiet: footer line, tooltips, a small marker)
const SRC_NAME = { twelvedata: "Twelve Data", yahoo: "Yahoo", finnhub: "Finnhub", treasury: "US Treasury", bundesbank: "Bundesbank", fred: "FRED", ecb: "ECB", synthetic: "Synthetic" };
const srcName = (id) => SRC_NAME[id] || id;
const FLAG_NOTE = { disputed: "sources disagree", stale: "older than expected", unconfirmed: "not confirmed by a second source", suspected_distribution: "probably ex-distribution", fallback: "fallback source in use", roll_suspected: "possible futures roll" };
const utcWhen = (iso) => {
  if (!iso) return "";
  const d = new Date(iso.length === 10 ? `${iso}T00:00:00Z` : iso);
  if (isNaN(d)) return iso;
  const hm = iso.length === 10 ? "" : `${String(d.getUTCHours()).padStart(2, "0")}:${String(d.getUTCMinutes()).padStart(2, "0")} UTC`;
  const today = new Date().toISOString().slice(0, 10) === d.toISOString().slice(0, 10);
  return today && hm ? hm : `${d.toLocaleDateString("en-GB", { day: "numeric", month: "short", timeZone: "UTC" })}${hm ? ` ${hm}` : ""}`;
};
const srcFlags = (s) => {
  if (!s) return [];
  const f = [s.flag, ...(s.flags || [])].map((x) => String(x).split(":")[0]);
  return [...new Set(f.filter((x) => FLAG_NOTE[x]))];
};
/** Where a price comes from, one line each: source, time, cross-check, flags. */
function srcLines(s) {
  if (!s) return [];
  const bits = [`Source: ${srcName(s.id)}${s.final ? " (final)" : ""}`, s.asof ? `As of ${utcWhen(s.asof)}` : ""];
  if (s.vs?.length) bits.push(`Checked against ${s.vs.map(srcName).join(", ")}${s.dev_bp != null ? `, ${s.dev_bp.toFixed(1)} bp apart` : ""}`);
  return bits.concat(srcFlags(s).map((f) => flagText(s, f))).filter(Boolean);
}
function flagText(s, f) {
  const est = (s.flags || []).find((x) => String(x).startsWith("est_distribution:"));
  return f === "suspected_distribution" && est ? `probably ex-distribution, est. $${est.split(":")[1]}` : FLAG_NOTE[f];
}
/** A row's name; the flag sits in the small line where there is one, since a long name is cut on a phone. */
const rowName = (r, sub) => `${esc(r.name)}${sub ? `<small>${srcMark(r.src)}${sub}</small>` : srcMark(r.src)}`;
const srcMark = (s) => (srcFlags(s).length ? ` <i class="dqm" aria-hidden="true">!</i>` : "");
function dqLine(m) {
  const d = m.data_quality;
  if (!d) return "";
  if (m.synthetic) return `<p class="dq">Data: synthetic, for layout checks only</p>`;
  const live = d.live || [], parts = [];
  if (live.includes("twelvedata")) parts.push("Twelve Data (US ETFs, FX)");
  else if (d.inactive?.twelvedata) parts.push(`Twelve Data inactive (${d.inactive.twelvedata})`);
  if (live.includes("yahoo")) parts.push(live.includes("twelvedata") ? "Yahoo (indices, futures, VIX)" : "Yahoo live");
  const off = ["treasury", "bundesbank", "fred"].filter((k) => live.includes(k)).map(srcName);
  if (off.length) parts.push(off.join(", "));
  const c = d.flagged || {}, fl = ["disputed", "stale", "unconfirmed", "fallback"].filter((k) => c[k]).map((k) => `${c[k]} ${k}`);
  const when = d.asof_newest ? ` · as of ${utcWhen(d.asof_newest)}` : "";
  const chk = d.checked ? ` · ${d.checked} checked${fl.length ? `, ${fl.join(", ")}` : ""}` : "";
  const full = `${parts.join(" · ") || "Yahoo"}${when}${chk}`;
  return `<p class="dq">Data sources <button type="button" class="info-btn" data-tip="${esc(full)}" data-tip-title="Data sources" aria-label="About the data sources">i</button></p>`;
}

/** The date and time of the newest value on the page, in Berlin time: { iso, text }. */
function dataMoment(m) {
  const stamp = m.data_quality?.asof_newest;
  let ms = stamp && stamp.length > 10 ? Date.parse(stamp) : NaN;
  if (!Number.isFinite(ms)) {
    // something on the page is newer than the last intraday bar: date the moment it was fetched
    const newer = m.intraday?.session && m.asof > m.intraday.session;
    ms = newer ? Date.parse(m.generated_at) : barInstant(m.intraday);
  }
  if (!Number.isFinite(ms)) return { iso: m.asof, text: longDate(m.asof) };
  return { iso: new Date(ms).toISOString(), text: `${longDate(homeDate(ms))} · ${homeTime(ms)} ${homeZone(ms)}` };
}
/** Instant of the last intraday bar (session date and New York time, converted together). */
function barInstant(intra) {
  if (!intra?.session || !intra.last_bar) return NaN;
  const [y, mo, d] = intra.session.split("-").map(Number), [h, mi] = intra.last_bar.slice(-5).split(":").map(Number);
  return zonedToUtc(y, mo, d, h, mi, "America/New_York");
}
const homeDate = (ms) => { const p = tzParts(ms, HOME_TZ); return `${p.y}-${String(p.mo).padStart(2, "0")}-${String(p.d).padStart(2, "0")}`; };

export async function marketView(view, sub = "overview", arg = null, rest = [], opts = {}) {
  if (sub === "sector" || sub === "stock") {
    ctx = null; // no markets table here: the arrow keys are free
    unmountTicker(); // closing prices only: no tape of newer prices beside them
    await radarView(view, sub, rest, opts);
    return;
  }
  if (sub === "sectors") return sectorsPage(view);
  let m;
  try { m = await getJSON("data/market.json"); }
  catch (e) { unmountTicker(); view.innerHTML = `<div class="empty">No market data in this build yet.</div>`; return; }
  M = m; ctx = null;
  if (!TABS.some(([k]) => k === sub)) sub = "overview";
  const intra = m.intraday;
  if (intra && !intra.home) {
    // bars arrive in New York time; show them in Berlin time
    intra.home = { last: toHome(intra.session, intra.last_bar.slice(-5)), times: intra.times.map((x) => toHome(intra.session, x)), zone: homeZone(Date.parse(intra.session)) };
  }
  const moment = dataMoment(m);
  const meta = `<span class="meta-row"><time datetime="${esc(moment.iso)}">Updated ${moment.text}</time>${m.synthetic ? ' <span class="synth">Synthetic data</span>' : ""}</span>`;
  const tabs = seg("mk-tabs", TABS, sub, false, "page");
  const by = Object.fromEntries(m.assets.map((a) => [a.ticker, a]));
  let h1;
  if (sub === "overview") h1 = esc(leadLine(m));
  else if (sub === "rotation") h1 = rotationLine(m);
  else {
    const t = arg && by[arg] ? arg : m.benchmark;
    h1 = `<span id="vd-h1">${volLine(m, t)}</span>`;
  }
  view.innerHTML = `${pageHead({ h1, meta, tabs, wide: sub !== "overview" })}<div id="mk-body"></div>`;
  bindTabs();
  const body = $("#mk-body");
  if (sub === "overview") overview(body, m);
  else if (sub === "rotation") rotation(body, m);
  else volatility(body, m, arg || state.asset || m.benchmark);
  mountTicker(m);
}

function bindTabs() {
  bindSeg("mk-tabs", (k) => { location.hash = k === "overview" ? "#/" : `#/m/${k}`; });
  const el = $("#mk-tabs"), on = $(".on", el); // on a phone the row scrolls: keep the open tab in view
  if (on && el.scrollWidth > el.clientWidth) el.scrollLeft = Math.max(0, on.offsetLeft - (el.clientWidth - on.offsetWidth) / 2);
}

/** The tab with closing prices only: no live price, no tape. */
async function sectorsPage(view) {
  ctx = null;
  unmountTicker();
  const idx = await loadIndex();
  if (!/^#\/m\/sectors(\/|$)/.test(location.hash)) return; // left while it loaded
  document.title = "Sectors & stocks · Market · QuantDesk";
  view.innerHTML = `${pageHead({ ...sectorsHead(idx), tabs: seg("mk-tabs", TABS, "sectors", false, "page"), wide: true })}<div id="mk-body"></div>`;
  bindTabs();
  sectorsBody($("#mk-body"), idx);
}

// ------------------------------------------------------------------ headlines (generated from the data; the overview's is in lead.js)
function rotationLine(m) {
  const s = [...m.sectors].sort((a, b) => b.score - a.score);
  if (s.length < 4) return "Sector rotation";
  const n = (x) => esc(shortName(x.ticker));
  return `${n(s[0])} and ${n(s[1])} lead; ${n(s.at(-1))} and ${n(s.at(-2))} lag.`;
}
function volLine(m, t) {
  const a = m.assets.find((x) => x.ticker === t) || {};
  if (a.sigma_move == null) return esc(a.name || "Volatility");
  if (t === m.benchmark || t === "^GSPC") return `S&P 500 volatility is ${lvlWord(m.regime.bench_rv_pct_1y)}: a typical day is ${pm(a.sigma_day, 1)}.`;
  return esc(`${a.name}: a typical day is ${pm(a.sigma_day, 1)}. The last move was ${sgnPct(a.ret_1d, 1)}, ${priceTime(a).on}.`);
}

// ------------------------------------------------------------------ overview
function overview(root, m) {
  const by = Object.fromEntries(m.assets.map((a) => [a.ticker, a]));
  const worldCat = (name, yields) => m.world?.find((c) => (yields ? c.items.some((i) => i.kind === "yield") : c.name === name));
  const price1 = (a, kind = "price") => ({
    key: a.ticker, kind, ticker: a.ticker, name: a.name, sub: SUB[a.group] || "", last: fmtLevel(a.last), x: a.sigma_move, day: a.sigma_day, src: a.src, t: priceTime(a),
    chg: { "1d": a.ret_1d, "5d": a.ret_5d, "20d": a.ret_20d, ytd: a.ret_ytd }, spark: a.spark || [],
  });
  const wrow = (i) => i.missing ? null : i.kind === "yield"
    ? { key: i.key, kind: "yield", name: i.name, sub: i.sub, src: i.src, t: priceTime(i), last: `${i.last.toFixed(2)}%`, x: i.sigma_move, day: i.sigma_day, spark: i.spark || [], chg: { "1d": i.chg_1d, "5d": i.chg_5d, "20d": i.chg_20d, ytd: i.chg_ytd } }
    : { key: i.ticker, kind: "price", ticker: i.ticker, name: i.name, sub: i.sub, src: i.src, t: priceTime(i), last: fmtLevel(i.last), x: i.sigma_move, day: i.sigma_day, spark: i.spark || [], chg: { "1d": i.ret_1d, "5d": i.ret_5d, "20d": i.ret_20d, ytd: i.ret_ytd } };
  const cat = (c) => (c ? c.items.map(wrow).filter(Boolean) : []);
  // the market of the headline first and selected, then the rest by size against a normal day
  const now = Date.now(), head1 = pickLead(m, now)?.a;
  const ranked = [head1, ...leadCandidates(m, now).map((c) => c.a).filter((a) => a !== head1)].filter(Boolean);
  const isBig = (a) => Math.abs(a.sigma_move) >= 2, nBig = ranked.filter(isBig).length;
  const top = ranked.filter((a, i) => i < 5 || isBig(a)).slice(0, 10).map((a) => ({ ...(a.kind === "yield" ? wrow(a) : price1(a)), first: a === head1 }));
  const sectors = [...m.sectors].map((s) => ({ key: s.ticker, kind: "sector", ticker: s.ticker, name: shortName(s.ticker), s, src: by[s.ticker]?.src, t: priceTime(by[s.ticker]) }));
  const TAB = [
    { id: "unusual", label: "Top moves", rows: top, badge: nBig, quiet: !nBig },
    { id: "equities", label: "Equities", rows: cat(worldCat("Equities")) },
    { id: "commodities", label: "Commodities", rows: cat(worldCat("Commodities")) },
    { id: "rates", label: "Rates", rows: cat(worldCat("", true)), rates: true },
    { id: "fx", label: "FX", rows: cat(worldCat("FX")) },
    { id: "sectors", label: "Sectors", rows: sectors, sectors: true },
  ].filter((t) => t.rows.length);
  if (!TAB.some((t) => t.id === state.tab)) state.tab = TAB[0].id;
  const range = (r) => { // high and low of the day, when the data confirms them
    const g = r.src?.range, at = (iso) => homeTime(Date.parse(iso));
    return g && r.t?.on === "today" ? ` High of the day ${fmtLevel(g.high)} at ${at(g.high_at)}, low ${fmtLevel(g.low)} at ${at(g.low_at)}.` : "";
  };

  root.innerHTML = `
    ${usNote(by)}
    ${todayStrip(m, by)}
    <div class="mk-row" style="--rows:${Math.max(...TAB.map((t) => (t.sectors ? (t.rows.length * 34) / 46 : t.rows.length))).toFixed(2)}">
      <section class="pane p-mkts" aria-label="Markets">
        <div class="tabrow"><div class="tabs" role="tablist" id="mk-t"></div><button class="info-btn" data-info="info-mk" data-info-title="These figures" aria-label="Explain these figures">i</button></div>
        <div class="info" id="info-mk">Last = the latest value, with its time below: a clock time (Berlin) while that market trades, otherwise the day of the close. 1 day = the change from the close before (yields in basis points: 1 basis point is 0.01 percentage points). The dot shows that move against a normal day for that market: the middle of the line is no change, the grey band is an ordinary day, and a blue dot means beyond twice a normal day, which happens on about 1 day in 20. Tap the period at the top of the column to see the change over a week, a month or the year so far. Yields from official sources can lag by a day. <b>Top moves</b> starts with the market of the headline, then comes the largest move against a normal day. The number on the tab counts moves beyond twice a normal day.</div>
        <div id="mk-table"></div>
      </section>
      <section class="pane p-sel" aria-label="Selected market"><div class="ph"><h2>Selected</h2><button class="info-btn" data-info="sel-src" data-info-title="Source" aria-label="Source of this price" hidden>i</button></div><div class="info" id="sel-src"></div><div class="detail" id="sel"></div></section>
    </div>
    <span class="sr" id="sel-say" aria-live="polite"></span>
    ${ndxPane(by)}
    <div class="foot"><span><kbd>/</kbd> find</span><span><kbd>←</kbd> <kbd>→</kbd> switch table</span><span><kbd>↑</kbd> <kbd>↓</kbd> move</span><span><kbd>esc</kbd> clear</span></div>
    ${dqLine(m)}`;
  drawNdx(by);

  root.querySelector(".today")?.addEventListener("click", (e) => { const b = e.target.closest("button[data-pick]"); if (b) ctx.pick(b.dataset.pick); });
  const tabsEl = $("#mk-t"), table = $("#mk-table"), selEl = $("#sel");
  let list = [], token = 0;

  const move = (r, per) => {
    const v = r.chg[per];
    return r.kind === "yield" ? { txt: sgnBp(v), v } : { txt: sgnPct(v, per === "1d" ? 2 : 1), v };
  };
  const drawTabs = () => {
    tabsEl.innerHTML = TAB.map((t) => `<button role="tab" aria-selected="${t.id === state.tab}" class="${t.id === state.tab ? "on" : ""}" data-t="${t.id}">${t.label}${t.badge ? `<b>${t.badge}</b>` : ""}</button>`).join("");
    const on = $(".on", tabsEl); // keep the chosen tab in view when the row scrolls sideways
    if (on && tabsEl.scrollWidth > tabsEl.clientWidth) tabsEl.scrollLeft = Math.max(0, on.offsetLeft - (tabsEl.clientWidth - on.offsetWidth) / 2);
  };
  const drawTable = () => {
    const t = TAB.find((x) => x.id === state.tab);
    list = t.rows;
    const perLabel = (PER.find(([k]) => k === state.per) || PER[0])[1], winLabel = (WIN.find(([k]) => k === state.window) || WIN[0])[1];
    if (t.sectors) {
      const key = { "1d": "rel_1d", "5d": "rel_5d", "20d": "rel_20d" }[state.window];
      list = [...t.rows].sort((a, b) => (b.s[key] ?? 0) - (a.s[key] ?? 0));
      const top = Math.max(0.0001, ...list.map((r) => Math.abs(r.s[key] ?? 0))) * 1.05;
      table.innerHTML = `<div class="mrow sec th"><span>Sector</span><span class="n" style="text-align:center">behind · ahead</span><span class="n"><button data-cycle="win" aria-label="Change the period">${winLabel}${icon("chev-down", 14)}</button></span></div>` +
        list.map((r, i) => { const v = r.s[key], w = Math.min(50, (Math.abs(v ?? 0) / top) * 50); return `<button class="mrow sec" data-i="${i}"><span class="nm">${esc(r.name)}${srcMark(r.src)}</span><span class="dv"><i style="left:${v >= 0 ? 50 : 50 - w}%;width:${w}%;background:var(--${v >= 0 ? "up" : "down"})"></i></span><span class="n ${cls(v)}">${sgnPct(v, 2)}</span></button>`; }).join("");
    } else if (t.rates) {
      table.innerHTML = `<div class="mrow rate th"><span>Yield</span><span class="n">Last</span><span class="n"><button data-cycle="per" aria-label="Change the period">${perLabel}${icon("chev-down", 14)}</button></span></div>` +
        list.map((r, i) => { const d = move(r, state.per); return `<button class="mrow rate" data-i="${i}"><span class="nm">${rowName(r, esc(r.sub || ""))}</span><span class="n">${r.last}${asof(r)}</span><span class="n ${cls(d.v)}">${d.txt}</span></button>`; }).join("");
    } else {
      const today = t.id === "unusual";
      table.innerHTML = `<div class="mrow q th"><span>Market</span><span class="n">Last</span><span class="n">${today ? "1 day" : `<button data-cycle="per" aria-label="Change the period">${perLabel}${icon("chev-down", 14)}</button>`}</span><span class="n" style="text-align:center"><span class="long">vs a normal day</span><span class="short">vs normal</span></span><span class="n x"></span></div>` +
        list.map((r, i) => { const d = move(r, today ? "1d" : state.per), x = Math.abs(r.x ?? 0), far = x >= 2, s = Math.max(-4, Math.min(4, r.x ?? 0));
          return `<button class="mrow q" data-i="${i}"><span class="nm">${rowName(r, r.first ? "headline" : esc(r.sub || ""))}</span><span class="n">${r.last}${asof(r)}</span><span class="n ${cls(d.v)}">${d.txt}</span><span class="ax" aria-hidden="true"><i class="${far ? "far" : ""}" style="left:${50 + s * 12.5}%"></i></span><span class="n x ${far ? "far" : "mu"}">${r.x == null ? "–" : `${x.toFixed(1)}×`}</span></button>`; }).join("") +
        (t.quiet ? `<div class="more-row">No move is beyond twice a normal day.</div>` : "");
    }
  };

  let announced = null; // the live region speaks only when the choice changes, not on the first draw
  const select = (i, scroll = false) => {
    const rows = $$("button.mrow[data-i]", table);
    rows.forEach((b) => { b.classList.toggle("sel", +b.dataset.i === i); b.setAttribute("aria-current", +b.dataset.i === i ? "true" : "false"); });
    const r = list[i];
    if (!r) { selEl.innerHTML = ""; return; }
    if (scroll) rows[i]?.scrollIntoView({ block: "nearest" });
    state.sel = r.key;
    if (announced !== null && announced !== r.key) $("#sel-say").textContent = `${r.name} selected`;
    announced = r.key;
    drawSource(r);
    drawSelected(r);
  };

  // source, time, cross-check and flags of the chosen price, behind the "i" of the panel
  const drawSource = (r) => {
    const lines = srcLines(r.src);
    $("#sel-src").innerHTML = lines.map((l) => `<p>${esc(l)}</p>`).join("");
    $(".p-sel .info-btn").hidden = !lines.length;
  };
  const flagNote = (r) => (srcFlags(r.src).length ? `<p class="flag-note">${srcMark(r.src)} ${esc(srcFlags(r.src).map((f) => flagText(r.src, f)).join(" · "))}</p>` : "");

  const drawSelected = async (r) => {
    const my = ++token;
    if (r.kind === "sector") {
      const s = r.s, key = { "1d": "rel_1d", "5d": "rel_5d", "20d": "rel_20d" }[state.window], v = s[key];
      const span = { "1d": r.t.on || "in the last session", "5d": "over 5 days", "20d": "over 20 days" }[state.window];
      const flow = s.shift == null ? "" : ` Its share of traded dollar volume is ${s.shift >= 0 ? "up" : "down"} ${Math.abs(s.shift * 100).toFixed(1)} percentage points against its 20-day average, so trading is moving ${s.shift >= 0 ? "into" : "out of"} it.`;
      selEl.innerHTML = `<div class="t"><b>${esc(r.name)}</b><span class="n ${cls(v)}">${sgnPct(v, 2)}</span></div><p>${v >= 0 ? "Ahead of" : "Behind"} the S&amp;P 500 by ${Math.abs(v * 100).toFixed(2)} percentage points ${span}.${flow} Phase on the rotation map: ${esc(s.quadrant)}.</p>${flagNote(r)}<div id="sel-chart"></div>${goLink(volHref(r.ticker), "Volatility detail")}`;
      chartFor(r, my, `${r.ticker} fund price`);
      return;
    }
    const yld = r.kind === "yield", d1 = r.chg["1d"], x = Math.abs(r.x ?? 0);
    let text;
    if (yld) {
      text = d1 == null ? "No change available." : `The yield ${d1 < 0 ? "fell" : "rose"} ${Math.abs(d1).toFixed(1)} basis points ${r.t.on}, which is ${(Math.abs(d1) / 100).toFixed(3)} of a percentage point.${r.day ? ` It usually moves about ±${r.day.toFixed(1)} basis points a day, so this ${r.t.live ? "is" : "was"} ${x.toFixed(1)} times a normal day${x >= 2 ? ": unusual" : ""}.` : ""}`;
    } else {
      text = d1 == null ? "No change available." : `${d1 < 0 ? "Fell" : "Rose"} ${Math.abs(d1 * 100).toFixed(2)}% ${r.t.on}${r.t.live ? " so far" : ""}.${r.day ? ` It usually moves about ±${(r.day * 100).toFixed(2)}% a day, so this ${r.t.live ? "is" : "was"} ${x.toFixed(1)} times a normal day${x >= 2 ? ": unusual" : ""}.` : ""}${range(r)}`;
    }
    selEl.innerHTML = `<div class="t"><b>${esc(r.name)}</b><span class="n">${r.last}</span><span class="n ${cls(d1)}">${yld ? sgnBp(d1) : sgnPct(d1, 2)}</span></div><p>${text}</p>${flagNote(r)}<div id="sel-chart"></div>${r.ticker && by[r.ticker] ? goLink(volHref(r.ticker), "Volatility detail") : ""}`;
    chartFor(r, my, yld ? `${r.name} yield` : `${r.name}`);
  };

  // chart: the price history already in the data for this asset; none if it has none
  const chartFor = async (r, my, label) => {
    const el = $("#sel-chart");
    const fromSpark = () => { if (el && r.spark?.length > 1) miniChart(el, { values: r.spark, fill: true, label: "last 60 trading days", fmt: r.kind === "yield" ? (v) => `${v.toFixed(2)}%` : undefined }); };
    if (!r.ticker) return fromSpark();
    try {
      const d = await getJSON(`data/market/${safeFile(r.ticker)}.json`);
      if (my !== token || !$("#sel-chart")) return;
      const n = 90, dates = d.series.dates.slice(-n), close = d.series.close.slice(-n);
      miniChart($("#sel-chart"), { values: close, dates, fill: true, label: `${label} · 90 trading days` });
    } catch (e) { if (my === token) fromSpark(); }
  };

  const show = (id, pick = 0) => {
    state.tab = id; drawTabs(); drawTable(); select(pick);
  };
  tabsEl.addEventListener("click", (e) => { const b = e.target.closest("button[data-t]"); if (b) show(b.dataset.t); });
  table.addEventListener("click", (e) => {
    const c = e.target.closest("button[data-cycle]");
    if (c) {
      const keep = state.sel;
      if (c.dataset.cycle === "per") state.per = PER[(PER.findIndex(([k]) => k === state.per) + 1) % PER.length][0];
      else state.window = WIN[(WIN.findIndex(([k]) => k === state.window) + 1) % WIN.length][0];
      drawTable();
      const i = list.findIndex((r) => r.key === keep);
      select(i < 0 ? 0 : i);
      return;
    }
    const b = e.target.closest("button.mrow[data-i]"); if (b) select(+b.dataset.i);
  });
  table.addEventListener("focusin", (e) => { const b = e.target.closest("button.mrow[data-i]"); if (b && !b.classList.contains("sel")) select(+b.dataset.i); });

  const order = () => TAB.map((t) => t.id);
  ctx = {
    next: (d) => { const o = order(), i = (o.indexOf(state.tab) + d + o.length) % o.length; show(o[i]); },
    move: (d) => { const rows = $$("button.mrow[data-i]", table), i = rows.findIndex((r) => r.classList.contains("sel")); const n = Math.max(0, Math.min(rows.length - 1, i + d)); select(n, true); },
    pick: (key) => {
      for (const t of TAB) {
        const k = t.rows.findIndex((r) => r.key === key);
        if (k < 0) continue;
        if (t.sectors) { state.tab = t.id; drawTabs(); drawTable(); select(Math.max(0, list.findIndex((r) => r.key === key))); } else show(t.id, k);
        $("#sel")?.scrollIntoView({ block: "nearest", behavior: "smooth" });
        return true;
      }
      return false;
    },
    find: (q) => {
      const s = q.trim().toLowerCase(); if (!s) return false;
      for (const t of TAB) {
        const k = t.rows.findIndex((r) => r.name.toLowerCase().includes(s) || (r.ticker || "").toLowerCase().includes(s));
        if (k >= 0) {
          if (t.sectors) { state.tab = t.id; drawTabs(); drawTable(); select(Math.max(0, list.findIndex((r) => r.key === t.rows[k].key))); return true; }
          show(t.id, k); return true;
        }
      }
      return false;
    },
  };
  drawTabs(); drawTable();
  // the biggest move is selected first, like the mock-up
  select(0);
  if (pendingFind) { const q = pendingFind; pendingFind = null; ctx.find(q); }
}

/** The time of a price, small, under the figure. */
const asof = (r) => (r.t?.label ? `<small class="as${r.t.live ? " live" : ""}">${r.t.label}</small>` : "");

/** One line while US markets are shut: whose prices are from the last close. Nothing while they trade. */
function usNote(by) {
  const a = by["^GSPC"] || by.SPY, t = a && priceTime(a);
  if (!t || t.live || !t.label) return "";
  const now = tzParts(Date.now(), "America/New_York"), at = (h, mi) => homeTime(zonedToUtc(now.y, now.mo, now.d, h, mi, "America/New_York"));
  const rest = `US stocks trade from ${at(9, 30)} to ${at(16, 0)} Berlin time. Open markets update every 30 minutes.`;
  return `<p class="usnote"><b>US prices: ${t.on === "today" ? "today’s close" : `close ${t.on}`}.</b><button type="button" class="info-btn" data-tip="${esc(rest)}" data-tip-title="US prices" aria-label="When US prices update">i</button></p>`;
}

/** Top strip: the main indices, VIX, the 10-year yield and how many sectors are up. Figures come straight from market.json. */
function todayStrip(m, by) {
  const tile = (key, label, val, chg, txt, sub, item) => {
    const when = item ? asof({ t: priceTime(item) }) : "";
    const inner = sub ? `<span class="th2"><span class="tl">${label}</span><span class="n tv">${val}</span></span>${sub}${when}` : `<span class="tl">${label}</span><span class="n tv">${val}</span>${txt ? `<span class="n ${cls(chg)}">${txt}</span>` : ""}${when}`;
    // the line of the last 60 days along the lower edge; a tile without one keeps the same room
    const line = !sub && item?.spark?.length > 1 ? `<span class="tsp" aria-hidden="true">${spark(item.spark, "var(--mute)", 22)}</span>` : "";
    return `<button class="tt" data-pick="${esc(key)}">${inner}${line}</button>`;
  };
  const px = (t, label) => { const a = by[t]; return a && a.ret_1d != null ? tile(t, label, fmtLevel(a.last), a.ret_1d, sgnPct(a.ret_1d, 2), "", a) : ""; };
  const r = m.regime || {};
  const vix = r.vix != null ? tile("^VIX", "VIX", num(r.vix, 1), r.vix_change_1d, r.vix_change_1d == null ? "–" : `${sgn(r.vix_change_1d, 1)} pt`, "", by["^VIX"]) : "";
  const y10 = (m.world || []).flatMap((c) => c.items).find((i) => i.kind === "yield" && i.key === "US10Y" && !i.missing);
  const rate = y10 ? tile("US10Y", "US 10Y yield", `${y10.last.toFixed(2)}%`, y10.chg_1d, sgnBp(y10.chg_1d), "", y10) : "";
  const sec = m.assets.filter((a) => a.group === "Sectors" && a.ret_1d != null).sort((a, b) => b.ret_1d - a.ret_1d);
  let breadth = "";
  if (sec.length >= 4) {
    const up = sec.filter((a) => a.ret_1d > 0).length;
    breadth = tile(sec[0].ticker, "Sectors", `${up}/${sec.length} up`, null, "", `<small class="${cls(sec[0].ret_1d)}">${esc(shortName(sec[0].ticker))} ${sgnPct(sec[0].ret_1d, 1)}</small><small class="${cls(sec.at(-1).ret_1d)}">${esc(shortName(sec.at(-1).ticker))} ${sgnPct(sec.at(-1).ret_1d, 1)}</small>`, sec[0]);
  }
  const tiles = [px("^GSPC", "S&amp;P 500"), px("^NDX", "Nasdaq-100"), px("DIA", "Dow (DIA)"), px("IWM", "Russell 2000 (IWM)"), vix, rate, breadth].filter(Boolean).join("");
  return tiles ? `<section class="today fade-x" aria-label="Main markets">${tiles}</section>` : "";
}

// ------------------------------------------------------------------ price with expected ranges (overview and volatility)
/** Close, 20-day average, ±1σ and ±2σ bands and the cone of the next month. `opts` goes on to lineChart. */
function rangeChart(el, a, d, days, opts = {}) {
  const s = d.series, n = Math.min(days, s.dates.length), st = s.dates.length - n;
  const cut = (arr) => arr.slice(st);
  const pad = (arr) => [...arr, ...Array(d.cone.dates.length).fill(null)];
  const lead = (arr) => [...Array(n - 1).fill(null), cut(s.close).at(-1), ...arr];
  const ink = cssVar("--ink"), mute = cssVar("--mute");
  lineChart(el, {
    dates: [...cut(s.dates), ...d.cone.dates], height: 300, yFormat: price, legend: false,
    ranges: [
      { name: "±2σ band", upper: pad(cut(s.up2)), lower: pad(cut(s.lo2)), color: ink, opacity: 0.05 },
      { name: "±1σ band", upper: pad(cut(s.up1)), lower: pad(cut(s.lo1)), color: ink, opacity: 0.08 },
      { name: "95% next month", upper: lead(d.cone.up2), lower: lead(d.cone.lo2), color: mute, opacity: 0.10 },
      { name: "68% next month", upper: lead(d.cone.up1), lower: lead(d.cone.lo1), color: mute, opacity: 0.16 },
    ],
    series: [
      { name: a.name, values: pad(cut(s.close)), color: ink, width: 1.75 },
      { name: "20-day avg", values: pad(cut(s.mid)), color: mute, width: 1, dash: "3 4" },
    ],
    ...opts,
  });
}
const rangeLegend = () => `<div class="rlg">${[["close", "Close"], ["avg", "20-day average"], ["s1", "±1σ"], ["s2", "±2σ"], ["cone", "Next-month cone"]].map(([k, l]) => `<span><i class="k-${k}"></i>${l}</span>`).join("")}</div>`;

/** The Nasdaq 100 pane of the overview. Figures come from market.json, the chart from the asset's own file. */
function ndxPane(by) {
  const a = by[NDX];
  if (!a) return "";
  state.ndxDays ??= matchMedia("(max-width: 760px)").matches ? 126 : 252;
  const r1 = a.range_month_1s || [];
  return `<section class="pane p-ndx" id="ndx">
    <div class="ph"><h2>Nasdaq 100 · price with expected ranges</h2><button class="info-btn" data-info="info-ndx" data-info-title="Price with expected ranges" aria-label="Explain">i</button><span class="r" id="ndx-meta"></span></div>
    <div class="info" id="info-ndx">${RANGE_INFO}</div>
    <div class="ndx-top"><div class="ndx-q"><b class="n">${fmtLevel(a.last)}</b><span class="n ${cls(a.ret_1d)}">${sgnPct(a.ret_1d, 2)}</span></div>${seg("ndx-days", [[126, "6M"], [252, "1Y"], [504, "2Y"]], state.ndxDays, true)}</div>
    <div class="figs3">
      <div><span class="k">A normal day</span><span class="v">${pm(a.sigma_day, 2)}</span></div>
      <div><span class="k">Next month, 68% likely</span><span class="v">${r1.length ? `${whole(r1[0])}–${whole(r1[1])}` : "–"}</span></div>
      <div><span class="k">Volatility level</span><span class="v">${level(a.rv_pct_1y)[1]}</span></div>
    </div>
    <div class="ndx-body"><div id="ndx-chart"></div>${rangeLegend()}${goLink(volHref(NDX), "Volatility detail")}</div>
  </section>`;
}
function drawNdx(by) {
  const box = $("#ndx");
  if (!box) return;
  let d = null;
  const draw = () => rangeChart($("#ndx-chart", box), by[NDX], d, state.ndxDays);
  bindSeg("ndx-days", (k) => { state.ndxDays = +k; if (d) draw(); });
  getJSON(`data/market/${safeFile(NDX)}.json`).then((file) => {
    if (!box.isConnected) return; // left while it loaded
    d = file;
    $("#ndx-meta", box).textContent = `daily closes to ${fmtDate(d.series.dates.at(-1))}`;
    draw();
  }).catch(() => box.remove()); // no file, no pane
}

/** Is this the first word of a market's name on the page ("dow")? Then the market comes before a ticker. */
export async function isMarketWord(q) {
  const s = q.trim().toLowerCase();
  let m = M;
  try { m ||= await getJSON("data/market.json"); } catch { return false; }
  const names = [...m.assets.map((a) => a.name), ...(m.world || []).flatMap((c) => c.items.map((i) => i.name)), ...Object.values(m.short_names || {})];
  return names.some((n) => n && n.toLowerCase().split(/[\s(\-]/)[0] === s);
}

/** Find from the header: returns true when something was found / opened. */
export async function marketFind(q, { commit = false, onOverview = false } = {}) {
  const s = q.trim().toLowerCase();
  if (!s) return false;
  if (onOverview && ctx) { if (ctx.find(q)) return true; }
  if (!commit) return false;
  let m = M; try { m ||= await getJSON("data/market.json"); } catch { return false; }
  const a = m.assets.find((x) => x.name.toLowerCase().includes(s) || x.ticker.toLowerCase().includes(s));
  if (a) { location.hash = volHref(a.ticker); return true; }
  return false;
}
export function marketKeys(key) {
  if (!ctx) return false;
  if (key === "ArrowRight") ctx.next(1); else if (key === "ArrowLeft") ctx.next(-1);
  else if (key === "ArrowDown") ctx.move(1); else if (key === "ArrowUp") ctx.move(-1);
  else return false;
  return true;
}
export const hasOverview = () => !!ctx;

// ------------------------------------------------------------------ rotation
function rotation(root, m) {
  const qc = QCOLOR();
  const intra = m.intraday;
  const barMs = barInstant(intra), oldBar = Number.isFinite(barMs) && homeDate(barMs) !== homeDate(Date.now());
  const sectors = [...m.sectors].sort((a, b) => b.score - a.score);
  const leg = (list) => (list.length > 3 ? (list.includes("XLV") ? "Defensives" : "Cyclicals") : list.map(fullName).join(" + "));
  root.innerHTML = `
    <div class="split rt-row">
      <section class="card fillcard">${head("Rotation map", { meta: "vs S&P 500 · 8 weeks", info: "Right = the sector is beating the S&P 500 on trend. Up = that lead is growing. Sectors usually cycle clockwise: Improving → Leading → Weakening → Lagging. The faint trail shows the past weeks. Tap a sector to hold its tooltip." })}
        <div id="rt-map"></div></section>
      <section class="card">${head("Flows", { meta: priceTime(m.assets.find((a) => a.group === "Sectors")).label || "ranked", info: "Ranked by the return of the last session vs the S&P 500 plus the change in share of sector dollar volume (percentage points vs 20-day average). Activity = volume vs normal for this time of day." })}
        <div class="rows-head fl"><span>Sector</span><span class="r">vs S&amp;P</span><span class="r">Share</span><span class="r x">Activity</span></div>
        <div class="rows">${sectors.map((s) => `<a class="row link fl" href="${volHref(s.ticker)}">
          <div class="title-row"><span class="dot" style="background:${qc[s.quadrant] || cssVar("--mute")}"></span><div class="fl-nm"><div class="nm-main">${esc(shortName(s.ticker))}</div><div class="sub mono">${s.ticker} · ${s.quadrant}</div></div></div>
          <div class="r ${cls(s.rel_1d)}">${sgnPct(s.rel_1d, 2)}<small>5D ${sgnPct(s.rel_5d)}</small></div>
          <div class="r ${cls(s.shift)}">${s.shift == null ? "–" : `${sgn(s.shift * 100)}pp`}</div>
          <div class="r x ${(s.tod_rvol ?? s.rvol) >= 1.5 ? "hot" : ""}">${num(s.tod_rvol ?? s.rvol, 1)}×</div></a>`).join("")}</div>
      </section>
    </div>
    <section class="card mt">${head(oldBar ? "Last session vs S&P 500" : "Today vs S&P 500", { meta: intra ? `${oldBar ? `${longDate(homeDate(barMs))} · ` : ""}${intra.home.last} ${intra.home.zone}` : "", info: "Each sector's return since yesterday's close minus the S&P 500's, for today's three leaders and three laggards. Refreshed every 30 minutes during US trading hours." })}<div id="rt-intra"></div></section>
    <section class="card mt">${head("Risk appetite", { meta: "5 days", info: "Long/short spreads. The bar shows how unusual the 5-day move is compared with the past year (centre = typical, ends = 3σ). Beyond 2σ is rare." })}
      <div class="rows">${m.spreads.map((s) => `<div class="row rk">
        <div class="rk-nm"><div class="nm-main">${esc(s.name)}</div><div class="sub">${esc(leg(s.long))} vs ${esc(leg(s.short))}</div></div>
        <div class="r ${cls(s.d5)}">${sgnPct(s.d5)}<small>1D ${sgnPct(s.d1)}</small></div>
        <div>${zbar(s.z5)}<div class="sub rk-w ${Math.abs(s.z5 ?? 0) >= 2 ? "hot" : ""}">${Math.abs(s.z5 ?? 0) >= 2 ? "rare" : Math.abs(s.z5 ?? 0) >= 1 ? "notable" : "typical"}</div></div></div>`).join("")}</div>
    </section>`;
  rotationChart($("#rt-map"), {
    fill: true, colors: qc,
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
    <section class="pane" id="vd">
      <div class="vd-h"><div class="vd-id"><h2 id="vd-name"></h2><div class="nm" id="vd-title"></div></div>${seg("vd-days", [[126, "6M"], [252, "1Y"], [504, "2Y"]], state.days, true)}</div>
      <div class="pad">
        <div class="stats" id="vd-stats"></div>
        <div class="vd-charts">
          ${headInline("Price with expected ranges", RANGE_INFO)}${rangeLegend()}<div id="vd-price"></div>
          <div class="vd-pair"><div>${headInline("Each day vs a normal day", "Each bar is that day's move divided by the normal daily move at the time. Blue bars are beyond 2× normal: about 1 day in 20 if markets behaved normally.")}<div id="vd-moves"></div></div>
          <div>${headInline("Normal daily move over time", "Typical daily move (20-day realized volatility, shown per day) against its 1-year average (dashed) and normal range of ±2 standard deviations (band). Above the band = unusually turbulent.")}<div id="vd-rv"></div></div></div>
        </div>
      </div>
      <div class="info" id="vd-cone-i">Normal daily move measured over different windows, past 5 years. Line = min–max, box = middle half, tick = median, dot = now.</div>
      <details class="more"><summary><span class="sum-i">Volatility by horizon<button type="button" class="info-btn" data-info="vd-cone-i" data-info-title="Volatility by horizon" aria-label="Explain volatility by horizon">i</button></span></summary><div id="vd-cone"></div></details>
    </section>
    <section class="card mt">
      ${head("All assets", { info: "Line 1: the last one-day move and how big it is compared with a normal day. Line 2: bar = normal range of volatility over the past year, tick = average, dot = now (blue above the range, grey below). Right: normal daily move." })}
      ${chips("vm-group", [["All", "All"], ...m.groups.map((g) => [g, g])], state.group)}
      <div class="rows" id="vm-rows"></div>
      <div class="more-wrap" id="vm-more"></div>
    </section>`;
  const groups = $("#vm-group");
  groups.classList.add("fade-x"); // one sideways strip on the phone
  const on = $(".on", groups);
  if (on && groups.scrollWidth > groups.clientWidth) groups.scrollLeft = Math.max(0, on.offsetLeft - (groups.clientWidth - on.offsetWidth) / 2);
  bindSeg("vd-days", (k) => { state.days = +k; detail(m, state.asset); });
  bindSeg("vm-group", (k) => { state.group = k; rowsList(m); });
  rowsList(m);
  detail(m, ticker);
}

let hid = 0;
function headInline(title, info) {
  const id = `hi-${++hid}`;
  return `<div class="sub-h"><h3>${title}</h3><button class="info-btn" data-info="${id}" aria-label="Explain">i</button></div><div class="info" id="${id}">${info}</div>`;
}

function rowsList(m) {
  const rows = m.assets.filter((a) => state.group === "All" || a.group === state.group);
  // on the phone the first 12, the rest one tap away (the chosen one stays visible, see the stylesheet)
  $("#vm-rows").innerHTML = rows.map((a, k) => `<div class="vrow ${a.ticker === state.asset ? "sel" : ""} ${capCls(k, rows.length, 12)}" data-grp="vm" data-a="${esc(a.ticker)}" tabindex="0" role="button">
    <div class="l1"><div class="nm-main">${esc(a.name)}<span class="tk">${esc(tk(a.ticker))}</span>${lvlBadge(a.rv_pct_1y)}</div>
      <div class="r"><span class="${cls(a.ret_1d)}">${sgnPct(a.ret_1d, 2)}</span> <span class="faint">·</span> ${Math.abs(a.sigma_move ?? 0) >= 2 ? `<span class="sig">${xNormal(a.sigma_move)}</span>` : xNormal(a.sigma_move)}</div></div>
    <div class="l2">${rangeBar(a)}<span class="cap2">${pm(a.sigma_day, 2)}/day</span></div></div>`).join("");
  $("#vm-more").innerHTML = more("vm", rows.length, rows.length, { phone: 12 });
  const open = (r) => {
    history.replaceState(null, "", volHref(r.dataset.a));
    detail(m, r.dataset.a);
    $("#vd").scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth", block: "start" });
  };
  $$("#vm-rows .vrow").forEach((r) => {
    r.onclick = () => open(r);
    r.onkeydown = (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); open(r); } };
  });
}
const STACKED = typeof matchMedia === "function" ? matchMedia("(max-width: 940px)") : { matches: false }; // the three volatility charts in one column
STACKED.addEventListener?.("change", () => { if (M && state.asset && $("#vd-price")) detail(M, state.asset); });
const lvlBadge = (p) => { const [k, l] = level(p); return `<span class="lvl ${k}">${l}</span>`; };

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
  const d = await getJSON(`data/market/${safeFile(ticker)}.json`);
  if (state.asset !== ticker || !$("#vd-price")) return; // a newer pick won, or the page was left
  const h1 = $("#vd-h1"); if (h1) h1.innerHTML = volLine(m, ticker);
  $("#vd-name").textContent = tk(a.ticker);
  $("#vd-title").innerHTML = `${esc(a.name)} <span class="n">${price(a.last)}</span> <span class="n ${cls(a.ret_1d)}">${sgnPct(a.ret_1d, 2)}</span>`;
  const big = Math.abs(a.sigma_move ?? 0) >= 2;
  const r1 = a.range_month_1s || [], r2 = a.range_month_2s || [];
  const rvDay = a.rv == null ? null : a.rv / SQ252;
  const lv = level(a.rv_pct_1y)[1];
  const vsNormal = a.rv == null || a.rv_mean == null ? "" : a.rv > a.rv_high ? "above its normal range" : a.rv < a.rv_low ? "below its normal range" : `${Math.round((a.rv / a.rv_mean - 1) * 100) >= 0 ? "+" : "−"}${Math.abs(Math.round((a.rv / a.rv_mean - 1) * 100))}% vs 1-year average`;
  $("#vd-stats").innerHTML = `
    ${stat("Last move", xNormal(a.sigma_move), `${priceTime(a).label ? `${priceTime(a).label} · ` : ""}${big ? "beyond 2× a normal day" : "an ordinary day"}`, { klass: big ? "hot" : "" })}
    ${stat("A normal day", pm(a.sigma_day, 2), `week ${pm(a.sigma_week, 1)} · month ${pm(a.sigma_month, 1)}`)}
    ${stat("Next month, 68% likely", r1.length ? `${price(r1[0])}–${price(r1[1])}` : "–", r2.length ? `95% likely: ${price(r2[0])}–${price(r2[1])}` : "")}
    ${stat("Volatility level", lv, `${pm(rvDay, 2)} a day · ${vsNormal} · ${pct(a.rv, 0)} a year`)}
    ${stat("Big days in a year", `${a.two_sigma_days_1y ?? "–"}`, `about ${a.two_sigma_days_expected ?? "–"} expected${(a.two_sigma_days_1y ?? 0) > 1.5 * (a.two_sigma_days_expected ?? 99) ? " · fat tails" : ""}`)}`;

  // three charts, one crosshair (by date). In one column they also share the timeline: the two lower ones leave the
  // month ahead empty and all plots have the same margins; side by side, the two lower ones match each other.
  const s = d.series;
  const n = Math.min(state.days, s.dates.length), st = s.dates.length - n;
  const cut = (arr) => arr.slice(st);
  const stacked = STACKED.matches, ahead = stacked ? d.cone.dates : [];
  const dates = [...cut(s.dates), ...ahead];
  const pad = (arr) => [...arr, ...Array(ahead.length).fill(null)];
  const daily = (arr) => arr.map((v) => (v == null ? null : v / SQ252));
  const ink = cssVar("--ink"), mute = cssVar("--mute"), note = cssVar("--note");
  // lineChart draws at 0.8 of the height on a narrow chart: 275 and 125 come out as 220 and 100 there
  const narrow = $("#vd-price").clientWidth < 520;
  const sync = chartGroup();
  rangeChart($("#vd-price"), a, d, state.days, { height: narrow ? 275 : 300, sync, align: stacked ? "low" : "", dateLabels: !stacked });
  lineChart($("#vd-moves"), {
    dates, sync, align: "low", dateLabels: !stacked, height: narrow ? 125 : stacked ? 120 : 180, legend: false, yFormat: (v) => `${v.toFixed(0)}×`, tipFormat: (v) => `${v.toFixed(1)}×`,
    bands: [{ y: 2, label: "+2×" }, { y: -2, label: "−2×" }],
    series: [{ name: "vs normal", values: pad(cut(s.move)), bars: true, color: cssVar("--axis"), colorFn: (v) => (Math.abs(v) >= 2 ? note : cssVar("--axis")) }],
  });
  lineChart($("#vd-rv"), {
    dates, sync, align: "low", height: narrow ? 150 : stacked ? 140 : 180, legend: false, yFormat: (v) => pct(v, 1), yMin: 0,
    ranges: [{ name: "Normal range", upper: pad(daily(cut(s.rv_high))), lower: pad(daily(cut(s.rv_low))), color: ink, opacity: 0.08 }],
    series: [
      { name: "Normal day", values: pad(daily(cut(s.rv))), color: ink },
      { name: "1y avg", values: pad(daily(cut(s.rv_mean))), color: mute, width: 1, dash: "3 4" },
    ],
  });
  cone(d.vol_cone);
}

function cone(c) {
  if (!c?.length) { $("#vd-cone").innerHTML = ""; return; }
  const dd = (v) => v / SQ252;
  const max = Math.max(...c.map((x) => Math.max(x.max, x.current))) * 1.05;
  const pos = (v) => `${(v / max) * 100}%`;
  $("#vd-cone").innerHTML = `<div class="rows">${c.map((x) => `
    <div class="row cone-row">
      <span class="sym">${x.window}d</span>
      <span class="cone"><span class="c-range" style="left:${pos(x.min)};width:calc(${pos(x.max)} - ${pos(x.min)})"></span><span class="c-iqr" style="left:${pos(x.p25)};width:calc(${pos(x.p75)} - ${pos(x.p25)})"></span><span class="c-med" style="left:${pos(x.median)}"></span><span class="rb-dot ${x.current > x.p75 ? "above" : x.current < x.p25 ? "below" : "inside"}" style="left:${pos(x.current)}"></span></span>
      <span class="r">${pm(dd(x.current), 2)}<small>${Math.round(x.percentile * 100)}th pct</small></span></div>`).join("")}</div>`;
}
