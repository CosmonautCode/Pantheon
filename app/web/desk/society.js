// The society health card at the top of the Metrics page (plan 14 E21).
"use strict";
(() => {
  const COLOUR = { green: "#2e8b57", amber: "#c98a14", red: "#c0392b" };
  Desk.societyCard = async (el) => {
    const rows = await Desk.api("/api/society");
    const card = document.createElement("div");
    card.className = "card2 society";
    card.innerHTML = `<h3 title="Each measure is judged against a target: green fine, amber watch, red act">Society health</h3><div class="tiles">${rows.map((r) =>
      `<div class="tile" title="${Desk.esc(r.about)}"><div class="v" style="color:${COLOUR[r.status]}">${Desk.esc(r.shown)}</div><div class="l">${Desk.esc(r.name)} <span style="color:${COLOUR[r.status]}">&#9679; ${r.status}</span></div></div>`).join("")}</div>`;
    el.prepend(card);
  };
})();
