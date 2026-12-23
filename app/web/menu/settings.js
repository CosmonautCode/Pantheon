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
      <div class="control"><input id="music-volume" type="range" min="0" max="100" step="1" value="${Math.round(m.volume * 100)}" ${m.on ? "" : "disabled"}></div></div>
    <div class="setting"><div class="lbl"><b>World sounds</b><small>Fire, bells, the helicopter, shots, zombies, hammering, when you can see where they come from</small></div>
      <div class="control"><input id="world-sound" type="range" min="0" max="100" step="1" value="${Math.round(worldSound() * 100)}"></div></div></section>`;

  // Doc 35: kept in this browser, read by the viewer's sound.js.
  const SOUND_KEY = "pantheon.worldSound";
  function worldSound() {
    try { const v = Number(JSON.parse(localStorage.getItem(SOUND_KEY) || "{}").volume); return Number.isFinite(v) ? v : 0.5; } catch { return 0.5; }
  }

  // Plan 39: comfort.js keeps these and applies them at once.
  const tick = (id, on) => `<input id="${id}" type="checkbox" ${on ? "checked" : ""}>`;
  const comfortCard = (c) => `<section class="card2 settings-form full"><h3>Comfort</h3>
    <div class="setting"><div class="lbl"><b>Text size</b><small>The panels and pages; the map keeps its own zoom</small></div>
      <div class="control"><select id="cf-text">${Comfort.SIZES.map((s) => `<option value="${s}" ${s === c.text ? "selected" : ""}>${Math.round(s * 100)}%</option>`).join("")}</select></div></div>
    <div class="setting"><div class="lbl"><b>Colour-blind chart colours</b><small>Colours that stay apart for most kinds of colour blindness</small></div>
      <div class="control">${tick("cf-safe", c.colourSafe)}</div></div>
    <div class="setting"><div class="lbl"><b>Less motion</b><small>No sliding, fading or moving backgrounds. On by itself if your computer asks for it</small></div>
      <div class="control">${tick("cf-calm", c.calm)}</div></div>
    <div class="setting"><div class="lbl"><b>Sound captions</b><small>A line at the foot of the screen names each world sound</small></div>
      <div class="control">${tick("cf-captions", c.captions)}</div></div></section>`;

  function show(el, back) {
    el.innerHTML = `<div class="menu-panel settings-page"><div class="page-head"><h2>Settings</h2></div>
      <div class="settings-grid scroll">${musicCard(Music.read())}${comfortCard(Comfort.read())}</div>
      <div class="settings-save"><span class="muted">Changes apply at once.</span>${back ? '<button class="back" id="back">Back</button>' : ""}</div></div>`;
    if (back) el.querySelector("#back").onclick = back;
    const vol = el.querySelector("#music-volume");
    el.querySelector("#music-on").onchange = (e) => { Music.set({ on: e.target.checked }); vol.disabled = !e.target.checked; };
    vol.oninput = () => Music.set({ volume: Number(vol.value) / 100 });
    el.querySelector("#cf-text").onchange = (e) => Comfort.set({ text: Number(e.target.value) });
    el.querySelector("#cf-safe").onchange = (e) => Comfort.set({ colourSafe: e.target.checked });
    el.querySelector("#cf-calm").onchange = (e) => Comfort.set({ calm: e.target.checked });
    el.querySelector("#cf-captions").onchange = (e) => Comfort.set({ captions: e.target.checked });
    el.querySelector("#world-sound").oninput = (e) => {
      try { localStorage.setItem(SOUND_KEY, JSON.stringify({ volume: Number(e.target.value) / 100 })); } catch { /* private mode */ }
    };
  }

  window.AppSettings = { show, call, esc };
})();
