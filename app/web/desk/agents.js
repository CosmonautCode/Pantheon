// The Agents page (plans 17 and 20): the agents listed down the left; on the right a profile
// header (who, where, needs, cash, what they carry), then sub-tabs: Turns (each opens in place),
// Mind, Relationships, and Edit (persona and model). Only the lists scroll, not the page.
(() => {
"use strict";
const { esc } = Desk;
const READ_ONLY = document.documentElement.dataset.readOnly === "1";
let tab = "Turns";

async function turnDetail(slug, id) {
  const t = await Desk.api(`/api/agents/${slug}/turns/${id}`);
  return `<div class="turn-detail">
    <p>Mood: ${esc(t.mood || "-")} | Intention: ${esc(t.intention || "-")} | prompt tokens ${t.prompt_tokens || "-"}, reply tokens ${t.completion_tokens || "-"}</p>
    ${t.error ? `<p class="refused">${esc(t.error)}</p>` : ""}
    ${Desk.table(t.calls, [["Action", (c) => esc(c.name)], ["Arguments", (c) => `<code>${esc(c.args)}</code>`], ["Result", (c) => `<span class="${c.refused ? "refused" : ""}">${esc(c.result)}</span>`]], null, "No actions in this turn.")}
    ${t.output_text ? `<h4>Private thought</h4><pre>${esc(t.output_text)}</pre>` : ""}
    ${t.reasoning ? `<h4>Reasoning</h4><pre>${esc(t.reasoning)}</pre>` : ""}
    <h4>What it was shown (prompt layers)</h4>${t.layers.map((l) => `<details><summary>${esc(l.title)} (${l.tokens} tokens${l.dropped ? `, ${l.dropped} lines left out` : ""})</summary><pre>${esc(l.text)}</pre></details>`).join("")}</div>`;
}

// Plan 39: what they want from life, how near they are, and what became of earlier wishes.
const ENDED = { reached: "came true", lost: "cannot come true", changed: "given up" };
function wants(d) {
  const open = (d.ambitions || []).filter((a) => a.status === "open"), past = (d.ambitions || []).filter((a) => a.status !== "open");
  return open.map((a) => `<div class="want" title="${esc(a.why)}"><span>${a.rank ? "This week, to" : "Wants most to"} <b>${esc(a.text)}</b></span>
    <div class="meter-bar"><i style="width:${a.progress}%"></i></div><span class="muted">${a.progress}%</span></div>`).join("")
    + (past.length ? `<p class="muted">${past.slice(0, 3).map((a) => `To ${esc(a.text)}: ${ENDED[a.status] || a.status}`).join(". ")}.</p>` : "");
}

const chips = (list) => Object.entries(list.reduce((m, k) => ((m[k] = (m[k] || 0) + 1), m), {}))
  .map(([k, n]) => `<span class="chip" title="${esc(k)}">${esc(Desk.words(k))}${n > 1 ? ` x${n}` : ""}</span>`).join(" ") || '<span class="muted">nothing</span>';

function profile(d) {
  const b = d.body || {};
  const tile = (v, l, title = "") => `<div class="tile" title="${esc(title)}"><div class="v">${v}</div><div class="l">${l}</div></div>`;
  return `<div class="card2 profile">
    <div class="p-head"><i class="sw big" style="background:${esc(d.colour)}"></i><div><h2>${esc(d.name)}</h2>
      <p class="muted">${esc(d.role || "")} | at ${esc(Desk.words(b.place))} <span class="tag st-${esc(b.status)}">${esc(b.status || "")}</span>${b.sick ? ' <span class="tag cat-health">sick</span>' : ""}</p></div>
      <div class="tiles p-tiles">${tile(`€${b.credits ?? 0}`, "cash")}
        ${tile(d.standing ?? 50, "standing", "The average of how every other villager regards them (trust and feeling), 0 to 100")}
        ${tile(`${d.items.length}/${d.carry_limit}`, "carrying")}</div></div>
    <div class="p-body">${Desk.needs(b)}
      <div class="p-inv"><p><b>Carrying:</b> ${chips(d.items)}</p><p><b>At home:</b> ${chips(d.stored || [])}</p>
      ${(d.votes || []).length ? `<p><b>Votes:</b> ${d.votes.map((v) => `#${v.proposal} ${esc(v.choice)}`).join(", ")}</p>` : ""}
      ${wants(d)}${b.intention ? `<p class="v-intent">${esc(b.intention)}</p>` : ""}</div></div></div>`;
}

function turnsTab(d) {
  if (!d.turns.length) return Desk.empty("No turns yet.");
  return `<p class="muted">Click a turn to open it.</p>${d.turns.map((t) => `<details class="turnrow" data-id="${t.id}"><summary>
    <span class="t-id">#${t.id}</span><span class="t-when">${Desk.time(t.round)}</span><span class="tag">${esc(t.kind)}</span>
    <span class="badge ${t.status === "done" ? "pass" : "fail"}">${esc(t.status)}</span>
    <span class="t-text">${t.mood ? `<i>${esc(t.mood)}</i> ` : ""}${esc(t.intention || t.error || "")}</span></summary>
    <div class="body">${Desk.skeletonLines(3)}</div></details>`).join("")}`;
}

function mindTab(d) {
  const list = (rows, empty) => (rows.length ? `<ul class="civic-list">${rows.join("")}</ul>` : Desk.empty(empty));
  return `<div class="grid2"><div class="card2"><h3>To-do</h3>${list(d.todo.map((t) => `<li><span class="tag">${esc(t.kind)}</span> ${esc(t.text)}</li>`), "Nothing to do.")}</div>
    <div class="card2"><h3>Soul</h3>${list(d.soul.map((s) => `<li>${esc(s.text)}</li>`), "Nothing written yet.")}</div>
    <div class="card2"><h3>Diary</h3>${list(d.diary.map((e) => `<li><b>Day ${e.day}</b> ${esc(e.text)}</li>`), "The diary is empty.")}</div>
    <div class="card2"><h3>Memories</h3>${list(d.memories.map((m) => `<li>${esc(m)}</li>`), "No memories yet.")}</div></div>`;
}

function relationsTab(d) {
  const rows = [...d.relationships].sort((a, b) => Desk.warmth(b) - Desk.warmth(a));
  if (!rows.length) return Desk.empty("They have not met anyone yet.");
  return `<div class="card2"><p class="muted">Warmest first. The bar is how warmly ${esc(d.name.split(" ")[0])} feels (trust and feeling).</p>
    <ul class="rel-list">${rows.map((r) => `<li><span class="r-who">${Desk.who(r.other)}</span><span class="tag">${esc(r.level)}</span>
      <span class="warm"><i style="width:${Desk.warmth(r)}%;background:${Desk.tint(r)}"></i></span>
      <span class="muted r-nums">trust ${r.trust} | feeling ${r.feeling > 0 ? "+" : ""}${r.feeling}</span>
      ${r.opinion ? `<span class="r-op">${esc(r.opinion)}</span>` : ""}</li>`).join("")}</ul></div>`;
}

const editTab = (d) => `<div class="card2"><h3>Persona and model</h3>
  <p><textarea id="persona" rows="8" maxlength="2000">${esc(d.persona)}</textarea></p>
  <div class="form-row"><input id="model" value="${esc(d.model || "")}" maxlength="120" placeholder="model (empty: the village default)">
  <button id="save" class="primary">Save</button></div><p id="saved" class="done"></p></div>`;

Desk.register("Agents", async (el, slug) => {
  const agents = Desk.people(await Desk.api("/api/agents"));
  slug = slug || agents[0].slug;
  const d = await Desk.api(`/api/agents/${slug}`);
  const labels = READ_ONLY ? ["Turns", "Mind", "Relationships"] : ["Turns", "Mind", "Relationships", "Edit"];
  if (!labels.includes(tab)) tab = "Turns";
  const pick = agents.map((a) => `<button data-s="${a.slug}" class="ag-pick ${a.slug === slug ? "on" : ""}" title="Open ${esc(a.name)}"><i class="sw" style="background:${a.colour}"></i>${esc(a.name)}</button>`).join("");
  const body = { Turns: turnsTab, Mind: mindTab, Relationships: relationsTab, Edit: editTab }[tab](d);
  el.innerHTML = `<div class="agents-page fit-page"><div class="ag-layout"><nav class="card2 ag-list fit-scroll">${pick}</nav>
    <section class="ag-main">${profile(d)}${Desk.subtabs(labels, tab, "Agents", (t) => (tab = t))}<div id="a-body" class="fit-scroll">${body}</div></section></div></div>`;
  el.querySelectorAll("[data-s]").forEach((b) => (b.onclick = () => Desk.show("Agents", b.dataset.s)));
  const saveBtn = tab === "Edit" ? el.querySelector("#save") : null;
  if (saveBtn) {
    saveBtn.onclick = async () => {
      const req = { persona: el.querySelector("#persona").value, model: el.querySelector("#model").value };
      await Desk.api(`/api/agents/${slug}`, { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify(req) });
      el.querySelector("#saved").textContent = "Saved. It applies from the next turn.";
    };
  }
  el.querySelectorAll("details.turnrow").forEach((row) => row.addEventListener("toggle", async () => {
    if (!row.open || row.dataset.loaded) return;
    row.dataset.loaded = "1";
    const body = row.querySelector(".body");
    body.innerHTML = READ_ONLY
      ? "<p class='muted'>Turn details (prompt and reasoning) are not shown on the read-only view.</p>"
      : await turnDetail(slug, row.dataset.id);
    Desk.fadeIn(body);
  }));
});
})();
