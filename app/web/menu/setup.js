// The New simulation screen (plan 16, restyled): the world on the left (map tiles, a preview and
// the luck seed); on the right the name, the agents and every setting from the settings
// catalogue, in folding groups with a search box. Changed settings are marked, each with an
// undo; the Start bar stays at the bottom of the window.
"use strict";
(() => {
  const COLOURS = { "~": "#0f3a57", s: "#cdbf8f", '"': "#5f8f4a", ".": "#a8987a", P: "#9a958c", ",": "#7fae66",
    F: "#a8934a", w: "#2f7fae", W: "#7a5f3d", "#": "#8a7068", D: "#5a4038", T: "#3f6f32" };
  const esc = (s) => Menu.esc(s);

  function drawPreview(canvas, map, size = 560, labels = true) {
    const scale = Math.max(1, Math.floor(size / Math.max(map.width, map.height)));
    canvas.width = map.width * scale; canvas.height = map.height * scale;
    const ctx = canvas.getContext("2d");
    map.grid.forEach((row, y) => [...row].forEach((ch, x) => {
      ctx.fillStyle = COLOURS[ch] || COLOURS['"']; ctx.fillRect(x * scale, y * scale, scale, scale);
    }));
    ctx.font = `${Math.max(9, scale * 3)}px Segoe UI, sans-serif`;
    for (const p of map.places) {
      ctx.fillStyle = p.kind === "home" ? "#e9e2d2" : "#0d1f2b";
      ctx.fillRect(p.x * scale, p.y * scale, p.w * scale, p.h * scale);
      if (labels && p.kind !== "home") {
        ctx.fillStyle = "#fff"; ctx.fillText(p.name.replace(/^the /, "").replace(/ \(the cafe\)/, ""), p.x * scale, p.y * scale - 2);
      }
    }
  }

  function field(s, value = s.value) {
    const id = `set-${s.key}`;
    if (s.kind === "number") return `<input id="${id}" data-key="${s.key}" type="number" step="any" value="${value}">`;
    if (s.kind === "switch") return `<input id="${id}" data-key="${s.key}" type="checkbox" ${value ? "checked" : ""}>`;
    if (s.kind === "text") return `<input id="${id}" data-key="${s.key}" type="text" value="${esc(value)}">`;
    if (s.kind === "fields") {
      return `<div class="sub-fields" data-key="${s.key}">${Object.entries(value).map(([k, v]) =>
        `<label>${esc(k.replace(/_/g, " "))} ${typeof v === "boolean"
          ? `<input data-sub="${k}" type="checkbox" ${v ? "checked" : ""}>`
          : `<input data-sub="${k}" type="${typeof v === "number" ? "number" : "text"}" step="any" value="${esc(v)}">`}</label>`).join("")}</div>`;
    }
    return `<textarea id="${id}" data-key="${s.key}" rows="4" spellcheck="false">${esc(JSON.stringify(value, null, 1))}</textarea>`;
  }

  // The value a setting's control holds now (a table is JSON text, so it can fail to parse).
  function valueOf(root, s) {
    const box = root.querySelector(`[data-key="${s.key}"]`);
    if (s.kind === "number") return Number(box.value);
    if (s.kind === "switch") return box.checked;
    if (s.kind === "text") return box.value;
    if (s.kind === "fields") {
      return Object.fromEntries([...box.querySelectorAll("[data-sub]")].map((i) => [i.dataset.sub,
        i.type === "checkbox" ? i.checked : i.type === "number" ? Number(i.value) : i.value]));
    }
    return JSON.parse(box.value);
  }
  const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);

  function read(root, catalogue) { // only the settings you changed are sent
    return Object.fromEntries(catalogue.map((s) => [s.key, valueOf(root, s)]).filter(([k, v]) =>
      !same(v, catalogue.find((s) => s.key === k).factory)));
  }

  const row = (s, i) => `<div style="--i:${Math.min(i, 12)}" class="setting${s.kind === "table" || s.kind === "fields" ? " block" : ""}" data-row="${s.key}">
    <div class="lbl"><b>${esc(s.label)}${s.live ? "" : " *"}</b><small>${esc(s.help)}</small></div>
    <div class="control">${field(s)}</div>
    <button class="undo linkish" data-undo="${s.key}" title="Back to the factory value">&#8634;</button></div>`;

  // Mark changed and broken settings, count them per group and in the Start bar.
  function mark(el, setup) {
    let total = 0, bad = 0;
    const per = {};
    for (const s of setup.settings) {
      const r = el.querySelector(`[data-row="${s.key}"]`);
      let changed = false, broken = false;
      try { changed = !same(valueOf(el, s), s.factory); } catch { broken = true; }
      r.classList.toggle("changed", changed || broken);
      r.classList.toggle("bad", broken);
      if (changed || broken) { total += 1; per[s.group] = (per[s.group] || 0) + 1; }
      bad += broken;
    }
    el.querySelectorAll("[data-group]").forEach((g) => (g.querySelector(".n-changed").textContent = per[g.dataset.group] ? `${per[g.dataset.group]} changed` : ""));
    el.querySelector("#changes").textContent = bad ? `${bad} setting${bad === 1 ? " is" : "s are"} not valid JSON`
      : total ? `${total} setting${total === 1 ? "" : "s"} changed from the defaults` : "Every setting at its default";
  }

  // Open or close a group of settings with a slide (none if you asked for less motion).
  const STILL = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
  function slide(group) {
    const body = group.querySelector(".group-body");
    if (STILL || !body.animate) { group.open = !group.open; return; }
    body.getAnimations().forEach((a) => a.cancel());
    if (group.open) {
      group.classList.remove("opening");
      group.classList.add("closing"); // the + turns back at once
      body.animate([{ height: `${body.scrollHeight}px`, opacity: 1 }, { height: "0px", opacity: 0 }],
        { duration: 220, easing: "ease-in" }).onfinish = () => { group.open = false; group.classList.remove("closing"); };
    } else {
      // One group open at a time, so the list stays short; then bring the opened one into view.
      group.parentElement.querySelectorAll(".group[open]").forEach((g) => g !== group && slide(g));
      group.open = true;
      group.classList.add("opening"); // the rows fade in one after another (menu.css)
      body.animate([{ height: "0px", opacity: 0 }, { height: `${body.scrollHeight}px`, opacity: 1 }],
        { duration: 320, easing: "cubic-bezier(0.2, 0.7, 0.2, 1)" })
        .onfinish = () => group.scrollIntoView({ block: "nearest", behavior: "smooth" });
    }
  }

  // ``making``: the screen makes a scenario with a goal instead of starting a world (scenarios.js).
  async function show(el, back, making = null) {
    el.innerHTML = `<div class="menu-panel wide skeleton" aria-busy="true"><div class="sk sk-title"></div><div class="setup">
      <section class="card2 preview"><div class="sk" style="height:46px"></div><div class="sk" style="flex:1;margin-top:12px"></div></section>
      <section class="card2 options">${'<div class="sk sk-row" style="height:34px;margin:8px 0"></div>'.repeat(10)}</section></div></div>`;
    const [setup, rounds] = await Promise.all([Menu.api("/api/sims/setup"), Menu.api("/api/overseer/round_mode")]);
    // The starting government has its own section (setup_gov.js), not rows among the rules.
    const offices = setup.settings.find((s) => s.key === "STARTING_OFFICES")?.factory || {};
    const gov = { offices, mayor: offices.mayor, treasurer: offices.treasurer };
    SetupLaws.setCatalogue(setup.government);
    setup.settings = setup.settings.filter((s) => ![...SetupGov.KEYS, ...SetupLaws.KEYS, "TURN_MODE", "TURN_LANES"].includes(s.key));
    const groups = [...new Set(setup.settings.map((s) => s.group))];
    let map = setup.maps.some((m) => m.key === "lemnos") ? "lemnos" : setup.maps[0].key;
    const split = (label) => { const m = label.match(/^(.*?)\s*\((.*)\)$/); return m ? [m[1], m[2]] : [label, ""]; };
    el.innerHTML = `<div class="menu-panel wide"><div class="page-head"><h2>${making ? "New scenario" : "New simulation"}</h2></div>
      <div class="setup"><section class="card2 preview">
        <div class="section-head"><h3>World</h3></div>
        <div class="map-picks">${setup.maps.map((m) => { const [name, about] = split(m.label);
          return `<button class="map-pick" data-map="${m.key}"><b>${esc(name)}</b><small>${esc(about)}</small></button>`; }).join("")}</div>
        <div class="map-box"><canvas id="preview" class="sk"></canvas></div>
        <div class="seed-row"><label for="seed">Luck seed</label><input id="seed" type="number" value="${Math.floor(Math.random() * 100000)}">
          <button id="dice" title="Pick another seed">&#9861;</button><small>Chance only: weather, the boat, wear, world events. The same seed repeats them.</small></div></section>
      <section class="card2 options">
        <div class="section-head"><h3>Name</h3></div><input id="sim-name" class="name-input" type="text" maxlength="40" value="${making ? "My scenario" : "My world"}">
        ${making ? Scenarios.form(making.measures) : ""}
        <div class="section-head"><h3>Agents <span id="n-agents"></span></h3><span><button class="linkish" id="all">All</button><button class="linkish" id="none">None</button></span></div>
        <div class="roster">${setup.roster.map((v) => `<label class="agent-chip" title="${esc(v.role)}"><input type="checkbox" data-villager="${v.slug}" checked><i style="background:${esc(v.colour)}"></i>${esc(v.name)}</label>`).join("")}</div>
        <div class="section-head"><h3>Round mode</h3><span class="muted">can change later on the AI page</span></div>
        ${RoundMode.html(rounds, "turns")}
        ${SetupGov.html()}${SetupLaws.html()}
        <div class="section-head"><h3>Rules</h3><span class="muted">* sets day one only</span></div>
        <input id="find" class="find" type="search" placeholder="Find a setting, e.g. wage or sleep">
        ${groups.map((g) => `<details class="group" data-group="${esc(g)}"><summary><span>${esc(g)}</span><span class="n-changed"></span></summary>
          <div class="group-body">${setup.settings.filter((s) => s.group === g).map(row).join("")}</div></details>`).join("")}
      </section></div>
      <div class="action-bar"><span class="grow" id="changes"></span><span class="error" id="err"></span>
        <button id="reset" title="Put every setting back to its default">Reset all</button>
        <button class="start primary" id="start" title="${making ? "Keep it among the scenarios" : "Create the simulation and open it, paused"}">${making ? "Save scenario" : "Start simulation"}</button>
        <button class="back" id="back">Back</button></div></div>`;
    const preview = async () => {
      el.querySelectorAll("[data-map]").forEach((b) => b.classList.toggle("on", b.dataset.map === map));
      const canvas = el.querySelector("#preview");
      canvas.classList.add("sk");
      const data = await Menu.api(`/api/sims/maps/${map}`);
      SetupLaws.setPlaces(data.places.filter((p) => p.kind !== "home").map((p) => p.key));
      drawPreview(canvas, data);
      canvas.classList.remove("sk");
    };
    const agents = () => {
      const all = el.querySelectorAll("[data-villager]"), on = el.querySelectorAll("[data-villager]:checked");
      el.querySelector("#n-agents").textContent = `${on.length} of ${all.length}`;
      SetupGov.sync(el, setup.roster, gov);
    };
    el.querySelectorAll("[data-map]").forEach((b) => (b.onclick = () => { map = b.dataset.map; preview(); }));
    el.querySelector("#dice").onclick = () => (el.querySelector("#seed").value = Math.floor(Math.random() * 100000));
    el.querySelector("#all").onclick = () => { el.querySelectorAll("[data-villager]").forEach((i) => (i.checked = true)); agents(); };
    el.querySelector("#none").onclick = () => { el.querySelectorAll("[data-villager]").forEach((i) => (i.checked = false)); agents(); };
    el.querySelector(".roster").onchange = agents;
    el.querySelector(".options").addEventListener("input", (e) => { if (e.target.closest(".setting")) mark(el, setup); });
    el.querySelector(".options").addEventListener("change", (e) => { if (e.target.closest(".setting")) mark(el, setup); });
    el.querySelectorAll("[data-undo]").forEach((b) => (b.onclick = () => {
      const s = setup.settings.find((x) => x.key === b.dataset.undo);
      el.querySelector(`[data-row="${s.key}"] .control`).innerHTML = field(s, s.factory);
      mark(el, setup);
    }));
    el.querySelector("#find").oninput = (e) => {
      const q = e.target.value.trim().toLowerCase();
      el.querySelectorAll("[data-group]").forEach((g) => {
        let hits = 0;
        g.querySelectorAll("[data-row]").forEach((r) => { const hit = !q || r.textContent.toLowerCase().includes(q); r.hidden = !hit; hits += hit; });
        g.hidden = !hits;
        if (q) g.open = hits > 0;
      });
    };
    el.querySelectorAll(".group > summary").forEach((sm) => (sm.onclick = (e) => { e.preventDefault(); slide(sm.parentElement); }));
    el.querySelector("#back").onclick = back;
    el.querySelector("#reset").onclick = () => show(el, back, making);
    el.querySelector("#start").onclick = () => {
      const err = el.querySelector("#err");
      let body;
      try {
        const villagers = [...el.querySelectorAll("[data-villager]:checked")].map((i) => i.dataset.villager);
        if (!villagers.length) throw new Error("choose at least one agent");
        body = { name: el.querySelector("#sim-name").value, map, seed: Number(el.querySelector("#seed").value),
          values: { ...read(el, setup.settings), ...SetupGov.read(el, gov), ...SetupLaws.read(el), TURN_MODE: RoundMode.read(el), TURN_LANES: RoundMode.lanes(el, rounds) }, villagers };
      } catch (e) { err.textContent = `Check the settings: ${e.message || e}`; return; } // e.g. a table that is not valid JSON
      el.querySelector("#start").disabled = true; // one click makes one simulation
      if (making) {
        Scenarios.save(el, body).then(making.done).catch((e) => { err.textContent = Scenarios.say(e); el.querySelector("#start").disabled = false; });
        return;
      }
      Menu.launch(() => Menu.post("/api/sims", body), `Building ${body.name}`);
    };
    RoundMode.bind(el, rounds);
    agents();
    SetupLaws.bind(el);
    mark(el, setup);
    preview();
  }

  window.Setup = { show, drawPreview };
})();
