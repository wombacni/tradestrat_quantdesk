// Status button at the top right ("5 open") and the small list behind it: open exchanges first, then
// the closed ones, each with the time it closes or next opens in Berlin time. A popover on a laptop
// (also opens on hover), a bottom sheet with a scrim on a phone or a touch screen.
import { exchangeStatus, nowMs } from "./exchanges.js";
import { homeTime, bindSheetDrag } from "./util.js";

export function initExchangeList() {
  const btn = document.getElementById("exb"), label = document.getElementById("exb-t");
  const pop = document.getElementById("xpop"), scrim = document.getElementById("scrim"), wrap = btn.parentElement;
  const sheet = matchMedia("(max-width: 760px), (pointer: coarse)"); // as for the explanation sheet
  const canHover = matchMedia("(hover: hover) and (pointer: fine)");
  let isOpen = false, pinned = false, leaveTimer = 0;
  document.body.appendChild(pop); // no header ancestor to trap its position or its z-index

  const inside = (n) => wrap.contains(n) || pop.contains(n);
  const row = (e) => `<div class="xr ${e.open ? "on" : ""}"><i></i><span class="nm">${e.id}<small>${e.city}</small></span><em>${e.text}</em></div>`;
  // on the phone the button is the dot and the count; the words are hidden there
  function paint(open) {
    btn.classList.toggle("none", !open);
    label.innerHTML = open ? `<span>${open}</span><span class="exb-w"> open</span>` : `<span class="exb-0">0</span><span class="exb-w">all closed</span>`;
  }
  function render() {
    const now = nowMs(), all = exchangeStatus(now);
    const open = all.filter((e) => e.open).sort((a, b) => a.at - b.at), closed = all.filter((e) => !e.open).sort((a, b) => (a.at ?? 1e15) - (b.at ?? 1e15));
    paint(open.length);
    btn.setAttribute("aria-label", `Exchanges: ${open.length ? `${open.length} of ${all.length} open` : "all closed"}. Show the list`);
    pop.innerHTML = `<div class="grab" role="button" tabindex="0" aria-label="Close the list"></div>
      <div class="xh"><b>Exchanges</b><span>${homeTime(now)} Berlin</span></div>
      ${open.length ? `<div class="xs">Open</div>${open.map(row).join("")}` : ""}
      ${closed.length ? `<div class="xs">Closed</div>${closed.map(row).join("")}` : ""}
      <div class="xf">All times are Berlin time. Public holidays are not modelled.</div>`;
  }
  // the popover hangs 6 px under the button, in page coordinates so that it scrolls with the header
  function place() {
    if (sheet.matches) { pop.style.top = pop.style.left = ""; return; }
    const r = btn.getBoundingClientRect(), vw = document.documentElement.clientWidth;
    pop.style.top = `${r.bottom + scrollY + 6}px`;
    pop.style.left = `${Math.max(12, Math.min(r.right - pop.offsetWidth, vw - pop.offsetWidth - 12))}px`;
  }
  function setOpen(v, { focus = false } = {}) {
    if (v === isOpen) return;
    isOpen = v;
    if (v) render();
    pop.hidden = !v;
    pop.style.transform = "";
    pop.classList.toggle("sheet", sheet.matches);
    btn.setAttribute("aria-expanded", String(v));
    scrim.classList.toggle("open", v && sheet.matches);
    if (v) place();
    if (v && sheet.matches) {
      pop.style.transform = "translateY(100%)";
      requestAnimationFrame(() => requestAnimationFrame(() => { if (isOpen) pop.style.transform = ""; }));
    }
    if (v && focus) { pop.tabIndex = -1; pop.focus({ preventScroll: true }); }
    if (!v) { pinned = false; if (focus) btn.focus({ preventScroll: true }); }
  }
  const close = (focus = false) => setOpen(false, { focus });

  btn.addEventListener("click", (e) => {
    if (!isOpen) { setOpen(true, { focus: e.detail === 0 }); pinned = true; }
    else if (!pinned) pinned = true; // opened by hover: a click keeps it open
    else close();
  });
  const enter = () => { clearTimeout(leaveTimer); if (canHover.matches && !sheet.matches && !isOpen) { setOpen(true); pinned = false; } };
  const leave = () => { if (canHover.matches && !pinned) leaveTimer = setTimeout(() => close(), 220); };
  [wrap, pop].forEach((n) => { n.addEventListener("mouseenter", enter); n.addEventListener("mouseleave", leave); });
  document.addEventListener("pointerdown", (e) => { if (isOpen && !inside(e.target)) close(); });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && isOpen) { e.preventDefault(); e.stopPropagation(); close(true); } }, true);
  [wrap, pop].forEach((n) => n.addEventListener("focusout", (e) => { if (isOpen && !sheet.matches && e.relatedTarget && !inside(e.relatedTarget)) close(); }));
  pop.addEventListener("keydown", (e) => {
    if ((e.key === "Enter" || e.key === " ") && e.target.closest(".grab")) { e.preventDefault(); close(true); }
    else if (e.key === "Tab" && !sheet.matches) close(true); // focus goes back to the button, the Tab moves on from there
  });
  scrim.addEventListener("click", () => close());
  sheet.addEventListener("change", () => close());
  window.addEventListener("resize", () => { if (isOpen) place(); });
  window.addEventListener("hashchange", () => close());
  bindSheetDrag(pop, () => close(), ".grab, .xh"); // tap the handle, or swipe the handle or the heading down

  render();
  setInterval(() => { if (isOpen) { render(); place(); } else paint(exchangeStatus().filter((x) => x.open).length); }, 30000);
}
