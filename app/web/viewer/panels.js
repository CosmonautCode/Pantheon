// The side panels: the live turn stream, the village feed, the badges and the villager card.
(() => {
"use strict";
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const timeOf = (round) => { const h = (6 + round) % 24, d = Math.floor((6 + round) / 24) + 1; return `D${d} ${String(h).padStart(2, "0")}:00`; };
const api = (path, opts) => fetch(path, opts).then((r) => r.json());
const post = (path, body) => api(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body || {}) });
const $ = (id) => document.getElementById(id);
const first = (state, slug) => (state.agents[slug]?.body?.name || slug || "").split(" ")[0];
const KEEP_TURNS = 8;
const STATS = [
  ["health", "&#9829;", "Health, 0 to 100. Falls when starving, sick or hurt. Sleep, meals and the Clinic restore it. At 0 they collapse."],
  ["energy", "&#9889;", "Energy, 0 to 100. Falls each waking hour, faster at night and when working. Sleep, rest, meals and drinks restore it. At 0 they faint."],
  ["fullness", "&#127838;", "Fullness (hunger), 0 to 100. Falls 4 an hour. Eating restores it. At 0 health falls."],
  ["mood", "&#9786;", "Mood, 0 to 100. Drifts to 50. Kindness, gifts, events and the Park raise it; insults, loneliness and staying put lower it."],
  ["social", "&#9775;", "Social need, 0 to 100. Falls 2 an hour awake. Talking, walks and events restore it. Below 20, mood falls."],
  ["credits", "", "Cash in pounds. Earned by working and trading; spent on food, care and goods."],
];

function addFeed(state, e, fresh = false) {
  if (!e || !e.text || state.seen.has(e.id)) return;
  state.seen.add(e.id);
  state.feed.push(e);
  if (state.feed.length > 500) state.feed.shift();
  const filter = $("feed-filter").value;
  if (filter && e.actor !== filter && e.target !== filter) return;
  const li = document.createElement("li");
  li.className = `k-${e.kind}${fresh ? " new" : ""}`;
  li.innerHTML = `<span class="t">${timeOf(e.round)}</span>${esc(e.text)}`;
  $("feed").prepend(li);
  while ($("feed").children.length > 300) $("feed").lastChild.remove();
}

function refilter(state) {
  $("feed").innerHTML = "";
  const keep = state.feed;
  state.feed = [];
  state.seen = new Set();
  keep.forEach((e) => addFeed(state, e));
}

// A turn box is built once; later messages only touch the part that changed (the thinking
// text, one new call line, the status), so streaming never rebuilds or flickers the panel.
function turnBox(state, msg) {
  const id = msg.turn_id + ":" + msg.agent;
  let box = state.turns.get(id);
  if (box) return box;
  const el = document.createElement("div");
  el.className = "turn running";
  el.innerHTML = `<h4><span><i class="sw" style="background:${state.agents[msg.agent]?.colour || "#ccc"}"></i>${esc(first(state, msg.agent))}</span><span class="k">${esc(msg.kind || "")} ${msg.place ? "at " + esc(state.places[msg.place]?.name || msg.place) : ""}</span></h4>
    <div class="think hidden"></div><div class="calls"></div><div class="t"></div>`;
  box = { el, think: "", parts: { think: el.querySelector(".think"), calls: el.querySelector(".calls"), status: el.querySelector(".t") } };
  state.turns.set(id, box);
  const live = $("live"), keepAt = live.scrollTop > 4 ? live.scrollTop : null;
  live.prepend(el);
  if (keepAt !== null) live.scrollTop = keepAt + el.offsetHeight; // reading further down: stay put
  while (live.children.length > KEEP_TURNS) live.lastChild.remove();
  return box;
}

function addCall(box, c) {
  const line = document.createElement("div");
  line.className = `call${c.refused ? " refused" : ""}`;
  line.innerHTML = `<b>${esc(c.tool)}</b> ${esc(Object.values(c.args || {}).join(", "))}<span class="res">${esc(c.result)}</span>`;
  box.parts.calls.appendChild(line);
}

function onTurn(state, msg) {
  const box = turnBox(state, msg);
  if (msg.type === "turn.delta") {
    box.think += msg.text;
    if (!box.pending) {
      box.pending = true;
      requestAnimationFrame(() => { // at most one text update per frame
        box.pending = false;
        const t = box.parts.think;
        t.classList.remove("hidden");
        t.textContent = box.think.slice(-600);
        t.scrollTop = t.scrollHeight;
      });
    }
  }
  if (msg.type === "turn.tool") addCall(box, msg);
  let status = "thinking...";
  if (msg.type === "turn.ended") {
    box.el.classList.remove("running");
    status = msg.status === "done" ? `feels ${msg.mood || "-"}; next: ${msg.intention || "-"}` : `turn ${msg.status}`;
  }
  if (box.parts.status.textContent !== status) box.parts.status.textContent = status;
}

function renderBadges(state) {
  const html = Object.entries(state.agents).map(([slug, a]) => {
    const b = a.body;
    return `<div class="badge${a.acting ? " acting" : ""}" data-slug="${slug}" title="${esc(b.name)}: health ${b.health}, energy ${b.energy}, fullness ${b.fullness}, mood ${b.mood}, social ${b.social}, cash £${b.credits}. Click for the full card.">
      <span class="n"><i class="sw" style="background:${a.colour}"></i>${esc(b.name.split(" ")[0])}</span>
      <span class="s">&#9829;${b.health} &#9889;${b.energy} &#127838;${b.fullness} £${b.credits} ${b.status === "awake" ? "" : b.status}</span></div>`;
  }).join("");
  if (renderBadges.last === html) return; // unchanged: no reflow
  renderBadges.last = html;
  const bar = $("badges"), top = bar.scrollTop;
  bar.innerHTML = html;
  bar.scrollTop = top; // keep the row you scrolled to
}

function renderCard(state) {
  const d = state.detail, el = $("card");
  if (!d || !state.selected) { el.classList.add("hidden"); return; }
  const b = d.body;
  const rels = [...d.relationships].sort((x, y) => Math.abs(y.trust - 50) + Math.abs(y.feeling) - Math.abs(x.trust - 50) - Math.abs(x.feeling)).slice(0, 5);
  el.innerHTML = `<span class="close" id="card-close">x</span>
    <h3><i class="sw" style="background:${d.colour}"></i>${esc(d.name)}</h3>
    <div class="row">${esc(d.role)} | ${esc(d.temperament)}</div>
    <div class="row">at ${esc(state.places[b.place]?.name || b.place)} | ${b.status}${b.mood_word ? " | feels " + esc(b.mood_word) : ""}</div>
    <div class="stats">${STATS.map(([k, label, tip]) => `<span class="stat" title="${esc(tip)}">${label} ${k === "credits" ? "£" : ""}${b[k]}</span>`).join("")}<span class="stat" title="Standing: how the village regards them on average (trust and feeling), 0 to 100">&#9733;${d.standing ?? 50}</span></div>
    <div class="row">intends: ${esc(b.intention || "-")}</div>
    <div class="row">carries: ${esc(d.items.join(", ") || "nothing")}</div>
    <h4>People</h4><ul>${rels.map((r) => `<li>${esc(first(state, r.other))}: ${r.level}, trust ${r.trust}, feeling ${r.feeling}${r.opinion ? " - " + esc(r.opinion) : ""}</li>`).join("")}</ul>
    <h4>Recently</h4><ul>${d.observations.slice(-8).reverse().map((o) => `<li>${esc(o.text)}</li>`).join("")}</ul>
    <h4>Diary</h4><ul>${d.diary.slice(-2).map((e) => `<li>Day ${e.day}: ${esc(e.text)}</li>`).join("") || "<li>-</li>"}</ul>`;
  el.classList.remove("hidden");
  $("card-close").onclick = () => { state.selected = null; Object.values(state.agents).forEach((a) => (a.selected = false)); renderCard(state); };
}

async function openCard(state, slug) {
  Object.entries(state.agents).forEach(([s, a]) => (a.selected = s === slug));
  state.selected = slug;
  state.detail = await api(`/api/agents/${slug}`);
  renderCard(state);
}

window.Panels = { openPlaceCard, esc, timeOf, api, post, addFeed, refilter, onTurn, renderBadges, renderCard, openCard };
})();

// The card for a building you click: who is there, its state and what it holds.
async function openPlaceCard(state, key) {
  const el = $("card");
  const p = await (await fetch(`/api/places/${encodeURIComponent(key)}`)).json();
  state.selected = null;
  const hours = p.hours ? `${String(p.hours[0]).padStart(2, "0")}:00 to ${String(p.hours[1]).padStart(2, "0")}:00` : "always open";
  const stock = (p.stock || []).map((s) => `<li>${esc(s.item)}${s.count !== undefined ? ` x${s.count}` : ""}${s.price !== undefined ? ` <span class="muted">£${s.price}</span>` : ""}${s.note ? ` <span class="muted">(${esc(s.note)})</span>` : ""}</li>`).join("");
  const stored = Object.entries(p.stored || {}).map(([k, n]) => `<li>${esc(k.replace(/_/g, " "))} x${n}</li>`).join("");
  const bank = p.bank ? `<div class="row">Reserve £${p.bank.reserve} | on loan £${p.bank.outstanding} | can lend £${p.bank.lendable}</div>` : "";
  el.innerHTML = `<span class="close" id="card-close">x</span>
    <h3>${esc(p.name)}</h3><div class="row muted">${esc(p.blurb || "")}</div>
    <div class="row">${p.closed ? '<span class="refused">closed</span>' : "open"} | ${hours}${p.condition !== undefined ? ` | condition ${p.condition}` : ""}${p.owner ? ` | run by ${esc(p.owner)}` : ""}</div>
    ${p.residents ? `<div class="row">Lives here: ${p.residents.map(esc).join(", ") || "nobody"}</div><div class="row"><b>Stored at home</b></div><ul>${stored || "<li class='muted'>nothing</li>"}</ul>` : ""}
    ${p.stock && p.stock.length ? `<div class="row"><b>${p.key === "port" ? "The boat brings each morning" : "Inventory"}</b></div><ul>${stock}</ul>` : ""}${bank}
    <div class="row">Here now: ${(p.people || []).map((x) => esc(x.name) + (x.status === "awake" ? "" : ` (${x.status})`)).join(", ") || "nobody"}</div>`;
  el.classList.remove("hidden");
  $("card-close").onclick = () => el.classList.add("hidden");
}
