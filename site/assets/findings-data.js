// Everything the desk has tested: loading and the rules that filter, group and word it (quantdesk/findings.py).
import { getJSON, esc } from "./util.js";

const optional = (p) => getJSON(`data/${p}`).catch(() => null);
/** The index: one short row per test, newest first. */
export const loadFindings = () => optional("findings.json").then((d) => (d?.schema === 1 ? d : null));
/** One test in full; rejects when this build does not hold it. */
export const loadFinding = (id) => getJSON(`data/findings/${encodeURIComponent(id)}.json`);
export const loadSearch = () => optional("findings-search.json");
export const loadDocuments = () => optional("findings-documents.json");

/** The rows with a result or a run under way; ideas nobody tested are apart. */
export const tested = (found) => (found?.tests || []).filter((r) => r.outcome !== "untested");

// the dots of the test results (.vt in research.css): bright, open; grey, a measurement; dim, no gain shown
const DOT = { passed: "pass", promising: "", open: "inconclusive", faded: "", measured: "no_edge", failed: "", running: "run", untested: "none" };
export const outcomeTag = (found, key) => `<span class="vt fd-${esc(key)} ${DOT[key] || ""}"><i></i>${esc(found?.outcomes?.[key] || key)}</span>`;

const words = (q) => String(q || "").toLowerCase().split(/\s+/).filter(Boolean);
/** Does a text hold every word of the query? */
export const holds = (q, ...texts) => {
  const hay = texts.filter(Boolean).join(" ").toLowerCase();
  return words(q).every((w) => hay.includes(w));
};

/** `outcome` "all" leaves out the ideas nobody tested, unless something is searched for. */
export function filterTests(found, { outcome = "all", family = "all", q = "" } = {}) {
  return (found?.tests || []).filter((r) => (outcome === "all" ? r.outcome !== "untested" || !!q.trim() : r.outcome === outcome)
    && (family === "all" || r.family === family)
    && holds(q, r.title, r.plain, r.idea, r.asset, r.why, r.id, found.families?.[r.family], found.outcomes?.[r.outcome]));
}

/** [{key, rows}] in the order of the rows. */
export function groupBy(rows, keyOf) {
  const out = [];
  for (const r of rows) {
    const key = keyOf(r);
    if (out.at(-1)?.key !== key) out.push({ key, rows: [] });
    out.at(-1).rows.push(r);
  }
  return out;
}

/** A figure of a test as text: a share as a percentage, everything else in its own unit with a true minus. */
export function figure(v, fraction = false) {
  if (typeof v !== "number") return "–";
  const x = fraction ? v * 100 : v, a = Math.abs(x);
  const s = fraction ? a.toFixed(2) : String(a && a < 0.01 ? Number(a.toPrecision(1)) : Math.round(a * 100) / 100);
  return `${x < 0 && Number(s) !== 0 ? "−" : ""}${s}${fraction ? "%" : ""}`;
}

/** The axis for a figure and its range: zero is always on it, with some room at both ends. */
export function axisFor(h) {
  const all = [0, h.value, h.lo, h.hi].filter((v) => typeof v === "number");
  const lo = Math.min(...all), hi = Math.max(...all), pad = (hi - lo) * 0.08 || 1;
  return [lo - pad, hi + pad];
}
