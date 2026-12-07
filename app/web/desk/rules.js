// The sleep rules card on the Town page: bedtime hours and the energy at which a faint ends.
"use strict";
(() => {
  const hour = (h) => `${String(h).padStart(2, "0")}:00`;
  const READ_ONLY = document.documentElement.dataset.readOnly === "1";

  Desk.sleepCard = (r) => {
    const sr = r || { bed_from: 22, bed_to: 5, faint_wake: 40 };
    return `<form class="card2 vote-rules" id="sleep-rules" title="Sleep rules. Villagers awake in bedtime hours see a line telling them to go home and sleep.">
      <b>Sleep rules</b>
      <label title="Bedtime starts at this hour (0-23); now ${hour(sr.bed_from)}">bedtime from <input name="bed_from" type="number" min="0" max="23" value="${sr.bed_from}"></label>
      <label title="Bedtime ends at this hour (0-23); now ${hour(sr.bed_to)}">to <input name="bed_to" type="number" min="0" max="23" value="${sr.bed_to}"></label>
      <label title="A villager who fainted stays unconscious until their energy reaches this level">faint ends at <input name="faint_wake" type="number" min="1" max="100" value="${sr.faint_wake}"> energy</label>
      ${READ_ONLY ? "" : `<button type="submit">Save</button>`}<span class="done" id="sr-note"></span></form>`;
  };

  // Regime, council, budget and election at a glance.
  Desk.politicsCard = (p) => {
    if (!p) return "";
    const name = (s) => Desk.esc(s);
    const e = p.election;
    const votes = e ? Object.values(e.votes).reduce((m, c) => ((m[c] = (m[c] || 0) + 1), m), {}) : {};
    const election = e ? `election open: ${e.candidates.map((c) => `${name(c)} ${votes[c] || 0}`).join(", ") || "no candidates yet"}` : "no election open";
    const b = p.budget ? `budget aid £${p.budget.spent.aid}/${p.budget.caps.aid}, repairs £${p.budget.spent.repairs}/${p.budget.caps.repairs}` : "no budget";
    return `<div class="card2 vote-rules" title="The state of the island's politics"><b>Politics</b>
      <span>regime <b style="color:${p.regime === "democracy" ? "#2e8b57" : "#c0392b"}">${name(p.regime)}</b></span>
      <span>council: ${p.council.map(name).join(", ") || "none"}${p.council_items.length ? ` (${p.council_items.length} waiting)` : ""}</span>
      <span>${b}</span><span>${election}</span>
      <span>term ends round ${p.term_end ?? "-"}</span></div>`;
  };

  // Bound once for the page: the Town page re-renders live, so the form is rebuilt often.
  window.addEventListener("submit", async (ev) => {
    if (READ_ONLY) return;
    if (!ev.target || ev.target.id !== "sleep-rules") return;
    ev.preventDefault();
    const f = ev.target;
    const note = document.getElementById("sr-note");
    try {
      await Desk.post("/api/economy/sleep_rules", { bed_from: Number(f.bed_from.value), bed_to: Number(f.bed_to.value),
        faint_wake: Number(f.faint_wake.value) });
      note.textContent = "saved";
    } catch (err) { note.textContent = String(err.detail || "refused"); }
  });
})();
