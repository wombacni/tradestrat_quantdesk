// Return and risk: the risk/return map of the research desk, both views of it.
// A tap picks a point and shows its figures and the way to its strategy. SPY and QQQ are hollow.
import { registerView } from "./router.js";
import { $, $$, esc, tip, pill, shortName } from "./lab-kit.js";
import { loadLab, mapPoints, closestOf } from "./lab-data.js";
import { leaderboardKeep } from "./leaderboard-view.js";
import { pointsChart } from "./charts-lab.js";
import { failed } from "./tiles.js";
import { reveal } from "./reveal.js";
import { swipeTabs } from "./swipe-tabs.js";

export const MAP_INFO = "Every strategy as a point over its headline period, after costs (in sample for the records marked so); SPY and QQQ are the reference points. The Sharpe view is above the T-bill for all points, or total return for all of them. Up and to the left is better in the first view (more return for less volatility); up and to the right in the second (higher Sharpe, shallower drawdown). Greyed points are hidden by the leaderboard filters. Tap a point for its numbers, tap again to open it.";
const MODES = [["rv", "Return vs volatility"], ["sd", "Sharpe vs drawdown"]];
const pct0 = (v) => `${v < 0 && Math.round(v * 100) ? "−" : ""}${Math.abs(v * 100).toFixed(0)}%`;
const one = (v) => `${v < 0 && +Math.abs(v).toFixed(1) ? "−" : ""}${Math.abs(v).toFixed(1)}`;

// kept while the page is open
const ui = { mode: "rv", variants: false, picked: null };

/** The figures of one point; `s` is its record (none for SPY and QQQ). */
export function cardHtml(p, s) {
  if (!p) return `<p class="rv-hint">Tap a point for its numbers, tap again to open it.</p>`;
  return `<h3>${esc(p.name)}</h3>${s ? `<div>${pill(s.verdict)}</div>` : `<div class="rv-sub">reference</div>`}
    <dl>${p.facts.map(([k, v]) => `<div><dt>${esc(k)}</dt><dd class="mono">${esc(v)}</dd></div>`).join("")}</dl>
    ${p.kind === "reference" ? "" : `<a class="pill" href="#/research/s/${encodeURIComponent(p.id)}" aria-label="Open ${esc(shortName(p.name))}">Open strategy</a>`}`;
}

async function open(el, _params, ctx) {
  ctx.setHead({ title: "Return and risk" });
  const lab = await loadLab().catch(() => null);
  if (ctx.signal.aborted) return;
  if (!lab) { el.innerHTML = failed("No research results in this build yet."); return; }
  // in the head on a wide screen; on a phone the title needs the room, so it stands in the line under it
  const synth = (cls) => tip("SPY and QQQ prices are synthetic in this build, so excess returns and every relative figure are not real.", "Synthetic benchmark", { title: "Synthetic benchmark", cls: `tag ${cls}` });
  ctx.setHead({ title: "Return and risk", tags: lab.benchmark_synthetic ? [synth("rv-tag2")] : [] });
  const records = Object.fromEntries((lab.strategies || []).map((s) => [s.id, s]));
  const nVar = (lab.strategies || []).filter((s) => s.variant_of).length;
  const narrow = matchMedia("(max-width: 759px)");
  // what the leaderboard's filters leave; its overlay switch is where this one starts
  const kept = leaderboardKeep(lab);
  ui.variants = kept.variants;
  const overlays = new Set((lab.strategies || []).filter((s) => s.variant_of).map((s) => s.id));
  const model = () => {
    // overlays switched on only here were never in the leaderboard's list, so its filters did not hide them
    const keep = ui.variants && !kept.variants ? new Set([...kept.ids, ...overlays]) : kept.ids;
    return mapPoints(lab, { mode: ui.mode, keep, variants: ui.variants, narrow: narrow.matches });
  };
  // the card is not empty at the start: the record closest to passing
  ui.picked ??= closestOf((lab.strategies || []).filter((s) => !s.variant_of))[0]?.s.id ?? null;

  el.innerHTML = `<div class="rv-line"><span class="rv-meta">headline period</span><button type="button" class="info-btn" data-info="rv-info-map" data-info-title="Risk and return" aria-label="Explain">i</button>${lab.benchmark_synthetic ? synth("rv-phone") : ""}</div>
    <div class="info" id="rv-info-map">${MAP_INFO}<p class="rv-note"></p></div>
    <div class="rv-map">
      <div class="rv-mapmain">
        <div class="seg rv-mode" data-swipe-tabs role="group" aria-label="View">${MODES.map(([k, l]) => `<button type="button" data-k="${k}" aria-pressed="${k === ui.mode}"><span>${l}</span></button>`).join("")}</div>
        <div class="plot rv-points" data-swipe-body></div>
      </div>
      <div class="rv-foot">${nVar ? `<button type="button" class="pill rv-variants" aria-pressed="${ui.variants}"></button>` : ""}</div>
      <div class="well rv-card" aria-live="polite"></div>
    </div>`;

  const plot = $(".rv-points", el), side = $(".rv-card", el), vb = $(".rv-variants", el);
  let chart = null, ctrl = null, now = null;
  const show = (id) => {
    ui.picked = id;
    const p = now.points.find((x) => x.id === id);
    side.innerHTML = cardHtml(p, p && records[p.id]);
  };
  const draw = () => {
    now = model();
    ctrl?.abort();
    ctrl = new AbortController();
    chart?.dispose?.();
    chart = null;
    if (vb) vb.textContent = ui.variants ? `Hide the ${nVar} VIX overlay tests` : `Show ${nVar} VIX overlay tests`;
    vb?.setAttribute("aria-pressed", String(ui.variants));
    $(".rv-note", el).textContent = now.note;
    if (!now.points.some((p) => p.id === ui.picked)) ui.picked = null;
    plot.innerHTML = "";
    show(ui.picked);
    if (!now.points.length) { plot.innerHTML = `<p class="rs-none">No statistics to plot.</p>`; return; }
    const rv = ui.mode === "rv";
    chart = pointsChart(plot, {
      points: now.points.map((p) => ({ id: p.id, x: p.x, y: p.y, r: p.r, hollow: p.hollow, dim: p.dim, label: p.label, color: p.kind === "reference" ? "var(--note)" : "var(--text)" })),
      xFmt: pct0, yFmt: rv ? pct0 : one, xLabel: now.xLabel, yLabel: now.yLabel, selected: ui.picked, signal: ctrl.signal,
      label: `Risk and return, ${MODES.find(([k]) => k === ui.mode)[1]}`,
      onSelect: (p) => { show(p?.id ?? null); if (p) reveal(side, { from: plot, signal: ctx.signal }); },
      onOpen: (p) => { if (p && records[p.id]) location.hash = `#/research/s/${encodeURIComponent(p.id)}`; },
    });
  };
  ctx.signal.addEventListener("abort", () => ctrl?.abort());
  draw();
  narrow.addEventListener("change", draw, { signal: ctx.signal });
  $(".rv-mode", el).addEventListener("click", (e) => {
    const b = e.target.closest("button[data-k]");
    if (!b || b.dataset.k === ui.mode) return;
    ui.mode = b.dataset.k;
    $$(".rv-mode button", el).forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
    draw();
  }, { signal: ctx.signal });
  swipeTabs(el, { signal: ctx.signal });
  vb?.addEventListener("click", () => { ui.variants = !ui.variants; draw(); }, { signal: ctx.signal });
}

export function initMap() {
  registerView({
    match: (parts) => (parts.length === 2 && parts[0] === "research" && parts[1] === "map" ? {} : null),
    open,
  });
}
