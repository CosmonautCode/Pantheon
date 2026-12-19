// The Timeline: key events so far on a strip, a calendar of days, and scripted events
// (any Overseer action at an hour, optionally repeating, optionally with a condition that is
// checked later and an effect for success and one for failure).
(() => {
"use strict";
const { esc } = Desk;
const CATS = { town: 0, justice: 6, health: 7, social: 2, world: 3, crime: 1, overseer: 4 };
const ACTIONS = {
  announce: ["message", "style"], money: ["amount", "agent", "treasury", "message"],
  influence: ["agent", "stat", "amount", "message"], thought: ["agent", "message"],
  set_price: ["price_key", "factor", "message"], close_place: ["place", "hours", "message"],
  gift: ["agent", "item", "count", "message"], set_weather: ["weather_key", "hours", "message"],
  set_condition: ["place", "condition_value", "message"], world_event: ["kind", "message"],
  start_fire: ["building", "fire_level", "message"], put_out_fire: ["fire_place", "message"],  // doc 35
  send_aid: ["aid_key", "message"], outbreak: ["agent", "message"], cure_outbreak: ["message"],
};
const LABEL = { announce: "announcement", money: "money in or out", influence: "influence people", thought: "plant a thought", set_price: "change a price", close_place: "close a place", gift: "gifts", set_weather: "weather", set_condition: "building condition", world_event: "world event", start_fire: "start a fire", put_out_fire: "put out a fire", send_aid: "aid from the Mainland", outbreak: "zombie outbreak", cure_outbreak: "cure the outbreak" };
const EVENT_KINDS = ["sold", "bought", "worked", "crafted", "fished", "harvested", "voted", "event_held", "said", "repaired", "stole", "punched", "treated", "helped"];
const roundAt = (day, hour) => (day - 1) * 24 + hour - 6;
const dayOf = (round) => Math.floor((6 + round) / 24) + 1;
let picked = null;
let formOpen = false; // the scripting panel opens when you click a day

function field(prefix, name, ctx) {
  const id = `${prefix}-${name}`;
  const sel = (values, labels) => `<select id="${id}">${values.map((v, i) => `<option value="${esc(v)}">${esc(labels ? labels[i] : v)}</option>`).join("")}</select>`;
  switch (name) {
    case "message": return `<textarea id="${id}" rows="2" maxlength="600" placeholder="message villagers read (optional for most)"></textarea>`;
    case "style": return sel(["overseer", "notice", "newspaper"], ["through the statue", "notice on the board", "late newspaper"]);
    case "agent": return `<select id="${id}"><option value="">everyone</option>${ctx.agents.map((a) => `<option value="${a.slug}">${esc(a.name)}</option>`).join("")}</select>`;
    case "treasury": return `<label title="Money moves through the Treasury"><input type="checkbox" id="${id}" style="width:auto"> via the Treasury</label>`;
    case "stat": return sel(["health", "energy", "fullness", "mood", "social"]);
    case "price_key": return sel(["all", "wage", "meal", "drink", "treatment", "bread", "apple", "fish", "tea", "medicine", "parts"]);
    case "weather_key": return sel(["clear", "cloudy", "fog", "rain", "storm", "heatwave", "snow"]);
    case "place": { const keys = ["market", "cafe", "clinic", "library", "workshop", "press", "town_hall", "watch_house", "farm", "port", "park", "square", "terminal"];
      return sel(keys, keys.map((k) => (k === "terminal" ? "statue" : k.replace(/_/g, " ")))); }
    case "kind": return sel(ctx.kinds);
    case "building": { const keys = ["cafe", "tavern", "library", "workshop", "press", "town_hall", "watch_house", "clinic", "bank", "black_market"];
      return sel(keys, keys.map((k) => k.replace(/_/g, " "))); }
    case "fire_place": { const keys = ["all", "cafe", "tavern", "library", "workshop", "press", "town_hall", "watch_house", "clinic", "bank", "black_market"];
      return sel(keys, keys.map((k) => (k === "all" ? "every fire" : k.replace(/_/g, " ")))); }
    case "aid_key": return sel(["medics", "firefighters", "food", "soldiers"]);
    case "fire_level": return `<input id="${id}" type="number" min="1" max="100" value="30" title="Fire level 1 to 100">`;
    case "condition_value": return `<input id="${id}" type="number" min="0" max="100" value="40" title="Condition 0 to 100">`;
    case "factor": return `<input id="${id}" type="number" step="0.1" min="0" max="20" value="1.5" title="1 is normal">`;
    case "item": return `<input id="${id}" placeholder="item, e.g. bread" maxlength="30">`;
    default: return `<input id="${id}" type="number" value="${name === "hours" ? 6 : name === "count" ? 1 : 10}" title="${name}">`;
  }
}

function stepForm(prefix, ctx, title) {
  return `<div class="card2"><h3>${title}</h3><div class="form-row"><select id="${prefix}-action" title="What happens">
    <option value="">nothing</option>${Object.keys(ACTIONS).map((a) => `<option value="${a}">${LABEL[a]}</option>`).join("")}</select></div>
    <div id="${prefix}-fields"></div></div>`;
}

function bindStep(el, prefix, ctx) {
  const pick = el.querySelector(`#${prefix}-action`);
  pick.onchange = () => {
    el.querySelector(`#${prefix}-fields`).innerHTML = (ACTIONS[pick.value] || []).map((f) => `<div class="form-row">${field(prefix, f, ctx)}</div>`).join("");
  };
}

function readStep(el, prefix) {
  const action = el.querySelector(`#${prefix}-action`).value;
  if (!action) return null;
  const params = {};
  for (const f of ACTIONS[action]) {
    const input = el.querySelector(`#${prefix}-${f}`);
    const value = input.type === "checkbox" ? input.checked : input.value;
    const key = { price_key: "key", weather_key: "key", condition_value: "amount", building: "place", fire_place: "place", fire_level: "amount", aid_key: "key" }[f] || f;
    params[key] = ["amount", "hours", "count", "factor", "condition_value", "fire_level"].includes(f) ? Number(value) : value;
  }
  if (params.agent === "") params.agent = null;
  return { action, params };
}

function strip(t, lastDay) {
  const W = 1000, H = 92, L = 30, R = 20, total = lastDay * 24;
  const X = (round) => L + ((W - L - R) * Math.max(0, round + 6)) / total;
  let svg = "";
  for (let d = 1; d <= lastDay; d++) {
    const x = X(roundAt(d, 0));
    svg += `<line x1="${x}" x2="${x}" y1="14" y2="${H - 18}" stroke="#e3ecf4"/><text x="${x + 3}" y="${H - 4}" font-size="11" fill="#5f7d95">D${d}</text>`;
  }
  svg += `<line x1="${L}" x2="${W - R}" y1="46" y2="46" stroke="#c7dcee" stroke-width="2"/>`;
  t.events.forEach((e, i) => {
    const c = Charts.SERIES[CATS[e.category] ?? 0];
    svg += `<circle cx="${X(e.round)}" cy="${34 + (i % 3) * 9}" r="5" fill="${c}" stroke="#fff" stroke-width="2"><title>${esc(Desk.time(e.round))}: ${esc(e.text)}</title></circle>`;
  });
  t.scripts.filter((s) => s.status !== "cancelled").forEach((s) => {
    const x = X(s.at_round);
    svg += `<path d="M${x},58 l6,7 l-6,7 l-6,-7 z" fill="#fff" stroke="#6a4ce2" stroke-width="2"><title>Scripted: ${esc(s.title)} (${esc(s.status)}) at ${esc(Desk.time(s.at_round))}</title></path>`;
    if (s.check_round) svg += `<line x1="${x}" x2="${X(s.check_round)}" y1="65" y2="65" stroke="#6a4ce2" stroke-dasharray="4 3"><title>Condition checked ${esc(Desk.time(s.check_round))}</title></line>`;
  });
  const now = X(t.round);
  svg += `<line x1="${now}" x2="${now}" y1="8" y2="${H - 18}" stroke="#16324a" stroke-width="2"/><text x="${now + 4}" y="12" font-size="11" fill="#16324a">now</text>`;
  return `<div class="card2"><h3>Key events <span class="muted">(dots: what happened, coloured by kind; hollow diamonds: your scripted events; hover for details)</span></h3>
    <div class="legend">${Object.entries(CATS).map(([k, i]) => `<span><i style="background:${Charts.SERIES[i]}"></i>${k}</span>`).join("")}</div>
    <div class="chart"><svg viewBox="0 0 ${W} ${H}">${svg}</svg></div></div>`;
}

Desk.register("Timeline", async (el) => {
  const [t, agents, kinds, opts] = await Promise.all([Desk.api("/api/timeline"), Desk.api("/api/agents"), Desk.api("/api/overseer/world_event_kinds"), Desk.api("/api/overseer/scripts/options")]);
  const ctx = { agents, kinds };
  const today = dayOf(t.round), lastDay = today + 7;
  picked = picked || today;
  const days = Array.from({ length: lastDay }, (_, i) => i + 1);
  const count = (d) => t.events.filter((e) => dayOf(e.round) === d).length;
  const scripted = (d) => t.scripts.filter((s) => dayOf(s.at_round) === d && s.status !== "cancelled").length;
  const form = `<section class="card2 pane tl-drawer"><div class="pane-head"><h3>Script an event on Day ${picked}</h3><button id="sc-close" class="small" title="Close this panel">Close</button></div>
    <div class="fit-scroll tl-form"><div class="card2"><h3>When</h3>
        <div class="form-row"><input id="sc-title" placeholder="title, e.g. Fish quota" maxlength="120"><select id="sc-hour" title="Hour of the day">${Array.from({ length: 24 }, (_, h) => `<option value="${h}" ${h === 9 ? "selected" : ""}>${String(h).padStart(2, "0")}:00</option>`).join("")}</select></div>
        <div class="form-row"><label title="Run it again every so many hours"><input type="checkbox" id="sc-repeat-on" style="width:auto"> repeat every</label><input id="sc-repeat" type="number" min="1" max="240" value="24" title="Hours"></div>
      </div>
      ${stepForm("main", ctx, "What happens")}<div class="cond-box"><div class="card2"><h3>Condition <span class="muted">(optional)</span></h3>
        <div class="form-row"><label><input type="checkbox" id="cd-on" style="width:auto"> with a condition</label></div>
        <div class="cd-more"><p class="muted">Checked some hours after the event. Example: count "sold" events containing "fish", at least 10, within 48 hours.</p>
        <div class="form-row">
          <select id="cd-metric" title="What is measured">${opts.metrics.map((m) => `<option value="${m}">${{ events: "count of events", sick: "villagers sick", cash_total: "total cash held", treasury: "Treasury", living: "villagers living" }[m] || m}</option>`).join("")}</select></div>
        <div class="form-row"><select id="cd-kind" title="Which events are counted">${EVENT_KINDS.map((k) => `<option>${k}</option>`).join("")}</select><input id="cd-contains" placeholder="text it contains (e.g. fish)" maxlength="40"></div>
        <div class="form-row"><select id="cd-op">${opts.ops.map((o) => `<option>${esc(o)}</option>`).join("")}</select><input id="cd-value" type="number" value="10" title="Target"><input id="cd-hours" type="number" min="1" max="720" value="48" title="Check after this many hours"></div>
      </div></div>
      <div class="cd-more">${stepForm("ok", ctx, "If the condition is met")}${stepForm("fail", ctx, "If it is not met")}</div></div></div>
    <div class="form-row tl-save"><button id="sc-save" class="primary" title="Add this scripted event">Add to the timeline</button><span id="sc-note" class="done"></span></div></section>`;
  const list = `<section class="card2 pane"><div class="pane-head"><h3>Scripted events</h3><span class="muted">${t.scripts.length}</span></div><div class="fit-scroll">
      ${Desk.table(t.scripts, [["When", (s) => esc(Desk.time(s.at_round))], ["Title", (s) => esc(s.title)], ["Action", (s) => esc(LABEL[s.action] || s.action)],
        ["Condition", (s) => (s.condition ? esc(`${s.condition.metric}${s.condition.kind ? " " + s.condition.kind : ""}${s.condition.contains ? " '" + s.condition.contains + "'" : ""} ${s.condition.op} ${s.condition.value}`) : "-")],
        ["Status", (s) => esc(s.status) + (s.result ? ` (${esc(s.result)})` : "")],
        ["", (s) => (["scheduled", "waiting"].includes(s.status) ? `<button data-cancel="${s.id}" title="Cancel this script">cancel</button>` : "")]], null, "Nothing scripted yet. Click a day in the calendar to add an event.")}
    </div></section>`;
  // The strip on top; below it the calendar on the left and, on the right, the scripted events
  // or, while you script one, the form as a drawer in their place. Only the panels scroll.
  const d = t.director || {};
  const mood = d.setting && d.setting !== "off" ? `<p class="muted">Story Director: ${esc(d.setting)} | tension ${d.tension} of 100 | ${d.quiet ? `no news for ${d.quiet} h` : "news this hour"}</p>` : "";
  el.innerHTML = `<div class="tl-page fit-page"><div class="m-head"><h2>Timeline</h2><button id="to-book" title="The run as a book, a chapter for each day">Open the Chronicle</button></div>${mood}${strip(t, lastDay)}<div class="tl-body">
    <section class="card2 pane"><div class="pane-head"><h3>Calendar</h3><span class="muted">click a day to script an event on it</span></div>
    <div class="calendar fit-scroll">${days.map((d) => `<button class="day-cell${formOpen && d === picked ? " on" : ""}${d < today ? " past" : ""}${d === today ? " today" : ""}" data-day="${d}" title="Day ${d}: ${count(d)} key events, ${scripted(d)} scripted">
      <b>Day ${d}</b><span>${count(d)} events</span><span>${scripted(d)} scripted</span></button>`).join("")}</div></section>
    ${formOpen ? form : list}</div></div>`;
  el.querySelector("#to-book").onclick = () => Desk.show("Chronicle");
  el.querySelectorAll("[data-day]").forEach((b) => (b.onclick = () => { picked = Number(b.dataset.day); formOpen = true; Desk.show("Timeline"); }));
  el.querySelectorAll("[data-cancel]").forEach((b) => (b.onclick = async () => { await Desk.post(`/api/overseer/scripts/${b.dataset.cancel}/cancel`); Desk.show("Timeline"); }));
  if (!formOpen) return;
  el.querySelector("#sc-close").onclick = () => { formOpen = false; Desk.show("Timeline"); };
  ["main", "ok", "fail"].forEach((p) => bindStep(el, p, ctx));
  el.querySelector("#sc-save").onclick = async () => {
    const note = el.querySelector("#sc-note");
    const main = readStep(el, "main");
    if (!main) { note.textContent = "choose what happens"; return; }
    const body = { title: el.querySelector("#sc-title").value, at_round: roundAt(picked, Number(el.querySelector("#sc-hour").value)), action: main.action, params: main.params,
      repeat_hours: el.querySelector("#sc-repeat-on").checked ? Number(el.querySelector("#sc-repeat").value) : null };
    if (el.querySelector("#cd-on").checked) {
      body.condition = { metric: el.querySelector("#cd-metric").value, kind: el.querySelector("#cd-kind").value, contains: el.querySelector("#cd-contains").value, op: el.querySelector("#cd-op").value, value: Number(el.querySelector("#cd-value").value) };
      body.check_hours = Number(el.querySelector("#cd-hours").value);
      body.on_success = readStep(el, "ok");
      body.on_failure = readStep(el, "fail");
    }
    try { await Desk.post("/api/overseer/scripts", body); note.textContent = "added"; Desk.show("Timeline"); }
    catch (err) { note.textContent = String(err.detail || "refused"); note.style.color = "var(--warn)"; }
  };
});
})();
