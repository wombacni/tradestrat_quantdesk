// What every finger on the site has in common: which way it goes, how fast it was, the spring that carries on
// from there, the pull at an end, and the two things built from them: a pager (boards in swipe.js, tabs of a view
// in swipe-tabs.js) and a downward pull that closes (the panel in shell.js, the sheets in util.js).
//
// The rules: the finger moves things one to one from where its direction became clear; drawing happens once a
// frame; nothing is measured while the finger moves; only transform and opacity change. A release goes on with the
// finger's speed on a critically damped spring (it never swings past the end) and runs as a browser animation, so
// it stays smooth while the page is busy. Where it would come to rest decides, not only how far it was dragged.
// A new finger takes hold of what is still moving, where it is. Loads without a DOM; the arithmetic at the
// top is tested in Node (tests/test_site_gesture.py).

export const LOCK = 8; // px before a direction is decided
const LEAN = 1.2; // times more one way than the other, to be that way
export const EDGE = 20; // px at either side left to the browser's own back and forward
const RECENT = 80; // ms of the finger's path that make its speed
export const CARRY = 200; // ms at the release speed: that far on lies the point which decides
export const SHARE = 0.22; // of the width: beyond it the next page comes
const AHEAD = 16; // ms: the first picture of a flight that takes over is seen a frame later, so it starts from there
const RESPONSE = 0.36; // s, how quickly the spring answers

let hand = 0, handAt = -1e9; // fingers on the screen, and when the last one left it
if (typeof document !== "undefined") {
  const seen = (e) => { hand = e.touches.length; handAt = performance.now(); };
  for (const type of ["touchstart", "touchend", "touchcancel"]) document.addEventListener(type, seen, { passive: true, capture: true });
}
/** Nobody is touching the screen, nor has just let go: the moment for work ahead. */
export const quiet = () => !hand && performance.now() - handAt > 600;

export const still = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
/** "x", "y", "?" while it is too early, "" for a slant that is neither. */
export function direction(dx, dy) {
  const x = Math.abs(dx), y = Math.abs(dy);
  if (Math.hypot(x, y) < LOCK) return "?";
  return x > LEAN * y ? "x" : y > LEAN * x ? "y" : "";
}

/** The finger's way: add(time, position); speed(now) in px per ms over the last moments, 0 once it has rested. */
export function tracker() {
  const way = [];
  return {
    add(t, p) { way.push([t, p]); if (way.length > 24) way.shift(); },
    speed(now) {
      const last = way[way.length - 1];
      if (!last || now - last[0] > RECENT) return 0;
      const first = way.find(([t]) => last[0] - t <= RECENT);
      return last[0] > first[0] ? (last[1] - first[1]) / (last[0] - first[0]) : 0;
    },
  };
}

/** Beyond an end the way gets heavier the further it goes, and never reaches `size`. */
export const rubber = (d, size) => Math.sign(d) * size * (1 - 1 / ((Math.abs(d) * 0.55) / size + 1));

/** Does a page `x` px off its place (`v` px per ms) give way to its neighbour? -1, 0 or 1: the side that comes. */
export function turn(x, v, w, share = SHARE) {
  const rest = x + v * CARRY;
  return Math.abs(rest) >= w * share && Math.sign(rest) === Math.sign(x || v) ? (rest < 0 ? 1 : -1) : 0;
}

/** A critically damped spring from `from` to `to`, leaving at `v` px per ms. at(ms) gives place and speed. */
export function spring(from, to, v = 0, response = RESPONSE) {
  const w = (2 * Math.PI) / (response * 1000), a = from - to;
  if (a && Math.sign(v) === -Math.sign(a)) v = Math.sign(v) * Math.min(Math.abs(v), w * Math.abs(a)); // faster would swing past
  const b = v + w * a;
  const at = (t) => { const e = Math.exp(-w * t); return { x: to + (a + b * t) * e, v: (b - w * (a + b * t)) * e }; };
  let ms = 80;
  while (ms < 1200 && (Math.abs(at(ms).x - to) > 0.5 || Math.abs(at(ms).v) > 0.02)) ms += 16;
  return { at, ms, to };
}

/** Which way the boxes around `el` can still scroll sideways, up to `stop`. */
export function scrollable(el, stop = document.body) {
  let left = false, right = false;
  for (let n = el; n && n !== stop; n = n.parentElement) {
    if (n.scrollWidth <= n.clientWidth + 1 || !/auto|scroll/.test(getComputedStyle(n).overflowX)) continue;
    left ||= n.scrollLeft > 1;
    right ||= n.scrollLeft + n.clientWidth < n.scrollWidth - 1;
  }
  return { left, right };
}

/** Runs fn at most once a frame with the latest arguments; flush() runs a waiting one now, drop() forgets it. */
export function perFrame(fn) {
  let id = 0, args = null;
  const run = () => { id = 0; const a = args; args = null; if (a) fn(...a); };
  const go = (...a) => { args = a; id ||= requestAnimationFrame(run); };
  go.flush = () => { if (id) cancelAnimationFrame(id); run(); };
  go.drop = () => { if (id) cancelAnimationFrame(id); id = 0; args = null; };
  return go;
}

/**
 * Carries `parts` along a spring as browser animations: [{ el, pose(x) }], pose gives the keyframe at x.
 * now(t) is where it is at the moment `t` of performance.now(): calculated from its start, for the browser's own
 * reading stands still during a task while the picture moves on. stop() ends it without calling `done`. `since` is the
 * moment the spring began: with the one given to now() a new flight takes over from an old one without a jump, however
 * long the work between them and the first picture take.
 */
export function fly(parts, s, done, since = null) {
  const n = Math.max(2, Math.ceil(s.ms / 16));
  const xs = Array.from({ length: n + 1 }, (_, k) => (k === n ? s.to : s.at((k / n) * s.ms).x));
  const runs = parts.map(({ el, pose }) => el.animate(xs.map(pose), { duration: s.ms, easing: "linear", fill: "both" }));
  if (since != null) runs.forEach((a) => { a.startTime = since; });
  let over = false, timer = 0;
  const stop = () => { if (over) return false; over = true; clearTimeout(timer); runs.forEach((a) => a.cancel()); return true; };
  const end = () => { if (stop()) done?.(); };
  runs[0].onfinish = end;
  timer = setTimeout(end, s.ms + 200); // a page in the background never reports the end
  return { now: (t = performance.now()) => s.at(Math.max(0, Math.min(s.ms, runs[0].startTime == null ? 0 : t - runs[0].startTime))), stop, end };
}

const wear = (el, pose) => Object.assign(el.style, pose);
const bare = (el) => { el.style.transform = el.style.opacity = el.style.willChange = el.style.transformOrigin = ""; };

/**
 * Pages side by side, one of them current; it knows nothing of boards or tabs. `h` says what they are:
 *   width()            of a page
 *   pose(x, y)         the look of a page x px off its place, y px down
 *   fixed(y)           optional: styles that stay the same while it moves (a transform-origin)
 *   can(side)          is there a page on that side (-1 left, 1 right)
 *   current()          the element of the current page
 *   peek(side)         { el, y } of the neighbour if it is ready to be seen, made visible; else null
 *   unpeek(el)         puts it away again
 *   leave()            optional: the element that moves out, when the current one is about to be drawn anew
 *   commit(side)       makes the neighbour current; returns { el, y } of the old page, still visible, or null
 *   extra()            optional: further parts moving along (the mark of a bar): [{ el, pose(x) }]
 *   settled()          everything at rest
 */
export function pager(h) {
  let r = null; // { w, x, cur, side, by, anim, goal, due }

  const parts = () => [
    { el: r.cur, pose: (x) => h.pose(x, 0) },
    ...(r.by ? [{ el: r.by.el, pose: (x) => h.pose(x + r.side * r.w, r.by.y || 0) }] : []),
    ...(h.extra?.() || []),
  ];
  const lift = (el, y = 0) => wear(el, { willChange: "transform, opacity", ...h.fixed?.(y) });
  const paint = () => parts().forEach(({ el, pose }) => wear(el, pose(r.x)));
  function putBy(side) {
    if (r.by) { bare(r.by.el); h.unpeek(r.by.el); }
    r.side = side;
    r.by = side && h.can(side) ? h.peek(side) : null;
    if (r.by) lift(r.by.el, r.by.y);
  }
  function rest() {
    const { cur, by, anim } = r;
    anim?.stop();
    clearTimeout(r.due?.timer);
    bare(cur);
    if (by) { bare(by.el); h.unpeek(by.el); }
    r = null;
    h.settled?.();
  }
  function run(to, v, since) {
    r.goal = to;
    r.anim?.stop();
    r.anim = fly(parts(), spring(r.x, to, v), () => { r.anim = null; if (r.due) commit(); else rest(); }, since);
  }
  /** The switch itself, two frames after the release: the pages are already on their way when the page works. */
  function commit() {
    const { side, at } = r.due;
    clearTimeout(r.due.timer);
    r.due = null;
    const { anim, goal } = r;
    r.anim = null;
    bare(r.cur);
    if (r.by) bare(r.by.el);
    const old = h.commit(side);
    if (!r) { anim?.stop(); return; } // the page has gone
    const t = performance.now() + AHEAD, s = anim?.now(t) || { x: goal, v: 0 };
    anim?.stop();
    r.cur = h.current();
    if (!r.cur) { r = null; h.settled?.(); return; }
    r.x = s.x + side * r.w;
    r.side = -side;
    r.by = old;
    lift(r.cur);
    if (old) lift(old.el, old.y);
    if (at) run(0, s.v, t);
  }
  return {
    get busy() { return !!r; },
    /** Take hold: of pages at rest, or of moving ones where they are. */
    grab() {
      if (!r) return false;
      if (r.due) { r.due.at = false; commit(); if (!r) return false; }
      else if (r.anim) { r.x = r.anim.now().x; r.anim.stop(); r.anim = null; }
      paint();
      r.held = true;
      return true;
    },
    start() {
      if (r) return;
      r = { w: h.width(), x: 0, cur: h.current(), side: 0, by: null, anim: null, goal: 0, due: null, held: false };
      lift(r.cur);
    },
    get x() { return r?.x || 0; },
    /** The page's place under the finger; past an end it gives way less and less. */
    drag(x) {
      if (!r) return;
      const side = x < 0 ? 1 : x > 0 ? -1 : r.side;
      if (side !== r.side) putBy(side);
      r.x = side && !h.can(side) ? rubber(x, r.w) : Math.max(-r.w, Math.min(r.w, x));
      paint();
    },
    /** Let go at `v`. `side` forces the page of that side (a flick that moved nothing). */
    release(v = 0, side = turn(r?.x || 0, v, r?.w || 1, r?.held ? 0.5 : SHARE)) {
      if (!r) return;
      if (!side || !h.can(side)) return run(0, h.can(r.side) ? v : v * 0.3); // at an end the finger was faster than the page
      if (side !== r.side || !r.by) putBy(side);
      if (!r.by && h.leave) { bare(r.cur); r.cur = h.leave() || r.cur; lift(r.cur); }
      r.held = false;
      run(-side * r.w, v);
      const due = { side, at: true, timer: 0 };
      r.due = due;
      const go = () => { if (r?.due === due) commit(); };
      requestAnimationFrame(() => setTimeout(go));
      due.timer = setTimeout(go, 120);
    },
    /** The current page has changed by other means: bring it in from `side` of the old one, `old` = { el, y }. */
    arrive(side, old) {
      if (r) rest();
      this.start();
      r.x = side * r.w;
      r.side = -side;
      r.by = old;
      if (old) lift(old.el, old.y);
      paint();
      run(0, 0);
    },
    /** Everything in its place now. */
    finish() {
      if (!r) return;
      if (r.due) { r.due.at = false; commit(); }
      if (r) rest();
    },
  };
}

/** The vertical boxes around `from` inside `el`: { top: none is scrolled down, any: there is one, wide: a sideways one }. */
function boxes(from, el) {
  const out = { top: true, any: false, wide: false };
  for (let n = from; n && n !== el.parentElement; n = n.parentElement) {
    const tall = n.scrollHeight > n.clientHeight + 1, wide = n.scrollWidth > n.clientWidth + 1;
    if (!tall && !wide) continue;
    const s = getComputedStyle(n);
    if (tall && /auto|scroll/.test(s.overflowY)) { out.any = true; out.top &&= n.scrollTop <= 0; }
    if (wide && /auto|scroll/.test(s.overflowX)) out.wide = true;
  }
  return out;
}

/**
 * Pull `el` down to close it, from anywhere on it: a downward finger takes it when nothing under the finger is
 * scrolled down. Also keeps the page behind still (iOS scrolls it through a fixed layer otherwise). `h`:
 *   on(e)              may this finger pull? Without it only the page behind is held
 *   hold()             optional: it is still on its way back: stop there and say how far down it is, else null
 *   start(x, y)        the pull begins under the finger at x, y
 *   move(d)            d px down, once a frame
 *   release(d, v)      let go at v px per ms; d 0 after a finger that only stopped it
 * touchmove is not passive, but the default is prevented only for a pull and where nothing could scroll.
 */
export function pullDown(el, h) {
  const OWN = 'input, select, textarea, [contenteditable], [role=slider], [data-no-swipe]';
  let p = null, eat = 0;
  const move = perFrame((d) => h.move(d));
  const end = (d, v) => { move.flush(); h.release(d, v); };
  el.addEventListener("touchstart", (e) => {
    if (p) { if (p.mode === "pull") end(p.d, 0); else if (p.base) h.release(0, 0); p = null; return; }
    const t = e.touches[0];
    if (e.touches.length !== 1) return;
    const own = !!e.target.closest?.(OWN), can = !own && !!h.on?.(e) && !!getSelection()?.isCollapsed;
    const base = (can && h.hold?.()) || 0;
    p = { id: t.identifier, x: t.clientX, y: t.clientY, base, d: base, mode: "", own, can, box: boxes(e.target, el), way: tracker(), target: e.target };
    p.way.add(e.timeStamp, t.clientY);
  }, { passive: true });
  el.addEventListener("touchmove", (e) => {
    const t = p && [...e.touches].find((x) => x.identifier === p.id);
    if (!t || e.touches.length > 1) return;
    const dx = t.clientX - p.x, dy = t.clientY - p.y;
    p.way.add(e.timeStamp, t.clientY);
    if (!p.mode) {
      const way = direction(dx, dy), pull = p.can && (p.base || (p.box.top && dy > 0));
      if (way === "?") {
        // iOS decides on the first move: at the top nothing can scroll down, so this one is ours to stop
        if (pull && Math.abs(dy) >= Math.abs(dx) && e.cancelable) e.preventDefault();
        return;
      }
      if (way === "y" && pull && e.cancelable) {
        p.mode = "pull";
        p.y = t.clientY; // from here on one to one
        // a crosshair that the finger has just raised goes again
        const chart = p.target.closest?.(".chart");
        for (const type of ["pointercancel", "touchcancel"]) chart?.dispatchEvent(new Event(type));
        h.start?.(t.clientX, t.clientY);
      } else p.mode = p.own ? "own" : (way === "x" || (!way && Math.abs(dx) > Math.abs(dy)) ? p.box.wide : p.box.any) ? "scroll" : "still";
    }
    if (p.mode === "pull") {
      p.d = Math.max(0, p.base + t.clientY - p.y);
      move(p.d);
    }
    if ((p.mode === "pull" || p.mode === "still") && e.cancelable) e.preventDefault();
  }, { passive: false });
  const lift = (e) => {
    if (!p || (e.type === "touchend" && ![...e.changedTouches].some((x) => x.identifier === p.id))) return;
    const { mode, d, base, way } = p;
    p = null;
    if (mode === "pull") { eat = e.timeStamp + 400; end(d, e.type === "touchend" ? way.speed(e.timeStamp) : 0); }
    else if (base) { eat = e.timeStamp + 400; h.release(0, 0); }
  };
  el.addEventListener("touchend", lift, { passive: true });
  el.addEventListener("touchcancel", lift, { passive: true });
  // what lay under the finger is not pressed by a pull
  addEventListener("click", (e) => { if (e.isTrusted && e.timeStamp < eat) { e.preventDefault(); e.stopImmediatePropagation(); } }, true);
}
/** Does a pull of `d` px, let go at `v`, close something `size` px tall? */
export const shuts = (d, v, size) => d > 0 && v > -0.2 && d + v * CARRY > size * 0.16;
