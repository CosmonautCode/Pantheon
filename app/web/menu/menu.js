// The main menu (plan 16, restyled): Continue, New simulation, Load simulation, Settings; and
// the Load screen.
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
      if (job?.state === "done") { enterSim(); return; }
      if (job?.state === "failed") return fail(`It did not start: ${job.error}`);
    }
    fail("This is taking too long. Check the server window for errors.");
  }

  // The menu fades out, then the simulation page fades in (the flag tells it to).
  function enterSim() {
    sessionStorage.setItem("pantheon-fade-in", "1");
    document.body.classList.add("leaving");
    Music.fadeOut();
    const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
    setTimeout(() => { location.href = "/sim"; }, calm ? 0 : 450);
  }

  window.Menu = { api, post, esc, home, launch, load };

  const skButtons = (n) => `<div class="menu-buttons">${'<div class="sk" style="height:58px;border-radius:10px"></div>'.repeat(n)}</div>`;
  const ago = (t) => {
    if (!t) return "never played";
    const m = Math.round((Date.now() / 1000 - t) / 60);
    if (m < 1) return "played just now";
    if (m < 60) return `played ${m} min ago`;
    if (m < 60 * 24) return `played ${Math.round(m / 60)} h ago`;
    return `played ${when(t)}`;
  };
  const item = (id, title, note, { primary = false, off = false, tip = "" } = {}) =>
    `<button id="${id}" class="menu-item${primary ? " primary" : ""}" ${off ? "disabled" : ""} title="${esc(tip)}"><b>${esc(title)}</b><small>${esc(note)}</small></button>`;

  async function home() {
    el.innerHTML = `<div class="menu-home skeleton" aria-busy="true"><div class="sk" style="height:44px;width:75%"></div>
      <div class="brand-rule"></div>${skButtons(5)}</div>`;
    const [{ simulations, last }, app] = await Promise.all([api("/api/sims"), api("/api/settings").catch(() => null)]);
    const lastSim = simulations.find((s) => s.id === last);
    const noKey = app && !app.nvidia_keys.length;
    const n = simulations.length;
    // With something to continue, Continue leads; otherwise New simulation does.
    const cont = lastSim ? item("m-continue", "Continue", `${lastSim.name}, day ${lastSim.day}`, { primary: true, tip: "Open it where it left off" }) : "";
    el.innerHTML = `<div class="menu-home"><h1><img class="logo" src="/static/pantheon.svg" alt="">PANTHEON</h1><div class="brand-rule"></div>
      ${noKey ? '<p class="menu-hint">No NVIDIA key saved yet. Add one in <b>Settings</b> before you start (a key in .env also works).</p>' : ""}
      <nav class="menu-buttons">${cont}
        ${item("m-new", "New simulation", "Choose a world, its agents and its rules", { primary: !lastSim })}
        ${item("m-load", "Load simulation", n ? `${n} saved` : "Nothing saved yet", { off: !n })}
        ${item("m-editor", "Editor", "Make and change maps and agents")}
        ${item("m-settings", "Settings", "Model keys, pace and sharing")}</nav></div>`;
    el.querySelector(".menu-item")?.focus();
    document.getElementById("m-new").onclick = () => Setup.show(el, home);
    document.getElementById("m-load").onclick = load;
    document.getElementById("m-settings").onclick = () => AppSettings.show(el, home);
    document.getElementById("m-editor").onclick = () => Editor.show(el, home);
    const c = document.getElementById("m-continue");
    if (c) c.onclick = () => launch(() => post("/api/sims/continue"), `Opening ${lastSim.name}`);
  }

  async function load() {
    el.innerHTML = `<div class="menu-panel skeleton" aria-busy="true"><div class="sk sk-title"></div><div class="sim-list">${
      '<div class="sk" style="height:86px;border-radius:10px"></div>'.repeat(3)}</div></div>`;
    const { simulations } = await api("/api/sims");
    const sims = [...simulations].sort((a, b) => (b.last_played || 0) - (a.last_played || 0));
    el.innerHTML = `<div class="menu-panel"><div class="page-head"><h2>Load simulation</h2><span class="count">${sims.length} saved</span></div>
      ${sims.length ? `<div class="sim-list scroll">${sims.map((s) => `<div class="sim"><canvas data-map="${esc(s.map)}" aria-hidden="true"></canvas>
        <div><div class="name">${esc(s.name)}</div><div class="meta">${esc(s.map)} | day ${s.day} | ${ago(s.last_played)}</div></div>
        <button class="primary" data-open="${esc(s.id)}" title="Open it where it left off">Open</button>
        <button class="danger" data-del="${esc(s.id)}" title="Delete this simulation and its saves for good">Delete</button></div>`).join("")}</div>`
        : '<div class="empty-state"><p>No saved simulations yet.</p><button class="primary" id="first">New simulation</button></div>'}
      <div class="panel-foot"><button class="back" id="back">Back</button></div></div>`;
    document.getElementById("back").onclick = home;
    document.getElementById("first")?.addEventListener("click", () => Setup.show(el, home));
    el.querySelectorAll("[data-open]").forEach((b) => (b.onclick = () => launch(() => post(`/api/sims/${b.dataset.open}/open`), "Opening the simulation")));
    el.querySelectorAll("[data-del]").forEach((b) => (b.onclick = async () => {
      const name = b.closest(".sim")?.querySelector(".name")?.textContent || "this simulation";
      if (!(await Confirm.ask({ title: `Delete ${name}?`, text: "The simulation and all its saves are deleted for good. This cannot be undone.", yes: "Delete", danger: true }))) return;
      await api(`/api/sims/${b.dataset.del}`, { method: "DELETE" });
      load();
    }));
    // A small picture of each world (one request per map).
    const maps = {};
    for (const c of el.querySelectorAll("canvas[data-map]")) {
      maps[c.dataset.map] ||= api(`/api/sims/maps/${c.dataset.map}`).catch(() => null);
      maps[c.dataset.map].then((m) => m && Setup.drawPreview(c, m, 64, false));
    }
  }

  // The marble figure in ASCII (statue.js) turns slowly behind every menu screen.
  function backdrop() {
    const canvas = document.getElementById("menu-backdrop");
    if (canvas && window.Statue) Statue.start(canvas);
  }

  backdrop();
  home();
  Music.start("menu");
})();
