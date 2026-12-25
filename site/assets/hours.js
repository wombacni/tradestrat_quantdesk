// The full view "Trading hours": the big globe and the ten exchanges, the open ones first.
import { registerView } from "./router.js";
import { exchangeStatus, holidayLines, calendarReady, shortDate, nowMs } from "./exchanges.js";
import { mountGlobe } from "./globe.js";
import { homeTime, esc } from "./util.js";

const slim = (t) => (t ? `<span class="sub slim">${esc(t)}</span>` : "");
const upcoming = (e) => (e.next ? `Next holiday: ${shortDate(e.next.date)}, ${e.next.name}` : "Next holiday: not yet published");
const row = (e) => `<div class="lrow d-x${e.open ? " on" : ""}"><i class="dot" aria-hidden="true"></i><span class="nm">${esc(e.id)} <span class="sub">${esc(e.city)}</span>${slim(e.note)}${slim(upcoming(e))}</span><span class="n mono">${esc(e.text)}<span class="sr">${e.open ? ", open" : ", closed"}</span></span></div>`;

/** Time, and both groups: open by closing time, closed by next opening. */
function listHtml(now, all) {
  const open = all.filter((e) => e.open).sort((a, b) => a.at - b.at);
  const closed = all.filter((e) => !e.open).sort((a, b) => (a.at ?? 1e15) - (b.at ?? 1e15));
  const group = (title, list) => (list.length ? `<h4>${title}</h4>${list.map(row).join("")}` : "");
  return `<h3 class="d-time"><span class="mono">${homeTime(now)}</span> Berlin</h3>${holidayLines(all).map((t) => `<p class="ex-hol">${esc(t)}</p>`).join("")}<div class="list">${group("Open", open)}${group("Closed", closed)}</div>`;
}

export function initHours() {
  registerView({
    match: (parts) => (parts.length === 2 && parts[0] === "markets" && parts[1] === "hours" ? {} : null),
    async open(el, params, ctx) {
      el.innerHTML = `<div class="cols half d-hours"><div class="d-globe"><canvas class="globe" role="img" aria-label="Globe with exchanges; drag to turn"></canvas></div><div class="col"><div class="d-list"></div><p class="flag-note">All times are Berlin time. Exchange holidays and early closes are included; early closing times are local to the exchange.</p></div></div>`;
      const list = el.querySelector(".d-list");
      const render = () => {
        const now = nowMs(), all = exchangeStatus(now);
        list.innerHTML = listHtml(now, all);
        ctx.setHead({ title: "Trading hours", tags: [`<span class="tag">${all.filter((e) => e.open).length} of ${all.length} open</span>`] });
      };
      render();
      calendarReady.then(() => { if (!ctx.signal.aborted) render(); });
      mountGlobe(el.querySelector("canvas"), { big: true });
      const timer = setInterval(render, 30000);
      const stop = () => clearInterval(timer);
      ctx.signal.addEventListener("abort", stop);
      return { close: stop };
    },
  });
}
