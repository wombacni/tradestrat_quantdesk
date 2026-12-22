// The drawings of the research views besides the lines: grouped bars, labelled points and the grid of
// coloured cells. Same rules as charts.js: real pixels, colours as var(--…), every text escaped here, except
// the html heads of heatTable. Nothing is recomputed: the values come from the records.

import { svg, line, text, circle, rect, path, ticks } from "./viz.js";
import { interactive } from "./charts.js";
import { esc } from "./util.js";

const CH = 6.7; // width of one mono character at 11 px
const fin = (v) => typeof v === "number" && Number.isFinite(v);
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const two = (v) => v.toFixed(2);

// ------------------------------------------------------------------ bars

/** Geometry of the grouped bars for a given size. Pure, so it can be checked without a page. */
export function barsPlan(o, w, h) {
  const cats = o.cats || [], n = cats.length, series = o.series || [], fmt = o.fmt || two;
  let lo = 0, hi = 0;
  for (const s of series) for (const v of s.values || []) if (fin(v)) { lo = Math.min(lo, v); hi = Math.max(hi, v); }
  if (hi === lo) hi = lo + 1;
  const pad = (hi - lo) * 0.06;
  if (lo < 0) lo -= pad;
  hi += pad;
  const marks = ticks(lo, hi, clamp(Math.round(h / 55), 2, 7));
  const names = marks.map((v) => String(fmt(v)));
  const left = Math.ceil(Math.max(0, ...names.map((t) => t.length)) * CH) + 6, right = Math.max(left + 10, w - 2);
  const top = 8, bottom = h - 20;
  const slot = (right - left) / Math.max(1, n);
  const inner = Math.min(slot * 0.82, 30 * series.length), bw = inner / Math.max(1, series.length);
  const x = (i) => left + slot * (i + 0.5);
  const y = (v) => top + ((hi - v) / (hi - lo)) * (bottom - top);
  const bars = [];
  series.forEach((s, k) => (s.values || []).forEach((v, i) => {
    if (i >= n || !fin(v)) return;
    bars.push({
      i, k, v, x: x(i) - inner / 2 + bw * k, w: Math.max(1, bw - (bw > 5 ? 1 : 0)), y: Math.min(y(0), y(v)), h: Math.max(1, Math.abs(y(v) - y(0))),
      color: (s.colorFn ? s.colorFn(v, i) : s.color) || "var(--s1)", dim: !!o.dim?.has(i),
    });
  }));
  // category names: every one, or every second, third ... of them, so that none touch
  const named = cats.map((c, i) => [i, String(o.catLabel ? o.catLabel(i) : c)]).filter(([, t]) => t !== "");
  let labels = [];
  for (let step = 1; step <= Math.max(1, named.length); step++) {
    let end = -Infinity, clear = true;
    labels = named.filter((_, k) => k % step === 0).map(([i, t]) => {
      const half = (t.length * CH) / 2, cx = clamp(x(i), half, Math.max(half, w - half));
      clear &&= cx - half >= end + 4;
      end = cx + half;
      return { i, t, x: cx, x0: cx - half, x1: cx + half };
    });
    if (clear) break;
  }
  return { n, left, right, top, bottom, slot, x, y, marks, names, bars, labels };
}

/**
 * Grouped bars from zero with the crosshair of charts.js (tap, hover, arrow keys, Home, End, Escape).
 * opts: { cats, catLabel(i), series: [{ name, values, color, colorFn(v, i) }], fmt (axis), dim: Set of category
 * indices, label, signal, onRead(i|null) }. Returns { redraw(patch), dispose() }.
 */
export function barsChart(el, opts) {
  return interactive(el, { ...opts, group: null, dates: null, onPoint: (i) => opts.onRead?.(i) }, (o, w, h) => ({
    need: 0,
    paint() {
      const p = barsPlan(o, w, h);
      let out = "", last = null, seen = "";
      p.marks.forEach((v, k) => {
        const py = p.y(v), t = p.names[k];
        if (py < p.top - 1 || py > p.bottom + 1) return;
        out += line(p.left, py, p.right, py, v === 0 ? "var(--faint)" : "var(--line)");
        if ((last != null && Math.abs(last - py) < 14) || t === seen) return;
        out += text(p.left - 6, clamp(py + 4, 10, h - 3), esc(t), "end");
        last = py;
        seen = t;
      });
      for (const b of p.bars) out += rect(b.x, b.y, b.w, b.h, b.w > 5 ? 2 : 0, esc(b.color), b.dim ? 'style="fill-opacity:.45"' : "");
      out += line(p.left, p.y(0), p.right, p.y(0), "var(--faint)");
      for (const l of p.labels) out += text(l.x, h - 5, esc(l.t), "middle");
      return {
        html: out, n: p.n, today: Math.max(0, p.n - 1), x: p.x, right: p.right, top: p.top, bottom: p.bottom,
        inv: (px) => (px - p.left) / p.slot - 0.5,
        cursor: (i) => rect(p.x(i) - p.slot / 2, p.top, p.slot, p.bottom - p.top, 3, "var(--text)", 'style="fill-opacity:.1"'),
        dots: () => [],
      };
    },
  }), () => null, 240);
}

// ------------------------------------------------------------------ points

const overlaps = (a, b) => a.x0 < b.x1 && a.x1 > b.x0 && a.y0 < b.y1 && a.y1 > b.y0;
const DIRS = (d) => [[d, 0, "start"], [-d, 0, "end"], [0, -d - 2, "middle"], [0, d + 6, "middle"], [d * 0.8, -d * 0.8, "start"], [-d * 0.8, -d * 0.8, "end"], [d * 0.8, d * 0.8, "start"], [-d * 0.8, d * 0.8, "end"]];
const FS = 11;
const LEADER = 40; // the longest line from a dot to its name

/** A free place for every name that finds one; a name that missed goes first in the next pass. */
function placeNames(dots, fixed, box) {
  const heads = dots.map((d) => ({ x0: d.x - d.r - 1, x1: d.x + d.r + 1, y0: d.y - d.r - 1, y1: d.y + d.r + 1 }));
  const rank = (d) => (d.p.accent ? 2 : d.p.hollow ? 1 : 0);
  const crowd = new Map(dots.map((d) => [d, dots.filter((o) => Math.hypot(o.x - d.x, o.y - d.y) < 44).length]));
  let order = dots.filter((d) => d.name).sort((a, b) => rank(b) - rank(a) || crowd.get(b) - crowd.get(a)), best = new Map();
  const score = (m) => [...m.keys()].reduce((a, d) => a + 1 + rank(d) * 100, 0);
  for (let pass = 0; pass < 8; pass++) {
    const taken = [...fixed, ...heads], got = new Map(), missed = [];
    for (const d of order) {
      const wide = d.name.length * FS * 0.62 + 4, high = FS + 3;
      let found = null;
      for (let ring = 0; ring < 6 && !found; ring++) {
        for (const [dx, dy, anchor] of DIRS(d.r + 5 + ring * 9)) {
          const x = d.x + dx, y = d.y + dy, x0 = anchor === "start" ? x : anchor === "end" ? x - wide : x - wide / 2;
          const b = { x0, x1: x0 + wide, y0: y - high / 2, y1: y + high / 2 };
          if (b.x0 < box.x0 || b.x1 > box.x1 || b.y0 < box.y0 || b.y1 > box.y1 || taken.some((o) => overlaps(b, o))) continue;
          if (Math.hypot(clamp(d.x, b.x0, b.x1) - d.x, clamp(d.y, b.y0, b.y1) - d.y) > LEADER) continue; // long leaders cross each other
          found = { x, y, anchor, b, far: ring > 1 };
          break;
        }
      }
      if (found) { got.set(d, found); taken.push(found.b); } else missed.push(d);
    }
    if (score(got) > score(best)) best = got;
    if (!missed.length) break;
    order = [...missed, ...order.filter((d) => !missed.includes(d))];
  }
  return best;
}

/** Geometry of the scatter for a given size. Pure; `dots` are in drawing order. */
export function pointsPlan(w, h, o) {
  const { lines = [], vlines = [], diag = false, diagLabel = "equal", square = false, zero = true, truncate = true, xLabel = "", yLabel = "" } = o;
  const xFmt = o.xFmt || String, yFmt = o.yFmt || String;
  const pts = (o.points || []).filter((p) => fin(p.x) && fin(p.y));
  const vl = vlines.filter((v) => fin(v.x));
  const ln = lines.map((l) => ({ ...l, pts: (l.pts || []).filter(([a, b]) => fin(a) && fin(b)) })).filter((l) => l.pts.length > 1);
  const xs = [...pts.map((p) => p.x), ...vl.map((v) => v.x), ...ln.flatMap((l) => l.pts.map((q) => q[0]))];
  const ys = [...pts.map((p) => p.y), ...ln.flatMap((l) => l.pts.map((q) => q[1]))];
  if (!xs.length || !ys.length) return null;
  let xlo = Math.min(...xs), xhi = Math.max(...xs), ylo = Math.min(...ys), yhi = Math.max(...ys);
  if (zero) { xlo = Math.min(xlo, 0); xhi = Math.max(xhi, 0); ylo = Math.min(ylo, 0); yhi = Math.max(yhi, 0); }
  if (diag || square) { xlo = ylo = Math.min(xlo, ylo); xhi = yhi = Math.max(xhi, yhi); }
  const px = (xhi - xlo) * 0.08 || 0.5, py = (yhi - ylo) * 0.1 || 0.5;
  xlo -= px; xhi += px; ylo -= py; yhi += py;
  const yCount = clamp(Math.round(h / 55), 2, 7);
  const t = yLabel ? 22 : 8, b = xLabel ? 34 : 20, r = 10;
  const gutter = (a, c) => Math.ceil(Math.max(0, ...ticks(a, c, yCount).map((v) => String(yFmt(v)).length)) * CH) + 8;
  let l = gutter(ylo, yhi);
  if (square) { // one unit is as long across as up
    const pw = Math.max(10, w - l - r), ph = Math.max(10, h - t - b);
    const unit = Math.max((xhi - xlo) / pw, (yhi - ylo) / ph);
    const wider = (unit * pw - (xhi - xlo)) / 2, taller = (unit * ph - (yhi - ylo)) / 2;
    xlo -= wider; xhi += wider; ylo -= taller; yhi += taller;
    l = Math.max(l, gutter(ylo, yhi));
    const again = (unit * Math.max(10, w - l - r) - (xhi - xlo)) / 2; // the gutter may have grown
    xlo -= again; xhi += again;
  }
  const M = { l, r, t, b };
  const x = (v) => M.l + ((v - xlo) / (xhi - xlo)) * (w - M.l - M.r);
  const y = (v) => M.t + (1 - (v - ylo) / (yhi - ylo)) * (h - M.t - M.b);
  const plot = { x0: M.l, x1: w - M.r, y0: M.t, y1: h - M.b };

  const yTicks = [];
  for (const v of ticks(ylo, yhi, yCount)) {
    const s = String(yFmt(v));
    if (yTicks.length && (Math.abs(yTicks[yTicks.length - 1].y - y(v)) < 14 || yTicks[yTicks.length - 1].t === s)) continue;
    yTicks.push({ y: y(v), t: s });
  }
  const xTicks = [];
  let end = -Infinity;
  for (const v of ticks(xlo, xhi, w < 460 ? 4 : 6)) {
    const s = String(xFmt(v)), half = (s.length * CH) / 2, at = clamp(x(v), half, Math.max(half, w - half));
    const shown = at - half >= end + 6 && xTicks[xTicks.length - 1]?.t !== s;
    if (shown) end = at + half;
    xTicks.push({ x: x(v), at, t: s, shown });
  }

  const fixed = [];
  let diagonal = null;
  if (diag) {
    const a = Math.max(xlo, ylo), c = Math.min(xhi, yhi);
    if (c > a) {
      diagonal = { x1: x(a), y1: y(a), x2: x(c), y2: y(c) };
      // at the free end of the line: the first place along it, from the ends inwards, with the fewest dots
      const wide = String(diagLabel).length * 6.2 + 2, at = pts.map((p) => [x(p.x), y(p.y)]);
      let best = null;
      for (const f of [1, 0, 0.88, 0.12, 0.76, 0.24]) {
        const px = x(a + (c - a) * f), py = y(a + (c - a) * f);
        for (const [x1, ly] of [[px - 6, py - 4], [px + 6 + wide, py + 14]]) { // above the line, below it
          const lx = clamp(x1, plot.x0 + wide, plot.x1), base = clamp(ly, plot.y0 + 12, plot.y1 - 4);
          const box = { x0: lx - wide, x1: lx, y0: base - 10, y1: base + 3 };
          const hits = at.filter(([qx, qy]) => qx > box.x0 - 5 && qx < box.x1 + 5 && qy > box.y0 - 5 && qy < box.y1 + 5).length;
          if (!best || hits < best.hits) best = { hits, label: { x: lx, y: base, t: String(diagLabel), box } };
        }
      }
      diagonal.label = best.label;
      fixed.push(diagonal.label.box);
    }
  }
  const verticals = vl.map((v) => {
    const at = x(v.x), s = String(v.label || ""), wide = s.length * 6.2 + 2;
    if (!s) return { x: at, color: v.color };
    // right of its line, else left of it, else against the edge of the plot
    let lx = at + 5, anchor = "start";
    if (lx + wide > plot.x1) { lx = at - 5; anchor = "end"; }
    if (anchor === "end" && lx - wide < plot.x0) { lx = Math.max(plot.x0, plot.x1 - wide); anchor = "start"; }
    const x0 = anchor === "start" ? lx : lx - wide;
    let ly = plot.y0 + 12;
    while (ly < plot.y1 - 14 && fixed.some((q) => overlaps({ x0, x1: x0 + wide, y0: ly - 10, y1: ly + 3 }, q))) ly += 14;
    const box = { x0, x1: x0 + wide, y0: ly - 10, y1: ly + 3 };
    fixed.push(box);
    return { x: at, color: v.color, label: { x: lx, y: ly, t: s, anchor, box } };
  });

  // filled ones first, hollow reference points and the accented ones on top
  const order = [...pts].sort((a, b) => (a.accent ? 2 : a.hollow ? 1 : 0) - (b.accent ? 2 : b.hollow ? 1 : 0));
  const max = w > 800 ? 26 : 22;
  const dots = order.map((p) => {
    let name = p.dim ? "" : String(p.label || "");
    if (truncate && !p.hollow && name.length > max) name = `${name.slice(0, max - 1)}…`;
    return { p, x: x(p.x), y: y(p.y), r: fin(p.r) ? p.r : 5.5, name };
  });
  const names = placeNames(dots, fixed, { x0: plot.x0 - 2, x1: w - 1, y0: plot.y0 - 4, y1: plot.y1 + 2 });
  for (const d of dots) d.place = names.get(d) || null;
  return { M, x, y, plot, domain: { xlo, xhi, ylo, yhi }, xTicks, yTicks, diagonal, verticals, lines: ln, dots, zero };
}

function drawPoints(w, h, o, p) {
  const { plot, x, y } = p;
  let out = "";
  for (const t of p.yTicks) out += line(plot.x0, t.y, plot.x1, t.y) + text(plot.x0 - 6, t.y + 4, esc(t.t), "end");
  for (const t of p.xTicks) {
    out += line(t.x, plot.y0, t.x, plot.y1);
    if (t.shown) out += text(t.at, plot.y1 + 15, esc(t.t), "middle");
  }
  if (p.zero) {
    const { xlo, xhi, ylo, yhi } = p.domain;
    if (ylo < 0 && yhi > 0) out += line(plot.x0, y(0), plot.x1, y(0), "var(--faint)");
    if (xlo < 0 && xhi > 0) out += line(x(0), plot.y0, x(0), plot.y1, "var(--faint)");
  }
  const d = p.diagonal;
  if (d) out += line(d.x1, d.y1, d.x2, d.y2, "var(--sec)", 'stroke-dasharray="4 4"') + text(d.label.x, d.label.y, esc(d.label.t), "end", "s", 'style="paint-order:stroke;stroke:var(--surface);stroke-width:3px"');
  for (const v of p.verticals) {
    const color = esc(v.color || "var(--sec)");
    out += line(v.x, plot.y0, v.x, plot.y1, color, 'stroke-dasharray="4 4"');
    if (v.label) out += text(v.label.x, v.label.y, esc(v.label.t), v.label.anchor, "s", `style="fill:${color}"`);
  }
  for (const l of p.lines) {
    out += path(l.pts.map(([a, b]) => [x(a), y(b)]), esc(l.color || "var(--sec)"), l.width || 2, l.dash ? `stroke-dasharray="${esc(l.dash)}"` : "");
  }
  let names = "";
  for (const q of p.dots) {
    const color = esc(q.p.color || "var(--text)");
    out += circle(q.x, q.y, q.r, q.p.hollow ? "var(--surface)" : color,
      `stroke="${q.p.hollow ? color : "var(--surface)"}" stroke-width="${q.p.hollow ? 2 : 1.5}"${q.p.dim ? ' opacity=".3"' : ""}`);
    const at = q.place;
    if (!at) continue;
    if (at.far) out += line(q.x, q.y, clamp(q.x, at.b.x0, at.b.x1), clamp(q.y, at.b.y0 + 3, at.b.y1 - 3), color, 'opacity=".45"');
    names += text(at.x, at.y + FS * 0.36, esc(q.name), at.anchor, q.p.accent || q.p.hollow ? "s t" : "s",
      `style="paint-order:stroke;stroke:var(--surface);stroke-width:3px${q.p.accent ? ";font-weight:650" : ""}"`);
  }
  if (o.yLabel) out += text(2, 12, esc(o.yLabel), "start", "s");
  if (o.xLabel) out += text(plot.x1, h - 4, esc(o.xLabel), "end", "s");
  return out + names;
}

const pointCharts = new WeakMap();

/**
 * A scatter with named points. opts: { points: [{ id, x, y, r, color, hollow, dim, label, accent }],
 * lines: [{ pts: [[x, y]], color, width, dash }], vlines: [{ x, label, color }], diag, diagLabel, square,
 * zero (default true: both axes reach 0), truncate (default true), xFmt, yFmt, xLabel, yLabel, selected (id),
 * onSelect(point|null), onOpen(point), label, signal }. A tap selects the nearest point (22 px), a second tap or
 * Enter opens; a mouse selects on hover and opens on click; arrows, Home, End walk from left to right.
 * Returns { redraw(patch), select(id) (does not call onSelect), dispose() }.
 */
export function pointsChart(el, opts) {
  pointCharts.get(el)?.dispose();
  let o = { ...opts }, plan = null, size = "", frame = 0, press = "mouse", sel = o.selected ?? null;
  el.classList.add("chart");
  el.style.touchAction = "pan-y";
  el.tabIndex = 0;
  el.setAttribute("role", "img");
  el.setAttribute("aria-label", `${o.label || "Chart"}. Arrow keys move through the points.`);

  const current = () => (sel == null ? null : plan?.dots.find((d) => d.p.id === sel) || null);
  function mark() {
    const g = el.querySelector(".xh");
    if (!g) return;
    const d = current();
    g.innerHTML = d ? circle(d.x, d.y, d.r + 3.5, "none", 'stroke="var(--text)" stroke-width="2"') : "";
  }
  function draw() {
    const w = el.clientWidth;
    if (!w) return;
    const h = el.clientHeight > 20 ? el.clientHeight : 320;
    size = `${w}x${el.clientHeight}`;
    plan = pointsPlan(w, h, o);
    el.innerHTML = svg(w, h, plan ? drawPoints(w, h, o, plan) : text(w / 2, h / 2, "–", "middle"));
    mark();
  }
  const choose = (d) => {
    const id = d ? d.p.id : null;
    if (id === sel) return;
    sel = id;
    mark();
    o.onSelect?.(d ? d.p : null);
  };
  const under = (e) => {
    const box = el.getBoundingClientRect(), x = e.clientX - box.left, y = e.clientY - box.top;
    let best = null, near = 22;
    for (const d of plan?.dots || []) {
      const q = Math.hypot(d.x - x, d.y - y);
      if (q <= near) { near = q; best = d; }
    }
    return best;
  };
  const on = {
    pointerdown: (e) => { press = e.pointerType || "mouse"; },
    pointermove: (e) => {
      if (e.pointerType !== "mouse") return;
      press = "mouse";
      const d = under(e);
      el.style.cursor = d ? "pointer" : "default";
      if (d) choose(d); // the readout stays, so its link can be reached
    },
    click: (e) => {
      const d = under(e);
      if (d && (press === "mouse" ? true : d.p.id === sel)) { choose(d); return o.onOpen?.(d.p); }
      choose(d);
    },
    keydown: (e) => {
      if (!plan || e.altKey || e.ctrlKey || e.metaKey) return;
      if (e.key === "Escape") {
        if (!current()) return; // the view may close
        e.preventDefault(); e.stopPropagation();
        return choose(null);
      }
      if (e.key === "Enter") { const d = current(); if (d) { e.preventDefault(); o.onOpen?.(d.p); } return; }
      const list = [...plan.dots].sort((a, b) => a.p.x - b.p.x || a.p.y - b.p.y), i = list.findIndex((d) => d.p.id === sel);
      const step = { ArrowRight: 1, ArrowUp: 1, ArrowLeft: -1, ArrowDown: -1 }[e.key];
      const next = e.key === "Home" ? 0 : e.key === "End" ? list.length - 1 : step ? (i < 0 ? (step > 0 ? 0 : list.length - 1) : (i + step + list.length) % list.length) : null;
      if (next == null || !list[next]) return;
      e.preventDefault(); e.stopPropagation();
      choose(list[next]);
    },
  };
  for (const [type, fn] of Object.entries(on)) el.addEventListener(type, fn);
  const ro = new ResizeObserver(() => {
    if (!el.isConnected) { dispose(); return; }
    frame ||= requestAnimationFrame(() => {
      frame = 0;
      if (`${el.clientWidth}x${el.clientHeight}` !== size) draw();
    });
  });
  function dispose() {
    ro.disconnect();
    cancelAnimationFrame(frame);
    for (const [type, fn] of Object.entries(on)) el.removeEventListener(type, fn);
    o.signal?.removeEventListener("abort", dispose);
    pointCharts.delete(el);
    plan = null;
  }
  const api = {
    redraw(patch) {
      if (patch) { o = { ...o, ...patch }; if ("selected" in patch) sel = patch.selected ?? null; }
      draw();
    },
    select(id) { sel = id ?? null; mark(); },
    dispose,
  };
  if (o.signal?.aborted) return api;
  pointCharts.set(el, api);
  o.signal?.addEventListener("abort", dispose);
  draw();
  ro.observe(el);
  return api;
}

// ------------------------------------------------------------------ the grid of coloured cells

/** A tint by sign and size for a cell; scale is the value of the deepest tint. */
export function heatStyle(v, scale) {
  if (!fin(v)) return "";
  const a = Math.min(1, Math.abs(v) / (scale || 1)) * 0.55;
  return `background: color-mix(in srgb, var(${v >= 0 ? "--up" : "--down"}) ${(a * 100).toFixed(0)}%, var(--hm-cell, var(--raised)))`;
}

/**
 * The html of a grid of cells: put it in a `<div class="scroll-x">` and call bindHeat on that. rows, cols,
 * corner, totalHead and totals[i].text are html (escape them; row heads may hold tip buttons); fmt's text is
 * escaped here. values[r][c] may be null (empty cell); color(v) a css declaration; mark = [r, c] outlines one.
 */
export function heatTable({ rows, cols, values, fmt = two, color = () => "", mark = null, corner = "", cls = "", totals = null, totalHead = "" }) {
  const marked = mark && fin(values[mark[0]]?.[mark[1]]);
  let stop = false; // one cell is in the tab order, the arrows reach the others
  const body = rows.map((r, i) => `<tr><th class="hm-r" scope="row"><span class="hm-l">${r ?? "–"}</span></th>${cols.map((_, j) => {
    const v = values[i]?.[j];
    if (!fin(v)) return `<td class="e"></td>`;
    const mk = mark && mark[0] === i && mark[1] === j;
    const first = !stop && (!marked || mk);
    stop ||= first;
    return `<td data-r="${i}" data-c="${j}" tabindex="${first ? 0 : -1}"${mk ? ' class="mk"' : ""} style="${esc(color(v))}"><span>${esc(fmt(v))}</span></td>`;
  }).join("")}${totals ? `<td class="hm-t" style="${esc(totals[i]?.style || "")}"><span>${totals[i]?.text ?? "–"}</span></td>` : ""}</tr>`).join("");
  const head = `<tr><th class="hm-r">${corner}</th>${cols.map((c) => `<th scope="col">${c ?? "–"}</th>`).join("")}${totals ? `<th class="hm-t" scope="col">${totalHead}</th>` : ""}</tr>`;
  return `<table class="hm ${esc(cls)}" role="grid"><thead>${head}</thead><tbody>${body}</tbody></table>`;
}

const heats = new WeakMap(); // root -> its binding, so a redrawn grid is not answered twice

/** Tap, click, Enter or Space picks a cell (`onPick(r, c)`); arrows, Home and End move between cells. */
export function bindHeat(root, onPick, { signal } = {}) {
  heats.get(root)?.abort();
  const own = new AbortController();
  heats.set(root, own);
  signal?.addEventListener("abort", () => own.abort(), { once: true });
  if (signal?.aborted) return;
  const cell = (e) => { const td = e.target.closest?.("td[data-r]"); return td && root.contains(td) ? td : null; };
  const roving = (td) => {
    root.querySelectorAll('td[tabindex="0"]').forEach((n) => (n.tabIndex = -1));
    td.tabIndex = 0;
  };
  const pick = (td) => {
    root.querySelectorAll("td.sel").forEach((n) => n.classList.remove("sel"));
    td.classList.add("sel");
    roving(td);
    onPick(+td.dataset.r, +td.dataset.c);
  };
  const at = { signal: own.signal };
  root.addEventListener("click", (e) => { const td = cell(e); if (td) pick(td); }, at);
  root.addEventListener("keydown", (e) => {
    const td = cell(e);
    if (!td || e.altKey || e.ctrlKey || e.metaKey) return;
    if (e.key === "Enter" || e.key === " ") { e.preventDefault(); e.stopPropagation(); return pick(td); }
    const r = +td.dataset.r, c = +td.dataset.c;
    const step = { ArrowLeft: [0, -1], ArrowRight: [0, 1], ArrowUp: [-1, 0], ArrowDown: [1, 0] }[e.key];
    let next = null;
    if (step) {
      const table = td.closest("table"), rows = table.tBodies[0].rows.length, cols = table.tHead.rows[0].cells.length;
      for (let i = r + step[0], j = c + step[1]; !next && i >= 0 && i < rows && j >= 0 && j < cols; i += step[0], j += step[1]) {
        next = table.querySelector(`td[data-r="${i}"][data-c="${j}"]`); // empty cells are stepped over
      }
    } else if (e.key === "Home" || e.key === "End") {
      const line = [...td.parentElement.querySelectorAll("td[data-r]")];
      next = e.key === "Home" ? line[0] : line[line.length - 1];
    } else return;
    e.preventDefault();
    e.stopPropagation();
    if (next) { roving(next); next.focus(); }
  }, at);
}

// ------------------------------------------------------------------ the readout under a chart

/** [[label, value, cls]] → the inside of a `.readout`. A missing value is a dash; no value at all, the label alone. */
export function readoutHtml(parts) {
  return (parts || []).filter(Boolean).map(([label, value, cls]) => {
    const figure = value === undefined ? "" : `<b${cls ? ` class="${esc(cls)}"` : ""}>${value === null || value === "" ? "–" : esc(value)}</b>`;
    return `<span>${label ? `${esc(label)} ` : ""}${figure}</span>`;
  }).join("");
}
