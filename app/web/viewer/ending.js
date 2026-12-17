// The end of a world (doc 34): when no villager is left alive, the world pauses and this popup
// shows why, with the run's stats. From it the Overseer can go back to the menu, look around the
// still world, save the stats, revive a villager, bring a newcomer from the character library, or
// let the empty island run on.
"use strict";
(() => {
  if (document.documentElement.dataset.readOnly === "1") return;
  const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const post = async (url, body) => {
    const r = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body || {}) });
    const out = await r.json().catch(() => ({}));
    if (!r.ok) throw out;
    return out;
  };
  let veil = null, data = null;

  // A small line chart, one point a day.
  function spark(label, values) {
    if (!values || values.length < 2) return "";
    const max = Math.max(1, ...values), w = 160, h = 40;
    const pts = values.map((v, i) => `${(i * w) / (values.length - 1)},${h - (v / max) * h}`).join(" ");
    return `<figure class="end-spark"><svg viewBox="0 0 ${w} ${h}" preserveAspectRatio="none"><polyline points="${pts}"/></svg>
      <figcaption>${esc(label)} <b>${esc(values[values.length - 1])}</b></figcaption></figure>`;
  }

  const card = (c) => `<section class="end-card"><h3>${esc(c.title)}</h3>
    ${c.rows.map(([k, v]) => `<p><span>${esc(k)}</span><b>${esc(v)}</b></p>`).join("")}</section>`;

  function home() {
    const s = data.stats || { cards: [], charts: {} }, ch = s.charts || {};
    const box = document.getElementById("end-box");
    box.innerHTML = `<h2>THE WORLD HAS ENDED</h2><p class="end-reason">${esc(data.reason)}</p>
      <div class="end-sparks">${spark("Living", ch.living)}${spark("Fullness", ch.fullness)}${spark("Cash in hand", ch.cash)}</div>
      <div class="end-cards">${s.cards.map(card).join("")}</div>
      <div class="end-buttons">
        <button id="end-revive" title="A dead villager wakes at the Graveyard">Revive a villager</button>
        <button id="end-newcomer" title="A villager from the character library arrives by boat">Bring a newcomer</button>
        <button id="end-run" title="The hours go on with nobody here: see how the island wears. You can bring villagers in later from the Overseer page.">Let the world run on</button>
        <button id="end-save" title="Save these stats as a file">Save the stats</button>
        <button id="end-watch" title="Watch the island go back to nature, quickly. No villager acts, no model is called.">Watch the island</button>
        <button id="end-look" title="Close this; the world stays still until you press Run">Look around</button>
        <button id="end-menu" title="Close this simulation and go to the main menu">Back to menu</button></div>
      <p id="end-note" class="muted"></p>`;
    box.querySelector("#end-look").onclick = close;
    box.querySelector("#end-watch").onclick = watch;
    box.querySelector("#end-run").onclick = async () => {
      try { await post("/api/overseer/resume"); close(); } catch (e) { box.querySelector("#end-note").textContent = String(e.detail || "It did not work."); }
    };
    box.querySelector("#end-menu").onclick = async () => { await post("/api/sims/close").catch(() => {}); location.href = "../menu/menu.html"; };
    box.querySelector("#end-save").onclick = save;
    box.querySelector("#end-revive").onclick = () => pick("Revive a villager", "/api/overseer/dead", "/api/overseer/revive");
    box.querySelector("#end-newcomer").onclick = () => pick("Bring a newcomer", "/api/overseer/newcomers", "/api/overseer/newcomer");
  }

  // A list of villagers to choose from; choosing one acts at once and lets the world play.
  async function pick(title, listUrl, actUrl) {
    const box = document.getElementById("end-box");
    const list = await (await fetch(listUrl)).json().catch(() => []);
    box.innerHTML = `<h2>${esc(title.toUpperCase())}</h2><div class="menu-buttons">
      ${list.length ? list.map((p) => `<button data-slug="${esc(p.slug)}">${esc(p.name)}<span class="muted"> ${esc(p.role || "")}</span></button>`).join("")
        : '<p class="muted">Nobody to choose.</p>'}<button id="end-back">Back</button></div><p id="end-note" class="error"></p>`;
    box.querySelector("#end-back").onclick = home;
    box.querySelectorAll("button[data-slug]").forEach((b) => (b.onclick = async () => {
      try {
        await post(actUrl, { slug: b.dataset.slug });
        close();
        await post("/api/overseer/resume").catch(() => {});
      } catch (e) { box.querySelector("#end-note").textContent = String(e.detail || "It did not work."); }
    }));
  }

  async function save() {
    const note = document.getElementById("end-note");
    if (window.Pantheon?.desktop) {
      const out = await window.Pantheon.saveStats();
      note.textContent = out.saved ? `Saved to ${out.saved}.` : out.detail || "";
      return;
    }
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }));
    link.download = "pantheon-stats.json";
    link.click();
  }

  function show(found) {
    data = found;
    if (!veil) {
      veil = document.createElement("div");
      veil.className = "esc-veil end-veil";
      veil.innerHTML = `<div class="esc-box end-box" id="end-box"></div>`;
      document.body.appendChild(veil);
    }
    home();
  }

  // Doc 35: the time-lapse. The popup closes; a small bar with a stop button stays.
  async function watch() {
    await post("/api/world/timelapse").catch(() => {});
    close();
    const bar = document.createElement("div");
    bar.className = "timelapse-bar";
    bar.innerHTML = `<span>Watching the island go back to nature</span><button id="tl-stop">Stop</button>`;
    document.body.appendChild(bar);
    bar.querySelector("#tl-stop").onclick = async () => {
      await fetch("/api/world/timelapse", { method: "DELETE" }).catch(() => {});
      bar.remove();
      check();
    };
  }

  function close() { veil?.remove(); veil = null; }

  async function check() {
    const answer = await fetch("/api/world/ending").catch(() => null);
    if (!answer) return false;
    // The stats failed: the world may still have ended, so say so without them.
    const found = answer.ok ? await answer.json() : { ended: true, reason: "Nobody is left alive. (The stats of this run could not be read.)" };
    if (!answer.ok && answer.status !== 500) return false;
    if (found.ended) show(found);
    return found.ended;
  }

  window.Ending = { show, check, close };
})();
