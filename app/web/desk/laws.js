// The Laws tab (doc 25): the laws in force carved on stone tablets, numbered in Roman numerals,
// in the same stone hall as the Chamber; and beside them the record of every decided vote.
"use strict";
(() => {
  const { esc } = Desk;

  function roman(n) {
    const marks = [[1000, "M"], [900, "CM"], [500, "D"], [400, "CD"], [100, "C"], [90, "XC"], [50, "L"],
      [40, "XL"], [10, "X"], [9, "IX"], [5, "V"], [4, "IV"], [1, "I"]];
    let out = "";
    for (const [v, m] of marks) while (n >= v) { out += m; n -= v; }
    return out;
  }

  const tablet = (law, i) => `<article class="lw-tablet">
      <span class="ch-role">Article ${roman(i + 1)}</span>
      <p class="lw-text">${esc(law.text)}</p>
      <span class="lw-meta">${esc(law.kind.replace(/_/g, " "))} | ${law.data?.founding ? "since day one" : `in force since ${esc(Desk.time(law.round))}`}</span></article>`;

  function render(t, p, people) {
    const n = t.nation || {};
    const decided = t.proposals.filter((x) => x.status !== "open");
    const title = p.regime === "dictatorship" ? "The decrees and laws of the" : "The laws of the";
    return `<div class="ch-hall lw-hall">
      ${Chamber.banner("ch-side left")}${Chamber.banner("ch-side right")}
      <h2 class="ch-name">${esc(title)} ${esc(n.name || "Republic")}</h2>
      <div class="lw-body">
        <section class="lw-tablets">${t.laws.length ? t.laws.map(tablet).join("")
          : '<p class="ch-vacant">No law is carved yet. A proposal that passes at the Government Hall becomes law.</p>'}</section>
        <aside class="lw-record"><h3 class="ch-role">The record of votes</h3>
          ${decided.length ? `<ul class="decided">${decided.map((x) => Ballot.decided(x, people)).join("")}</ul>` : '<p class="ch-vacant">No vote has closed yet.</p>'}</aside>
      </div></div>`;
  }

  window.Laws = { render };
})();
