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

function dateTicks(dates, width) {
  const n = dates.length;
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
  const M = { t: 10, r: opts.endLabels ? 56 : 10, b: 22, l: 52 };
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
    if (!isFinite(lo)) { lo = 0; hi = 1; }
    const pad = (hi - lo) * 0.06 || 1;
    if (lo !== 0) lo -= pad;
    hi += pad;

    const x = (i) => M.l + (i / Math.max(n - 1, 1)) * (W - M.l - M.r);
    const y = (v) => M.t + (1 - (v - lo) / (hi - lo)) * (H - M.t - M.b);

    for (const t of niceTicks(lo, hi, 4)) {
      el("line", { x1: M.l, x2: W - M.r, y1: y(t), y2: y(t), class: "gridline" }, svg);
      el("text", { x: M.l - 8, y: y(t) + 4, "text-anchor": "end", class: "tick" }, svg).textContent = fmt(t);
    }
    const xt = opts.timeAxis ? timeTicks(dates, W - M.l - M.r) : dateTicks(dates, W - M.l - M.r);
    for (const t of xt) {
      el("text", { x: x(t.i), y: H - 6, "text-anchor": "middle", class: "tick" }, svg).textContent = t.label;
    }
    if (opts.zeroLine && lo < 0 && hi > 0)
      el("line", { x1: M.l, x2: W - M.r, y1: y(0), y2: y(0), class: "baseline" }, svg);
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
      if (s.area) {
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
