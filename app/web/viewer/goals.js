// The story of a scenario over the map (plan 39, feature 18): a small card with its name, the days
// of the story left and, opened, what is going on. A scenario has no goal: it is a start to watch.
"use strict";
window.Goals = (() => {
  const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  let card = null, open = false;

  const left = (h) => (h >= 48 ? `${Math.ceil(h / 24)} days of story left` : `${h} hour${h === 1 ? "" : "s"} of story left`);

  function draw(s) {
    if (!s) { card?.remove(); card = null; return; }
    if (!card) {
      card = document.createElement("section");
      card.className = "goal-card";
      document.getElementById("stage").append(card);  // with the map, not over the Desk
    }
    card.innerHTML = `<button class="goal-head" aria-expanded="${open}" title="Show or hide the story"><b>${esc(s.label)}</b>
        <span>${s.status === "playing" ? left(s.hours_left) : "The story is told"}</span></button>
      ${open ? `<p class="goal-tag">${esc(s.tagline)}</p><p>${esc(s.story)}</p>` : ""}`;
    card.querySelector(".goal-head").onclick = () => { open = !open; draw(s); };
  }

  async function check() {
    const answer = await fetch("/api/scenarios/now").catch(() => null);
    if (!answer?.ok) return;
    draw((await answer.json()).scenario);
  }

  return { check };
})();
