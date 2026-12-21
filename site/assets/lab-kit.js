// Shared helpers of the research desk (overview and tearsheet): number formats, labels, small components.
// Nothing here ever prints "undefined" or "NaN": a missing figure is a dash.
import { esc } from "./util.js";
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

export const VLABEL = { pass: "Passed", inconclusive: "Not proven", no_edge: "No edge", lags_benchmark: "Trails benchmark", loses: "Loses" };
export const VORDER = ["pass", "inconclusive", "no_edge", "lags_benchmark", "loses"];
export const VEXPLAIN = {
  pass: "Passed: the 95% range sits above zero, the result stays positive at double cost, and the deflated Sharpe is 0.95 or more.",
  inconclusive: "Not proven: positive, but at least one of the three checks fails.",
  no_edge: "No edge: the 95% range straddles zero, so luck explains the result as well as skill.",
  lags_benchmark: "Trails benchmark: it earned less than simply holding its benchmark.",
  loses: "Loses: negative after costs, with most of the range below zero.",
};
export const STAGES = ["idea", "research", "candidate", "paper", "live", "retired"];
export const STAGE_LABEL = { idea: "Idea", research: "Research", candidate: "Candidate", paper: "Paper", live: "Live", retired: "Retired" };
export const METRIC = { sharpe: "Sharpe ratio", information_ratio: "Information ratio" };

export const pill = (v) => `<span class="pill ${esc(v)}"><i></i>${esc(VLABEL[v] || v)}</span>`;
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
  if (/DAX/i.test(s)) return "DAX";
  if (/S&P 500|SP500/i.test(s)) return "S&P 500";
  if (/common stocks|US stocks/i.test(s)) return "US stocks";
  if (/Nasdaq/i.test(s)) return "Nasdaq-100";
  if (/ETF|\b(SPY|QQQ|IWM|DIA)\b/.test(s)) return "ETFs";
  const w = s.split(/[\s,:;(]+/).filter(Boolean).slice(0, 3).join(" ");
  return w.length > 22 ? `${w.slice(0, 21)}…` : w;
}

/** The three checks of a pass, with how far a strategy is from each (null when the figure is missing). */
export function checksOf(s) {
  const out = [];
  const m = s.metric === "information_ratio" ? "information ratio" : "Sharpe";
  if (isNum(s.lo)) out.push({ ok: s.lo > 0, text: `the lower end of its 95% range is ${fSg(s.lo)} (needs to be above 0)`, gap: Math.max(0, -s.lo) });
  if (isNum(s.double_cost)) out.push({ ok: s.double_cost > 0, text: `at double cost its ${m} is ${fSg(s.double_cost)} (needs to stay above 0)`, gap: Math.max(0, -s.double_cost) });
  if (isNum(s.deflated_sharpe)) out.push({ ok: s.deflated_sharpe >= 0.95, text: `the deflated Sharpe is ${fNum(s.deflated_sharpe)} (needs 0.95)`, gap: Math.max(0, 0.95 - s.deflated_sharpe) });
  return out;
}

// ------------------------------------------------------------------ figure grids with one shared explanation
/**
 * A strip of figures separated by hairlines. Each tile: label with an (i), the figure, a small line.
 * items: [{k, v, s, klass, info}]; bindFigs(root) makes the (i) open the explanation of that tile under the strip.
 */
export function figStrip(id, items, cols = "") {
  return `<div class="kfw" id="${id}"><div class="kfs ${cols}">${items.map((it, i) => `<div class="kf"><div class="kk"><span>${it.k}</span>${it.info ? `<button class="info-btn" data-fig="${i}" aria-label="Explain ${esc(String(it.k).replace(/<[^>]+>/g, ""))}">i</button>` : ""}</div><div class="kv ${it.klass || ""}">${it.v}</div>${it.s ? `<div class="ks">${it.s}</div>` : ""}</div>`).join("")}</div><div class="kfi info" hidden></div></div>`;
}
export function bindFigs(root, id, items) {
  const w = root.querySelector(`#${id}`);
  if (!w) return;
  const box = w.querySelector(".kfi");
  w.addEventListener("click", (e) => {
    const b = e.target.closest("button[data-fig]");
    if (!b) return;
    const open = b.classList.contains("on");
    w.querySelectorAll("button[data-fig]").forEach((x) => x.classList.remove("on"));
    if (open) { box.classList.remove("show"); box.hidden = true; return; }
    b.classList.add("on");
    box.innerHTML = `<b>${b.closest(".kk").firstElementChild.textContent}.</b> ${items[+b.dataset.fig].info}`;
    box.hidden = false; box.classList.add("show");
  });
}

/** A table with optional per-row explanation (tap a row with an (i)). rows: [{cells: [html], info?, cls?}] */
export function table({ head, rows, cls = "", align = null }) {
  const n = head.length;
  const al = (i) => (align ? align[i] : i === 0 ? "l" : "r");
  return `<div class="scroll-x tbw"><table class="tb ${cls}"><thead><tr>${head.map((h, i) => `<th class="t${al(i)}">${h}</th>`).join("")}</tr></thead><tbody>${rows.map((r) => `<tr class="${r.info ? "hx" : ""} ${r.cls || ""}">${r.cells.map((c, i) => `<td class="t${al(i)} ${i ? "n" : ""}">${c}${i === 0 && r.info ? `<span class="ih" aria-hidden="true">i</span>` : ""}</td>`).join("")}</tr>${r.info ? `<tr class="tx"><td colspan="${n}">${r.info}</td></tr>` : ""}`).join("")}</tbody></table></div>`;
}
export function bindTable(root) {
  root.addEventListener("click", (e) => {
    const tr = e.target.closest("tr.hx");
    if (!tr || !root.contains(tr)) return;
    tr.classList.toggle("open");
    tr.nextElementSibling?.classList.toggle("show");
  });
}

/** "Show all (N)" for long lists: the first `n` rows are visible, the rest unhide. */
export function more(id, total, n) {
  return total > n ? `<button class="more-btn" data-more="${id}">Show all ${total}</button>` : "";
}
export function bindMore(root) {
  root.querySelectorAll("button[data-more]").forEach((b) => {
    b.onclick = () => {
      const open = b.dataset.open !== "1";
      b.dataset.open = open ? "1" : "0";
      root.querySelectorAll(`[data-grp="${b.dataset.more}"]`).forEach((n) => n.classList.toggle("hid", !open));
      b.textContent = open ? "Show fewer" : `Show all ${b.dataset.total || ""}`.trim();
    };
  });
}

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
