// The main menu (plan 16, restyled): Continue, New simulation, Load simulation, Editor, AI,
// Settings; and the Load screen. A simulation needs a provider that can answer (plan 28): with
// none, starting or opening one shows "Please set up AI providers first", whose button fades
// the menu over to the AI page.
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
      if (e?.detail?.code === "ai_not_ready") { veil.remove(); return gate(e.detail.why); }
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
    sessionStorage.setItem("pantheon-away", "1");
    document.body.classList.add("leaving");
    Music.fadeOut();
    const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
    setTimeout(() => { location.href = "../viewer/index.html"; }, calm ? 0 : 450);
  }

  // The gate: "Please set up AI providers first", with a button to the AI page.
  async function aiReady() {
    const r = await api("/api/ai/ready").catch(() => ({ ready: true }));  // the server checks again
    if (!r.ready) gate(r.why);
    return r.ready;
  }

  function gate(why) {
    document.querySelector(".ai-gate")?.remove();
    const g = document.createElement("div");
    g.className = "ai-gate";
    g.innerHTML = `<div class="ai-gate-box" role="dialog" aria-modal="true" aria-labelledby="gate-title"><h2 id="gate-title">Please set up AI providers first</h2>
      <p>The villagers need a model to think with. ${esc(why || "Add an NVIDIA key, or download a local model.")}</p>
      <div class="row"><button class="back" id="gate-no">Not now</button><button class="primary" id="gate-go">Set up AI</button></div></div>`;
    document.body.append(g);
    requestAnimationFrame(() => g.classList.add("open"));
    const shut = () => new Promise((done) => { g.classList.remove("open"); setTimeout(() => { g.remove(); done(); }, calm() ? 0 : 250); });
    g.querySelector("#gate-no").onclick = shut;
    g.onclick = (e) => { if (e.target === g) shut(); };
    g.querySelector("#gate-go").onclick = async () => { await shut(); goAi(); };
    g.querySelector("#gate-go").focus();
  }

  const calm = () => matchMedia("(prefers-reduced-motion: reduce)").matches;

  // The menu fades out, the AI page is drawn, and it fades in.
  function goAi() {
    el.classList.add("ai-fading");
    setTimeout(async () => { await AiPage.show(el, home); el.classList.remove("ai-fading"); }, calm() ? 0 : 300);
  }

  window.Menu = { api, post, esc, home, launch, load, gate, goAi };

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
      <div class="brand-rule"></div>${skButtons(8)}</div>`;
    const [{ simulations, last }, ai] = await Promise.all([api("/api/sims"), api("/api/ai/ready").catch(() => null)]);
    const lastSim = simulations.find((s) => s.id === last);
    const noAi = ai && !ai.ready;
    const aiNote = ai ? `${{ nvidia: "NVIDIA", local: "Local model", hybrid: "Hybrid: NVIDIA and a local model" }[ai.provider]}${noAi ? ", not set up" : ""}` : "Provider and models";
    const n = simulations.length;
    // With something to continue, Continue leads; otherwise New simulation does.
    const cont = lastSim ? item("m-continue", "Continue", `${lastSim.name}, day ${lastSim.day}`, { primary: true, tip: "Open it where it left off" }) : "";
    el.innerHTML = `<div class="menu-home"><h1><img class="logo" src="../pantheon.svg" alt="">PANTHEON</h1><div class="brand-rule"></div>
      ${noAi ? '<p class="menu-hint">No AI provider is set up yet. Open <b>AI</b> to add an NVIDIA key or a local model.</p>' : ""}
      <nav class="menu-buttons">${cont}
        ${item("m-new", "New simulation", "Choose a world, its agents and its rules", { primary: !lastSim })}
        ${item("m-scenarios", "Scenarios", "Worlds with a goal, and your achievements")}
        ${item("m-lab", "The Lab", "Play a world several times and compare")}
        ${item("m-load", "Load simulation", n ? `${n} saved` : "Nothing saved yet", { off: !n })}
        ${item("m-editor", "Editor", "Make and change maps and agents")}
        ${item("m-ai", "AI", aiNote, { tip: "Where the villagers think: NVIDIA, a local model, or both" })}
        ${item("m-settings", "Settings", "Music")}</nav></div>`;
    el.querySelector(".menu-item")?.focus();
    document.getElementById("m-new").onclick = async () => { if (await aiReady()) Setup.show(el, home); };
    document.getElementById("m-scenarios").onclick = () => Scenarios.show(el, home);
    document.getElementById("m-lab").onclick = () => Lab.show(el, home);
    document.getElementById("m-ai").onclick = goAi;
    document.getElementById("m-load").onclick = load;
    document.getElementById("m-settings").onclick = () => AppSettings.show(el, home);
    document.getElementById("m-editor").onclick = () => Editor.show(el, home);
    const c = document.getElementById("m-continue");
    if (c) c.onclick = async () => { if (await aiReady()) launch(() => post("/api/sims/continue"), `Opening ${lastSim.name}`); };
  }

  async function load() {
    el.innerHTML = `<div class="menu-panel skeleton" aria-busy="true"><div class="sk sk-title"></div><div class="sim-list">${
      '<div class="sk" style="height:86px;border-radius:10px"></div>'.repeat(3)}</div></div>`;
    const { simulations } = await api("/api/sims");
    const sims = [...simulations].sort((a, b) => (b.last_played || 0) - (a.last_played || 0));
    el.innerHTML = `<div class="menu-panel"><div class="page-head"><h2>Load simulation</h2><span class="count">${sims.length} saved</span></div>
      ${sims.length ? `<div class="sim-list scroll">${sims.map((s) => `<div class="sim"><canvas data-map="${esc(s.map)}" aria-hidden="true"></canvas>
        <div><div class="name">${esc(s.name)}</div><div class="meta">${esc(s.map)} | ${s.ended_day != null ? `ended on day ${s.ended_day}` : `day ${s.day}`} | ${ago(s.last_played)}${s.parent ? ` | branched from ${esc(s.parent.name)}, day ${s.parent.day}` : ""}</div></div>
        ${s.parent && sims.some((p) => p.id === s.parent.id) ? `<button data-compare="${esc(s.id)}" title="Set it beside the world it came from">Compare</button>` : "<span></span>"}
        <button data-share="${esc(s.id)}" title="Save the whole world as one file to give to someone">Share</button>
        <button data-days="${esc(s.id)}" title="The nights kept of it: branch from any of them">Days</button>
        <button class="primary" data-open="${esc(s.id)}" title="Open it where it left off">Open</button>
        <button class="danger" data-del="${esc(s.id)}" title="Delete this simulation and its saves for good">Delete</button></div>`).join("")}</div>`
        : '<div class="empty-state"><p>No saved simulations yet.</p><button class="primary" id="first">New simulation</button></div>'}
      <p class="error" id="load-note" role="status"></p>
      <div class="panel-foot"><button class="back" id="back">Back</button><button id="load-open" title="Add a world someone gave you as a .pantheon file">Open a shared world</button></div></div>`;
    document.getElementById("back").onclick = home;
    const note = (t) => (document.getElementById("load-note").textContent = t);
    document.getElementById("load-open").onclick = async () => {
      try { const added = await Share.openSimulation(); if (added) load(); } catch (e) { note(Share.say(e)); }
    };
    el.querySelectorAll("[data-share]").forEach((b) => (b.onclick = async () => {
      b.disabled = true; note("Making the file. A big world takes a little while.");
      try { const out = await Share.simulation(b.dataset.share); note(out.saved ? `Saved ${out.saved}` : out.detail || ""); } catch (e) { note(Share.say(e)); }
      b.disabled = false;
    }));
    document.getElementById("first")?.addEventListener("click", () => Setup.show(el, home));
    el.querySelectorAll("[data-open]").forEach((b) => (b.onclick = async () => {
      if (await aiReady()) launch(() => post(`/api/sims/${b.dataset.open}/open`), "Opening the simulation");
    }));
    const pick = (id) => sims.find((s) => s.id === id);
    el.querySelectorAll("[data-days]").forEach((b) => (b.onclick = () => Days.show(el, pick(b.dataset.days), load)));
    el.querySelectorAll("[data-compare]").forEach((b) => (b.onclick = () => Days.compare(el, pick(b.dataset.compare), load)));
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

  // Esc goes back one layer: the open page's Back (or Cancel), the set-up popup's Not now. A
  // confirm box or the AI tour takes Esc first. The map editor handles its own Esc
  // (mapedit_input.js): the select tool first, then Back.
  const BACKS = ["#nm-cancel", "#back", "#load-back"];
  window.addEventListener("keydown", (e) => {
    if (e.key !== "Escape" || e.repeat || e.defaultPrevented) return;
    const gate = document.querySelector(".ai-gate #gate-no");
    if (gate) { e.preventDefault(); gate.click(); return; }
    if (el.querySelector("#me-canvas")) return;  // whichever handler runs first
    const back = BACKS.map((q) => el.querySelector(q)).find((b) => b && !b.disabled);
    if (back) { e.preventDefault(); back.click(); }
  });

  backdrop();
  home();
  api("/api/health").then((h) => { document.getElementById("menu-version").textContent = h.version || ""; }).catch(() => {});
  Music.start("menu");
})();
