// Market ticker: a thin tape fixed to the bottom of the viewport, on the Market pages only.
// Built from market.json; scrolls right to left at a constant speed (the duration follows the measured width).
import { esc, cls, sgnPct } from "./util.js";
import { priceTime } from "./lead.js";

const SPEED = 50; // px per second
const lvl = (v) => (v == null ? "–" : v.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 }));
const bp = (v) => (v == null ? "–" : `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v).toFixed(Math.abs(v) >= 10 ? 0 : 1)} bp`);
let el = null, ro = null;

function groups(m) {
  const by = Object.fromEntries(m.assets.map((a) => [a.ticker, a]));
  const px = (a, sym) => a && a.ret_1d != null ? { sym: sym || a.ticker.replace("^", ""), last: lvl(a.last), chg: sgnPct(a.ret_1d, 2), v: a.ret_1d, t: priceTime(a) } : null;
  const world = (name) => (m.world || []).find((c) => c.name === name)?.items.filter((i) => !i.missing) || [];
  const wpx = (i) => ({ sym: i.name, last: lvl(i.last), chg: sgnPct(i.ret_1d, 2), v: i.ret_1d, t: priceTime(i) });
  const out = [
    ["Equities", world("Equities").map(wpx)],
    ["US ETFs", ["SPY", "QQQ", "IWM", "DIA"].map((t) => px(by[t]))],
    ["Volatility", [px(by["^VIX"], "VIX")]],
    ["Sectors", m.assets.filter((a) => a.group === "Sectors").map((a) => px(a))],
    ["Rates", (m.world || []).flatMap((c) => c.items).filter((i) => i.kind === "yield" && !i.missing).map((i) => ({ sym: i.name, last: `${i.last.toFixed(2)}%`, chg: bp(i.chg_1d), v: i.chg_1d, t: priceTime(i) }))],
    ["Dollar", [px(by["DX-Y.NYB"], "Dollar index")]],
    ["Commodities", world("Commodities").map(wpx)],
  ];
  return out.map(([g, rows]) => [g, rows.filter((r) => r && r.v != null)]).filter(([, rows]) => rows.length);
}

const html = (g) => g.map(([name, rows]) =>
  `<span class="tk-g">${esc(name)}</span>` + rows.map((r) => `<span class="tk-i"><b>${esc(r.sym)}</b><span class="n">${r.last}</span><span class="n ${cls(r.v)}">${r.chg}</span>${r.t.live || !r.t.label ? "" : `<small>${r.t.label}</small>`}</span>`).join("")).join("");

function fit() {
  const track = el?.querySelector(".tk-track"), half = track?.firstElementChild;
  if (!half) return;
  const w = half.getBoundingClientRect().width;
  if (w > 0) track.style.animationDuration = `${(w / SPEED).toFixed(1)}s`;
}

export function mountTicker(m) {
  const g = groups(m);
  if (!g.length) return unmountTicker();
  const body = html(g);
  if (!el) {
    el = document.createElement("section");
    el.className = "ticker";
    el.setAttribute("role", "marquee");
    el.setAttribute("aria-label", "Market ticker: latest values and one-day change");
    document.body.appendChild(el);
    ro = new ResizeObserver(fit);
    ro.observe(el);
  }
  el.innerHTML = `<div class="tk-track"><div class="tk-half">${body}</div><div class="tk-half" aria-hidden="true">${body}</div></div>`;
  document.body.classList.add("has-ticker");
  requestAnimationFrame(fit);
  document.fonts?.ready.then(fit);
}

export function unmountTicker() {
  ro?.disconnect(); ro = null;
  el?.remove(); el = null;
  document.body.classList.remove("has-ticker");
}
