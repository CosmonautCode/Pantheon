// The Events page (plan 17): the event log grouped by day, newest first, with category chips,
// a villager filter and a text search. Filtering redraws the list only; no new request. The
// heading and filters stay put; only the list scrolls, so the page itself never does.
(() => {
"use strict";
const { esc } = Desk;
const CATS = {
  crime: ["punched", "stole", "broke_in", "attacked", "shoved", "killed", "contraband", "fled"],
  health: ["collapsed", "faded", "died", "carried_body", "buried", "fainted", "treated", "treated_at_clinic", "mourned"],
  town: ["proposal_submitted", "proposal_passed", "proposal_rejected", "voted", "election_opened", "election_result",
    "candidate", "petition_signed", "tax_set", "appointed", "project_done", "mayor_report", "clerk_notice",
    "treasury_notice", "notice_posted", "commented", "article_written", "newspaper"],
  justice: ["ruling", "complaint", "defended"],
  trade: ["sold", "bought", "offered", "gave", "deposited", "repaid", "requested", "worked", "job_posted", "ad_posted",
    "contributed", "salary_unpaid"],
  social: ["said", "conversation_ended", "event_held", "event_attendee", "helped", "invited", "joined_group",
    "group_formed", "left_group", "walked_with", "taught", "reaction", "glimpsed", "told", "spoke"],
};
const KIND_CAT = Object.fromEntries(Object.entries(CATS).flatMap(([c, kinds]) => kinds.map((k) => [k, c])));
const category = (kind) => KIND_CAT[kind]
  || (/^(overseer_|world_|script_|price_|weather_|trader_)|asked_overseer|prayed/.test(kind) ? "overseer" : /^boat_/.test(kind) ? "world" : "daily");
const ORDER = ["crime", "health", "town", "justice", "trade", "social", "overseer", "world", "daily"];
const filt = { cats: new Set(), who: "", q: "" }; // no category picked: show them all

function draw(el, events) {
  const q = filt.q.trim().toLowerCase();
  const shown = events.filter((e) => (!filt.cats.size || filt.cats.has(e.cat))
    && (!filt.who || e.actor === filt.who || e.target === filt.who)
    && (!q || `${e.text} ${e.kind} ${e.place}`.toLowerCase().includes(q)));
  const days = [];
  shown.forEach((e) => {
    const day = Desk.time(e.round).split(" ")[1];
    if (days.at(-1)?.day !== day) days.push({ day, rows: [] });
    days.at(-1).rows.push(e);
  });
  el.querySelector("#ev-count").textContent = `${shown.length} of ${events.length} shown`;
  el.querySelector("#ev-list").innerHTML = days.length ? days.map((d) => `<h3 class="section ev-day">Day ${d.day}</h3>
    <ul class="ev-rows">${d.rows.map((e) => `<li><span class="when">${Desk.time(e.round).slice(-5)}</span>${Desk.tag(e.cat, Desk.words(e.kind))}
      <span class="ev-who">${e.actor ? Desk.who(e.actor) : ""}</span><span class="ev-text">${esc(e.text || "")}${e.place ? ` <span class="muted">at ${esc(Desk.words(e.place))}</span>` : ""}</span></li>`).join("")}</ul>`).join("")
    : Desk.empty("No events match these filters.");
}

Desk.register("Events", async (el) => {
  const [raw, agents] = await Promise.all([Desk.api("/api/world/events?limit=400"), Desk.api("/api/agents")]);
  Desk.people(agents);
  const events = raw.reverse().map((e) => ({ ...e, cat: category(e.kind) }));
  const counts = events.reduce((m, e) => ((m[e.cat] = (m[e.cat] || 0) + 1), m), {});
  el.innerHTML = `<div class="events fit-page"><h2>Event log <span class="muted">(newest first, live)</span></h2>
    <div class="card2 ev-filters"><div class="chips">${ORDER.filter((c) => counts[c]).map((c) => `<button class="tag cat-${c} ${filt.cats.has(c) ? "on" : ""}" data-cat="${c}">${c} ${counts[c]}</button>`).join("")}
      ${filt.cats.size ? '<button class="small" data-cat="">show all</button>' : ""}</div>
      <div class="form-row"><select id="ev-who" title="Only events this villager did or had done to them"><option value="">everyone</option>
        ${agents.map((a) => `<option value="${esc(a.slug)}" ${a.slug === filt.who ? "selected" : ""}>${esc(a.name)}</option>`).join("")}</select>
      <input id="ev-q" placeholder="search the text, e.g. fish" value="${esc(filt.q)}"><span id="ev-count" class="muted"></span></div></div>
    <div id="ev-list" class="fit-scroll"></div></div>`;
  draw(el, events);
  el.querySelectorAll("[data-cat]").forEach((b) => (b.onclick = () => {
    const c = b.dataset.cat;
    if (!c) filt.cats.clear(); else if (filt.cats.has(c)) filt.cats.delete(c); else filt.cats.add(c);
    Desk.show("Events");
  }));
  el.querySelector("#ev-who").onchange = (e) => { filt.who = e.target.value; draw(el, events); };
  el.querySelector("#ev-q").oninput = (e) => { filt.q = e.target.value; draw(el, events); };
});
})();
