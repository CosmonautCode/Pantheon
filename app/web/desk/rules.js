// The rules of government on the Town page (folded at the bottom): voting, elections and
// regime, and sleep. Bound once: the Town page re-renders live, so the forms are rebuilt often.
"use strict";
(() => {
  const READ_ONLY = document.documentElement.dataset.readOnly === "1";
  const esc = (s) => Desk.esc(String(s ?? ""));
  const num = (name, label, value, unit, help, min, max) => `<label class="r-field" title="${esc(help)}"><span class="r-label">${label}</span>
    <span class="r-input"><span class="r-pre"></span><input name="${name}" type="number" min="${min}" max="${max}" value="${value}"><span class="r-unit">${unit}</span></span>
    <span class="r-help">${esc(help)}</span></label>`;
  const tick = (name, label, on, help) => `<label class="r-field" title="${esc(help)}"><span class="r-label">${label}</span>
    <span class="r-input"><span class="r-pre"></span><input name="${name}" type="checkbox" ${on ? "checked" : ""} style="width:auto"><span class="r-unit"></span></span>
    <span class="r-help">${esc(help)}</span></label>`;
  const save = (id) => (READ_ONLY ? "" : `<div class="r-save"><span class="done" id="${id}"></span><button type="submit" class="primary">Save</button></div>`);

  Desk.townRules = (t) => {
    const v = t.vote_rules || {}, s = t.sleep_rules || { bed_from: 22, bed_to: 5, faint_wake: 40 };
    return `<div class="r-groups">
      <form class="r-group" id="vote-rules"><legend>Voting and elections</legend><div class="r-fields">
        ${num("open_hours", "Vote open for", v.open_hours ?? 24, "hours", "How long each proposal stays open", 1, 168)}
        ${num("pass_share", "Pass above", Math.round((v.pass_share ?? 0.5) * 100), "% yes", "Share of yes among yes and no votes; 50 is a simple majority", 0, 99)}
        ${tick("mandatory", "Compulsory voting", v.mandatory !== false, "Everyone must vote yes, no or abstain")}
        ${num("absence_fine", "Fine for not voting", v.absence_fine ?? 2, "€", "Paid to the Treasury at the close", 0, 50)}
        ${tick("reminders", "Extra reminders", v.reminders, "The Clerk calls for votes at 13:00 and 18:00")}
        ${num("term_days", "Governor's term", v.term_days ?? 7, "days", "Before an election opens (democracy only)", 1, 60)}
        ${tick("decrees_allowed", "Decrees allowed", v.decrees_allowed !== false, "The governor may declare a dictatorship alone")}
        ${num("petition_share", "Petition restores democracy", Math.round((v.petition_share ?? 0.5) * 100), "%", "Share of the living who must sign", 10, 95)}
      </div>${save("vr-note")}</form>
      <form class="r-group" id="sleep-rules"><legend>Sleep</legend><div class="r-fields">
        ${num("bed_from", "Bedtime from", s.bed_from, "o'clock", "Villagers awake after this are told to go home", 0, 23)}
        ${num("bed_to", "Bedtime to", s.bed_to, "o'clock", "Bedtime ends at this hour", 0, 23)}
        ${num("faint_wake", "Faint ends at", s.faint_wake, "energy", "A fainted villager wakes at this energy", 1, 100)}
      </div>${save("sr-note")}</form></div>`;
  };

  const BODY = {
    "vote-rules": (f) => ({ open_hours: Number(f.open_hours.value), pass_share: Number(f.pass_share.value) / 100,
      reminders: f.reminders.checked, term_days: Number(f.term_days.value), decrees_allowed: f.decrees_allowed.checked,
      petition_share: Number(f.petition_share.value) / 100, mandatory: f.mandatory.checked, absence_fine: Number(f.absence_fine.value) }),
    "sleep-rules": (f) => ({ bed_from: Number(f.bed_from.value), bed_to: Number(f.bed_to.value), faint_wake: Number(f.faint_wake.value) }),
  };
  const URL = { "vote-rules": "/api/economy/vote_rules", "sleep-rules": "/api/economy/sleep_rules" };
  const NOTE = { "vote-rules": "vr-note", "sleep-rules": "sr-note" };

  window.addEventListener("submit", async (ev) => {
    const id = ev.target?.id;
    if (READ_ONLY || !BODY[id]) return;
    ev.preventDefault();
    const note = document.getElementById(NOTE[id]);
    try { await Desk.post(URL[id], BODY[id](ev.target)); note.textContent = "saved"; }
    catch (err) { note.textContent = String(err.detail || "refused"); }
  });
})();
