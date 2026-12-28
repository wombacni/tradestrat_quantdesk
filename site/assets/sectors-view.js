// "Sectors": the eleven sectors with every stock on one axis, and the outliers of the whole market.
import { registerView } from "./router.js";
import { esc } from "./util.js";
import { icon } from "./icons.js";
import { tickerHtml } from "./tickers.js";
import { swipeTabs } from "./swipe-tabs.js";
import {
  HZ, HZL, state, pts, chg, whole, dir, less, day, over, sectorHref, stockHref, loadIndex, synthTag, infoButton, seg, bindSeg,
  hzItems, noneHtml, closeNote, sectorsLine, reasonText, chanceText,
} from "./radar-data.js";

const SCALES = [1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 30, 40, 50, 60, 80, 100, 150, 200, 300, 500];
const SEC_INFO = "<p>One row per sector, sorted by the figure shown. The bar is the sector fund from zero; every small tick below it is one of its S&amp;P 500 stocks on the same scale, blue when its own move (what is left after allowing for how strongly it usually moves with the market) is more than twice its usual size. A marker at the edge stands for stocks beyond the scale, with their number when there are several. <b>Against S&amp;P 500</b> shows the difference to the index in percentage points, <b>absolute</b> the plain return. Strongest and weakest are measured against the sector fund.</p>";

/** A round half-width for the shared axis: 95 of 100 stocks fit, and every sector bar. */
export function axisScale(stocks, bars) {
  const a = stocks.map(Math.abs).sort((x, y) => x - y);
  const q = a.length ? a[Math.floor(0.95 * (a.length - 1))] : 0;
  const m = Math.max(q, ...bars.filter((v) => v != null).map((v) => Math.abs(v) * 1.1), 0.005) * 100;
  return (SCALES.find((s) => s >= m - 1e-9) || Math.ceil(m)) / 100;
}

/** The rows of the sectors, sorted by the figure shown, and the scale line above them. */
export function sectorRows(idx, h, abs) {
  const st = idx.stocks;
  const base = abs ? 0 : idx.market.ret[h];
  const bars = idx.sectors.map((s) => (abs ? s.ret[h] : s.rel[h]));
  const values = st.r.map((r) => (r[h] == null || base == null ? null : r[h] - base));
  const scale = axisScale(values.filter((v) => v != null), bars);
  const half = (v) => Math.max(-1, Math.min(1, v / scale)) * 50;
  const fmt = abs ? chg : pts;
  const order = idx.sectors.map((_, i) => i).sort((a, b) => (bars[b] ?? -Infinity) - (bars[a] ?? -Infinity));
  const extreme = (s, t) => {
    const i = t == null ? undefined : idx.at.get(t);
    const v = i === undefined ? null : less(st.r[i][h], s.ret[h]);
    return v == null ? null : { t, v };
  };
  const pct = (v) => `${+v.toFixed(3)}%`;

  const rows = order.map((si) => {
    const s = idx.sectors[si], v = bars[si];
    const w = v == null ? 0 : Math.abs(half(v));
    const off = [0, 0]; // stocks beyond the scale, left and right: they share one marker, so they are counted
    const ticksHtml = idx.members[si].map((i) => {
      const x = values[i];
      if (x == null) return "";
      const out = Math.abs(x) > scale;
      if (out) off[x > 0 ? 1 : 0] += 1;
      const c = `${(st.u[i] >> (5 + h)) & 1 ? "far" : ""}${out ? (x > 0 ? " out rd-r" : " out rd-l") : ""}`.trim();
      return `<i${c ? ` class="${c}"` : ""} style="left:${pct(50 + half(x))}"></i>`;
    }).join("");
    const share = abs ? `${whole(s.up?.[h])} up` : `${whole(s.ahead?.[h])} ahead`;
    const best = extreme(s, s.best?.[h]), worst = extreme(s, s.worst?.[h]);
    const ex = (x) => (x ? `${tickerHtml(x.t, { tab: false })} <em class="${dir(x.v)}">${pts(x.v)}</em>` : "–");
    const figure = v == null ? "no figure" : abs ? `${chg(v)} ${over(idx, h)}` : `${pts(v)} points against the S&P 500 ${over(idx, h)}`;
    const tail = [best ? `Strongest against the sector: ${best.t} ${pts(best.v)}` : "", worst ? `weakest: ${worst.t} ${pts(worst.v)}` : ""].filter(Boolean).join(", ");
    const aria = `${s.name}: ${figure}. ${abs ? `${whole(s.up?.[h])} of its stocks rose` : `${whole(s.ahead?.[h])} of its stocks ahead of the sector`}.${tail ? ` ${tail}.` : ""} Open the sector.`;
    return `<li><a class="rd-sr" href="${sectorHref(s.id, "unusual", h)}" aria-label="${esc(aria)}"><span class="rd-nm">${esc(s.short || s.name)}<small class="mono">${share}</small></span><span class="rd-ax" aria-hidden="true"><u></u><b class="${v < 0 ? "down" : "up"}" style="left:${pct(v < 0 ? 50 - w : 50)};width:${pct(w)}"></b>${ticksHtml}<em class="rd-l mono">${off[0] > 1 ? off[0] : ""}</em><em class="rd-r mono">${off[1] > 1 ? off[1] : ""}</em></span><span class="rd-fig mono"><em class="${dir(v)}">${fmt(v)}</em><small>${share}</small></span><span class="rd-ex mono" aria-hidden="true"><span>${ex(best)}</span><span>${ex(worst)}</span></span></a></li>`;
  }).join("");

  const scaleHtml = `<i>−${Math.round(scale * 100)}${abs ? "%" : ""}</i><i>${abs ? "0" : `S&amp;P ${chg(idx.market.ret[h])}`}</i><i>+${Math.round(scale * 100)}${abs ? "%" : ""}</i>`;
  return { rows, scale: scaleHtml, head: abs ? "return" : "vs S&amp;P" };
}

/** Eight rows of the chosen list of the whole market. */
export function outlierRows(idx, h, which) {
  const st = idx.stocks;
  const listed = which !== "unusual";
  const list = (listed ? idx.lists[which]?.[HZ[h]] : idx.lists.unusual) || [];
  const zs = listed ? idx.listz?.[which]?.[HZ[h]] : null; // parallel to the list
  const rows = list.map((t, k) => ({ t, z: zs?.[k] })).filter((x) => idx.at.has(x.t)).slice(0, 8);
  if (!rows.length) {
    const empty = listed ? `No stock is more than its usual swing ${which === "leaders" ? "ahead of" : "behind"} the index ${over(idx, h)}.` : "Nothing stands out on this day.";
    return `<li class="rd-empty">${empty}</li>`;
  }
  return rows.map(({ t, z }) => {
    const i = idx.at.get(t), sec = idx.sectors[st.s[i]], v = less(st.r[i][h], idx.market.ret[h]);
    const blue = (st.u[i] >> (5 + h)) & 1;
    const why = [sec?.short || sec?.name, reasonText(idx.notes?.[t], listed, z)].filter(Boolean).join(" · ");
    return `<li><a class="rd-o" href="${stockHref(t)}"><span class="rd-onm"><b>${esc(st.n[i])}</b> ${tickerHtml(t, { cls: "rd-tk mono" })}</span><span class="mono rd-ofig ${blue ? "note" : dir(v)}"><span class="sr">${HZL[h]} against the S&amp;P 500, points: </span>${pts(v)}${blue ? '<span class="sr">, unusual</span>' : ""}</span><span class="rd-why">${esc(why)}</span></a></li>`;
  }).join("");
}

export function chanceHtml(idx, h) {
  const c = chanceText(idx, h);
  return c ? `<span>${c.short}</span> <button type="button" class="info-btn" data-tip="${esc(c.full)}" data-tip-title="Unusual stocks" aria-label="About unusual stocks">i</button>` : "";
}

/** The whole view as html. `first`: the outliers come first where there is only one column. */
export function sectorsHtml(idx, first) {
  const { rows, scale, head } = sectorRows(idx, state.h, state.abs);
  return `<p class="say rd-title" data-v="line">${esc(sectorsLine(idx, state.h))}</p>
    ${closeNote(idx)}
    <div class="rd-ctl">${seg("rd-hz", hzItems, state.h, "Time span", "rd-wide")}${seg("rd-mode", [["rel", "against S&P 500"], ["abs", "absolute"]], state.abs ? "abs" : "rel", "Figures", "rd-wide")}</div>
    <div class="rd-grid${first ? " rd-outfirst" : ""}">
      <section class="rd-block rd-sec" aria-labelledby="rd-sec-h">
        <div class="rd-h"><h3 id="rd-sec-h">Sectors</h3>${infoButton("rd-i-sec", "Explain the sector rows", "Sectors")}</div>
        <div class="info" id="rd-i-sec">${SEC_INFO}</div>
        <div class="rd-shead" aria-hidden="true"><span>Sector</span><span class="rd-scale mono" data-v="scale">${scale}</span><span class="rd-fig" data-v="fighead">${head}</span><span class="rd-ex">vs sector</span></div>
        <ul class="rd-rows" data-v="rows" role="list">${rows}</ul>
        <div class="rd-key" aria-hidden="true"><span><i class="k-bar"></i>sector</span><span><i class="k-tick"></i>its stocks</span><span><i class="k-tick far"></i>unusual</span></div>
      </section>
      <section class="rd-block rd-outp" aria-labelledby="rd-out-h">
        <div class="rd-h"><h3 id="rd-out-h">Outliers</h3>${idx.stale ? `<span class="rd-stale">data of ${day(idx.asof)}</span>` : ""}<a class="rd-all" href="${sectorHref("market")}">Whole market${icon("arrow", 14)}</a></div>
        <div class="rd-ctl">${seg("rd-outt", [["unusual", "Unusual"], ["leaders", "Leaders"], ["laggards", "Laggards"]], state.out, "Which stocks", "rd-wide", true)}<span class="rd-vs">vs S&amp;P 500</span></div>
        <ul class="rd-orows" data-v="out" data-swipe-body role="list">${outlierRows(idx, state.h, state.out)}</ul>
        <p class="rd-chance" data-v="chance">${chanceHtml(idx, state.h)}</p>
      </section>
    </div>`;
}

async function open(el, { outliers }, ctx) {
  ctx.setHead({ title: "Sectors" });
  const idx = await loadIndex();
  if (ctx.signal.aborted) return;
  if (!idx) {
    el.innerHTML = `<p class="say">Sector data is not in this build.</p><p class="none">Sector data appears after the next evening update.</p>`;
    return;
  }
  ctx.setHead({ title: "Sectors", tags: synthTag(idx) });
  el.innerHTML = sectorsHtml(idx, outliers);
  const put = (k, html) => { el.querySelector(`[data-v="${k}"]`).innerHTML = html; };
  const sectors = () => {
    const r = sectorRows(idx, state.h, state.abs);
    put("rows", r.rows);
    put("scale", r.scale);
    put("fighead", r.head);
    el.querySelector('[data-v="line"]').textContent = sectorsLine(idx, state.h);
  };
  const others = () => { put("out", outlierRows(idx, state.h, state.out)); put("chance", chanceHtml(idx, state.h)); };
  bindSeg(el, "rd-hz", (k) => { state.h = +k; sectors(); others(); }, ctx.signal);
  bindSeg(el, "rd-mode", (k) => { state.abs = k === "abs"; sectors(); }, ctx.signal);
  bindSeg(el, "rd-outt", (k) => { state.out = k; others(); }, ctx.signal);
  swipeTabs(el, { signal: ctx.signal });
}

export function initSectors() {
  registerView({
    match: (parts) => (parts[0] === "markets" && parts[1] === "sectors" && (parts.length === 2 || (parts.length === 3 && parts[2] === "outliers"))
      ? { outliers: parts[2] === "outliers" } : null),
    open,
  });
}
