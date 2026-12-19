// Desk pages, part 1: the Overview (headline tiles; then two panes that scroll inside: a card
// per villager, and the finished days with their key events). The page itself never scrolls.
// Agents is in agents.js and Events in events.js.
(() => {
"use strict";
const { esc } = Desk;

function dayTable(bodies) {
  const rows = Object.entries(bodies || {});
  return Desk.table(rows, [
    ["Villager", ([s]) => Desk.who(s)], ["Place", ([, b]) => esc(Desk.words(b.place))], ["Status", ([, b]) => esc(b.status)],
    ["Health", ([, b]) => Desk.bar(b.health, "health")], ["Energy", ([, b]) => Desk.bar(b.energy, "energy")],
    ["Fullness", ([, b]) => Desk.bar(b.fullness, "fullness")], ["Mood", ([, b]) => Desk.bar(b.mood, "mood")],
    ["Cash", ([, b]) => `€${b.cash ?? b.credits ?? 0}`],
  ], null, "No record of this day.");
}

function villagerCard(a) {
  const b = a.body;
  if (!b) return "";
  // Compact: the intention is a tooltip, so 19 cards fit in the pane.
  return `<div class="villager ${b.status === "dead" ? "faded" : ""}" title="${esc(b.intention ? `Intends: ${b.intention}` : "")}">
    <div class="v-head">${Desk.who(a.slug, true)}<span class="v-cash">€${b.credits}</span></div>
    <div class="v-where">${esc(Desk.words(b.place))} <span class="tag st-${esc(b.status)}">${esc(b.status)}</span>${b.sick ? ' <span class="tag cat-health">sick</span>' : ""}</div>
    ${Desk.needs(b)}</div>`;
}

function pastDay(d) {
  const hl = d.highlights || [];
  return `<details class="card2 day">
    <summary><b>Day ${d.day}</b> <span class="muted">${hl.length} key event${hl.length === 1 ? "" : "s"}${d.summary ? "" : ", summary at 06:00"}</span></summary>
    ${d.summary ? `<p class="day-brief">${esc(d.summary).replace(/\n+/g, "<br>")}</p>` : ""}
    ${hl.length ? `<ul class="highlights">${hl.map((e) => `<li><span class="when">${esc(Desk.time(e.round).slice(-5))}</span>${Desk.tag(e.category)}<span>${esc(e.text)}</span></li>`).join("")}</ul>`
      : Desk.empty("A quiet day: nothing of note.")}
    <details class="end-of-day"><summary>How everyone ended the day</summary>${dayTable(d.bodies)}</details></details>`;
}

Desk.register("Overview", async (el) => {
  const [w, agents, days, town, eco] = await Promise.all([Desk.api("/api/world?include_map=false"), Desk.api("/api/agents"),
    Desk.api("/api/days"), Desk.api("/api/town"), Desk.api("/api/economy")]);
  Desk.people(agents);
  const bodies = agents.map((a) => a.body).filter((b) => b && b.status !== "dead");
  const avg = (k) => (bodies.length ? Math.round(bodies.reduce((s, b) => s + b[k], 0) / bodies.length) : 0);
  const open = (town.proposals || []).filter((p) => p.status === "open").length;
  const tile = (v, l, cls = "") => `<div class="tile ${cls}"><div class="v">${v}</div><div class="l">${l}</div></div>`;
  const sick = bodies.filter((b) => b.sick).length;
  el.innerHTML = `<div class="overview fit-page"><h2>${esc(w.time)} | ${w.season_text ? `${esc(w.season_text)} | ` : ""}${esc(w.weather)}${w.paused ? ' <span class="tag cat-crime">paused</span>' : ""}</h2>
    <div class="tiles ov-tiles">${tile(bodies.length, "villagers living")}${tile(sick, "villagers sick", sick ? "warn" : "")}
      ${tile(Desk.bar(avg("mood"), "average mood"), "average mood")}${tile(Desk.bar(avg("health"), "average health"), "average health")}
      ${tile(`€${eco.treasury ?? 0}`, "Treasury")}${tile(open, "open proposals")}</div>
    <div class="ov-panes">
      <section class="card2 pane"><div class="pane-head"><h3>Now</h3><span class="muted">${bodies.length} living</span></div>
        <div class="villagers fit-scroll">${agents.map(villagerCard).join("") || Desk.empty("No villagers yet.")}</div></section>
      <section class="card2 pane"><div class="pane-head"><h3>Past days</h3><span class="muted">${days.length}</span></div>
        <div class="fit-scroll">${days.length ? days.map(pastDay).join("")
          : Desk.empty(`Day ${w.time.split(",")[0].replace("Day ", "")} is still under way. Each day appears here once it ends, with its summary and key events.`)}</div></section>
    </div></div>`;
});

window.addEventListener("load", () => Desk.start(["Overview", "Timeline", "Agents", "Relationships", "Rumours", "Government", "Economy", "Events", "Insights", "Overseer"]));
})();
