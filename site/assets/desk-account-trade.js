// "Add a trade" (#/paper/desk/trade[/<side>[/<symbol>[/<stock|coin>]]]): the form of an own trade. A static page
// cannot store it, so "Send" opens a prefilled GitHub issue in a new tab; a workflow books it at the next price.
// Simulated money only: nothing here can reach a broker.
import { registerView } from "./router.js";
import { $, $$, esc, isNum, card } from "./lab-kit.js";
import { icon } from "./icons.js";
import { loadDeskAccount } from "./market-data.js";
import { loadNames, nameOf } from "./tickers.js";
import { rememberSent } from "./desk-account-sent.js";
import { PAPER_TAG } from "./paper-data.js";
import {
  SIDES, KINDS, cleanSymbol, cleanUsd, problemsOf, issueUrl, ownBook, waitingOf, kindOf, loadKinds, kindInNames, roomOf, nameFor, fUsd, guesses,
} from "./desk-account-data.js";
import { segHtml, bindSeg, waitingRow } from "./desk-account-kit.js";

const QUICK = [500, 1000, 2500];
const SENTENCE = "Send opens a filled-in message on GitHub in a new tab: tap Create there and the trade is booked at the next price, for stocks once the market is open, in a public repository that anyone can read.";
const word = (list, k) => list.find(([x]) => x === k)?.[1] || "";

function formHtml(t, held) {
  return `<form class="dt-form" novalidate>
    <p class="dt-sim"><b>Simulated money.</b> No broker and no real order.</p>
    ${segHtml(held.length ? SIDES : SIDES.slice(0, 2), t.side, "What to do", { cls: "dt-side" })}
    <div class="dt-held" role="group" aria-label="Position to close">${held.map((p) => `<button type="button" class="pill" data-held="${esc(p.symbol)}" aria-pressed="false"><b class="mono">${esc(p.symbol)}</b><span class="mono">${fUsd(p.value)}</span></button>`).join("")}</div>
    <div class="dt-kind">${segHtml(KINDS, t.kind, "Kind")}</div>
    <div class="dt-f dt-symbol"><label for="dt-s">Symbol</label>
      <input id="dt-s" class="mono" type="text" value="${esc(t.symbol)}" placeholder="NVDA" autocomplete="off" autocapitalize="characters" autocorrect="off" spellcheck="false" enterkeyhint="next" maxlength="16" aria-describedby="dt-sh"><p class="dt-h" id="dt-sh" role="status"></p><div class="dt-quick dt-near" role="group" aria-label="Did you mean" hidden></div></div>
    <div class="dt-f dt-usd"><label for="dt-u">Amount in dollars</label>
      <input id="dt-u" class="mono" type="text" inputmode="numeric" placeholder="1500" autocomplete="off" enterkeyhint="done" maxlength="12" aria-describedby="dt-uh"><div class="dt-quick" role="group" aria-label="Common amounts">${QUICK.map((v) => `<button type="button" class="pill mono" data-usd="${v}">${fUsd(v)}</button>`).join("")}</div><p class="dt-h" id="dt-uh" role="status"></p></div>
    <p class="say dt-say" aria-live="polite"></p>
    <a class="pill dk-add dt-send" target="_blank" rel="noopener noreferrer" role="button">Send${icon("external", 16)}</a>
    <p class="dt-done" role="status" hidden>GitHub is open in another tab. The trade counts once you tap Create there; it then shows here after the next run, a stock once its market is open.</p>
    <p class="pv-line">${SENTENCE}</p>
  </form>`;
}

function sideHtml(b) {
  if (!b) return card("Own trades", '<p class="pv-line">The figures of this book are not in this build. A trade can still be sent.</p>');
  const list = waitingOf(b), room = roomOf(b);
  return `${card("Own trades", `<dl class="pv-facts"><div><dt>Value</dt><dd class="mono">${fUsd(b.equity)}</dd></div><div><dt>In positions</dt><dd class="mono">${fUsd(b.equity - room)}</dd></div><div><dt>Room for new positions</dt><dd class="mono">${fUsd(room)}</dd></div></dl>`)}
    ${list.length ? card("Waiting", `<ul class="dk-list">${list.map(waitingRow).join("")}</ul>`, { meta: "filled at the next price" }) : ""}`;
}

function mount(el, t, d, ctx) {
  const own = ownBook(d), held = own?.positions || [], signal = ctx.signal;
  if (t.side === "close" && !held.length) t.side = "buy";
  el.innerHTML = `<div class="dt">${formHtml(t, held)}<div class="dt-by">${sideHtml(own)}</div></div>`;
  const form = $(".dt-form", el), sym = $("#dt-s", el), usd = $("#dt-u", el), send = $(".dt-send", el);
  let sure = ""; // a symbol nobody here knows, sent all the same: a second press on Send means it
  let tried = false; // errors speak up only after the first attempt to send
  const now = () => ({ ...t, symbol: sym.value, usd: usd.value });
  const hint = (id, text, bad) => { const p = $(id, el); p.textContent = text; p.classList.toggle("bad", !!bad); };

  const update = () => {
    const x = now(), wrong = problemsOf(x, held), s = cleanSymbol(x.symbol, x.kind), v = cleanUsd(x.usd), closing = x.side === "close";
    const pos = held.find((p) => p.symbol === s);
    $(".dt-held", el).hidden = !closing;
    $(".dt-kind", el).hidden = closing && (!pos || !!pos.kind); // the data may not say which it is: then it can be corrected
    $(".dt-symbol", el).hidden = $(".dt-usd", el).hidden = closing;
    $$("[data-held]", el).forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.held === s)));
    $$("[data-usd]", el).forEach((b) => b.setAttribute("aria-pressed", String(Number(b.dataset.usd) === v)));
    $$(".dt-kind button", el).forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.k === x.kind)));
    // what the symbol stands for, so that a typing error is seen before it is sent
    const known = kindInNames(s), other = x.kind === "coin" ? ["stock", "etf"].includes(known) : known === "crypto";
    const name = pos ? nameFor({ ...pos, book: own }) : other ? "" : nameOf(s);
    const near = closing ? [] : guesses(x.symbol, x.kind), box = $(".dt-near", el);
    if (near.length && !(s && sure === s)) wrong.symbol = `${String(x.symbol).trim().toUpperCase()} is not known here. Did you mean ${near.length > 1 ? "one of these" : "this"}?`;
    box.hidden = !near.length;
    box.innerHTML = near.map((n) => `<button type="button" class="pill" data-near="${esc(n.symbol)}"><b class="mono">${esc(n.symbol)}</b>${n.name ? ` ${esc(n.name)}` : ""}</button>`).join("");
    if ((tried || near.length) && wrong.symbol) hint("#dt-sh", wrong.symbol, tried);
    else if (!s) hint("#dt-sh", x.kind === "stock" ? "US stocks and funds such as SPY." : "The short name, for example BTC.");
    else if (other && !pos) hint("#dt-sh", `${s} is known here as ${known === "crypto" ? "a coin" : "a stock or fund"}: ${nameOf(s)}. Is ${word(KINDS, x.kind)} right?`);
    else hint("#dt-sh", [name || "No name on file: please check the spelling.", pos ? `Held now: ${fUsd(pos.value)}.` : x.side === "sell" && own ? "Not held: selling opens a short position." : ""].filter(Boolean).join(" · "));
    const room = own ? roomOf(own) : null, grows = x.side === "buy" ? !(pos?.value < 0) : !(pos?.value > 0);
    if (tried && wrong.usd) hint("#dt-uh", wrong.usd, true);
    else if (v && isNum(room) && grows && v > room) hint("#dt-uh", `More than the room of this book, ${fUsd(room)}. It would be refused.`, true);
    else hint("#dt-uh", "Whole dollars.");
    sym.setAttribute("aria-invalid", String(tried && !!wrong.symbol));
    usd.setAttribute("aria-invalid", String(tried && !!wrong.usd));
    const ok = !wrong.symbol && !wrong.usd;
    $(".dt-say", el).textContent = ok ? (closing ? `Close ${s}, all of it.` : `${word(SIDES, x.side)} ${s} for $${v.toLocaleString("en-US")}.`) : tried && closing ? wrong.symbol : "";
    if (ok) send.href = issueUrl(x); else send.removeAttribute("href");
    send.tabIndex = 0; // also without an address: the press says what is missing
    send.classList.toggle("off", !ok);
    return wrong;
  };
  const press = (e) => {
    tried = true;
    const wrong = update();
    if (wrong.symbol || wrong.usd) {
      e?.preventDefault();
      if (!wrong.usd) sure = cleanSymbol(sym.value, t.kind);
      if (t.side !== "close") (wrong.symbol ? sym : usd).focus();
      return;
    }
    $(".dt-done", el).hidden = false;
    const x = now();
    rememberSent({ symbol: cleanSymbol(x.symbol, x.kind), kind: x.kind, side: x.side, usd: x.side === "close" ? "all" : String(cleanUsd(x.usd)) });
  };

  send.addEventListener("click", press, { signal });
  send.addEventListener("keydown", (e) => { if (e.key === " " || (e.key === "Enter" && !send.href)) { e.preventDefault(); send.click(); } }, { signal });
  form.addEventListener("submit", (e) => { e.preventDefault(); if (document.activeElement === sym && !usd.value && t.side !== "close") usd.focus(); else send.click(); }, { signal });
  form.addEventListener("keydown", (e) => { // without a submit button two fields do not submit on Enter
    if (e.key === "Enter" && e.target.matches("input")) { e.preventDefault(); form.requestSubmit(); }
  }, { signal });
  form.addEventListener("input", () => { $(".dt-done", el).hidden = true; update(); }, { signal });
  form.addEventListener("click", (e) => {
    const near = e.target.closest("[data-near]");
    if (near) { sym.value = near.dataset.near; $(".dt-done", el).hidden = true; update(); return; }
    const h = e.target.closest("[data-held]"), q = e.target.closest("[data-usd]");
    if (h) { sym.value = h.dataset.held; t.kind = kindOf(held.find((p) => p.symbol === sym.value), d, kindInNames); }
    if (q) usd.value = q.dataset.usd;
    if (h || q) { $(".dt-done", el).hidden = true; update(); }
  }, { signal });
  bindSeg($(".dt-side", el), (k) => {
    t.side = k;
    if (k === "close" && !held.some((p) => p.symbol === cleanSymbol(sym.value))) sym.value = held.length === 1 ? held[0].symbol : "";
    if (k === "close" && sym.value) t.kind = kindOf(held.find((p) => p.symbol === cleanSymbol(sym.value)), d, kindInNames);
    tried = false;
    $(".dt-done", el).hidden = true;
    update();
  }, signal);
  bindSeg($(".dt-kind .seg", el), (k) => { t.kind = k; update(); }, signal);
  update();
}

async function open(el, t, ctx) {
  ctx.setHead({ title: "Add a trade", tags: [PAPER_TAG] });
  const [d] = await Promise.all([loadDeskAccount(), loadNames(), loadKinds()]);
  if (ctx.signal.aborted) return;
  const pos = ownBook(d)?.positions?.find((p) => p.symbol === t.symbol);
  mount(el, { ...t, kind: t.kind || (pos ? kindOf(pos, d, kindInNames) : "stock") }, d, ctx);
}

/** { side, symbol, kind } of an address, or null. Anything unknown in it is left empty. */
export function tradeRoute(parts) {
  if (parts[0] !== "paper" || parts[1] !== "desk" || parts[2] !== "trade" || parts.length > 6) return null;
  const kind = KINDS.some(([k]) => k === parts[5]) ? parts[5] : "";
  return { side: SIDES.some(([k]) => k === parts[3]) ? parts[3] : "buy", symbol: cleanSymbol(parts[4], kind || "coin") || cleanSymbol(parts[4]), kind };
}

export function initDeskTrade() {
  registerView({ match: tradeRoute, open });
}
