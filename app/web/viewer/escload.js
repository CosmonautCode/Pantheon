// The Esc menu's Load page: the saves of this simulation (from "Save simulation") and the other
// simulations. Loading asks first, because progress since the last save is lost, then the page
// opens again on the loaded world, paused.
"use strict";
(() => {
  const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const get = async (url) => {
    const r = await fetch(url);
    if (!r.ok) throw await r.json().catch(() => ({}));
    return r.json();
  };
  const post = async (url, body) => {
    const r = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body || {}) });
    const out = await r.json().catch(() => ({}));
    if (!r.ok) throw out;
    return out;
  };
  const when = (t) => (t ? new Date(t * 1000).toLocaleString() : "never played");
  const row = (name, meta, attr) => `<div class="sim"><div><div class="name">${esc(name)}</div><div class="meta">${esc(meta)}</div></div>
    <button class="primary" ${attr} title="Load it in place of this world">Load</button></div>`;

  // Fades the music and the page, then opens the simulation page again.
  const reopen = () => {
    sessionStorage.setItem("pantheon-fade-in", "1");
    Music.fadeOut(450, () => location.reload());
  };

  async function show(box, back) {
    box.innerHTML = `<h2>Load simulation</h2><div class="sk" style="height:120px;border-radius:10px"></div>`;
    const [{ saves }, { simulations, open }] = await Promise.all([get("/api/overseer/sims"), get("/api/sims")]);
    const others = simulations.filter((s) => s.id !== open).sort((a, b) => (b.last_played || 0) - (a.last_played || 0));
    box.innerHTML = `<div class="menu-panel"><div class="page-head"><h2>Load simulation</h2></div>
      <h3>Saves of this simulation</h3><div class="sim-list">${saves.map((s) => row(s.name, `${String(s.map).split("@")[0]} | ${s.time} | saved ${when(s.saved_at)}`, `data-save="${esc(s.name)}"`)).join("")
        || '<p class="muted">No saves yet. Use Save simulation to make one.</p>'}</div>
      <h3>Other simulations</h3><div class="sim-list">${others.map((s) => row(s.name, `${s.map} | day ${s.day} | played ${when(s.last_played)}`, `data-sim="${esc(s.id)}"`)).join("")
        || '<p class="muted">No other simulations.</p>'}</div>
      <p id="load-note" class="error"></p><div class="panel-foot"><button class="back" id="load-back">Back</button></div></div>`;
    box.querySelector("#load-back").onclick = back;
    const note = box.querySelector("#load-note");
    const ask = (name) => Confirm.ask({ title: `Load ${name}?`, text: "Progress in this simulation since its last save is lost. Save it first if you want to keep it.", yes: "Load" });
    box.querySelectorAll("[data-save]").forEach((b) => (b.onclick = async () => {
      if (!(await ask(b.dataset.save))) return;
      note.textContent = "Loading...";
      try { await post("/api/overseer/sims/load", { name: b.dataset.save }); reopen(); }
      catch (e) { note.textContent = String(e.detail || "could not load"); }
    }));
    box.querySelectorAll("[data-sim]").forEach((b) => (b.onclick = async () => {
      const name = b.closest(".sim").querySelector(".name").textContent;
      if (!(await ask(name))) return;
      note.textContent = `Opening ${name}...`;
      try { await post(`/api/sims/${b.dataset.sim}/open`); }
      catch (e) {  // plan 28: no provider set up gives a message, and a button to the AI page
        if (e.detail?.code !== "ai_not_ready") { note.textContent = String(e.detail || "could not open"); return; }
        note.innerHTML = `${esc(e.detail.message)} ${esc(e.detail.why || "")} <button id="esc-ai-setup" class="primary">Set up AI</button>`;
        note.querySelector("#esc-ai-setup").onclick = () => AiPage.show(box, () => show(box, back));
        return;
      }
      for (let i = 0; i < 240; i++) {  // opening runs in the background on the server
        await new Promise((r) => setTimeout(r, 1000));
        const { job } = await get("/api/sims").catch(() => ({ job: null }));
        if (job?.state === "done") return reopen();
        if (job?.state === "failed") { note.textContent = `It did not open: ${job.error}`; return; }
      }
      note.textContent = "This is taking too long. Check the server window for errors.";
    }));
  }

  window.EscLoad = { show };
})();
