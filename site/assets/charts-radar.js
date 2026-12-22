// The two drawings of the sector radar: the small line in a table row and the scatter of stocks.
import { esc } from "./util.js";
import { svg, line, text, circle, ticks } from "./viz.js";

/** A small relative line with a dashed rule at its starting value; "" without a line. */
export function miniLine(vals) {
  const v = vals?.filter((x) => x != null);
  if (!v || v.length < 2) return "";
  const lo = Math.min(...v), hi = Math.max(...v), W = 96, H = 28;
  const x = (i) => 1 + (i / (vals.length - 1)) * (W - 2), y = (p) => 2 + ((hi - p) / (hi - lo || 1)) * (H - 4);
  let d = "", pen = false;
  vals.forEach((p, i) => { if (p == null) { pen = false; return; } d += `${pen ? "L" : "M"}${x(i).toFixed(1)} ${y(p).toFixed(1)}`; pen = true; });
  return `<svg class="rd-mini" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" aria-hidden="true"><line x1="0" x2="${W}" y1="${y(v[0]).toFixed(1)}" y2="${y(v[0]).toFixed(1)}"/><path d="${d}"/></svg>`;
}

// ------------------------------------------------------------------ scatter
const M = { t: 22, r: 14, b: 34, l: 42 };
const FS = 11; // label size
const overlaps = (a, b) => a.x0 < b.x1 && a.x1 > b.x0 && a.y0 < b.y1 && a.y1 > b.y0;

/**
 * Everything of the plot as data: the svg inner html, the dot positions in drawing order and the placed labels.
 * points: [{x, y, r, color, label, accent}]. opts: { quads, xLabel, yLabel, fmt }.
 */
export function scatterPlan(w, h, points, { quads = [], xLabel = "", yLabel = "", fmt = String } = {}) {
  const pts = points.filter((p) => p.x != null && p.y != null);
  if (!pts.length) return { html: "", dots: [], labels: [] };
  let xlo = Math.min(0, ...pts.map((p) => p.x)), xhi = Math.max(0, ...pts.map((p) => p.x));
  let ylo = Math.min(0, ...pts.map((p) => p.y)), yhi = Math.max(0, ...pts.map((p) => p.y));
  const px = (xhi - xlo) * 0.08 || 0.5, py = (yhi - ylo) * (quads.length ? 0.18 : 0.1) || 0.5; // room for the corner words
  xlo -= px; xhi += px; ylo -= py; yhi += py;
  const x = (v) => M.l + ((v - xlo) / (xhi - xlo)) * (w - M.l - M.r);
  const y = (v) => M.t + (1 - (v - ylo) / (yhi - ylo)) * (h - M.t - M.b);
  let html = "";
  for (const t of ticks(ylo, yhi, Math.max(2, Math.min(7, Math.round(h / 55))))) {
    html += line(M.l, y(t), w - M.r, y(t)) + text(M.l - 6, y(t) + 4, fmt(t), "end");
  }
  for (const t of ticks(xlo, xhi, w < 460 ? 4 : 6)) {
    html += line(x(t), M.t, x(t), h - M.b) + text(x(t), h - M.b + 15, fmt(t), "middle");
  }
  html += line(M.l, y(0), w - M.r, y(0), "var(--faint)") + line(x(0), M.t, x(0), h - M.b, "var(--faint)");
  html += text(2, 12, esc(yLabel), "start", "s") + text(w - M.r, h - 4, esc(xLabel), "end", "s");

  const order = [...pts].sort((a, b) => (a.accent ? 1 : 0) - (b.accent ? 1 : 0));
  const dots = order.map((p) => ({ p, x: x(p.x), y: y(p.y), r: p.r || 5 }));
  const placed = dots.map((d) => ({ x0: d.x - 7, x1: d.x + 7, y0: d.y - 7, y1: d.y + 7 }));
  // quadrants named in words, in the corners (labels of points keep clear of them)
  quads.forEach((name, i) => {
    const right = i % 2, low = i > 1;
    const room = (right ? w - M.r - x(0) : x(0) - M.l) - 8; // the words never cross the zero line
    const wide = (ls) => Math.max(...ls.map((l) => l.length)) * 6.2;
    let lines = [name];
    if (wide(lines) > room) lines = name.split(/(?<=,) /);
    if (wide(lines) > room) return;
    const tx = right ? w - M.r - 4 : M.l + 4, top = low ? h - M.b - 6 - (lines.length - 1) * 13 : M.t + 11;
    lines.forEach((l, k) => { html += text(tx, top + k * 13, esc(l), right ? "end" : "start", "s"); });
    placed.push({ x0: right ? tx - wide(lines) : tx, x1: right ? tx : tx + wide(lines), y0: top - 10, y1: top + (lines.length - 1) * 13 + 3 });
  });

  let dotsHtml = "", names = "";
  const labels = [];
  const blocked = (b) => b.x0 < M.l - 2 || b.x1 > w - M.r + 2 || b.y0 < M.t - 4 || b.y1 > h - M.b + 2 || placed.some((o) => overlaps(b, o));
  for (const d of dots) {
    const { p } = d;
    dotsHtml += circle(d.x, d.y, d.r, p.color, 'stroke="var(--surface)" stroke-width="1.5"');
    if (!p.label) continue;
    const wide = p.label.length * FS * 0.62 + 4, high = FS + 3;
    let best = null;
    // a name further than about 16 px from its dot is left out
    for (let ring = 0; ring < 2 && !best; ring++) {
      const q = d.r + 5 + ring * 9;
      for (const [dx, dy, a] of [[q, 0, "start"], [-q, 0, "end"], [0, -q - 2, "middle"], [0, q + 6, "middle"], [q * 0.8, -q * 0.8, "start"], [-q * 0.8, -q * 0.8, "end"], [q * 0.8, q * 0.8, "start"], [-q * 0.8, q * 0.8, "end"]]) {
        const lx = d.x + dx, ly = d.y + dy, x0 = a === "start" ? lx : a === "end" ? lx - wide : lx - wide / 2;
        const b = { x0, x1: x0 + wide, y0: ly - high / 2, y1: ly + high / 2 };
        if (!blocked(b)) { best = { lx, ly, a, b }; break; }
      }
    }
    if (!best) continue;
    placed.push(best.b);
    labels.push({ text: p.label, box: best.b });
    names += text(best.lx, best.ly + FS * 0.36, esc(p.label), best.a, p.accent ? "t" : "", 'style="paint-order:stroke;stroke:var(--surface);stroke-width:3px"');
  }
  return { html: html + dotsHtml + names, dots, labels };
}

/** The dot nearest to (x, y) within `radius` px, or null. */
export function nearestDot(dots, x, y, radius) {
  let best = null, dist = radius;
  for (const d of dots) {
    const q = Math.hypot(d.x - x, d.y - y);
    if (q <= dist) { dist = q; best = d; }
  }
  return best;
}

/**
 * The interactive scatter. A mouse click opens a dot; a finger selects first and opens on the second tap.
 * Arrow keys move through the dots from left to right, Enter opens. opts: scatterPlan's plus
 * { hit, label, signal, onSelect(point|null), onOpen(point) }.
 */
export function scatterChart(el, points, opts) {
  let plan = null, at = null, size = "", press = "mouse";
  el.classList.add("chart");
  el.tabIndex = 0;
  el.setAttribute("role", "img");
  el.setAttribute("aria-label", opts.label || "Chart");

  function mark() {
    const g = el.querySelector(".xh");
    if (!g) return;
    const d = plan?.dots.find((q) => q.p === at);
    g.innerHTML = d ? circle(d.x, d.y, d.r + 3, "none", 'stroke="var(--text)" stroke-width="2"') : "";
  }
  function draw() {
    const w = el.clientWidth, h = el.clientHeight;
    if (!w || !h || `${w}x${h}` === size) return;
    size = `${w}x${h}`;
    plan = scatterPlan(w, h, points, opts);
    el.innerHTML = svg(w, h, plan.html);
    mark();
  }
  const select = (p) => { at = p; mark(); opts.onSelect?.(p); };
  const under = (e) => {
    if (!plan) return null;
    const b = el.getBoundingClientRect();
    return nearestDot(plan.dots, e.clientX - b.left, e.clientY - b.top, press === "mouse" ? opts.hit || 17 : 22)?.p || null;
  };
  const on = {
    pointerdown: (e) => { press = e.pointerType || "mouse"; },
    pointermove: (e) => {
      if (e.pointerType !== "mouse") return;
      press = "mouse";
      const p = under(e);
      el.style.cursor = p ? "pointer" : "default";
      if (p && p !== at) select(p); // the readout stays, so its link can be reached
    },
    click: (e) => {
      const p = under(e);
      if (!p) return select(null);
      if (press === "mouse" || at === p) return opts.onOpen?.(p);
      select(p);
    },
    keydown: (e) => {
      if (!plan || e.altKey || e.ctrlKey || e.metaKey) return;
      if (e.key === "Escape") {
        if (!at) return; // the view may close
        e.preventDefault(); e.stopPropagation();
        return select(null);
      }
      if (e.key === "Enter") { if (at) { e.preventDefault(); opts.onOpen?.(at); } return; }
      const step = { ArrowRight: 1, ArrowUp: 1, ArrowLeft: -1, ArrowDown: -1 }[e.key];
      const sorted = plan.dots.map((d) => d.p).sort((a, b) => a.x - b.x || a.y - b.y);
      const i = sorted.indexOf(at);
      const next = e.key === "Home" ? 0 : e.key === "End" ? sorted.length - 1 : step ? (i < 0 ? (step > 0 ? 0 : sorted.length - 1) : (i + step + sorted.length) % sorted.length) : null;
      if (next == null) return;
      e.preventDefault(); e.stopPropagation();
      select(sorted[next]);
    },
  };
  for (const [type, fn] of Object.entries(on)) el.addEventListener(type, fn);
  const ro = new ResizeObserver(() => (el.isConnected ? draw() : dispose()));
  function dispose() {
    ro.disconnect();
    for (const [type, fn] of Object.entries(on)) el.removeEventListener(type, fn);
    opts.signal?.removeEventListener("abort", dispose);
  }
  opts.signal?.addEventListener("abort", dispose);
  draw();
  ro.observe(el);
  return { dispose };
}
