// The Rumours page (plan 39): what people say about each other, what really happened, who told
// whom in which words, and what everyone is known for.
"use strict";
(() => {
  const { esc } = Desk;
  const TRAITS = { honest: ["Honest", "dishonest"], generous: ["Generous", "mean"], peaceful: ["Peaceful", "violent"], capable: ["Capable", "careless"] };
  let only = "all";
  const SHOW = { all: "Every story", secret: "Secrets", untrue: "Untrue" };
  const fits = (s) => only === "all" || (only === "secret" ? s.secret : s.truth.kind === "none");

  function hop(h) {
    if (!h.from_slug) return `<li>${Desk.time(h.round)}: ${Desk.who(h.to_slug)} knows it first-hand</li>`;
    return `<li>${Desk.time(h.round)}: ${Desk.who(h.from_slug)} to ${Desk.who(h.to_slug)}, who believes it ${Math.round(h.belief * 100)}%${h.words ? `<br><q>${esc(h.words)}</q>` : ""}</li>`;
  }

  // A story that says just what the log says needs no second telling.
  const truth = (s) => (s.truth.kind === "event" && s.truth.text === s.text ? "True: it is in the log." : `<b>What happened:</b> ${esc(s.truth.text)}`);

  function story(s) {
    const tags = [s.secret ? '<span class="tag">secret</span>' : "", s.truth.kind === "none" ? '<span class="tag">untrue</span>' : "",
      s.trait && s.sign ? `<span class="tag">${s.sign > 0 ? TRAITS[s.trait][0].toLowerCase() : TRAITS[s.trait][1]}</span>` : "", s.alive ? "" : '<span class="tag">forgotten</span>'].join(" ");
    return `<article class="story ${s.alive ? "" : "old"}"><h4>${esc(s.text)}</h4>
      <p class="muted">About ${Desk.who(s.about)} | ${s.knows} ${s.knows === 1 ? "person knows" : "people know"} ${tags}</p>
      <p class="truth">${truth(s)}</p>
      <details><summary>How it travelled (${s.hops.length})</summary><ol>${s.hops.map(hop).join("")}</ol></details></article>`;
  }

  const shade = (n) => `background:hsl(${Math.round((n / 100) * 125)}, 60%, 86%);color:#222`;
  function reputation(found) {
    const rows = Object.entries(found).map(([slug, r]) => `<tr><th>${Desk.who(slug)}</th>${Object.keys(TRAITS).map((t) => `<td style="${shade(r[t])}">${r[t]}</td>`).join("")}</tr>`);
    return `<table class="repute"><thead><tr><th>Villager</th>${Object.values(TRAITS).map(([name]) => `<th>${name}</th>`).join("")}</tr></thead><tbody>${rows.join("")}</tbody></table>`;
  }

  Desk.register("Rumours", async (el) => {
    const [d, agents] = await Promise.all([Desk.api("/api/rumours"), Desk.api("/api/agents")]);
    Desk.people(agents);
    const found = d.stories.filter(fits);
    const help = "A story starts with something someone saw, did in secret, or made up. It travels in what villagers say. A story nobody tells for three days is forgotten.";
    el.innerHTML = `<div class="fit-page"><div class="m-head"><h2>Rumours</h2><span class="help-dot" title="${esc(help)}">?</span>
        <label class="sort">Show <select id="ru-show">${Object.entries(SHOW).map(([k, v]) => `<option value="${k}" ${k === only ? "selected" : ""}>${v}</option>`).join("")}</select></label></div>
      <div class="rumours"><section class="card2 fit-scroll"><h3>Stories</h3>${found.map(story).join("") || Desk.empty("Nobody is talking about anyone yet.")}</section>
        <section class="card2 fit-scroll"><h3>What people are known for</h3><p class="muted">0 to 100, the average of how the others see them. 50 means nothing is known.</p>${reputation(d.reputation)}</section></div></div>`;
    el.querySelector("#ru-show").onchange = (e) => { only = e.target.value; Desk.show("Rumours"); };
  });
})();
