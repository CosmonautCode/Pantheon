// The Settings page (plan 16), shared by the main menu and the Esc menu: NVIDIA keys (added,
// tested, removed; shown masked), the model, pace and the read-only server.
"use strict";
(() => {
  const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const call = async (url, method = "GET", body) => {
    const r = await fetch(url, { method, headers: { "Content-Type": "application/json" }, body: body ? JSON.stringify(body) : undefined });
    const out = await r.json().catch(() => ({}));
    if (!r.ok) throw out;
    return out;
  };
  const FIELDS = [
    ["llm_model", "Model", "text"], ["llm_base_url", "Provider URL", "text"], ["llm_rpm", "Requests a minute (per key)", "number"],
    ["llm_concurrency", "Requests at once", "number"], ["llm_backoff_seconds", "First back-off (s)", "number"],
    ["llm_max_backoff_seconds", "Longest back-off (s)", "number"], ["llm_timeout_seconds", "Request timeout (s)", "number"],
    ["read_only_enabled", "Read-only server (restart to apply)", "switch"], ["read_only_port", "Read-only port", "number"],
  ];

  const bones = (n) => Array.from({ length: n }, (_, i) => `<div class="sk sk-line" style="width:${[88, 64, 76, 70][i % 4]}%"></div>`).join("");
  const skeleton = () => `<div class="skeleton" aria-busy="true"><div class="sk sk-title"></div>
    <div class="card2 settings-form"><div class="sk sk-h3"></div>${bones(3)}<div class="sk sk-row"></div></div>
    <div class="card2 settings-form"><div class="sk sk-h3"></div>${bones(8)}</div></div>`;

  async function show(el, back) {
    el.innerHTML = skeleton();
    const s = await call("/api/settings");
    el.innerHTML = `${back ? '<button class="back" id="back">&larr; Back</button>' : ""}<h2>Settings</h2>
      <div class="card2 settings-form"><h3>NVIDIA keys</h3>
        <p class="muted">Stored encrypted on this computer and never shown in full. Add more than one only if each has its own quota you may use.</p>
        <ul class="keys">${s.nvidia_keys.map((k, i) => `<li>${esc(k)} <button data-remove="${i}" title="Remove this key">remove</button></li>`).join("") || "<li class='muted'>No key yet.</li>"}</ul>
        <div class="field"><span>Add a key</span><span><input id="new-key" class="grow" type="password" placeholder="nvapi-..."> <button id="add-key" class="primary">Add</button></span></div>
        <p><button id="test-key" title="Send one small request to check the key and model">Test</button> <span id="key-note"></span></p></div>
      <div class="card2 settings-form"><h3>Model and pace</h3>${FIELDS.map(([k, label, kind]) =>
        `<div class="field"><span>${label}</span>${kind === "switch" ? `<input data-k="${k}" type="checkbox" ${s[k] ? "checked" : ""}>`
          : `<input data-k="${k}" type="${kind}" step="any" value="${esc(s[k])}" class="${kind === "text" ? "grow" : "short"}">`}</div>`).join("")}
        <p><button id="save-settings" class="primary">Save</button> <span id="save-note"></span></p></div>`;
    if (back) el.querySelector("#back").onclick = back;
    const again = () => show(el, back);
    el.querySelector("#add-key").onclick = async () => {
      try { await call("/api/settings/keys", "POST", { key: el.querySelector("#new-key").value }); again(); }
      catch (e) { el.querySelector("#key-note").textContent = String(e.detail || "refused"); }
    };
    el.querySelectorAll("[data-remove]").forEach((b) => (b.onclick = async () => { await call(`/api/settings/keys/${b.dataset.remove}`, "DELETE"); again(); }));
    el.querySelector("#test-key").onclick = async () => {
      const note = el.querySelector("#key-note"); note.textContent = "testing...";
      const r = await call("/api/settings/keys/test", "POST").catch((e) => ({ state: "error", detail: e.detail }));
      note.textContent = `${r.state}${r.detail ? `: ${r.detail}` : ""}`;
    };
    el.querySelector("#save-settings").onclick = async () => {
      const body = Object.fromEntries([...el.querySelectorAll("[data-k]")].map((i) =>
        [i.dataset.k, i.type === "checkbox" ? i.checked : i.type === "number" ? Number(i.value) : i.value]));
      try { await call("/api/settings", "POST", body); el.querySelector("#save-note").textContent = "saved"; }
      catch (e) { el.querySelector("#save-note").textContent = String(e.detail?.[0]?.msg || e.detail || "refused"); }
    };
  }

  window.AppSettings = { show };
})();
