// The Settings page (plan 16, restyled), shared by the main menu and the Esc menu: Music and
// Sharing. The model, its keys and its pace moved to the AI page (ai.js, plan 28). Unsaved
// changes are flagged until you save. The Music card applies at once and needs no Save.
"use strict";
(() => {
  const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const call = async (url, method = "GET", body) => {
    const r = await fetch(url, { method, headers: { "Content-Type": "application/json" }, body: body ? JSON.stringify(body) : undefined });
    const out = await r.json().catch(() => ({}));
    if (!r.ok) throw out;
    return out;
  };
  // [key, label, kind, help], in cards.
  const CARDS = [
    ["Sharing", [
      ["read_only_enabled", "Read-only server", "switch", "A second page that others can watch but not change (restart to apply)"],
      ["read_only_port", "Read-only port", "number", "The port that page is served on"],
    ]],
  ];

  const bones = (n) => Array.from({ length: n }, (_, i) => `<div class="sk sk-line" style="width:${[88, 64, 76, 70][i % 4]}%"></div>`).join("");
  const skeleton = () => `<div class="menu-panel skeleton" aria-busy="true"><div class="sk sk-title"></div><div class="settings-grid">
    <div class="card2 full"><div class="sk sk-h3"></div>${bones(2)}</div><div class="card2 full"><div class="sk sk-h3"></div>${bones(2)}</div></div></div>`;

  const input = (s, [k, label, kind, help]) => `<div class="setting${kind === "text" ? " stack" : ""}"><div class="lbl"><b>${label}</b><small>${help}</small></div>
    <div class="control">${kind === "switch" ? `<input data-k="${k}" type="checkbox" ${s[k] ? "checked" : ""}>`
      : `<input data-k="${k}" type="${kind}" step="any" value="${esc(s[k])}">`}</div></div>`;

  // The music card: kept in this browser, not on the server, so it applies at once with no Save.
  const musicCard = (m) => `<section class="card2 settings-form full"><h3>Music</h3>
    <div class="setting"><div class="lbl"><b>Music</b><small>The theme on the main menu, and quieter in a simulation</small></div>
      <div class="control"><input id="music-on" type="checkbox" ${m.on ? "checked" : ""}></div></div>
    <div class="setting"><div class="lbl"><b>Volume</b><small>Applies at once</small></div>
      <div class="control"><input id="music-volume" type="range" min="0" max="100" step="1" value="${Math.round(m.volume * 100)}" ${m.on ? "" : "disabled"}></div></div></section>`;

  async function show(el, back) {
    el.innerHTML = skeleton();
    const s = await call("/api/settings");
    el.innerHTML = `<div class="menu-panel settings-page"><div class="page-head"><h2>Settings</h2></div>
      <div class="settings-grid scroll">${musicCard(Music.read())}
      ${CARDS.map(([title, fields]) => `<section class="card2 settings-form full"><h3>${title}</h3>${fields.map((f) => input(s, f)).join("")}</section>`).join("")}
      <p class="muted full">The model, its keys and its pace are on the <b>AI</b> page.</p></div>
      <div class="settings-save"><span id="save-note" class="muted"></span><button id="save-settings" class="primary">Save settings</button>${back ? '<button class="back" id="back">Back</button>' : ""}</div></div>`;
    let dirty = false; // Back asks first when there are unsaved changes
    if (back) el.querySelector("#back").onclick = async () => { if (!dirty || (await Confirm.leave("your changes to the settings"))) back(); };
    const vol = el.querySelector("#music-volume");
    el.querySelector("#music-on").onchange = (e) => { Music.set({ on: e.target.checked }); vol.disabled = !e.target.checked; };
    vol.oninput = () => Music.set({ volume: Number(vol.value) / 100 });
    const note = el.querySelector("#save-note");
    el.querySelectorAll("[data-k]").forEach((i) => i.addEventListener(i.type === "checkbox" ? "change" : "input", () => { dirty = true; note.textContent = "Unsaved changes"; }));
    el.querySelector("#save-settings").onclick = async () => {
      const body = Object.fromEntries([...el.querySelectorAll("[data-k]")].map((i) =>
        [i.dataset.k, i.type === "checkbox" ? i.checked : i.type === "number" ? Number(i.value) : i.value]));
      try { await call("/api/settings", "POST", body); note.textContent = "Saved"; dirty = false; }
      catch (e) { note.textContent = String(e.detail?.[0]?.msg || e.detail || "refused"); }
    };
  }

  window.AppSettings = { show, call, esc };
})();
