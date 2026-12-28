// Robustness tab of a strategy: folds, parameter sensitivity, choice years vs later years, costs, deflated Sharpe.
import { esc, capCls, more } from "./util.js";
import { isNum, fNum, fPct, table, yr, thousands, METRIC, card, none, isExcess, DSR_EXPLAIN, dsrHot } from "./lab-kit.js";
import { barsChart, pointsChart, heatTable, bindHeat, heatStyle, readoutHtml } from "./charts-lab.js";
import { reveal } from "./reveal.js";

const pv = (v) => (v == null ? "none" : typeof v === "number" ? String(+v.toFixed(4)) : String(v).replace(/_/g, " ")); // null: the setting is off
const samep = (a, b) => !!a && !!b && Object.keys(a).length === Object.keys(b).length && Object.keys(a).every((k) => a[k] === b[k]);
const words = (s) => String(s).replace(/_/g, " "); // raw text: readouts and chart labels escape for themselves
const esc0 = (s) => esc(words(s));
const SERIES = "var(--s1)"; // blue is the strategy, as the explanations say

export function render(root, t, c) {
  const signal = c?.signal;
  const sharpeLabel = isExcess(t.info) ? "Sharpe above T-bill" : "Sharpe, total return";
  const folds = foldsView(t), sens = sensView(t), scatter = scatterView(t), costs = costView(t, sharpeLabel);
  root.innerHTML = `<div class="sd-tab">
    ${folds ? card("Walk-forward folds", folds.body, { meta: folds.meta, info: folds.info }) : ""}
    <div class="sd-pair">
      ${sens ? card("Parameter sensitivity", `<div class="sd-sens">${sens.body}</div>`, { meta: sens.meta, info: sens.info }) : ""}
      ${card("Choice years vs later years", `<div class="sd-scat">${scatter.body}</div>`, { meta: "every trial", info: scatter.info, cls: sens ? "" : "sd-wide" })}
    </div>
    <div class="sd-pair">
      ${card("Trading costs", `<div class="sd-costs">${costs.body}</div>`, { meta: costs.meta, info: costs.info })}
      ${dsrCard(t)}
    </div>
    ${costPaths(t, sharpeLabel)}
  </div>`;
  sens?.bind?.(root, signal);
  scatter.bind?.(root, signal);
  costs.bind?.(root, signal);
}

/** The same daily path before costs, after costs and at double cost (private build only). */
export function costPaths(t, sharpeLabel) {
  const c = t.cost_paths;
  if (!c) return "";
  const names = { gross: "before costs", net: "after costs", double: "at double cost" }, kinds = Object.keys(names);
  const figures = [["CAGR", "cagr", fPct], [sharpeLabel, isExcess(t.info) ? "sharpe_excess" : "sharpe", fNum], ["Max drawdown", "max_drawdown", fPct], ["Total return", "total_return", fPct]];
  const body = Object.entries(c.periods).map(([k, p]) => `<h4 class="sd-cph">${esc(t.periods[k]?.label || k)}</h4>${table({
    head: ["", ...kinds.map((x) => names[x][0].toUpperCase() + names[x].slice(1))],
    rows: figures.map(([label, key, f]) => ({ cells: [label, ...kinds.map((x) => (p[x] ? f(p[x][key]) : "–"))] })), cls: "cmp",
  })}`).join("");
  const gone = c.missing.length ? `<p class="sv-foot">The path ${c.missing.map((x) => names[x]).join(" and ")} was never computed for this record.</p>` : "";
  return card("Before and after costs", body + gone, { meta: "the same trades", info: "The daily returns of this record with no trading cost, with the cost assumed in the test, and with twice that cost. The curves are on the Overview tab. The gap between the first two columns is what trading takes away." });
}

// ------------------------------------------------------------------ walk-forward folds
export function foldSummary(t) {
  const f = t.folds, metric = f.folds.find((x) => x.metric)?.metric || t.sensitivity?.metric || "sharpe";
  return `${esc0(metric)}: the test years average ${fNum(f.mean_test_metric)} against ${fNum(f.mean_train_metric)} in training; ${fPct(f.share_positive_test, 0)} of the test years are positive; the chosen settings changed ${f.n_param_changes ?? "–"} times.`;
}

function foldsView(t) {
  const f = t.folds, fs = f?.folds;
  if (!fs?.length) return null;
  const vals = fs.flatMap((x) => [x.train_metric, x.test_metric]).filter(isNum);
  const lo = Math.min(0, ...vals), hi = Math.max(0.001, ...vals), z = (-lo / (hi - lo)) * 100;
  const bar = (v, k) => {
    if (!isNum(v)) return `<span class="sd-fbar"><span class="sec">–</span></span>`;
    const w = (Math.abs(v) / (hi - lo)) * 100;
    return `<span class="sd-fbar ${k}"><span class="sd-ftr" style="--z:${z.toFixed(2)}%"><i style="${v < 0 ? `right:${(100 - z).toFixed(2)}%` : `left:${z.toFixed(2)}%`};width:${w.toFixed(2)}%"></i></span><b>${fNum(v, 2)}</b></span>`;
  };
  const rows = fs.map((x, i) => {
    const prev = fs[i - 1]?.params, ts = x.test || [], y0 = yr(ts[0]), y1 = yr(ts[1]);
    const chips = Object.entries(x.params || {}).map(([k, v]) => `<span class="sd-pc${prev && prev[k] !== v ? " chg" : ""}"><em>${esc(k.replace(/_/g, " "))}</em>${esc(pv(v))}</span>`).join("");
    return `<div class="sd-fold ${capCls(i, 10, 5)}" data-grp="sd-folds">
      <div class="sd-fd"><b>${y0 === y1 ? y0 : `${y0}–${y1}`}</b>${x.holdout ? `<span class="sd-tag">holdout</span>` : ""}<small>train ${yr(x.train?.[0])}–${yr(x.train?.[1])}</small></div>
      <div class="sd-chips">${chips || `<span class="sec">no parameters</span>`}</div>
      <div class="sd-fb">${bar(x.train_metric, "tr")}${bar(x.test_metric, "te")}</div></div>`;
  }).join("");
  return {
    meta: `${f.n_folds} folds`,
    info: `Walk-forward testing: for each test year the settings are chosen using only the years before it, then used on the test year, which that choice has not seen. Each row is one fold: the chosen settings (highlighted where they changed from the year before) and the metric on the training years against the test year. A big gap between the two bars is the signature of overfitting.<p>${foldSummary(t)}</p>`,
    body: `<div class="sd-fold-head"><span>Test year</span><span>Chosen settings <em>(changed ones highlighted)</em></span><span class="sd-fkey"><i class="tr"></i>training <i class="te"></i>test</span></div>${rows}<div class="more-wrap">${more("sd-folds", fs.length, 10, { phone: 5 })}</div>`,
  };
}

// ------------------------------------------------------------------ parameter sensitivity
/** The paragraph with the plateau / peak sentence. */
export function sensSummary(sn) {
  const sum = sn.is_summary;
  return sum ? `<p>The chosen setting scored ${fNum(sum.chosen)} in-sample, at the ${fPct(sum.chosen_percentile, 0)} point of ${thousands(sn.n_rows)} parameter sets (lowest ${fNum(sum.min)}, median ${fNum(sum.median)}, highest ${fNum(sum.max)}); ${fPct(sum.share_positive, 0)} of them are positive. ${sum.chosen_percentile >= 0.95 && sum.median < 0.6 * sum.chosen ? "It sits at the top of a field that is mostly weaker: a sign of a picked peak." : sum.median >= 0.7 * sum.chosen ? "Most neighbouring settings do nearly as well: a plateau, not a spike." : ""}</p>` : "";
}

function sensView(t) {
  const sn = t.sensitivity;
  if (!sn) return null;
  const varying = Object.entries(sn.axes || {}).filter(([, v]) => v.length >= 2).map(([k]) => k);
  const oneBar = varying.length === 1 || (varying.length > 1 && !(sn.grids || []).length);
  const view = {
    meta: sn.metric ? `in-sample ${esc(METRIC[sn.metric] ? sn.metric : sn.metric)}` : "",
    info: `Each cell is the average in-sample result for one pair of parameter values (other parameters averaged); the outlined cell is the setting that was chosen. A broad region of similar colour (a plateau) means the result does not hinge on exact values; one bright cell in a dull field means a lucky pick.${sensSummary(sn)}${oneBar ? `<p>Only <b>${esc0(varying[0])}</b> varies; mean in-sample result for each value.</p>` : ""}${sn.note ? `<p>${esc(sn.note)}</p>` : ""}`,
  };
  if (!varying.length) return { ...view, body: none("Only one parameter setting was evaluated, so there is nothing to compare.") };

  if (oneBar) {
    const ax = varying[0], vals = sn.axes[ax];
    const m = vals.map((v) => { const xs = (sn.rows || []).filter((r) => r.params?.[ax] === v && isNum(r.is)).map((r) => r.is); return xs.length ? xs.reduce((a, b) => a + b, 0) / xs.length : null; });
    const read = (i) => readoutHtml([[words(ax), pv(vals[i])], ["In-sample", fNum(m[i], 2)]]);
    return {
      ...view,
      body: `<div class="sd-bars"></div><div class="readout sd-read" aria-live="polite"></div>`,
      bind(root, signal) {
        const el = root.querySelector(".sd-bars"), out = root.querySelector(".sd-sens .sd-read");
        const chosen = vals.findIndex((v) => v === sn.chosen?.[ax]);
        out.innerHTML = read(Math.max(0, chosen));
        barsChart(el, {
          cats: vals.map(pv), catLabel: (i) => pv(vals[i]), fmt: (v) => fNum(v, 2), label: `In-sample result by ${words(ax)}`, signal,
          series: [{ name: "In-sample", values: m, color: SERIES }],
          onRead: (i) => { if (i != null) out.innerHTML = read(i); },
        });
      },
    };
  }

  const first = sn.grids[0];
  const select = (label, cls, cur) => `<label class="lb-sel1 sd-sel"><span>${label}</span><select class="${cls}">${varying.map((a) => `<option value="${esc(a)}"${a === cur ? " selected" : ""}>${esc0(a)}</option>`).join("")}</select></label>`;
  return {
    ...view,
    body: `<div class="sd-tools">${select("Across", "sd-sx", first.x_axis)}${select("Down", "sd-sy", first.y_axis)}</div><div class="sd-grid"></div><div class="readout sd-read" aria-live="polite"></div>`,
    bind(root, signal) {
      let xa = first.x_axis, ya = first.y_axis;
      const box = root.querySelector(".sd-sens"), grid = box.querySelector(".sd-grid"), out = box.querySelector(".sd-read");
      const draw = () => {
        const g = sn.grids.find((q) => (q.x_axis === xa && q.y_axis === ya) || (q.x_axis === ya && q.y_axis === xa));
        if (xa === ya || !g) { grid.innerHTML = none(xa === ya ? "Choose two different parameters." : "This pair of parameters was not varied together."); out.textContent = ""; return; }
        const flip = g.x_axis !== xa;
        const xv = flip ? g.y_values : g.x_values, yv = flip ? g.x_values : g.y_values;
        const m = flip ? g.x_values.map((_, j) => g.y_values.map((__, i) => g.is_mean[i][j])) : g.is_mean;
        const cx = flip ? g.chosen_y_index : g.chosen_x_index, cy = flip ? g.chosen_x_index : g.chosen_y_index;
        const flat = m.flat().filter(isNum), scale = Math.max(0.01, ...flat.map(Math.abs));
        // a new element each time, so the listeners of the last table go with it
        grid.style.setProperty("--n", yv.length);
        grid.innerHTML = `<div class="scroll-x">${heatTable({ rows: yv.map((v) => esc(pv(v))), cols: xv.map((v) => esc(pv(v))), values: m, fmt: (v) => fNum(v, 2), color: (v) => heatStyle(v, scale), mark: isNum(cx) && isNum(cy) ? [cy, cx] : null, cls: "sg", corner: `${esc0(ya)} ↓ / ${esc0(xa)} →` })}</div>`;
        out.innerHTML = `Outlined cell: the chosen setting${isNum(cx) ? "" : " (not on these axes)"}. Tap a cell for its value.`;
        bindHeat(grid.firstElementChild, (r, c2) => { out.innerHTML = `<span>${esc0(ya)} <b>${esc(pv(yv[r]))}</b>, ${esc0(xa)} <b>${esc(pv(xv[c2]))}</b>: in-sample <b>${fNum(m[r][c2])}</b> (other parameters averaged)</span>`; reveal(out, { from: grid, back: "Back to the table", signal }); }, { signal });
      };
      draw();
      box.querySelector(".sd-sx").addEventListener("change", (e) => { xa = e.target.value; draw(); }, { signal });
      box.querySelector(".sd-sy").addEventListener("change", (e) => { ya = e.target.value; draw(); }, { signal });
    },
  };
}

// ------------------------------------------------------------------ choice years vs later years
export function scatterModel(t) {
  const sn = t.sensitivity, f = t.folds;
  let pts = (sn?.is_vs_oos_points || []).map((p) => ({ x: p.is, y: p.oos, params: p.params, label: "" }));
  let basis = "parameter sets";
  if (!pts.length && f?.points?.length) { pts = f.points.filter((p) => isNum(p.train_metric) && isNum(p.test_metric)).map((p) => ({ x: p.train_metric, y: p.test_metric, params: p.params, label: yr(p.test_start) })); basis = "walk-forward folds"; }
  pts = pts.filter((p) => isNum(p.x) && isNum(p.y));
  const metric = sn?.metric || f?.folds?.[0]?.metric || "sharpe";
  const chosen = sn?.chosen;
  const isChosen = (p) => !!chosen && samep(p.params, chosen);
  if (!pts.length) {
    const sum = sn?.is_summary;
    return { pts, basis, metric, isChosen, empty: `Later-year results per trial were not recorded${sum ? `; the in-sample results range from ${fNum(sum.min)} to ${fNum(sum.max)} (median ${fNum(sum.median)})` : ""}.` };
  }
  const mean = (k) => pts.reduce((a, p) => a + p[k], 0) / pts.length;
  const gap = mean("x") - mean("y"), ch = pts.find(isChosen);
  const note = `${pts.length} ${basis}. On average the ${esc0(metric)} on later years is ${fNum(Math.abs(gap))} ${gap >= 0 ? "below" : "above"} the in-sample one${ch ? `; the chosen setting scored ${fNum(ch.x)} in-sample and ${fNum(ch.y)} later` : ""}.`;
  return { pts, basis, metric, isChosen, note };
}

/** The values shown in the tooltip. */
function pointRead(m, p) {
  const name = m.isChosen(p) ? "Chosen setting" : m.basis === "parameter sets" ? "Parameter set" : `Fold ${esc(p.label)}`;
  return `<b class="sd-rt">${name}</b>${readoutHtml([...Object.entries(p.params || {}).map(([k, v]) => [words(k), pv(v)]), ["In-sample", fNum(p.x)], ["Later years", fNum(p.y)]])}`;
}

function scatterView(t) {
  const m = scatterModel(t);
  const info = `Each point is one variant that was tried: its result on the years used to choose settings (across) against its result on later years (up). On the dashed diagonal the two agree. Points below it did worse later: the shortfall is the overfitting gap. If most sit well below, the ranking on the choice years was mostly noise.${m.note ? `<p>${m.note}</p>` : ""}`;
  if (m.empty) return { info, body: none(m.empty) };
  return {
    info,
    body: `<div class="sd-sq"></div><div class="readout sd-read sd-col" aria-live="polite"></div><p class="sd-foot">${m.pts.length} ${m.basis}</p>`,
    bind(root, signal) {
      const box = root.querySelector(".sd-scat"), out = box.querySelector(".sd-read");
      const points = m.pts.map((p, i) => {
        const ch = m.isChosen(p);
        return { id: i, x: p.x, y: p.y, label: ch ? "chosen" : p.label, color: ch ? "var(--note)" : "var(--sec)", accent: ch, r: ch ? 6.5 : 4.2, hollow: false };
      });
      const start = m.pts.findIndex(m.isChosen);
      const show = (p) => { if (p) out.innerHTML = pointRead(m, m.pts[p.id]); };
      if (start >= 0) show({ id: start });
      pointsChart(box.querySelector(".sd-sq"), {
        points, diag: true, diagLabel: "later = in-sample", square: true, xFmt: (v) => fNum(v, 1), yFmt: (v) => fNum(v, 1),
        xLabel: `in-sample ${words(m.metric)} →`, yLabel: `later years ${words(m.metric)} ↑`,
        selected: start >= 0 ? start : null, onSelect: (p) => { show(p); if (p) reveal(out, { from: box, signal }); }, label: "Choice years against later years", signal,
      });
    },
  };
}

// ------------------------------------------------------------------ trading costs
export function costSentence(be, metric, sharpeLabel, unit, mult) {
  return be && isNum(be.breakeven)
    ? `The ${metric === "sharpe" ? sharpeLabel : "CAGR"} reaches zero at about ${fNum(be.breakeven, mult ? 1 : 0)}${unit}${be.extrapolated ? ", extrapolated from the last two measured levels, not measured" : ""}.`
    : be?.note ? `No break-even: ${be.note}.` : "";
}

function costView(t, sharpeLabel) {
  const co = t.costs;
  const intro = "The result measured at several levels of trading cost. The break-even is the cost at which the result falls to zero: the further it is above the real cost, the more room there is for slippage you did not model.";
  if (!co?.levels?.length) return { meta: co?.x_label || "", info: intro, body: none("No cost scenarios were recorded for this strategy.") };
  const xk = co.x_key, unit = xk === "bps_per_side" ? " bp" : "×", mult = xk === "cost_mult";
  const lv = co.levels.filter((l) => isNum(l[xk]));
  const sentence = (metric) => esc(costSentence(co[`breakeven_${metric}`], metric, sharpeLabel, unit, mult));
  return {
    meta: esc(co.x_label || ""),
    info: `${intro}<p class="sd-cn">${sentence("sharpe")}</p>`,
    body: `<div class="seg sd-metric" role="group" aria-label="Metric"><button type="button" data-k="sharpe" aria-pressed="true"><span>${sharpeLabel}</span></button><button type="button" data-k="cagr" aria-pressed="false"><span>CAGR</span></button></div><div class="sd-plot"></div><div class="readout sd-read sd-col" aria-live="polite"></div>`,
    bind(root, signal) {
      const box = root.querySelector(".sd-costs"), out = box.querySelector(".sd-read"), host = box.querySelector(".sd-plot");
      const note = root.querySelector(".sd-cn");
      let metric = "sharpe", chart = null, shown = lv;
      const read = (l) => `<b class="sd-rt">${fNum(l[xk], mult ? 1 : 0)}${unit}${mult && l[xk] === 1 ? " (base cost)" : ""}</b>${readoutHtml([[sharpeLabel, fNum(l.sharpe)], ["CAGR", fPct(l.cagr)]])}${l.note ? `<span>${esc(l.note)}</span>` : ""}`;
      const base = lv.findIndex((l) => mult && l[xk] === 1);
      const opts = () => {
        const be = co[`breakeven_${metric}`];
        shown = lv.filter((l) => isNum(l[metric]));
        const points = shown.map((l, i) => ({ id: i, x: l[xk], y: l[metric], r: 4.5, color: SERIES, label: "" }));
        const vlines = be && isNum(be.breakeven) ? [{ x: be.breakeven, label: `break-even ${fNum(be.breakeven, mult ? 1 : 0)}${unit}${be.extrapolated ? " (extrapolated)" : ""}`, color: "var(--note)" }] : [];
        const lines = [{ pts: points.map((p) => [p.x, p.y]).sort((a, b) => a[0] - b[0]), color: SERIES, width: 2 }];
        // past the last measured level the line is only drawn dashed
        if (be && be.extrapolated && isNum(be.breakeven) && points.length) { const last = [...points].sort((a, b) => b.x - a.x)[0]; lines.push({ pts: [[last.x, last.y], [be.breakeven, 0]], color: SERIES, width: 1.5, dash: "4 4" }); }
        return {
          points, lines, vlines, xFmt: (v) => `${+v.toFixed(1)}${unit}`, yFmt: metric === "sharpe" ? (v) => fNum(v, 2) : (v) => fPct(v, 0),
          xLabel: co.x_label ? `${words(co.x_label)} →` : "", yLabel: metric === "sharpe" ? `${sharpeLabel} ↑` : "CAGR ↑",
          selected: base >= 0 && shown.includes(lv[base]) ? shown.indexOf(lv[base]) : null,
        };
      };
      if (base >= 0) out.innerHTML = read(lv[base]);
      chart = pointsChart(host, { ...opts(), label: "Result by trading cost", signal, onSelect: (p) => { if (p) { out.innerHTML = read(shown[p.id]); reveal(out, { from: host, signal }); } } });
      box.querySelector(".sd-metric").addEventListener("click", (e) => {
        const b = e.target.closest("button[data-k]");
        if (!b || b.dataset.k === metric) return;
        metric = b.dataset.k;
        box.querySelectorAll(".sd-metric button").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
        note.textContent = costSentence(co[`breakeven_${metric}`], metric, sharpeLabel, unit, mult);
        chart.redraw(opts());
      }, { signal });
    },
  };
}

// ------------------------------------------------------------------ deflated Sharpe
/** The figure and its bar on the card; how to read it is in the (i). */
export function dsrCard(t) {
  const i = t.info || {}, d = i.deflated_sharpe, n = i.n_trials, nt = t.sensitivity?.n_trials_total;
  const pos = isNum(d) ? Math.max(0, Math.min(100, d * 100)) : null;
  const two = isNum(i.deflated_sharpe_trial_spread) && isNum(i.deflated_sharpe_null_variance);
  const how = `<p>Every variant that is tried is another chance for luck: try 100 settings of a strategy with no edge and the best of them still looks good. This figure corrects for the number of variants tried (here ${isNum(n) ? `<b>${thousands(n)}</b>` : "an unrecorded number"}${isNum(nt) && nt !== n ? `, ${thousands(nt)} in the parameter search` : ""}) and for how short and fat-tailed the history is. ${DSR_EXPLAIN} A test pass needs 0.95 or more.${isNum(i.alpha_t) && i.alpha_t < 2 ? ` Here the return beyond the market is not significant (t = ${fNum(i.alpha_t, 1)}), so the figure is not highlighted.` : ""}</p>${two ? `<p>Two readings are computed: ${fNum(i.deflated_sharpe_trial_spread)} with the spread of the tried settings' results, ${fNum(i.deflated_sharpe_null_variance)} with the spread that luck alone would give. The lower one is shown.</p>` : i.deflated_sharpe_basis ? `<p>Spread assumed between trials: ${esc(i.deflated_sharpe_basis)}.</p>` : ""}`;
  return card("Deflated Sharpe and the number of trials", `
    <div class="sd-dsr">
      <div class="sd-dsr-fig"><span class="sd-big${dsrHot(i) ? " hot" : ""}">${d == null ? "–" : d < 0.005 ? "&lt;0.01" : fNum(d)}</span><span class="sec">deflated Sharpe</span></div>
      ${pos != null ? `<div class="sd-dsr-bar" role="img" aria-label="Deflated Sharpe ${fNum(d)} against the 0.95 threshold"><i style="width:${pos}%"></i><b style="left:95%"></b></div><div class="sd-dsr-ends"><span>0</span><span>0.95</span><span>1</span></div>` : ""}
    </div>`, { meta: isNum(n) ? `${thousands(n)} variants tried` : "variants not recorded", info: how });
}
