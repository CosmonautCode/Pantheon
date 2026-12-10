// The Town page (plan 16, fitted in plan 20, doc 25): the whole page is a stone hall, with its
// tabs along the top. Chamber (the government as a hierarchy with the ballot on its floor,
// chamber.js), Laws (the laws as tablets and the record of votes, laws.js), Civic life and Rules
// (civic.js). Only the panels scroll.
"use strict";
(() => {
  const { esc } = Desk;
  let tab = "Chamber";

  Desk.register("Town", async (el) => {
    const [t, people] = await Promise.all([Desk.api("/api/town"), Desk.api("/api/agents")]);
    Desk.people(people);
    const p = t.politics || { regime: "democracy", council: [], council_items: [] };
    const n = t.nation || {}, rules = t.vote_rules || { pass_share: 0.5 };
    const body = tab === "Laws" ? Laws.render(t, p) : tab === "Civic life" ? Civic.render(t)
      : tab === "Rules" ? Civic.rules(t, Desk.editable("town-rules")) : Chamber.render(t, p, people, rules);
    el.innerHTML = `<div class="town-page fit-page chamber" style="--flag:${esc(n.flag || "#2b8fd6")}">
      ${Desk.subtabs(["Chamber", "Laws", "Civic life", "Rules"], tab, "Town", (x) => (tab = x))}<div class="town-body">${body}</div></div>`;
  });
})();
