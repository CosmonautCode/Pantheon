// The days of a simulation (plan 39, feature 17): each night the world is kept, and from any of
// those nights you can branch into a new simulation. A branch can be compared with the world it
// came from. Opened from the Load screen.
"use strict";
window.Days = (() => {
  const { api, post, esc } = Menu;
  const FIGURES = [["living", "Living"], ["cash", "Their cash, €"], ["treasury", "Treasury, €"], ["mood", "Mood"], ["fullness", "Fullness"], ["crimes", "Crimes that day"]];
  const say = (e) => (e && e.detail ? (Array.isArray(e.detail) ? e.detail.map((d) => d.msg).join("; ") : String(e.detail)) : "That did not work. Try again.");

  async function show(el, sim, back) {
    const { days } = await api(`/api/sims/${sim.id}/days`);
    const list = [...days].reverse();
    el.innerHTML = `<div class="menu-panel"><div class="page-head"><h2>${esc(sim.name)}: its days</h2><span class="count">${days.length} kept</span></div>
      <p class="muted">The world is kept each night at 04:00. Branch from a night to take another road: a new simulation starts there, and this one is not touched. The models answer differently each time, so a branch never repeats what happened.</p>
      <p class="error" id="days-error" role="alert"></p>
      ${list.length ? `<div class="sim-list scroll">${list.map((d) => `<div class="sim day-row"><div><div class="name">${esc(d.time)}${d.pinned ? " (pinned)" : ""}</div>
        <div class="meta">${d.moments.length ? d.moments.map(esc).join("<br>") : "A quiet day."}</div></div>
        <button data-pin="${d.round}" title="${d.pinned ? "It may be thinned out again after a week" : "Keep this night for good"}">${d.pinned ? "Unpin" : "Pin"}</button>
        <button class="primary" data-branch="${d.round}" title="Start a new simulation from this night">Branch from here</button></div>`).join("")}</div>`
        : '<div class="empty-state"><p>No nights are kept yet. The first is kept at 04:00 on day 2.</p></div>'}
      <div class="panel-foot"><button class="back" id="back">Back</button></div></div>`;
    el.querySelector("#back").onclick = back;
    const error = el.querySelector("#days-error");
    el.querySelectorAll("[data-pin]").forEach((b) => (b.onclick = async () => {
      const day = days.find((d) => d.round === Number(b.dataset.pin));
      try { await post(`/api/sims/${sim.id}/days/${day.round}/pin`, { pinned: !day.pinned }); show(el, sim, back); } catch (e) { error.textContent = say(e); }
    }));
    el.querySelectorAll("[data-branch]").forEach((b) => (b.onclick = async () => {
      const day = days.find((d) => d.round === Number(b.dataset.branch));
      b.disabled = true; b.textContent = "Branching";
      try { await post(`/api/sims/${sim.id}/days/${day.round}/branch`, { name: `${sim.name} from day ${day.day}`.slice(0, 40) }); back(); } catch (e) { error.textContent = say(e); b.disabled = false; b.textContent = "Branch from here"; }
    }));
  }

  const cell = (side, key) => (side && side[key] != null ? esc(side[key]) : "-");
  async function compare(el, sim, back) {
    const d = await api(`/api/sims/${sim.parent.id}/compare/${sim.id}`);
    const [a, b] = d.sims;
    const first = (list) => (list.length ? `<ul>${list.map((e) => `<li><b>${esc(e.time)}</b> ${esc(e.text)}</li>`).join("")}</ul>` : "<p>Nothing big has happened since.</p>");
    el.innerHTML = `<div class="menu-panel compare"><div class="page-head"><h2>Two roads from ${esc(d.parted_at)}</h2></div>
      <div class="scroll"><table><thead><tr><th>Day</th>${FIGURES.map(([, name]) => `<th colspan="2">${name}</th>`).join("")}</tr>
        <tr><th></th>${FIGURES.map(() => "<th>1</th><th>2</th>").join("")}</tr></thead>
        <tbody>${d.days.map((r) => `<tr><th>${r.day}</th>${FIGURES.map(([key]) => r.sides.map((s) => `<td>${cell(s, key)}</td>`).join("")).join("")}</tr>`).join("")}</tbody></table>
      <div class="two"><section><h3>1. ${esc(a.name)}</h3>${first(d.first[0])}</section><section><h3>2. ${esc(b.name)}</h3>${first(d.first[1])}</section></div></div>
      <div class="panel-foot"><button class="back" id="back">Back</button></div></div>`;
    el.querySelector("#back").onclick = back;
  }
  return { show, compare };
})();
