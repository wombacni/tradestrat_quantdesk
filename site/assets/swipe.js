// Sideways between boards, in the order of the navigation and without wrap-around. The finger drags the board
// with its neighbour coming in; a tap on the navigation slides the same way. A board away from the middle is a
// little smaller and dimmer, and the mark in the navigation runs along with the finger. How it moves, stops and
// is caught again is the pager of gesture.js; this file says what the pages are and which fingers count.
//
// Who owns a gesture: on a board page a sideways finger belongs to the page, also on tiles and their drawings
// (they have no crosshair). Kept by the element: a slider or text field, a box that can still scroll that way,
// and a chart with a crosshair (`.chart`; those live in full views, whose tabs have swipe-tabs.js). All listeners
// are passive; `touch-action: pan-y` (style.css) lets the browser scroll up and down without waiting for script.
import { wrapOf, peekBoard, warmBoard, currentBoard, boardScroll, onBoardShow, setBoardSlide } from "./router.js";
import { EDGE, direction, pager, perFrame, quiet, scrollable, still, tracker, turn } from "./gesture.js";

const DEPTH = 0.06; // how much smaller a board is when it is a whole screen away
const FADE = 0.5; // and how much dimmer
const WARM_AFTER = 700; // ms after the start before the other boards are drawn in the background
const OWN = "input, select, textarea, [contenteditable], [role=slider], .chart";

let g = null; // the running gesture
let swallow = 0; // until when a click that a swipe left behind is ignored
let mine = false; // the board is being changed by a swipe
let mid = 0, wide = 0; // middle of the screen within the boards' column, and the width: measured when a finger sets out

const links = () => [...document.querySelectorAll("#nav a")];
const order = (id) => links().findIndex((a) => a.dataset.board === id);
const beside = (side) => links()[order(currentBoard()) + side]?.dataset.board || null;

/** How a board looks `x` px from its place: moved, and smaller and dimmer the further away it is (`y`: how far it is
    moved down). */
const pose = (x, y = 0) => {
  const d = Math.min(1, Math.abs(x) / wide);
  return { transform: `translate3d(${x}px, ${y}px, 0) scale(${1 - DEPTH * d})`, opacity: String(1 - FADE * d) };
};
/** Out of the page but laid out, so that a swipe finds it ready (style.css, .b-park). */
function park(el) {
  el.classList.remove("b-side");
  el.classList.add("b-park");
  setTimeout(() => { if (el.classList.contains("b-park")) el.classList.add("b-rest"); }, 2000); // its drawings come first
}
/** Beside the one in the page, seen. */
function show(el) {
  el.hidden = false;
  el.classList.remove("b-park", "b-rest", "b-warm");
  el.classList.add("b-side");
}
const mark = () => document.querySelector("#nav i");
const html = document.documentElement;

const boards = pager({
  width: () => wide,
  pose,
  fixed: (y) => ({ transformOrigin: `50% ${mid - y}px` }), // it shrinks towards the middle of the screen
  can: (side) => !!beside(side),
  current: () => wrapOf(currentBoard()),
  peek(side) {
    const id = beside(side), el = peekBoard(id); // drawn once, when first wanted, and kept
    show(el);
    return { el, y: g?.top == null ? scrollY - boardScroll(id) : g.top - boardScroll(id) };
  },
  unpeek: park,
  commit(side) {
    const from = currentBoard(), old = wrapOf(from), next = wrapOf(beside(side)), top = scrollY;
    old.classList.add("b-side"); // the router leaves such a board standing
    next.classList.remove("b-side");
    mine = true;
    links()[order(from) + side].click(); // address, history and the active item follow as on a tap
    mine = false;
    if (currentBoard() === from) { show(next); old.classList.remove("b-side"); return null; }
    aim();
    return { el: old, y: scrollY - top };
  },
  // the mark of the navigation, and the names in it, which move against it and so stand still (style.css, .nav i)
  extra() {
    const n = links().length, at = order(currentBoard()), place = (x) => Math.max(0, Math.min(n - 1, at - x / wide));
    return [
      { el: mark(), pose: (x) => ({ transform: `translateX(${place(x) * 100}%)` }) },
      { el: mark().firstElementChild, pose: (x) => ({ transform: `translateX(${(place(x) * -100) / n}%)` }) },
    ];
  },
  settled() {
    mark().style.transform = mark().firstElementChild.style.transform = "";
    mark().getBoundingClientRect(); // taken over without a transition, which comes back with the next line
    html.classList.remove("sliding");
  },
});
/** The measures a slide needs, taken before it begins. */
function aim() {
  wide = innerWidth;
  mid = innerHeight / 2 - document.getElementById("boards").getBoundingClientRect().top;
}

/** The router has changed the board after a tap on the navigation: slide from the old one to the new one. */
function slide(from, to, oldY) {
  if (mine) return;
  const old = wrapOf(from), next = wrapOf(to);
  if (still() || !old || !next?.animate) return;
  aim();
  html.classList.add("sliding");
  show(old);
  boards.arrive(order(to) > order(from) ? 1 : -1, { el: old, y: scrollY - oldY });
}

/** Draw the other boards in the background, nearest first, and keep them laid out, so that a swipe never brings in
    an empty page that fills a moment later, and never waits for one. One at a time, in idle moments. */
function warm() {
  if (navigator.connection?.saveData) return;
  const idle = (fn) => (window.requestIdleCallback ? requestIdleCallback(fn, { timeout: 1500 }) : setTimeout(fn, 200));
  const step = () => {
    if (!quiet() || boards.busy) return void setTimeout(step, 400);
    const here = order(currentBoard());
    const id = links().map((a) => a.dataset.board).filter((x) => x !== currentBoard() && !wrapOf(x)?.dataset.drawn)
      .sort((a, b) => Math.abs(order(a) - here) - Math.abs(order(b) - here))[0];
    if (!id) return;
    warmBoard(id).catch(() => {}).then(() => {
      const el = wrapOf(id);
      if (el && id !== currentBoard() && !el.classList.contains("b-side")) { park(el); el.hidden = false; }
      idle(step);
    });
  };
  setTimeout(() => idle(step), WARM_AFTER);
}

const drag = perFrame((x) => boards.drag(x));

export function initSwipe() {
  const app = document.getElementById("app");
  setBoardSlide(slide);
  onBoardShow(() => { if (!mine) boards.finish(); });
  warm();
  const back = () => { drag.flush(); boards.release(0, 0); };

  // on the document: a board shorter than the screen still swipes below its end
  document.addEventListener("touchstart", (e) => {
    if (g) { if (g.across || g.held) back(); g = null; return; } // a second finger
    swallow = 0;
    const el = e.target, t = e.touches[0];
    if (e.touches.length !== 1 || app.inert || !(app.contains(el) || el === document.body || el === html)) return;
    if (!getSelection()?.isCollapsed || el.closest(OWN) || t.clientX < EDGE || t.clientX > innerWidth - EDGE) return;
    const held = boards.grab(); // a slide still on its way stops under the finger
    aim();
    g = { id: t.identifier, x0: t.clientX, y0: t.clientY, base: 0, top: scrollY, can: held ? {} : scrollable(el), board: currentBoard(), held, across: false, way: tracker() };
    g.way.add(e.timeStamp, t.clientX);
  }, { passive: true });

  document.addEventListener("touchmove", (e) => {
    if (!g) return;
    const t = [...e.touches].find((x) => x.identifier === g.id);
    if (!t || e.touches.length > 1 || app.inert || currentBoard() !== g.board) { back(); g = null; return; }
    if (!g.across) {
      const dx = t.clientX - g.x0, way = direction(dx, t.clientY - g.y0);
      if (way === "?") return;
      // up or down, a page already scrolling, or a box that takes it: not ours
      if (way !== "x" || Math.abs(scrollY - g.top) > 2 || (dx < 0 ? g.can.right : g.can.left)) { if (g.held) back(); g = null; return; }
      g.across = true;
      g.x0 = t.clientX; // from here on one to one
      g.base = boards.x;
      if (!still()) { html.classList.add("sliding"); boards.start(); }
    }
    g.way.add(e.timeStamp, t.clientX);
    if (!still()) drag(g.base + t.clientX - g.x0); // else nothing follows the finger; the switch comes on release
  }, { passive: true });

  document.addEventListener("touchend", (e) => {
    const t = g && [...e.changedTouches].find((x) => x.identifier === g.id);
    if (!t) return;
    if (g.across) {
      swallow = e.timeStamp + 400;
      const v = g.way.speed(e.timeStamp);
      if (still()) {
        const side = turn(t.clientX - g.x0, v, innerWidth);
        if (side && beside(side)) { mine = true; links()[order(g.board) + side].click(); mine = false; }
      } else { drag.flush(); boards.release(v); }
    } else if (g.held) { swallow = e.timeStamp + 400; back(); } // a tap that only stopped the slide
    g = null;
  }, { passive: true });
  document.addEventListener("touchcancel", () => { if (g && (g.across || g.held)) back(); g = null; }, { passive: true });

  // a swipe that began on a tile must not open it as well
  document.addEventListener("click", (e) => {
    if (e.isTrusted && e.timeStamp < swallow) { e.preventDefault(); e.stopPropagation(); }
  }, true);
}
