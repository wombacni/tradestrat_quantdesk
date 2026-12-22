// The app shell: the dock, the phone's search field, the sliding selection pill and view changes.
// Nothing here touches the DOM at load time; app.js calls initShell() once.
import { onMount, edgeFade } from "./util.js";

const still = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
const PHONE = "(max-width: 760px)";

// ------------------------------------------------------------------ sliding pill
const ITEMS = ":scope > button, :scope > a";
const SELECTED = [".on", ".active", '[aria-selected="true"]', '[aria-checked="true"]', '[aria-pressed="true"]'].map((s) => `:scope > ${s}`).join(", ");
const SLIDE = 220; // ms, as in the stylesheet
const memo = new Map(); // strip id -> the last move, so a strip that is rendered anew carries on from it

/** One moving background behind the selected item of a strip; survives rebuilt contents and re-rendered strips. */
export function slidePill(box) {
  const key = box.id;
  if (box.classList.contains("pill-host")) return;
  box.classList.add("pill-host");
  const pill = document.createElement("i");
  pill.className = "pill-bg";
  pill.setAttribute("aria-hidden", "true");
  let at = null, shown = null;
  const place = (g) => Object.assign(pill.style, { width: `${g.w}px`, height: `${g.h}px`, transform: `translate(${g.x}px, ${g.y}px)` });
  // classList.toggle(name, force) writes nothing when nothing changes, so the observer below cannot loop
  function update(animate) {
    const detached = pill.parentNode !== box;
    if (detached || pill.nextSibling) box.appendChild(pill); // last, so :first-child and children[i] still hold
    const on = box.querySelector(SELECTED);
    if (!on?.offsetWidth) { // nothing selected or not on screen: the item keeps its own background
      box.classList.toggle("has-pill", false);
      at = shown = null;
      place({ x: 0, y: 0, w: 0, h: 0 });
      return;
    }
    const g = { x: on.offsetLeft, y: on.offsetTop, w: on.offsetWidth, h: on.offsetHeight };
    box.classList.toggle("has-pill", true);
    const changed = on !== shown, first = !shown;
    shown = on;
    if (!detached && at && g.x === at.x && g.y === at.y && g.w === at.w && g.h === at.h) return;
    const now = performance.now(), m = key ? memo.get(key) : null;
    let from = animate ? at : null;
    if (!from && first && m && now - m.at < 1000) {
      const p = 1 - (1 - Math.min(1, (now - m.at) / SLIDE)) ** 3;
      from = Object.fromEntries(["x", "y", "w", "h"].map((k) => [k, m.from[k] + (m.to[k] - m.from[k]) * p]));
      box.scrollLeft = m.scroll;
    }
    const slide = !!from && !still();
    if (slide && (detached || !at)) { // a new element has no position to move from: give it one first
      pill.classList.toggle("move", false);
      place(from);
      void pill.offsetWidth;
    }
    pill.classList.toggle("move", slide);
    place(g);
    at = g;
    if (key) memo.set(key, { from: from || g, to: g, at: from ? now : 0, scroll: box.scrollLeft });
    if (changed) reveal(on, slide);
  }
  // sideways only, never the page
  function reveal(on, smooth) {
    if (box.scrollWidth <= box.clientWidth + 1) return;
    const l = on.offsetLeft;
    if (l - 24 >= box.scrollLeft && l + on.offsetWidth + 24 <= box.scrollLeft + box.clientWidth) return;
    box.scrollTo({ left: l - (box.clientWidth - on.offsetWidth) / 2, behavior: smooth ? "smooth" : "auto" });
  }
  const ro = new ResizeObserver(() => update(false));
  const watch = () => [box, ...box.querySelectorAll(ITEMS)].forEach((x) => ro.observe(x));
  new MutationObserver((records) => {
    if (records.some((r) => r.type === "childList" && r.target === box)) watch();
    update(true);
  }).observe(box, { childList: true, subtree: true, attributes: true, attributeFilter: ["class", "aria-selected", "aria-checked", "aria-pressed"] });
  watch();
  update(false);
}

// ------------------------------------------------------------------ search field (an icon button on the phone)
export function openSearch() {
  const top = document.querySelector(".top");
  top.classList.add("searching");
  document.getElementById("searchb").setAttribute("aria-expanded", "true");
  document.getElementById("cmd").focus({ preventScroll: true }); // inside the tap, or iOS keeps the keyboard shut
}
export function closeSearch({ focus = false } = {}) {
  const top = document.querySelector(".top");
  if (!top.classList.contains("searching")) return;
  top.classList.remove("searching");
  const btn = document.getElementById("searchb");
  btn.setAttribute("aria-expanded", "false");
  if (focus) btn.focus({ preventScroll: true });
}

function initSearch() {
  const box = document.getElementById("search"), cmd = document.getElementById("cmd"), x = document.getElementById("cmd-x");
  document.getElementById("searchb").addEventListener("click", openSearch);
  // a tap beside the text (the close button, the icon) must not take the focus, or the empty field would collapse
  box.addEventListener("pointerdown", (e) => { if (e.target !== cmd) e.preventDefault(); });
  x.addEventListener("click", (e) => { cmd.value = ""; cmd.blur(); closeSearch({ focus: e.detail === 0 }); });
  cmd.addEventListener("keydown", (e) => {
    if (e.key === "Enter") closeSearch();
    else if (e.key === "Escape") closeSearch({ focus: matchMedia(PHONE).matches });
  });
  box.addEventListener("focusout", (e) => { if (!box.contains(e.relatedTarget) && !cmd.value.trim()) closeSearch(); });
  matchMedia(PHONE).addEventListener("change", () => closeSearch());
}

// ------------------------------------------------------------------ dock
/** Ticker and, up to 940 px, the main navigation share one fixed box at the bottom; --dock-space is what it covers. */
function initDock() {
  const dock = document.getElementById("dock"), nav = document.getElementById("topnav"), brand = document.querySelector(".brand");
  const narrow = matchMedia("(max-width: 940px)");
  const move = () => (narrow.matches ? dock.append(nav) : brand.after(nav)); // one element, so the links exist once
  const measure = () => {
    const h = dock.offsetHeight;
    document.documentElement.style.setProperty("--dock-space", `${h ? Math.ceil(h + (parseFloat(getComputedStyle(dock).bottom) || 0)) : 0}px`);
  };
  move();
  narrow.addEventListener("change", () => { move(); measure(); });
  new ResizeObserver(measure).observe(dock);
  window.addEventListener("resize", measure); // the safe area can change without the dock changing size
  measure();
  slidePill(nav);
}

// ------------------------------------------------------------------ view changes
const bars = (n) => "<i></i>".repeat(n);
const SKELETON = `<div class="skel" role="status" aria-label="Loading"><div class="sk-h">${bars(2)}</div><div class="sk-p">${bars(4)}</div><div class="sk-p">${bars(3)}</div></div>`;

/** Call before a view renders into `view`: a skeleton if nothing has arrived after 120 ms (top: scroll up to it),
 * and with `fade` one short rise when the content does. Returns the function that calls it off. */
export function viewChange(view, { fade = true, top = false } = {}) {
  const before = view.firstElementChild;
  const timer = setTimeout(() => {
    if (view.firstElementChild !== before) return;
    view.innerHTML = SKELETON;
    if (top) window.scrollTo(0, 0);
  }, 120);
  const seen = new MutationObserver(() => {
    if (view.querySelector(":scope > .skel")) return;
    off();
    // no fill mode: a transform left behind would break sticky and fixed descendants
    if (fade && !still()) view.animate?.([{ opacity: 0, transform: "translateY(4px)" }, { opacity: 1, transform: "none" }], { duration: 160, easing: "ease-out" });
  });
  const off = () => { seen.disconnect(); clearTimeout(timer); };
  seen.observe(view, { childList: true });
  return off;
}

export function initShell() {
  initDock();
  initSearch();
  onMount(".tabs", slidePill);
  onMount(".chips", edgeFade); // the tab strips get theirs in initInfo
}
