// History tab of a strategy: its runs on one axis and the research log of the record.
// Port of historyTab() in site/assets/tearsheet.js; texts and figures are the same.
import { esc, clamp, capCls, more } from "./util.js";
import { isNum, fNum, fSg, dShort, dLong, yr, VLABEL, sharpeName, pill, card, none, dotRange } from "./lab-kit.js";

const cap = (x) => (x ? x.charAt(0).toUpperCase() + x.slice(1) : "");

export function render(root, t) {
  const runs = t.runs || [], log = (t.history || []).slice().reverse(), info = t.info || {};
  const metricOf = (r) => r.metric || info.metric;
  const fig = (v, m) => (m === "information_ratio" ? fSg(v) : fNum(v));
  const basis = (r) => (metricOf(r) === "information_ratio" ? "information ratio" : sharpeName(r.sharpe_basis === "excess"));
  const timing = (r) => (!isNum(r.lag) ? "timing not recorded" : r.lag === 0 ? "same-day fill" : `lag ${r.lag}`);
  const first = runs[0], last = runs.at(-1);
  const alike = runs.every((r) => metricOf(r) === metricOf(last) && r.sharpe_basis === last.sharpe_basis && r.lag === last.lag && !r.correction);
  const sentence = runs.length > 1
    ? alike && isNum(first?.point) && isNum(last?.point)
      ? `The ${basis(last)} moved from ${fig(first.point, metricOf(first))} in the first run (${dLong(first.run_date)}) to ${fig(last.point, metricOf(last))} in the latest (${dLong(last.run_date)}).`
      : "The latest run replaces the earlier ones, which are marked superseded. Where the timing or the way of measuring changed, the figures cannot be compared."
    : `Recorded once so far, on ${dLong(first?.run_date || info.run_date)}. This page shows how the result changes as the research continues: new runs, new variants, new data.`;
  const lo = Math.min(0, ...runs.map((r) => (isNum(r.lo) ? r.lo : r.point))), hi = Math.max(0, ...runs.map((r) => (isNum(r.hi) ? r.hi : r.point)));
  const pad = (hi - lo) * 0.08 || 0.2;
  const runRow = (r) => `<div class="sd-run${r.is_latest ? "" : " old"}">
    <span class="sd-run-d">${dLong(r.run_date)}<small>${esc(r.run || "")}</small></span>
    <span class="sd-run-f">${fig(r.point, metricOf(r))}<small>${isNum(r.lo) ? `${fig(r.lo, metricOf(r))} to ${fig(r.hi, metricOf(r))}` : ""}</small></span>
    <span class="sd-run-g">${dotRange({ point: r.point, lo: r.lo, hi: r.hi }, lo - pad, hi + pad)}</span>
    <span class="sd-run-v">${r.is_latest ? `${pill(r.verdict)}<span class="sd-tag">latest</span>` : `<span class="sd-tag">superseded</span><span class="sec">was: ${esc(VLABEL[r.verdict] || r.verdict)}</span>`}</span>
    <div class="sd-run-n">${clamp(`${esc(cap(basis(r)))}, ${timing(r)}.${r.correction ? ` ${esc(r.correction)}` : ""}`)}</div></div>`;
  // log entries from before a correction were measured differently: marked, and no arrow across that line
  const old = (h) => !!(info.correction && info.run_date && h.date < info.run_date);
  const entry = (h, i) => {
    const prev = log[i + 1], m = h.metric || info.metric;
    const arrow = prev && old(prev) === old(h);
    return `<div class="sd-lg ${capCls(i, 10, 5)}${old(h) ? " old" : ""}" data-grp="sd-hlog"><span class="sd-lg-d">${dShort(h.date)}<small>${yr(h.date)}</small></span><div class="sd-lg-b">${clamp(esc(h.note || "–"), { lines: 2, cls: "sd-note" })}</div><span class="sd-lg-r"><span class="n">${arrow ? `${fig(prev.point, m)} → ${fig(h.point, m)}` : fig(h.point, m)}</span><small>${old(h) ? "superseded" : esc(VLABEL[h.verdict] || h.verdict)}</small></span></div>`;
  };
  root.innerHTML = `<div class="sd-tab">
    ${card("Runs", runs.length ? `<div>${runs.slice().reverse().map(runRow).join("")}</div>` : none("No runs recorded."), { meta: `${runs.length} ${runs.length === 1 ? "run" : "runs"}`, info: `Each run of the research on this strategy, newest first: the headline figure of that run (dot) with its 95% range (line) against zero, how it was measured and when it was traded. Only the latest run counts.${runs.length ? `<p>${esc(sentence)}</p>` : ""}` })}
    ${card("Research log", log.length ? `<div>${log.map(entry).join("")}</div><div class="more-wrap">${more("sd-hlog", log.length, 10, { phone: 5 })}</div>` : none("No log entries."), { meta: `${log.length} entries` })}
  </div>`;
}
