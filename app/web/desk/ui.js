// Shared look for every Desk page (plan 17): villagers as a colour dot and first name that
// opens their page, needs as bars, one empty-state line, category tags, sub-tab strips, and
// cards that read as text until you press Edit.
"use strict";
(() => {
  const { esc } = Desk;
  const READ_ONLY = document.documentElement.dataset.readOnly === "1";
  const PEOPLE = {};
  const editing = new Set(); // cards you opened for editing; kept across live refreshes

  // Remember names and colours from any /api/agents answer.
  Desk.people = (agents) => {
    (agents || []).forEach((a) => (PEOPLE[a.slug] = { name: a.name, colour: a.colour || PEOPLE[a.slug]?.colour || "#9fb3c4" }));
    return agents;
  };
  Desk.nameOf = (slug) => PEOPLE[slug]?.name || slug || "?";
  Desk.first = (slug) => (PEOPLE[slug] ? PEOPLE[slug].name.split(" ")[0] : slug || "?");
  // A villager as a chip; anyone else (the market, the Overseer) as plain text.
  Desk.who = (slug, full = false) => {
    const p = PEOPLE[slug];
    if (!p) return esc(slug || "?");
    return `<a class="who" data-agent="${esc(slug)}" title="Open ${esc(p.name)}"><i class="sw" style="background:${esc(p.colour)}"></i>${esc(full ? p.name : p.name.split(" ")[0])}</a>`;
  };

  // A need from 0 to 100: red under 30, amber under 60, green above.
  Desk.level = (v) => (v < 30 ? "low" : v < 60 ? "mid" : "high");
  Desk.bar = (v, label = "") => {
    const n = Math.max(0, Math.min(100, Number(v) || 0));
    return `<span class="need ${Desk.level(n)}" title="${esc(label)}${label ? " " : ""}${n} of 100"><span class="track"><i style="width:${n}%"></i></span><b>${n}</b></span>`;
  };
  Desk.needs = (b) => (b ? `<div class="needs">${["health", "energy", "fullness", "mood", ...((b.warmth ?? 100) < 100 ? ["warmth"] : [])].map((k) =>
    `<span class="need-row"><span class="nl">${k}</span>${Desk.bar(b[k], k)}</span>`).join("")}</div>` : "");

  // How warm a relationship is, 0 to 100, and its colour: red (enemies) through amber to green
  // (close friends); pink when there is romance.
  Desk.warmth = (c) => Math.round((c.trust + (c.feeling + 100) / 2) / 2);
  Desk.tint = (c) => ((c.romance || 0) >= 40
    ? `hsl(330, 75%, ${Math.round(86 - (c.romance - 40) * 0.45)}%)`
    : `hsl(${Math.round((Desk.warmth(c) / 100) * 125)}, 65%, 78%)`);

  Desk.empty = (text) => `<p class="muted empty">${esc(text)}</p>`;
  Desk.tag = (cat, text) => `<span class="tag cat-${esc(cat)}">${esc(text ?? cat)}</span>`;
  Desk.words = (s) => String(s ?? "").replace(/_/g, " ");

  // A strip of sub-tabs; pressing one stores the choice (in the page's own variable) and redraws.
  const pickers = {};
  // ``id`` tells two strips on one page apart (it defaults to the page's name).
  Desk.subtabs = (labels, current, page, onPick, id = page) => {
    pickers[id] = onPick;
    return `<div class="subtabs" data-st="${esc(id)}" data-page="${esc(page)}">${labels.map((t) => `<button data-t="${esc(t)}" class="${t === current ? "on" : ""}">${esc(t)}</button>`).join("")}</div>`;
  };

  // Cards that show values as text until Edit: Desk.editable("goods") gives the card's class and
  // its Edit button. The read-only view never offers Edit.
  Desk.editable = (key) => ({
    cls: `editable${editing.has(key) ? "" : " locked"}`,
    button: READ_ONLY ? "" : `<button type="button" class="edit-btn small" data-edit="${esc(key)}">${editing.has(key) ? "Done" : "Edit"}</button>`,
  });

  window.addEventListener("click", (e) => {
    const agent = e.target.closest?.("[data-agent]");
    if (agent) { e.preventDefault(); Desk.show("Agents", agent.dataset.agent); return; }
    const tab = e.target.closest?.("[data-st] [data-t]");
    if (tab) {
      const strip = tab.closest("[data-st]");
      strip.querySelectorAll("[data-t]").forEach((b) => b.classList.toggle("on", b === tab)); // at once
      pickers[strip.dataset.st]?.(tab.dataset.t);
      Desk.show(strip.dataset.page || strip.dataset.st, Desk.arg, true, true);
      return;
    }
    const edit = e.target.closest?.("[data-edit]");
    if (!edit) return;
    const key = edit.dataset.edit, on = !editing.has(key);
    if (on) editing.add(key); else editing.delete(key);
    edit.closest(".editable")?.classList.toggle("locked", !on);
    edit.textContent = on ? "Done" : "Edit";
  });
})();
