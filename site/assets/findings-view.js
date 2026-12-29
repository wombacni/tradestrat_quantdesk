// All tests: every test of the desk, the strategy search and the documents, as three parts of one view, and
// the views of a single test (#/research/t/<id>) and a single idea of the search (#/research/c/<key>).
import { registerView } from "./router.js";
import { $, esc, card, disclose, dotRange, fmtDate, thousands } from "./lab-kit.js";
import { icon } from "./icons.js";
import { failed } from "./tiles.js";
import {
  loadFindings, loadFinding, loadSearch, loadDocuments, tested, outcomeTag, filterTests, groupBy, holds, figure, axisFor,
} from "./findings-data.js";

const BASE = "#/research/tests";
const FIRST = 24; // rows before "Show all"
const PARTS = [["", "Tests"], ["search", "Strategy search"], ["documents", "Documents"]];
const HINT = { "": "Search the tests", search: "Search the ideas", documents: "Search the documents" };
// kept while the page is open, so that Back from a test finds the list as it was left
const ui = { "": { q: "", pick: "all", family: "all", all: false }, search: { q: "", pick: "all", all: false }, documents: { q: "", pick: "all", all: false } };

const enc = encodeURIComponent;
const ext = (label, href, cls = "") => `<a class="pill ${cls}" href="${esc(href)}" target="_blank" rel="noopener">${esc(label)}${icon("external", 14)}</a>`;
const para = (text) => (text ? `<p>${esc(text)}</p>` : "");
const facts = (rows) => `<dl class="fd-dl">${rows.filter(([, v]) => v).map(([k, v]) => `<div><dt>${esc(k)}</dt><dd>${esc(v)}</dd></div>`).join("")}</dl>`;
const nothing = (what) => `<p class="rs-none">${what}</p>`;
const count = (n, one, many = `${one}s`) => `${thousands(n)} ${n === 1 ? one : many}`;

// ------------------------------------------------------------------ the list: tests
const testRow = (found, r) => `<a class="lrow fd-row" href="#/research/t/${enc(r.id)}"><span class="fd-main"><b>${esc(r.title)}</b><span>${esc(r.plain)}</span></span><span class="fd-tag">${outcomeTag(found, r.outcome)}${r.why ? `<small>${esc(r.why)}</small>` : ""}</span></a>`;

/** Rows under headings, cut after FIRST of them. */
function grouped(rows, keyOf, headOf, rowOf, all) {
  const shown = all ? rows : rows.slice(0, FIRST);
  return groupBy(shown, keyOf).map((g) => `<section class="fd-group"><h3>${headOf(g.key)}</h3><div class="list">${g.rows.map(rowOf).join("")}</div></section>`).join("")
    + (rows.length > shown.length ? `<button type="button" class="more-btn fd-all">Show all ${rows.length}</button>` : "");
}

export function testsHtml(found, st) {
  const rows = filterTests(found, { outcome: st.pick, family: st.family, q: st.q });
  if (!rows.length) return nothing("No test matches. Try fewer words.");
  return grouped(rows, (r) => r.date || "", (d) => (d ? fmtDate(d) : "Ideas from the literature, never tested"), (r) => testRow(found, r), st.all);
}

// ------------------------------------------------------------------ the list: strategy search
const ideaRow = (r) => `<a class="lrow fd-row" href="#/research/c/${enc(r.key)}"><span class="fd-main"><b>${esc(r.name)}</b><span>${esc(r.idea || "")}</span></span><span class="fd-tag"><span class="vt fd-${esc(r.status)}"><i></i>${esc(r.label)}</span></span></a>`;

export function searchHtml(data, st) {
  const rows = data.rows.filter((r) => (st.pick === "all" || r.status === st.pick) && holds(st.q, r.name, r.ids, r.idea, r.last, r.section, r.label, r.tested));
  const list = rows.length ? grouped(rows, (r) => r.section, esc, ideaRow, st.all) : nothing("No idea matches. Try fewer words.");
  const areas = data.areas.map((a) => `<div class="fd-area"><b>${a.url ? `<a href="${esc(a.url)}" target="_blank" rel="noopener">${esc(a.name)}${icon("external", 13)}</a>` : esc(a.name)}</b><span>${esc(a.lesson)}</span></div>`).join("");
  return `${list}${areas ? card("What each area taught", areas, { cls: "fd-areas", meta: `${data.areas.length} areas` }) : ""}`;
}

// ------------------------------------------------------------------ the list: documents
const docRow = ([title, path], repo) => `<a class="fd-doc" href="${esc(repo + path)}" target="_blank" rel="noopener"><b>${esc(title)}</b><small class="mono">${esc(path)}</small></a>`;

export function documentsHtml(groups, st, repo) {
  const hits = groups.map((g) => ({ ...g, pages: g.pages.filter(([t, p]) => holds(st.q, t, p, g.group)) })).filter((g) => g.pages.length);
  if (!hits.length) return nothing("No document matches. Try fewer words.");
  return `<div class="fd-docs">${hits.map((g) => disclose(`${esc(g.group)} <span class="mono">${g.pages.length}</span>`, g.pages.map((p) => docRow(p, repo)).join(""), { open: !!st.q.trim() })).join("")}</div>`;
}

// ------------------------------------------------------------------ the view with its three parts
function headline(part, found, search, docs) {
  if (part === "search") return `<p class="say">${count(search.rows.length, "group")} of ideas searched, none proven.</p><p class="fd-note">A quick look at many ideas on the older years only, end of December 2026. "First look" is the figure that made an idea interesting, "last look" the one after the strictest check. The last one counts. ${`<a class="go" href="${esc(search.url)}" target="_blank" rel="noopener">The catalogue, with a summary in German</a>`}</p>`;
  if (part === "documents") return `<p class="say">${count(docs.reduce((a, g) => a + g.pages.length, 0), "document")} on GitHub.</p><p class="fd-note">Results, plans, rules and data sheets as they were written. They open on GitHub.</p>`;
  const n = tested(found).length, passed = found.counts.passed;
  return `<p class="say">${count(n, "test")}, ${passed ? `${passed} passed` : "none has passed"}.</p><p class="fd-note">Every test, measurement and research line of the desk, newest first. Weak results are kept on purpose. Tap one for what was tested, the figures and how far to trust it.${passed ? ` ${esc(found.passed_note)}` : ""}</p>`;
}

/** [value, label, number] of the filter pills of a part. */
function picks(part, found, search) {
  if (part === "documents") return [];
  if (part === "search") {
    const n = (k) => search.rows.filter((r) => r.status === k).length;
    return [["all", "All", search.rows.length], ...Object.entries(search.labels).map(([k, l]) => [k, l, n(k)])].filter((x) => x[2]);
  }
  return [["all", "All", tested(found).length], ...Object.entries(found.outcomes).map(([k, l]) => [k, l, found.counts[k]])].filter((x) => x[2]);
}

async function openList(el, { part }, ctx) {
  ctx.setHead({ title: "All tests" });
  const [found, search, docs] = await Promise.all([loadFindings(), loadSearch(), loadDocuments()]);
  if (ctx.signal.aborted) return;
  if (!found) { el.innerHTML = failed("The list of tests is not in this build."); return; }
  const have = { "": true, search: !!search?.rows?.length, documents: !!docs?.length };
  let now = have[part] ? part : "";
  if (now !== part) ctx.replace(BASE);
  el.innerHTML = `<div class="fd">
    <div class="fd-head"></div>
    <div class="pills fd-parts" role="group" aria-label="Part">${PARTS.filter(([k]) => have[k]).map(([k, l]) => `<button type="button" class="pill" data-part="${k}">${l}</button>`).join("")}</div>
    <div class="fd-tools"><label class="find">${icon("search", 18)}<input type="search" enterkeyhint="search" autocomplete="off" autocorrect="off" autocapitalize="off" spellcheck="false"></label>
      <label class="lb-sel1 fd-fam"><span class="sr">Family</span><select aria-label="Family"><option value="all">All families</option>${Object.entries(found.families).filter(([k]) => found.tests.some((r) => r.family === k)).map(([k, l]) => `<option value="${esc(k)}">${esc(l)}</option>`).join("")}</select></label></div>
    <div class="pills fd-picks" role="group" aria-label="Filter by outcome"></div>
    <div class="fd-body" aria-live="polite"></div></div>`;
  const input = $(".find input", el), body = $(".fd-body", el), fam = $(".fd-fam", el);

  const paint = () => {
    const st = ui[now];
    body.innerHTML = now === "search" ? searchHtml(search, st) : now === "documents" ? documentsHtml(docs, st, found.repo) : testsHtml(found, st);
    el.querySelectorAll(".fd-picks button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.pick === st.pick)));
  };
  const show = () => {
    const st = ui[now];
    $(".fd-head", el).innerHTML = headline(now, found, search, docs);
    el.querySelectorAll(".fd-parts button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.part === now)));
    input.value = st.q;
    input.placeholder = HINT[now];
    input.setAttribute("aria-label", HINT[now]);
    fam.hidden = now !== "";
    $("select", fam).value = ui[""].family;
    const list = picks(now, found, search), box = $(".fd-picks", el);
    box.hidden = !list.length;
    box.innerHTML = list.map(([k, l, n]) => `<button type="button" class="pill" data-pick="${esc(k)}">${esc(l)} <span class="mono">${n}</span></button>`).join("");
    paint();
  };
  show();
  el.addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (!b) return;
    if (b.dataset.part != null) {
      if (b.dataset.part === now) return;
      now = b.dataset.part;
      ctx.replace(now ? `${BASE}/${now}` : BASE);
      show();
    } else if (b.dataset.pick) { ui[now].pick = b.dataset.pick; paint(); }
    else if (b.matches(".fd-all")) { ui[now].all = true; paint(); }
  }, { signal: ctx.signal });
  input.addEventListener("input", () => { ui[now].q = input.value; paint(); }, { signal: ctx.signal });
  $("select", fam).addEventListener("change", (e) => { ui[""].family = e.target.value; paint(); }, { signal: ctx.signal });
}

// ------------------------------------------------------------------ one test
function figureCard(r) {
  const h = r.headline, f = (v) => figure(v, h.fraction);
  if (!h) return card("The figures", `${r.benchmark ? facts([["Compared with", r.benchmark]]) : ""}${para(r.result)}`, { cls: "fd-text" });
  const range = typeof h.lo === "number" && typeof h.hi === "number";
  return card("The figures", `<div class="fd-fig"><div class="fd-num mono">${f(h.value)}</div><div class="fd-what">${esc(h.metric)}</div>
    ${range ? `<div class="fd-range">${dotRange({ point: h.value, lo: h.lo, hi: h.hi }, ...axisFor(h), true)}<small>Likely range ${f(h.lo)} to ${f(h.hi)}.${h.lo < 0 && h.hi > 0 ? " It includes zero, the line, so chance explains the result as well." : ""}</small></div>` : ""}</div>
    ${facts([["Compared with", r.benchmark]])}${para(r.result)}`, { cls: "fd-text" });
}

export function testHtml(found, r) {
  const [first, ...rest] = r.links;
  return `<div class="fd fd-one">
    <div class="fd-line">${outcomeTag(found, r.outcome)}<span>${[r.date ? fmtDate(r.date) : "", r.kind, found.families?.[r.family]].filter(Boolean).map(esc).join(" · ")}</span></div>
    <p class="say">${esc(r.plain)}</p>
    <p class="fd-note">${esc(r.title)}</p>
    <div class="fd-links">${r.record ? `<a class="pill" href="#/research/s/${enc(r.id)}">Strategy page</a>` : ""}${first ? ext(first[0], first[1], "fd-first") : ""}${rest.map(([l, u]) => ext(l, u)).join("")}</div>
    <div class="fd-cards">
    ${r.passed ? card("Passed, and its weak points", `${r.passed.part ? `<p>${esc(r.passed.part)}.</p>` : ""}<ul>${r.passed.weak.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>${para(r.passed.paper)}<p class="fd-word">${esc(r.passed.note)}</p>`, { cls: "fd-text fd-wide" }) : ""}
    ${r.interesting ? card("Why it is interesting", para(r.interesting), { cls: "fd-text fd-wide" }) : ""}
    ${card("What was tested", `${para(r.idea)}${facts([["Market", r.asset], ["Holding time", r.horizon], ["Data", r.data], ["Period", r.period]])}`, { cls: "fd-text" })}
    ${figureCard(r)}
    ${card("How far to trust it", `${r.why && !r.passed ? `<p>Main reason: ${esc(r.why.charAt(0).toLowerCase() + r.why.slice(1))}.</p>` : ""}${r.limits.length ? `<ul>${r.limits.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>` : ""}${r.notes ? disclose("Notes of the desk", para(r.notes)) : ""}`, { cls: "fd-text" })}
    ${card("What would reopen it", `${para(r.reopen)}${r.verdict !== r.plain ? disclose("Verdict in the desk's own terms", para(r.verdict)) : ""}`, { cls: "fd-text" })}
    </div></div>`;
}

async function openTest(el, { id }, ctx) {
  const [found, r] = await Promise.all([loadFindings(), loadFinding(id).catch(() => null)]);
  if (ctx.signal.aborted) return;
  if (!r) { ctx.missing("No test of this name in this build."); return; }
  ctx.setHead({ title: r.title });
  el.innerHTML = testHtml(found, r);
}

// ------------------------------------------------------------------ one idea of the strategy search
export function ideaHtml(r, search) {
  return `<div class="fd fd-one">
    <div class="fd-line"><span class="vt fd-${esc(r.status)}"><i></i>${esc(r.label)}</span><span>${esc(["Strategy search", r.section].join(" · "))}</span></div>
    <p class="say">${esc(r.status_text)}.</p>
    <p class="fd-note">${esc(r.name)}${r.idea ? `. ${esc(r.idea.charAt(0).toUpperCase() + r.idea.slice(1))}.` : ""}</p>
    <div class="fd-links">${r.links.map(([l, u]) => ext(l.charAt(0).toUpperCase() + l.slice(1), u)).join("")}${ext("Catalogue", search.url)}</div>
    <div class="fd-cards">
    ${card("The figures", facts([["First look", r.first], [r.first ? "Last look, the one that counts" : "Result", r.last]]), { cls: "fd-text" })}
    ${card("About the idea", facts([["Tested on", r.tested], ["Why it should pay, and who pays", r.payer], ["Trades", r.trades], ["Can a private investor do it", r.doable], ["Next step", r.next], ["Code in the documents", r.ids]]), { cls: "fd-text" })}
    ${card("How far to trust it", `<ul><li>A quick look on the older years only (stocks and funds to 2021, coins to 2024), unless a formal test is named.</li><li>After hundreds of ideas some look good by luck alone. "Dropped" means no usable sign, not shown to be zero.</li><li>"14.6%, -68%" reads: return a year, largest loss. "bp" is a hundredth of a percent. "t" of about 2 is the usual line for one idea looked at once.</li></ul>`, { cls: "fd-text" })}
    </div></div>`;
}

async function openIdea(el, { key }, ctx) {
  const search = await loadSearch();
  if (ctx.signal.aborted) return;
  const r = search?.rows.find((x) => x.key === key);
  if (!r) { ctx.missing("No idea of this name in this build."); return; }
  ctx.setHead({ title: r.name });
  el.innerHTML = ideaHtml(r, search);
}

export function initFindings() {
  registerView({
    match: (p) => (p[0] === "research" && p[1] === "tests" && p.length <= 3 && (!p[2] || PARTS.some(([k]) => k === p[2])) ? { part: p[2] || "" } : null),
    open: openList,
  });
  registerView({ match: (p) => (p.length === 3 && p[0] === "research" && p[1] === "t" ? { id: p[2] } : null), open: openTest });
  registerView({ match: (p) => (p.length === 3 && p[0] === "research" && p[1] === "c" ? { key: p[2] } : null), open: openIdea });
}
