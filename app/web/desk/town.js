// The Government page (plan 16, fitted in plan 20, doc 25; it was the Town page): the whole
// page is a stone hall, with its tabs along the top. Chamber (the government as a hierarchy with
// the ballot on its floor, chamber.js), Laws (the laws as tablets and the record of votes,
// laws.js), Civic life and Rules (civic.js), Diplomacy (diplomacy.js). Only the panels scroll.
"use strict";
(() => {
  const { esc } = Desk;
  let tab = "Chamber";
  let last = null; // the last data loaded: a tab switch draws from it at once, with no request

  Desk.register("Government", async (el) => {
    const [t, people] = Desk.tabbing && last ? last : await Promise.all([Desk.api("/api/town"), Desk.api("/api/agents")]);
    last = [t, people];
    Desk.people(people);
    const p = t.politics || { regime: "democracy", council: [], council_items: [] };
    const n = t.nation || {}, rules = t.vote_rules || { pass_share: 0.5 };
    Chamber.fly(p.style || p.regime, n.flag);
    const foreign = tab === "Diplomacy" ? await Desk.api("/api/diplomacy") : null;
    const body = foreign ? Diplomacy.render(foreign.nations) : tab === "Laws" ? Laws.render(t, p, people) : tab === "Civic life" ? Civic.render(t)
      : tab === "Rules" ? Civic.rules(t, Desk.editable("town-rules")) : Chamber.render(t, p, people, rules);
    el.innerHTML = `<div class="town-page fit-page chamber">
      ${Desk.subtabs(["Chamber", "Laws", "Civic life", "Diplomacy", "Rules"], tab, "Government", (x) => (tab = x))}<div class="town-body">${body}</div></div>`;
  });
})();
