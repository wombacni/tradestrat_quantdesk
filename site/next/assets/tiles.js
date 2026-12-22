// The tile kit: a tile is one question, a title of at most three words and at most one emphasised figure.
import { esc } from "./util.js";
import { icon } from "./icons.js";

// laptop: [columns of 12, half rows]; phone: [columns of 2, half rows]
const SIZES = {
  small: { at: [2, 2], phone: [1, 2] },
  half: { at: [3, 2], phone: [1, 2] },
  wide: { at: [6, 2], phone: [2, 2] },
  medium: { at: [3, 4], phone: [2, 4] },
  large: { at: [6, 4], phone: [2, 4] },
};
const AWAY = ", opens the current site";

function place(size, phone, at) {
  const s = SIZES[size] || SIZES.medium, p = phone || s.phone;
  return `--w:${s.at[0]};--h:${s.at[1]};--pw:${p[0]};--ph:${p[1]}${at ? `;--c:${at[0]};--r0:${at[1]}` : ""}`;
}

/** `title`, `href` and `label` are plain text (escaped here); `right` and `body` are html. */
export function tile({ key = "", title = "", href = "", size = "medium", phone = null, at = null, right = "", cls = "", body = "", label = "", external = false } = {}) {
  const name = label || (external ? `${title}${AWAY}` : "");
  const head = href
    ? `<a class="tt" href="${esc(href)}"${name ? ` aria-label="${esc(name)}"` : ""}>${esc(title)}</a>`
    : `<span class="tt">${esc(title)}</span>`;
  return `<article class="tile s-${size}${cls ? ` ${cls}` : ""}"${key ? ` data-key="${esc(key)}"` : ""} style="${place(size, phone, at)}">` +
    `<header>${head}${external ? `<span class="ext">${icon("external", 13)}</span>` : ""}${right ? `<span class="tv">${right}</span>` : ""}</header>${body}</article>`;
}

/** The index tiles: one snapping row on the phone, ordinary grid cells on the laptop. */
export const strip = (html) => `<div class="strip">${html}</div>`;

/** A row inside a tile that is its own target. */
export function rowLink({ href, body = "", external = false, label = "", cls = "" }) {
  return `<a class="rowlink${cls ? ` ${cls}` : ""}" href="${esc(href)}"${label ? ` aria-label="${esc(external ? label + AWAY : label)}"` : ""}>${body}${external && !label ? `<span class="sr">${AWAY}</span>` : ""}</a>`;
}

/** A tile that is still loading. */
export function skeleton(size = "medium", { phone = null, at = null } = {}) {
  return `<div class="tile skel s-${size}" style="${place(size, phone, at)}" aria-hidden="true"><i></i><i></i></div>`;
}

/** A quiet error state. The router answers its button by rendering the board or view again. */
export function failed(message = "Could not load this.", { retry = true } = {}) {
  return `<div class="fail" role="status"><p>${esc(message)}</p>${retry ? '<button type="button" class="pill" data-retry>Try again</button>' : ""}</div>`;
}
