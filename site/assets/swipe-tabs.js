// Sideways between the tabs of a full view. swipeTabs(el, { signal, deck }): `el` holds one tab bar, a `.seg`,
// `.pills` or a bar of the view's own, marked `data-swipe-tabs`; what it switches is the element marked
// `data-swipe-body`, or else the element after the bar. The finger drags that content, and on release the
// neighbour's button is pressed as by a tap, so address, history and state follow. How it moves, stops and is
// caught again is the pager of gesture.js, the same as between boards.
//
// A view that keeps its tabs in a tabDeck() has the neighbour ready: it comes in under the finger. For any other
// view the neighbour is drawn after the release, and slides in while a still copy of the old tab slides out.
//
// Who owns a gesture is as between boards (swipe.js): the direction is fixed within the first pixels, 20 px at
// either screen edge are the browser's, a slider, a field or a box that can still scroll that way keeps it, and
// up and down is the page's. On a chart with a crosshair (`.chart`) a finger that moves off at once changes the
// tab like everywhere else; one that rests for a moment first reads the chart, as in the apps people know. Where
// there is no tab on that side the chart keeps the finger. `data-no-swipe` on an element keeps its own.
// A bar inside the content of another (the live build of a strategy) comes first and hands on at its ends.
// Only for full views: they lie over an inert #app, so the swipe between boards never sees these fingers.
import { EDGE, direction, pager, perFrame, quiet, scrollable, still, tracker, turn } from "./gesture.js";

const HOLD = 180; // ms a finger rests on a chart before it moves, to read the chart instead of changing the tab
const FADE = 0.6; // how much dimmer the content is when it is a whole screen away
const COPY_MAX = 6000; // elements: a larger tab is not copied, the new one then slides in alone
const OWN = "input, select, textarea, [contenteditable], [role=slider], [data-no-swipe]";
const SCROLLERS = ".scroll-x, .pills, .fade-x";

const entries = new Map(); // el -> { el, deck, ride }
let g = null; // the running gesture
let swallow = 0; // until when a click that a swipe left behind is ignored
let wired = false;

const ON = '[aria-pressed="true"], [aria-selected="true"], [aria-current]:not([aria-current="false"])';
const barOf = (el) => el.querySelector("[data-swipe-tabs]");
const tabsOf = (bar) => [...bar.querySelectorAll("button, a[href], [role=tab]")].filter((b) => !b.disabled && !b.hidden);
const at = (tabs) => tabs.findIndex((b) => b.matches(ON));
const paneOf = (el) => el.closest("#pbody") || document.scrollingElement;

/** What the bar switches. */
function bodyOf(el, bar) {
  const own = el.querySelector("[data-swipe-body]");
  if (own) return own;
  for (let n = bar; n && n !== el; n = n.parentElement) if (n.nextElementSibling) return n.nextElementSibling;
  return null;
}

// ------------------------------------------------------------------ the bar
/** The chosen tab in view on a bar that is wider than the screen. */
function center(bar, smooth) {
  const on = bar?.querySelector(ON);
  if (!on || bar.scrollWidth <= bar.clientWidth + 1) return;
  const a = on.getBoundingClientRect(), z = bar.getBoundingClientRect();
  bar.scrollTo({ left: bar.scrollLeft + a.left + a.width / 2 - z.left - z.width / 2, behavior: smooth && !still() ? "smooth" : "instant" });
}

/** The mark of the bar as an element of its own, for as long as it moves between two tabs. */
function makeMark(bar) {
  const tabs = tabsOf(bar), i = at(tabs);
  if (i < 0) return null;
  const face = (b) => (b.closest(".seg") && b.firstElementChild) || b;
  const z = bar.getBoundingClientRect(), f = face(tabs[i]).getBoundingClientRect(), look = getComputedStyle(face(tabs[i]));
  if (look.backgroundColor === "rgba(0, 0, 0, 0)" || !f.width) return null;
  const spots = tabs.map((b) => { const r = face(b).getBoundingClientRect(); return { x: r.left - z.left + bar.scrollLeft, w: r.width || 1 }; });
  const radius = Math.min(parseFloat(look.borderTopLeftRadius) || 0, f.height / 2);
  const el = document.createElement("i");
  el.className = "st-mark";
  el.setAttribute("aria-hidden", "true");
  Object.assign(el.style, { top: `${f.top - z.top}px`, width: `${f.width}px`, height: `${f.height}px`, background: look.backgroundColor });
  bar.classList.add("st-drag");
  bar.append(el);
  let shade = 0;
  return {
    el,
    /** Between tabs: 2.25 is a quarter of the way from the third to the fourth. */
    pose(p) {
      p = Math.max(0, Math.min(tabs.length - 1, p));
      const a = spots[Math.floor(p)], b = spots[Math.ceil(p)], k = p - Math.floor(p), sx = (a.w + (b.w - a.w) * k) / f.width;
      return { transform: `translateX(${a.x + (b.x - a.x) * k}px) scaleX(${sx})`, borderRadius: `${radius / sx}px / ${radius}px` };
    },
    /** The words change their colour as the mark passes under them. */
    ink(p) {
      const cur = at(tabs), far = p - cur, next = far ? cur + Math.sign(far) : -1, s = Math.min(1, Math.abs(far));
      tabs.forEach((b, k) => b.classList.toggle("st-next", k === next));
      if (s !== shade) bar.style.setProperty("--st-p", (shade = s).toFixed(3));
    },
    end() {
      el.remove();
      tabs.forEach((b) => b.classList.remove("st-next"));
      bar.classList.add("st-still"); // back to the buttons' own colours without their fade
      bar.classList.remove("st-drag", "st-go");
      bar.style.removeProperty("--st-p");
      requestAnimationFrame(() => requestAnimationFrame(() => bar.classList.remove("st-still")));
    },
  };
}

// ------------------------------------------------------------------ tabs kept drawn
/**
 * The tabs of a view, each drawn once into a box of its own and kept: the way to a neighbour is then free of work.
 * `keys` in the order of the bar; draw(box, key, signal) fills a box. show(key) puts one in the page, drop(...keys)
 * forgets drawn ones (all without keys) whose state has changed. Neighbours are drawn in idle moments.
 */
export function tabDeck(body, keys, draw, { signal } = {}) {
  const drawn = new Map(); // key -> { box, ctl }
  body.classList.add("st-deck");
  let cur = "", timer = 0;
  const idle = (fn) => (window.requestIdleCallback ? requestIdleCallback(fn, { timeout: 1200 }) : setTimeout(fn, 60));
  function make(key, parked) {
    const box = document.createElement("div"), ctl = new AbortController();
    box.className = "st-page";
    if (parked) box.classList.add("st-park");
    drawn.set(key, { box, ctl });
    body.append(box); // before it is drawn: charts measure their place
    draw(box, key, ctl.signal);
  }
  /** A waiting tab whose drawings are done takes no part in the page's work until it is wanted. */
  const settle = (box) => setTimeout(() => { if (box.classList.contains("st-park")) box.classList.add("st-rest"); }, 2000);
  function drop(...list) {
    for (const key of list.length ? list : [...drawn.keys()]) {
      const d = drawn.get(key);
      if (!d) continue;
      d.ctl.abort();
      d.box.remove();
      drawn.delete(key);
    }
  }
  function ahead() {
    clearTimeout(timer);
    if (navigator.connection?.saveData) return;
    timer = setTimeout(() => idle(() => {
      if (signal?.aborted || !body.isConnected) return;
      if (!quiet() || [...entries.values()].some((e) => e.pages?.busy)) return ahead();
      const i = keys.indexOf(cur), key = [keys[i + 1], keys[i - 1]].find((k) => k && !drawn.has(k));
      if (!key) return;
      make(key, true);
      settle(drawn.get(key).box);
      ahead();
    }), 350); // after the panel has opened or the slide has ended
  }
  signal?.addEventListener("abort", () => { clearTimeout(timer); drop(); }, { once: true });
  return {
    show(key) {
      if (!drawn.has(key)) make(key, false);
      cur = key;
      drawn.forEach(({ box }, k) => {
        if (box.classList.contains("st-side") && k !== key) return;
        box.classList.toggle("st-park", k !== key);
        if (k === key) box.classList.remove("st-rest");
        else settle(box);
      });
      ahead();
    },
    drop,
    /** The box of a tab if it is drawn, else null. */
    box: (key) => drawn.get(key)?.box || null,
    beside: (side) => drawn.get(keys[keys.indexOf(cur) + side])?.box || null,
  };
}

// ------------------------------------------------------------------ the slide
/** A still copy of the old tab, laid exactly over the place of the new one. */
function copyOf(body) {
  if (body.getElementsByTagName("*").length > COPY_MAX) return null;
  const c = body.cloneNode(true);
  c.classList.add("st-copy");
  c.removeAttribute("data-swipe-body");
  c.setAttribute("aria-hidden", "true");
  c.inert = true;
  Object.assign(c.style, { top: `${body.offsetTop}px`, left: `${body.offsetLeft}px`, width: `${body.offsetWidth}px`, height: `${body.offsetHeight}px`, minHeight: "0", transform: "", opacity: "" });
  const to = c.querySelectorAll("canvas");
  body.querySelectorAll("canvas").forEach((cv, k) => { if (cv.width && to[k]) to[k].getContext("2d")?.drawImage(cv, 0, 0); });
  return c;
}

/** The pager of one view; `e` is its entry. */
function pagesOf(e) {
  const { el } = e;
  let pane, w, bar, mark = null, host = null, copy = null, y0 = 0, down = 0;
  const top = () => { // how far down the neighbour begins when the bar is above the screen (see toTop)
    const d = barOf(el).getBoundingClientRect().top - pane.getBoundingClientRect().top;
    return d < 0 ? 8 - d : 0;
  };
  /** A tab changed from far down begins at its top, with the bar in sight. */
  const toTop = () => { const d = top(); if (d) pane.scrollTop -= d; };
  const press = (side) => { const tabs = tabsOf(barOf(el)); tabs[at(tabs) + side]?.click(); };
  const clear = () => { copy?.remove(); copy = null; host?.classList.remove("st-host"); host = null; };
  const pages = pager({
    width: () => w,
    pose: (x, y = 0) => ({ transform: `translate3d(${x}px, ${y}px, 0)`, opacity: String(1 - FADE * Math.min(1, Math.abs(x) / w)) }),
    can: (side) => { const tabs = tabsOf(barOf(el)); return !!tabs[at(tabs) + side]; },
    current: () => e.deck?.beside(0) || bodyOf(el, barOf(el)),
    peek(side) {
      const box = e.deck?.beside(side);
      if (!box) return null;
      box.classList.remove("st-park", "st-rest");
      box.classList.add("st-side");
      return { el: box, y: down };
    },
    unpeek(n) {
      if (n === copy) clear();
      else { n.classList.remove("st-side"); n.classList.add("st-park"); }
    },
    leave() { // the view will draw over what is shown: a copy goes out instead
      if (e.deck) return null; // a deck keeps the old tab itself
      const body = bodyOf(el, barOf(el));
      host = body.parentElement;
      host.classList.add("st-host"); // before measuring: the copy lies in it
      copy = copyOf(body);
      if (!copy) { host.classList.remove("st-host"); host = null; return null; }
      const from = [...body.querySelectorAll(SCROLLERS)].map((n) => n.scrollLeft);
      host.append(copy);
      if (from.some(Boolean)) copy.querySelectorAll(SCROLLERS).forEach((n, k) => { if (from[k]) n.scrollLeft = from[k]; });
      body.style.opacity = "0";
      return copy;
    },
    commit(side) {
      const body = bodyOf(el, barOf(el)), old = e.deck?.beside(0);
      y0 = pane.scrollTop;
      body.style.opacity = "";
      // a view scrolled down keeps its height, so nothing above the content jumps when the new tab is shorter
      if (e.deck && y0 > 0) body.style.minHeight = `${pane.clientHeight}px`;
      old?.classList.add("st-side"); // the deck leaves it standing
      e.deck?.beside(side)?.classList.remove("st-side");
      press(side); // address, history and state follow as on a tap
      if (!el.isConnected || !barOf(el)) { mark?.end(); mark = null; clear(); return null; }
      if (barOf(el) !== bar) { mark?.end(); mark = null; bar = barOf(el); }
      bar.classList.toggle("st-go", !!mark);
      mark?.ink(at(tabsOf(bar)));
      toTop();
      center(bar, true);
      const out = old || copy;
      return out ? { el: out, y: pane.scrollTop - y0 } : null;
    },
    extra: () => (mark?.el.isConnected ? [{ el: mark.el, pose: (x) => mark.pose(at(tabsOf(bar)) - x / w) }] : []),
    settled() { mark?.end(); mark = null; clear(); },
  });
  return {
    pages,
    /** Everything a slide needs, measured before it begins. */
    aim() {
      pane = paneOf(el);
      w = pane.clientWidth;
      bar = barOf(el);
      down = top();
      if (!mark && !pages.busy) mark = makeMark(bar);
    },
    ink: () => mark?.ink(at(tabsOf(bar)) - pages.x / w),
    /** Without movement. */
    jump(side) { pane = paneOf(el); press(side); if (el.isConnected && barOf(el)) { toTop(); center(barOf(el), false); } },
  };
}

// ------------------------------------------------------------------ the finger
/** The views whose content was touched, innermost first. */
function touched(target, y) {
  const out = [];
  for (const e of entries.values()) {
    const { el } = e;
    if (!el.isConnected) { entries.delete(el); continue; }
    const bar = barOf(el);
    if (!bar || el.closest(".st-park") || !paneOf(el).contains(target) || bar.contains(target) || bar.closest("[inert]") || y <= bar.getBoundingClientRect().bottom) continue;
    const body = bodyOf(el, bar);
    // in the content, or on the empty ground below or beside it
    if (body && (body.contains(target) || target.contains(body))) out.push(e);
  }
  return out.sort((a, b) => (a.el.contains(b.el) ? 1 : b.el.contains(a.el) ? -1 : 0));
}
const drag = perFrame((ride, x) => { ride.pages.drag(x); ride.ink(); });
const back = () => { drag.flush(); g.e?.ride.pages.release(0, 0); };

function start(ev) {
  if (g) { if (g.held || g.across) back(); g = null; return; } // a second finger
  swallow = 0;
  const el = ev.target, t = ev.touches[0];
  if (!entries.size || ev.touches.length !== 1 || !el.closest || el.closest(OWN)) return;
  if (t.clientX < EDGE || t.clientX > innerWidth - EDGE || !getSelection()?.isCollapsed) return;
  const views = touched(el, t.clientY);
  if (!views.length) return;
  const moving = views.find((e) => e.ride.pages.busy), pane = paneOf(views[0].el);
  const held = !!moving?.ride.pages.grab(); // a slide still on its way stops under the finger
  g = { id: t.identifier, x0: t.clientX, y0: t.clientY, t0: ev.timeStamp, base: 0, views, e: held ? moving : null, held, pane, top: pane.scrollTop,
    can: held ? {} : scrollable(el, pane), chart: held ? null : el.closest(".chart"), across: false, way: tracker() };
  g.way.add(ev.timeStamp, t.clientX);
}

function follow(ev) {
  if (!g) return;
  const t = [...ev.touches].find((x) => x.identifier === g.id);
  if (!t || ev.touches.length > 1) { if (g.held || g.across) back(); g = null; return; }
  if (!g.across) {
    const dx = t.clientX - g.x0, way = direction(dx, t.clientY - g.y0);
    if (way === "?") return;
    if (way !== "x" || Math.abs(g.pane.scrollTop - g.top) > 2 || (dx < 0 ? g.can.right : g.can.left)) { if (g.held) back(); g = null; return; }
    const side = dx < 0 ? 1 : -1; // a finger moving left brings in what lies to the right
    const open = ({ el }) => { const tabs = tabsOf(barOf(el)), i = at(tabs); return i >= 0 && !!tabs[i + side]; };
    const next = g.views.find(open);
    if (g.chart && (!next || ev.timeStamp - g.t0 >= HOLD)) { g = null; return; } // the chart's
    if (g.chart) g.chart.dispatchEvent(new PointerEvent("pointercancel")); // it puts its crosshair away; does not bubble
    g.e ||= next || g.views[g.views.length - 1]; // at the very end the outermost resists
    g.across = true;
    g.x0 = t.clientX; // from here on one to one
    if (!still()) { g.e.ride.aim(); g.e.ride.pages.start(); g.base = g.e.ride.pages.x; }
  }
  g.way.add(ev.timeStamp, t.clientX);
  if (still()) return; // nothing follows the finger; the switch comes on release
  drag(g.e.ride, g.base + t.clientX - g.x0);
}

function lift(ev) {
  const t = g && [...ev.changedTouches].find((x) => x.identifier === g.id);
  if (!t) return;
  if (g.across && g.e.el.isConnected) {
    const { ride } = g.e, dx = t.clientX - g.x0, v = g.way.speed(ev.timeStamp);
    swallow = ev.timeStamp + 400;
    if (still()) {
      const side = turn(dx, v, g.pane.clientWidth);
      if (side) ride.jump(side);
    } else { drag.flush(); ride.pages.release(v); }
  } else if (g.held) { swallow = ev.timeStamp + 400; back(); } // a tap that only stopped the slide
  g = null;
}

function wire() {
  if (wired) return;
  wired = true;
  document.addEventListener("touchstart", start, { passive: true });
  document.addEventListener("touchmove", follow, { passive: true });
  document.addEventListener("touchend", lift, { passive: true });
  document.addEventListener("touchcancel", () => { if (g?.held || g?.across) back(); g = null; }, { passive: true });
  // a swipe that began on a link or an (i) must not open it as well; on window, before every other listener
  addEventListener("click", (e) => {
    if (e.isTrusted && e.timeStamp < swallow) { e.preventDefault(); e.stopImmediatePropagation(); }
  }, true);
}

/**
 * A sideways finger on the content of `el` moves between its tabs. Call it once the bar is in the page; bar and
 * content are looked up at every gesture, so a view may draw them again. It ends with `signal`. `deck` is the
 * view's tabDeck(), if it has one.
 */
export function swipeTabs(el, { signal, deck = null } = {}) {
  if (!el || signal?.aborted) return;
  wire();
  const e = { el, deck, ride: null, pages: null };
  e.ride = pagesOf(e);
  e.pages = e.ride.pages;
  entries.set(el, e);
  el.classList.add("st-view");
  // the chosen tab in sight: now, and after every change by tap or key
  center(barOf(el), false);
  requestAnimationFrame(() => { if (!signal?.aborted) center(barOf(el), false); });
  el.addEventListener("click", (ev) => {
    const bar = ev.target.closest?.("[data-swipe-tabs]");
    if (!bar || bar !== barOf(el) || g || e.pages.busy) return;
    requestAnimationFrame(() => center(bar.isConnected ? bar : barOf(el), true));
  }, { signal });
  signal?.addEventListener("abort", () => {
    if (g?.views.includes(e)) g = null;
    e.pages.finish();
    if (entries.get(el) === e) entries.delete(el);
  }, { once: true });
}
