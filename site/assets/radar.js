// Sector radar: the tab "Sectors & stocks" on the Market page, the sector view and the stock view.
// End-of-day data from data/radar/ (contract: docs/SECTOR_RADAR.md). Monitoring only, no advice.
import { lineChart, xyChart, cssVar } from "./charts.js";
import { $, $$, getJSON, esc, longDate, pageHead, stat, gauge, price, clamp, HOME_TZ } from "./util.js";
import { icon } from "./icons.js";
import { capCls, more } from "./lab-kit.js";

export const HZ = ["1d", "1w", "1m", "3m", "1y"];
const HZL = ["1D", "1W", "1M", "3M", "1Y"];
const SESSIONS = [1, 5, 21, 63, 252];
const OVER = ["in the last session", "over the past week", "over the past month", "over the past 3 months", "over the past year"];
const SPAN = ["1 day", "1 week", "month", "3 months", "year"];
const LTABS = [["unusual", "Unusual"], ["leaders", "Leaders"], ["laggards", "Laggards"], ["largest", "Largest"]];
const FAR = 2; // beyond 2x its usual size = unusual
const SCALES = [1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 30, 40, 50, 60, 80, 100, 150, 200, 300, 500];

// what the reader last chose; kept while moving between the views
const state = { h: 2, abs: false, out: "unusual", vsSector: "sector", vsMarket: "market", scat: "sector", sort: null };

// ------------------------------------------------------------------ small formatting
const signed = (v, d = 1) => {
  if (v == null) return "–";
  const r = v.toFixed(d), n = Number(r);
  return n > 0 ? `+${r}` : n < 0 ? `−${r.slice(1)}` : r.replace("-", "");
};
const places = (v) => (Math.abs(v) >= 1 ? 0 : 1); // from 100 up no decimal, so figures keep to their column
const pts = (v) => (v == null ? "–" : signed(v * 100, places(v))); // a difference, in percentage points
const chg = (v) => (v == null ? "–" : `${signed(v * 100, places(v))}%`);
const whole = (v) => (v == null ? "–" : `${Math.round(v * 100)}%`);
const fixed = (v, d = 2) => (v == null ? "–" : v.toFixed(d));
const dir = (v) => (v == null || Math.abs(v) < 0.0005 ? "" : v > 0 ? "up" : "down");
const far = (z) => z != null && Math.abs(z) >= FAR;
const usual = (z) => `${Math.abs(z).toFixed(1)}× its usual size`;
const signedTimes = (z) => (z == null ? "–" : `${signed(z)}×`);
const less = (a, b) => (a == null || b == null ? null : a - b);
const day = (iso) => longDate(iso).replace(/ \d{4}$/, "");
// how a typed or addressed name is compared: BRK.B = BRK B = brk-b, McDonald's = mcdonalds
const norm = (s) => String(s).toLowerCase().replace(/[\s.\-'’]/g, "");
const NICKNAMES = { google: "alphabet", facebook: "meta" };
/** Position of a ticker in the index; a merged share class (GOOG) leads to the one kept. */
function byTicker(idx, q) {
  const s = norm(q);
  if (!s) return -1;
  const i = idx.stocks.t.findIndex((t) => norm(t) === s);
  if (i >= 0) return i;
  const kept = Object.entries(idx.alias || {}).find(([k]) => norm(k) === s)?.[1];
  return kept ? idx.stocks.t.indexOf(kept) : -1;
}
const stockHref = (t) => `#/m/stock/${encodeURIComponent(t)}`;
const sectorHref = (id, tab, h) => `#/m/sector/${encodeURIComponent(id)}${tab && (tab !== "unusual" || h !== 2) ? `/${tab}/${HZ[h]}` : ""}`;
const calm = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;

// ------------------------------------------------------------------ data
let pending = null, IDX;
/** The index, or null when this build has no radar (asked for once). */
export function loadIndex() {
  return (pending ??= getJSON("data/radar/index.json").then(
    (d) => (IDX = d && d.schema === 1 && d.sectors?.length ? prepare(d) : null),
    () => (IDX = null)));
}
function prepare(d) {
  d.at = new Map(d.stocks.t.map((t, i) => [t, i]));
  d.members = d.sectors.map(() => []);
  d.stocks.s.forEach((s, i) => d.members[s]?.push(i));
  return d;
}
const loadFile = (id) => getJSON(`data/radar/${id}.json`).catch(() => null);

/** "over the past month"; old data names its date instead of "the last session" and "the past". */
const over = (idx, h) => (idx.stale ? `${["on", "in the week to", "in the month to", "in the 3 months to", "in the year to"][h]} ${day(idx.asof)}` : OVER[h]);
const was = (idx) => (idx.stale ? "was" : "is");

// ------------------------------------------------------------------ controls: tabs and switches with arrow keys
function control(id, items, active, label, { radio = false, controls = "" } = {}) {
  const on = (k) => String(k) === String(active);
  return `<div class="tabs sm rd-seg" id="${id}" role="${radio ? "radiogroup" : "tablist"}" aria-label="${esc(label)}">${items.map(([k, l]) =>
    `<button type="button" role="${radio ? "radio" : "tab"}" data-k="${k}" ${radio ? "aria-checked" : "aria-selected"}="${on(k)}" class="${on(k) ? "on" : ""}" tabindex="${on(k) ? 0 : -1}"${controls ? ` aria-controls="${controls}"` : ""}>${l}</button>`).join("")}</div>`;
}
function bindControl(root, id, onPick) {
  const el = root.querySelector(`#${id}`);
  if (!el) return;
  const choose = (b, focus) => {
    $$("button", el).forEach((x) => {
      const on = x === b;
      x.classList.toggle("on", on);
      x.setAttribute(x.getAttribute("role") === "radio" ? "aria-checked" : "aria-selected", on);
      x.tabIndex = on ? 0 : -1;
    });
    if (focus) b.focus();
    onPick(b.dataset.k);
  };
  el.addEventListener("click", (e) => { const b = e.target.closest("button[data-k]"); if (b) choose(b); });
  el.addEventListener("keydown", (e) => {
    const all = $$("button", el), i = all.indexOf(e.target);
    if (i < 0 || e.metaKey || e.ctrlKey || e.altKey) return;
    const to = e.key === "ArrowRight" || e.key === "ArrowDown" ? i + 1 : e.key === "ArrowLeft" || e.key === "ArrowUp" ? i - 1 : e.key === "Home" ? 0 : e.key === "End" ? all.length - 1 : null;
    if (to == null) return;
    e.preventDefault();
    e.stopPropagation(); // the arrows of the markets table stay where they are
    choose(all[(to + all.length) % all.length], true);
  });
}
const hzItems = HZL.map((l, i) => [i, l]);
const infoButton = (id, label, title = "") => `<button type="button" class="info-btn" data-info="${id}"${title ? ` data-info-title="${esc(title)}"` : ""} aria-label="${esc(label)}">i</button>`;
const CAP = 20, CAP_PHONE = 10; // rows of a stock list before "Show all N"

// ================================================================== the tab
/** Which close these figures come from, for a reader who has just seen live prices on the Overview. */
function closeNote(idx) {
  const age = Math.round((Date.parse(`${new Date().toLocaleDateString("en-CA", { timeZone: HOME_TZ })}T12:00:00Z`) - Date.parse(`${idx.asof}T12:00:00Z`)) / 864e5);
  const which = age <= 0 ? "Today’s" : age === 1 ? "Yesterday’s" : "Last";
  const rest = idx.stale ? "A newer close is missing: the last update failed." : "Not live. All moves are measured up to this close and update once a day, about 45 minutes after the US close.";
  const more = idx.stale ? "" : `<button type="button" class="info-btn cn-i" data-tip="${esc(rest)}" data-tip-title="${which} closing prices" aria-label="About these closing prices" aria-expanded="false">i</button>`;
  return `<p class="closenote${idx.stale ? " old" : ""}"><b>${which} closing prices · ${day(idx.asof)}</b><span class="cn-rest">${rest}</span>${more}</p>`;
}

/** Page head of the tab: what the sectors did over the chosen span. */
export function sectorsHead(idx) {
  if (!idx) return { h1: "Sector data is not in this build." };
  return { h1: `<span id="rd-lead"></span>` };
}
function sectorsLine(idx) {
  const h = state.h, top = idx.sectors.filter((s) => s.rel[h] != null).sort((a, b) => b.rel[h] - a.rel[h])[0];
  if (!top) return "US sectors against the S&P\u00a0500";
  if (top.rel[h] <= 0) return `No sector beat the S&P\u00a0500 ${over(idx, h)}.`;
  return `${top.name} beat the S&P\u00a0500 by ${(top.rel[h] * 100).toFixed(1)} points ${over(idx, h)}.`;
}

export function sectorsBody(root, idx) {
  if (!idx) { root.innerHTML = `<div class="empty">Sector data appears after the next evening update.</div>`; return; }
  root.innerHTML = `${closeNote(idx)}<div class="rd-slot" id="rd-slot"></div>`;
  drawOverview(root.querySelector("#rd-slot"), idx);
}

function drawOverview(slot, idx) {
  slot.innerHTML = `
    <div class="rd-grid">
      <section class="pane rd-sec" id="rd-sec" aria-labelledby="rd-sec-h">
        <div class="ph"><h2 id="rd-sec-h" tabindex="-1">Sectors</h2><span class="r">${idx.synthetic ? ' <span class="synth">Synthetic data</span>' : ""}</span>${infoButton("rd-i-sec", "Explain the sector rows")}</div>
        <div class="info" id="rd-i-sec">One row per sector, sorted by the figure shown. The bar is the sector fund from zero; every small tick below it is one of its S&amp;P 500 stocks on the same scale, blue when its own move (what is left after allowing for how strongly it usually moves with the market) is more than twice its usual size. A marker at the edge stands for stocks beyond the scale, with their number when there are several. <b>Against S&amp;P 500</b> shows the difference to the index in percentage points, <b>absolute</b> the plain return. Strongest and weakest are measured against the sector fund.</div>
        <div class="rd-ctl">${control("rd-hz", hzItems, state.h, "Time span")}${control("rd-mode", [["rel", "against S&P 500"], ["abs", "absolute"]], state.abs ? "abs" : "rel", "Figures", { radio: true })}</div>
        <div class="rd-shead" aria-hidden="true"><span>Sector</span><span class="rd-scale" id="rd-scale"></span><span class="rd-fig" id="rd-fighead"></span><span class="rd-ex">vs sector</span></div>
        <ul class="rd-rows" id="rd-rows" role="list">${idx.sectors.map((s, si) => `<li data-si="${si}"><a class="rd-sr" href="${sectorHref(s.id)}"><span class="rd-nm">${esc(s.short || s.name)}<small></small></span><span class="rd-ax" aria-hidden="true"><u></u><b></b>${idx.members[si].map(() => "<i></i>").join("")}<em class="rd-l"></em><em class="rd-r"></em></span><span class="rd-fig n"><em></em><small></small></span><span class="rd-ex n" aria-hidden="true"><span></span><span></span></span></a></li>`).join("")}</ul>
        <div class="rd-key" aria-hidden="true"><span><i class="k-bar"></i>sector</span><span><i class="k-tick"></i>its stocks</span><span><i class="k-tick far"></i>unusual</span></div>
      </section>
      <section class="pane rd-outp" aria-labelledby="rd-out-h">
        <div class="ph"><h2 id="rd-out-h">Outliers</h2>${idx.stale ? `<span class="rd-stale rd-when">data of ${day(idx.asof)}</span>` : ""}<a class="rd-all go" href="${sectorHref("market")}">Whole market${icon("arrow", 14)}</a></div>
        <div class="rd-ctl">${control("rd-outt", [["unusual", "Unusual"], ["leaders", "Leaders"], ["laggards", "Laggards"]], state.out, "Which stocks", { controls: "rd-outl" })}<span class="rd-vs">vs S&amp;P 500</span></div>
        <ul class="rd-orows" id="rd-outl" role="list"></ul>
      </section>
    </div>
    <p class="rd-chance" id="rd-chance"></p>`;
  const sectors = () => { drawSectors(slot, idx); const h1 = $("#rd-lead"); if (h1) h1.textContent = sectorsLine(idx); };
  const outliers = () => drawOutliers(slot, idx);
  bindControl(slot, "rd-hz", (k) => { state.h = +k; sectors(); outliers(); });
  bindControl(slot, "rd-mode", (k) => { state.abs = k === "abs"; sectors(); });
  bindControl(slot, "rd-outt", (k) => { state.out = k; outliers(); });
  sectors();
  outliers();
  requestAnimationFrame(() => requestAnimationFrame(() => slot.querySelector("#rd-rows")?.classList.add("rd-anim")));
}

/** A round half-width for the shared axis: 95 of 100 stocks fit, and every sector bar. */
function axisScale(stocks, bars) {
  const a = stocks.map(Math.abs).sort((x, y) => x - y);
  const q = a.length ? a[Math.floor(0.95 * (a.length - 1))] : 0;
  const m = Math.max(q, ...bars.filter((v) => v != null).map((v) => Math.abs(v) * 1.1), 0.005) * 100;
  return (SCALES.find((s) => s >= m - 1e-9) || Math.ceil(m)) / 100;
}

function drawSectors(slot, idx) {
  const h = state.h, abs = state.abs, st = idx.stocks;
  const base = abs ? 0 : idx.market.ret[h];
  const bars = idx.sectors.map((s) => (abs ? s.ret[h] : s.rel[h]));
  const values = st.r.map((r) => (r[h] == null || base == null ? null : r[h] - base));
  const scale = axisScale(values.filter((v) => v != null), bars);
  const half = (v) => Math.max(-1, Math.min(1, v / scale)) * 50;
  const fmt = abs ? chg : pts;

  const ul = slot.querySelector("#rd-rows");
  const li = $$("li", ul).sort((a, b) => +a.dataset.si - +b.dataset.si);
  const order = idx.sectors.map((_, i) => i).sort((a, b) => (bars[b] ?? -Infinity) - (bars[a] ?? -Infinity));
  const held = document.activeElement;
  order.forEach((si) => ul.appendChild(li[si]));
  if (held && ul.contains(held) && document.activeElement !== held) held.focus({ preventScroll: true });
  void ul.offsetWidth; // so bars and ticks move from where they were

  slot.querySelector("#rd-scale").innerHTML = `<i>−${Math.round(scale * 100)}${abs ? "%" : ""}</i><i>${abs ? "0" : `S&amp;P ${chg(idx.market.ret[h])}`}</i><i>+${Math.round(scale * 100)}${abs ? "%" : ""}</i>`;
  slot.querySelector("#rd-fighead").textContent = abs ? "return" : "vs S&P";

  const extreme = (s, t) => {
    const i = t == null ? undefined : idx.at.get(t);
    const v = i === undefined ? null : less(st.r[i][h], s.ret[h]);
    return v == null ? null : { t, v };
  };
  idx.sectors.forEach((s, si) => {
    const row = li[si], a = row.firstElementChild, v = bars[si];
    const bar = $(".rd-ax b", row);
    const w = v == null ? 0 : Math.abs(half(v));
    bar.style.left = `${v < 0 ? 50 - w : 50}%`;
    bar.style.width = `${w}%`;
    bar.className = v < 0 ? "down" : "up";
    const off = [0, 0]; // stocks beyond the scale, left and right: they share one marker, so they are counted
    $$(".rd-ax i", row).forEach((tick, k) => {
      const i = idx.members[si][k], x = values[i];
      if (x == null) { tick.className = "rd-hide"; return; }
      if (Math.abs(x) > scale) off[x > 0 ? 1 : 0] += 1;
      tick.style.left = `${50 + half(x)}%`;
      tick.className = `${(st.u[i] >> (5 + h)) & 1 ? "far" : ""}${Math.abs(x) > scale ? (x > 0 ? " out rd-r" : " out rd-l") : ""}`;
    });
    $$(".rd-ax em", row).forEach((el, k) => { el.textContent = off[k] > 1 ? off[k] : ""; });
    const share = abs ? `${whole(s.up?.[h])} up` : `${whole(s.ahead?.[h])} ahead`;
    const fig = $(".rd-fig em", row);
    fig.textContent = fmt(v);
    fig.className = dir(v);
    $(".rd-fig small", row).textContent = share;
    $(".rd-nm small", row).textContent = share;
    const best = extreme(s, s.best?.[h]), worst = extreme(s, s.worst?.[h]);
    $$(".rd-ex span", row).forEach((el, k) => {
      const x = k ? worst : best;
      el.innerHTML = x ? `${esc(x.t)} <em class="${dir(x.v)}">${pts(x.v)}</em>` : "–";
    });
    const figure = v == null ? "no figure" : abs ? `${chg(v)} ${over(idx, h)}` : `${pts(v)} points against the S&P 500 ${over(idx, h)}`;
    const tail = [best ? `Strongest against the sector: ${best.t} ${pts(best.v)}` : "", worst ? `weakest: ${worst.t} ${pts(worst.v)}` : ""].filter(Boolean).join(", ");
    a.setAttribute("aria-label", `${s.name}: ${figure}. ${abs ? `${whole(s.up?.[h])} of its stocks rose` : `${whole(s.ahead?.[h])} of its stocks ahead of the sector`}.${tail ? ` ${tail}.` : ""} Open the sector.`);
    a.setAttribute("href", sectorHref(s.id, "unusual", h));
  });
}

/** Why a stock is shown: on Leaders and Laggards the size of its move for that very list and span, else its reason. */
function reasonText(note, listed, z) {
  const why = listed ? (z == null ? "" : usual(z)) : note?.why || "", tag = note?.tags?.[0] || "";
  return [why, tag && tag !== why ? tag : ""].filter(Boolean).join(" · ");
}

function drawOutliers(slot, idx) {
  const h = state.h, st = idx.stocks;
  const listed = state.out !== "unusual";
  const list = (listed ? idx.lists[state.out]?.[HZ[h]] : idx.lists.unusual) || [];
  const zs = listed ? idx.listz?.[state.out]?.[HZ[h]] : null; // parallel to the list
  const rows = list.map((t, k) => ({ t, z: zs?.[k] })).filter((x) => idx.at.has(x.t)).slice(0, 8);
  const empty = listed ? `No stock is more than its usual swing ${state.out === "leaders" ? "ahead of" : "behind"} the index ${over(idx, h)}.` : "Nothing stands out on this day.";
  slot.querySelector("#rd-outl").innerHTML = rows.length ? rows.map(({ t, z }) => {
    const i = idx.at.get(t), sec = idx.sectors[st.s[i]], v = less(st.r[i][h], idx.market.ret[h]);
    const blue = (st.u[i] >> (5 + h)) & 1;
    const why = [sec?.short || sec?.name, reasonText(idx.notes?.[t], listed, z)].filter(Boolean).join(" · ");
    return `<li><a class="rd-o" href="${stockHref(t)}"><span class="rd-onm"><b>${esc(st.n[i])}</b><span class="tk">${esc(t)}</span></span><span class="n rd-ofig ${blue ? "hot" : dir(v)}"><span class="sr">${HZL[h]} against the S&amp;P 500, points: </span>${pts(v)}${blue ? '<span class="sr">, unusual</span>' : ""}</span><span class="rd-why">${esc(why)}</span></a></li>`;
  }).join("") : `<li class="empty">${empty}</li>`;

  const c = idx.chance || {}, found = c.found?.[h], typ = c.typical?.[h], el = slot.querySelector("#rd-chance");
  const used = idx.universe?.used ?? st.t.length;
  const full = found == null || c.theory == null ? "" :
    `${found} of ${used} stocks moved more than twice their usual size against their sector ${over(idx, h)}; ${typ == null ? "" : `${Math.round(typ)} on a typical day, `}about ${Math.round(c.theory)} if moves followed a bell curve. Some always look unusual by chance.`;
  el.innerHTML = full ? `<span>${found} of ${used} stocks unusual</span> <button type="button" class="info-btn" data-tip="${esc(full)}" data-tip-title="Unusual stocks" aria-label="About unusual stocks">i</button>` : "";
}

// ================================================================== sector and stock views
const crumb = (...parts) => [`<a href="#/">Market</a>`, `<a href="#/m/sectors">Sectors &amp; stocks</a>`, ...parts].join(" / ");

function missing(view, what, opts) {
  view.innerHTML = `<div class="rd-page">${pageHead({ crumb: crumb("Not found"), h1: esc(what), wide: true })}<p class="rd-back"><a class="linkb" href="#/m/sectors">Back to sectors and stocks</a></p></div>`;
  focusHead(view, opts);
}
function focusHead(view, opts) {
  const h1 = view.querySelector("h1");
  if (!h1) return;
  h1.tabIndex = -1;
  if (opts.nav) h1.focus({ preventScroll: true });
}
/** Still on the view that was asked for (a later click wins over a slow file). */
const decode = (s) => { try { return decodeURIComponent(s); } catch { return s; } };
const here = (path) => `${location.hash.split("/").map(decode).join("/")}/`.startsWith(`${path}/`);
const address = (hash) => { if (location.hash !== hash) history.replaceState(null, "", hash); };
const metaLine = (idx) => `${closeNote(idx)}${idx.synthetic ? ' <span class="synth">Synthetic data</span>' : ""}`;

export async function radarView(view, kind, parts, opts = {}) {
  const prefix = parts[0] ? `#/m/${kind}/${parts[0]}` : `#/m/${kind}`;
  const idx = IDX !== undefined ? IDX : await loadIndex();
  if (!here(prefix)) return;
  if (!idx) { document.title = "Not in this build · QuantDesk"; return missing(view, "The sector radar is not in this build.", opts); }
  if (kind === "sector") return sectorView(view, idx, parts, opts, prefix);
  return stockView(view, idx, parts, opts, prefix);
}

/** One column per time span, the chosen one marked. rows: [label, i => [class, html], extra row class] */
function spanTable(rows, h, caption) {
  return `<table class="rd-tbl n"><caption class="sr">${esc(caption)}</caption><thead><tr><td></td>${HZL.map((l, i) => `<th scope="col" class="${i === h ? "on" : ""}">${l}</th>`).join("")}</tr></thead><tbody>${rows.map(([label, cell, extra = ""]) =>
    `<tr class="${extra}"><th scope="row">${label}</th>${HZL.map((_, i) => { const [c, html] = cell(i); return `<td class="${c}${i === h ? " on" : ""}">${html}</td>`; }).join("")}</tr>`).join("")}</tbody></table>`;
}

/** The row "own move" for a benchmark, only when the data carries it. */
const ownRow = (own) => (own ? [["Own move", (i) => [dir(own[i]), pts(own[i])]]] : []);
/** The explanation under both span tables. */
const howSized = (bench) => `The difference is a simple subtraction. The own move is what is left after allowing for how strongly it usually moves with ${bench}. × usual is the size of the own move, with its sign: 1× is one standard deviation of it (about two of three spans stay within that), beyond 2× (blue) is unusual.`;

// ------------------------------------------------------------------ sector
async function sectorView(view, idx, [id, tabArg, hzArg], opts, prefix) {
  const isMkt = id === "market";
  const sec = isMkt ? idx.market : idx.sectors.find((s) => s.id === id);
  if (!sec) { document.title = "Unknown sector · QuantDesk"; return missing(view, id ? `No sector called “${id}” in the radar.` : "This address names no sector.", opts); }
  const file = await loadFile(sec.id);
  if (!here(prefix)) return;
  if (!file) { document.title = `${sec.name} · QuantDesk`; return missing(view, `The details for ${sec.name} are not in this build.`, opts); }

  let tab = LTABS.some(([k]) => k === tabArg) ? tabArg : "unusual";
  if (HZ.includes(hzArg)) state.h = HZ.indexOf(hzArg);
  const vsKey = isMkt ? "vsMarket" : "vsSector";
  state.sort = null;
  document.title = `${sec.name} · Market · QuantDesk`;
  let scatPick = isMkt && state.scat === "sector" ? "market" : state.scat; // the whole market starts against the market

  const ids = ["market", ...idx.sectors.map((s) => s.id)];
  const nameOfId = (x) => (x === "market" ? "Whole market" : idx.sectors.find((s) => s.id === x).name);
  const prev = ids[(ids.indexOf(sec.id) - 1 + ids.length) % ids.length], next = ids[(ids.indexOf(sec.id) + 1) % ids.length];
  const bySector = Object.fromEntries(idx.sectors.map((s) => [s.id, s]));

  view.innerHTML = `<div class="rd-page">
    ${pageHead({ crumb: crumb(esc(sec.name)), h1: `<span id="rd-h1"></span>`, meta: metaLine(idx), wide: true })}
    <div class="rd-bar">
      ${control("rd-hz", hzItems, state.h, "Time span")}
      <nav class="rd-pick" aria-label="Choose a sector">
        <a class="rd-step" id="rd-prev" aria-label="Previous: ${esc(nameOfId(prev))}">${icon("chev-left", 18)}</a>
        <span class="selw"><select id="rd-sel" aria-label="Sector">${ids.map((x) => `<option value="${esc(x)}"${x === sec.id ? " selected" : ""}>${esc(nameOfId(x))}</option>`).join("")}</select></span>
        <a class="rd-step" id="rd-next" aria-label="Next: ${esc(nameOfId(next))}">${icon("chev-right", 18)}</a>
      </nav>
    </div>
    <section class="pane rd-five" aria-label="Five time spans">
      <div class="ph"><h2>Five time spans</h2><span class="r">${isMkt ? `${sec.n} stocks` : `${esc(sec.etf || sec.id)} against SPY`}</span>${infoButton("rd-i-five", "Explain these figures")}</div>
      <div class="info" id="rd-i-five">${isMkt
        ? "1D, 1W, 1M, 3M and 1Y are 1, 5, 21, 63 and 252 trading days. Returns include dividends. “Rose” is the share of stocks with a gain, “beat the index” the share that did better than the S&amp;P 500 fund."
        : `1D, 1W, 1M, 3M and 1Y are 1, 5, 21, 63 and 252 trading days. Returns include dividends. Differences and own moves are in percentage points. ${howSized("the market")}`}</div>
      <div id="rd-fivet"></div>
    </section>
    <div class="split mt rd-pair${isMkt ? " rd-one" : ""}">
      ${isMkt ? "" : `<section class="card fillcard"><div class="card-head"><div class="title-row"><h2>Against the S&amp;P 500</h2>${infoButton("rd-i-line", "Explain this chart")}</div><span class="meta" id="rd-linemeta"></span></div>
        <div class="info" id="rd-i-line">The sector fund divided by the S&amp;P 500 fund, set to 100 at the start of the span shown. Rising means the sector did better than the index. It compounds day by day, so it can differ slightly from the simple difference in the table.</div>
        <div id="rd-line" role="img"></div></section>`}
      <section class="card fillcard"><div class="card-head"><div class="title-row"><h2>Short against long</h2>${infoButton("rd-i-scat", "Explain this chart")}</div>${control("rd-scat", [["sector", isMkt ? "own sector" : "sector"], ["market", "market"]], scatPick, "Compare against", { radio: true })}</div>
        <div class="info" id="rd-i-scat">Each dot is a stock: to the right, ahead over 3 months; up, ahead over the past week. Both as the difference in percentage points. A dot is blue when the stock’s own move in one of the two spans is more than twice its usual size. Point at or tap a dot, then tap again to open the stock.</div>
        <div id="rd-scatter" role="figure"></div><p class="sr" id="rd-scattext"></p></section>
    </div>
    <section class="pane rd-list mt" aria-label="Stocks">
      <div class="rd-lhead">${control("rd-tab", LTABS, tab, "Which stocks", { controls: "rd-table" })}${control("rd-vs", [["sector", "against sector"], ["market", "against market"]], state[vsKey], "Compare against", { radio: true })}</div>
      <div class="rd-lnote"><div class="rd-notew">${infoButton("rd-i-list", "How to read this list", "How to read this list")}</div><span class="selw rd-sortsel"><select id="rd-sort" aria-label="Order of the list"><option value="">As listed</option>${HZL.map((l, i) => `<option value="${i}">By ${l}</option>`).join("")}<option value="rv">By volume</option><option value="volp">By volatility</option><option value="nm">By name</option></select></span></div>
      <div class="info" id="rd-i-list"><p id="rd-note"></p><dl>
        <dt>Stock</dt><dd>Company name and ticker, with up to two tags. A row opens the stock.</dd>
        <dt>vs sector or vs market line</dt><dd>The price relative to the sector fund or to the S&amp;P 500, as chosen above, over the span shown. The dashed rule is its starting value.</dd>
        <dt>1D to 1Y</dt><dd>Differences to the sector or the market, in percentage points, over 1, 5, 21, 63 and 252 trading days.</dd>
        <dt>Volume</dt><dd>Volume of the past week against the 3 months before.</dd>
        <dt>Volatility</dt><dd>Where today’s volatility sits in its past year.</dd>
        <dt>Why listed</dt><dd>The signal that put the stock on the list; for leaders and laggards, the size of its move over the span.</dd>
        <dt>Blue</dt><dd>A move beyond twice its usual size.</dd>
      </dl></div>
      <div id="rd-table" role="tabpanel" aria-label="Stocks on this list"></div>
    </section></div>`;

  const headline = () => {
    const h = state.h;
    let t;
    if (isMkt) {
      const r = sec.ret[h];
      t = r == null ? "The whole market: no figure for this span yet." :
        `The S&P 500 ${was(idx)} ${r >= 0 ? "up" : "down"} ${Math.abs(r * 100).toFixed(1)}% ${over(idx, h)}. ${whole(sec.beat?.[h])} of ${sec.n} stocks did better than the index.`;
    } else {
      const d = sec.rel[h], n = d == null ? null : Math.abs(d * 100).toFixed(1);
      t = d == null ? `${sec.name}: no figure for this span yet.` :
        `${sec.name} ${was(idx)} ${n === "0.0" ? "level with" : `${n} points ${d > 0 ? "ahead of" : "behind"}`} the S&P 500 ${over(idx, h)}. ${whole(sec.ahead?.[h])} of its stocks kept up with the sector.`;
    }
    $("#rd-h1", view).textContent = t;
  };

  const links = () => {
    $("#rd-prev", view).href = sectorHref(prev, tab, state.h);
    $("#rd-next", view).href = sectorHref(next, tab, state.h);
  };

  const five = () => {
    const rows = isMkt
      ? [["S&amp;P 500", (i) => [dir(sec.ret[i]), chg(sec.ret[i])]],
        ["Rose", (i) => ["", whole(sec.up?.[i])]],
        ["Beat index", (i) => ["", whole(sec.beat?.[i])]]]
      : [["Sector", (i) => [dir(sec.ret[i]), chg(sec.ret[i])]],
        ["S&amp;P 500", (i) => [dir(file.mret?.[i]), chg(file.mret?.[i])]],
        ["Difference", (i) => [dir(sec.rel[i]), pts(sec.rel[i])]],
        ...ownRow(sec.own || file.own),
        ["× usual", (i) => [far(sec.z?.[i]) ? "hot" : "mu", signedTimes(sec.z?.[i])]]];
    $("#rd-fivet", view).innerHTML = spanTable(rows, state.h, isMkt ? "The market over five time spans" : `${sec.name} and the S&P 500 over five time spans`);
  };

  const line = () => {
    const el = $("#rd-line", view);
    if (!el) return;
    const h = state.h, s = shownSpan(h, file, idx);
    const vals = rebase(s.of(file.line));
    if (!vals) { el.innerHTML = `<div class="empty">No line in this build.</div>`; return; }
    const last = vals.filter((v) => v != null).at(-1);
    el.setAttribute("aria-label", `${sec.name} against the S&P 500 over ${s.words}: from 100 to ${last.toFixed(1)}.`);
    $("#rd-linemeta", view).textContent = s.words;
    lineChart(el, {
      dates: s.dates, fill: true, legend: false, endLabels: true, yFormat: levels(vals),
      bands: [{ y: 100 }], spans: s.span ? [s.span] : [],
      series: [{ name: esc(sec.short || sec.name), values: vals, color: cssVar("--ink") }],
    });
  };

  /** Every stock of the view with its 3-month and 1-week difference; the whole market comes from the index. */
  const dots = (market) => (isMkt
    ? idx.stocks.t.map((t, i) => {
      const home = idx.sectors[idx.stocks.s[i]], r = idx.stocks.r[i], b = market ? sec.ret : home?.ret;
      // bits: 0-4 unusual against the sector, 5-9 against the market; bit 1 = a week, 3 = three months
      return b && { t, n: idx.stocks.n[i], x: less(r[3], b[3]), y: less(r[1], b[1]), odd: (idx.stocks.u[i] >> (market ? 5 : 0)) & 0b1010 };
    })
    : file.rows.map((r) => {
      const b = market ? file.mret : bySector[r.s]?.ret, z = market ? r.zm : r.z;
      return b && { t: r.t, n: r.n, x: less(r.ret[3], b[3]), y: less(r.ret[1], b[1]), odd: far(z?.[1]) || far(z?.[3]) };
    })).filter((p) => p && p.x != null && p.y != null);

  const scatter = () => {
    const market = scatPick === "market";
    const rows = dots(market);
    const against = market ? "market" : "sector";
    const el = $("#rd-scatter", view);
    if (!rows.length) { el.innerHTML = `<div class="empty">No figures in this build.</div>`; return; }
    const mute = cssVar("--mute"), note = cssVar("--note");
    // name the unusual ones; among hundreds of stocks only the furthest out
    const reach = (p) => Math.hypot(p.x / 3, p.y);
    const odd = rows.filter((p) => p.odd).sort((a, b) => reach(b) - reach(a)).slice(0, 12);
    const named = new Set(isMkt ? odd : rows.filter((p) => p.odd));
    const many = rows.length > 150;
    xyChart(el, {
      fill: true, labels: true, hit: many ? 7 : 17, xLabel: `3 months vs ${against}, points →`, yLabel: `1 week vs ${against}, points ↑`,
      xFormat: (v) => signed(v, 0), yFormat: (v) => signed(v, 0),
      quads: ["strong week, weak quarter", "strong week, strong quarter", "weak week, weak quarter", "weak week, strong quarter"],
      points: rows.map((p) => ({
        x: p.x * 100, y: p.y * 100, color: p.odd ? note : mute, r: p.odd ? (many ? 3.6 : 5) : many ? 2.4 : 3.6, label: named.has(p) ? p.t : "", accent: !!p.odd,
        tip: `<div class="t-date">${esc(p.n)} · ${esc(p.t)}</div><div class="t-row"><span>3 months</span><b class="num">${pts(p.x)}</b></div><div class="t-row"><span>1 week</span><b class="num">${pts(p.y)}</b></div>`,
        onOpen: () => { location.hash = stockHref(p.t); },
      })),
    });
    const text = `${rows.length} stocks, 3-month and 1-week difference to the ${against} in points. ${odd.length ? `Unusual, furthest out first: ${odd.map((p) => `${p.t} ${pts(p.x)} and ${pts(p.y)}`).join("; ")}.` : "None is unusual."}`;
    el.setAttribute("aria-label", text);
    $("#rd-scattext", view).textContent = text;
  };

  // ---- the list
  const listRows = () => {
    const L = file.lists || {}, h = state.h;
    const tickers = (tab === "leaders" || tab === "laggards" ? L[tab]?.[HZ[h]] : L[tab]) || [];
    const at = new Map(file.rows.map((r) => [r.t, r]));
    return tickers.map((t) => at.get(t)).filter(Boolean);
  };
  const baseOf = (r) => (state[vsKey] === "market" ? file.mret : bySector[r.s]?.ret) || [];
  const zOf = (r) => (state[vsKey] === "market" ? r.zm : r.z) || [];
  const relLine = (r) => {
    if (!r.line) return null;
    const s = shownSpan(state.h, file, idx);
    let vals = s.of(r.line);
    // stock/market = stock/sector x sector/market; the market file already holds stock/market
    if (!isMkt && state[vsKey] === "market") vals = times2(vals, s.of(file.line));
    return rebase(vals);
  };

  const table = () => {
    const h = state.h, vs = state[vsKey];
    let rows = listRows();
    const sort = state.sort;
    if (sort) {
      const val = (r) => (sort.key === "nm" ? r.n : sort.key === "rv" ? r.rv : sort.key === "volp" ? r.volp : less(r.ret[+sort.key], baseOf(r)[+sort.key]));
      rows = [...rows].sort((a, b) => {
        const x = val(a), y = val(b);
        if (x == null || y == null) return (x == null) - (y == null);
        return (typeof x === "string" ? x.localeCompare(y) : x - y) * sort.dir;
      });
    }
    const note = {
      unusual: "Behaving unlike themselves: a large move, heavy volume or a jump in volatility.",
      leaders: `Furthest ahead of the ${isMkt ? "S&P 500" : "sector"} ${over(idx, h)}, by at least their usual swing.`,
      laggards: `Furthest behind the ${isMkt ? "S&P 500" : "sector"} ${over(idx, h)}, by at least their usual swing.`,
      largest: "The largest companies by index weight.",
    }[tab];
    const lineVs = isMkt ? "market" : vs;
    // a leader or laggard is described by its own list, span and benchmark (the sector, or the market for the whole market)
    const listed = tab === "leaders" || tab === "laggards", home = isMkt ? "market" : "sector";
    const reason = (r) => {
      if (!listed) return r.why || "";
      const z = (isMkt ? r.zm : r.z)?.[h];
      return z == null ? "" : `${usual(z)}${vs === home ? "" : ` against the ${home}`}`;
    };
    $("#rd-note", view).textContent = `${note} Figures are differences to the ${vs} in points.`;
    $("#rd-sort", view).value = sort ? sort.key : "";

    const th = (key, label, cls) => {
      const on = sort?.key === key;
      return `<span role="columnheader" class="${cls}" aria-sort="${on ? (sort.dir > 0 ? "ascending" : "descending") : "none"}"><button type="button" data-sort="${key}">${label}<em aria-hidden="true">${on ? (sort.dir > 0 ? "↑" : "↓") : ""}</em></button></span>`;
    };
    const el = $("#rd-table", view);
    // a list opened with "Show all" stays open while it is sorted or redrawn
    const open = el.querySelector(".rd-t")?.dataset.tab === tab && el.querySelector("[data-more]")?.getAttribute("aria-expanded") === "true";
    if (!rows.length) {
      el.innerHTML = `<div class="empty">No stock ${isMkt ? "in the index" : "in this sector"} meets this ${over(idx, h)}.</div>`;
      return;
    }
    el.innerHTML = `<div class="rd-t h${h}${sort?.key === "rv" || sort?.key === "volp" ? ` s-${sort.key}` : ""}" data-tab="${tab}" role="table" aria-label="${esc(sec.name)}: ${tab}">
      <div role="rowgroup"><div role="row" class="rd-tr rd-th">${th("nm", "Stock", "c-nm")}<span role="columnheader" class="c-line">vs ${lineVs}</span>${HZL.map((l, i) => th(String(i), l, `c-h c-${HZ[i]}${i === h ? " cur" : ""}`)).join("")}${th("rv", "Volume", "c-rv")}${th("volp", "Volatility", "c-vol")}<span role="columnheader" class="c-why">Why listed</span></div></div>
      <div role="rowgroup">${rows.map((r, k) => {
        const cut = capCls(k, CAP, CAP_PHONE);
        const b = baseOf(r), z = zOf(r);
        return `<div role="row" class="rd-tr rowlink${cut ? ` ${cut}` : ""}" data-grp="rd-list" data-t="${esc(r.t)}">
          <span role="cell" class="c-nm"><a class="rl" href="${stockHref(r.t)}">${esc(r.n)}</a><span class="rd-sub"><span class="tk">${esc(r.t)}</span>${(r.tags || []).filter((t) => t !== r.why).slice(0, 2).map((t) => `<span class="tag">${esc(t)}</span>`).join("")}</span></span>
          <span role="cell" class="c-line">${miniLine(relLine(r))}</span>
          ${HZL.map((l, i) => { const v = less(r.ret[i], b[i]); return `<span role="cell" class="n c-h c-${HZ[i]}${i === h ? " cur" : ""} ${far(z[i]) ? "hot" : dir(v)}" data-l="${l}">${pts(v)}${far(z[i]) ? '<span class="sr"> unusual</span>' : ""}</span>`; }).join("")}
          <span role="cell" class="n c-rv${r.rv >= FAR ? " hot" : ""}">${r.rv == null ? "–" : `${r.rv.toFixed(1)}×`}</span>
          <span role="cell" class="c-vol">${r.volp == null ? '<span class="n mu">–</span>' : `${gauge(r.volp)}<span class="rd-vp n" aria-hidden="true">percentile ${Math.round(r.volp * 100)}</span>`}</span>
          <span role="cell" class="c-why">${esc(reason(r))}</span></div>`;
      }).join("")}</div></div>${rows.length > CAP_PHONE ? `<div class="more-wrap">${more("rd-list", rows.length, CAP, { phone: CAP_PHONE })}</div>` : ""}`;
    if (open) el.querySelector("[data-more]")?.click();
  };

  const redraw = () => { headline(); links(); five(); line(); table(); address(`#/m/sector/${sec.id}/${tab}/${HZ[state.h]}`); };
  bindControl(view, "rd-hz", (k) => { state.h = +k; redraw(); });
  bindControl(view, "rd-tab", (k) => { tab = k; state.sort = null; links(); table(); address(`#/m/sector/${sec.id}/${tab}/${HZ[state.h]}`); });
  bindControl(view, "rd-vs", (k) => { state[vsKey] = k; table(); });
  bindControl(view, "rd-scat", (k) => { state.scat = scatPick = k; scatter(); });
  $("#rd-sel", view).addEventListener("change", (e) => { location.hash = `#/m/sector/${e.target.value}/${tab}/${HZ[state.h]}`; });
  $("#rd-sort", view).addEventListener("change", (e) => {
    const k = e.target.value;
    state.sort = k ? { key: k, dir: k === "nm" ? 1 : -1 } : null;
    table();
  });
  $("#rd-table", view).addEventListener("click", (e) => {
    const b = e.target.closest("button[data-sort]");
    if (b) {
      const key = b.dataset.sort;
      state.sort = state.sort?.key === key ? { key, dir: -state.sort.dir } : { key, dir: key === "nm" ? 1 : -1 };
      table();
      $(`#rd-table button[data-sort="${key}"]`, view)?.focus({ preventScroll: true });
    }
  });

  headline(); links(); five(); line(); scatter(); table();
  address(`#/m/sector/${sec.id}/${tab}/${HZ[state.h]}`);
  focusHead(view, opts);
}

// ------------------------------------------------------------------ lines
/** The dates and the slice of a {d, w} line that a span shows; short spans show the last month with the span marked. */
function shownSpan(h, file, idx) {
  const weekly = h === 4;
  const dates = weekly ? file.weeks : file.days;
  const n = weekly || h === 3 ? dates.length : Math.min(dates.length, 21 + 1); // a month at the least
  const from = dates.length - n;
  const span = h < 2 ? { from: dates[dates.length - 1 - SESSIONS[h]], to: dates.at(-1), label: SPAN[h], color: cssVar("--mute"), opacity: 0.1 } : null;
  return {
    dates: dates.slice(from), span, words: `${idx.stale ? `the ${h < 2 ? "month" : SPAN[h]} to ${day(idx.asof)}` : `the past ${h < 2 ? "month" : SPAN[h]}`}${h < 2 ? `, ${SPAN[h]} marked` : ""}`,
    of: (l) => (l ? (weekly ? l.w : l.d)?.slice(from) : null),
  };
}
function rebase(vals) {
  const first = vals?.find((v) => v != null);
  if (!first) return null;
  return vals.map((v) => (v == null ? null : (v / first) * 100));
}
/** Axis figures of a relative line: a decimal only when the line stays close to where it started. */
function levels(vals) {
  const v = vals.filter((x) => x != null);
  const d = Math.max(...v) - Math.min(...v) < 4 ? 1 : 0;
  return (x) => x.toFixed(d);
}
const times2 = (a, b) => (a && b ? a.map((v, i) => (v == null || b[i] == null ? null : (v * b[i]) / 100)) : null);

/** A small relative line with a dashed rule at its starting value. */
function miniLine(vals) {
  const v = vals?.filter((x) => x != null);
  if (!v || v.length < 2) return "";
  const lo = Math.min(...v), hi = Math.max(...v), W = 96, H = 28;
  const x = (i) => 1 + (i / (vals.length - 1)) * (W - 2), y = (p) => 2 + ((hi - p) / (hi - lo || 1)) * (H - 4);
  let d = "", pen = false;
  vals.forEach((p, i) => { if (p == null) { pen = false; return; } d += `${pen ? "L" : "M"}${x(i).toFixed(1)} ${y(p).toFixed(1)}`; pen = true; });
  return `<svg class="rd-mini" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" aria-hidden="true"><line x1="0" x2="${W}" y1="${y(v[0]).toFixed(1)}" y2="${y(v[0]).toFixed(1)}"/><path d="${d}"/></svg>`;
}

/** "On the lists: leader over 1 year, laggard over 1 week; in the whole market: unusual." */
function onLists(entries) {
  const words = (list) => {
    const out = [];
    if (list.includes("unusual")) out.push("unusual");
    for (const [key, word] of [["leaders", "leader"], ["laggards", "laggard"]]) {
      const spans = HZ.filter((h) => list.includes(`${key}:${h}`)).map((h) => ["1 day", "1 week", "1 month", "3 months", "1 year"][HZ.indexOf(h)]);
      if (spans.length) out.push(`${word} over ${spans.length > 1 ? `${spans.slice(0, -1).join(", ")} and ${spans.at(-1)}` : spans[0]}`);
    }
    if (list.includes("largest")) out.push("among the largest");
    return out.join(", ");
  };
  const home = words(entries.filter((e) => !e.startsWith("market:")));
  const market = words(entries.filter((e) => e.startsWith("market:")).map((e) => e.slice(7)));
  return [home && `On the lists: ${home}`, market && `${home ? "in" : "In"} the whole market: ${market}`].filter(Boolean).join("; ") + ".";
}

// ------------------------------------------------------------------ stock
async function stockView(view, idx, [ticker = "", hzArg], opts, prefix) {
  const i = idx.at.get(ticker) ?? byTicker(idx, ticker);
  if (i < 0) { document.title = "Unknown stock · QuantDesk"; return missing(view, ticker ? `No stock called “${ticker}” in the radar.` : "This address names no stock.", opts); }
  const t = idx.stocks.t[i], name = idx.stocks.n[i], sec = idx.sectors[idx.stocks.s[i]];
  const file = await loadFile(sec.id);
  if (!here(prefix)) return;
  const row = file?.rows.find((r) => r.t === t);
  if (!row) { document.title = `${name} · QuantDesk`; return missing(view, `The details for ${name} are not in this build.`, opts); }
  if (HZ.includes(hzArg)) state.h = HZ.indexOf(hzArg);
  document.title = `${name} (${t}) · Market · QuantDesk`;

  const pos = (v) => `${Math.max(0, Math.min(1, v)) * 100}%`;
  view.innerHTML = `<div class="rd-page">
    ${pageHead({ crumb: crumb(`<a href="${sectorHref(sec.id)}">${esc(sec.name)}</a>`, esc(name)), h1: `<span id="rd-h1"></span>`, meta: metaLine(idx), wide: true })}
    <div class="rd-about">
      <p class="rd-id"><b>${esc(name)}</b> <span class="tk">${esc(t)}</span>${row.last == null ? "" : ` <span class="mu">last close</span> <span class="n">$${price(row.last)}</span>`}${row.w == null ? "" : ` <span class="mu">${row.w.toFixed(row.w < 1 ? 2 : 1)}% of the index</span>`}</p>
      ${row.say ? clamp(esc(row.say), { lines: 3, cls: "rd-say" }) : ""}
      ${row.tags?.length ? `<p class="rd-tags">${row.tags.map((x) => `<span class="tag">${esc(x)}</span>`).join("")}</p>` : ""}
      ${row.in?.length ? `<p class="rd-onlists">${esc(onLists(row.in))}</p>` : ""}
    </div>
    <div class="rd-bar">${control("rd-hz", hzItems, state.h, "Time span")}</div>
    <section class="card"><div class="card-head"><div class="title-row"><h2>Relative line</h2>${infoButton("rd-i-rel", "Explain this chart")}</div><span class="meta" id="rd-linemeta"></span></div>
      <div class="info" id="rd-i-rel">The share price divided by the sector fund (solid) and by the S&amp;P 500 fund (dashed), both set to 100 at the start of the span shown. Rising means the stock did better. It compounds day by day, so it can differ from the simple differences in the table.</div>
      <div id="rd-line" class="rd-sline" role="group"></div></section>
    <section class="pane mt" aria-label="Five time spans"><div class="ph"><h2>Five time spans</h2><span class="r">differences in points</span>${infoButton("rd-i-five", "Explain these figures")}</div>
      <div class="info" id="rd-i-five">1D, 1W, 1M, 3M and 1Y are 1, 5, 21, 63 and 252 trading days; returns include dividends. Differences and own moves are in percentage points. ${howSized("its sector (or the market)")} The small bar runs to 4×, with marks at 2×.</div>
      <div id="rd-fivet"></div></section>
    <section class="card mt"><div class="card-head"><div class="title-row"><h2>Risk</h2>${infoButton("rd-i-risk", "Short definitions")}</div></div>
      <div class="info" id="rd-i-risk"><b>A normal day</b>: the typical swing from one close to the next over the past month, against the past year. <b>Volatility</b>: where the past month’s swings sit among the past year’s. <b>Beta</b>: how far it usually moves when the market (or sector) moves 1%. <b>Drawdown</b>: distance below the highest close of the past year. <b>Daily range</b>: from the day’s low to its high (an overnight gap counts too), average of 14 days. <b>95% one-day loss</b>: on 19 days in 20 the loss was smaller. <b>Volume</b>: the past week against the 3 months before. <b>Averages</b>: distance to the 50 and 200 day average price, also counted in daily ranges. <b>52-week range</b>: 0% is the low, 100% the high.</div>
      <div class="stats rd-risk">
        ${stat("A normal day now", row.vol21 == null ? "–" : `±${(row.vol21 * 100).toFixed(1)}%`, `close to close, past month${row.vol252 == null ? "" : ` · usually ±${(row.vol252 * 100).toFixed(1)}%`}`, { klass: row.vol252 != null && row.vol21 >= FAR * row.vol252 ? "hot" : "" })}
        ${stat("Volatility, past year", row.volp == null ? "–" : whole(row.volp), "percentile of its own past year")}
        ${stat("Beta to the market", fixed(row.betam), `to the sector ${fixed(row.beta)}`)}
        ${stat("Drawdown now", chg(row.dd), `worst of the year ${chg(row.mdd)}`)}
        ${stat("Average daily range", row.atr == null ? "–" : `${(row.atr * 100).toFixed(1)}%`, "from the day’s low to its high, average of 14 days")}
        ${stat("95% one-day loss", row.var95 == null ? "–" : `${(row.var95 * 100).toFixed(1)}%`, row.var95 == null ? "" : `on 1 day in 20 it lost more than ${(row.var95 * 100).toFixed(1)}%`)}
        ${stat("Relative volume", row.rv == null ? "–" : `${row.rv.toFixed(1)}×`, "past week against usual", { klass: row.rv >= FAR ? "hot" : "" })}
        ${stat("50-day average", chg(row.d50), row.a50 == null ? "" : `${signed(row.a50)} daily ranges`)}
        ${stat("200-day average", chg(row.d200), row.a200 == null ? "" : `${signed(row.a200)} daily ranges`)}
        ${stat("52-week range", whole(row.p52), row.p52 == null ? "" : `<span class="rd-range" aria-hidden="true"><i style="left:${pos(row.p52)}"></i></span><span class="rd-ends"><span>low</span><span>high</span></span>`)}
      </div><div class="more-wrap">${more("rd-risk", 10, 10, { phone: 6, label: "All figures (10)", less: "Fewer figures" })}</div></section></div>`;
  $$(".rd-risk .stat", view).forEach((el, k) => {
    const cut = capCls(k, 10, 6);
    if (cut) el.classList.add(cut);
    el.dataset.grp = "rd-risk";
  });
  const volStat = $$(".rd-risk .stat", view)[1];
  if (row.volp != null) volStat.insertAdjacentHTML("beforeend", gauge(row.volp));

  const headline = () => {
    const h = state.h, d = less(row.ret[h], file.ret[h]), n = d == null ? null : Math.abs(d * 100).toFixed(1), z = row.z?.[h];
    let t = d == null ? `${name}: no figure for this span.` :
      `${name} ${was(idx)} ${n === "0.0" ? "level with" : `${n} points ${d > 0 ? "ahead of" : "behind"}`} its sector ${over(idx, h)}.`;
    // the size belongs to the own move, which can differ from the plain difference, even in sign
    if (d != null && far(z)) t += Math.sign(z) === Math.sign(d) ? ` Its own move ${was(idx)} ${usual(z)}.` :
      ` Allowing for how it usually moves with the sector, that ${was(idx)} ${z > 0 ? "better" : "worse"} than expected, by ${Math.abs(z).toFixed(1)}× its usual size.`;
    $("#rd-h1", view).textContent = t;
  };

  const line = () => {
    const el = $("#rd-line", view), h = state.h;
    if (!row.line) {
      el.innerHTML = `<p class="muted rd-noline">No price line today: lines are published only for stocks on one of the sector’s lists.</p>`;
      $("#rd-linemeta", view).textContent = "";
      return;
    }
    const s = shownSpan(h, file, idx);
    const vsSec = rebase(s.of(row.line)), vsMkt = rebase(times2(s.of(row.line), s.of(file.line)));
    const end = (v) => v?.filter((x) => x != null).at(-1);
    el.setAttribute("aria-label", `${name} relative line over ${s.words}: against the sector from 100 to ${fixed(end(vsSec), 1)}${vsMkt ? `, against the S&P 500 from 100 to ${fixed(end(vsMkt), 1)}` : ""}.`);
    $("#rd-linemeta", view).textContent = s.words;
    lineChart(el, {
      dates: s.dates, fill: true, endLabels: true, yFormat: levels([...(vsSec || []), ...(vsMkt || [])]), bands: [{ y: 100 }], spans: s.span ? [s.span] : [],
      series: [
        { name: "against sector", values: vsSec, color: cssVar("--ink") },
        ...(vsMkt ? [{ name: "against S&amp;P 500", values: vsMkt, color: cssVar("--mute"), dash: "4 4", width: 1.5 }] : []),
      ],
    });
  };

  const zCell = (z) => {
    if (z == null) return ["mu", "–"];
    const w = (Math.min(Math.abs(z), 4) / 4) * 50;
    return [far(z) ? "hot" : "", `${signedTimes(z)}<span class="rd-z" aria-hidden="true"><i class="${far(z) ? "far" : ""}" style="left:${z >= 0 ? 50 : 50 - w}%;width:${w}%"></i></span>`];
  };
  const diff = (base) => (k) => { const d = less(row.ret[k], base?.[k]); return [dir(d), pts(d)]; };
  const own = (v, z) => (v ? [["Own move", (k) => [far(z?.[k]) ? "hot" : dir(v[k]), pts(v[k])]]] : []);
  const five = () => {
    $("#rd-fivet", view).innerHTML = spanTable([
      ["Stock", (k) => [dir(row.ret[k]), chg(row.ret[k])]],
      ["Sector", (k) => [dir(file.ret[k]), chg(file.ret[k])]],
      ["vs sector", diff(file.ret)],
      ...own(row.own, row.z),
      ["× usual", (k) => zCell(row.z?.[k])],
      ["S&amp;P 500", (k) => [dir(file.mret?.[k]), chg(file.mret?.[k])], "rule"],
      ["vs market", diff(file.mret)],
      ...own(row.ownm, row.zm),
      ["× usual", (k) => zCell(row.zm?.[k])],
    ], state.h, `${name}, its sector and the S&P 500 over five time spans`);
  };

  const redraw = () => { headline(); line(); five(); address(`${stockHref(t)}/${HZ[state.h]}`); };
  bindControl(view, "rd-hz", (k) => { state.h = +k; redraw(); });
  redraw();
  focusHead(view, opts);
}

// ------------------------------------------------------------------ find
/** Open a stock from the find box: by exact ticker (or merged share class), or by name. */
export async function radarFind(q, by) {
  const s = norm(q);
  if (!s) return false;
  const idx = await loadIndex();
  if (!idx) return false;
  let i = -1;
  if (by === "ticker") i = byTicker(idx, q);
  else {
    const want = NICKNAMES[s] || s, names = idx.stocks.n.map(norm);
    i = names.findIndex((x) => x.startsWith(want));
    if (i < 0 && want.length >= 3) i = names.findIndex((x) => x.includes(want));
  }
  if (i < 0) return false;
  location.hash = stockHref(idx.stocks.t[i]);
  return true;
}
