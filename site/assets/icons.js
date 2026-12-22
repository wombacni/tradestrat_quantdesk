// The one interface icon set: 24 px grid, 1.6 stroke, round caps and joins, currentColor. No DOM, no imports.
// The navigation and header icons in index.html are copies of these paths, so nothing flashes before the modules run.
const PATHS = {
  market: '<path d="M3.5 17 9 11.5l3.5 3.5L20 7.5"/><path d="M15 7.5h5v5"/>',
  strategies: '<rect x="3.75" y="3.75" width="7" height="7" rx="2"/><rect x="13.25" y="3.75" width="7" height="7" rx="2"/><rect x="3.75" y="13.25" width="7" height="7" rx="2"/><rect x="13.25" y="13.25" width="7" height="7" rx="2"/>',
  history: '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/>',
  search: '<circle cx="10.75" cy="10.75" r="6.5"/><path d="m15.5 15.5 4.5 4.5"/>',
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 3v2M12 19v2M3 12h2M19 12h2M5.6 5.6 7 7M17 17l1.4 1.4M18.4 5.6 17 7M7 17l-1.4 1.4"/>',
  moon: '<path d="M20 14.2A8.2 8.2 0 0 1 9.8 4a8.2 8.2 0 1 0 10.2 10.2z"/>',
  close: '<path d="m6.5 6.5 11 11M17.5 6.5l-11 11"/>',
  "chev-left": '<path d="m14.5 6-6 6 6 6"/>',
  "chev-right": '<path d="m9.5 6 6 6-6 6"/>',
  "chev-down": '<path d="m6 9.5 6 6 6-6"/>',
  "chev-up": '<path d="m6 14.5 6-6 6 6"/>',
  arrow: '<path d="M4.5 12h15M13.5 6l6 6-6 6"/>',
  external: '<path d="M7 17 17 7M8.5 7H17v8.5"/>',
  plus: '<path d="M12 5.5v13M5.5 12h13"/>',
  minus: '<path d="M5.5 12h13"/>',
};

export const icon = (name, size = 18) =>
  `<svg class="ic ic-${name}" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">${PATHS[name] || ""}</svg>`;
