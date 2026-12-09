// The main menu (plan 16): New simulation, Load simulation, Continue last, Settings.
"use strict";
(() => {
  const el = document.getElementById("menu");
  const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const api = async (url, opts) => {
    const r = await fetch(url, opts);
    const body = await r.json().catch(() => ({}));
    if (!r.ok) throw body;
    return body;
  };
  const post = (url, body) => api(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body || {}) });
  const when = (t) => (t ? new Date(t * 1000).toLocaleString() : "-");
  // Creating or opening a simulation runs in the background on the server: show a loading
  // screen and check every second until it is ready, then go to the island.
  async function launch(start, what) {
    const veil = document.createElement("div");
    veil.className = "loading-veil";
    veil.innerHTML = `<div class="island"></div><div class="what">${esc(what)}<span class="dots"></span></div><div class="error" id="load-error"></div>`;
    document.body.append(veil);
    const fail = (text) => {
      veil.querySelector(".island").style.animation = "none";
      veil.querySelector("#load-error").innerHTML = `${esc(text)}<p><button id="load-back">Back</button></p>`;
      veil.querySelector("#load-back").onclick = () => { veil.remove(); home(); };
    };
    try { await start(); } catch (e) {  // a refusal is shown; a dropped reply: keep checking
      if (e && e.detail) return fail(Array.isArray(e.detail) ? e.detail.map((d) => d.msg).join("; ") : String(e.detail));
    }
    for (let i = 0; i < 240; i++) {
      await new Promise((r) => setTimeout(r, 1000));
      const { job } = await api("/api/sims").catch(() => ({ job: null }));
      if (job?.state === "done") { location.href = "/sim"; return; }
      if (job?.state === "failed") return fail(`It did not start: ${job.error}`);
    }
    fail("This is taking too long. Check the server window for errors.");
  }

  window.Menu = { api, post, esc, home, launch };

  const skButtons = (n) => `<div class="menu-buttons">${'<div class="sk" style="height:46px"></div>'.repeat(n)}</div>`;

  async function home() {
    el.innerHTML = `<div class="menu-home skeleton" aria-busy="true"><div class="sk" style="height:38px;width:70%;margin:10px 0 12px"></div>
      <div class="sk sk-line" style="width:85%;margin-bottom:26px"></div>${skButtons(4)}</div>`;
    const [{ simulations, last }, app] = await Promise.all([api("/api/sims"), api("/api/settings").catch(() => null)]);
    const lastSim = simulations.find((s) => s.id === last);
    const noKey = app && !app.nvidia_keys.length;
    el.innerHTML = `<div class="menu-home"><h1>PANTHEON</h1><p class="tagline">An island of villagers who think for themselves.</p>
      ${noKey ? '<p class="menu-hint">No NVIDIA key saved yet. Add one in <b>Settings</b> before you start (a key in .env also works).</p>' : ""}
      <div class="menu-buttons">
        <button id="m-new" class="primary" title="Choose a map, name the simulation and set its rules">New simulation</button>
        <button id="m-load" ${simulations.length ? "" : "disabled"} title="Open a simulation you made before">Load simulation</button>
        <button id="m-continue" ${lastSim ? "" : "disabled"} title="${lastSim ? `Open ${esc(lastSim.name)}, day ${lastSim.day}` : "Nothing to continue yet"}">Continue last${lastSim ? `: ${esc(lastSim.name)}` : ""}</button>
        <button id="m-settings" title="Model keys, pace and sharing">Settings</button>
      </div>
      <p class="menu-foot">${simulations.length} saved simulation${simulations.length === 1 ? "" : "s"}</p></div>`;
    document.getElementById("m-new").onclick = () => Setup.show(el, home);
    document.getElementById("m-load").onclick = load;
    document.getElementById("m-continue").onclick = () => launch(() => post("/api/sims/continue"), `Opening ${lastSim?.name || ""}`);
    document.getElementById("m-settings").onclick = () => AppSettings.show(el, home);
  }

  async function load() {
    el.innerHTML = `<div class="menu-panel skeleton" aria-busy="true"><div class="sk sk-title"></div>${
      '<div class="card2 sim"><div class="who"><div class="sk sk-h3" style="width:40%"></div><div class="sk sk-line" style="width:65%"></div></div></div>'.repeat(3)}</div>`;
    const { simulations } = await api("/api/sims");
    el.innerHTML = `<div class="menu-panel"><button class="back" id="back">&larr; Back</button><h2>Load simulation</h2><div class="sim-list">${
      simulations.map((s) => `<div class="card2 sim"><div class="who"><b>${esc(s.name)}</b><div class="muted">${esc(s.map)}, day ${s.day}, last played ${when(s.last_played)}</div></div>
        <button data-open="${esc(s.id)}" title="Open it where it left off">Open</button>
        <button class="danger" data-del="${esc(s.id)}" title="Delete this simulation and its saves for good">Delete</button></div>`).join("") || "<p class='muted'>None yet.</p>"
    }</div></div>`;
    document.getElementById("back").onclick = home;
    el.querySelectorAll("[data-open]").forEach((b) => (b.onclick = () => launch(() => post(`/api/sims/${b.dataset.open}/open`), "Opening the simulation")));
    el.querySelectorAll("[data-del]").forEach((b) => (b.onclick = async () => {
      if (b.textContent !== "Sure?") { b.textContent = "Sure?"; return; }  // a second click deletes
      await api(`/api/sims/${b.dataset.del}`, { method: "DELETE" });
      load();
    }));
  }

  // The large island (Lemnos) fills the background behind every menu screen.
  async function backdrop() {
    const canvas = document.getElementById("menu-backdrop");
    if (!canvas) return;
    const map = await api("/api/sims/maps/lemnos").catch(() => null);
    if (map) Setup.drawPreview(canvas, map);
  }

  backdrop();
  home();
})();
