// A sideways swipe on a board page goes to the neighbouring board, in the order of the navigation, without
// wrap-around. It taps the navigation link, so address, history and the active item follow as usual.

const FAR = 60; // px across, at least
const FLAT = 2; // times more across than up or down
const QUICK = 600; // ms
const EDGE = 20; // px at either side left to the browser's own back and forward
// drawings and controls: a gesture that starts on one belongs to it, also where a tile's link lies over it
const OWN = ".viz, .chart, .rt-map, canvas, input, select, textarea, button, summary, [contenteditable], [role=slider]";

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

const selecting = () => !getSelection()?.isCollapsed;

export function initSwipe() {
  const app = document.getElementById("app");
  let at = null; // the running gesture

  // only the board pages: under an open view or the menu #app is inert, and sheets lie outside it
  app.addEventListener("touchstart", (e) => {
    at = null;
    if (e.touches.length !== 1 || app.inert || selecting()) return;
    const t = e.touches[0];
    if (t.clientX < EDGE || t.clientX > innerWidth - EDGE) return;
    // the navigation floats over the page: what lies below it does not count
    const under = e.target.closest("#nav") ? [e.target] : document.elementsFromPoint(t.clientX, t.clientY);
    if (e.target.closest(OWN) || under.some((n) => n.matches(OWN))) return;
    at = { id: t.identifier, x: t.clientX, y: t.clientY, time: e.timeStamp, top: scrollY, can: scrollable(e.target) };
  }, { passive: true });
  app.addEventListener("touchmove", (e) => { if (e.touches.length > 1) at = null; }, { passive: true });
  app.addEventListener("touchcancel", () => { at = null; }, { passive: true });
  app.addEventListener("touchend", (e) => {
    const g = at;
    at = null;
    const t = g && [...e.changedTouches].find((x) => x.identifier === g.id);
    if (!t || app.inert || selecting()) return;
    const dx = t.clientX - g.x, dy = t.clientY - g.y;
    if (e.timeStamp - g.time > QUICK || Math.abs(dx) < FAR || Math.abs(dx) <= FLAT * Math.abs(dy)) return;
    if (Math.abs(scrollY - g.top) > 10) return; // the page moved: that was a scroll
    // a finger moving left brings in what lies to the right
    if (dx < 0 ? g.can.right : g.can.left) return;
    const links = [...document.querySelectorAll("#nav a")];
    const now = links.findIndex((a) => a.hasAttribute("aria-current"));
    if (now >= 0) links[now + (dx < 0 ? 1 : -1)]?.click();
  }, { passive: true });
}
