// Desk pages: Overview, Agents, Turn, Events, Overseer (doc 08).
(() => {
"use strict";
const { esc } = Desk;

Desk.register("Overview", async (el) => {
  const [w, agents] = await Promise.all([Desk.api("/api/world?include_map=false"), Desk.api("/api/agents")]);
  el.innerHTML = `<h2>${esc(w.time)} | ${esc(w.weather)} | round ${w.round}${w.paused ? " | paused" : ""}</h2>` +
    Desk.table(agents, [
      ["Villager", (a) => `<span style="color:${a.colour}">${esc(a.name)}</span>`],
      ["Place", (a) => esc(a.body.place)], ["Status", (a) => esc(a.body.status)],
      ["Health", (a) => a.body.health], ["Energy", (a) => a.body.energy], ["Fullness", (a) => a.body.fullness],
      ["Mood", (a) => a.body.mood], ["Credits", (a) => a.body.credits],
      ["Intention", (a) => esc(a.body.intention || "")],
    ], true);
  Desk.bindRows(el, agents, (a) => Desk.show("Agents", a.slug));
});

Desk.register("Agents", async (el, slug) => {
  const agents = await Desk.api("/api/agents");
  slug = slug || agents[0].slug;
  const d = await Desk.api(`/api/agents/${slug}`);
  const pick = agents.map((a) => `<button data-s="${a.slug}" ${a.slug === slug ? "class='on'" : ""}>${esc(a.name.split(" ")[0])}</button>`).join(" ");
  el.innerHTML = `<div class="tabs">${pick}</div><h2 style="color:${d.colour}">${esc(d.name)}</h2>
    <details><summary class="muted">${esc(d.persona.slice(0, 120))}... (edit persona or model)</summary>
      <p><textarea id="persona" rows="5" maxlength="2000">${esc(d.persona)}</textarea></p>
      <p>Model (empty: the village default): <input id="model" value="${esc(d.model || "")}" maxlength="120"></p>
      <p><button id="save">save</button> <span id="saved" class="muted"></span></p></details>
    <div class="grid2"><div><h3>Turns</h3><div id="turns"></div><h3>To-do</h3><ul>${d.todo.map((t) => `<li>${esc(t.kind)}: ${esc(t.text)}</li>`).join("")}</ul>
    <h3>Soul</h3><ul>${d.soul.map((s) => `<li>${esc(s.text)}</li>`).join("")}</ul></div>
    <div><h3>Relationships</h3>${Desk.table(d.relationships, [["Other", (r) => esc(r.other)], ["Level", (r) => r.level], ["Trust", (r) => r.trust], ["Feeling", (r) => r.feeling], ["Opinion", (r) => esc(r.opinion || "")]])}
    <h3>Memories</h3><ul>${d.memories.map((m) => `<li>${esc(m)}</li>`).join("") || "<li class='muted'>none</li>"}</ul>
    <h3>Diary</h3>${d.diary.map((e) => `<p>Day ${e.day}: ${esc(e.text)}</p>`).join("") || "<p class='muted'>empty</p>"}</div></div>`;
  el.querySelectorAll("[data-s]").forEach((b) => (b.onclick = () => Desk.show("Agents", b.dataset.s)));
  el.querySelector("#save").onclick = async () => {
    const body = { persona: el.querySelector("#persona").value, model: el.querySelector("#model").value };
    await Desk.api(`/api/agents/${slug}`, { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    el.querySelector("#saved").textContent = "saved; it applies from the next turn";
  };
  const turns = el.querySelector("#turns");
  turns.innerHTML = Desk.table(d.turns, [["#", (t) => t.id], ["When", (t) => Desk.time(t.round)], ["Kind", (t) => t.kind], ["Status", (t) => t.status], ["Mood", (t) => esc(t.mood || "")], ["Intention", (t) => esc(t.intention || t.error || "")]], true);
  Desk.bindRows(turns, d.turns, (t) => Desk.show("Turn", { slug, id: t.id }));
});

Desk.register("Turn", async (el, ref) => {
  if (!ref) { el.innerHTML = "<p class='muted'>Open a turn from the Agents page.</p>"; return; }
  const t = await Desk.api(`/api/agents/${ref.slug}/turns/${ref.id}`);
  el.innerHTML = `<h2>${esc(ref.slug)} turn ${t.id} | ${Desk.time(t.round)} | ${t.kind} | ${t.status}</h2>
    <p>Mood: ${esc(t.mood || "-")} | Intention: ${esc(t.intention || "-")} | tokens ${t.prompt_tokens || "-"} / ${t.completion_tokens || "-"}</p>
    ${t.error ? `<p class="refused">${esc(t.error)}</p>` : ""}
    <h3>Tool calls</h3>${Desk.table(t.calls, [["Tool", (c) => esc(c.name)], ["Args", (c) => `<code>${esc(c.args)}</code>`], ["Result", (c) => `<span class="${c.refused ? "refused" : ""}">${esc(c.result)}</span>`]])}
    ${t.reasoning ? `<h3>Reasoning</h3><pre>${esc(t.reasoning)}</pre>` : ""}
    <h3>Prompt layers</h3>${t.layers.map((l) => `<details><summary>${esc(l.title)} (${l.tokens} tokens${l.dropped ? `, ${l.dropped} lines left out` : ""})</summary><pre>${esc(l.text)}</pre></details>`).join("")}`;
});

Desk.register("Events", async (el) => {
  const events = (await Desk.api("/api/world/events?limit=400")).reverse();
  el.innerHTML = `<h2>Event log (newest first)</h2>` + Desk.table(events, [["#", (e) => e.id], ["When", (e) => Desk.time(e.round)], ["Kind", (e) => e.kind], ["Place", (e) => esc(e.place || "")], ["Text", (e) => esc(e.text || "")]]);
});

Desk.register("Overseer", async (el) => {
  const [agents, inbox, world] = await Promise.all([Desk.api("/api/agents"), Desk.api("/api/overseer/inbox"), Desk.api("/api/world?include_map=false")]);
  const held = new Set(world.paused_agents || []);
  el.innerHTML = `<h2>Overseer</h2>
    <p><button id="pause">pause world</button> <button id="resume">resume world</button> <button id="step">step one hour</button></p>
    <div class="grid2"><div>
    <h3>Message through the Terminal</h3>
    <p><select id="to"><option value="">everyone</option>${agents.map((a) => `<option value="${a.slug}">${esc(a.name)}</option>`).join("")}</select></p>
    <p><textarea id="msg" rows="3" maxlength="600"></textarea></p><p><button id="send">send</button> <span id="sent" class="muted"></span></p>
    <h3>World event</h3>
    <p><select id="ek"><option value="sickness">sickness (one villager falls ill; it spreads)</option><option value="shortage">shortage (Market shut 6 hours)</option><option value="found_item">found item</option><option value="glitch">glitch (one villager sees it)</option><option value="news">announcement only</option></select></p>
    <p><textarea id="et" rows="2" maxlength="400" placeholder="what everyone hears (optional for known kinds)"></textarea></p><p><button id="ev">trigger</button> <span id="evd" class="muted"></span></p>
    <h3>Appear in the village</h3>
    <p><input id="ap" placeholder="place, e.g. square" maxlength="40"></p>
    <p><textarea id="at" rows="2" maxlength="400" placeholder="what you say there (optional)"></textarea></p><p><button id="appear">appear</button> <span id="apd" class="muted"></span></p>
    <h3>Pause one villager</h3>${Desk.table(agents, [["Villager", (a) => esc(a.name)], ["", (a) => `<button data-a="${a.slug}" data-held="${held.has(a.slug) ? 1 : 0}">${held.has(a.slug) ? "resume" : "pause"}</button>`]])}
    </div><div><h3>Inbox (typed at the Terminal)</h3>${Desk.table(inbox, [["When", (e) => Desk.time(e.round)], ["From", (e) => esc(e.actor)], ["Message", (e) => esc(e.data.line || e.text)]]) || ""}</div></div>`;
  el.querySelector("#pause").onclick = () => Desk.post("/api/overseer/pause");
  el.querySelector("#resume").onclick = () => Desk.post("/api/overseer/resume");
  el.querySelector("#step").onclick = () => Desk.post("/api/overseer/step", { rounds: 1 });
  el.querySelector("#send").onclick = async () => {
    const r = await Desk.post("/api/overseer/message", { agent: el.querySelector("#to").value || null, text: el.querySelector("#msg").value });
    el.querySelector("#sent").textContent = `sent (event ${r.event_id})`;
  };
  el.querySelector("#ev").onclick = async () => {
    const r = await Desk.post("/api/overseer/world_event", { kind: el.querySelector("#ek").value, text: el.querySelector("#et").value });
    el.querySelector("#evd").textContent = `done (event ${r.event_id})`;
  };
  el.querySelector("#appear").onclick = async () => {
    const r = await Desk.post("/api/overseer/appear", { place: el.querySelector("#ap").value, text: el.querySelector("#at").value });
    el.querySelector("#apd").textContent = r.event_id ? `you are there (event ${r.event_id})` : "no such place";
  };
  el.querySelectorAll("[data-a]").forEach((b) => (b.onclick = async () => {
    await Desk.post(`/api/overseer/agents/${b.dataset.a}/${b.dataset.held === "1" ? "resume" : "pause"}`);
    Desk.show("Overseer");
  }));
});

window.addEventListener("load", () => Desk.start(["Overview", "Agents", "Turn", "Relationships", "Town", "Economy", "Metrics", "Events", "Overseer"]));
})();
