// The market list: the overview table as tabs; a row opens the market view.
import { registerView } from "./router.js";
import { $, $$, esc, cls, sgnPct, capCls, more, edgeFade } from "./util.js";
import { loadMarket, findMarket, srcMark } from "./market-data.js";
import { leadCandidates, pickLead } from "./lead.js";
import { px } from "./charts-markets.js";
import { failed } from "./tiles.js";
import { swipeTabs, tabDeck } from "./swipe-tabs.js";
import { tickerHtml } from "./tickers.js";

const SUB = { Equities: "index", Commodities: "futures", Sectors: "sector", "US ETFs": "fund", "Cross-asset": "fund", Style: "fund", Volatility: "volatility" };
const PER = [["1d", "1 day"], ["5d", "1 week"], ["20d", "1 month"], ["ytd", "This year"]];
const WIN = [["1d", "1 day"], ["5d", "5 days"], ["20d", "20 days"]];
const INFO = "Last = the latest value, with its time below: a clock time (Berlin) while that market trades, otherwise the day of the close. 1 day = the change from the close before (yields in basis points: 1 basis point is 0.01 percentage points). The dot shows that move against a normal day for that market: the middle of the line is no change, the grey band is an ordinary day, and a blue dot means beyond twice a normal day, which happens on about 1 day in 20. Tap the period at the top of the column to see the change over a week, a month or the year so far. Yields from official sources can lag by a day. <b>Top moves</b> starts with the market of the headline, then comes the largest move against a normal day. The number on the tab counts moves beyond twice a normal day.";

const state = { per: "1d", win: "1d" }; // the chosen periods, kept while the page is open

/** The tabs with their rows; a tab without rows is left out. */
function tabsOf(m) {
  const now = Date.now(), head = pickLead(m, now);
  const all = leadCandidates(m, now);
  // the market of the headline first, then the rest by size against a normal day
  const ranked = (head ? [all.find((c) => c.id === head.id), ...all.filter((c) => c.id !== head.id)] : all).filter(Boolean);
  const big = ranked.filter((c) => c.x >= 2).length;
  const shown = ranked.filter((c, i) => i < 5 || c.x >= 2).slice(0, 10).length;
  const top = ranked.map((c) => ({
    r: findMarket(m, c.id), sub: head && c.id === head.id ? "headline" : c.a.kind === "yield" ? c.a.sub || "" : SUB[c.a.group] || "",
  }));
  const cat = (find) => {
    const c = (m.world || []).find(find);
    return (c?.items || []).filter((i) => !i.missing).map((i) => ({ r: findMarket(m, i.kind === "yield" ? i.key : i.ticker), sub: i.sub || "" })).filter((x) => x.r);
  };
  const sectors = (m.sectors || []).map((s) => ({ s, r: findMarket(m, s.ticker), name: m.short_names?.[s.ticker] || findMarket(m, s.ticker)?.name || s.ticker }));
  return [
    { id: "top", label: "Top moves", rows: top, shown, badge: big },
    { id: "equities", label: "Equities", rows: cat((c) => c.name === "Equities") },
    { id: "commodities", label: "Commodities", rows: cat((c) => c.name === "Commodities") },
    { id: "rates", label: "Rates", rows: cat((c) => c.items.some((i) => i.kind === "yield")), rates: true },
    { id: "fx", label: "FX", rows: cat((c) => c.name === "FX") },
    { id: "sectors", label: "Sectors", rows: sectors, sectors: true },
  ].filter((t) => t.rows.length);
}

const when = (t) => (t?.label ? `<small class="${t.live ? "live" : ""}">${esc(t.label)}</small>` : "");

function marketRow({ r, sub }, per, extra = "") {
  const x = Math.abs(r.x ?? 0), far = x >= 2, s = Math.max(-4, Math.min(4, r.a.sigma_move ?? 0));
  return `<a class="lrow mk-row ${extra}"${extra ? ' data-grp="mk-top"' : ""} href="${esc(r.href)}">
    <span class="mk-nm"><span class="nm">${esc(r.name)}</span><small>${srcMark(r.src)}${esc(sub)}</small></span>
    <span class="mk-last mono">${r.kind === "yield" ? esc(r.last) : px(r.a.last)}${when(r.t)}</span>
    <span class="n mono ${cls(r.chg[per])}">${r.chgText(per)}</span>
    <span class="mk-ax" aria-hidden="true"><i class="${far ? "far" : ""}" style="left:${50 + s * 12.5}%"></i></span>
    <span class="n mono mk-x ${far ? "note" : "sec"}">${r.x == null ? "–" : `${x.toFixed(1)}×`}</span></a>`;
}

const columns = (first, period) =>
  `<div class="mk-row mk-th" aria-hidden="true"><span>${first}</span><span class="n">Last</span><span class="n">${period}</span><span class="mk-c"><span class="mk-long">vs a normal day</span><span class="mk-short">vs normal</span></span><span class="mk-x"></span></div>`;

function marketTable(tab) {
  if (tab.id === "top") {
    const rows = tab.rows.map((x, k) => marketRow(x, "1d", capCls(k, tab.shown))).join("");
    return `${columns("Market", "1 day")}<div class="list">${rows}</div>${more("mk-top", tab.rows.length, tab.shown)}` +
      (tab.badge ? "" : '<p class="mk-quiet">No move is beyond twice a normal day.</p>');
  }
  const label = PER.find(([k]) => k === state.per)[1];
  return `${columns(tab.rates ? "Yield" : "Market", label)}<div class="list">${tab.rows.map((x) => marketRow(x, state.per)).join("")}</div>`;
}

function sectorTable(tab) {
  const key = `rel_${state.win}`, label = WIN.find(([k]) => k === state.win)[1];
  const list = [...tab.rows].sort((a, b) => (b.s[key] ?? 0) - (a.s[key] ?? 0));
  const top = Math.max(0.0001, ...list.map((x) => Math.abs(x.s[key] ?? 0))) * 1.05;
  const rows = list.map(({ s, r, name }) => {
    const v = s[key], w = Math.min(50, (Math.abs(v ?? 0) / top) * 50);
    const inner = `<span class="mk-nm"><span class="nm">${esc(name)}</span><small>${srcMark(r?.src)}${tickerHtml(s.ticker)}${r?.t.label ? ` · <span class="${r.t.live ? "live" : ""}">${esc(r.t.label)}</span>` : ""}</small></span>
      <span class="mk-last mono">${r ? px(r.a.last) : "–"}<small class="${cls(r?.d1)}">${r ? r.d1Text : "–"}</small></span>
      <span class="mk-dv" aria-hidden="true"><i class="${v >= 0 ? "" : "neg"}" style="left:${v >= 0 ? 50 : 50 - w}%;width:${w}%"></i></span>
      <span class="n mono ${cls(v)}">${sgnPct(v, 2)}</span>`;
    return r ? `<a class="lrow mk-row mk-sec" href="${esc(r.href)}">${inner}</a>` : `<div class="lrow mk-row mk-sec">${inner}</div>`;
  }).join("");
  return `<div class="mk-row mk-sec mk-th" aria-hidden="true"><span>Sector</span><span class="n">Last · 1 day</span><span class="mk-c">behind · ahead</span><span class="n">${label}</span></div><div class="list">${rows}</div>`;
}

function periodSeg(tab) {
  if (tab.id === "top") return "";
  const [list, on] = tab.sectors ? [WIN, state.win] : [PER, state.per];
  return `<div class="seg mk-per" role="group" aria-label="Period">${list.map(([k, label]) => `<button type="button" data-per="${k}" aria-pressed="${k === on}"><span>${label}</span></button>`).join("")}</div>`;
}

const address = (tab) => {
  const per = tab.sectors ? state.win : state.per;
  return `#/markets/list/${tab.id}${tab.id !== "top" && per !== "1d" ? `/${per}` : ""}`;
};

async function open(el, params, ctx) {
  ctx.setHead({ title: "Market list" });
  const m = await loadMarket().catch(() => null);
  if (ctx.signal.aborted) return;
  if (!m) { el.innerHTML = failed("No market data in this build yet."); return; }
  ctx.setHead({ title: "Market list", tags: m.synthetic ? ['<span class="synth">Synthetic data</span>'] : [] });
  const tabs = tabsOf(m);
  if (!tabs.length) { el.innerHTML = '<p class="none">No markets in this build.</p>'; return; }
  let tab = tabs.find((t) => t.id === params.tab) || tabs[0];
  if (params.per) {
    const known = (list) => list.some(([k]) => k === params.per);
    if (tab.sectors && known(WIN)) state.win = params.per;
    else if (!tab.sectors && tab.id !== "top" && known(PER)) state.per = params.per;
  }
  el.innerHTML = `<div class="mk-top"><div class="pills mk-tabs" data-swipe-tabs role="group" aria-label="Markets">${tabs.map((t) => `<button type="button" class="pill" data-tab="${t.id}" aria-pressed="${t === tab}">${t.label}${t.badge ? ` <span class="mk-badge mono">${t.badge}<span class="sr"> moves beyond twice a normal day</span></span>` : ""}</button>`).join("")}</div>
    <div class="mk-ctl"><div class="mk-seg"></div><button type="button" class="info-btn" data-info="mk-i-list" data-info-title="These figures" aria-label="Explain these figures">i</button><div class="info" id="mk-i-list">${INFO}</div></div></div>
    <div class="mk-table" data-swipe-body></div>`;
  const strip = $(".mk-tabs", el);
  edgeFade(strip);

  // each tab is drawn once and kept, so that its neighbour can come in under a finger
  const deck = tabDeck($(".mk-table", el), tabs.map((t) => t.id), (box, id) => {
    const t = tabs.find((x) => x.id === id);
    box.innerHTML = t.sectors ? sectorTable(t) : marketTable(t);
  }, { signal: ctx.signal });
  const draw = () => {
    $$("[data-tab]", strip).forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.tab === tab.id)));
    $(".mk-seg", el).innerHTML = periodSeg(tab);
    deck.show(tab.id);
  };
  const show = (t) => { tab = t; draw(); ctx.replace(address(tab)); };

  el.addEventListener("click", (e) => {
    const t = e.target.closest("[data-tab]"), p = e.target.closest("[data-per]");
    if (t) show(tabs.find((x) => x.id === t.dataset.tab));
    else if (p) {
      if (tab.sectors) state.win = p.dataset.per;
      else state.per = p.dataset.per;
      deck.drop(); // the period is in every tab's figures
      show(tab);
      $(`[data-per="${p.dataset.per}"]`, el)?.focus({ preventScroll: true });
    }
  }, { signal: ctx.signal });
  // left and right move the tabs
  document.addEventListener("keydown", (e) => {
    const d = { ArrowLeft: -1, ArrowRight: 1 }[e.key];
    if (!d || e.metaKey || e.ctrlKey || e.altKey || e.shiftKey || e.defaultPrevented) return;
    if (e.target.closest?.("input, textarea, select, #info-pop, #menu")) return;
    e.preventDefault();
    const held = strip.contains(document.activeElement);
    show(tabs[(tabs.indexOf(tab) + d + tabs.length) % tabs.length]);
    if (held) $('[aria-pressed="true"]', strip).focus({ preventScroll: true });
  }, { signal: ctx.signal });
  draw();
  swipeTabs(el, { signal: ctx.signal, deck }); // it also keeps the chosen tab in sight on the bar
}

export function initMarketList() {
  registerView({
    match: (parts) => (parts[0] === "markets" && parts[1] === "list" && parts.length <= 4 ? { tab: parts[2], per: parts[3] } : null),
    open,
  });
}
