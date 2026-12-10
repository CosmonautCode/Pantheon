// The starting government on the New simulation screen (plan 21): a governor, a treasurer, up to
// two councillors and the laws in force on day one. Left as they are, the village starts as
// before: no governor until one is elected, Waffles as treasurer. Only the agents you picked can
// hold a seat; the lists follow the roster.
"use strict";
(() => {
  const KEYS = ["STARTING_OFFICES", "STARTING_COUNCIL", "STARTING_LAWS"];
  const esc = (s) => Menu.esc(s);

  const pick = (id, none, title) => `<label class="gov-pick"><span>${title}</span><select id="${id}" data-none="${esc(none)}"></select></label>`;

  function html() {
    return `<div class="section-head"><h3>Government</h3><span class="muted">day one; empty seats work as normal</span></div>
      <div class="gov-grid">${pick("gov-mayor", "Elected later", "Governor")}${pick("gov-treasurer", "Nobody", "Treasurer")}
        ${pick("gov-c1", "Nobody", "Councillor")}${pick("gov-c2", "Nobody", "Councillor")}</div>
      <label class="gov-laws"><span>Starting laws <small class="muted">one per line, up to 10</small></span>
        <textarea id="gov-laws" rows="3" maxlength="3000" placeholder="e.g. No fishing after dark."></textarea></label>`;
  }

  // Refill the four lists with the agents now ticked, keeping each choice that is still allowed.
  function sync(el, roster, factory) {
    const on = new Set([...el.querySelectorAll("[data-villager]:checked")].map((i) => i.dataset.villager));
    const people = roster.filter((v) => on.has(v.slug));
    const start = { "gov-mayor": factory.mayor || "", "gov-treasurer": factory.treasurer || "", "gov-c1": "", "gov-c2": "" };
    for (const id of Object.keys(start)) {
      const box = el.querySelector(`#${id}`);
      const keep = box.dataset.ready ? box.value : start[id];
      box.innerHTML = `<option value="">${esc(box.dataset.none)}</option>${people.map((v) => `<option value="${esc(v.slug)}">${esc(v.name)}</option>`).join("")}`;
      box.value = people.some((v) => v.slug === keep) ? keep : "";
      box.dataset.ready = "1";
    }
  }

  // The settings this section sets; only what differs from the factory is sent.
  function read(el, factory) {
    const v = (id) => el.querySelector(`#${id}`).value;
    const offices = { ...factory.offices, mayor: v("gov-mayor"), treasurer: v("gov-treasurer") };
    const council = [...new Set([v("gov-c1"), v("gov-c2")].filter(Boolean))];
    const laws = el.querySelector("#gov-laws").value.split("\n").map((t) => t.trim()).filter(Boolean);
    if (laws.length > 10) throw new Error("at most 10 starting laws");
    const out = {};
    if (JSON.stringify(offices) !== JSON.stringify(factory.offices)) out.STARTING_OFFICES = offices;
    if (council.length) out.STARTING_COUNCIL = council;
    if (laws.length) out.STARTING_LAWS = laws;
    return out;
  }

  window.SetupGov = { KEYS, html, sync, read };
})();
