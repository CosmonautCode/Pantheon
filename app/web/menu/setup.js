// The New simulation screen (plan 16): a map preview on the left; on the right the name and
// every setting, generated from the settings catalogue, grouped and collapsible.
"use strict";
(() => {
  const COLOURS = { "~": "#2b6896", s: "#e8d9a6", '"': "#8fbf6a", ".": "#cdb88f", P: "#c9c2b5", ",": "#a6d18a",
    F: "#c9b25a", w: "#4f9fd1", W: "#9c7a4d", "#": "#a1887f", D: "#6d4c41", T: "#4f8a3c" };

  function drawPreview(canvas, map) {
    const scale = Math.max(2, Math.floor(560 / Math.max(map.width, map.height)));
    canvas.width = map.width * scale; canvas.height = map.height * scale;
    const ctx = canvas.getContext("2d");
    map.grid.forEach((row, y) => [...row].forEach((ch, x) => {
      ctx.fillStyle = COLOURS[ch] || COLOURS['"']; ctx.fillRect(x * scale, y * scale, scale, scale);
    }));
    ctx.font = `${Math.max(9, scale * 3)}px Segoe UI, sans-serif`;
    for (const p of map.places) {
      ctx.fillStyle = p.kind === "home" ? "#f1ece0" : "#16324a";
      ctx.fillRect(p.x * scale, p.y * scale, p.w * scale, p.h * scale);
      if (p.kind !== "home") {
        ctx.fillStyle = "#fff"; ctx.fillText(p.name.replace(/^the /, "").replace(/ \(the cafe\)/, ""), p.x * scale, p.y * scale - 2);
      }
    }
  }

  function field(s) {
    const id = `set-${s.key}`, title = Menu.esc(s.help);
    if (s.kind === "number") return `<input id="${id}" data-key="${s.key}" type="number" step="any" value="${s.value}" title="${title}">`;
    if (s.kind === "switch") return `<input id="${id}" data-key="${s.key}" type="checkbox" ${s.value ? "checked" : ""} title="${title}">`;
    if (s.kind === "text") return `<input id="${id}" data-key="${s.key}" type="text" value="${Menu.esc(s.value)}" title="${title}">`;
    if (s.kind === "fields") {
      return `<div class="sub" data-key="${s.key}" data-kind="fields">${Object.entries(s.value).map(([k, v]) =>
        `<label title="${title}">${Menu.esc(k.replace(/_/g, " "))} ${typeof v === "boolean"
          ? `<input data-sub="${k}" type="checkbox" ${v ? "checked" : ""}>`
          : `<input data-sub="${k}" type="${typeof v === "number" ? "number" : "text"}" step="any" value="${Menu.esc(v)}">`}</label>`).join("")}</div>`;
    }
    return `<textarea id="${id}" data-key="${s.key}" data-kind="table" rows="4" title="${title}">${Menu.esc(JSON.stringify(s.value, null, 1))}</textarea>`;
  }

  function read(root, catalogue) {
    const values = {};
    for (const s of catalogue) {
      const box = root.querySelector(`[data-key="${s.key}"]`);
      let v;
      if (s.kind === "number") v = Number(box.value);
      else if (s.kind === "switch") v = box.checked;
      else if (s.kind === "text") v = box.value;
      else if (s.kind === "fields") {
        v = Object.fromEntries([...box.querySelectorAll("[data-sub]")].map((i) => [i.dataset.sub,
          i.type === "checkbox" ? i.checked : i.type === "number" ? Number(i.value) : i.value]));
      } else v = JSON.parse(box.value);  // a table: JSON
      if (JSON.stringify(v) !== JSON.stringify(s.factory)) values[s.key] = v;  // send only changes
    }
    return values;
  }

  async function show(el, back) {
    el.innerHTML = `<div class="skeleton" aria-busy="true"><div class="sk sk-title"></div><div class="setup">
      <div class="card2 preview"><div class="sk sk-line" style="width:50%"></div><div class="sk" style="height:420px;margin-top:12px"></div></div>
      <div class="card2">${'<div class="sk sk-row"></div>'.repeat(12)}</div></div></div>`;
    const setup = await Menu.api("/api/sims/setup");
    const groups = [...new Set(setup.settings.map((s) => s.group))];
    el.innerHTML = `<button class="back" id="back">&larr; Back</button><h2>New simulation</h2>
      <div class="setup"><div class="preview card2">
        <label>Map <select id="map">${setup.maps.map((m) => `<option value="${m.key}" ${m.key === "lemnos" ? "selected" : ""}>${Menu.esc(m.label)}</option>`).join("")}</select></label>
        <label title="The same seed gives the same weather and buildings">Seed <input id="seed" type="number" value="${Math.floor(Math.random() * 100000)}" style="width:110px"></label>
        <canvas id="preview" class="sk" style="min-height:320px"></canvas></div>
      <div class="card2"><div class="field"><span>Name</span><input id="sim-name" type="text" maxlength="40" value="My island" style="width:240px"></div>
        <details open><summary>Villagers</summary><div class="roster">${setup.roster.map((v) =>
          `<label title="${Menu.esc(v.role)}"><input type="checkbox" data-villager="${v.slug}" checked> ${Menu.esc(v.name)}</label>`).join("")}</div></details>
        ${groups.map((g) => `<details><summary>${Menu.esc(g)}</summary>${setup.settings.filter((s) => s.group === g).map((s) =>
          `<div class="field" title="${Menu.esc(s.help)}"><span>${Menu.esc(s.label)}${s.live ? "" : " *"}</span>${field(s)}</div>`).join("")}</details>`).join("")}
        <p class="muted">* sets day one only; the rest can also be changed while the simulation runs.</p>
        <p><button id="reset" title="Put every setting back to its factory value">Reset all</button>
          <button class="start primary" id="start" title="Create the simulation and open it, paused">Start</button> <span class="error" id="err"></span></p></div></div>`;
    const preview = async () => {
      const canvas = el.querySelector("#preview");
      canvas.classList.add("sk");
      drawPreview(canvas, await Menu.api(`/api/sims/maps/${el.querySelector("#map").value}`));
      canvas.classList.remove("sk");
      canvas.style.minHeight = "";
    };
    el.querySelector("#map").onchange = preview;
    el.querySelector("#back").onclick = back;
    el.querySelector("#reset").onclick = () => show(el, back);
    el.querySelector("#start").onclick = () => {
      const err = el.querySelector("#err");
      let body;
      try {
        const villagers = [...el.querySelectorAll("[data-villager]:checked")].map((i) => i.dataset.villager);
        if (!villagers.length) throw new Error("choose at least one villager");
        body = { name: el.querySelector("#sim-name").value, map: el.querySelector("#map").value,
          seed: Number(el.querySelector("#seed").value), values: read(el, setup.settings), villagers };
      } catch (e) { err.textContent = `Check the settings: ${e.message || e}`; return; }  // e.g. a table that is not valid JSON
      el.querySelector("#start").disabled = true;  // one click makes one simulation
      Menu.launch(() => Menu.post("/api/sims", body), `Building ${body.name}`);
    };
    preview();
  }

  window.Setup = { show, drawPreview };
})();
