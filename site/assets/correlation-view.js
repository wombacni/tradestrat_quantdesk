// Correlation of the strategies' daily returns: the matrix, with a readout for the tapped or hovered pair.
import { registerView } from "./router.js";
import { $, esc, tip, fNum, thousands, none } from "./lab-kit.js";
import { loadLab, corrModel } from "./lab-data.js";
import { heatTable, bindHeat } from "./charts-lab.js";
import { failed } from "./tiles.js";
import { reveal } from "./reveal.js";

const trunc = (s, n) => (s.length > n ? `${s.slice(0, n - 1)}…` : s);
const info = (min) => `How closely two strategies' daily returns move together, on the days both have a return (blank: fewer than ${min} shared days). 1 means the same bet, 0 unrelated, below 0 opposite. Tap or hover a cell for the pair and the number of shared days.`;
const color = (v) => (v >= 0 ? `background:color-mix(in srgb, var(--text) ${Math.round(Math.min(1, v) * 38)}%, var(--raised))` : `background:color-mix(in srgb, var(--note) ${Math.round(Math.min(1, -v) * 60)}%, var(--raised))`);

export function matrixHtml(m) {
  const nameTip = (name, inner) => tip(name, inner, { title: "Strategy", cls: "plain" });
  return heatTable({
    rows: m.names.map((n, i) => `<span class="hn">${i + 1}</span>${nameTip(n, `<span class="rv-hl">${esc(trunc(n, 26))}</span>`)}`),
    cols: m.names.map((n, i) => nameTip(n, i + 1)),
    values: m.vals, fmt: (v) => (v === 1 ? "·" : fNum(v, 2).replace("0.", ".")), color, cls: "rv-cm",
  });
}

/** The pair of cell (r, c): names that lead to the two strategies, the value and the shared days. */
export function readHtml(m, r, c) {
  const link = (i) => `<a class="rv-link" href="#/research/s/${encodeURIComponent(m.ids[i])}">${esc(m.names[i])}</a>`;
  return `${link(r)} and ${link(c)}: correlation <b>${fNum(m.vals[r][c])}</b>${r === c ? "" : ` over <b>${thousands(m.overlap(r, c))}</b> shared days`}.`;
}

async function open(el, _params, ctx) {
  ctx.setHead({ title: "Correlation" });
  const lab = await loadLab().catch(() => null);
  if (ctx.signal.aborted) return;
  if (!lab) { el.innerHTML = failed("No research results in this build yet."); return; }
  ctx.setHead({ title: "Correlation", tags: lab.benchmark_synthetic ? ['<span class="synth">Synthetic benchmark</span>'] : [] });
  const m = corrModel(lab);
  const more = m.empty ? "" : `<p>${m.sentence}</p>${m.note ? `<p>${esc(m.note)}</p>` : ""}`;
  el.innerHTML = `<div class="rv-corhead"><div class="rv-line"><span class="rv-meta">daily returns, headline period</span><button type="button" class="info-btn" data-info="rv-info-cor" data-info-title="Correlation" aria-label="Explain">i</button>${m.empty ? "" : `<span class="rv-meta">Tap or hover a cell.</span>`}</div>
    <div class="info" id="rv-info-cor">${info(m.min)}${more}</div>
    ${m.empty ? "" : `<div class="rv-read rv-pair" aria-live="polite"></div>`}</div>
    ${m.empty ? none(m.empty) : `<div class="scroll-x rv-matrix">${matrixHtml(m)}</div>`}`;
  if (m.empty) return;
  const wrap = $(".rv-matrix", el), read = $(".rv-pair", el);
  const show = (r, c) => { read.innerHTML = `<span>${readHtml(m, r, c)}</span>`; };
  let ready = false; // the pair chosen at the start moves nothing
  bindHeat(wrap, (r, c) => { show(r, c); if (ready) reveal(read, { from: wrap, back: "Back to matrix", signal: ctx.signal }); }, { signal: ctx.signal });
  // the most alike pair is chosen at the start, so that the readout says something
  if (m.hi) wrap.querySelector(`td[data-r="${m.order.indexOf(m.hi.a)}"][data-c="${m.order.indexOf(m.hi.b)}"]`)?.click();
  ready = true;
  wrap.addEventListener("mouseover", (e) => { const td = e.target.closest("td[data-r]"); if (td) show(+td.dataset.r, +td.dataset.c); }, { signal: ctx.signal });
}

export function initCorrelation() {
  registerView({
    match: (parts) => (parts.length === 2 && parts[0] === "research" && parts[1] === "correlation" ? {} : null),
    open,
  });
}
