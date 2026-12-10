// The agent editor (plan 18): the list of agents on the left (yours, then the built-in ones),
// the chosen agent's form on the right with a preview card. Built-in agents are read-only:
// Duplicate makes your own copy. Your changes are kept until you save or discard them.
"use strict";
(() => {
  const { call, esc } = window.Editor;
  const NEW_PERSONA = "You are a new arrival. Write who they are, what they want, how they speak and what they will not do.";
  let state = null; // { el, back, agents, skills, slug, dirty }

  const card = (a) => `<div class="agent-card"><i style="background:${esc(a.colour)}"></i><div><b>${esc(a.name || "Unnamed")}</b>
    <small>${esc(a.role || "no role yet")}</small>${a.temperament ? `<div class="chips">${a.temperament.split(",").filter((t) => t.trim())
      .map((t) => `<span class="chip">${esc(t.trim())}</span>`).join("")}</div>` : ""}</div></div>`;

  function list() {
    const row = (a) => `<button class="ed-item ${a.slug === state.slug ? "on" : ""}" data-pick="${esc(a.slug)}">
      <i class="dot" style="background:${esc(a.colour)}"></i><span>${esc(a.name)}</span>${a.builtin ? '<small title="Built-in: read-only">&#128274;</small>' : ""}</button>`;
    const mine = state.agents.filter((a) => !a.builtin), base = state.agents.filter((a) => a.builtin);
    return `<div class="section-head"><h3>Yours</h3><span class="muted">${mine.length}</span></div>
      ${mine.map(row).join("") || '<p class="muted small">None yet. Make a new agent or duplicate a built-in one.</p>'}
      <div class="section-head"><h3>Built-in</h3><span class="muted">${base.length}</span></div>${base.map(row).join("")}`;
  }

  function form(a) {
    const off = a.builtin ? "disabled" : "";
    const skill = (k) => `<label class="skill">${esc(k)} <select data-skill="${esc(k)}" ${off}>${[0, 1, 2, 3].map((n) =>
      `<option value="${n}" ${(a.skills[k] || 0) === n ? "selected" : ""}>${n ? `level ${n}` : "none"}</option>`).join("")}</select></label>`;
    return `${a.builtin ? '<p class="menu-hint">A built-in agent is read-only. Press <b>Duplicate</b> to make your own copy to change.</p>' : ""}
      <div class="ed-form"><div class="ed-fields">
        <label>Name<input data-f="name" value="${esc(a.name)}" maxlength="40" ${off}></label>
        <label>Role<input data-f="role" value="${esc(a.role)}" maxlength="80" placeholder="e.g. the baker" ${off}></label>
        <div class="two"><label>Colour<input data-f="colour" type="color" value="${esc(a.colour)}" ${off}></label>
          <label title="0 lets the simulation pick a house with room">House<input data-f="home" type="number" min="0" max="80" value="${a.home}" ${off}></label></div>
        <label>Temperament<input data-f="temperament" value="${esc(a.temperament)}" maxlength="120" placeholder="calm, curious, stubborn" ${off}></label>
        <label>Model<input data-f="model" value="${esc(a.model || "")}" maxlength="120" placeholder="empty: the default model" ${off}></label>
        <div class="section-head"><h3>Skills</h3></div><div class="skills">${state.skills.map(skill).join("")}</div>
      </div><div class="ed-side"><div class="section-head"><h3>Preview</h3></div><div id="ae-preview">${card(a)}</div>
        <p class="muted small">Id: <code>${esc(a.slug)}</code>${a.based_on ? `, a copy of ${esc(a.based_on)}` : ""}</p></div></div>
      <label class="persona">Persona <span class="muted small" id="ae-count"></span>
        <textarea data-f="persona" rows="9" maxlength="2000" ${off}>${esc(a.persona)}</textarea></label>`;
  }

  // The agent as the form shows it now.
  function read(a) {
    const el = state.el, v = (f) => el.querySelector(`[data-f="${f}"]`).value;
    const skills = Object.fromEntries([...el.querySelectorAll("[data-skill]")].map((s) => [s.dataset.skill, Number(s.value)]).filter(([, n]) => n));
    return { ...a, name: v("name").trim(), role: v("role").trim(), colour: v("colour"), home: Number(v("home")) || 0,
      temperament: v("temperament").trim(), model: v("model").trim() || null, persona: v("persona"), skills };
  }

  function draw(note = "") {
    const { el } = state, a = state.agents.find((x) => x.slug === state.slug);
    el.innerHTML = `<div class="menu-panel wide editor"><div class="page-head"><h2>Agent editor</h2><span class="count">${state.agents.length} agents</span></div>
      <div class="ed-layout"><aside class="card2 ed-list scroll"><button class="primary ed-new" id="ae-new">+ New agent</button>${list()}</aside>
      <section class="card2 scroll" id="ae-form">${a ? form(a) : '<p class="muted">Choose an agent.</p>'}</section></div>
      <div class="action-bar"><span class="grow" id="ae-note">${esc(note)}</span>
        ${a && !a.builtin ? '<button class="danger" id="ae-delete">Delete</button>' : ""}
        ${a ? `<button id="ae-copy" class="${a.builtin ? "primary" : ""}">Duplicate</button>` : ""}
        ${a && !a.builtin ? '<button class="primary" id="ae-save">Save</button>' : ""}
        <button class="back" id="back">Back</button></div></div>`;
    bind(a);
  }

  function bind(a) {
    const { el } = state, note = (t) => (el.querySelector("#ae-note").textContent = t);
    const count = () => { const t = el.querySelector('[data-f="persona"]'); if (t) el.querySelector("#ae-count").textContent = `${t.value.length} / 2000`; };
    count();
    el.querySelector("#back").onclick = () => (state.dirty && !confirmLeave(note) ? null : state.back());
    el.querySelectorAll("[data-pick]").forEach((b) => (b.onclick = () => {
      if (state.dirty && !confirmLeave(note)) return;
      state.slug = b.dataset.pick; state.dirty = false; draw();
    }));
    el.querySelector("#ae-form").addEventListener("input", () => {
      if (!a || a.builtin) return;
      state.dirty = true; note("Unsaved changes"); count();
      el.querySelector("#ae-preview").innerHTML = card(read(a));
    });
    el.querySelector("#ae-new").onclick = async () => {
      const taken = new Set(state.agents.map((x) => x.slug));
      let slug = "new_agent", n = 2;
      while (taken.has(slug)) slug = `new_agent_${n++}`;
      await save({ slug, name: "New agent", role: "", colour: "#7fb7d9", temperament: "", skills: {}, persona: NEW_PERSONA, model: null, home: 0 }, "Made a new agent");
    };
    el.querySelector("#ae-copy")?.addEventListener("click", async () => {
      try { const made = await call(`/api/editor/agents/${a.slug}/copy`, "POST", { name: `${a.name} (copy)` }); await reload(made.slug, `Made ${made.name}`); }
      catch (e) { note(e.message); }
    });
    el.querySelector("#ae-save")?.addEventListener("click", () => save(read(a), "Saved"));
    el.querySelector("#ae-delete")?.addEventListener("click", async (e) => {
      if (!e.target.classList.contains("armed")) { e.target.classList.add("armed"); e.target.textContent = "Delete for good?"; return; }
      await call(`/api/editor/agents/${a.slug}`, "DELETE");
      state.dirty = false;
      await reload(null, `Deleted ${a.name}`);
    });
  }

  // Leaving with unsaved changes takes a second click (the note says so).
  function confirmLeave(note) {
    if (state.warned) { state.warned = false; state.dirty = false; return true; }
    state.warned = true; note("Unsaved changes: click again to discard them, or Save first");
    return false;
  }

  async function save(agent, done) {
    try {
      const made = await call(`/api/editor/agents/${agent.slug}`, "PUT", agent);
      state.dirty = false;
      await reload(made.slug, done);
    } catch (e) { state.el.querySelector("#ae-note").textContent = `Not saved: ${e.message}`; }
  }

  async function reload(slug, note) {
    state.agents = await call("/api/editor/agents");
    state.slug = slug ?? state.agents.find((x) => !x.builtin)?.slug ?? state.agents[0]?.slug;
    state.warned = false;
    draw(note);
  }

  async function show(el, back) {
    el.innerHTML = `<div class="menu-panel wide skeleton" aria-busy="true"><div class="sk sk-title"></div><div class="ed-layout">
      <div class="card2">${'<div class="sk sk-line"></div>'.repeat(8)}</div><div class="card2">${'<div class="sk sk-row" style="height:34px;margin:8px 0"></div>'.repeat(8)}</div></div></div>`;
    const [agents, skills] = await Promise.all([call("/api/editor/agents"), call("/api/editor/skills")]);
    state = { el, back, agents, skills, slug: (agents.find((a) => !a.builtin) || agents[0])?.slug, dirty: false, warned: false };
    draw();
  }

  window.AgentEdit = { show };
})();
