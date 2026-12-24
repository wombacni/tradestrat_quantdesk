// Sideways between boards, in the order of the navigation and without wrap-around. The finger drags the board
// with its neighbour coming in; a tap on the navigation slides the same way. A board away from the middle is a
// little smaller and dimmer, and the mark in the navigation runs along with the finger. Only transform and
// opacity move.
//
// Who owns a gesture: on a board page a sideways finger belongs to the page, also on tiles and their drawings
// (they have no crosshair). Kept by the element: a slider or text field, a box that can still scroll that way,
// and a chart with a crosshair (`.chart`; those live in full views, which never swipe). The direction is fixed
// within the first pixels. All listeners are passive; `touch-action: pan-y` (style.css) lets the browser
// scroll up and down without waiting for script.
import { wrapOf, peekBoard, warmBoard, currentBoard, boardScroll, onBoardShow, setBoardSlide } from "./router.js";
import { calm } from "./util.js";

const LOCK = 8; // px before the direction is decided
const LEAN = 1.2; // times more across than up or down, to be a swipe
const SHARE = 0.22; // of the screen width: a drag this far changes the board
const FLICK = 0.3; // px per ms: a quick flick changes it too,
const FLICK_MIN = 24; // from this far
const RESIST = 0.3; // at the first and last board
const EDGE = 20; // px at either side left to the browser's own back and forward
const MS_MIN = 240, MS_MAX = 420, MS_TAP = 360; // a slide lasts as long as its way and the finger's speed ask for
const EASE = "cubic-bezier(.22,.9,.28,1)"; // fast off the finger, a long soft landing
const DEPTH = 0.06; // how much smaller a board is when it is a whole screen away
const FADE = 0.5; // and how much dimmer
const WARM_AFTER = 700; // ms after the start before the other boards are drawn in the background
const OWN = "input, select, textarea, [contenteditable], [role=slider], .chart";

let g = null; // the running gesture
let settle = null; // ends the running animation at once
let carried = 0; // how far the finger had already brought the board when it let go
let speedOut = 0; // and how fast it was, px per ms
let swallow = 0; // until when a click that a swipe left behind is ignored

const links = () => [...document.querySelectorAll("#nav a")];
const order = (id) => links().findIndex((a) => a.dataset.board === id);

/** Which way the elements around `el` can still scroll sideways. */
function scrollable(el) {
  let left = false, right = false;
  for (let n = el; n && n !== document.body; n = n.parentElement) {
    if (n.scrollWidth <= n.clientWidth + 1 || !/auto|scroll/.test(getComputedStyle(n).overflowX)) continue;
    left ||= n.scrollLeft > 1;
    right ||= n.scrollLeft + n.clientWidth < n.scrollWidth - 1;
  }
  return { left, right };
}

/** How a board looks `x` px from the middle: moved, and smaller and dimmer the further away it is. */
const pose = (x, y = 0) => {
  const d = Math.min(1, Math.abs(x) / innerWidth);
  return { transform: `translate3d(${x}px, ${y}px, 0) scale(${1 - DEPTH * d})`, opacity: String(1 - FADE * d) };
};
/** Put a board there. It shrinks towards the middle of the screen, wherever the page is scrolled (`y`: how far
    the board itself is moved down). */
function put(el, x, y = 0) {
  const p = pose(x, y);
  el.style.willChange = "transform, opacity";
  el.style.transformOrigin = `50% ${innerHeight / 2 - document.getElementById("boards").getBoundingClientRect().top - y}px`;
  el.style.transform = p.transform;
  el.style.opacity = p.opacity;
}
/** The mark in the navigation: follows the finger (`at`: position in boards, may lie between two), or goes back
    to the router's own sliding. */
function mark(at) {
  const nav = document.getElementById("nav");
  nav.classList.toggle("drag", at != null);
  if (at != null) nav.style.setProperty("--at", Math.max(0, Math.min(links().length - 1, at)));
}
/** A board beside the one in the page: taken out of the flow. */
function beside(el, x, y) {
  el.classList.add("b-side");
  put(el, x, y);
}
/** How long a slide over `px` takes when the finger left at `speed` px per ms. */
const lasting = (px, speed) => Math.round(Math.min(MS_MAX, Math.max(MS_MIN, speed > 0.2 ? (px / speed) * 2.2 : MS_TAP * (0.55 + 0.45 * Math.min(1, px / innerWidth)))));
/** Back to an ordinary board; `hide` puts it away. */
function rest(el, hide) {
  if (!el) return;
  el.classList.remove("b-side");
  el.style.transform = el.style.opacity = el.style.transformOrigin = el.style.willChange = "";
  if (hide) el.hidden = true;
}

/** Moves each part from one place to another, then runs `done`; a new gesture or board ends it early. */
function move(parts, done, ms) {
  const running = parts.map(({ el, from, to, y = 0 }) => el.animate([pose(from, y), pose(to, y)], { duration: ms, easing: EASE, fill: "both" }));
  let timer = 0;
  const end = () => {
    if (settle !== end) return;
    settle = null;
    clearTimeout(timer);
    running.forEach((a) => a.cancel());
    done();
  };
  settle = end;
  running[0].onfinish = end;
  timer = setTimeout(end, ms + 150); // a page in the background never reports the end
}

/** The router has changed the board after a tap on the navigation: slide from the old one to the new one. */
function slide(from, to, oldY) {
  const start = carried, speed = speedOut;
  carried = 0;
  speedOut = 0;
  const old = wrapOf(from), next = wrapOf(to);
  if (calm() || !old || !next || !next.animate) return;
  const w = innerWidth, side = order(to) > order(from) ? 1 : -1, y = scrollY - oldY;
  old.hidden = false;
  beside(old, start, y);
  put(next, start + side * w);
  move([{ el: old, from: start, to: -side * w, y }, { el: next, from: start + side * w, to: 0 }], () => {
    rest(old, true);
    rest(next, false);
  }, lasting(w - Math.abs(start), speed));
}

/** Where the board stands for a finger `dx` from where it began, with the neighbour on that side. */
function drag(dx) {
  const side = dx < 0 ? 1 : -1; // a finger moving left brings in what lies to the right
  const id = links()[order(g.board) + side]?.dataset.board || null;
  const x = id ? dx : dx * RESIST;
  if (id !== g.next) {
    if (g.next) rest(wrapOf(g.next), true);
    g.next = id;
    if (id) peekBoard(id); // drawn once, when first wanted, and kept
  }
  g.x = x;
  g.side = side;
  put(wrapOf(g.board), x);
  mark(order(g.board) - x / innerWidth);
  if (id) beside(wrapOf(id), x + side * innerWidth, scrollY - boardScroll(id));
}

/** Put the boards of an unfinished drag back, at once. */
function drop() {
  mark(null);
  if (!g?.across || !g.moved) return;
  rest(wrapOf(g.board), false);
  if (g.next) rest(wrapOf(g.next), true);
}

function springBack() {
  if (g) { mark(null); document.getElementById("nav").style.setProperty("--at", Math.max(0, order(currentBoard()))); }
  if (!g?.across || !g.moved) return;
  const cur = wrapOf(g.board), next = g.next && wrapOf(g.next), y = next ? scrollY - boardScroll(g.next) : 0;
  const parts = [{ el: cur, from: g.x, to: 0 }];
  if (next) parts.push({ el: next, from: g.x + g.side * innerWidth, to: g.side * innerWidth, y });
  move(parts, () => {
    rest(cur, false);
    rest(next, true);
  }, lasting(Math.abs(g.x) * 2, 0));
}

function release(e, t) {
  const dx = t.clientX - g.x0, sign = Math.sign(dx);
  const recent = g.trail.filter(([time]) => e.timeStamp - time <= 100);
  const speed = recent.length ? ((t.clientX - recent[0][1]) / Math.max(1, e.timeStamp - recent[0][0])) * sign : 0;
  const far = Math.abs(dx) >= innerWidth * SHARE || (speed >= FLICK && Math.abs(dx) >= FLICK_MIN);
  const link = links()[order(g.board) + (dx < 0 ? 1 : -1)];
  if (!link || !far || speed <= -FLICK) return springBack(); // flicked back: stay
  const x = g.moved ? g.x : 0;
  drop();
  carried = x;
  speedOut = Math.max(0, speed);
  link.click(); // address, history and the active item follow as on a tap
  carried = 0;
  speedOut = 0;
}

/** Draw the other boards in the background, nearest first, so that a swipe never brings in an empty page that
    fills a moment later. One at a time, in idle moments, never during a gesture or a slide. */
function warm() {
  if (navigator.connection?.saveData) return;
  const idle = (fn) => (window.requestIdleCallback ? requestIdleCallback(fn, { timeout: 1500 }) : setTimeout(fn, 200));
  const step = () => {
    if (g || settle) return void setTimeout(step, 400);
    const here = order(currentBoard());
    const id = links().map((a) => a.dataset.board).filter((x) => x !== currentBoard() && !wrapOf(x)?.dataset.drawn)
      .sort((a, b) => Math.abs(order(a) - here) - Math.abs(order(b) - here))[0];
    if (!id) return;
    warmBoard(id).catch(() => {}).then(() => idle(step));
  };
  setTimeout(() => idle(step), WARM_AFTER);
}

export function initSwipe() {
  const app = document.getElementById("app");
  setBoardSlide(slide);
  onBoardShow(() => settle?.());
  warm();

  // on the document: a board shorter than the screen still swipes below its end
  document.addEventListener("touchstart", (e) => {
    if (g) { springBack(); g = null; return; } // a second finger
    swallow = 0;
    const el = e.target, t = e.touches[0];
    if (e.touches.length !== 1 || app.inert || !(app.contains(el) || el === document.body || el === document.documentElement)) return;
    if (!getSelection()?.isCollapsed || el.closest(OWN) || t.clientX < EDGE || t.clientX > innerWidth - EDGE) return;
    settle?.();
    g = { id: t.identifier, x0: t.clientX, y0: t.clientY, top: scrollY, can: scrollable(el), board: currentBoard(), next: null, across: false, moved: false, x: 0, side: 1, trail: [[e.timeStamp, t.clientX]] };
  }, { passive: true });

  document.addEventListener("touchmove", (e) => {
    if (!g) return;
    const t = [...e.touches].find((x) => x.identifier === g.id);
    if (!t || e.touches.length > 1 || app.inert || currentBoard() !== g.board) { springBack(); g = null; return; }
    const dx = t.clientX - g.x0, dy = t.clientY - g.y0;
    if (!g.across) {
      if (Math.hypot(dx, dy) < LOCK) return;
      // up or down, a page already scrolling, or a box that takes it: not ours
      if (Math.abs(dx) <= LEAN * Math.abs(dy) || Math.abs(scrollY - g.top) > 2 || (dx < 0 ? g.can.right : g.can.left)) { g = null; return; }
      g.across = true;
    }
    g.trail.push([e.timeStamp, t.clientX]);
    if (g.trail.length > 12) g.trail.shift();
    if (calm()) return; // nothing follows the finger; the switch comes on release
    g.moved = true;
    drag(dx);
  }, { passive: true });

  document.addEventListener("touchend", (e) => {
    const t = g && [...e.changedTouches].find((x) => x.identifier === g.id);
    if (!t) return;
    if (g.across) {
      swallow = e.timeStamp + 400;
      if (app.inert || currentBoard() !== g.board) drop();
      else release(e, t);
    }
    g = null;
  }, { passive: true });
  document.addEventListener("touchcancel", () => { springBack(); g = null; }, { passive: true });

  // a swipe that began on a tile must not open it as well
  document.addEventListener("click", (e) => {
    if (e.isTrusted && e.timeStamp < swallow) { e.preventDefault(); e.stopPropagation(); }
  }, true);
}
