// Status button at the top right ("5 open") and the small list behind it: open exchanges first, then
// the closed ones, each with the time it closes or next opens in Berlin time. A popover on a laptop
// (also opens on hover), a bottom sheet with a scrim on a phone.
import { exchangeStatus, nowMs } from "./exchanges.js";
import { homeTime } from "./util.js";

export function initExchangeList() {
  const btn = document.getElementById("exb"), label = document.getElementById("exb-t");
  const pop = document.getElementById("xpop"), scrim = document.getElementById("scrim"), wrap = btn.parentElement;
  const sheet = matchMedia("(max-width: 940px)");
  const canHover = matchMedia("(hover: hover) and (pointer: fine)");
  let isOpen = false, pinned = false, leaveTimer = 0;

  const row = (e) => `<div class="xr ${e.open ? "on" : ""}"><i></i><span class="nm">${e.id}<small>${e.city}</small></span><em>${e.text}</em></div>`;
  function render() {
    const now = nowMs(), all = exchangeStatus(now);
    const open = all.filter((e) => e.open).sort((a, b) => a.at - b.at), closed = all.filter((e) => !e.open).sort((a, b) => (a.at ?? 1e15) - (b.at ?? 1e15));
    btn.classList.toggle("none", !open.length);
    label.textContent = open.length ? `${open.length} open` : "all closed";
    btn.setAttribute("aria-label", `Exchanges: ${open.length ? `${open.length} of ${all.length} open` : "all closed"}. Show the list`);
    pop.innerHTML = `<div class="grab" role="button" tabindex="0" aria-label="Close the list"></div>
      <div class="xh"><b>Exchanges</b><span>${homeTime(now)} Berlin</span></div>
      ${open.length ? `<div class="xs">Open</div>${open.map(row).join("")}` : ""}
      ${closed.length ? `<div class="xs">Closed</div>${closed.map(row).join("")}` : ""}
      <div class="xf">All times are Berlin time. Public holidays are not modelled.</div>`;
  }
  function setOpen(v, { focus = false } = {}) {
    if (v === isOpen) return;
    isOpen = v;
    if (v) render();
    pop.hidden = !v;
    pop.style.transform = "";
    btn.setAttribute("aria-expanded", String(v));
    scrim.classList.toggle("open", v && sheet.matches);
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
  wrap.addEventListener("mouseenter", () => { clearTimeout(leaveTimer); if (canHover.matches && !sheet.matches && !isOpen) { setOpen(true); pinned = false; } });
  wrap.addEventListener("mouseleave", () => { if (canHover.matches && !pinned) leaveTimer = setTimeout(() => close(), 220); });
  document.addEventListener("pointerdown", (e) => { if (isOpen && !wrap.contains(e.target)) close(); });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && isOpen) { e.preventDefault(); e.stopPropagation(); close(true); } }, true);
  wrap.addEventListener("focusout", (e) => { if (isOpen && !sheet.matches && !wrap.contains(e.relatedTarget)) close(); });
  scrim.addEventListener("click", () => close());
  sheet.addEventListener("change", () => close());

  // bottom sheet: tap the handle or swipe it down to close
  let y0 = null, dy = 0;
  pop.addEventListener("pointerdown", (e) => {
    if (!sheet.matches || !e.target.closest(".grab")) return;
    y0 = e.clientY; dy = 0; pop.setPointerCapture(e.pointerId); pop.style.transition = "none";
  });
  pop.addEventListener("pointermove", (e) => {
    if (y0 == null) return;
    dy = Math.max(0, e.clientY - y0); pop.style.transform = `translateY(${dy}px)`;
  });
  const endDrag = () => {
    if (y0 == null) return;
    const moved = dy; y0 = null; pop.style.transition = "";
    if (moved > 70 || moved < 6) close(); else pop.style.transform = "";
  };
  pop.addEventListener("pointerup", endDrag);
  pop.addEventListener("pointercancel", endDrag);
  pop.addEventListener("keydown", (e) => { if ((e.key === "Enter" || e.key === " ") && e.target.closest(".grab")) { e.preventDefault(); close(true); } });

  render();
  setInterval(() => { if (isOpen) render(); else { const o = exchangeStatus().filter((x) => x.open).length; btn.classList.toggle("none", !o); label.textContent = o ? `${o} open` : "all closed"; } }, 30000);
}
