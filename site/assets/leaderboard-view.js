// The leaderboard: #/research/list[/<result|audit|stage>[/<value>]].
// On a phone a row is short and a select brings in the other columns.
import { registerView } from "./router.js";
import { edgeFade } from "./util.js";
import { failed } from "./tiles.js";
import {
  $, $$, esc, tip, more, capCls, isNum, fNum, fSg, fPct, fSgnPct, dir, dShort, thousands, VLABEL, VORDER, AUDIT, TWO_JUDGMENTS, STAGES, STAGE_LABEL, PIPELINE_EXPLAIN,
  pill, auditTag, dsrHot, spark, dotRange, infoBtn, none, shortName,
} from "./lab-kit.js";
import {
  loadLab, loadManifest, rowsOf, sortRows, filterRows, poolRows, axisOf, tradable, changed, figText, figSubs, COLS, SORTS, FIRST_DIR, FIRST_ROWS,
} from "./lab-data.js";

const fresh = () => ({ variants: false, verdict: "all", audit: "all", stage: "all", family: "all", uni: "all", sort: { key: "cred", dir: 1 }, dim: "result", filters: false, col: "", all: false });
const ui = fresh(); // kept while the page is open

// the three things the pills can filter by: address segment -> [ui key, values, label of a value]
const DIMS = {
  result: ["verdict", VORDER, (v) => VLABEL[v], "Test result"],
  audit: ["audit", Object.keys(AUDIT), (v) => v.charAt(0).toUpperCase() + v.slice(1), "Advice"],
  stage: ["stage", STAGES, (v) => STAGE_LABEL[v], "Stage"],
};
const have = { verdict: (r) => r.s.verdict, audit: (r) => r.s.audit?.verdict, stage: (r) => r.s.stage };
const SORT_ALL = [...SORTS, ["dbl", "At 2× cost"], ["trials", "Trials"], ["verdict", "Test result"]];
/** Columns a phone row has no room for: shown under it when chosen, or when the list is sorted by one. */
const EXTRA = ["cagr", "excess", "mdd", "dbl", "dsr", "trials", "trend", "change"];
const labelOf = (key) => COLS.find((c) => c.key === key)?.label || key;

/** The html of one column besides name, test result and result. */
function colHtml(s, key) {
  const on = tradable(s), v = (x) => (on ? x : null);
  if (key === "cagr") return `<span class="n ${dir(v(s.oos_cagr))}">${fPct(v(s.oos_cagr))}</span>`;
  if (key === "excess") return `<span class="n ${dir(v(s.oos_excess_cagr))}">${fSgnPct(v(s.oos_excess_cagr))}</span>`;
  if (key === "mdd") return `<span class="n">${fPct(v(s.oos_max_drawdown))}</span>`;
  if (key === "dbl") return `<span class="n ${dir(v(s.double_cost))}">${fSg(v(s.double_cost))}</span>`;
  if (key === "dsr") {
    const d = v(s.deflated_sharpe);
    return `<span class="n ${on && dsrHot(s) ? "hot" : ""}">${!isNum(d) ? "–" : d < 0.005 ? "&lt;0.01" : fNum(d)}</span>`;
  }
  if (key === "trials") return `<span class="n">${isNum(s.n_trials) ? thousands(s.n_trials) : "–"}</span>`;
  if (key === "trend") {
    const curve = s.daily_file === false ? tip("This site has no daily returns for this record", "no curve", { title: "Growth", cls: "sec" }) : isNum(s.oos_days) || s.spark_oos_growth ? spark(s.spark_oos_growth || [], "var(--sec)", 26) : "";
    return `<span class="lb-spark">${curve || "–"}</span>`;
  }
  const day = dShort(changed(s)), note = s.last_change?.note;
  return `<span class="n sec">${note ? tip(note, day, { title: "Latest change", cls: "plain" }) : day}</span>`;
}

/** The headline figure, what it is measured as, and nothing tradable-looking for a record that is not tradable. */
function figCell(s) {
  if (!tradable(s)) {
    const why = s.not_tradable_reason;
    return `<span class="lb-fig n">–<small class="lb-sub">${why ? tip(why, "not tradable", { title: "Not tradable" }) : "not tradable"}</small></span>`;
  }
  const tag = s.metric === "information_ratio" ? tip(`Information ratio against ${s.benchmark_id || "the benchmark"}`, `<span class="tagb">IR</span>`, { title: "IR", cls: "plain" }) : "";
  return `<span class="lb-fig n">${figText(s)}${tag}${figSubs(s).map((x) => `<small class="lb-sub">${x}</small>`).join("")}</span>`;
}

/** The columns a phone row adds: the chosen one, or the one the list is sorted by. */
function phoneCols() {
  if (ui.col === "all") return EXTRA;
  const key = ui.col || ui.sort.key;
  return EXTRA.includes(key) ? [key] : [];
}

function rowHtml(r, axis, k) {
  const s = r.s;
  const cut = capCls(k, FIRST_ROWS, 6);
  const shown = phoneCols();
  return `<div class="lb-row${s.audit?.verdict === "retire" ? " retired" : ""} ${ui.all ? "" : cut}" role="row" data-grp="lb"${ui.all && cut ? ` data-cut="${cut}"` : ""}>
    <span class="lb-name stick1" role="cell"><a href="#/research/s/${esc(s.id)}"><b>${esc(shortName(s.name))}</b></a><small>${esc(r.fam)} · ${esc(r.uni)}</small></span>
    <span class="lb-verdict" role="cell">${pill(s.verdict)}${auditTag(s.audit)}</span>
    <span class="lb-dot" role="cell">${tradable(s) ? dotRange(s, ...axis) : ""}</span>
    <span role="cell" class="lb-figc">${figCell(s)}</span>
    ${EXTRA.map((key) => `<span class="lb-c c-${key}" role="cell">${colHtml(s, key)}</span>`).join("")}
    ${shown.length ? `<dl class="lb-extra${shown.length > 1 ? " many" : ""}">${shown.map((key) => `<div><dt>${labelOf(key)}</dt><dd>${colHtml(s, key)}</dd></div>`).join("")}</dl>` : ""}
  </div>`;
}

const headRow = () => `<div class="lb-row lb-head" role="row">${COLS.map((c) => {
  const cls = c.key === "point" ? "lb-hp" : c.key === "name" ? "lb-name stick1" : c.key === "verdict" ? "lb-verdict" : `lb-c c-${c.key}`;
  return `<span class="${cls}" role="columnheader" data-col="${c.key}">${c.nosort ? c.label : `<button type="button" class="sortb" data-key="${c.key}">${c.label}<em></em></button>`}</span>`;
}).join("")}</div>`;

/** Everything needed to read the leaderboard, behind the one (i) of its head. */
const legendHtml = () => `<dl>${COLS.map((c) => `<div><dt>${esc(c.label)}</dt><dd>${c.info}</dd></div>`).join("")}</dl>
  <p>${TWO_JUDGMENTS}</p>
  <p class="lb-legend"><span><i class="lg-dot"></i> result</span><span><i class="lg-line"></i> 95% range</span><span><i class="lg-zero"></i> zero = no edge</span><span>Sharpe above the T-bill unless marked</span><span>IR = information ratio against the benchmark</span></p>`;

/** What the current filters leave on the list; the map greys the rest. */
export function leaderboardKeep(lab) {
  return { ids: new Set(filterRows(rowsOf(lab), ui).map((r) => r.s.id)), variants: ui.variants };
}

async function open(el, params, ctx) {
  let lab, manifest;
  try {
    [lab, manifest] = await Promise.all([loadLab(), loadManifest()]);
  } catch (e) {
    console.warn("leaderboard", e);
    lab = null;
  }
  if (ctx.signal.aborted) return;
  if (!lab) { el.innerHTML = failed("The research results of this build are not available."); return; }
  ctx.setHead({
    title: "Leaderboard",
    tags: lab.benchmark_synthetic ? [tip("SPY and QQQ prices are synthetic in this build, so excess returns and every relative figure are not real.", "Synthetic benchmark", { title: "Synthetic benchmark", cls: "tag" })] : [],
  });

  const rows = rowsOf(lab), strats = rows.filter((r) => !r.s.variant_of), nVar = rows.length - strats.length;
  const ids = new Set(rows.map((r) => r.s.id));
  const notYet = (manifest?.strategies || []).filter((s) => !ids.has(s.id));
  const fams = [...new Set(rows.map((r) => r.fam))].sort();
  const unis = [...new Set(rows.map((r) => r.uni))].sort();
  const axis = axisOf(strats.filter((r) => tradable(r.s) && isNum(r.s.point)).map((r) => ({ point: r.s.point, lo: r.s.lo, hi: r.s.hi })));
  /** A value only the overlay tests have switches them on. */
  const needsOverlays = (key, value) => value !== "all" && !strats.some((r) => (key === "family" ? r.fam : have[key](r)) === value);

  // the address says which dimension the pills show and what is chosen in it
  if (params.dim) {
    ui.dim = params.dim;
    ui.verdict = ui.audit = ui.stage = "all";
    const [key, values] = DIMS[ui.dim];
    ui[key] = values.includes(params.value) ? params.value : "all";
    if ((key === "audit" || key === "stage") && needsOverlays(key, ui[key]) && rows.some((r) => have[key](r) === ui[key])) ui.variants = true;
  }
  if (ui.family !== "all" && !fams.includes(ui.family)) ui.family = "all";
  if (ui.uni !== "all" && !unis.includes(ui.uni)) ui.uni = "all";

  const sel = (name, label, allText, opts, text = (o) => o, extra = "") => `<label class="lb-sel1 ${extra}"><span class="sr">${label}</span><select data-sel="${name}" aria-label="${label}">${allText == null ? "" : `<option value="all">${allText}</option>`}${opts.map((o) => `<option value="${esc(o)}">${esc(text(o))}</option>`).join("")}</select></label>`;

  el.innerHTML = `<div class="lb">
    ${strats.length ? `<div class="lb-top"><span class="lb-count" aria-live="polite"></span>${infoBtn("lb-legend", "How to read this table")}<div class="info" id="lb-legend">${legendHtml()}</div></div>
    ${strats.some((r) => r.s.passed) ? `<p class="lb-word">${esc(lab.passed_note)}</p>` : ""}
    <div class="lb-tools">
      <div class="lb-by"><div class="seg lb-dims" role="group" aria-label="Filter by">${Object.entries(DIMS).map(([k, d]) => `<button type="button" data-dim="${k}" aria-pressed="false"><span>${d[3]}</span></button>`).join("")}</div>${infoBtn("lb-pipe", "Research pipeline")}<div class="info" id="lb-pipe"><p>${PIPELINE_EXPLAIN}</p></div></div>
      <div class="pills lb-pills" role="group"></div>
      <div class="lb-picks">
        <button type="button" class="pill lb-filter" aria-expanded="false">Filter</button>
        ${sel("sort", "Sort by", null, SORT_ALL.map(([k]) => k), (k) => `Sort: ${SORT_ALL.find((x) => x[0] === k)[1]}`)}
        <div class="lb-filters">${sel("audit", "Advice of the audit or the lead", "All advice", Object.keys(AUDIT), (o) => `Advice: ${o}`)}${sel("family", "Family", "All families", fams)}${sel("uni", "Universe", "All universes", unis)}${sel("col", "Extra column", null, ["", ...EXTRA, "all"], (k) => (k === "" ? "Column: sorted" : k === "all" ? "Column: all" : `Column: ${labelOf(k)}`), "lb-colsel")}</div>
      </div>
    </div>
    <div class="scroll-x lb-box"><div class="lb-table" role="table" aria-label="Leaderboard">${headRow()}<div class="lb-body" role="rowgroup"></div></div></div>
    <div class="lb-foot"><span class="lb-more"></span>${nVar ? `<button type="button" class="pill lb-variants"></button>` : ""}</div>`
    : none("The research results of this build are not available. They are written by python -m quantdesk.pipeline from history/snapshots/.")}
    ${notYet.length ? `<section class="rs-card lb-notyet"><div class="rs-h"><h3>Live config, not yet evaluated</h3><span class="rs-meta">${notYet.length}</span></div>${notYet.map((s) => `<a class="lb-ny" href="#/research/s/${esc(s.id)}"><span>${esc(shortName(s.name))}<small>Not yet evaluated on the large data set</small></span><span class="n">–</span></a>`).join("")}</section>` : ""}
  </div>`;
  if (!strats.length) return;

  const box = $(".lb", el), body = $(".lb-body", box), pills = $(".lb-pills", box), foot = $(".lb-more", box);
  const select = (name) => $(`select[data-sel="${name}"]`, box);
  // the box says where more columns lie (data-r): measured here and again after each paint and resize, because
  // the automatic watch can come before the rows have their width
  const scroller = $(".lb-box", box);
  edgeFade(scroller);
  const measure = () => scroller.dispatchEvent(new Event("scroll"));
  const watch = new ResizeObserver(measure);
  watch.observe(scroller);
  watch.observe(scroller.firstElementChild);
  ctx.signal.addEventListener("abort", () => watch.disconnect());
  const path = () => `#/research/list/${ui.dim}${ui[DIMS[ui.dim][0]] === "all" ? "" : `/${ui[DIMS[ui.dim][0]]}`}`;

  function paint() {
    const [key, values, label, dimName] = DIMS[ui.dim];
    const pool = poolRows(rows, ui);
    const focused = pills.contains(document.activeElement);
    const counts = values.map((v) => [v, pool.filter((r) => have[key](r) === v).length]).filter(([v, n]) => n || ui[key] === v);
    const pillHtml = (v, text, n) => `<button type="button" class="pill" data-v="${v}" aria-pressed="${ui[key] === v}">${text} <span class="mono">${n}</span></button>`;
    pills.setAttribute("aria-label", `Filter by ${dimName.toLowerCase()}`);
    pills.innerHTML = pillHtml("all", "All", pool.length) + counts.map(([v, n]) => pillHtml(v, label(v), n)).join("");
    if (focused) $('[aria-pressed="true"]', pills)?.focus({ preventScroll: true });
    $$(".lb-dims button", box).forEach((b) => {
      b.setAttribute("aria-pressed", b.dataset.dim === ui.dim);
      // a dimension that filters while another is on show says so
      b.classList.toggle("has", b.dataset.dim !== ui.dim && ui[DIMS[b.dataset.dim][0]] !== "all");
    });

    $('[data-info="lb-pipe"]', box).hidden = ui.dim !== "stage";
    const vb = $(".lb-variants", box);
    if (vb) { vb.textContent = ui.variants ? `Hide the ${nVar} VIX overlay tests` : `Show ${nVar} VIX overlay tests`; vb.setAttribute("aria-pressed", ui.variants); }
    const shown = sortRows(filterRows(rows, ui), ui.sort);
    const btn = $("[data-more]", foot);
    if (btn) ui.all = btn.getAttribute("aria-expanded") === "true"; // "Show all" survives sorting and filtering
    body.innerHTML = shown.length ? shown.map((r, k) => rowHtml(r, axis, k)).join("")
      : `<div class="lb-empty">No strategy matches these filters. <button type="button" class="pill lb-reset">Show all</button></div>`;
    foot.innerHTML = more("lb", shown.length, FIRST_ROWS, { phone: 6 });
    const mb = $("[data-more]", foot);
    if (mb && ui.all) { mb.setAttribute("aria-expanded", "true"); mb.textContent = "Show fewer"; }
    $(".lb-count", box).textContent = shown.length === pool.length ? `${shown.length} ${ui.variants ? "records" : "strategies"}` : `${shown.length} of ${pool.length}`;
    $$(".lb-head [data-col]", box).forEach((h) => {
      const b = $("button", h), on = h.dataset.col === ui.sort.key;
      h.setAttribute("aria-sort", on ? (ui.sort.dir === 1 ? "ascending" : "descending") : "none");
      if (b) { b.classList.toggle("on", on); $("em", b).textContent = on ? (ui.sort.dir === 1 ? "↑" : "↓") : ""; }
    });
    select("sort").value = ui.sort.key;
    select("col").value = ui.col;
    select("audit").value = ui.audit;
    select("family").value = ui.family;
    select("uni").value = ui.uni;
    const active = [ui.audit, ui.family, ui.uni].filter((v) => v !== "all").length;
    const fb = $(".lb-filter", box);
    fb.textContent = active ? `Filter · ${active}` : "Filter";
    fb.classList.toggle("on", active > 0);
    fb.setAttribute("aria-expanded", String(ui.filters));
    $(".lb-filters", box).classList.toggle("open", ui.filters);
    measure();
  }

  const setSort = (key, d = FIRST_DIR[key] ?? -1) => { ui.sort = { key, dir: d }; ui.col = ui.col === "all" ? "all" : ""; paint(); };
  box.addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (b?.dataset.dim) { ui.dim = b.dataset.dim; ctx.replace(path()); paint(); }
    else if (b?.dataset.v) { ui[DIMS[ui.dim][0]] = b.dataset.v; ctx.replace(path()); paint(); }
    else if (b?.dataset.key) setSort(b.dataset.key, ui.sort.key === b.dataset.key ? -ui.sort.dir : undefined);
    else if (b?.matches(".lb-filter")) { ui.filters = !ui.filters; paint(); }
    else if (b?.matches(".lb-variants")) {
      ui.variants = !ui.variants;
      if (!ui.variants) {
        if (needsOverlays("family", ui.family)) ui.family = "all";
        if (needsOverlays("stage", ui.stage)) ui.stage = "all";
        ctx.replace(path());
      }
      paint();
    } else if (b?.matches(".lb-reset")) {
      ui.verdict = ui.audit = ui.stage = ui.family = ui.uni = "all";
      ctx.replace(path());
      paint();
    } else if (!b && !e.target.closest("a, select, label")) {
      // the whole row is the link to the strategy
      e.target.closest(".lb-body .lb-row")?.querySelector("a").click();
    }
  }, { signal: ctx.signal });
  box.addEventListener("change", (e) => {
    const name = e.target.dataset.sel, value = e.target.value;
    if (!name) return;
    if (name === "sort") return setSort(value);
    ui[name] = value;
    if (name !== "col" && name !== "uni" && needsOverlays(name, value)) ui.variants = true;
    if (name === "audit") ctx.replace(path());
    paint();
  }, { signal: ctx.signal });
  paint();
}

export function initLeaderboard() {
  registerView({
    match: (parts) => (parts[0] === "research" && parts[1] === "list" && parts.length <= 4 && (!parts[2] || Object.hasOwn(DIMS, parts[2]))
      ? { dim: parts[2], value: parts[3] } : null),
    open,
  });
}
