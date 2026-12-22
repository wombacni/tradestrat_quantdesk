// Dependency-free SVG charts: line/area with crosshair tooltip, sparkline.
// Thin lines, recessive grid, one y-axis; the crosshair works by mouse and by touch (vertical scroll still works).

const NS = "http://www.w3.org/2000/svg";
const el = (tag, attrs = {}, parent) => {
  const n = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
  if (parent) parent.appendChild(n);
  return n;
};

export const cssVar = (name) =>
  getComputedStyle(document.documentElement).getPropertyValue(name).trim();

function niceTicks(min, max, count = 5) {
  if (!isFinite(min) || !isFinite(max)) return [];
  if (min === max) { min -= 1; max += 1; }
  const span = max - min;
  const step0 = span / count;
  const mag = Math.pow(10, Math.floor(Math.log10(step0)));
  const step = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((s) => span / s <= count) || mag * 10;
  const out = [];
  for (let v = Math.ceil(min / step) * step; v <= max + 1e-12; v += step) out.push(+v.toFixed(10));
  return out;
}

/** Round values for a log axis: 1, 2, 5 times a power of ten (finer when the range is narrow). */
function logTicks(lo, hi) {
  const r = hi / lo;
  const mult = r > 60 ? [1] : r > 12 ? [1, 3] : r > 3.5 ? [1, 2, 5] : [1, 1.25, 1.5, 2, 2.5, 3, 4, 5, 6, 8];
  const out = [];
  for (let e = Math.floor(Math.log10(lo)); e <= Math.ceil(Math.log10(hi)); e++)
    for (const m of mult) { const v = +(m * Math.pow(10, e)).toPrecision(6); if (v >= lo && v <= hi) out.push(v); }
  return out;
}

function dateTicks(dates, width) {
  const n = dates.length;
  if (n <= 60) { // a short history: one label per few days
    const stride = Math.max(1, Math.ceil(n / Math.max(2, Math.floor(width / 70))));
    return dates.map((d, i) => ({ i, label: `${+d.slice(8, 10)} ${MONTHS[+d.slice(5, 7) - 1]}` })).filter((_, k) => k % stride === 0);
  }
  const target = Math.max(2, Math.floor(width / 110));
  const useYears = n > 600;
  const ticks = [];
  let last = "";
  for (let i = 0; i < n; i++) {
    const key = useYears ? dates[i].slice(0, 4) : dates[i].slice(0, 7);
    if (key !== last) { ticks.push({ i, label: useYears ? key : fmtMonth(dates[i]) }); last = key; }
  }
  const stride = Math.ceil(ticks.length / target);
  return ticks.filter((_, k) => k % stride === 0);
}

function timeTicks(labels, width) {
  const out = [];
  labels.forEach((l, i) => { if (l.endsWith(":00")) out.push({ i, label: l }); });
  const stride = Math.ceil(out.length / Math.max(2, Math.floor(width / 70)));
  return out.filter((_, k) => k % stride === 0);
}

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const fmtMonth = (d) => `${MONTHS[+d.slice(5, 7) - 1]} ${d.slice(2, 4)}`;
export const fmtDate = (d) => `${+d.slice(8, 10)} ${MONTHS[+d.slice(5, 7) - 1]} ${d.slice(0, 4)}`;

/**
 * lineChart(container, {
 *   dates: [...], series: [{name, values, color, width?, dash?, area?}],
 *   height, yFormat(v), bands: [{y, label}], zeroLine, endLabels
 * })
 */
export function lineChart(container, opts) {
  container.classList.add("chart");
  container.innerHTML = "";
  const tip = document.createElement("div");
  tip.className = "tooltip";
  container.appendChild(tip);
  const svg = el("svg", {}, container);
  const hidden = new Set();

  if (opts.legend !== false && opts.series.length > 1) {
    const lg = document.createElement("div");
    lg.className = "legend";
    for (const s of opts.series) {
      const b = document.createElement("button");
      b.innerHTML = `<span class="line-key" style="background:${s.color}${s.dash ? ";opacity:.6" : ""}"></span>${s.name}`;
      b.onclick = () => {
        hidden.has(s.name) ? hidden.delete(s.name) : hidden.add(s.name);
        b.classList.toggle("off");
        draw();
      };
      lg.appendChild(b);
    }
    container.insertBefore(lg, svg);
  }

  const fmt = opts.yFormat || ((v) => v.toFixed(2));
  const baseH = opts.height || 260;
  const logY = !!opts.logY;
  const M = { t: (opts.spans || []).length ? 28 : 10, r: opts.endLabels ? 56 : 10, b: 22, l: 52 };
  let H = baseH;

  function draw() {
    const W = container.clientWidth || 600;
    H = W < 520 ? Math.round(baseH * 0.8) : baseH;
    svg.innerHTML = "";
    if (W < M.l + M.r + 40) return; // container not laid out yet
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    svg.setAttribute("height", H);
    const { dates } = opts;
    const series = opts.series.filter((s) => !hidden.has(s.name));
    const n = dates.length;
    if (!n) return;

    let lo = Infinity, hi = -Infinity;
    for (const s of series) for (const v of s.values) if (v != null) { lo = Math.min(lo, v); hi = Math.max(hi, v); }
    for (const r of opts.ranges || []) for (const arr of [r.upper, r.lower]) for (const v of arr) if (v != null) { lo = Math.min(lo, v); hi = Math.max(hi, v); }
    if (opts.yMin != null) lo = Math.min(lo, opts.yMin);
    for (const b of opts.bands || []) { lo = Math.min(lo, b.y); hi = Math.max(hi, b.y); }
    if (opts.zeroLine || series.some((s) => s.area)) { lo = Math.min(lo, 0); hi = Math.max(hi, 0); }
    if (!isFinite(lo)) { lo = logY ? 1 : 0; hi = logY ? 2 : 1; }
    if (logY) {
      lo = Math.max(lo, 1e-6);
      if (hi / lo < 1.01) hi = lo * 1.1;
      const q = Math.pow(hi / lo, 0.04);
      lo /= q; hi *= q;
    } else {
      const pad = (hi - lo) * 0.06 || 1;
      if (lo !== 0) lo -= pad;
      hi += pad;
    }
    const tf = logY ? (v) => Math.log(Math.max(v, 1e-9)) : (v) => v;
    const tlo = tf(lo), thi = tf(hi);

    const x = (i) => M.l + (i / Math.max(n - 1, 1)) * (W - M.l - M.r);
    const y = (v) => M.t + (1 - (tf(v) - tlo) / (thi - tlo)) * (H - M.t - M.b);

    for (const t of logY ? logTicks(lo, hi) : niceTicks(lo, hi, 4)) {
      el("line", { x1: M.l, x2: W - M.r, y1: y(t), y2: y(t), class: "gridline" }, svg);
      el("text", { x: M.l - 8, y: y(t) + 4, "text-anchor": "end", class: "tick" }, svg).textContent = fmt(t);
    }
    const xt = opts.timeAxis ? timeTicks(dates, W - M.l - M.r) : dateTicks(dates, W - M.l - M.r);
    for (const t of xt) {
      el("text", { x: x(t.i), y: H - 6, "text-anchor": "middle", class: "tick" }, svg).textContent = t.label;
    }
    if (opts.zeroLine && lo < 0 && hi > 0)
      el("line", { x1: M.l, x2: W - M.r, y1: y(0), y2: y(0), class: "baseline" }, svg);
    // labelled spans (e.g. out of sample, holdout): a faint tint over the plot and a ribbon above it
    for (const sp of opts.spans || []) {
      let i0 = dates.findIndex((d) => d >= sp.from), i1 = -1;
      for (let k = n - 1; k >= 0; k--) if (dates[k] <= sp.to) { i1 = k; break; }
      if (i0 < 0 || i1 < i0) continue;
      const x0 = x(i0), x1 = x(i1), c = sp.color || cssVar("--mute");
      el("rect", { x: x0, y: M.t, width: Math.max(1, x1 - x0), height: H - M.t - M.b, fill: c, "fill-opacity": sp.opacity ?? 0.06 }, svg);
      el("line", { x1: x0 + 1, x2: Math.max(x0 + 2, x1 - 1), y1: 19, y2: 19, stroke: c, "stroke-width": 2, "stroke-linecap": "round" }, svg);
      const w = sp.label.length * 6.4, endAnchor = x0 + 2 + w > W - M.r;
      el("text", { x: endAnchor ? Math.min(W - M.r, x1) : x0 + 2, y: 13, "text-anchor": endAnchor ? "end" : "start", class: "band-label", style: `fill:${c}` }, svg).textContent = sp.label;
    }
    for (const b of opts.bands || []) {
      el("line", { x1: M.l, x2: W - M.r, y1: y(b.y), y2: y(b.y), class: "band" }, svg);
      if (b.label) el("text", { x: W - M.r + 4, y: y(b.y) + 3, class: "band-label" }, svg).textContent = b.label;
    }

    // shaded ranges (e.g. +/-2 sigma bands): filled between upper and lower, split at gaps
    for (const r of opts.ranges || []) {
      let seg = [];
      const flush = () => {
        if (seg.length > 1) {
          const top = seg.map((i) => `${x(i).toFixed(1)},${y(r.upper[i]).toFixed(1)}`);
          const bot = seg.slice().reverse().map((i) => `${x(i).toFixed(1)},${y(r.lower[i]).toFixed(1)}`);
          el("path", { d: `M${top.join("L")}L${bot.join("L")}Z`, fill: r.color, "fill-opacity": r.opacity ?? 0.12, stroke: "none" }, svg);
        }
        seg = [];
      };
      for (let i = 0; i < n; i++) (r.upper[i] == null || r.lower[i] == null) ? flush() : seg.push(i);
      flush();
    }

    // bars (e.g. daily sigma moves), drawn from zero
    for (const s of series.filter((q) => q.bars)) {
      const bw = Math.max(1, (W - M.l - M.r) / n - 1);
      s.values.forEach((v, i) => {
        if (v == null) return;
        const y0 = y(0), y1 = y(v);
        el("rect", { x: x(i) - bw / 2, y: Math.min(y0, y1), width: bw, height: Math.max(1, Math.abs(y1 - y0)),
          fill: s.colorFn ? s.colorFn(v) : s.color, rx: Math.min(2, bw / 2) }, svg);
      });
    }

    // decimate to ~2 points per pixel for long histories
    const stride = Math.max(1, Math.floor(n / ((W - M.l - M.r) * 2)));
    const endLabels = [];
    for (const s of series.filter((q) => !q.bars)) {
      let d = "", started = false, lastI = -1;
      for (let i = 0; i < n; i += stride) {
        const v = s.values[i];
        if (v == null) { started = false; continue; }
        d += `${started ? "L" : "M"}${x(i).toFixed(1)},${y(v).toFixed(1)}`;
        started = true; lastI = i;
      }
      const li = n - 1;
      if (s.values[li] != null && lastI !== li) d += `L${x(li).toFixed(1)},${y(s.values[li]).toFixed(1)}`;
      if (s.area && !logY) {
        const first = s.values.findIndex((v) => v != null);
        const area = `${d}L${x(li).toFixed(1)},${y(0)}L${x(first).toFixed(1)},${y(0)}Z`;
        el("path", { d: area, fill: s.color, "fill-opacity": 0.14, stroke: "none" }, svg);
      }
      el("path", {
        d, fill: "none", stroke: s.color, "stroke-width": s.width || 2,
        "stroke-linejoin": "round", "stroke-linecap": "round",
        ...(s.dash ? { "stroke-dasharray": s.dash } : {}),
      }, svg);
      const lv = [...s.values].reverse().find((v) => v != null);
      if (opts.endLabels && lv != null) endLabels.push({ y: y(lv), text: fmt(lv), color: s.color });
    }
    // end labels, nudged apart so they never collide
    endLabels.sort((a, b) => a.y - b.y);
    for (let i = 1; i < endLabels.length; i++)
      if (endLabels[i].y - endLabels[i - 1].y < 13) endLabels[i].y = endLabels[i - 1].y + 13;
    for (const l of endLabels) {
      el("circle", { cx: W - M.r + 6, cy: l.y - 4, r: 3, fill: l.color }, svg);
      el("text", { x: W - M.r + 13, y: l.y, class: "end-label" }, svg).textContent = l.text;
    }

    // hover layer
    const cross = el("line", { y1: M.t, y2: H - M.b, class: "crosshair", visibility: "hidden" }, svg);
    const dots = series.map((s) => el("circle", { r: 4, fill: s.color, stroke: cssVar("--pane"), "stroke-width": 2, visibility: "hidden" }, svg));
    const hit = el("rect", { x: M.l, y: 0, width: W - M.l - M.r, height: H, fill: "transparent" }, svg);
    const hide = () => { cross.setAttribute("visibility", "hidden"); dots.forEach((d) => d.setAttribute("visibility", "hidden")); tip.style.opacity = 0; };
    hit.addEventListener("pointerleave", hide);
    hit.addEventListener("pointercancel", hide);
    hit.addEventListener("pointerup", (ev) => { if (ev.pointerType !== "mouse") setTimeout(hide, 1600); });
    const onMove = (ev) => {
      const rect = svg.getBoundingClientRect();
      const px = ((ev.clientX - rect.left) / rect.width) * W;
      const i = Math.max(0, Math.min(n - 1, Math.round(((px - M.l) / (W - M.l - M.r)) * (n - 1))));
      cross.setAttribute("x1", x(i)); cross.setAttribute("x2", x(i)); cross.setAttribute("visibility", "visible");
      let rows = "";
      series.forEach((s, k) => {
        const v = s.values[i];
        if (v == null) { dots[k].setAttribute("visibility", "hidden"); return; }
        dots[k].setAttribute("cx", x(i)); dots[k].setAttribute("cy", y(v)); dots[k].setAttribute("visibility", "visible");
        rows += `<div class="t-row"><span><span class="swatch" style="background:${s.color}"></span>${s.name}</span><b class="num">${fmt(v)}</b></div>`;
      });
      for (const r of opts.ranges || []) if (r.name && r.upper[i] != null)
        rows += `<div class="t-row"><span>${r.name}</span><b class="num">${fmt(r.lower[i])} – ${fmt(r.upper[i])}</b></div>`;
      if (opts.tipExtra) rows += opts.tipExtra(i) || "";
      tip.innerHTML = `<div class="t-date">${opts.timeAxis ? dates[i] + (opts.timeSuffix ? ` ${opts.timeSuffix}` : "") : fmtDate(dates[i])}</div>${rows}`;
      tip.style.opacity = 1;
      const tx = (x(i) / W) * rect.width;
      const tw = tip.offsetWidth;
      const left = tx + 14 + tw > rect.width ? tx - tw - 14 : tx + 14;
      tip.style.left = `${Math.max(0, Math.min(left, rect.width - tw))}px`;
      tip.style.top = `${(svg.offsetTop || 0) + 4}px`;
    };
    hit.addEventListener("pointermove", onMove);
    hit.addEventListener("pointerdown", onMove);
  }

  draw();
  const ro = new ResizeObserver(() => draw());
  ro.observe(container);
  return { redraw: draw };
}

export function sparkline(values, color, w = 120, h = 28) {
  const v = values.filter((x) => x != null);
  if (v.length < 2) return "";
  const lo = Math.min(...v), hi = Math.max(...v);
  const pts = v.map((p, i) => `${((i / (v.length - 1)) * (w - 4) + 2).toFixed(1)},${(h - 2 - ((p - lo) / (hi - lo || 1)) * (h - 4)).toFixed(1)}`);
  return `<svg width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" aria-hidden="true"><polyline points="${pts.join(" ")}" fill="none" stroke="${color}" stroke-width="1.5" stroke-linejoin="round" stroke-linecap="round"/></svg>`;
}

/**
 * rotationChart(container, { points: [{label, x, y, tail:[[x,y]], color}], height })
 * Quadrant scatter centred on (100, 100) with a tail per point.
 */
export function rotationChart(container, opts) {
  container.classList.add("chart");
  container.innerHTML = "";
  const tip = document.createElement("div");
  tip.className = "tooltip";
  container.appendChild(tip);
  const svg = el("svg", {}, container);
  const baseH = opts.height || 360;
  const M = { t: 12, r: 16, b: 30, l: 30 };
  let H = baseH;
  let sel = null; // tapped sector stays selected until a tap elsewhere
  let apply = () => {};
  svg.addEventListener("click", () => { sel = null; apply(); });
  document.addEventListener("click", (e) => { if (sel && !container.contains(e.target)) { sel = null; apply(); } });

  function draw() {
    const W = container.clientWidth || 600;
    H = Math.min(baseH, Math.round(W * 0.95));
    svg.innerHTML = "";
    if (W < 120) return;
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    svg.setAttribute("height", H);
    // Extent from where sectors are NOW (tails may leave the box and are clipped), separate per axis
    // so a cluster spreads out; never tighter than ±0.6 so noise does not look like a trend.
    const spread = (k) => Math.max(0.6, ...opts.points.map((p) => Math.abs(p[k] - 100))) * 1.35;
    const ex = spread("x"), ey = spread("y");
    const x = (v) => M.l + ((v - (100 - ex)) / (2 * ex)) * (W - M.l - M.r);
    const y = (v) => M.t + (1 - (v - (100 - ey)) / (2 * ey)) * (H - M.t - M.b);
    const q = [
      { name: "Improving", x0: 100 - ex, x1: 100, y0: 100, y1: 100 + ey, c: opts.colors.Improving },
      { name: "Leading", x0: 100, x1: 100 + ex, y0: 100, y1: 100 + ey, c: opts.colors.Leading },
      { name: "Lagging", x0: 100 - ex, x1: 100, y0: 100 - ey, y1: 100, c: opts.colors.Lagging },
      { name: "Weakening", x0: 100, x1: 100 + ex, y0: 100 - ey, y1: 100, c: opts.colors.Weakening },
    ];
    const cid = `rclip${Math.random().toString(36).slice(2, 7)}`;
    el("rect", { x: M.l, y: M.t, width: W - M.l - M.r, height: H - M.t - M.b }, el("clipPath", { id: cid }, el("defs", {}, svg)));
    for (const r of q) {
      el("rect", { x: x(r.x0), y: y(r.y1), width: x(r.x1) - x(r.x0), height: y(r.y0) - y(r.y1), fill: r.c, "fill-opacity": 0.06 }, svg);
      const lx = r.x0 < 100 ? x(r.x0) + 8 : x(r.x1) - 8;
      const ly = r.y0 < 100 ? y(r.y0) - 8 : y(r.y1) + 16;
      el("text", { x: lx, y: ly, "text-anchor": r.x0 < 100 ? "start" : "end", class: "tick", style: `fill:${r.c};font-weight:600;opacity:.8` }, svg).textContent = r.name;
    }
    el("line", { x1: x(100), x2: x(100), y1: M.t, y2: H - M.b, class: "baseline" }, svg);
    el("line", { x1: M.l, x2: W - M.r, y1: y(100), y2: y(100), class: "baseline" }, svg);
    el("text", { x: (M.l + W - M.r) / 2, y: H - 6, "text-anchor": "middle", class: "tick" }, svg).textContent = "Relative strength vs S&P 500 →";
    const yl = el("text", { x: 12, y: (M.t + H - M.b) / 2, "text-anchor": "middle", class: "tick", transform: `rotate(-90 12 ${(M.t + H - M.b) / 2})` }, svg);
    yl.textContent = "Gaining momentum →";

    const tails = el("g", { "clip-path": `url(#${cid})` }, svg);
    const heads = el("g", {}, svg);
    const labels = el("g", {}, svg);
    const fs = W < 480 ? 10.5 : 11.5;
    const placed = []; // label boxes and dots, to avoid overlaps
    const pts0 = opts.points.map((p) => ({ p, cx: x(p.x), cy: y(p.y) }));
    pts0.forEach(({ cx, cy }) => placed.push({ x0: cx - 6, x1: cx + 6, y0: cy - 6, y1: cy + 6 }));
    const hit = (b) => b.x0 < M.l || b.x1 > W - M.r || b.y0 < M.t || b.y1 > H - M.b ||
      placed.some((o) => b.x0 < o.x1 && b.x1 > o.x0 && b.y0 < o.y1 && b.y1 > o.y0);
    // place the most crowded points first
    const order = [...pts0].sort((a, b) => crowd(b) - crowd(a));
    function crowd(a) { return pts0.filter((o) => Math.hypot(o.cx - a.cx, o.cy - a.cy) < 40).length; }

    for (const { p, cx, cy } of pts0) {
      const pts = [...p.tail.slice(-4), [p.x, p.y]];
      const t = p.ticker || p.label;
      el("polyline", { points: pts.map(([a, b]) => `${x(a).toFixed(1)},${y(b).toFixed(1)}`).join(" "), fill: "none", stroke: p.color, "stroke-width": 1.25, "stroke-opacity": 0.3, "stroke-linejoin": "round", "data-t": t, class: "rt-tail" }, tails);
      pts.slice(0, -1).forEach(([a, b], i) => el("circle", { cx: x(a), cy: y(b), r: 1.5, fill: p.color, "fill-opacity": 0.12 + 0.05 * i, "data-t": t, class: "rt-dot" }, tails));
      el("circle", { cx, cy, r: 5, fill: p.color, stroke: cssVar("--pane"), "stroke-width": 2, "data-t": t, class: "rt-head" }, heads);
      bindTip(el("circle", { cx, cy, r: 16, fill: "transparent", "data-t": t }, heads), p); // finger-sized hit area
    }
    for (const { p, cx, cy } of order) {
      const w = p.label.length * fs * 0.58 + 4, h = fs + 2;
      let best = null;
      for (let ring = 0; ring < 6 && !best; ring++) {
        const d = 8 + ring * 9;
        const cands = [[d, 0, "start"], [-d, 0, "end"], [0, -d - 2, "middle"], [0, d + 4, "middle"], [d * 0.8, -d * 0.8, "start"], [-d * 0.8, -d * 0.8, "end"], [d * 0.8, d * 0.8, "start"], [-d * 0.8, d * 0.8, "end"]];
        for (const [dx, dy, anchor] of cands) {
          const lx = cx + dx, ly = cy + dy;
          const x0 = anchor === "start" ? lx : anchor === "end" ? lx - w : lx - w / 2;
          const b = { x0, x1: x0 + w, y0: ly - h / 2, y1: ly + h / 2 };
          if (!hit(b)) { best = { lx, ly, anchor, b, far: ring > 0 }; break; }
        }
      }
      if (!best) continue; // tooltip still names it
      placed.push(best.b);
      if (best.far) el("line", { x1: cx, y1: cy, x2: (best.b.x0 + best.b.x1) / 2, y2: best.ly, stroke: p.color, "stroke-opacity": 0.5, "stroke-width": 1, "data-t": p.ticker || p.label }, labels);
      const lbl = el("text", { x: best.lx, y: best.ly + fs * 0.36, "text-anchor": best.anchor, class: "end-label", "data-t": p.ticker || p.label, style: `font-weight:600;font-size:${fs}px;paint-order:stroke;stroke:${cssVar("--pane")};stroke-width:3px` }, labels);
      lbl.textContent = p.label;
      bindTip(lbl, p);
    }

    const byT = Object.fromEntries(opts.points.map((p) => [p.ticker || p.label, p]));
    function show(p) {
        tip.innerHTML = `<div class="t-date">${p.name || p.label} · ${p.ticker || ""}</div><div class="t-row"><span>Phase</span><b>${p.quadrant}</b></div><div class="t-row"><span>Rel. strength</span><b class="num">${(p.x - 100).toFixed(2)}</b></div><div class="t-row"><span>Momentum</span><b class="num">${(p.y - 100).toFixed(2)}</b></div>`;
        tip.style.opacity = 1;
        const rect = svg.getBoundingClientRect();
        const tx = (x(p.x) / W) * rect.width;
        const tw = tip.offsetWidth || 170;
        tip.style.left = `${Math.max(0, Math.min(tx + 14 + tw > rect.width ? tx - tw - 14 : tx + 14, rect.width - tw))}px`;
        tip.style.top = `${(y(p.y) / H) * rect.height}px`;
    }
    function bindTip(node, p) {
      const t = p.ticker || p.label;
      node.style.cursor = "pointer";
      node.addEventListener("pointerenter", (e) => { if (!sel && e.pointerType === "mouse") show(p); });
      node.addEventListener("pointerleave", (e) => { if (!sel && e.pointerType === "mouse") tip.style.opacity = 0; });
      node.addEventListener("click", (e) => { e.stopPropagation(); sel = sel === t ? null : t; apply(); });
    }
    apply = () => {
      svg.classList.toggle("has-sel", !!sel);
      svg.querySelectorAll("[data-t]").forEach((n) => n.classList.toggle("on", n.dataset.t === sel));
      if (sel && byT[sel]) show(byT[sel]); else tip.style.opacity = 0;
    };
    apply();
  }
  draw();
  new ResizeObserver(() => draw()).observe(container);
}

/**
 * miniChart(container, { values, dates?, label, fmt? })
 * The calm one-line chart of the Selected panel: no axes, a caption with the range, and a scrub
 * reading (mouse or touch; vertical scrolling still works) that replaces the caption while held.
 */
export function miniChart(container, { values, dates = null, label = "", fmt = (v) => v.toLocaleString("en-US", { maximumFractionDigits: v >= 1000 ? 0 : 2 }) }) {
  const s = values.filter((v) => v != null);
  if (s.length < 2) { container.innerHTML = ""; return; }
  const lo = Math.min(...s), hi = Math.max(...s), W = 600, H = 150;
  const x = (i) => (i / (values.length - 1)) * W, y = (v) => 6 + ((hi - v) / (hi - lo || 1)) * (H - 12);
  const d = values.map((v, i) => (v == null ? "" : `${i ? "L" : "M"}${x(i).toFixed(1)} ${y(v).toFixed(1)}`)).join("");
  const rest = `<span>${label}</span><span>low ${fmt(lo)} · high ${fmt(hi)}</span>`;
  container.innerHTML = `<div class="mini-wrap"><svg class="mini" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" role="img" aria-label="${label}"><path d="${d} L${W} ${H} L0 ${H} Z" fill="var(--ink)" opacity=".05"/><path d="${d}" fill="none" stroke="var(--ink)" stroke-width="1.6" vector-effect="non-scaling-stroke" stroke-linejoin="round"/></svg><i class="dotm"></i></div><div class="cap">${rest}</div>`;
  const svg = container.querySelector("svg"), dot = container.querySelector(".dotm"), cap = container.querySelector(".cap");
  const move = (ev) => {
    const r = svg.getBoundingClientRect();
    const i = Math.max(0, Math.min(values.length - 1, Math.round(((ev.clientX - r.left) / r.width) * (values.length - 1))));
    const v = values[i];
    if (v == null) return;
    dot.style.opacity = 1; dot.style.left = `${(i / (values.length - 1)) * 100}%`; dot.style.top = `${(y(v) / H) * 100}%`;
    cap.innerHTML = `<span>${dates ? fmtDate(dates[i]) : ""}</span><span class="n">${fmt(v)}</span>`;
  };
  const end = () => { dot.style.opacity = 0; cap.innerHTML = rest; };
  svg.addEventListener("pointerdown", move);
  svg.addEventListener("pointermove", move);
  svg.addEventListener("pointerleave", end);
  svg.addEventListener("pointercancel", end);
  svg.addEventListener("pointerup", (e) => { if (e.pointerType !== "mouse") setTimeout(end, 1500); });
}

/** Shared tooltip placement inside a chart container: beside the point, never outside the chart. */
function placeTip(tip, svg, px, py, W, H) {
  const rect = svg.getBoundingClientRect();
  const tw = tip.offsetWidth || 150, th = tip.offsetHeight || 60;
  const tx = (px / W) * rect.width, ty = (py / H) * rect.height;
  const left = tx + 14 + tw > rect.width ? tx - tw - 14 : tx + 14;
  tip.style.left = `${Math.max(0, Math.min(left, rect.width - tw))}px`;
  tip.style.top = `${Math.max(0, Math.min(ty - th / 2, rect.height - th)) + (svg.offsetTop || 0)}px`;
}

/**
 * barChart(container, { cats: [label], series: [{name, color, values, colorFn?}], yFormat, height,
 *   catLabel(i) (axis text), tipTitle(i), tipExtra(i), dim: Set of category indexes drawn lighter, legend })
 * Vertical bars from zero, grouped when there are several series. Crosshair-style tooltip by mouse and touch.
 */
export function barChart(container, opts) {
  container.classList.add("chart");
  container.innerHTML = "";
  const tip = document.createElement("div");
  tip.className = "tooltip";
  container.appendChild(tip);
  const svg = el("svg", {}, container);
  const fmt = opts.yFormat || ((v) => v.toFixed(2));
  if (opts.legend !== false && opts.series.length > 1) {
    const lg = document.createElement("div");
    lg.className = "legend";
    lg.innerHTML = opts.series.map((s) => `<span><span class="swatch" style="background:${s.color}"></span>${s.name}</span>`).join("");
    container.insertBefore(lg, svg);
  }
  const baseH = opts.height || 240;
  const M = { t: 10, r: 8, b: 24, l: 50 };

  function draw() {
    const W = container.clientWidth || 600;
    const H = W < 520 ? Math.round(baseH * 0.85) : baseH;
    svg.innerHTML = "";
    const n = opts.cats.length;
    if (W < M.l + M.r + 40 || !n) return;
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    svg.setAttribute("height", H);
    let lo = 0, hi = 0;
    for (const s of opts.series) for (const v of s.values) if (v != null) { lo = Math.min(lo, v); hi = Math.max(hi, v); }
    if (hi === lo) hi = lo + 1;
    const pad = (hi - lo) * 0.06;
    if (lo < 0) lo -= pad;
    hi += pad;
    const pw = W - M.l - M.r;
    const y = (v) => M.t + (1 - (v - lo) / (hi - lo)) * (H - M.t - M.b);
    for (const t of niceTicks(lo, hi, 4)) {
      el("line", { x1: M.l, x2: W - M.r, y1: y(t), y2: y(t), class: t === 0 ? "baseline" : "gridline" }, svg);
      el("text", { x: M.l - 8, y: y(t) + 4, "text-anchor": "end", class: "tick" }, svg).textContent = fmt(t);
    }
    const ns = opts.series.length, gw = pw / n;
    const inner = Math.min(gw * 0.82, 30 * ns), bw = Math.max(1, inner / ns);
    const gx = (i) => M.l + gw * i + (gw - inner) / 2;
    const maxLen = Math.max(...opts.cats.map((_, i) => String(opts.catLabel ? opts.catLabel(i) : opts.cats[i]).length));
    const step = Math.max(1, Math.ceil((n * (maxLen * 6.4 + 10)) / pw));
    for (let i = 0; i < n; i += step)
      el("text", { x: M.l + gw * (i + 0.5), y: H - 7, "text-anchor": "middle", class: "tick" }, svg).textContent = opts.catLabel ? opts.catLabel(i) : opts.cats[i];
    const cur = el("rect", { y: M.t, height: H - M.t - M.b, fill: cssVar("--ink"), "fill-opacity": 0.06, visibility: "hidden", rx: 3 }, svg);
    opts.series.forEach((s, k) => s.values.forEach((v, i) => {
      if (v == null) return;
      const y0 = y(0), y1 = y(v);
      el("rect", { x: gx(i) + bw * k, y: Math.min(y0, y1), width: Math.max(1, bw - (bw > 5 ? 1 : 0)), height: Math.max(1, Math.abs(y1 - y0)),
        fill: s.colorFn ? s.colorFn(v, i) : s.color, "fill-opacity": opts.dim?.has(i) ? 0.45 : 1, rx: bw > 6 ? 2 : 0 }, svg);
    }));
    const hit = el("rect", { x: M.l, y: 0, width: pw, height: H, fill: "transparent" }, svg);
    const hide = () => { cur.setAttribute("visibility", "hidden"); tip.style.opacity = 0; };
    hit.addEventListener("pointerleave", hide);
    hit.addEventListener("pointercancel", hide);
    hit.addEventListener("pointerup", (ev) => { if (ev.pointerType !== "mouse") setTimeout(hide, 1600); });
    const onMove = (ev) => {
      const rect = svg.getBoundingClientRect();
      const px = ((ev.clientX - rect.left) / rect.width) * W;
      const i = Math.max(0, Math.min(n - 1, Math.floor((px - M.l) / gw)));
      cur.setAttribute("x", M.l + gw * i); cur.setAttribute("width", gw); cur.setAttribute("visibility", "visible");
      const rows = opts.series.map((s) => (s.values[i] == null ? "" : `<div class="t-row"><span><span class="swatch" style="background:${s.colorFn ? s.color : s.color}"></span>${s.name}</span><b class="num">${fmt(s.values[i])}</b></div>`)).join("");
      tip.innerHTML = `<div class="t-date">${opts.tipTitle ? opts.tipTitle(i) : opts.cats[i]}</div>${rows}${opts.tipExtra ? opts.tipExtra(i) || "" : ""}`;
      tip.style.opacity = 1;
      placeTip(tip, svg, M.l + gw * (i + 0.5), M.t + 20, W, H);
    };
    hit.addEventListener("pointermove", onMove);
    hit.addEventListener("pointerdown", onMove);
  }
  draw();
  new ResizeObserver(() => draw()).observe(container);
  return { redraw: draw };
}

/**
 * xyChart(container, { points: [{id, label, x, y, tip, color, hollow, dim, r, onOpen}],
 *   lines: [{pts: [[x, y]], color, width, dash}], vlines: [{x, label, dash, color}], diag, xFormat, yFormat,
 *   xLabel, yLabel, height, labels, quads: [topLeft, topRight, bottomLeft, bottomRight], hit (radius of a point's target) })
 * Scatter with labelled points (labels avoid each other), reference lines and an optional y = x diagonal.
 * Mouse: hover shows the tooltip, click opens. Touch: tap shows it, a second tap opens.
 */
export function xyChart(container, opts) {
  container.classList.add("chart");
  container.innerHTML = "";
  const tip = document.createElement("div");
  tip.className = "tooltip";
  container.appendChild(tip);
  const svg = el("svg", {}, container);
  const baseH = opts.height || 360;
  const xf = opts.xFormat || ((v) => String(v)), yf = opts.yFormat || ((v) => String(v));
  const M = { t: 22, r: 16, b: 34, l: 48 };
  let sel = null, lastType = "mouse";

  function draw() {
    const W = container.clientWidth || 600;
    const H = opts.square ? Math.min(baseH, Math.round(W * 0.9)) : W < 520 ? Math.round(baseH * 0.9) : baseH;
    svg.innerHTML = "";
    if (W < M.l + M.r + 60) return;
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    svg.setAttribute("height", H);
    const pts = opts.points.filter((p) => p.x != null && p.y != null);
    const xs = [...pts.map((p) => p.x), ...(opts.vlines || []).map((v) => v.x)], ys = pts.map((p) => p.y);
    for (const l of opts.lines || []) for (const [a, b] of l.pts) { xs.push(a); ys.push(b); }
    if (!xs.length || !ys.length) return;
    let xlo = Math.min(...xs), xhi = Math.max(...xs), ylo = Math.min(...ys), yhi = Math.max(...ys);
    if (opts.zero !== false) { xlo = Math.min(xlo, 0); xhi = Math.max(xhi, 0); ylo = Math.min(ylo, 0); yhi = Math.max(yhi, 0); }
    if (opts.diag) { xlo = ylo = Math.min(xlo, ylo); xhi = yhi = Math.max(xhi, yhi); }
    const px = (xhi - xlo) * 0.08 || 0.5, py = (yhi - ylo) * (opts.quads ? 0.18 : 0.1) || 0.5; // room for the corner words
    xlo -= px; xhi += px; ylo -= py; yhi += py;
    const x = (v) => M.l + ((v - xlo) / (xhi - xlo)) * (W - M.l - M.r);
    const y = (v) => M.t + (1 - (v - ylo) / (yhi - ylo)) * (H - M.t - M.b);
    for (const t of niceTicks(ylo, yhi, 5)) {
      el("line", { x1: M.l, x2: W - M.r, y1: y(t), y2: y(t), class: "gridline" }, svg);
      el("text", { x: M.l - 8, y: y(t) + 4, "text-anchor": "end", class: "tick" }, svg).textContent = yf(t);
    }
    for (const t of niceTicks(xlo, xhi, W < 460 ? 4 : 6)) {
      el("line", { x1: x(t), x2: x(t), y1: M.t, y2: H - M.b, class: "gridline" }, svg);
      el("text", { x: x(t), y: H - M.b + 15, "text-anchor": "middle", class: "tick" }, svg).textContent = xf(t);
    }
    if (opts.zero !== false) {
      if (ylo < 0 && yhi > 0) el("line", { x1: M.l, x2: W - M.r, y1: y(0), y2: y(0), class: "baseline" }, svg);
      if (xlo < 0 && xhi > 0) el("line", { x1: x(0), x2: x(0), y1: M.t, y2: H - M.b, class: "baseline" }, svg);
    }
    if (opts.diag) {
      el("line", { x1: x(xlo), y1: y(xlo), x2: x(xhi), y2: y(xhi), class: "band" }, svg);
      el("text", { x: x(xhi) - 6, y: y(xhi) + 14, "text-anchor": "end", class: "band-label" }, svg).textContent = opts.diagLabel || "equal";
    }
    for (const v of opts.vlines || []) {
      el("line", { x1: x(v.x), x2: x(v.x), y1: M.t, y2: H - M.b, class: "band", style: v.color ? `stroke:${v.color}` : "" }, svg);
      if (v.label) { const flip = x(v.x) + 8 + v.label.length * 6.4 > W - M.r; el("text", { x: x(v.x) + (flip ? -5 : 5), y: M.t + 12, "text-anchor": flip ? "end" : "start", class: "band-label", style: v.color ? `fill:${v.color}` : "" }, svg).textContent = v.label; }
    }
    for (const l of opts.lines || []) {
      if (l.pts.length < 2) continue;
      el("path", { d: l.pts.map(([a, b], i) => `${i ? "L" : "M"}${x(a).toFixed(1)},${y(b).toFixed(1)}`).join(""), fill: "none", stroke: l.color, "stroke-width": l.width || 2, "stroke-linejoin": "round", ...(l.dash ? { "stroke-dasharray": l.dash } : {}) }, svg);
    }
    el("text", { x: M.l, y: 12, class: "tick" }, svg).textContent = opts.yLabel || "";
    el("text", { x: W - M.r, y: H - 5, "text-anchor": "end", class: "tick" }, svg).textContent = opts.xLabel || "";

    // points: filled ones first, hollow reference points and the selection on top
    const order = [...pts].sort((a, b) => (a.hollow ? 1 : 0) - (b.hollow ? 1 : 0) || (a.accent ? 1 : 0) - (b.accent ? 1 : 0));
    const maxL = W > 800 ? 26 : W > 560 ? 18 : 13;
    for (const p of order) if (opts.truncate && p.label && !p.hollow && p.label.length > maxL) p.label = `${p.label.slice(0, maxL - 1)}…`;
    const placed = order.map((p) => ({ x0: x(p.x) - 7, x1: x(p.x) + 7, y0: y(p.y) - 7, y1: y(p.y) + 7 }));
    const fs = W < 480 ? 10.5 : 11.5;
    // quadrants named in words, in the corners (labels of points keep clear of them)
    (opts.quads || []).forEach((name, i) => {
      const right = i % 2, low = i > 1;
      // two lines on a narrow chart, split at the comma, so left and right never meet
      const lines = W < 520 ? name.split(/(?<=,) /) : [name];
      const tx = right ? W - M.r - 4 : M.l + 4, top = low ? H - M.b - 6 - (lines.length - 1) * 13 : M.t + 11;
      const w = Math.max(...lines.map((l) => l.length)) * 6.7;
      lines.forEach((l, k) => { el("text", { x: tx, y: top + k * 13, "text-anchor": right ? "end" : "start", class: "band-label" }, svg).textContent = l; });
      placed.push({ x0: right ? tx - w : tx, x1: right ? tx : tx + w, y0: top - 10, y1: top + (lines.length - 1) * 13 + 3 });
    });
    const g = el("g", {}, svg), lg = el("g", {}, svg), hg = el("g", {}, svg);
    const visible = (b) => b.x0 >= M.l - 2 && b.x1 <= W - M.r + 2 && b.y0 >= M.t - 4 && b.y1 <= H - M.b + 2;
    const blocked = (b) => !visible(b) || placed.some((o) => b.x0 < o.x1 && b.x1 > o.x0 && b.y0 < o.y1 && b.y1 > o.y0);
    for (const p of order) {
      const cx = x(p.x), cy = y(p.y), r = p.r || 5.5, c = p.color || cssVar("--ink");
      const dot = el("circle", { cx, cy, r, fill: p.hollow ? cssVar("--pane") : c, stroke: p.hollow ? c : cssVar("--pane"), "stroke-width": p.hollow ? 2 : 1.5, "fill-opacity": p.dim ? 0.28 : 1, "stroke-opacity": p.dim ? 0.4 : 1 }, g);
      p._dot = dot;
      if (opts.labels !== false && p.label && !p.dim) {
        const w = p.label.length * fs * 0.6 + 4, h = fs + 3;
        let best = null;
        for (let ring = 0; ring < 6 && !best; ring++) {
          const d = r + 5 + ring * 9;
          for (const [dx, dy, a] of [[d, 0, "start"], [-d, 0, "end"], [0, -d - 2, "middle"], [0, d + 6, "middle"], [d * 0.8, -d * 0.8, "start"], [-d * 0.8, -d * 0.8, "end"], [d * 0.8, d * 0.8, "start"], [-d * 0.8, d * 0.8, "end"]]) {
            const lx = cx + dx, ly = cy + dy, x0 = a === "start" ? lx : a === "end" ? lx - w : lx - w / 2;
            const b = { x0, x1: x0 + w, y0: ly - h / 2, y1: ly + h / 2 };
            if (!blocked(b)) { best = { lx, ly, a, b, far: ring > 1 }; break; }
          }
        }
        if (best) {
          placed.push(best.b);
          if (best.far) el("line", { x1: cx, y1: cy, x2: (best.b.x0 + best.b.x1) / 2, y2: best.ly, stroke: c, "stroke-opacity": 0.45, "stroke-width": 1 }, lg);
          const t = el("text", { x: best.lx, y: best.ly + fs * 0.36, "text-anchor": best.a, class: "end-label", style: `font-size:${fs}px;font-weight:${p.hollow ? 600 : 500};fill:${p.hollow ? cssVar("--ink") : cssVar("--mute")};paint-order:stroke;stroke:${cssVar("--pane")};stroke-width:3px;pointer-events:none` }, lg);
          t.textContent = p.label;
        }
      }
      if (!p.tip && !p.onOpen) continue;
      const hc = el("circle", { cx, cy, r: opts.hit || 17, fill: "transparent", style: "cursor:pointer" }, hg);
      hc.addEventListener("pointerdown", (e) => { lastType = e.pointerType || "mouse"; });
      hc.addEventListener("pointerenter", (e) => { if (e.pointerType === "mouse" && !sel) show(p); });
      hc.addEventListener("pointerleave", (e) => { if (e.pointerType === "mouse" && !sel) hideTip(); });
      hc.addEventListener("click", (e) => {
        e.stopPropagation();
        if (lastType === "mouse" || sel === p) { if (p.onOpen) p.onOpen(p); return; }
        select(p);
      });
    }
    function show(p) {
      tip.innerHTML = p.tip + (p.onOpen && lastType !== "mouse" ? `<div class="t-go">Open →</div>` : "");
      tip.style.opacity = 1;
      tip.style.pointerEvents = sel && p.onOpen ? "auto" : "none";
      placeTip(tip, svg, x(p.x), y(p.y), W, H);
    }
    function hideTip() { tip.style.opacity = 0; tip.style.pointerEvents = "none"; }
    function select(p) {
      sel = p;
      pts.forEach((q) => q._dot && q._dot.setAttribute("stroke", q === p ? cssVar("--note") : q.hollow ? q.color || cssVar("--ink") : cssVar("--pane")));
      pts.forEach((q) => q._dot && q._dot.setAttribute("stroke-width", q === p ? 3 : q.hollow ? 2 : 1.5));
      show(p);
    }
    tip.onclick = () => { if (sel?.onOpen) sel.onOpen(sel); };
    svg.addEventListener("click", () => {
      sel = null; hideTip();
      pts.forEach((q) => q._dot && q._dot.setAttribute("stroke", q.hollow ? q.color || cssVar("--ink") : cssVar("--pane")));
    });
  }
  draw();
  new ResizeObserver(() => draw()).observe(container);
  return { redraw: draw };
}

/**
 * heatTable({ rows, cols, values, fmt, color, mark, corner, cls, totals })
 * A grid of coloured cells as HTML (values inside the cells, tap handled by bindHeat).
 * values[r][c] may be null (empty cell); color(v) returns a CSS background; mark = [r, c] outlines one cell.
 */
export function heatTable({ rows, cols, values, fmt, color, mark = null, corner = "", cls = "", totals = null, totalHead = "" }) {
  const head = `<tr><th class="hm-r">${corner}</th>${cols.map((c) => `<th>${c}</th>`).join("")}${totals ? `<th class="hm-t">${totalHead}</th>` : ""}</tr>`;
  const body = rows.map((r, i) => `<tr><th class="hm-r">${r}</th>${cols.map((_, j) => {
    const v = values[i][j];
    if (v == null) return `<td class="e"></td>`;
    return `<td data-r="${i}" data-c="${j}" class="${mark && mark[0] === i && mark[1] === j ? "mk" : ""}" style="${color(v)}">${fmt(v)}</td>`;
  }).join("")}${totals ? `<td class="hm-t" style="${totals[i].style || ""}">${totals[i].text}</td>` : ""}</tr>`).join("");
  return `<table class="hm ${cls}"><thead>${head}</thead><tbody>${body}</tbody></table>`;
}
export function bindHeat(root, onPick) {
  root.addEventListener("click", (e) => {
    const td = e.target.closest("td[data-r]");
    if (!td || !root.contains(td)) return;
    root.querySelectorAll("td.sel").forEach((n) => n.classList.remove("sel"));
    td.classList.add("sel");
    onPick(+td.dataset.r, +td.dataset.c);
  });
}
