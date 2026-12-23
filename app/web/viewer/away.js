// While you were away (plan 39, feature 16): when you open a save, its last days as a few cards, each
// with a picture from the map. A card opens that hour in the replay.
"use strict";
window.Away = (() => {
  const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const LEAST = 3;  // fewer moments than this are not worth a page

  async function greet(state) {
    let came = false;
    try { came = sessionStorage.getItem("pantheon-away") === "1"; sessionStorage.removeItem("pantheon-away"); } catch { /* private mode */ }
    if (!came || !state.world || state.world.round < 12) return;
    const answer = await fetch("/api/chronicle/away").catch(() => null);
    if (!answer?.ok) return;
    const { cards } = await answer.json();
    if (cards.length >= LEAST) show(cards);
  }

  // An event with no place (an ambition reached, news from abroad) shows where its villager is
  // now, else their home, else the Square: every card has a picture.
  const spot = (c) => c.place || Viewer.whereIs(c.actor) || ["square", "town_hall"].find((k) => Viewer.state.places[k]) || null;

  function show(cards) {
    const veil = document.createElement("div");
    veil.className = "esc-veil";
    veil.innerHTML = `<div class="esc-box away" role="dialog" aria-modal="true" aria-labelledby="away-title"><h2 id="away-title">WHILE YOU WERE AWAY</h2>
      <div class="away-cards">${cards.map((c, n) => `<button data-n="${n}" title="See this hour in the replay"><span class="away-shot"></span><b>${esc(c.time)}</b><span class="away-text">${esc(c.text)}</span></button>`).join("")}</div>
      <div class="end-buttons"><button id="away-go" class="primary">Back to the island</button></div></div>`;
    document.body.append(veil);
    const shut = () => { veil.remove(); window.removeEventListener("keydown", key, true); };
    const key = (e) => { if (e.key === "Escape") { e.stopImmediatePropagation(); shut(); } };
    window.addEventListener("keydown", key, true);
    veil.querySelector("#away-go").onclick = shut;
    veil.querySelector("#away-go").focus({ preventScroll: true });
    veil.querySelectorAll("[data-n]").forEach((b) => (b.onclick = async () => {
      const c = cards[Number(b.dataset.n)];
      shut(); await Viewer.replay(c.round); Viewer.look(spot(c));
    }));
    // One picture a frame, so the page opens at once.
    let n = 0;
    const draw = () => {
      if (n >= cards.length || !veil.isConnected) return;
      const c = cards[n], place = spot(c);
      const shot = place && Viewer.shoot(place, { night: c.night, who: [c.actor, c.target], w: 320, h: 180 });
      if (shot) veil.querySelectorAll(".away-shot")[n].style.backgroundImage = `url(${shot})`;
      n += 1; requestAnimationFrame(draw);
    };
    requestAnimationFrame(draw);
  }

  return { greet, show };
})();
