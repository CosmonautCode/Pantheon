// The agent editor (plan 18): the list of agents on the left (yours, then the built-in ones),
// the chosen agent's form on the right with a preview card. Built-in agents are read-only:
// Duplicate makes your own copy. Your changes are kept until you save or discard them.
"use strict";
(() => {
  const { call, esc } = window.Editor;
  const NEW_PERSONA = "You are a new arrival. Write who they are, what they want, how they speak and what they will not do.";
  let state = null; // { el, back, agents, skills, workplaces, slug, dirty }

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

  // Plan 39: what they want from life. "Their own choice": they decide on their first night.
  function ambition(a, off) {
    const want = a.ambition || { kind: "", target: "", amount: 0, why: "" };
    const about = state.ambitions.map((k) => `${k.kind}: ${k.about}`).join("\n");
    return `<div class="two"><label title="${esc(about)}">Ambition<select data-f="a-kind" ${off}>${["", ...state.ambitions.map((k) => k.kind)].map((k) =>
          `<option value="${esc(k)}" ${want.kind === k ? "selected" : ""}>${k ? esc(k) : "their own choice"}</option>`).join("")}</select></label>
          <label title="A villager, a place, an office, a skill or a building, as the kind needs">Who or what<input data-f="a-target" value="${esc(want.target)}" maxlength="60" ${off}></label></div>
        <div class="two"><label title="Euros, a skill level or a level of trust. 0: the usual amount">How much<input data-f="a-amount" type="number" min="0" max="100000" value="${want.amount}" ${off}></label>
          <label>Why<input data-f="a-why" value="${esc(want.why)}" maxlength="160" placeholder="in their own words" ${off}></label></div>`;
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
        <label title="Where they start work. Nobody keeps the place yet: they keep it. Someone does: they join its staff.">Workplace<select data-f="workplace" ${off}>${["", ...state.workplaces].map((p) =>
          `<option value="${esc(p)}" ${(a.workplace || "") === p ? "selected" : ""}>${p ? esc(p.replace(/_/g, " ")) : "no job"}</option>`).join("")}</select></label>
        ${ambition(a, off)}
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
    const want = v("a-kind") ? { kind: v("a-kind"), target: v("a-target").trim(), amount: Number(v("a-amount")) || 0, why: v("a-why").trim() } : null;
    return { ...a, ambition: want, name: v("name").trim(), role: v("role").trim(), colour: v("colour"), home: Number(v("home")) || 0, workplace: v("workplace"),
      temperament: v("temperament").trim(), model: v("model").trim() || null, persona: v("persona"), skills };
  }

  const current = () => state.agents.find((x) => x.slug === state.slug);
  const note = (t) => (state.el.querySelector("#ae-note").textContent = t);
  const count = () => { const t = state.el.querySelector('[data-f="persona"]'); if (t) state.el.querySelector("#ae-count").textContent = `${t.value.length} / 2000`; };

  // The page is drawn once (``shell``); after that only its parts change, so saving, making,
  // copying or deleting an agent never redraws the panel: no flash, and the list keeps its place.
  function shell() {
    state.el.innerHTML = `<div class="menu-panel wide editor"><div class="page-head"><h2>Agent editor</h2><span class="count" id="ae-total"></span></div>
      <div class="ed-layout"><aside class="card2 ed-list scroll"><button class="primary ed-new" id="ae-new">+ New agent</button><div id="ae-list"></div></aside>
      <section class="card2 scroll" id="ae-form"></section></div>
      <div class="action-bar"><span class="grow" id="ae-note"></span><span id="ae-actions"></span>
        <button class="back" id="back">Back</button></div></div>`;
    bind();
  }

  // ``form``: redraw the form too (another agent is shown); false keeps what is being typed.
  function draw(text = "", formToo = true) {
    const { el } = state, a = current();
    if (!el.querySelector("#ae-form")) shell();
    el.querySelector("#ae-total").textContent = `${state.agents.length} agents`;
    el.querySelector("#ae-list").innerHTML = list();
    if (formToo) {
      el.querySelector("#ae-form").innerHTML = a ? form(a) : '<p class="muted">Choose an agent.</p>';
      count();
    }
    el.querySelector("#ae-actions").innerHTML = `${a && !a.builtin ? '<button class="danger" id="ae-delete">Delete</button>' : ""}
      ${a ? `<button id="ae-share" title="Save this agent as a file to give to someone">Share</button><button id="ae-copy" class="${a.builtin ? "primary" : ""}">Duplicate</button>` : ""}
      ${a && !a.builtin ? '<button class="primary" id="ae-save">Save</button>' : ""}`;
    note(text);
  }

  // Every handler is bound once, on parts that stay, and reads the agent shown now.
  function bind() {
    const { el } = state;
    el.querySelector("#back").onclick = async () => { if (await mayLeave()) state.back(); };
    el.querySelector("#ae-list").onclick = async (e) => {
      const b = e.target.closest("[data-pick]");
      if (!b || b.dataset.pick === state.slug || !(await mayLeave())) return;
      state.slug = b.dataset.pick; state.dirty = false; draw();
    };
    el.querySelector("#ae-form").addEventListener("input", () => {
      const a = current();
      if (!a || a.builtin) return;
      state.dirty = true; note("Unsaved changes"); count();
      el.querySelector("#ae-preview").innerHTML = card(read(a));
    });
    el.querySelector("#ae-new").onclick = async () => {
      if (!(await mayLeave())) return;
      const taken = new Set(state.agents.map((x) => x.slug));
      let slug = "new_agent", n = 2;
      while (taken.has(slug)) slug = `new_agent_${n++}`;
      await save({ slug, name: "New agent", role: "", colour: "#7fb7d9", temperament: "", skills: {}, persona: NEW_PERSONA, model: null, home: 0, workplace: "" }, "Made a new agent");
    };
    el.querySelector("#ae-actions").onclick = async (e) => {
      const a = current(), id = e.target.closest("button")?.id;
      if (!a || !id) return;
      if (id === "ae-save") await save(read(a), "Saved");
      if (id === "ae-share") { try { const out = await Share.file("agent", a.slug, a.name); note(out.saved ? `Saved ${out.saved}` : out.detail || ""); } catch (err) { note(err.message); } }
      if (id === "ae-copy") {
        try { const made = await call(`/api/editor/agents/${a.slug}/copy`, "POST", { name: `${a.name} (copy)` }); await reload(made.slug, `Made ${made.name}`); }
        catch (err) { note(err.message); }
      }
      if (id === "ae-delete") {
        if (!(await Confirm.ask({ title: `Delete ${a.name}?`, text: "This agent is removed from your library for good. Simulations that already use it keep their copy.", yes: "Delete", danger: true }))) return;
        try { await call(`/api/editor/agents/${a.slug}`, "DELETE"); } catch (err) { note(err.message); return; }
        state.dirty = false;
        await reload(null, `Deleted ${a.name}`);
      }
    };
  }

  // Leaving with unsaved changes asks first, in a popup.
  async function mayLeave() {
    if (!state.dirty) return true;
    if (!(await Confirm.leave("your changes to this agent"))) return false;
    state.dirty = false;
    return true;
  }

  async function save(agent, done) {
    try {
      const made = await call(`/api/editor/agents/${agent.slug}`, "PUT", agent);
      state.dirty = false;
      await reload(made.slug, done);
    } catch (e) { note(`Not saved: ${e.message}`); }
  }

  // The list again from the server. The form is redrawn only when another agent is shown, so
  // saving the agent you are editing leaves the form (and the cursor in it) as it is.
  async function reload(slug, text) {
    const before = state.slug;
    state.agents = await call("/api/editor/agents");
    state.slug = slug ?? state.agents.find((x) => !x.builtin)?.slug ?? state.agents[0]?.slug;
    draw(text, state.slug !== before);
  }

  async function show(el, back) {
    el.innerHTML = `<div class="menu-panel wide skeleton" aria-busy="true"><div class="sk sk-title"></div><div class="ed-layout">
      <div class="card2">${'<div class="sk sk-line"></div>'.repeat(8)}</div><div class="card2">${'<div class="sk sk-row" style="height:34px;margin:8px 0"></div>'.repeat(8)}</div></div></div>`;
    const [agents, skills, workplaces, ambitions] = await Promise.all(["agents", "skills", "workplaces", "ambitions"].map((what) => call(`/api/editor/${what}`)));
    state = { el, back, agents, skills, workplaces, ambitions, slug: (agents.find((a) => !a.builtin) || agents[0])?.slug, dirty: false };
    draw();
  }

  window.AgentEdit = { show };
})();
