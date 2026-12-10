// Desk pages, part 1: Overview (by day), Agents (with turns that open in place), Events.
(() => {
"use strict";
const { esc } = Desk;
const NAMES = {};
const name = (slug) => NAMES[slug] || slug;
const READ_ONLY = document.documentElement.dataset.readOnly === "1";

function dayTable(bodies) {
  const rows = Object.entries(bodies || {});
  return Desk.table(rows, [
    ["Villager", ([s]) => esc(name(s))], ["Place", ([, b]) => esc(b.place)], ["Status", ([, b]) => esc(b.status)],
    ["Health", ([, b]) => b.health], ["Energy", ([, b]) => b.energy], ["Fullness", ([, b]) => b.fullness],
    ["Mood", ([, b]) => b.mood], ["Cash", ([, b]) => `£${b.cash}`], ["Intention", ([, b]) => esc(b.intention || "")],
  ]);
}

Desk.register("Overview", async (el) => {
  const [w, agents, days] = await Promise.all([Desk.api("/api/world?include_map=false"), Desk.api("/api/agents"), Desk.api("/api/days")]);
  agents.forEach((a) => (NAMES[a.slug] = a.name));
  const now = Object.fromEntries(agents.map((a) => [a.slug, { ...a.body, cash: a.body.credits }]));
  el.innerHTML = `<h2>${esc(w.time)} | ${esc(w.weather)}${w.paused ? " | paused" : ""}</h2>
    <div class="card2"><h3>Now</h3>${dayTable(now)}</div>
    <h3 class="section">Past days</h3>
    ${days.length ? days.map((d) => ({ ...d, highlights: d.highlights || [] })).map((d) => `<details class="card2 day">
      <summary><b>Day ${d.day}</b> <span class="muted">${d.highlights.length} key event${d.highlights.length === 1 ? "" : "s"}${d.summary ? "" : ", summary at 06:00"}</span></summary>
      ${d.summary ? `<p class="day-brief">${esc(d.summary).replace(/\n+/g, "<br>")}</p>` : ""}
      ${d.highlights.length ? `<ul class="highlights">${d.highlights.map((e) => `<li><span class="when">${esc(Desk.time(e.round).slice(-5))}</span><span class="tag cat-${esc(e.category)}">${esc(e.category)}</span><span>${esc(e.text)}</span></li>`).join("")}</ul>`
        : '<p class="muted">A quiet day: nothing of note.</p>'}
      <details class="end-of-day"><summary>How everyone ended the day</summary>${dayTable(d.bodies)}</details></details>`).join("")
      : `<p class="muted">Day ${esc(w.time.split(",")[0].replace("Day ", ""))} is still under way. Each day appears here once it ends, with its summary and key events.</p>`}`;
});

async function turnDetail(slug, id) {
  const t = await Desk.api(`/api/agents/${slug}/turns/${id}`);
  return `<div class="turn-detail">
    <p>Mood: ${esc(t.mood || "-")} | Intention: ${esc(t.intention || "-")} | prompt tokens ${t.prompt_tokens || "-"}, reply tokens ${t.completion_tokens || "-"}</p>
    ${t.error ? `<p class="refused">${esc(t.error)}</p>` : ""}
    ${Desk.table(t.calls, [["Action", (c) => esc(c.name)], ["Arguments", (c) => `<code>${esc(c.args)}</code>`], ["Result", (c) => `<span class="${c.refused ? "refused" : ""}">${esc(c.result)}</span>`]])}
    ${t.output_text ? `<h4>Private thought</h4><pre>${esc(t.output_text)}</pre>` : ""}
    ${t.reasoning ? `<h4>Reasoning</h4><pre>${esc(t.reasoning)}</pre>` : ""}
    <h4>What it was shown (prompt layers)</h4>${t.layers.map((l) => `<details><summary>${esc(l.title)} (${l.tokens} tokens${l.dropped ? `, ${l.dropped} lines left out` : ""})</summary><pre>${esc(l.text)}</pre></details>`).join("")}</div>`;
}

function inventoryCard(d) {
  const count = (list) => Object.entries(list.reduce((m, k) => ((m[k] = (m[k] || 0) + 1), m), {}))
    .map(([k, n]) => `<span class="chip" title="${esc(k)}">${esc(k.replace(/_/g, " "))}${n > 1 ? ` x${n}` : ""}</span>`).join(" ") || '<span class="muted">nothing</span>';
  const b = d.body || {};
  return `<div class="card2 inv"><h3>Inventory</h3>
    <p><b title="Carried in hand">Carrying (${d.items.length}/${d.carry_limit}):</b> ${count(d.items)}</p>
    <p><b title="Stored at home">At home:</b> ${count(d.stored || [])}</p>
    <p class="muted">Cash £${b.credits ?? 0} | <span title="Standing: the average of how every other villager regards them (trust and feeling), 0 to 100">standing ${d.standing ?? 50}</span> | ${esc(b.status || "")} | at ${esc(b.place || "")}</p></div>`;
}

Desk.register("Agents", async (el, slug) => {
  const agents = await Desk.api("/api/agents");
  agents.forEach((a) => (NAMES[a.slug] = a.name));
  slug = slug || agents[0].slug;
  const d = await Desk.api(`/api/agents/${slug}`);
  const pick = agents.map((a) => `<button data-s="${a.slug}" ${a.slug === slug ? "class='on'" : ""} title="Open ${esc(a.name)}"><i class="sw" style="background:${a.colour}"></i>${esc(a.name.split(" ")[0])}</button>`).join(" ");
  el.innerHTML = `<div class="tabs">${pick}</div><h2><i class="sw" style="background:${d.colour}"></i>${esc(d.name)}</h2>
    ${READ_ONLY ? "" : `<details><summary class="muted">${esc(d.persona.slice(0, 120))}... (edit persona or model)</summary>
      <p><textarea id="persona" rows="5" maxlength="2000">${esc(d.persona)}</textarea></p>
      <p>Model (empty: the village default): <input id="model" value="${esc(d.model || "")}" maxlength="120"></p>
      <p><button id="save">save</button> <span id="saved" class="muted"></span></p></details>`}
    ${inventoryCard(d)}
    <div class="grid2"><div><h3>Turns <span class="muted">(click a turn to open it)</span></h3><div id="turns"></div>
    <h3>To-do</h3><ul>${d.todo.map((t) => `<li>${esc(t.kind)}: ${esc(t.text)}</li>`).join("")}</ul>
    <h3>Soul</h3><ul>${d.soul.map((s) => `<li>${esc(s.text)}</li>`).join("")}</ul></div>
    <div><h3>Relationships</h3>${Desk.table(d.relationships, [["Other", (r) => esc(name(r.other))], ["Level", (r) => r.level], ["Trust", (r) => r.trust], ["Feeling", (r) => r.feeling], ["Opinion", (r) => esc(r.opinion || "")]])}
    <h3>Memories</h3><ul>${d.memories.map((m) => `<li>${esc(m)}</li>`).join("") || "<li class='muted'>none</li>"}</ul>
    <h3>Diary</h3>${d.diary.map((e) => `<p>Day ${e.day}: ${esc(e.text)}</p>`).join("") || "<p class='muted'>empty</p>"}</div></div>`;
  el.querySelectorAll("[data-s]").forEach((b) => (b.onclick = () => Desk.show("Agents", b.dataset.s)));
  const saveBtn = el.querySelector("#save");
  if (saveBtn) {
    saveBtn.onclick = async () => {
      const body = { persona: el.querySelector("#persona").value, model: el.querySelector("#model").value };
      await Desk.api(`/api/agents/${slug}`, { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
      el.querySelector("#saved").textContent = "saved; it applies from the next turn";
    };
  }
  const turns = el.querySelector("#turns");
  turns.innerHTML = d.turns.map((t) => `<details class="turnrow" data-id="${t.id}"><summary>
    <b>#${t.id}</b> ${Desk.time(t.round)} | ${esc(t.kind)} | <span class="${t.status === "done" ? "" : "refused"}">${esc(t.status)}</span>
    | ${esc(t.mood || "")} | ${esc(t.intention || t.error || "")}</summary><div class="body">${Desk.skeletonLines(3)}</div></details>`).join("");
  turns.querySelectorAll("details.turnrow").forEach((row) => row.addEventListener("toggle", async () => {
    if (!row.open || row.dataset.loaded) return;
    row.dataset.loaded = "1";
    row.querySelector(".body").innerHTML = READ_ONLY
      ? "<p class='muted'>Turn details (prompt and reasoning) are not shown on the read-only view.</p>"
      : await turnDetail(slug, row.dataset.id);
  }));
});

Desk.register("Events", async (el) => {
  const events = (await Desk.api("/api/world/events?limit=400")).reverse();
  el.innerHTML = `<h2>Event log <span class="muted">(newest first, live)</span></h2>` + Desk.table(events, [["#", (e) => e.id], ["When", (e) => Desk.time(e.round)], ["Kind", (e) => esc(e.kind)], ["Place", (e) => esc(e.place || "")], ["Text", (e) => esc(e.text || "")]]);
});

window.addEventListener("load", () => Desk.start(["Overview", "Timeline", "Agents", "Relationships", "Town", "Economy", "Events", "Overseer", "Metrics"]));
})();
