// The Editor hub (plan 18): two separate tools, each on its own screen. The map editor
// reshapes land, water and roads and moves the buildings; the agent editor changes agents and
// makes new ones. The built-in maps and agents are read-only: you edit a copy.
"use strict";
(() => {
  const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  // A request; a refusal throws the server's reason as plain text.
  async function call(url, method = "GET", body) {
    const r = await fetch(url, { method, headers: { "Content-Type": "application/json" }, body: body ? JSON.stringify(body) : undefined });
    const out = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(Array.isArray(out.detail) ? out.detail.map((d) => `${d.loc?.slice(-1)[0] ?? ""}: ${d.msg}`).join("; ") : out.detail || `refused (${r.status})`);
    return out;
  }

  function show(el, back) {
    const again = () => show(el, back);
    el.innerHTML = `<div class="menu-panel editor-hub"><div class="page-head"><h2>Editor</h2></div>
      <p class="muted">The three built-in maps and the built-in agents stay as they are. Duplicate one to make your own copy,
        then change it as much as you like. Your maps and agents appear on the New simulation screen.</p>
      <div class="hub-choices">
        <button class="hub-choice" id="ed-maps"><span class="hub-art">&#9638;</span><b>Map editor</b>
          <small>Reshape land and water, draw roads, move and resize buildings, add houses.</small></button>
        <button class="hub-choice" id="ed-agents"><span class="hub-art">&#9786;</span><b>Agent editor</b>
          <small>Change an agent's name, look, skills and persona, or make a new one.</small></button>
      </div>
      <p class="error" id="ed-note" role="status"></p>
      <div class="panel-foot"><button class="back" id="back">Back</button><button id="ed-open" title="Add a villager, a map or a scenario someone gave you">Open a shared file</button></div></div>`;
    el.querySelector("#ed-maps").onclick = () => MapEdit.show(el, again);
    el.querySelector("#ed-agents").onclick = () => AgentEdit.show(el, again);
    el.querySelector("#back").onclick = back;
    el.querySelector("#ed-open").onclick = async () => {
      const note = el.querySelector("#ed-note");
      try { const added = await Share.open(); if (added) note.textContent = `Added your ${added.kind} (${added.key}).`; } catch (err) { note.textContent = Share.say(err); }
    };
  }

  window.Editor = { show, call, esc };
})();
