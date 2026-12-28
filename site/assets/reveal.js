// A choice in one place that changes something out of sight takes the reader there. reveal(el, …) after the change:
// nothing moves when the changed part can be seen already; else its box (the panel or the page) scrolls to it,
// slowing down towards the end, the part lights up for a moment, and a small button leads back. Only for a choice
// made on purpose (a tap, a click, Enter or Space): never at the first drawing, from arrow keys, focus or hover.
import { still } from "./gesture.js";

const SEEN = 0.8, HEAD = 200; // seen: this share of its first 200 px is on the screen
const MS_MIN = 350, MS_MAX = 600, LIT = 900, STAY = 7000;
const AIR = 12; // px between the part and the edge it is brought to

let chose = -1e9; // when the reader last chose something on purpose
let wired = false;
let stop = null; // ends the movement that is running
let pill = null; // { el, off }: the small button at the bottom

function wire() {
  if (wired || typeof document === "undefined") return;
  wired = true;
  const now = (e) => { if (e.isTrusted) chose = performance.now(); };
  addEventListener("click", now, true);
  addEventListener("change", now, true);
  addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") now(e); else chose = -1e9; }, true);
}
wire(); // from the start, so that the tap which leads to the first call is known

const inPanel = (el) => el.closest("#pbody");
/** The box that scrolls `el` and the part of it that is not covered. */
function frameOf(el) {
  const pane = inPanel(el), box = pane || document.scrollingElement;
  const r = pane ? pane.getBoundingClientRect() : { top: 0, bottom: innerHeight };
  const bar = pane ? null : document.querySelector(".bar"), nav = pane ? null : document.getElementById("nav");
  let { top, bottom } = r;
  if (bar && getComputedStyle(bar).position === "sticky") top += bar.offsetHeight;
  if (nav && getComputedStyle(nav).position === "fixed") bottom = nav.getBoundingClientRect().top;
  return { box, top, bottom };
}
const share = (r, f, upto = Infinity) => {
  const h = Math.min(r.height, upto) || 1;
  return Math.max(0, Math.min(f.bottom, r.top + h) - Math.max(f.top, r.top)) / h;
};

/** Scroll `box` to `to`, quick at first and soft at the end; any touch, wheel or key stops it. */
function glide(box, to, done) {
  stop?.();
  const from = box.scrollTop, way = Math.max(0, Math.min(box.scrollHeight - box.clientHeight, to)) - from;
  if (Math.abs(way) < 2) { done?.(true); return; }
  const ms = Math.min(MS_MAX, MS_MIN + Math.abs(way) * 0.25), t0 = performance.now(), ac = new AbortController();
  let id = 0;
  const end = (whole) => { if (stop !== halt) return; stop = null; cancelAnimationFrame(id); ac.abort(); done?.(whole); };
  const halt = () => end(false);
  stop = halt;
  for (const type of ["touchstart", "pointerdown", "wheel", "keydown"]) addEventListener(type, halt, { capture: true, passive: true, signal: ac.signal });
  const step = () => {
    const k = Math.min(1, (performance.now() - t0) / ms);
    box.scrollTop = from + way * (1 - (1 - k) ** 3.2);
    if (k < 1) id = requestAnimationFrame(step); else end(true);
  };
  id = requestAnimationFrame(step);
}

/** The changed part takes on a tint that fades. */
function light(el) {
  el.classList.remove("lit");
  void el.offsetWidth;
  el.classList.add("lit");
  clearTimeout(el._lit);
  el._lit = setTimeout(() => el.classList.remove("lit"), LIT + 60);
}

function dropPill() {
  const p = pill;
  pill = null;
  if (!p) return;
  p.off();
  p.el.classList.remove("on");
  setTimeout(() => p.el.remove(), 220);
}
/** The small button at the bottom. `gone()` says when the reader needs it no longer (asked on every scroll). */
function putPill(host, text, { onTap, gone, box, signal, up }) {
  if (pill?.key === text && pill.el.isConnected && pill.host === host) return;
  const same = pill?.el.isConnected && pill.host === host && pill.kind === "ask" && !up ? pill.el : null;
  if (same) { pill.off(); pill = null; } else dropPill();
  const el = same || document.createElement("button");
  if (!same) { el.type = "button"; el.className = "rev-pill"; el.setAttribute("aria-live", "polite"); host.append(el); void el.offsetWidth; }
  el.textContent = text;
  el.dataset.up = up ? "1" : "";
  const ac = new AbortController();
  const timer = setTimeout(dropPill, STAY);
  pill = { el, host, kind: up ? "back" : "ask", key: text, off: () => { clearTimeout(timer); ac.abort(); } };
  el.addEventListener("click", () => { dropPill(); onTap(); }, { signal: ac.signal });
  const target = box === document.scrollingElement ? document : box;
  let asked = 0;
  target.addEventListener("scroll", () => { asked ||= requestAnimationFrame(() => { asked = 0; if (pill?.el === el && !stop && gone()) dropPill(); }); }, { passive: true, signal: ac.signal });
  signal?.addEventListener("abort", dropPill, { signal: ac.signal });
  el.classList.add("on");
}

/**
 * Bring the reader to `el`, which a choice has just changed.
 *   from    the place of the choice (a chart, a list). If both fit the screen, `el` is brought in just far enough
 *           for both to be seen, so that the next choice is at hand; else its top goes to the top of the box
 *   back    the words of the way back, "Back to chart"
 *   ask     words such as "2 selected, see chart": where several choices in a row are normal. Then nothing
 *           moves by itself; a small button with these words does it on a tap
 *   signal  of the view
 */
export function reveal(el, { from = null, back = "Back to chart", ask = "", signal } = {}) {
  if (!el?.isConnected || signal?.aborted || performance.now() - chose > 1000) return;
  const f = frameOf(el), r = el.getBoundingClientRect();
  if (share(r, f, HEAD) >= SEEN) { if (pill?.kind === "ask") dropPill(); return; }
  const host = inPanel(el) ? document.getElementById("pane") : document.body;
  const go = () => travel(el, { from, back, signal, host });
  if (!ask) return go();
  putPill(host, ask, { onTap: go, box: f.box, signal, gone: () => share(el.getBoundingClientRect(), frameOf(el), HEAD) >= SEEN });
}

function travel(el, { from, back, signal, host }) {
  if (!el.isConnected) return;
  dropPill();
  if (still()) { // no movement: the part takes the focus, which the browser puts in sight at once
    if (!el.hasAttribute("tabindex")) el.tabIndex = -1;
    el.focus();
    return light(el);
  }
  const { box, top, bottom } = frameOf(el), r = el.getBoundingClientRect(), o = from?.getBoundingClientRect(), y0 = box.scrollTop;
  const head = r.top - top - AIR; // its top to the top
  const near = r.top > top ? r.bottom - bottom + AIR : head; // just into sight
  // both in view: the part whole, and at least half of the place of the choice
  const both = o && r.height + 2 * AIR < bottom - top && share({ top: o.top - near, height: o.height }, { top, bottom }) >= 0.5;
  glide(box, y0 + (both ? near : head), (whole) => {
    if (!el.isConnected) return;
    light(el);
    if (!whole || both) return;
    putPill(host, back, {
      box, signal, up: true,
      onTap: () => glide(box, y0),
      gone: () => Math.abs(box.scrollTop - y0) < 120,
    });
  });
}
