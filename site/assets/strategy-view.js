// The strategy full view (#/research/s/<id>/<tab>[/<sub>]): head, verdict, facts, the headline figure, the key
// figures and the tabs.
import { registerView } from "./router.js";
import { esc, clamp, tip } from "./util.js";
import { mountViz } from "./viz.js";
import { swipeTabs, tabDeck } from "./swipe-tabs.js";
import { failed } from "./tiles.js";
import {
  isNum, fNum, fSg, fPct, fSgnPct, dir, dLong, yr, thousands, VLABEL, famLabel, shortName,
  pill, stagePill, auditTag, figStrip, table, disclose, DSR_EXPLAIN, dsrHot, isExcess, sharpeName, metricName,
} from "./lab-kit.js";
import { loadLab, loadRecord, loadManifest, loadLive } from "./lab-data.js";
import { alphaOf, render as risk } from "./strategy-risk.js";
import { render as overview } from "./strategy-overview.js";
import { render as returns } from "./strategy-returns.js";
import { render as trades } from "./strategy-trades.js";
import { render as robustness } from "./strategy-robustness.js";
import { render as historyTab } from "./strategy-history.js";
import { render as method } from "./strategy-method.js";
import { renderLive, renderUnrecorded } from "./strategy-live.js";

const PERIODS = [["oos", "Out of sample"], ["holdout", "Holdout"], ["since_2010", "Since 2010"], ["full", "Full period"]];
const LIVE_SUBS = ["perf", "signals", "setup", "research"]; // links from before the tearsheet
// a strategy without a record: family and status of its live file, as its page shows them today
const LIVE_FAMILY = { pairs: "Pairs", pairs_auto: "Pairs", trend_pullback: "Momentum", opening: "Opening", qullamaggie: "Swing", meanrev_index: "Reversal", residual_reversal: "Reversal" };
const LIVE_STATUS = { research: "Research", testing: "Testing", paper: "Paper", live: "Live", retired: "Retired" };
const periodPick = {}; // remembered per strategy while the page stays open
const cap = (x) => (x ? x.charAt(0).toUpperCase() + x.slice(1) : "");
const tag = (t) => `<span class="tag">${t}</span>`;
const RENDER = { overview, returns, risk, robustness, trades, history: historyTab, method };

// ------------------------------------------------------------------ figures and texts of the record
function keyFigures(t, p, pk, bm) {
  const info = t.info || {}, s = p.strategy || {}, b = p.benchmark || null, r = p.relative || null;
  const nb = "no benchmark prices in this build";
  const main = pk === t.headline_block, ir = info.metric === "information_ratio";
  const bmSynthetic = !!t.benchmark?.synthetic;
  const excess = isNum(s.sharpe_excess);
  const dsr = info.deflated_sharpe;
  const a = alphaOf(info, p, pk, t.headline_block);
  const dbl = main ? info.double_cost : pk === "holdout" ? info.holdout?.double_cost : null;
  const range = (lo, hi, f) => (isNum(lo) ? `95% range ${f(lo)} to ${f(hi)}` : "range not computed");
  const items = [
    { k: sharpeName(excess), v: fNum(excess ? s.sharpe_excess : s.sharpe), s: excess ? range(s.sharpe_excess_lo95, s.sharpe_excess_hi95, fNum) : range(s.sharpe_lo95, s.sharpe_hi95, fNum), s2: excess ? `total return ${fNum(s.sharpe)}` : "",
      info: `Return per unit of risk, after costs${excess ? ", beyond what cash in T-bills would have earned. The total-return figure also counts that interest" : ". This record has no figure above the T-bill, so interest is not taken off"}. About 0.5 is decent, 1 is strong, 0 is no gain. The 95% range is a bootstrap interval: how far luck alone could move the figure. If it crosses zero, luck explains the result as well as skill.` },
    { k: "CAGR", v: fPct(s.cagr), klass: dir(s.cagr), s: b ? `${esc(bm)} ${fPct(b.cagr)}` : nb,
      info: "Compound annual growth rate: the steady yearly return that would give the same end result." },
    { k: "Excess return", v: r ? fSgnPct(r.excess_cagr) : "–", klass: r ? dir(r.excess_cagr) : "", s: r ? `a year versus ${esc(bm)}` : nb,
      info: `CAGR minus ${esc(bm)}'s over the same days. Positive: it beat simply holding ${esc(bm)}. Negative: holding it would have done better, however good the strategy looks on its own.` },
    { k: "Max drawdown", v: fPct(s.max_drawdown), s: b ? `${esc(bm)} ${fPct(b.max_drawdown)}` : nb,
      info: "The worst fall from a peak to a later trough. At −20% you would, at the worst moment, have been down a fifth from your best." },
    { k: "Information ratio", v: r ? fSg(r.information_ratio) : "–", s: (r && isNum(r.information_ratio_lo95) ? `95% range ${fSg(r.information_ratio_lo95)} to ${fSg(r.information_ratio_hi95)}` : r ? "range not computed" : nb), s2: ir && main ? (bmSynthetic ? "synthetic benchmark: not the record's figure" : "the headline figure") : "",
      info: `Return beyond ${esc(bm)} per unit of the risk taken to get it (the Sharpe ratio of the daily difference). Zero means no better than the benchmark; above about 0.5 is good.` },
    { k: "Alpha beyond the market", v: isNum(a.ann) ? fSgnPct(a.ann) : "–", klass: isNum(a.t) && Math.abs(a.t) >= 2 ? dir(a.ann) : "", s: isNum(a.t) ? `t = ${fNum(a.t, 1)}, against ${esc(bm)}` : a.why || nb,
      info: `The yearly return not explained by ${esc(bm)}'s moves. A t-statistic of 2 or more means it is unlikely to be chance; below that, treat it as zero.` },
    { k: "At double cost", v: fSg(dbl), s: isNum(dbl) ? esc(metricName(info)) : "only for the headline and holdout periods",
      info: "The same figure if trading costs were twice as high." },
    { k: "Deflated Sharpe", v: dsr == null ? "–" : dsr < 0.005 ? "&lt;0.01" : fNum(dsr), klass: dsrHot(info) ? "hot" : "", s: isNum(info.n_trials) ? `${thousands(info.n_trials)} variants tried` : "variants tried: not recorded",
      info: `${DSR_EXPLAIN} It does not change with the period chosen above.` },
  ];
  if (info.tradable === false) return items.map((it) => ({ ...it, v: "–", klass: "", s: "not tradable" }));
  // a second sub-line shows on a laptop; on a phone it is in the tile's (i), under the explanation
  return items.map(({ s2, ...it }) => (s2 ? { ...it, s: `${it.s}<span class="ks2"><br>${s2}</span>`, info: `${it.info}<p class="ks2-i">${cap(s2)}.</p>` } : it));
}

/** The same-close figure is only ever this secondary line. */
function upperLine(info) {
  const u = info.upper_bound;
  if (!u || !isNum(u.point)) return "";
  const what = u.metric === "information_ratio" ? "Information ratio" : sharpeName(u.basis === "excess");
  return `If it could trade at the price that gives the signal (impossible): ${fNum(u.point)}${isNum(u.holdout) ? `, holdout ${fNum(u.holdout)}` : ""}. ${what}.`;
}

/** What changed when the record was recomputed: old figure, new figure, reason. */
function correctionLine(info) {
  if (!info.correction) return "";
  const s = info.supersedes, when = dLong(info.run_date);
  if (!s || !isNum(s.point)) return `<b>New record, ${when}.</b> ${esc(info.correction)}`;
  const m0 = s.metric || info.metric;
  const name = (m, excess) => (m === "information_ratio" ? "information ratio" : sharpeName(excess));
  const fig = (v, m) => (m === "information_ratio" ? fSg(v) : fNum(v));
  const was = name(m0, s.sharpe_basis === "excess"), now = name(info.metric, isExcess(info));
  const test = s.verdict && s.verdict !== info.measured ? ` Test result then: ${VLABEL[s.verdict] || s.verdict}.` : "";
  return `<b>Corrected on ${when}.</b> ${fig(s.point, m0)}${was === now ? "" : ` (${was})`} became ${fig(info.point, info.metric)} (${now}).${esc(test)} ${esc(info.correction)}`;
}

/** Tests of a change to another strategy: the figures of the unchanged one beside them. */
function baseBlock(info) {
  const b = info.against_base;
  if (!b) return "";
  const held = isNum(b.holdout_diff); // the periods are the columns: three narrow ones fit a phone
  const row = (label, main, hold) => ({ cells: [label, main, ...(held ? [hold] : [])] });
  const rows = [
    row("This test", fNum(info.point), fNum(info.holdout?.point)),
    row("Unchanged", fNum(b.base_sharpe), fNum(b.holdout_base_sharpe)),
    row("Difference", fSg(b.diff), fSg(b.holdout_diff)),
  ];
  const range = isNum(b.diff_lo) ? ` Luck alone could put the headline difference anywhere from ${fSg(b.diff_lo)} to ${fSg(b.diff_hi)} (95% range).` : "";
  const why = range ? `<button type="button" class="info-btn" data-info="sv-base-i" data-info-title="Against the unchanged strategy" aria-label="Explain">i</button>` : "";
  return `<h3>Against the unchanged strategy ${why}</h3>${range ? `<div class="info" id="sv-base-i">${range.trim()}</div>` : ""}${table({ head: ["", "Headline period", ...(held ? ["Holdout"] : [])], rows })}<p class="sv-foot">${esc(cap(metricName(info)))}. <a class="sv-link" href="#/research/s/${esc(b.id)}">Unchanged strategy</a></p>`;
}

/** The name of the period note: what the chosen period covers. */
function periodNote(info, p) {
  const note = p.note && p.note !== info.out_of_sample ? ` ${cap(String(p.note).replace(/\.$/, ""))}.` : ""; // that sentence has its own card
  return `${p.label || ""}: ${dLong(p.start)} to ${dLong(p.end)}, ${thousands(p.n_days)} trading days.${note}`.replace(/^: /, "");
}

/** Universe, benchmark, period and run: the grid of fields and the one-line form. */
function factsOf(t) {
  const info = t.info || {}, bm = t.benchmark || {}, bmName = bm.label || bm.id || "benchmark";
  const hp = t.windows?.headline_period || info.period;
  const universe = String(info.universe || (Array.isArray(t.meta?.universe) ? t.meta.universe.join(", ") : t.meta?.universe) || "not stated");
  const bmNote = `${bm.is_default ? ` <span class="sec">(assumed)</span>` : ""}${bm.available === false ? ` <span class="sec">(no prices)</span>` : ""}`;
  const runDate = dLong(info.run_date || (t.meta?.run_date) || t.runs?.at(-1)?.run_date);
  const list = (uni) => `<dl class="sv-facts">
    <div><dt>Universe</dt><dd>${uni}</dd></div>
    <div><dt>Benchmark</dt><dd>${esc(bmName)}${bmNote}</dd></div>
    <div><dt>${info.in_sample ? `<span class="note">In sample</span>` : "Out of sample"}</dt><dd>${hp ? `<span class="sv-nw">${dLong(hp[0])} to</span> <span class="sv-nw">${dLong(hp[1])}</span>` : "–"}</dd></div>
    <div><dt>Run</dt><dd>${runDate}</dd></div>
  </dl>`;
  const line = `vs ${esc(bmName)}${bmNote} · ${info.in_sample ? `<span class="note">In sample</span> ` : ""}${hp ? `${yr(hp[0])} to ${yr(hp[1])}` : "–"} · run ${runDate}`;
  return { universe, list, line };
}

/** [bold lead, rest] of each warning about the record. */
function banners(t) {
  const info = t.info || {}, bm = t.benchmark || {}, bmName = bm.label || bm.id || "benchmark", out = [];
  if (info.tradable === false) out.push(["Not tradable as tested.", `${esc(info.not_tradable_reason || "")} No headline figure is shown.`]);
  if (bm.synthetic) out.push(["Synthetic benchmark.", `${esc(bmName)} prices are synthetic in this build, so excess returns, information ratio and every comparison with the benchmark are not real.`]);
  if (bm.available === false) out.push(["No benchmark.", `${esc(bm.reason || "Benchmark prices are not in this build.")} Figures relative to it are left out.`]);
  return out;
}

// ------------------------------------------------------------------ head and hero
const resultPill = (v) => pill(v, `<span class="sv-pre">Test result: </span>`);

/** The tags of the panel head; on a phone they are repeated in the body, where nothing cuts them off. */
function tagsOf(info, bm) {
  return [
    info.verdict ? resultPill(info.verdict) : "",
    info.stage && info.stage !== "retired" ? stagePill(info.stage) : "",
    info.in_sample ? tag("in sample") : "",
    info.tradable === false ? tag("not tradable") : "",
    bm?.synthetic ? tag("synthetic benchmark") : "",
  ].filter(Boolean);
}

/** Beside "Passed": what the word means, and one step away the weak points and what the numbers alone say. */
function passedHtml(info) {
  const p = info.passed;
  if (!p) return "";
  const alone = info.measured && info.measured !== "pass" ? `By the stricter checks of the proof alone: ${VLABEL[info.measured]}.` : "";
  return `<div class="sv-pass"><p class="sv-foot">${esc(p.note)}</p>
    ${disclose("Weak points", `<ul>${[...p.weak, alone].filter(Boolean).map((x) => `<li>${esc(x)}</li>`).join("")}</ul>${p.paper ? `<p class="sv-foot">${esc(p.paper)}</p>` : ""}`)}</div>`;
}

/** The headline figure of the record with its 95% range drawn against zero. */
function heroHtml(info, explain) {
  const nt = info.tradable === false;
  const ir = info.metric === "information_ratio";
  const label = cap(metricName(info));
  const v = nt ? "–" : ir ? fSg(info.point) : fNum(info.point);
  const f = ir ? fSg : fNum;
  const marks = [
    ir ? tag("IR") : info.metric === "sharpe" && !isExcess(info) ? tag("total") : "",
    nt ? tag("not tradable") : "",
    info.in_sample ? `<span class="tag sv-is">in sample</span>` : "",
  ].join("");
  let line = "";
  if (!nt && isNum(info.point) && isNum(info.lo) && isNum(info.hi)) {
    // the axis holds the range and zero, and nothing more, so the line has the whole width
    const a = Math.min(0, info.lo, info.point), b = Math.max(0, info.hi, info.point), pad = (b - a || 1) * 0.06;
    const x = (u) => (((u - a + pad) / (b - a + 2 * pad)) * 100).toFixed(2);
    line = `<div class="sv-range" role="img" aria-label="${f(info.point)}, 95% range ${f(info.lo)} to ${f(info.hi)}">
      <span class="sv-zero" style="left:${x(0)}%"></span><u style="left:${x(info.lo)}%;width:${(x(info.hi) - x(info.lo)).toFixed(2)}%"></u><i style="left:${x(info.point)}%"></i><small style="left:${x(0)}%">0</small></div>`;
  }
  const under = nt ? "" : isNum(info.lo) ? `95% range ${f(info.lo)} to ${f(info.hi)}` : "range not computed";
  return `<section class="sv-hero" aria-label="Headline figure">
    <div class="sv-hv"><h3>${label}</h3>${explain && !nt ? `<button type="button" class="info-btn" data-info="sv-hero-i" data-info-title="${esc(label)}" aria-label="Explain ${esc(label)}">i</button><div class="info" id="sv-hero-i">${explain}</div>` : ""}</div>
    <div class="sv-big"><b class="mono">${v}</b>${marks}</div>
    <div class="sv-hr">${line}${under ? `<small class="sv-under">${under}</small>` : ""}</div>
  </section>`;
}

// ------------------------------------------------------------------ the view
/** A strategy whose tearsheet is missing: the index row still says where it stands. */
function head404(el, row, err) {
  el.innerHTML = `<div class="sv-view">
    <p class="sv-crumb"><a href="#/research/list">Strategies</a></p>
    ${row ? `<div class="sv-chips">${resultPill(row.verdict)}${auditTag(row.audit)}</div>${row.verdict_text ? clamp(esc(row.verdict_text), { cls: "sv-lede" }) : ""}` : ""}
    <p class="sv-note">The full tearsheet is not available: ${esc(err)} The leaderboard figures are shown on the Strategies page.</p></div>`;
}

async function open(el, { id, rest }, ctx) {
  const gone = () => ctx.signal.aborted;
  const [lab, manifest] = await Promise.all([loadLab().catch(() => ({ strategies: [] })), loadManifest().catch(() => null)]);
  if (gone()) return;
  const rows = lab?.strategies || [];
  const row = rows.find((s) => s.id === id);
  const liveRow = manifest?.strategies?.find((x) => x.id === id);

  if (!row) {
    if (!liveRow) return ctx.missing(`No strategy called "${id}" in this build.`);
    const d = await loadLive(id);
    if (gone()) return;
    const fam = LIVE_FAMILY[d?.family] || d?.family;
    ctx.setHead({ title: shortName(d?.name || liveRow.name || id), tags: d ? [tag(LIVE_STATUS[d.status] || "Research")] : [] });
    el.innerHTML = `<div class="sv-view"><p class="sv-crumb"><a href="#/research/list">Strategies</a>${fam ? ` / ${esc(fam)}` : ""}</p><div class="sv-unrec"></div></div>`;
    await renderUnrecorded(el.querySelector(".sv-unrec"), id, rest[0] || "perf", { signal: ctx.signal, onSub: (s) => ctx.replace(`#/research/s/${id}/${s}`) });
    if (!gone()) mountViz(el);
    return;
  }

  let t = null;
  try { t = await loadRecord(id); } catch (e) { console.warn("record", id, e); }
  if (gone()) return;
  if (!t) {
    ctx.setHead({ title: shortName(row.name || "Strategy") });
    head404(el, row, row.tearsheet_error || "The tearsheet file is not in this build.");
    return;
  }
  frame(el, t, { id, rest, rows, live: !!liveRow }, ctx);
}

function frame(el, t, { id, rest, rows, live }, ctx) {
  const info = t.info || {}, bm = t.benchmark || {}, bmName = bm.label || bm.id || "benchmark";
  const avail = PERIODS.filter(([k]) => t.periods?.[k]?.available).map(([k, l]) => [k, t.periods[k].label || l]); // "In sample" comes from the record
  const headline = t.headline_block && t.periods?.[t.headline_block]?.available ? t.headline_block : avail[0]?.[0] || "full";
  let pk = periodPick[id] && t.periods?.[periodPick[id]]?.available ? periodPick[id] : headline;
  const hasTrades = !!(t.trades && t.trades.n_trades) || !!t.no_trade_log; // a private build says so where none was stored
  const TABS = [["overview", "Overview"], ["returns", "Returns"], ["risk", "Risk"], ["robustness", "Robustness"], ...(hasTrades ? [["trades", "Trades"]] : []), ["history", "History"], ["method", "Method"], ...(live ? [["live", "Live build"]] : [])];
  const old = LIVE_SUBS.includes(rest[0]);
  const want = old ? "live" : rest[0];
  let cur = TABS.some(([k]) => k === want) ? want : "overview";
  let sub = old ? rest[0] : rest[1] || "";
  const address = () => `#/research/s/${id}/${cur}${cur === "live" && sub ? `/${sub}` : ""}`;
  if (old && live) ctx.replace(address());
  const P = () => t.periods?.[pk] || {};
  const paper = id === "meanrev_etf_opt" && rows.some((s) => s.id === "meanrev_etf_opt_1540");

  const name = String(info.name || id), title = shortName(name);
  const tags = tagsOf(info, bm);
  // below the laptop width the panel head has no room for name and tags: it shows the family, the body the rest
  const phone = matchMedia("(max-width: 1079px)");
  const panelHead = () => ctx.setHead({ title: phone.matches ? famLabel(info.family) : title, tags: tags.map((x) => `<span class="sv-ht">${x}</span>`) });
  panelHead();
  phone.addEventListener?.("change", panelHead, { signal: ctx.signal });

  const facts = factsOf(t);
  const uni = facts.universe;
  const corr = correctionLine(info), upper = upperLine(info);
  const foots = [
    corr ? disclose(`<span class="note">${info.supersedes && isNum(info.supersedes.point) ? "Corrected on" : "New record,"} ${dLong(info.run_date)}</span>`, `<p class="sv-foot">${corr}</p>`) : "",
    disclose("Notes", `${info.not_passed ? `<p class="sv-foot"><b>Not passed.</b> ${esc(info.not_passed)}</p>` : ""}${upper ? `<p class="sv-foot">${upper}</p>` : ""}<p class="sv-foot sv-pnote"></p>`),
  ].join("");
  const base = baseBlock(info);
  const explain = keyFigures(t, t.periods?.[headline] || {}, headline, bmName).find((x) => (info.metric === "information_ratio" ? x.k === "Information ratio" : x.k.startsWith("Sharpe")))?.info;

  el.innerHTML = `<div class="sv-view">
    <div class="sv-id">
      <p class="sv-crumb sv-desk"><a href="#/research/list">Strategies</a> / ${esc(famLabel(info.family))}</p>
      <p class="sv-name${title === name ? " sv-phone" : ""}">${esc(name)}</p>
      <div class="sv-chips"><span class="sv-phone sv-ptags">${tags.join("")}</span>${auditTag(info.audit)}</div>
      ${info.verdict_text ? clamp(esc(info.verdict_text), { cls: "sv-lede" }) : ""}
      ${passedHtml(info)}
      ${paper ? `<p class="sv-foot">The paper account does not trade this rule but its 15:40 form: <a class="sv-link" href="#/research/s/meanrev_etf_opt_1540">see that record</a>.</p>` : ""}
      <div class="sv-wide">${facts.list(uni.length > 40 ? tip(uni, `<span class="sv-uni">${esc(uni)}</span>`, { title: "Universe", cls: "sv-unib" }) : esc(uni))}</div>
      <div class="sv-line"><p>${facts.line}</p>${disclose("Details", facts.list(esc(uni)))}</div>
      ${banners(t).map(([lead, more], i) => `<div class="sv-banner"><p><b>${lead}</b> ${more}</p><button type="button" class="info-btn" data-info="sv-ban-${i}" data-info-title="${esc(lead.replace(/\.$/, ""))}" aria-label="Explain ${esc(lead)}">i</button><div class="info" id="sv-ban-${i}"><p><b>${lead}</b> ${more}</p></div></div>`).join("")}
    </div>
    ${heroHtml(info, explain)}
    <section class="sv-keys" aria-label="Key figures">
      <div class="sv-kh"><h3>Key figures</h3>${avail.length > 1 ? `<span class="sv-one sec">Period</span><div class="seg sv-period" role="group" aria-label="Period">${avail.map(([k, l]) => `<button type="button" data-k="${k}" aria-pressed="${k === pk}"><span>${esc(l)}</span></button>`).join("")}</div>` : `<span class="sv-one sec">${esc(avail[0]?.[1] || "")}</span>`}</div>
      <div class="sv-figs"></div>
      ${base ? `<div class="sv-base">${base}</div>` : ""}
      <div class="sv-foots">${foots}</div>
    </section>
    <div class="pills sv-tabs" data-swipe-tabs role="group" aria-label="Sections">${TABS.map(([k, l]) => `<button type="button" class="pill" data-k="${k}" aria-pressed="${k === cur}">${l}</button>`).join("")}</div>
    <div class="sv-body" data-swipe-body></div>
  </div>`;

  const root = el.querySelector(".sv-view");
  const figs = root.querySelector(".sv-figs"), body = root.querySelector(".sv-body"), pills = root.querySelector(".sv-tabs");

  // "All figures" stays open when the period changes
  const drawFigs = () => {
    const wasOpen = !!figs.querySelector('[data-more][aria-expanded="true"]');
    figs.innerHTML = figStrip("sv-kf", keyFigures(t, P(), pk, bmName), "k4", { cap: 4 });
    const btn = wasOpen && figs.querySelector("[data-more]");
    if (btn) {
      figs.querySelectorAll(`[data-grp="${btn.dataset.more}"].hid-p`).forEach((n) => { n.dataset.cut = "hid-p"; n.classList.remove("hid-p"); });
      btn.setAttribute("aria-expanded", "true");
      btn.textContent = btn.dataset.less || "Show fewer";
    }
    root.querySelector(".sv-pnote").textContent = periodNote(info, P());
  };
  drawFigs();

  // on a laptop the tags keep their room and the title gives way: where it is cut, the body shows it in full
  const head = document.getElementById("ptitle");
  if (head && typeof ResizeObserver !== "undefined") {
    const ro = new ResizeObserver(() => root.querySelector(".sv-name").classList.toggle("sv-cut", head.scrollWidth > head.clientWidth + 1));
    ro.observe(head);
    ctx.signal.addEventListener("abort", () => ro.disconnect(), { once: true });
  }

  // a tab is drawn once and kept, so that its neighbour can come in under a finger; each has its own signal
  const deck = tabDeck(body, TABS.map(([k]) => k), (box, tab, signal) => {
    box.classList.add("sv-tab");
    const c = { P: P(), pk, bmName, info, id, live, sub, signal, ctx, go };
    try {
      if (tab === "live") renderLive(box, id, sub || "perf", { signal, onSub: (s) => { sub = s; ctx.replace(address()); } })?.catch((e) => console.error(e));
      else RENDER[tab](box, t, c);
      mountViz(box);
    } catch (e) {
      console.error(e);
      box.innerHTML = failed("Could not load this view.");
    }
  }, { signal: ctx.signal });
  /** Another tab, without the page moving: what is above the pills is unchanged, and the body keeps its room. */
  const hold = () => {
    const pane = el.closest("#pbody");
    if (pane) body.style.minHeight = `${pane.clientHeight}px`;
  };
  const press = () => {
    pills.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.k === cur)));
  };
  function go(tab, to = "") {
    if (!TABS.some(([k]) => k === tab) || (tab === cur && (!to || to === sub))) return;
    cur = tab;
    // the live build keeps its own part; a link to another part draws it again
    if (tab === "live" && to && to !== sub) { sub = to; deck.drop("live"); }
    ctx.replace(address());
    hold();
    press();
    deck.show(cur);
  }

  pills.addEventListener("click", (e) => {
    const b = e.target.closest("button[data-k]");
    if (b && b.dataset.k !== cur) go(b.dataset.k);
  }, { signal: ctx.signal });
  root.querySelector(".sv-period")?.addEventListener("click", (e) => {
    const b = e.target.closest("button[data-k]");
    if (!b || b.dataset.k === pk) return;
    pk = periodPick[id] = b.dataset.k;
    root.querySelectorAll(".sv-period button").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
    drawFigs();
    hold();
    deck.drop("overview", "returns", "risk"); // the tabs that show the chosen period
    deck.show(cur);
  }, { signal: ctx.signal });

  deck.show(cur);
  swipeTabs(el, { signal: ctx.signal, deck }); // it also keeps the chosen tab in sight on the bar
}

export function initStrategy() {
  registerView({
    match: (parts) => (parts.length >= 3 && parts[0] === "research" && parts[1] === "s" ? { id: parts[2], rest: parts.slice(3) } : null),
    open,
  });
}
