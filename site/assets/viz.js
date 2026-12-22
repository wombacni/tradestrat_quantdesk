// Drawings at real pixels: a placeholder in the html, drawn once it is in the page and again when its size
// changes. Plus small builders for SVG strings. Colours are var(--…), so a theme change needs no redraw.

const fns = new Map(); // id -> draw function
const live = new Map(); // element -> { fn, w, h }
const queue = new Set();
let nextId = 0, frame = 0, ro = null, mo = null, sweep = 0;

/** Placeholder html; `fn(w, h)` returns the svg (or html) string. */
export function viz(fn, cls = "") {
  const id = String(++nextId);
  fns.set(id, fn);
  return `<div class="viz${cls ? ` ${cls}` : ""}" data-viz="${id}"></div>`;
}

function draw(el, force = false) {
  const e = live.get(el);
  if (!e || !el.isConnected) return;
  const w = el.clientWidth, h = el.clientHeight;
  if (!w || !h || (!force && w === e.w && h === e.h)) return; // hidden, or nothing changed
  e.w = w;
  e.h = h;
  try { el.innerHTML = e.fn(w, h) ?? ""; } catch (err) { console.warn("viz", err); }
}
const flush = () => { frame = 0; queue.forEach((el) => draw(el)); queue.clear(); };

/** Elements that left the document are forgotten. */
function release() {
  sweep = 0;
  for (const el of live.keys()) {
    if (el.isConnected) continue;
    ro.unobserve(el);
    live.delete(el);
    fns.delete(el.dataset.viz);
  }
}

function setup() {
  if (ro) return;
  // one redraw per frame, also while a window is being resized
  ro = new ResizeObserver((list) => {
    list.forEach((x) => queue.add(x.target));
    frame ||= requestAnimationFrame(flush);
  });
  mo = new MutationObserver((list) => {
    if (!sweep && list.some((r) => r.removedNodes.length)) sweep = requestAnimationFrame(release);
  });
  mo.observe(document.body, { childList: true, subtree: true });
}

const within = (root) => [...(root.matches?.("[data-viz]") ? [root] : []), ...root.querySelectorAll("[data-viz]")];

/** Start the drawings below `root`. Safe to call again. */
export function mountViz(root = document) {
  setup();
  for (const el of within(root)) {
    const fn = fns.get(el.dataset.viz);
    if (!fn || live.has(el) || !el.isConnected) continue;
    live.set(el, { fn, w: 0, h: 0 });
    ro.observe(el);
  }
}
/** Draw again although the size is the same (the state behind a drawing changed). */
export function redrawViz(root = document) {
  mountViz(root);
  for (const el of within(root)) draw(el, true);
}

// ------------------------------------------------------------------ SVG strings (strings are not escaped here)
const n = (v) => (+v).toFixed(1);

export const svg = (w, h, inner, label = "") =>
  `<svg width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" ${label ? `role="img" aria-label="${label.replace(/&/g, "&amp;").replace(/"/g, "&quot;").replace(/</g, "&lt;")}"` : 'aria-hidden="true"'}>${inner}<g class="xh"></g></svg>`;
export const line = (x1, y1, x2, y2, color = "var(--line)", attrs = "") =>
  `<line x1="${n(x1)}" y1="${n(y1)}" x2="${n(x2)}" y2="${n(y2)}" stroke="${color}" ${attrs}/>`;
/** anchor: start | middle | end. cls: "t" bright, "s" sans. */
export const text = (x, y, s, anchor = "start", cls = "", attrs = "") =>
  `<text x="${n(x)}" y="${n(y)}" text-anchor="${anchor}" class="${cls}" ${attrs}>${s}</text>`;
export const circle = (x, y, r, fill, attrs = "") => `<circle cx="${n(x)}" cy="${n(y)}" r="${r}" fill="${fill}" ${attrs}/>`;
export const rect = (x, y, w, h, rx, fill, attrs = "") =>
  `<rect x="${n(x)}" y="${n(y)}" width="${n(Math.max(0, w))}" height="${n(Math.max(0, h))}" rx="${rx}" fill="${fill}" ${attrs}/>`;
const pts = (a) => a.map(([x, y]) => `${n(x)} ${n(y)}`).join("L");
/** A line through [[x, y], …]. */
export const path = (points, color, width = 1.6, attrs = "") =>
  (points.length ? `<path d="M${pts(points)}" fill="none" stroke="${color}" stroke-width="${width}" stroke-linejoin="round" stroke-linecap="round" ${attrs}/>` : "");
/** The band between two lines of points (for a fill under a line, give the baseline as `bottom`). */
export const area = (top, bottom, fill, opacity = 0.13, attrs = "") =>
  (top.length && bottom.length ? `<path d="M${pts(top)}L${pts([...bottom].reverse())}Z" fill="${fill}" style="fill-opacity:${opacity}" ${attrs}/>` : "");

/** About `count` round values between lo and hi. */
export function ticks(lo, hi, count = 4) {
  if (!(hi > lo)) return Number.isFinite(lo) ? [lo] : [];
  const r = (hi - lo) / count, p = 10 ** Math.floor(Math.log10(r));
  const step = p * [1, 2, 2.5, 5, 10].find((k) => k * p >= r - 1e-12);
  const out = [];
  for (let v = Math.ceil(lo / step) * step; v <= hi + step * 1e-6; v += step) out.push(+v.toFixed(8));
  return out;
}

const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
/** [[x, label], …] at the turns of weeks, months or years, at least `minGap` px apart. `xFn(i)` is the x of day i. */
export function dateTicks(isoDates, xFn, minGap = 58) {
  const d = isoDates.map((s) => new Date(`${String(s).slice(0, 10)}T12:00:00Z`));
  const out = [];
  if (!d.length) return out;
  const short = d.length < 80, years = d[d.length - 1] - d[0] > 1100 * 864e5;
  let last = -1e9;
  for (let i = 1; i < d.length; i++) {
    const a = d[i - 1], b = d[i];
    const turn = years ? b.getUTCFullYear() !== a.getUTCFullYear() : short ? b.getUTCDay() < a.getUTCDay() : b.getUTCMonth() !== a.getUTCMonth();
    const x = xFn(i);
    if (!turn || x < 20 || x - last < minGap) continue;
    const m = b.getUTCMonth();
    out.push([x, years ? String(b.getUTCFullYear()) : short ? `${b.getUTCDate()} ${MON[m]}` : MON[m] + (m === 0 ? ` ${String(b.getUTCFullYear()).slice(2)}` : "")]);
    last = x;
  }
  return out;
}
