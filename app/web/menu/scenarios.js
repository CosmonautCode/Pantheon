// Scenarios and achievements (plan 39, feature 18): worlds with a goal, your own ones too, and what
// you have done so far in any world. Opened from the main menu.
"use strict";
window.Scenarios = (() => {
  const { api, post, esc, launch } = Menu;
  const MEDAL = { gold: "Gold", silver: "Silver", bronze: "Bronze" };
  const say = (e) => (e && e.detail ? (Array.isArray(e.detail) ? e.detail.map((d) => d.msg).join("; ") : String(e.detail)) : "That did not work. Try again.");

  const best = (b) => (!b ? "Not tried yet" : b.medal ? `Won: ${MEDAL[b.medal]}, ${b.score} points` : `Not won yet, best ${b.score} points`);
  const list = (title, items) => (items.length ? `<p class="goal-line"><b>${title}</b> ${items.map(esc).join(". ")}.</p>` : "");
  const card = (s) => `<article class="card2 scenario"><div class="section-head"><h3>${esc(s.label)}</h3><span class="muted">${s.days} days</span></div>
    <p class="tagline">${esc(s.tagline)}</p><p class="muted">${esc(s.story)}</p>
    ${list("To win:", s.goals)}${list("You lose if:", s.losing)}
    <div class="scenario-foot"><span class="muted">${esc(best(s.best))}</span>
      <button data-share="${esc(s.key)}" title="Save this scenario as a file to give to someone">Share</button>
      ${s.builtin ? "" : `<button class="danger" data-del="${esc(s.key)}" title="Delete this scenario. Worlds already started from it stay">Delete</button>`}
      <button class="primary" data-play="${esc(s.key)}">Play</button></div></article>`;

  async function show(el, back) {
    const data = await api("/api/scenarios");
    const won = data.achievements.filter((a) => a.earned).length;
    el.innerHTML = `<div class="menu-panel wide scenarios"><div class="page-head"><h2>Scenarios</h2>
        <span class="count">${data.scenarios.filter((s) => s.best?.medal).length} of ${data.scenarios.length} won</span></div>
      <p class="error" id="scn-error" role="alert"></p>
      <div class="scroll"><div class="scenario-grid">${data.scenarios.map(card).join("")}</div>
        <div class="section-head"><h3>Achievements</h3><span class="muted">${won} of ${data.achievements.length}, in any world</span></div>
        <ul class="achievements">${data.achievements.map((a) => `<li class="${a.earned ? "earned" : ""}"><b>${esc(a.title)}</b><span>${esc(a.about)}</span>
          <small>${a.earned ? `Earned ${new Date(a.earned.at * 1000).toLocaleDateString()}` : "Not yet"}</small></li>`).join("")}</ul></div>
      <div class="panel-foot"><button class="back" id="back">Back</button><button id="scn-make" title="Choose a world, then give it a goal">Make your own</button></div></div>`;
    el.querySelector("#back").onclick = back;
    el.querySelector("#scn-make").onclick = () => Setup.show(el, () => show(el, back), { measures: data.measures, done: () => show(el, back) });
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

  // The goal part of the New simulation screen, when it makes a scenario.
  const OPS = [[">=", "at least"], ["<=", "at most"]];
  const row = (id, measures, metric, op, value) => `<div class="goal-row" data-goal="${id}"><select data-part="metric" aria-label="What is measured">
      ${Object.entries(measures).filter(([k]) => k !== "bond" && k !== "day").map(([k, name]) => `<option value="${k}" ${k === metric ? "selected" : ""}>${esc(name)}</option>`).join("")}</select>
    <select data-part="op" aria-label="Compared how">${OPS.map(([k, name]) => `<option value="${k}" ${k === op ? "selected" : ""}>${name}</option>`).join("")}</select>
    <input data-part="value" type="number" value="${value}" aria-label="The number"></div>`;

  function form(measures) {
    return `<div class="section-head"><h3>The goal</h3><span class="muted">checked each village hour</span></div>
      <textarea id="scn-story" rows="3" maxlength="1200" placeholder="What is going on, and what must be done"></textarea>
      <p class="goal-line"><label>Last day <input id="scn-days" type="number" min="1" max="120" value="7"></label>
        <label><input id="scn-hold" type="checkbox" checked> Hold back the Overseer's powers, except thoughts and messages</label></p>
      <p class="goal-line"><b>Won</b> if on the last day</p>${row("win", measures, "living", ">=", 8)}
      <p class="goal-line"><label><input id="scn-lose" type="checkbox" checked> <b>Lost</b> at once if</label></p>${row("lose", measures, "deaths", ">=", 5)}`;
  }

  function read(el, body) {
    const goal = (id) => {
      const part = (name) => el.querySelector(`[data-goal="${id}"] [data-part="${name}"]`).value;
      return { metric: part("metric"), op: part("op"), value: Number(part("value")) };
    };
    return {
      key: "mine", label: body.name, story: el.querySelector("#scn-story").value, map: body.map, seed: body.seed,
      values: body.values, villagers: body.villagers, days: Number(el.querySelector("#scn-days").value), win: [goal("win")],
      lose: el.querySelector("#scn-lose").checked ? [goal("lose")] : [],
      powers: el.querySelector("#scn-hold").checked ? ["thought", "message"] : null,
    };
  }

  const save = (el, body) => post("/api/scenarios", read(el, body));
  return { show, form, save, say };
})();
