// The "You" panel: walk the island as the Overseer.
(() => {
"use strict";
const { esc, api, post } = Panels;
const PLACES = ["square", "cafe", "market", "harbour", "farm", "workshop", "clinic", "library", "press", "town_hall", "watch_house", "park", "terminal"];
const READ_ONLY = document.documentElement.dataset.readOnly === "1";

function villagersHere(state, place) {
  return Object.entries(state.agents).filter(([, a]) => a.body && a.body.place === place && a.body.status !== "faded");
}

async function render(state) {
  const el = document.getElementById("me");
  if (READ_ONLY) {
    el.innerHTML = `<h4>You (read-only)</h4><p class="muted">Appearing, moving, speaking and giving are disabled on the read-only UI.</p>`;
    return;
  }
  const where = (await api("/api/overseer/where")).place;
  const here = where ? villagersHere(state, where) : [];
  const who = `<select id="av-who" title="Who you address">${here.length ? "" : '<option value="">nobody here</option>'}<option value="">everyone here</option>${here.map(([s, a]) => `<option value="${s}">${esc(a.body.name)}</option>`).join("")}</select>`;
  el.innerHTML = `<h4>${where ? `You stand at ${esc(state.places[where]?.name || where)}` : "You are not in the world"}</h4>
    <div class="form-row"><select id="av-place" title="Where to go">${PLACES.map((p) => `<option value="${p}" ${p === where ? "selected" : ""}>${p === "terminal" ? "statue" : p.replace(/_/g, " ")}</option>`).join("")}</select>
      <button id="av-go" title="Appear there, or walk there">${where ? "walk there" : "appear"}</button>
      ${where ? '<button id="av-leave" title="Fade away">leave</button>' : ""}</div>
    ${where ? `<div class="form-row">${who}</div>
    <textarea id="av-text" rows="2" maxlength="400" placeholder="what you say"></textarea>
    <div class="form-row"><button id="av-say" title="Everyone here hears you; the one you address may answer">say</button></div>
    <div class="form-row"><input id="av-cash" type="number" min="0" max="1000" value="0" title="Cash to give, in pounds">
      <input id="av-item" placeholder="item (optional)" maxlength="30" title="An item to give"><button id="av-give" title="Give to the villager chosen above">give</button></div>
    <div class="form-row"><button data-act="bless" title="Mood +15, health +5">bless</button><button data-act="heal" title="Health +30, energy +10">heal</button>
      <button data-act="unsettle" title="Mood -15">unsettle</button></div>` : ""}
    <p id="av-note" class="t"></p>`;
  const note = (r) => (document.getElementById("av-note").textContent = r.detail || "done");
  const run = (body) => post("/api/overseer/avatar", body).then(note).then(() => setTimeout(() => render(state), 400));
  document.getElementById("av-go").onclick = () => run({ action: "move", place: document.getElementById("av-place").value });
  if (!where) return;
  const target = () => document.getElementById("av-who").value || null;
  document.getElementById("av-leave").onclick = () => run({ action: "leave" });
  document.getElementById("av-say").onclick = () => run({ action: "say", text: document.getElementById("av-text").value, villager: target() });
  document.getElementById("av-give").onclick = () => run({ action: "give", villager: target(), cash: Number(document.getElementById("av-cash").value), item: document.getElementById("av-item").value || null });
  el.querySelectorAll("[data-act]").forEach((b) => (b.onclick = () => run({ action: "act", kind: b.dataset.act, villager: target() })));
}

window.Avatar = { render };
})();
