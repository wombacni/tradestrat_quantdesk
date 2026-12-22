// Method tab of a strategy: how it works, how it was measured, caveats, data notes, how to reproduce it.
// Port of method() in site/assets/tearsheet.js; closed sections on a phone, open on a laptop.
import { esc, clamp } from "./util.js";
import { icon } from "./icons.js";
import { dLong, none, copyText } from "./lab-kit.js";
import { NOTES } from "./strategy-notes.js";

const cap = (x) => (x ? x.charAt(0).toUpperCase() + x.slice(1) : "");

export function render(root, t, c) {
  const { bmName, info, id } = c;
  const m = t.meta || {}, bm = t.benchmark || {}, w = t.windows || {};
  const list = (a) => (Array.isArray(a) ? a.join(", ") : a);
  const note = NOTES[id];
  const cut = (v) => clamp(esc(v), { tag: "span" });
  const items = (a) => `<ul class="sd-list">${a.map((x) => `<li>${cut(x)}</li>`).join("")}</ul>`;
  const open = matchMedia("(max-width: 759px)").matches ? "" : " open";
  const sec = (title, count, body, cls = "") => `<details class="sd-sec${cls}"${open}><summary><h3>${title}${count == null ? "" : ` <span class="sd-n">· ${count}</span>`}</h3>${icon("chev-down", 16)}</summary><div class="sd-b">${body}</div></details>`;
  const how = note ? sec("How it works", note.steps.length, `${clamp(esc(note.summary), { cls: "sd-lede" })}${items(note.steps)}<dl class="sd-kvl"><div><dt>Why it may work</dt><dd>${cut(note.why)}</dd></div><div><dt>Main risk</dt><dd>${cut(note.risks)}</dd></div></dl>`) : "";
  const kv = [
    ["Data source", m.data_source || info.source], ["Universe", info.universe || list(m.universe)], ["Result series", m.returns_source],
    ["Costs", m.cost_note], ["Idle cash", m.cash], ["Trade log", m.trades_scope || t.trades?.scope_note],
    ["Benchmark", `${bmName}${bm.source ? `, ${bm.source} prices` : ""}${bm.is_default ? ". The author named none, so SPY is assumed." : ""}`],
    [info.in_sample ? "In sample" : "Out of sample", w.headline_period ? `${dLong(w.headline_period[0])} to ${dLong(w.headline_period[1])}. ${info.in_sample ? "The rule was chosen on these very years." : "The headline counts the days flagged out of sample, holdout excluded; the holdout is shown separately."}` : "No days flagged: the whole file is the headline."],
    ["Holdout", w.holdout ? [`${dLong(w.holdout[0])} to ${dLong(w.holdout[1])}.`, t.periods?.holdout?.note ? `${cap(t.periods.holdout.note)}.` : ""].join(" ").trim() : null],
    ["Run", [dLong(m.run_date || (m.run_at ? m.run_at.slice(0, 10) : info.run_date)), m.git_sha || m.git_commit ? `commit ${String(m.git_sha || m.git_commit).slice(0, 8)}` : ""].filter(Boolean).join(", ")],
  ].filter(([, v]) => v);
  const cav = [...new Set([...(info.caveats || []), ...(m.known_biases || [])])];
  root.innerHTML = `<div class="sd-tab sd-acc">
    ${how}
    ${sec("How this was measured", kv.length, `<dl class="sd-kvl">${kv.map(([k, v]) => `<div><dt>${k}</dt><dd>${cut(v)}</dd></div>`).join("")}</dl>`, " sd-meas")}
    ${sec("Caveats and known biases", cav.length, cav.length ? items(cav) : none("None recorded."))}
    ${(t.data_notes || []).length ? sec("Data notes", t.data_notes.length, items(t.data_notes)) : ""}
    ${m.command ? sec("Reproduce", null, `<pre class="sd-code">${esc(m.command)}</pre><button type="button" class="more-btn sd-copy">Copy command</button>`) : ""}
  </div>`;
  root.querySelector(".sd-copy")?.addEventListener("click", async (e) => {
    const b = e.currentTarget, ok = await copyText(m.command);
    b.textContent = ok ? "Copied" : "Select the command above to copy";
  }, { signal: c.signal });
}
