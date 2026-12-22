// Shared helpers of the research desk (overview and tearsheet): number formats, labels, small components.
// Nothing here ever prints "undefined" or "NaN": a missing figure is a dash.
import { esc, tip } from "./util.js";
import { icon } from "./icons.js";
import { fmtDate } from "./charts.js";

export { fmtDate };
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
/** "13 Dec" from an ISO date. */
export const dShort = (d) => (d ? `${+d.slice(8, 10)} ${MONTHS[+d.slice(5, 7) - 1]}` : "–");
export const dLong = (d) => (d ? fmtDate(d) : "–");
export const yr = (d) => (d ? d.slice(0, 4) : "");
/** A span of days as "86 d", "7 mo" or "1.4 y". */
export const dur = (days) => (!isNum(days) ? "–" : days < 60 ? `${Math.round(days)} d` : days < 730 ? `${Math.round(days / 30.44)} mo` : `${(days / 365.25).toFixed(1)} y`);
export const thousands = (n) => (isNum(n) ? Math.round(n).toLocaleString("en-US") : "–");

// Two different judgments, never shown as one thing. The test result (VLABEL) is the mechanical rule of
// quantdesk/evidence.py verdict(); the audit verdict is the advice of the independent review (config/audit_verdicts.yaml).
export const VLABEL = { pass: "Passed", inconclusive: "Not proven", no_edge: "No edge", lags_benchmark: "Trails benchmark", loses: "Loses" };
export const VORDER = ["pass", "inconclusive", "no_edge", "lags_benchmark", "loses"];
export const VEXPLAIN = {
  pass: "Passed: every check is met: the 95% range is above zero, the result survives double cost, the deflated Sharpe is 0.95 or more, the return beyond the market is significant (t of 2 or more), later years confirm it, it can be traded and its settings were not chosen on the years shown. Past data only, so it is not proof.",
  inconclusive: "Not proven: the 95% range is above zero, but at least one other check fails.",
  no_edge: "No edge: the 95% range includes zero (or a change does not beat the unchanged strategy by more than luck).",
  lags_benchmark: "Trails benchmark: nothing is left beyond the market, or it did worse than its benchmark or than the unchanged strategy.",
  loses: "Loses: after costs it earned less than T-bills (older records: it lost money).",
};
export const AUDIT = { improve: "worth further work", hold: "stays as it is, no further work planned", retire: "closed, no further work" };
export const TWO_JUDGMENTS = "Test result: a fixed rule applied to the numbers. Audit: the advice of an independent review: improve (worth further work), hold (stays as it is) or retire (closed). Neither says a strategy is proven.";
/**
 * The audit verdict as a small square tag: deliberately not a pill, so it cannot pass for the test result.
 * A button that opens the verdict, its meaning, the reason, the date and the two judgments; `static: true` is a plain tag.
 */
export function auditTag(a, { static: plain = false } = {}) {
  if (!a?.verdict) return "";
  const v = String(a.verdict), name = `Audit: ${v}`;
  if (plain) return `<span class="aud ${esc(v)}">${esc(name)}</span>`;
  const text = [AUDIT[v] ? `${v.charAt(0).toUpperCase()}${v.slice(1)}: ${AUDIT[v]}.` : "", a.reason, a.date ? `Audit dated ${dLong(a.date)}.` : "", TWO_JUDGMENTS].filter(Boolean).join("\n");
  return tip(text, esc(name), { title: name, cls: `plain aud ${esc(v)}` });
}

export const DSR_EXPLAIN = "The deflated Sharpe asks how likely the result is above zero once every setting tried is counted. It tests against zero, not against the market: simply holding SPY scores about 0.98 in the same kind of test. So a high value alone is not evidence of skill.";
/** A high deflated Sharpe is only highlighted when the return beyond the market is significant as well. */
export const dsrHot = (s) => isNum(s?.deflated_sharpe) && s.deflated_sharpe >= 0.95 && isNum(s.alpha_t) && s.alpha_t >= 2;
/** Records with sharpe_basis "excess" measure the Sharpe ratio above the T-bill; older ones on the total return. */
export const isExcess = (s) => s?.sharpe_basis === "excess";
export const sharpeName = (excess) => (excess ? "Sharpe above T-bill" : "Sharpe, total return");
export const metricName = (s) => (s?.metric === "information_ratio" ? "information ratio" : sharpeName(isExcess(s)));
export const NO_CURVE = "No daily curve: the daily returns of this book would give away prices that the data licence does not allow us to publish.";

export const STAGES = ["idea", "research", "candidate", "paper", "live", "retired"];
export const STAGE_LABEL = { idea: "Idea", research: "Research", candidate: "Candidate", paper: "Paper", live: "Live", retired: "Retired" };
export const METRIC = { sharpe: "Sharpe ratio", information_ratio: "Information ratio" };

export const pill = (v, prefix = "") => `<span class="pill ${esc(v)}"><i></i>${prefix}${esc(VLABEL[v] || v)}</span>`;
export const stagePill = (s) => `<span class="pill stage">${esc(STAGE_LABEL[s] || s || "Research")}</span>`;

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

/** The checks of a pass as quantdesk/evidence.py verdict() applies them, for the figures a record has. */
export function checksOf(s) {
  const out = [];
  const m = metricName(s);
  const add = (ok, text) => out.push({ ok, text });
  if (isNum(s.point)) add(s.point > 0, `its ${m} is ${fSg(s.point)} (needs to be above 0)`);
  if (isNum(s.against_base?.diff_lo)) add(s.against_base.diff_lo > 0, "its gain over the unchanged strategy is within what luck explains");
  if (isNum(s.lo)) add(s.lo > 0, `the lower end of its 95% range is ${fSg(s.lo)} (needs to be above 0)`);
  if (isNum(s.double_cost)) add(s.double_cost > 0, `at double cost its ${m} is ${fSg(s.double_cost)} (needs to stay above 0)`);
  if (isNum(s.deflated_sharpe)) add(s.deflated_sharpe >= 0.95, `its deflated Sharpe is ${fNum(s.deflated_sharpe)} (needs 0.95)`);
  if (isNum(s.alpha_t)) add(s.alpha_t >= 2, `its return beyond the market has t = ${fNum(s.alpha_t, 1)} (needs 2)`);
  if (isNum(s.holdout?.point)) add(s.holdout.point > 0, `the later years do not confirm it (${fSg(s.holdout.point)})`);
  if (s.tradable === false) add(false, "it cannot be traded as tested");
  if (s.selection === "frozen_in_sample") add(false, "its settings were chosen on the years shown");
  return out;
}

// ------------------------------------------------------------------ figure grids, tables, long lists
const plainText = (html) => String(html).replace(/<[^>]+>/g, "").replace(/"/g, "&quot;");
const iButton = (label, attr) => `<button type="button" class="info-btn" ${attr} aria-label="Explain ${plainText(label)}" aria-expanded="false">i</button>`;

/** Text one tap away: a "label" line that opens what is under it. */
export function disclose(label, html, { cls = "" } = {}) {
  return `<details class="disc${cls ? ` ${cls}` : ""}"><summary><span>${label}</span>${icon("chev-down", 16)}</summary><div class="disc-b">${html}</div></details>`;
}

/**
 * A strip of figures separated by hairlines. Each tile: label with an (i), the figure, a small line.
 * items: [{k, v, s, klass, info}]. cap: a phone shows that many tiles and a button for the rest. notes: html under "Notes".
 */
export function figStrip(id, items, cols = "", { cap = 0, notes = "" } = {}) {
  const grp = `${id}-figs`;
  const tile = (it, i) => {
    const cut = capCls(i, items.length, cap || undefined);
    return `<div class="kf${cut ? ` ${cut}" data-grp="${grp}` : ""}"><div class="kk"><span>${it.k}</span>${it.info ? iButton(it.k, `data-fig="${i}"`) : ""}</div><div class="kv ${it.klass || ""}">${it.v}</div>${it.s ? `<div class="ks">${it.s}</div>` : ""}${it.info ? `<div class="info">${it.info}</div>` : ""}</div>`;
  };
  const btn = cap ? more(grp, items.length, items.length, { phone: cap, label: `All figures (${items.length})`, less: "Fewer figures" }) : "";
  return `<div class="kfw" id="${id}"><div class="kfs ${cols}">${items.map(tile).join("")}</div>${btn ? `<div class="more-wrap kf-more">${btn}</div>` : ""}${notes ? disclose("Notes", notes, { cls: "kf-notes" }) : ""}</div>`;
}
export function bindFigs() {} // the (i) buttons are delegated (util.js)

/** A table with optional per-row explanation behind an (i). rows: [{cells: [html], info?, cls?, grp?}] */
let rowInfo = 0;
export function table({ head, rows, cls = "", align = null }) {
  const al = (i) => (align ? align[i] : i === 0 ? "l" : "r");
  const cell = (r, c, i) => {
    if (i || !r.info) return `<td class="t${al(i)} ${i ? "n" : ""}">${c}</td>`;
    const id = `ti-${++rowInfo}`;
    return `<td class="t${al(i)}">${c}${iButton(c, `data-info="${id}" data-info-title="${plainText(c)}"`)}<div class="info" id="${id}">${r.info}</div></td>`;
  };
  return `<div class="scroll-x tbw"><table class="tb ${cls}"><thead><tr>${head.map((h, i) => `<th class="t${al(i)}">${h}</th>`).join("")}</tr></thead><tbody>${rows.map((r) => `<tr class="${r.cls || ""}"${r.grp ? ` data-grp="${r.grp}"` : ""}>${r.cells.map((c, i) => cell(r, c, i)).join("")}</tr>`).join("")}</tbody></table></div>`;
}
export function bindTable() {} // the (i) buttons are delegated (util.js)

/** Class of list item k when `n` items show, or only `phone` items on a phone. */
export function capCls(k, n, phone) {
  return k >= n ? "hid" : phone != null && k >= phone ? "hid-p" : "";
}
/** "Show all N" under a capped list; the items carry data-grp="id" and their capCls(). Empty when nothing is cut. */
export function more(id, total, n, { phone, label = `Show all ${total}`, less = "Show fewer" } = {}) {
  const wide = total > n;
  if (!wide && !(phone != null && total > phone)) return "";
  return `<button type="button" class="more-btn${wide ? "" : " p-only"}" data-more="${id}" data-total="${total}" data-label="${label}" data-less="${less}" aria-expanded="false">${label}</button>`;
}
export function bindMore() {} // delegated (util.js)

/** Strategy vs benchmark as two thin bars on one scale, around a zero line. */
export function pairBars(a, b, max) {
  const w = (v) => (isNum(v) ? Math.min(50, (Math.abs(v) / max) * 50) : 0);
  const bar = (v, k) => (isNum(v) ? `<i class="${k} ${v < 0 ? "neg" : ""}" style="${v < 0 ? `right:50%` : `left:50%`};width:${w(v).toFixed(1)}%"></i>` : "");
  return `<span class="pb2" aria-hidden="true">${bar(a, "s")}${bar(b, "b")}</span>`;
}

/** Copy to clipboard; falls back to selecting the text. */
export async function copyText(text) {
  try { await navigator.clipboard.writeText(text); return true; } catch { return false; }
}
