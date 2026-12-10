// The Settings page (plan 16, restyled), shared by the main menu and the Esc menu: NVIDIA keys
// (added, tested, removed; shown masked), then the model, its pace and the read-only server,
// each field with a line of help. Unsaved changes are flagged until you save. The Music card
// (on or off, and the volume) applies at once and needs no Save.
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
    ["Model", [
      ["llm_model", "Model", "text", "The model every agent thinks with"],
      ["llm_base_url", "Provider URL", "text", "Where requests go (an OpenAI-style endpoint)"],
    ]],
    ["Pace", [
      ["llm_rpm", "Requests a minute", "number", "Per key: the most the provider allows you"],
      ["llm_concurrency", "Requests at once", "number", "How many agents may think at the same time"],
      ["llm_timeout_seconds", "Request timeout (s)", "number", "Give up on one request after this long"],
      ["llm_backoff_seconds", "First back-off (s)", "number", "Wait after the first 'too many requests'"],
      ["llm_max_backoff_seconds", "Longest back-off (s)", "number", "The wait doubles up to this"],
    ]],
    ["Sharing", [
      ["read_only_enabled", "Read-only server", "switch", "A second page that others can watch but not change (restart to apply)"],
      ["read_only_port", "Read-only port", "number", "The port that page is served on"],
    ]],
  ];

  const bones = (n) => Array.from({ length: n }, (_, i) => `<div class="sk sk-line" style="width:${[88, 64, 76, 70][i % 4]}%"></div>`).join("");
  const skeleton = () => `<div class="menu-panel skeleton" aria-busy="true"><div class="sk sk-title"></div><div class="settings-grid">
    <div class="card2 full"><div class="sk sk-h3"></div>${bones(3)}</div>
    <div class="card2"><div class="sk sk-h3"></div>${bones(4)}</div><div class="card2"><div class="sk sk-h3"></div>${bones(4)}</div></div></div>`;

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
      <div class="settings-grid scroll"><section class="card2 settings-form full"><h3>Model keys</h3>
        <p class="muted">NVIDIA keys, stored encrypted on this computer and never shown in full. Add more than one only if each has its own quota you may use.</p>
        <ul class="key-list">${s.nvidia_keys.map((k, i) => `<li><span>${esc(k)}</span><button class="danger" data-remove="${i}" title="Remove this key">Remove</button></li>`).join("")
          || '<li class="muted">No key yet. Add one to start a simulation.</li>'}</ul>
        <div class="add-key"><input id="new-key" type="password" placeholder="Paste a key: nvapi-..." autocomplete="off"><button id="add-key" class="primary">Add key</button></div>
        <div class="key-test"><button id="test-key" title="Send one small request to check the key and model">Test the connection</button><span id="key-note"></span></div></section>
      ${musicCard(Music.read())}
      ${CARDS.map(([title, fields]) => `<section class="card2 settings-form${title === "Model" ? " full" : ""}"><h3>${title}</h3>${fields.map((f) => input(s, f)).join("")}</section>`).join("")}</div>
      <div class="settings-save"><span id="save-note" class="muted"></span><button id="save-settings" class="primary">Save settings</button>${back ? '<button class="back" id="back">Back</button>' : ""}</div></div>`;
    let dirty = false; // Back asks first when there are unsaved changes
    if (back) el.querySelector("#back").onclick = async () => { if (!dirty || (await Confirm.leave("your changes to the settings"))) back(); };
    const again = () => show(el, back);
    const keyNote = (state, text) => (el.querySelector("#key-note").innerHTML = `<span class="state ${state}">${esc(text)}</span>`);
    el.querySelector("#add-key").onclick = async () => {
      try { await call("/api/settings/keys", "POST", { key: el.querySelector("#new-key").value }); again(); }
      catch (e) { keyNote("error", String(e.detail || "refused")); }
    };
    el.querySelectorAll("[data-remove]").forEach((b) => (b.onclick = async () => {
      if (!(await Confirm.ask({ title: "Remove this key?", text: "The model key is removed from Pantheon. You can add it again later.", yes: "Remove", danger: true }))) return;
      await call(`/api/settings/keys/${b.dataset.remove}`, "DELETE"); again();
    }));
    el.querySelector("#test-key").onclick = async () => {
      keyNote("wait", "testing...");
      const r = await call("/api/settings/keys/test", "POST").catch((e) => ({ state: "error", detail: e.detail }));
      const words = { ready: "Connected: the model is ready", auth_failed: "The key was refused", model_missing: "The model is not offered",
        rate_limited: "Rate limited: try again shortly", unreachable: "Could not reach the provider", unconfigured: "No key to test" };
      keyNote(r.state === "ready" ? "ok" : "error", `${words[r.state] || r.state}${r.detail && r.state !== "ready" ? `: ${r.detail}` : ""}`);
    };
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

  window.AppSettings = { show };
})();
