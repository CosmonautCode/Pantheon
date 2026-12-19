// The Lab (plan 39, feature 19): ask a question of several worlds. Each side is played a few times,
// every world is a dot, and a difference is only called one when the sides do not overlap.
"use strict";
window.Lab = (() => {
  const { api, post, esc, launch } = Menu;
  const DOT = ["#5ec8e8", "#e0a84c", "#b79af0", "#7fc98a"];
  const STATE = { waiting: "waiting", playing: "playing now", done: "done", stopped: "stopped", failed: "failed" };
  const say = (e) => (e && e.detail ? (Array.isArray(e.detail) ? e.detail.map((d) => d.msg).join("; ") : e.detail.message || String(e.detail)) : "That did not work. Try again.");
  const span = (min) => (min < 90 ? `${Math.max(1, Math.round(min))} minutes` : min < 60 * 48 ? `${Math.round(min / 60)} hours` : `${Math.round(min / 1440)} days`);
  let timer = null, open = null;

  // One figure: a line per side, a dot per world, on one scale.
  function strip(row, labels) {
    const all = row.sides.flat();
    if (!all.length) return "";
    const low = Math.min(...all), high = Math.max(...all), wide = high - low || 1;
    const x = (v) => (high === low ? 150 : 12 + ((v - low) / wide) * 276);
    const h = row.sides.length * 20 + 6;
    const lines = row.sides.map((side, n) => `<line x1="12" x2="288" y1="${n * 20 + 13}" y2="${n * 20 + 13}"/>${side.map((v) =>
      `<circle cx="${x(v)}" cy="${n * 20 + 13}" r="6" fill="${DOT[n]}"><title>${esc(labels[n])}: ${v}</title></circle>`).join("")}`).join("");
    return `<tr><th title="${esc(row.about)}">${esc(row.name)}</th><td class="num">${low}</td><td><svg class="dots" viewBox="0 0 300 ${h}" role="img" aria-label="${esc(row.name)}: ${row.sides.map((s, n) => `${labels[n]} ${s.join(", ") || "none yet"}`).map(esc).join("; ")}">${lines}</svg></td>
      <td class="num">${high}</td><td class="${row.clear ? "" : "muted"}">${esc(row.text)}</td></tr>`;
  }

  function experiment(x, running) {
    const hours = x.runs.reduce((n, r) => n + r.hours, 0), done = x.runs.reduce((n, r) => n + (r.state === "done" ? r.hours : r.round), 0);
    const left = x.runs.some((r) => r.state !== "done"), mine = running === x.id, s = x.spec;
    const rows = x.rows.map((r) => strip(r, x.labels)).join("");
    return `<details class="card2 lab" data-lab="${esc(x.id)}" ${open === x.id || mine ? "open" : ""}><summary><b>${esc(s.name)}</b>
        <span class="muted">${x.labels.map(esc).join(", ")} | ${s.runs} run${s.runs === 1 ? "" : "s"} each, ${s.days} day${s.days === 1 ? "" : "s"} | ${mine ? "playing" : left ? "not finished" : "finished"}, ${Math.round((100 * done) / hours)}%</span></summary>
      <p class="lab-key">${x.labels.map((l, n) => `<span><i style="background:${DOT[n]}"></i>${esc(l)}</span>`).join("")}</p>
      ${rows ? `<table class="lab-table"><thead><tr><th>Figure</th><th class="num">Lowest</th><th>Each world</th><th class="num">Highest</th><th>What can be said</th></tr></thead><tbody>${rows}</tbody></table>`
        : '<p class="muted">The figures come when the first world is finished.</p>'}
      <ul class="lab-runs">${x.runs.map((r) => `<li>${esc(x.labels[r.arm])}, run ${r.run + 1}: ${STATE[r.state]}${r.state === "done" ? "" : `, hour ${r.round} of ${r.hours}`}${r.error ? `. ${esc(r.error)}` : ""}
        ${r.sim_id && !running ? `<button class="linkish" data-watch="${esc(r.sim_id)}" title="Open this world and look round it">Open</button>` : ""}</li>`).join("")}</ul>
      <div class="scenario-foot"><span class="muted">${esc(x.version)}</span>${mine ? '<button data-stop="1" title="What was played is kept">Stop</button>' : left ? `<button data-go="${esc(x.id)}" ${running ? "disabled" : ""}>Go on</button>` : ""}
        <button class="danger" data-del="${esc(x.id)}">Delete</button></div></details>`;
  }

  const side = (n, presets, government) => `<div class="lab-side" data-side="${n}"><input data-part="label" maxlength="40" value="${esc(presets[government].label)}" aria-label="Name of side ${n + 1}">
    <select data-part="government" aria-label="Government of side ${n + 1}">${Object.entries(presets).map(([k, p]) => `<option value="${k}" ${k === government ? "selected" : ""}>${esc(p.label)}</option>`).join("")}</select>
    <select data-part="map" aria-label="Map of side ${n + 1}"></select>
    <input data-part="model" placeholder="Its own NVIDIA model (optional)" aria-label="Model of side ${n + 1}"></div>`;

  async function show(el, back) {
    clearTimeout(timer);
    const [data, setup] = await Promise.all([api("/api/lab"), api("/api/sims/setup")]);
    const presets = setup.government.presets, pace = data.minutes_per_hour;
    el.innerHTML = `<div class="menu-panel wide lab-page"><div class="page-head"><h2>The Lab</h2><span class="count">${data.running ? "playing" : "idle"}</span></div>
      <p class="error" id="lab-error" role="alert"></p>
      <div class="scroll"><section class="card2"><div class="section-head"><h3>A new question</h3></div>
          <div class="goal-line"><label>Name <input id="lab-name" maxlength="60" value="Democracy or dictatorship"></label>
            <label>Runs of each <input id="lab-runs" type="number" min="1" max="10" value="3"></label><label>Days <input id="lab-days" type="number" min="1" max="14" value="3"></label>
            <label>Luck seed <input id="lab-seed" type="number" min="0" value="7"></label></div>
          ${side(0, presets, "democracy")}${side(1, presets, "dictatorship")}
          <p class="muted" id="lab-cost"></p>
          <div class="scenario-foot"><span class="muted">While the Lab plays, no simulation can be open. Keep Pantheon running: if you close it, the Lab stops and can go on later.</span>
            <button id="lab-bench" title="The same small world for every version of Pantheon: 3 runs of 3 days" ${data.running ? "disabled" : ""}>Benchmark this version</button>
            <button class="primary" id="lab-start" ${data.running ? "disabled" : ""}>Start</button></div></section>
        ${data.experiments.map((x) => experiment(x, data.running)).join("")}</div>
      <div class="panel-foot"><button class="back" id="back">Back</button></div></div>`;
    const $ = (id) => el.querySelector(id), again = () => show(el, back);
    const act = async (work) => { try { await work(); again(); } catch (e) { if (e?.detail?.code === "ai_not_ready") Menu.gate(e.detail.why); else $("#lab-error").textContent = say(e); } };
    el.querySelectorAll('[data-part="map"]').forEach((s) => (s.innerHTML = setup.maps.map((m) => `<option value="${esc(m.key)}" ${m.key === "lemnos" ? "selected" : ""}>${esc(m.label)}</option>`).join("")));
    const num = (id) => Number($(id).value);
    const cost = () => {
      const hours = 2 * num("#lab-runs") * num("#lab-days") * 24;
      $("#lab-cost").textContent = `${2 * num("#lab-runs")} worlds, ${hours} village hours, at most ${(hours * setup.roster.length).toLocaleString()} turns. `
        + (pace ? `At the pace of your last worlds (${pace} minutes an hour) that is about ${span(hours * pace)}.` : "Nothing was played here yet, so the time is not known.");
    };
    ["#lab-runs", "#lab-days"].forEach((id) => ($(id).oninput = cost));
    el.querySelectorAll('[data-part="government"]').forEach((s) => (s.onchange = () => (s.parentElement.querySelector('[data-part="label"]').value = presets[s.value].label)));
    $("#lab-start").onclick = () => act(() => {
      const arms = [...el.querySelectorAll("[data-side]")].map((d) => Object.fromEntries([...d.querySelectorAll("[data-part]")].map((i) => [i.dataset.part, i.value.trim()])));
      return post("/api/lab", { name: $("#lab-name").value, arms, runs: num("#lab-runs"), days: num("#lab-days"), seed: num("#lab-seed") });
    });
    $("#lab-bench").onclick = () => act(() => post("/api/lab/benchmark"));
    $("#back").onclick = () => { clearTimeout(timer); back(); };
    el.querySelectorAll("[data-lab]").forEach((d) => (d.ontoggle = () => { if (d.open) open = d.dataset.lab; else if (open === d.dataset.lab) open = null; }));
    el.querySelectorAll("[data-go]").forEach((b) => (b.onclick = () => act(() => post(`/api/lab/${b.dataset.go}/start`))));
    el.querySelectorAll("[data-stop]").forEach((b) => (b.onclick = () => { b.disabled = true; b.textContent = "Stopping"; act(() => post("/api/lab/stop")); }));
    el.querySelectorAll("[data-watch]").forEach((b) => (b.onclick = () => launch(() => post(`/api/sims/${b.dataset.watch}/open`), "Opening the world")));
    el.querySelectorAll("[data-del]").forEach((b) => (b.onclick = async () => {
      if (await Confirm.ask({ title: "Delete this experiment?", text: "Its worlds and its figures are deleted for good. This cannot be undone.", yes: "Delete", danger: true })) act(() => api(`/api/lab/${b.dataset.del}`, { method: "DELETE" }));
    }));
    cost();
    if (data.running) watch(el, again);
  }

  // While it plays, look again every half minute, unless you are writing in the form.
  function watch(el, again) {
    timer = setTimeout(() => {
      const page = el.querySelector(".lab-page");
      if (!page) return;
      if (page.contains(document.activeElement) && document.activeElement.matches("input, select")) return watch(el, again);
      again();
    }, 30000);
  }
  return { show };
})();
