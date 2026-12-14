// The Settings page (plan 16, restyled), shared by the main menu and the Esc menu: Music. The
// model, its keys and its pace are on the AI page (ai.js, plan 28). Music is kept in the window's
// own storage, not on the server, so it applies at once and needs no Save.
"use strict";
(() => {
  // Shared with the AI page (ai.js, ai_models.js, ai_tour.js, ai_engine.js).
  const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const call = async (url, method = "GET", body) => {
    const r = await fetch(url, { method, headers: { "Content-Type": "application/json" }, body: body ? JSON.stringify(body) : undefined });
    const out = await r.json().catch(() => ({}));
    if (!r.ok) throw out;
    return out;
  };

  const musicCard = (m) => `<section class="card2 settings-form full"><h3>Music</h3>
    <div class="setting"><div class="lbl"><b>Music</b><small>The theme on the main menu, and quieter in a simulation</small></div>
      <div class="control"><input id="music-on" type="checkbox" ${m.on ? "checked" : ""}></div></div>
    <div class="setting"><div class="lbl"><b>Volume</b><small>Applies at once</small></div>
      <div class="control"><input id="music-volume" type="range" min="0" max="100" step="1" value="${Math.round(m.volume * 100)}" ${m.on ? "" : "disabled"}></div></div></section>`;

  function show(el, back) {
    el.innerHTML = `<div class="menu-panel settings-page"><div class="page-head"><h2>Settings</h2></div>
      <div class="settings-grid scroll">${musicCard(Music.read())}</div>
      <div class="settings-save"><span class="muted">Changes apply at once.</span>${back ? '<button class="back" id="back">Back</button>' : ""}</div></div>`;
    if (back) el.querySelector("#back").onclick = back;
    const vol = el.querySelector("#music-volume");
    el.querySelector("#music-on").onchange = (e) => { Music.set({ on: e.target.checked }); vol.disabled = !e.target.checked; };
    vol.oninput = () => Music.set({ volume: Number(vol.value) / 100 });
  }

  window.AppSettings = { show, call, esc };
})();
