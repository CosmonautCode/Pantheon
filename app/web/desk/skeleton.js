// Skeleton loading (plan 16 polish): while a Desk page loads for the first time, show grey
// shapes of what it will hold (tiles, chart cards, tables) instead of the word "Loading".
"use strict";
(() => {
  const line = (w) => `<div class="sk sk-line" style="width:${w}%"></div>`;
  const tiles = (n) => `<div class="tiles">${'<div class="sk sk-tile"></div>'.repeat(n)}</div>`;
  const chart = () => `<div class="card2 sk-card"><div class="sk sk-h3"></div><div class="sk sk-chart"></div></div>`;
  const text = (rows) => `<div class="card2 sk-card"><div class="sk sk-h3"></div>${[90, 75, 82, 60, 70].slice(0, rows).map(line).join("")}</div>`;
  const table = (rows) => `<div class="card2"><div class="sk sk-h3"></div>${'<div class="sk sk-row"></div>'.repeat(rows)}</div>`;
  const grid = (cls, cards) => `<div class="${cls}">${cards.join("")}</div>`;

  const LAYOUTS = {
    Insights: () => line(30) + tiles(9) + grid("grid3", Array.from({ length: 3 }, chart)),
    Economy: () => tiles(5) + table(3) + grid("grid2", [table(6), table(6)]),
    Overview: () => tiles(6) + grid("grid3", Array.from({ length: 6 }, () => text(4))),
    Agents: () => text(4) + table(6),
    Events: () => text(2) + table(10),
    Overseer: () => line(40) + grid("grid3", Array.from({ length: 9 }, () => text(3))),
    Government: () => tiles(4) + grid("grid2", [text(5), text(5), table(5), table(5)]),
    Relationships: () => table(10),
    Rumours: () => grid("grid2", [table(6), table(6)]),
    Timeline: () => tiles(7) + table(8),
  };

  Desk.skeleton = (name) => {
    // The Overseer has no grey shapes: its dark page waits, then the UI fades in (overseer.css).
    if (name === "Overseer") return '<div class="os-page fit-page" aria-busy="true" aria-label="Loading Overseer"></div>';
    const body = (LAYOUTS[name] || (() => tiles(4) + table(8)))();
    return `<div class="skeleton" aria-busy="true" aria-label="Loading ${Desk.esc(name)}"><div class="sk sk-title"></div>${body}</div>`;
  };
  Desk.skeletonLines = (n = 3) => [92, 70, 84, 55].slice(0, n).map(line).join("");
})();
