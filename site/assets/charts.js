// Dependency-free SVG charts: line/area with crosshair tooltip, sparkline.
// Thin 2px lines, recessive grid, one y-axis, hover layer by default.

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
  const years = new Set(dates.map((d) => d.slice(0, 4)));
  const useYears = years.size >= 3;
  const ticks = [];
  let last = "";
  for (let i = 0; i < n; i++) {
    const key = useYears ? dates[i].slice(0, 4) : dates[i].slice(0, 7);
    if (key !== last) { ticks.push({ i, label: useYears ? key : fmtMonth(dates[i]) }); last = key; }
  }
  const stride = Math.ceil(ticks.length / target);
  return ticks.filter((_, k) => k % stride === 0);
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
  const H = opts.height || 260;
  const M = { t: 10, r: opts.endLabels ? 64 : 12, b: 24, l: 48 };

  function draw() {
    const W = container.clientWidth || 600;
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
    for (const t of dateTicks(dates, W - M.l - M.r)) {
      el("text", { x: x(t.i), y: H - 6, "text-anchor": "middle", class: "tick" }, svg).textContent = t.label;
    }
    if (opts.zeroLine && lo < 0 && hi > 0)
      el("line", { x1: M.l, x2: W - M.r, y1: y(0), y2: y(0), class: "baseline" }, svg);
    for (const b of opts.bands || []) {
      el("line", { x1: M.l, x2: W - M.r, y1: y(b.y), y2: y(b.y), class: "band" }, svg);
      if (b.label) el("text", { x: W - M.r + 4, y: y(b.y) + 3, class: "band-label" }, svg).textContent = b.label;
    }

    // decimate to ~2 points per pixel for long histories
    const stride = Math.max(1, Math.floor(n / ((W - M.l - M.r) * 2)));
    const endLabels = [];
    for (const s of series) {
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
    const dots = series.map((s) => el("circle", { r: 4, fill: s.color, stroke: cssVar("--surface"), "stroke-width": 2, visibility: "hidden" }, svg));
    const hit = el("rect", { x: M.l, y: 0, width: W - M.l - M.r, height: H, fill: "transparent" }, svg);
    const hide = () => { cross.setAttribute("visibility", "hidden"); dots.forEach((d) => d.setAttribute("visibility", "hidden")); tip.style.opacity = 0; };
    hit.addEventListener("mouseleave", hide);
    hit.addEventListener("mousemove", (ev) => {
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
      tip.innerHTML = `<div class="t-date">${fmtDate(dates[i])}</div>${rows}`;
      tip.style.opacity = 1;
      const tx = (x(i) / W) * rect.width;
      const tw = tip.offsetWidth;
      tip.style.left = `${tx + 14 + tw > rect.width ? tx - tw - 14 : tx + 14}px`;
      tip.style.top = `${(svg.offsetTop || 0) + 8}px`;
    });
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
