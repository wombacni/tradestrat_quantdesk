// Markets, Research and Paper until their stages are built: the title and the way to the current pages.
import { registerBoard } from "./router.js";
import { icon } from "./icons.js";

const PAGES = [
  ["markets", "Markets", [["Overview", "../#/"], ["Sectors & stocks", "../#/m/sectors"], ["Rotation", "../#/m/rotation"], ["Volatility", "../#/m/vol"]]],
  ["research", "Research", [["Strategies", "../#/strategies"], ["History", "../#/history"]]],
  ["paper", "Paper", [["Paper book", "../#/strategies"]]],
];

const link = (label, href, attrs = "") =>
  `<a class="pill"${href ? ` href="${href}"` : ""}${attrs}>${label}${icon("external", 14)}<span class="sr">, opens the current site</span></a>`;

export function initBoards() {
  for (const [id, title, links] of PAGES) {
    registerBoard(id, {
      path: `#/${id}`,
      title,
      async render(root) {
        root.innerHTML = `<div class="lead"><h1>${title}</h1></div>
          <article class="tile soon"><header><span class="tt">Current site</span></header>
          <p class="soon-t">Opens in a later stage</p>
          <div class="plain">${link("This page", "", " data-old-link hidden")}${links.map(([l, h]) => link(l.replace("&", "&amp;"), h)).join("")}</div></article>`;
      },
    });
  }
}
