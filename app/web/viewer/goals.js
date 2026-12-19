// The goal of a scenario over the map (plan 39, feature 18): a small card with the goals as they
// stand, a popup when it is won or lost, and a line when an achievement is earned.
"use strict";
window.Goals = (() => {
  const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const post = (url, body) => fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body || {}) });
  const MEDAL = { gold: "Gold", silver: "Silver", bronze: "Bronze" };
  let card = null, open = true, veil = null, told = null;

  const left = (h) => (h >= 48 ? `${Math.ceil(h / 24)} days left` : `${h} hour${h === 1 ? "" : "s"} left`);

  function draw(s) {
    if (!s) { card?.remove(); card = null; return; }
    if (!card) {
      card = document.createElement("section");
      card.className = "goal-card";
      document.getElementById("stage").append(card);  // with the map, not over the Desk
    }
    const line = (g, losing) => `<li class="${g.met ? (losing ? "bad" : "good") : ""}">${esc(g.text)} <b>now ${esc(g.now)}</b></li>`;
    card.innerHTML = `<button class="goal-head" aria-expanded="${open}" title="Show or hide the goal"><b>${esc(s.label)}</b>
        <span>${s.status === "playing" ? left(s.hours_left) : s.status === "won" ? "Won" : "Lost"}</span></button>
      ${open ? `<ul>${s.win.map((g) => line(g, false)).join("")}</ul>${s.lose.length ? `<p>Lost if:</p><ul>${s.lose.map((g) => line(g, true)).join("")}</ul>` : ""}` : ""}`;
    card.querySelector(".goal-head").onclick = () => { open = !open; draw(s); };
  }

  function result(s) {
    const r = s.result;
    veil?.remove();
    veil = document.createElement("div");
    veil.className = "esc-veil";
    veil.innerHTML = `<div class="esc-box" role="dialog" aria-modal="true"><h2>${r.won ? "WON" : "LOST"}</h2>
      <p class="end-reason">${esc(s.label)}. ${esc(r.why)}</p>
      <div class="end-cards"><section class="end-card"><p><span>Medal</span><b>${esc(MEDAL[r.medal] || "None")}</b></p>
        <p><span>Points</span><b>${esc(r.score)} of 100</b></p><p><span>Alive</span><b>${esc(r.alive)} of ${esc(r.at_first)}</b></p>
        <p><span>Over on</span><b>${esc(r.time)}</b></p></section></div>
      <div class="end-buttons"><button id="goal-again" title="The same world from day 1. This one stays">Try again</button>
        <button id="goal-on" title="The world goes on with every power yours">Keep playing</button>
        <button id="goal-menu" title="To try again from a kept night, open its Days on the Load screen">Back to menu</button></div>
      <p class="error" id="goal-note"></p></div>`;
    document.body.append(veil);
    const shut = () => { veil?.remove(); veil = null; };
    veil.querySelector("#goal-on").onclick = () => { shut(); window.Ending?.check(); };
    veil.querySelector("#goal-menu").onclick = async () => { await post("/api/sims/close").catch(() => {}); location.href = "../menu/menu.html"; };
    veil.querySelector("#goal-again").onclick = async (e) => {
      e.target.disabled = true;
      const note = veil.querySelector("#goal-note"), r2 = await post(`/api/scenarios/${s.key}/play`).catch(() => null);
      if (!r2?.ok) { note.textContent = "It could not be started again."; e.target.disabled = false; return; }
      note.textContent = "Building the world again.";
      for (let i = 0; i < 240; i++) {
        await new Promise((done) => setTimeout(done, 1000));
        const { job } = await (await fetch("/api/sims")).json().catch(() => ({}));
        if (job?.state === "done") { location.reload(); return; }
        if (job?.state === "failed") { note.textContent = `It did not start: ${job.error}`; return; }
      }
    };
  }

  async function check() {
    const answer = await fetch("/api/scenarios/now").catch(() => null);
    if (!answer?.ok) return;
    const { scenario } = await answer.json();
    draw(scenario);
    if (!scenario) return;
    if (scenario.status === "playing") told = "playing";
    else if (told === "playing") { told = "over"; result(scenario); }  // not again when a save is opened later
  }

  function earned(msg) {
    const line = document.createElement("div");
    line.className = "earned-line";
    line.setAttribute("role", "status");
    line.innerHTML = `<b>${esc(msg.title)}</b><span>${esc(msg.about)}</span>`;
    document.body.append(line);
    setTimeout(() => line.remove(), 8000);
  }

  return { check, earned };
})();
