// "All assets": every asset with its last move and where its volatility sits, filtered by group.
import { registerView } from "./router.js";
import { $, $$, esc, cls, sgnPct, level, capCls, more, edgeFade } from "./util.js";
import { loadMarket, findMarket, pm, srcMark } from "./market-data.js";
import { priceTime } from "./lead.js";
import { rangeBar, px } from "./charts-markets.js";
import { failed } from "./tiles.js";
import { swipeTabs, tabDeck } from "./swipe-tabs.js";
import { tickerHtml } from "./tickers.js";

const INFO = "Line 1: the last one-day move and how big it is compared with a normal day. Line 2: bar = normal range of volatility over the past year, tick = average, dot = now (blue above the range, grey below). Right: normal daily move.";

function rowHtml(m, a, k, n) {
  const t = priceTime(a), [kind, word] = level(a.rv_pct_1y), x = a.sigma_move == null ? null : Math.abs(a.sigma_move);
  return `<a class="mk-vrow ${capCls(k, n, 12)}" data-grp="mk-vol" href="${esc(findMarket(m, a.ticker).href)}">
    <span class="v-nm">${esc(a.name)}${srcMark(a.src)}</span><span class="v-tk">${tickerHtml(a.ticker, { label: a.ticker.replace("^", "") })}</span><span class="v-lvl ${kind}">${word}</span>
    <span class="v-last mono">${px(a.last)}</span><span class="v-when${t.live ? " live" : ""}">${esc(t.label)}</span>
    <span class="v-chg mono ${cls(a.ret_1d)}">${sgnPct(a.ret_1d, 2)}</span><span class="v-x mono${x >= 2 ? " note" : ""}">${x == null ? "–" : `${x.toFixed(1)}×`}</span>
    <span class="v-foot">${rangeBar(a)}<span class="v-day mono">${pm(a.sigma_day, 2)}/day</span></span></a>`;
}

function listHtml(m, group) {
  const rows = (m.assets || []).filter((a) => group === "All" || a.group === group);
  return `<div class="mk-vlist">${rows.map((a, k) => rowHtml(m, a, k, rows.length)).join("")}</div>${more("mk-vol", rows.length, rows.length, { phone: 12 })}`;
}

const HEAD = `<div class="mk-vhead" aria-hidden="true"><span class="v-nm">Asset</span><span class="v-tk"></span><span class="v-lvl">Level</span><span class="v-last">Last</span><span class="v-when">Time</span><span class="v-chg">1 day</span><span class="v-x">vs normal</span><span class="mk-bar-h">Volatility, past year</span><span class="v-day">Normal day</span></div>`;

async function open(el, { group }, ctx) {
  ctx.setHead({ title: "All assets" });
  const m = await loadMarket().catch(() => null);
  if (ctx.signal.aborted) return;
  if (!m) { el.innerHTML = failed("No market data in this build yet."); return; }
  ctx.setHead({ title: "All assets", tags: m.synthetic ? ['<span class="synth">Synthetic data</span>'] : [] });
  const groups = ["All", ...(m.groups || [])];
  let now = groups.includes(group) ? group : "All";
  if (group && now === "All") ctx.replace("#/markets/volatility");
  el.innerHTML = `<div class="mk-line"><div class="pills mk-groups" data-swipe-tabs role="group" aria-label="Group">${groups.map((g) => `<button type="button" class="pill" data-g="${esc(g)}" aria-pressed="${g === now}">${esc(g)}</button>`).join("")}</div>
    <button type="button" class="info-btn" data-info="mk-i-vol" data-info-title="All assets" aria-label="Explain these rows">i</button><div class="info" id="mk-i-vol">${INFO}</div></div>
    ${HEAD}<div class="mk-vbody" data-swipe-body></div>`;
  const pills = $(".mk-groups", el);
  edgeFade(pills);
  // each group is drawn once and kept, so that its neighbour can come in under a finger
  const deck = tabDeck($(".mk-vbody", el), groups, (box, g) => { box.innerHTML = listHtml(m, g); }, { signal: ctx.signal });
  deck.show(now);
  swipeTabs(el, { signal: ctx.signal, deck }); // it also keeps the chosen group in sight on the bar
  pills.addEventListener("click", (e) => {
    const b = e.target.closest("[data-g]");
    if (!b || b.dataset.g === now) return;
    now = b.dataset.g;
    $$("[data-g]", pills).forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
    deck.show(now);
    ctx.replace(now === "All" ? "#/markets/volatility" : `#/markets/volatility/${encodeURIComponent(now)}`);
  }, { signal: ctx.signal });
}

export function initVolatility() {
  registerView({
    match: (parts) => (parts[0] === "markets" && parts[1] === "volatility" && parts.length <= 3 ? { group: parts[2] } : null),
    open,
  });
}
