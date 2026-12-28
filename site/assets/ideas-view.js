// New ideas, December 2026: the pre-registered ideas and the follow-ups.
// A table on a wide screen, short rows with the rest in the explanation sheet on a phone.
import { registerView } from "./router.js";
import { esc, more, capCls, disclose, card, fNum, fmtDate, VLABEL } from "./lab-kit.js";
import { loadLab, newestOf } from "./lab-data.js";
import { loadFindings } from "./findings-data.js";
import { icon } from "./icons.js";
import { PROGRAMME, FOLLOWUPS, REPORT } from "./programme-2026-12.js";

const FOLLOW = "Four follow-up tests, 22 December";
const f = (v) => v.toFixed(2).replace("-", "−");
const g = (r, v) => (v == null ? "not opened" : `${r.change && v > 0 ? "+" : ""}${f(v)}${r.change ? "<small>change</small>" : ""}`);
const check = (r) => esc(r.check).replace(": -", ": −");

const row = (r) => `<tr><td class="stick1"><b>${esc(r.name)}</b><small>${esc(r.idea)}</small></td><td class="r mono">${g(r, r.dev)}</td><td class="r mono">${g(r, r.later)}</td><td>${check(r)}</td><td>${esc(r.why)}</td></tr>`;
const table = (list) => `<div class="scroll-x"><table class="rv-prog"><colgroup><col><col><col><col><col></colgroup><thead><tr><th class="stick1">Idea</th><th class="r">Sharpe before</th><th class="r">Sharpe later</th><th>Check elsewhere</th><th>Why it did not pass</th></tr></thead><tbody>${list.map(row).join("")}</tbody></table></div>`;

/** On a phone: a short row per idea, the rest one tap away. */
const compact = (list, key, grp) => list.map((r, k) => {
  const id = `rv-idea-${key}${k}`;
  return `<button type="button" class="rv-prow ${grp ? capCls(k, 5) : ""}"${grp ? ` data-grp="${grp}"` : ""} data-info="${id}" data-info-title="${esc(r.name)}" aria-haspopup="dialog" aria-expanded="false">
      <span class="rv-pt"><b>${esc(r.name)}</b><small>${esc(r.idea)}</small></span>
      <span class="rv-pf"><small>before</small><span class="mono">${g(r, r.dev)}</span></span>
      <span class="rv-pf"><small>later</small><span class="mono">${g(r, r.later)}</span></span></button>
    <div class="info" id="${id}"><p>${esc(r.idea)}</p><dl class="rv-dl"><div><dt>Sharpe before</dt><dd>${g(r, r.dev)}</dd></div><div><dt>Sharpe later</dt><dd>${g(r, r.later)}</dd></div><div><dt>Check elsewhere</dt><dd>${check(r)}</dd></div><div><dt>Why it did not pass</dt><dd>${esc(r.why)}</dd></div></dl></div>`;
}).join("");

export function ideasHtml() {
  return `<div class="rv-line"><span class="rv-meta">${PROGRAMME.length} tested, none passed</span><button type="button" class="info-btn" data-info="rv-info-ideas" data-info-title="New ideas, December 2026" aria-label="Explain">i</button></div>
    <div class="info" id="rv-info-ideas"><p>Rules and requirements were fixed before the first test, and the later years stayed closed until each rule was final. No idea met every requirement, so none is traded. Worth watching: the premium portfolio, month-end Treasuries and the crypto trend. <a class="go" href="${REPORT}" target="_blank" rel="noopener">Read the report (PDF)</a></p>
      <p><b>${FOLLOW}.</b> Technical rules, a chart pattern, stock pairs and a common set of risk rules, tested the same way. None passed. The lesson from all four: something simpler did as well or better. For the risk rules the figures show the change of the Sharpe ratio.</p></div>
    <div class="rv-wide">${table(PROGRAMME)}<h3 class="rv-h3">${FOLLOW} · none passed</h3>${table(FOLLOWUPS)}</div>
    <div class="rv-narrow"><div class="rv-plist">${compact(PROGRAMME, "p", "rv-ideas")}</div>${more("rv-ideas", PROGRAMME.length, 5)}${disclose(`${FOLLOW} · none passed`, `<div class="rv-plist">${compact(FOLLOWUPS, "f")}</div>`, { cls: "rv-follow" })}</div>
    <a class="pill rv-report" href="${REPORT}" target="_blank" rel="noopener">Report (PDF)${icon("external", 14)}</a>`;
}

/** Every strategy with a figure before and later, newest first; filled from the records, never by hand. */
export function newestHtml(list) {
  if (!list.length) return "";
  const rows = list.map((r, i) => `<div class="lrow rv-res ${capCls(i, 8)}" data-grp="rv-new"><div class="rv-main"><div class="rv-nm"><a class="rv-link" href="#/research/s/${encodeURIComponent(r.id)}"><span class="rv-two">${esc(r.name)}</span></a></div><div class="rv-sub">${fmtDate(r.date)} · ${r.hope ? "Interesting, not proven" : esc(VLABEL[r.verdict] || r.verdict)}</div></div><div class="n mono">${fNum(r.dev)} → ${fNum(r.later)}<small>before → later</small></div></div>`).join("");
  return card("Tested last", `<div class="list rv-rows">${rows}</div>${more("rv-new", list.length, 8)}`, { meta: `${list.length} strategies`, info: "The Sharpe ratio above T-bills, after costs, in the years a rule was built on and in the years after. A weak second figure is the usual fate of a good first one." });
}

async function open(el, _params, ctx) {
  ctx.setHead({ title: "New ideas" });
  const [lab, found] = await Promise.all([loadLab().catch(() => null), loadFindings()]);
  if (ctx.signal.aborted) return;
  el.innerHTML = `${newestHtml(newestOf(lab, found))}<h3 class="rv-h3">The programme of December 2026</h3>${ideasHtml()}`;
}

export function initIdeas() {
  registerView({
    match: (parts) => (parts.length === 2 && parts[0] === "research" && parts[1] === "ideas" ? {} : null),
    open,
  });
}
