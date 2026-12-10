// Society health as a scorecard strip on the Insights page (plan 19): one chip per measure (a
// status dot, its name and value), the ones to act on first, then those to watch, then the
// fine ones, under a one-line summary. Each chip names the topic its charts are in.
"use strict";
(() => {
  const ORDER = { red: 0, amber: 1, green: 2 };
  const WORD = { red: "act now", amber: "watch", green: "fine" };
  const TOPIC = {
    "Sleeping now": "Wellbeing", "Faints today": "Wellbeing", "Cash runway": "Money",
    "Treasury runway": "Money", Debt: "Money", "Trade balance": "Money", Inequality: "Money",
    Turnout: "Crime and politics", Regime: "Crime and politics",
  };

  Desk.scorecard = (rows) => {
    const esc = Desk.esc, n = (s) => rows.filter((r) => r.status === s).length;
    const chips = [...rows].sort((a, b) => ORDER[a.status] - ORDER[b.status]).map((r) =>
      `<button class="sc-chip ${r.status}" data-topic="${esc(TOPIC[r.name] || "")}" title="${esc(r.about)}. Status: ${WORD[r.status]}.${TOPIC[r.name] ? ` Click to see ${TOPIC[r.name]}.` : ""}">
        <i></i><span>${esc(r.name)}</span><b>${esc(r.shown)}</b></button>`).join("");
    return `<section class="scorecard"><div class="sc-head"><h3>Society health</h3>
      <span class="sc-sum"><b class="red">${n("red")} to act</b><b class="amber">${n("amber")} to watch</b><b class="green">${n("green")} fine</b></span></div>
      <div class="sc-chips">${chips}</div></section>`;
  };
})();
