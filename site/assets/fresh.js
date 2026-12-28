// New figures for a page that stays open. The site is built anew about every 30 minutes; every few minutes, and
// when the reader comes back to the tab, one small file is asked for again. When it is newer, the board on screen
// is drawn again where it stands, the others when they are next opened. Nothing happens under a finger, while
// something is typed, or in a tab nobody looks at.
import { forgetJSON } from "./util.js";
import { refresh } from "./router.js";
import { initWhen } from "./shell.js";
import { quiet } from "./gesture.js";
import { expecting } from "./desk-account-sent.js";

const EVERY = 4 * 60e3; // ms between two questions
const SOON = 45e3; // ms between two questions while an own trade is on its way
const QUIET = 4e3; // ms without a touch, a key or a scroll before the page is changed
const ASK = ["data/desk_account.json", "data/market.json"]; // the first that is there tells the time of the build

let seen = "", asked = 0, touched = 0, waiting = 0, running = false;

async function builtAt() {
  for (const p of ASK) {
    try {
      const r = await fetch(p, { cache: "no-cache" });
      // a login that has run out answers with a page of its own
      if (r.ok && /json/.test(r.headers.get("content-type") || "")) return (await r.json()).generated || "";
    } catch { /* offline: ask again later */ }
  }
  return "";
}

const typing = () => !!document.activeElement?.matches?.("input, textarea, select, [contenteditable]");
const calm = () => quiet() && !document.hidden && !typing() && Date.now() - touched > QUIET && getSelection()?.isCollapsed !== false;

function apply() {
  clearTimeout(waiting);
  if (!calm()) { waiting = setTimeout(apply, QUIET); return; }
  forgetJSON();
  initWhen();
  refresh().catch((e) => console.warn("refresh", e));
}

async function ask() {
  if (running || document.hidden || !navigator.onLine) return;
  running = true;
  asked = Date.now();
  const now = await builtAt();
  running = false;
  if (!now || (now === seen && !expecting())) return; // a trade on its way may have moved on without a new build
  const first = !seen;
  seen = now;
  if (!first) apply();
}

export function initFresh() {
  for (const e of ["touchstart", "touchmove", "wheel", "keydown", "pointerdown"]) addEventListener(e, () => { touched = Date.now(); }, { passive: true, capture: true });
  setTimeout(ask, 3000); // what the page was loaded with
  setInterval(ask, EVERY);
  setInterval(() => { if (expecting()) ask(); }, SOON);
  document.addEventListener("visibilitychange", () => { if (!document.hidden && (expecting() || Date.now() - asked > 60e3)) ask(); });
}
