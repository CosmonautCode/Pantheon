// The Esc menu over a running simulation (plan 16): Resume, Save, Load (escload.js), Settings,
// Back to the main menu. The clock pauses while it is open and resumes on close if it was running (P7).
"use strict";
(() => {
  if (document.documentElement.dataset.readOnly === "1") return;  // watchers have no menu
  Music.start("sim");  // quieter than on the main menu; set on the Settings page
  const call = async (url, body) => {
    const r = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body || {}) });
    const out = await r.json().catch(() => ({}));
    if (!r.ok) throw out;
    return out;
  };
  // The menu opens and closes at once. The pause and resume calls run one at a time, and each
  // brings the clock in line with the menu as it is then, so fast Esc presses never stack menus
  // or leave the clock paused.
  let veil = null, wasRunning = false, held = false, queue = Promise.resolve();
  const settle = () => (queue = queue.then(async () => {
    if (veil && !held) {
      held = true;
      const world = await (await fetch("/api/world?include_map=false")).json();
      wasRunning = !world.paused;
      if (wasRunning) await call("/api/overseer/pause");
    } else if (!veil && held) {
      held = false;
      if (wasRunning) await call("/api/overseer/resume");
    }
  }).catch(() => {}));

  function open() {
    if (veil) return;
    veil = document.createElement("div");
    veil.className = "esc-veil";
    veil.innerHTML = `<div class="esc-box" id="esc-box"></div>`;
    document.body.append(veil);
    veil.onclick = (e) => { if (e.target === veil) close(); };
    home();
    settle();
  }

  function home() {
    const box = document.getElementById("esc-box");
    box.classList.remove("esc-wide");
    box.innerHTML = `<h2>PAUSED</h2><div class="menu-buttons">
      <button id="esc-resume" title="Back to the island (Esc)">Resume</button>
      <button id="esc-save" title="Save this simulation under a name">Save simulation</button>
      <button id="esc-load" title="Load a save of this simulation, or another simulation">Load simulation</button>
      <button id="esc-ai" title="Where the villagers think: NVIDIA, a local model, or both">AI</button>
      <button id="esc-rounds" title="Turns: one villager at a time. Dynamic: villagers at different places act at the same time">Round mode</button>
      <button id="esc-settings" title="Music and sharing">Settings</button>
      <button id="esc-menu" title="Save, close this simulation and go to the main menu">Back to main menu</button></div>
      <p id="esc-note" class="muted"></p>`;
    box.querySelector("#esc-resume").onclick = close;
    box.querySelector("#esc-ai").onclick = () => { box.classList.add("esc-wide"); AiPage.show(box, home); };
    box.querySelector("#esc-rounds").onclick = rounds;
    box.querySelector("#esc-settings").onclick = () => AppSettings.show(box, home);
    box.querySelector("#esc-save").onclick = () => save(false);
    box.querySelector("#esc-load").onclick = () => EscLoad.show(box, home);
    box.querySelector("#esc-menu").onclick = () => leave();
  }

  // Round mode (plan 31): a change applies at once; turns that run now finish first.
  async function rounds() {
    const box = document.getElementById("esc-box");
    box.innerHTML = `<h2>Round mode</h2><p class="muted">Loading...</p>`;
    const info = await (await fetch("/api/overseer/round_mode")).json();
    box.innerHTML = `<h2>Round mode</h2>${RoundMode.html(info, info.mode)}
      <div class="menu-buttons"><button id="back">Back</button></div><p id="esc-note" class="muted"></p>`;
    const note = box.querySelector("#esc-note");
    box.querySelector("#back").onclick = home;
    box.querySelectorAll('input[name="round-mode"]').forEach((r) => (r.onchange = async () => {
      note.textContent = "Changing round mode...";
      try {
        await call("/api/overseer/round_mode", { mode: r.value });
        note.textContent = r.value === "dynamic" ? "Dynamic mode is on." : "Turn mode is on. Turns that run now finish first.";
      } catch (e) { note.textContent = String(e.detail || "Could not change the round mode."); }
    }));
  }

  function save(thenLeave) {
    const box = document.getElementById("esc-box");
    box.innerHTML = `<h2>${thenLeave ? "Save before leaving?" : "Save simulation"}</h2>
      <p><input id="save-name" type="text" maxlength="40" value="save-${new Date().toISOString().slice(0, 16).replace(/[:T]/g, "-")}" style="width:260px"></p>
      <div class="menu-buttons"><button id="do-save">Save${thenLeave ? " and leave" : ""}</button>
      ${thenLeave ? '<button id="no-save">Leave without saving</button>' : ""}<button id="cancel">Cancel</button></div><p id="esc-note" class="error"></p>`;
    box.querySelector("#cancel").onclick = home;
    box.querySelector("#do-save").onclick = async () => {
      try {
        await call("/api/overseer/sims/save", { name: box.querySelector("#save-name").value });
        if (thenLeave) return exit();
        home();
        document.getElementById("esc-note").textContent = "Saved.";
      } catch (e) { box.querySelector("#esc-note").textContent = String(e.detail || "could not save"); }
    };
    if (thenLeave) box.querySelector("#no-save").onclick = exit;
  }

  const leave = () => save(true);

  async function exit() {
    await call("/api/sims/close");
    Music.fadeOut(450, () => { location.href = "/"; });
  }

  function close() {
    if (!veil) return;
    veil.remove();
    veil = null;
    return settle();
  }

  window.addEventListener("keydown", (e) => {
    if (e.key !== "Escape" || e.repeat) return;
    const card = document.getElementById("card");
    if (!veil && card && !card.classList.contains("hidden")) return;  // Esc closes a card first
    if (!veil) return open();
    // On a page of the menu (AI, Settings, Load, Save), Esc goes back one layer to PAUSED.
    const box = document.getElementById("esc-box");
    const back = !box.querySelector("#esc-resume") && ["#cancel", "#back", "#load-back"].map((q) => box.querySelector(q)).find((b) => b && !b.disabled);
    back ? back.click() : close();
  });
  window.EscMenu = { open, close };
})();
