// Scenarios (plan 39, feature 18): interesting starts to play through and watch, your own ones too.
// A scenario has no goal: nobody wins or loses. Opened from the main menu.
"use strict";
window.Scenarios = (() => {
  const { api, post, esc, launch } = Menu;
  const say = (e) => (e && e.detail ? (Array.isArray(e.detail) ? e.detail.map((d) => d.msg).join("; ") : String(e.detail)) : "That did not work. Try again.");

  const POWERS = { thought: "thoughts", message: "messages", announce: "the statue's voice", gift: "gifts", appear: "appearing" };
  const powers = (p) => (!p ? "" : `<p class="goal-line muted">Until it is told, your powers are ${p.map((k) => POWERS[k] || k).join(", ")}.</p>`);
  const card = (s) => `<article class="card2 scenario"><div class="section-head"><h3>${esc(s.label)}</h3><span class="muted">${s.days} days</span></div>
    <p class="tagline">${esc(s.tagline)}</p><p class="muted">${esc(s.story)}</p>${powers(s.powers)}
    <div class="scenario-foot"><span class="muted"></span>
      <button data-share="${esc(s.key)}" title="Save this scenario as a file to give to someone">Share</button>
      ${s.builtin ? "" : `<button class="danger" data-del="${esc(s.key)}" title="Delete this scenario. Worlds already started from it stay">Delete</button>`}
      <button class="primary" data-play="${esc(s.key)}">Play</button></div></article>`;

  async function show(el, back) {
    const data = await api("/api/scenarios");
    el.innerHTML = `<div class="menu-panel wide scenarios"><div class="page-head"><h2>Scenarios</h2>
        <span class="count">${data.scenarios.length} to play</span></div>
      <p class="muted scenario-intro">Each one starts the island in an interesting place. There is nothing to win: play it through and watch what the villagers do.</p>
      <p class="error" id="scn-error" role="alert"></p>
      <div class="scroll"><div class="scenario-grid">${data.scenarios.map(card).join("")}</div></div>
      <div class="panel-foot"><button class="back" id="back">Back</button><button id="scn-make" title="Choose a world, then tell its story">Make your own</button></div></div>`;
    el.querySelector("#back").onclick = back;
    el.querySelector("#scn-make").onclick = () => Setup.show(el, () => show(el, back), { done: () => show(el, back) });
    el.querySelectorAll("[data-play]").forEach((b) => (b.onclick = () => {
      const s = data.scenarios.find((x) => x.key === b.dataset.play);
      launch(() => post(`/api/scenarios/${s.key}/play`), `Building ${s.label}`);
    }));
    el.querySelectorAll("[data-share]").forEach((b) => (b.onclick = async () => {
      const s = data.scenarios.find((x) => x.key === b.dataset.share);
      try { const out = await Share.file("scenario", s.key, s.label); el.querySelector("#scn-error").textContent = out.saved ? `Saved ${out.saved}` : out.detail || ""; } catch (e) { el.querySelector("#scn-error").textContent = Share.say(e); }
    }));
    el.querySelectorAll("[data-del]").forEach((b) => (b.onclick = async () => {
      const s = data.scenarios.find((x) => x.key === b.dataset.del);
      if (!(await Confirm.ask({ title: `Delete ${s.label}?`, text: "The scenario is deleted for good. Worlds already started from it stay.", yes: "Delete", danger: true }))) return;
      try { await api(`/api/scenarios/${s.key}`, { method: "DELETE" }); show(el, back); } catch (e) { el.querySelector("#scn-error").textContent = say(e); }
    }));
  }

  // The story part of the New simulation screen, when it makes a scenario.
  function form() {
    return `<div class="section-head"><h3>The story</h3></div>
      <textarea id="scn-story" rows="3" maxlength="1200" placeholder="What is going on when the world starts"></textarea>
      <p class="goal-line"><label>The story lasts <input id="scn-days" type="number" min="1" max="120" value="7"> days</label>
        <label><input id="scn-hold" type="checkbox" checked> Until then, hold back the Overseer's powers, except thoughts and messages</label></p>`;
  }

  function read(el, body) {
    return {
      key: "mine", label: body.name, story: el.querySelector("#scn-story").value, map: body.map, seed: body.seed,
      values: body.values, villagers: body.villagers, days: Number(el.querySelector("#scn-days").value),
      powers: el.querySelector("#scn-hold").checked ? ["thought", "message"] : null,
    };
  }

  const save = (el, body) => post("/api/scenarios", read(el, body));
  return { show, form, save, say };
})();
