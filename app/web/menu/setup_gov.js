// The starting government on the New simulation screen (plan 21): a governor, a treasurer, up to
// two councillors and a constable. Left as they are, the village starts as before: no governor
// until one is elected, Waffles as treasurer. Only the agents you picked can hold a seat; the
// lists follow the roster. The starting laws and the presets are in setup_laws.js (doc 34).
"use strict";
(() => {
  const KEYS = ["STARTING_OFFICES", "STARTING_COUNCIL", "STARTING_LAWS"];
  const esc = (s) => Menu.esc(s);

  const pick = (id, none, title) => `<label class="gov-pick"><span>${title}</span><select id="${id}" data-none="${esc(none)}"></select></label>`;

  function html() {
    return `<div class="section-head"><h3>Government</h3><span class="muted">day one; empty seats work as normal</span></div>
      <div class="gov-grid">${pick("gov-mayor", "Elected later", "Governor")}${pick("gov-treasurer", "Nobody", "Treasurer")}
        ${pick("gov-c1", "Nobody", "Councillor")}${pick("gov-c2", "Nobody", "Councillor")}${pick("gov-constable", "Nobody", "Constable")}</div>`;
  }

  // Refill the four lists with the agents now ticked, keeping each choice that is still allowed.
  function sync(el, roster, factory) {
    const on = new Set([...el.querySelectorAll("[data-villager]:checked")].map((i) => i.dataset.villager));
    const people = roster.filter((v) => on.has(v.slug));
    const start = { "gov-mayor": factory.mayor || "", "gov-treasurer": factory.treasurer || "", "gov-c1": "", "gov-c2": "", "gov-constable": "" };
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
    if (v("gov-constable")) offices.constable = v("gov-constable");
    const council = [...new Set([v("gov-c1"), v("gov-c2")].filter(Boolean))];
    const out = {};
    if (JSON.stringify(offices) !== JSON.stringify(factory.offices)) out.STARTING_OFFICES = offices;
    if (council.length) out.STARTING_COUNCIL = council;
    return out;
  }

  window.SetupGov = { KEYS, html, sync, read };
})();
