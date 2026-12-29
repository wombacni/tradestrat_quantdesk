// Shared helpers of the research views: number formats, labels, small components.
// Nothing here ever prints "undefined" or "NaN": a missing figure is a dash. No DOM access, so lab-data.js can be tested in Node.
import { $, $$, esc, tip, more, capCls, clamp } from "./util.js";
import { icon } from "./icons.js";

export { $, $$, esc, tip, more, capCls, clamp };

export const isNum = (v) => typeof v === "number" && Number.isFinite(v);
const MINUS = "−";
const sign = (v, s, plus) => (+s === 0 ? "" : v < 0 ? MINUS : plus ? "+" : "");

/** Plain figure, e.g. 0.78 or −0.28 (a true minus). */
export const fNum = (v, d = 2) => { if (!isNum(v)) return "–"; const s = Math.abs(v).toFixed(d); return sign(v, s, false) + s; };
/** Signed figure: +0.14, −0.28. */
export const fSg = (v, d = 2) => { if (!isNum(v)) return "–"; const s = Math.abs(v).toFixed(d); return sign(v, s, true) + s; };
/** Percent from a decimal, one decimal by default: 12.3%. */
export const fPct = (v, d = 1) => { if (!isNum(v)) return "–"; const s = Math.abs(v * 100).toFixed(d); return sign(v, s, false) + s + "%"; };
/** Signed percent: +1.2%, −3.4%. */
export const fSgnPct = (v, d = 1) => { if (!isNum(v)) return "–"; const s = Math.abs(v * 100).toFixed(d); return sign(v, s, true) + s + "%"; };
/** Colour class for a direction (green up, red down); empty for ~0 or missing. */
export const dir = (v) => (!isNum(v) || Math.abs(v) < 5e-4 ? "" : v > 0 ? "up" : "down");
export const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
/** "13 Dec 2026" from an ISO date (as fmtDate in the charts). */
export const fmtDate = (d) => `${+d.slice(8, 10)} ${MONTHS[+d.slice(5, 7) - 1]} ${d.slice(0, 4)}`;
/** "13 Dec" from an ISO date. */
export const dShort = (d) => (d ? `${+d.slice(8, 10)} ${MONTHS[+d.slice(5, 7) - 1]}` : "–");
export const dLong = (d) => (d ? fmtDate(d) : "–");
export const yr = (d) => (d ? d.slice(0, 4) : "");
/** A span of days as "86 d", "7 mo" or "1.4 y". */
export const dur = (days) => (!isNum(days) ? "–" : days < 60 ? `${Math.round(days)} d` : days < 730 ? `${Math.round(days / 30.44)} mo` : `${(days / 365.25).toFixed(1)} y`);
export const thousands = (n) => (isNum(n) ? Math.round(n).toLocaleString("en-US") : "–");

// Two different judgments, never shown as one thing. The test result (VLABEL) is "Passed" for the strategies of
// config/passed.yaml, else the mechanical rule of quantdesk/evidence.py verdict(), which every row keeps as `measured`; the advice is that of the independent review, the audit, or, for tests run after it, of the
// research lead (config/audit_verdicts.yaml, `by: lead`).
export const VLABEL = { pass: "Passed", inconclusive: "Not proven", no_edge: "No edge", lags_benchmark: "Trails benchmark", loses: "Loses" };
export const VORDER = ["pass", "inconclusive", "no_edge", "lags_benchmark", "loses"];
export const VEXPLAIN = {
  pass: "Passed: good enough to try with live prices. It earned after costs in the years it was built on and in the later ones, beat its yardstick in both, held on further data from the market it trades and can be traded as tested. That is not proof: live results have to confirm it.",
  inconclusive: "Not proven: the 95% range is above zero, but at least one other check fails.",
  no_edge: "No edge: the 95% range includes zero (or a change does not beat the unchanged strategy by more than luck).",
  lags_benchmark: "Trails benchmark: nothing is left beyond the market, or it did worse than its benchmark or than the unchanged strategy.",
  loses: "Loses: after costs it earned less than T-bills (older records: it lost money).",
};
export const VCOLOR = { pass: "var(--up)", inconclusive: "var(--text)", no_edge: "var(--sec)", lags_benchmark: "var(--faint)", loses: "var(--down)" };
export const AUDIT = { improve: "worth further work", hold: "stays as it is, no further work planned", retire: "closed, no further work" };
export const TWO_JUDGMENTS = "Test result: Passed by the desk's rule for a live paper trade, else a fixed rule applied to the numbers. Advice: improve (worth further work), hold (stays as it is) or retire (closed), given by an independent review (Audit) or, for tests run after it, by the research lead (Lead). Neither says a strategy is proven.";
/** Who gave the advice: the record's `by` field, "Audit" where it has none. */
export const adviceBy = (a) => (a?.by === "lead" ? "Lead" : "Audit");

/**
 * The advice (audit or lead) as a small square tag: deliberately not like the test result, so it cannot pass for it.
 * A button that opens the verdict, its meaning, the reason, the date and the two judgments; `static: true` is a plain tag.
 */
export function auditTag(a, { static: plain = false } = {}) {
  if (!a?.verdict) return "";
  const v = String(a.verdict), who = adviceBy(a), name = `${who}: ${v}`;
  if (plain) return `<span class="aud ${esc(v)}">${esc(name)}</span>`;
  const text = [AUDIT[v] ? `${v.charAt(0).toUpperCase()}${v.slice(1)}: ${AUDIT[v]}.` : "", a.reason, a.date ? `${who === "Lead" ? "Lead's advice" : "Audit"} dated ${dLong(a.date)}.` : "", TWO_JUDGMENTS].filter(Boolean).join("\n");
  return tip(text, esc(name), { title: name, cls: `aud ${esc(v)}` });
}

export const DSR_EXPLAIN = "The deflated Sharpe asks how likely the result is above zero once every setting tried is counted. It tests against zero, not against the market: simply holding SPY scores about 0.98 in the same kind of test. So a high value alone is not evidence of skill.";
/** A high deflated Sharpe is only highlighted when the return beyond the market is significant as well. */
export const dsrHot = (s) => isNum(s?.deflated_sharpe) && s.deflated_sharpe >= 0.95 && isNum(s.alpha_t) && s.alpha_t >= 2;
/** Records with sharpe_basis "excess" measure the Sharpe ratio above the T-bill; older ones on the total return. */
export const isExcess = (s) => s?.sharpe_basis === "excess";
export const sharpeName = (excess) => (excess ? "Sharpe above T-bill" : "Sharpe, total return");
export const metricName = (s) => (s?.metric === "information_ratio" ? "information ratio" : sharpeName(isExcess(s)));
export const NO_CURVE = "No daily curve: the daily returns of this book would give away prices that the data licence does not allow us to publish.";

/** Why a record has no daily curve. In a private build nothing is held back: then the file is simply not stored yet. */
export const whyNoDaily = (t, what = "") => (t.daily_missing ? `${what || "No daily curve: "}the daily returns of this record have not been stored for the site yet.`
  : what ? `${what}no daily file is published for this record.` : NO_CURVE);

export const STAGES = ["idea", "research", "candidate", "paper", "live", "retired"];
export const STAGE_LABEL = { idea: "Idea", research: "Research", candidate: "Candidate", paper: "Paper", live: "Live", retired: "Retired" };
export const PIPELINE_EXPLAIN = "A strategy moves right only after passing the checks of its stage. No stage before Live trades real money.";
export const METRIC = { sharpe: "Sharpe ratio", information_ratio: "Information ratio" };

/** The test result as a small tag with a colour dot (not a button: .pill is one in this design). */
export const pill = (v, prefix = "") => `<span class="vt ${esc(v)}"><i></i>${prefix}${esc(VLABEL[v] || v)}</span>`;
export const stagePill = (s) => `<span class="vt stage">${esc(STAGE_LABEL[s] || s || "Research")}</span>`;

/** Research families are free text ("meanrev_index", "Pairs", ...): one display label per kind. */
const FAMILY = {
  pairs: "Pairs", "pairs auto": "Pairs",
  "mean reversion": "Mean reversion", "meanrev index": "Mean reversion", "residual reversal": "Mean reversion", reversal: "Mean reversion",
  opening: "Opening range", "opening range": "Opening range",
  qullamaggie: "Breakout swing", "breakout swing": "Breakout swing",
  "momentum swing": "Momentum", "momentum pullback": "Momentum", "trend pullback": "Momentum", "momentum rotation": "Momentum", momentum: "Momentum",
  "vix overlay": "VIX", "vix regime": "VIX", "vix spike": "VIX", "vix vrp": "VIX",
};
export function famLabel(f) {
  const k = String(f || "").toLowerCase().replace(/_/g, " ").trim();
  if (FAMILY[k]) return FAMILY[k];
  return k ? k.charAt(0).toUpperCase() + k.slice(1) : "Other";
}
/** A short universe label for filters and the small line under a name. */
export function uniLabel(u) {
  const s = String(u || "");
  if (!s) return "Unspecified";
  if (/DAX/i.test(s)) return /S&P 500|Nasdaq/i.test(s) ? "Several markets" : "DAX"; // a book of books is not a DAX rule
  if (/S&P 500|SP500/i.test(s)) return "S&P 500";
  if (/common stocks|US stocks/i.test(s)) return "US stocks";
  if (/Nasdaq/i.test(s)) return "Nasdaq-100";
  if (/ETF|\b(SPY|QQQ|IWM|DIA)\b/.test(s)) return "ETFs";
  const w = s.split(/[\s,:;(]+/).filter(Boolean).slice(0, 3).join(" ");
  return w.length > 22 ? `${w.slice(0, 21)}…` : w;
}

/** "Book · Momentum rotation" is shown as "Momentum rotation". */
export const shortName = (n) => String(n).split("·").pop().trim();

/** How strong the proof is: the checks of quantdesk/evidence.py verdict(), for the figures a record has. Not the rule for "Passed". */
export function checksOf(s) {
  const out = [];
  const m = metricName(s);
  const add = (ok, text, key, value = "") => out.push({ ok, text, key, value });
  if (isNum(s.point)) add(s.point > 0, `its ${m} is ${fSg(s.point)} (needs to be above 0)`, "zero", fSg(s.point));
  if (isNum(s.against_base?.diff_lo)) add(s.against_base.diff_lo > 0, "its gain over the unchanged strategy is within what luck explains", "base", fSg(s.against_base.diff_lo));
  if (isNum(s.lo)) add(s.lo > 0, `the lower end of its 95% range is ${fSg(s.lo)} (needs to be above 0)`, "range", fSg(s.lo));
  if (isNum(s.double_cost)) add(s.double_cost > 0, `at double cost its ${m} is ${fSg(s.double_cost)} (needs to stay above 0)`, "cost", fSg(s.double_cost));
  if (isNum(s.deflated_sharpe)) add(s.deflated_sharpe >= 0.95, `its deflated Sharpe is ${fNum(s.deflated_sharpe)} (needs 0.95)`, "dsr", fNum(s.deflated_sharpe));
  if (isNum(s.alpha_t)) add(s.alpha_t >= 2, `its return beyond the market has t = ${fNum(s.alpha_t, 1)} (needs 2)`, "t", fNum(s.alpha_t, 1));
  if (isNum(s.holdout?.point)) add(s.holdout.point > 0, `the later years do not confirm it (${fSg(s.holdout.point)})`, "later", fSg(s.holdout.point));
  if (s.tradable === false) add(false, "it cannot be traded as tested", "tradable", "no");
  if (s.selection === "frozen_in_sample") add(false, "its settings were chosen on the years shown", "settings", "in sample");
  return out;
}

// ------------------------------------------------------------------ small components (css: research.css)
let seq = 0;
const plainText = (html) => String(html).replace(/<[^>]+>/g, "").replace(/"/g, "&quot;");

/** The (i) that opens the html of the element `id`. `title` is plain text. */
export const infoBtn = (id, title = "Explanation") =>
  `<button type="button" class="info-btn" data-info="${esc(id)}" data-info-title="${esc(title)}" aria-label="Explain ${esc(title)}" aria-expanded="false">i</button>`;
// same, for a label that is already html
const iButton = (label, id) =>
  `<button type="button" class="info-btn" data-info="${id}" data-info-title="${plainText(label)}" aria-label="Explain ${plainText(label)}" aria-expanded="false">i</button>`;

/** Section head: title (plain text), an (i) when `info` (html) is given, then `meta` and `right` (html). */
export function head(title, { meta = "", info = "", right = "" } = {}) {
  const id = info ? `rs-i${++seq}` : "";
  return `<div class="rs-h"><h3>${esc(title)}</h3>${info ? infoBtn(id, title) : ""}${meta || right ? `<span class="rs-meta">${meta ? `<span>${meta}</span>` : ""}${right}</span>` : ""}</div>` +
    (info ? `<div class="info" id="${id}">${info}</div>` : "");
}
/** A surface inside a view: head and body (html). */
export const card = (title, body, { meta = "", info = "", right = "", cls = "" } = {}) =>
  `<section class="rs-card${cls ? ` ${cls}` : ""}">${head(title, { meta, info, right })}${body}</section>`;
/** Quiet empty state. */
export const none = (msg) => `<p class="rs-none">${esc(msg)}</p>`;

/** Text one tap away: a "label" line that opens what is under it. */
export function disclose(label, html, { cls = "", open = false } = {}) {
  return `<details class="disc${cls ? ` ${cls}` : ""}"${open ? " open" : ""}><summary><span>${label}</span>${icon("chev-down", 16)}</summary><div class="disc-b">${html}</div></details>`;
}

/**
 * A strip of figures. Each tile: label with an (i), the figure, a small line.
 * items: [{k, v, s, klass, info}]. cap: a phone shows that many tiles and a button for the rest. notes: html under "Notes".
 */
export function figStrip(id, items, cols = "", { cap = 0, notes = "" } = {}) {
  const grp = `${id}-figs`;
  const tile = (it, i) => {
    const cut = capCls(i, items.length, cap || undefined);
    const iid = `${id}-i${i}`;
    return `<div class="kf${cut ? ` ${cut}" data-grp="${grp}` : ""}"><div class="kf-k"><span>${it.k}</span>${it.info ? iButton(it.k, iid) : ""}</div><div class="kf-v ${it.klass || ""}">${it.v}</div>${it.s ? `<div class="kf-s">${it.s}</div>` : ""}${it.info ? `<div class="info" id="${iid}">${it.info}</div>` : ""}</div>`;
  };
  const btn = cap ? more(grp, items.length, items.length, { phone: cap, label: `All figures (${items.length})`, less: "Fewer figures" }) : "";
  return `<div class="kfw" id="${id}"><div class="kfs ${cols}">${items.map(tile).join("")}</div>${btn ? `<div class="more-wrap kf-more">${btn}</div>` : ""}${notes ? disclose("Notes", notes, { cls: "kf-notes" }) : ""}</div>`;
}

/**
 * A table with optional per-row explanation behind an (i). rows: [{cells: [html], info?, cls?, grp?}]
 * fold: how it fits a phone without scrolling sideways. { 4: 1 } puts column 4 in small type under column 1, its
 * head under that head; { 5: [0, (html) => "ends " + html] } with words of its own (and no head); { 6: null }
 * leaves a column to wider screens. Several under one column share its small line.
 */
export function table({ head: cols, rows, cls = "", align = null, fold = null }) {
  const al = (i) => (align ? align[i] : i === 0 ? "l" : "r");
  const gone = (i) => (fold && i in fold ? " t-wide" : ""); // off the phone, as a column
  const kids = cols.map((_, j) => Object.keys(fold || {}).filter((i) => fold[i] != null && [fold[i]].flat()[0] === j).map(Number));
  const under = (cells, j, isHead) => {
    const parts = kids[j].map((i) => { const say = Array.isArray(fold[i]) ? fold[i][1] : null; return !cells[i] || (isHead && say) ? "" : say ? say(cells[i]) : cells[i]; }).filter(Boolean);
    return parts.length ? `<small class="t-un">${parts.map((x) => `<span>${x}</span>`).join(" · ")}</small>` : "";
  };
  const cell = (r, c, i) => {
    const first = i ? "" : " stick1";
    if (i || !r.info) return `<td class="t${al(i)}${first}${gone(i)} ${i ? "n" : ""}">${c}${under(r.cells, i)}</td>`;
    const id = `rs-t${++seq}`;
    return `<td class="t${al(i)}${first}">${c}${iButton(c, id)}<div class="info" id="${id}">${r.info}</div>${under(r.cells, i)}</td>`;
  };
  return `<div class="scroll-x tbw"><table class="tb ${cls}${fold ? " t-fold" : ""}"><thead><tr>${cols.map((h, i) => `<th class="t${al(i)}${i ? "" : " stick1"}${gone(i)}">${h}${under(cols, i, true)}</th>`).join("")}</tr></thead><tbody>${rows.map((r) => `<tr class="${r.cls || ""}"${r.grp ? ` data-grp="${r.grp}"` : ""}>${r.cells.map((c, i) => cell(r, c, i)).join("")}</tr>`).join("")}</tbody></table></div>`;
}

/** Strategy vs benchmark as two thin bars on one scale, around a zero line. */
export function pairBars(a, b, max) {
  const w = (v) => (isNum(v) ? Math.min(50, (Math.abs(v) / max) * 50) : 0);
  const bar = (v, k) => (isNum(v) ? `<i class="${k} ${v < 0 ? "neg" : ""}" style="${v < 0 ? `right:50%` : `left:50%`};width:${w(v).toFixed(1)}%"></i>` : "");
  return `<span class="pb2" aria-hidden="true">${bar(a, "s")}${bar(b, "b")}</span>`;
}

/** Copy to clipboard; false when the browser refuses. */
export async function copyText(text) {
  try { await navigator.clipboard.writeText(text); return true; } catch { return false; }
}

/** Neutral line sparkline that fills its container width. */
export function spark(values, color = "var(--sec)", h = 28) {
  const v = (values || []).filter((x) => x != null);
  if (v.length < 2) return "";
  const w = 100;
  const lo = Math.min(...v), hi = Math.max(...v);
  const line = v.map((p, i) => `${((i / (v.length - 1)) * w).toFixed(2)},${(h - 2 - ((p - lo) / (hi - lo || 1)) * (h - 4)).toFixed(2)}`).join(" ");
  return `<svg class="spk" viewBox="0 0 ${w} ${h}" preserveAspectRatio="none" aria-hidden="true"><polyline points="${line}" fill="none" stroke="${color}" stroke-width="1.5" vector-effect="non-scaling-stroke" stroke-linejoin="round"/></svg>`;
}

/** A result on a common axis: the dot, its 95% range and the zero mark. {point, lo, hi, metric?}, axis min and max. */
export function dotRange(s, min, max, big = false) {
  if (!isNum(s?.point) || !isNum(min) || !isNum(max) || max === min) return `<span class="iv${big ? " big" : ""}"></span>`;
  const pos = (v) => Math.max(0, Math.min(100, ((v - min) / (max - min)) * 100));
  const l = isNum(s.lo) ? s.lo : s.point, h = isNum(s.hi) ? s.hi : s.point;
  return `<span class="iv${big ? " big" : ""}" style="--zero:${pos(0).toFixed(2)}%" role="img" aria-label="${esc(METRIC[s.metric] || "Result")} ${fNum(s.point)}, 95% range ${fNum(l)} to ${fNum(h)}"><u style="left:${pos(l).toFixed(2)}%;width:${(pos(h) - pos(l)).toFixed(2)}%"></u><i style="left:${pos(s.point).toFixed(2)}%"></i></span>`;
}
