// Tab "Trades": scope, trade statistics, result in R, how trades ended, recent trades.
import { esc, clamp } from "./util.js";
import { barsChart, readoutHtml } from "./charts-lab.js";
import { fullTable } from "./full-table.js";
import { namedHtml, pairHtml } from "./tickers.js";
import { isNum, fNum, fPct, fSgnPct, dir, dShort, dLong, yr, thousands, figStrip, table, card, none, capCls, more } from "./lab-kit.js";

const esc0 = (s) => esc(String(s).replace(/_/g, " "));

export function render(root, t, { signal }) {
  const x = t.trades, all = x?.all;
  if (!x?.n_trades) { root.innerHTML = none("This record has no trade log: its test stored none."); return; }
  const basisR = x.basis === "r_multiple";
  const f = (v) => (basisR ? (isNum(v) ? `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v).toFixed(2)}R` : "–") : fSgnPct(v, 2));
  const items = [
    { k: "Trades", v: thousands(x.n_trades), s: isNum(x.trades_per_year) ? `${fNum(x.trades_per_year, 1)} a year` : "", info: `Round trips in the log${x.first_entry ? `, ${dLong(x.first_entry)} to ${dLong(x.last_exit)}` : ""}.` },
    { k: "Win rate", v: fPct(x.win_rate, 0), s: isNum(x.median_trade) ? `median trade ${f(x.median_trade)}` : "", info: "Share of trades that made money. A low win rate is fine if the winners are big enough (see payoff)." },
    { k: "Average win", v: f(x.avg_win), klass: "up", s: isNum(x.best_trade) ? `best ${f(x.best_trade)}` : "", info: "Average result of the winning trades." },
    { k: "Average loss", v: f(x.avg_loss), klass: "down", s: isNum(x.worst_trade) ? `worst ${f(x.worst_trade)}` : "", info: "Average result of the losing trades." },
    { k: "Payoff ratio", v: fNum(x.payoff_ratio), s: "average win ÷ average loss", info: "How much bigger the average win is than the average loss. With a payoff of 2 you only need to be right a third of the time to break even." },
    { k: "Expectancy", v: f(x.expectancy), klass: dir(x.expectancy), s: "average per trade", info: "The average result of a trade, winners and losers together: win rate × average win + loss rate × average loss. Positive means the trades earn money on average." },
    { k: "Hold, winners", v: isNum(x.avg_holding_days_winners) ? `${fNum(x.avg_holding_days_winners, 1)} d` : "–", s: "average holding time", info: "How long winning trades were held on average." },
    { k: "Hold, losers", v: isNum(x.avg_holding_days_losers) ? `${fNum(x.avg_holding_days_losers, 1)} d` : "–", s: "average holding time", info: "How long losing trades were held. Cutting losers faster than winners is the usual shape of a trend or breakout strategy." },
  ];
  const rm = x.r_multiple, ex = x.exit_reasons || [], rec = x.recent || [];
  const stopped = ex.some((e) => /stop/i.test(String(e.exit_reason))); // trades that end by a stop: "has no stops" would be wrong
  const exits = ex.length ? `<div class="sv-exits">${ex.map((e) => `<div><div class="sv-exh"><b>${esc0(e.exit_reason)}</b><span class="mono sec">${thousands(e.count)} · ${fPct(e.share, 0)}</span></div><span class="sv-track"><i style="width:${Math.max(1, (e.share || 0) * 100)}%"></i></span><div class="sv-exs sec">average ${f(e.avg_result)} · ${fPct(e.win_rate, 0)} won</div></div>`).join("")}</div>` : none("No exit reasons recorded.");
  const priced = rec.some((r) => isNum(r.entry_price)); // private trade logs hold the prices
  const recent = rec.length ? table({
    head: ["Exit", "Symbol", "Side", "Days", ...(priced ? ["Entry price", "Exit price"] : []), "Result", "Exit reason"],
    fold: priced ? { 2: 1, 3: [1, (n) => `${n} days`], 4: [1, (v) => `in ${v}`], 5: [1, (v) => `out ${v}`], 7: 6 } : { 2: 1, 3: [1, (n) => `${n} days`], 5: 4 },
    align: ["l", "l", "l", "r", ...(priced ? ["r", "r"] : []), "r", "l"],
    rows: rec.map((r, i) => ({ cls: capCls(i, 10, 8), grp: "sv-trd", cells: [dShort(r.exit_date) + `<small class="sv-sub">${yr(r.exit_date)}</small>`, r.symbol ? (String(r.symbol).includes("/") ? pairHtml(r.symbol) : namedHtml(String(r.symbol))) : "–", r.side === "short" ? `<span class="down">short</span>` : `long`, isNum(r.days) ? String(r.days) : "–", ...(priced ? [fNum(r.entry_price), fNum(r.exit_price)] : []), `<span class="${dir(basisR ? r.r_multiple : r.ret)}">${f(basisR ? r.r_multiple : r.ret)}</span>`, esc0(r.exit_reason ?? "–")] })),
  }) + `<div class="more-wrap">${more("sv-trd", rec.length, 10, { phone: 8 })}</div>` : none("No trades in the log.");
  root.innerHTML = `
    ${x.scope_note ? `<div class="sv-note">${clamp(esc(x.scope_note), { lines: 2 })}</div>` : ""}
    ${card("Trade statistics", figStrip("sv-tr", items, "k4"), { meta: `${thousands(x.n_trades)} trades`, info: esc(x.basis_note || (basisR ? "Results in units of initial risk (R)." : "Results are each trade's net return.")) })}
    <div class="sv-pair">
      ${card(basisR ? "Result in R" : "Result per trade", rm?.bins?.length ? `<div class="sv-rhist"></div>` : none(basisR ? "No R-multiples recorded." : stopped ? "The trade log records no risk per trade, so results are each trade's net return, not units of risk (R)." : "The strategy has no stops, so results are not measured in units of risk (R)."), { meta: "number of trades", info: "R is the initial risk of a trade (the distance to its stop). A +2R trade made twice what it risked; −1R is a full stop-out. The bars show how the trades fall, with the tails collected in the end bars.<p class='sv-hnote'></p>" })}
      ${card("How trades ended", exits, { meta: "share of trades" })}
    </div>
    ${all ? card("All trades", `<div class="sv-alltrades"></div>`, { meta: `${thousands(all.rows)}, newest first`, info: "Every trade of the log. Prices are those of the day, adjusted for later splits. Cost: what the round trip was charged, as a share of the money in the trade. Weight: share of the capital put into the trade. A dash means the log does not have the figure." })
    : card("Recent trades", recent, { meta: `latest ${rec.length}` })}`;
  if (all) fullTable(root.querySelector(".sv-alltrades"), all, { signal, label: "trades" });

  if (!rm?.bins?.length) return;
  const box = root.querySelector(".sv-rhist");
  box.innerHTML = `<div class="readout sv-read" aria-live="polite"></div><div class="sv-plot"></div>`;
  const show = (i) => {
    box.querySelector(".readout").innerHTML = i == null ? "Tap a bar for its count."
      : readoutHtml([["Result", `${rm.bins[i].bin_lo}R to ${rm.bins[i].bin_hi}R`], ["Trades", thousands(rm.bins[i].count)]]);
  };
  show(null);
  barsChart(box.querySelector(".sv-plot"), {
    cats: rm.bins.map((b) => `${b.bin_lo}`), catLabel: (i) => (rm.bins[i].bin_lo % 1 === 0 ? `${rm.bins[i].bin_lo}` : ""), fmt: (v) => String(Math.round(v)),
    series: [{ name: "Trades", color: "var(--s1)", values: rm.bins.map((b) => b.count), colorFn: (v, i) => (rm.bins[i].bin_hi <= 0 ? "var(--down)" : "var(--up)") }],
    signal, label: basisR ? "Result in R" : "Result per trade", onRead: show,
  });
  root.querySelector(".sv-hnote").textContent = `${fPct(rm.share_at_least_1r, 0)} of trades made at least +1R, ${fPct(rm.share_at_least_3r, 0)} at least +3R. Median ${f(rm.median)}, middle 80% from ${f(rm.p10)} to ${f(rm.p90)}.${rm.bins_note ? ` ${rm.bins_note}.` : ""}`;
}
