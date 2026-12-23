// The map editor screen (plan 18). Across the top: the map you are editing (pick another to
// open it), its name, whether it can be played yet, and New map, Duplicate, Delete, Save and
// Back. Below: the map, as large as the window allows, and on the right the Terrain, Entities
// and Map tabs with the checks. The page is drawn once per map; after that only the canvas,
// the panel and the status line change, so nothing flashes.
"use strict";
(() => {
  const { call, esc } = window.Editor, T = window.MapTools, Side = window.MapEditSide;
  let st = null; // { el, back, maps, kinds, ed, tool, size, tab, sel, view, problems, dirty, ... }

  const options = () => {
    const opt = (m) => `<option value="${esc(m.key)}" ${m.key === st.ed.key ? "selected" : ""}>${esc(m.label)}${m.playable ? "" : " (draft)"}</option>`;
    const mine = st.maps.filter((m) => !m.builtin);
    return `${mine.length ? `<optgroup label="Yours">${mine.map(opt).join("")}</optgroup>` : ""}<optgroup label="Built-in (read-only)">${st.maps.filter((m) => m.builtin).map(opt).join("")}</optgroup>`;
  };

  function status() {
    const p = st.problems, s = st.el.querySelector("#me-status");
    if (!s) return;
    s.className = `state ${p == null ? "wait" : p.length ? "error" : "ok"}`;
    s.textContent = st.ed.builtin ? "Built-in, read-only" : p == null ? "Checking..." : p.length ? `Draft: ${p.length} to fix` : "Ready to play";
  }

  function draw(message = "") {
    const ed = st.ed, off = ed.builtin;
    st.el.innerHTML = `<div class="menu-panel wide editor map-editor">
      <div class="me-top"><h2>Map editor</h2>
        <select id="me-open" title="Open another map">${options()}</select>
        <input id="me-label" class="me-name" value="${esc(ed.label)}" maxlength="60" ${off ? "disabled" : ""} title="The map's name">
        <span id="me-status" class="state"></span><span class="grow" id="me-note">${esc(message)}</span>
        <button id="me-new">New map</button><button id="me-share" title="Save this map as a file to give to someone">Share</button><button id="me-copy" class="${off ? "primary" : ""}">Duplicate</button>
        ${off ? "" : '<button class="danger" id="me-delete">Delete</button><button class="primary" id="me-save">Save</button>'}
        <button class="back" id="back">Back</button></div>
      ${off ? '<p class="menu-hint">A built-in map is read-only. Press <b>Duplicate</b> to make your own copy to change, or <b>New map</b> to start from empty sea.</p>' : ""}
      <div class="me-main"><div class="map-canvas"><canvas id="me-canvas"></canvas>
          <div class="me-float"><button id="me-undo" title="Undo (Ctrl+Z)">&#8630;</button><button id="me-redo" title="Redo (Ctrl+Y)">&#8631;</button><button id="me-fit" title="Fit the map in view">Fit</button></div>
          <div class="me-hint">Wheel: zoom &middot; Right-drag or Space-drag: pan &middot; Esc: stop placing &middot; Delete: remove the selected building</div></div>
        <aside class="me-side"><div class="me-tabs"><button data-tab="terrain">Terrain</button><button data-tab="entities">Entities</button><button data-tab="map">Map</button></div>
          <div class="me-tab scroll" id="me-tab"></div><div class="me-checks scroll" id="me-checks"></div></aside></div>
      <div class="me-dialog hidden" id="me-dialog"><div class="card2"><h3>New map</h3><p class="muted small">It starts as open sea. Paint land on the Terrain tab, then place the buildings on the Entities tab.</p>
        <label>Name<input id="nm-name" value="My map" maxlength="60"></label>
        <div class="grid2s"><label>Width<input id="nm-w" type="number" min="16" max="200" value="96"></label><label>Height<input id="nm-h" type="number" min="16" max="200" value="72"></label></div>
        <div class="settings-save"><button id="nm-cancel" class="back">Cancel</button><button id="nm-make" class="primary">Create</button></div></div></div></div>`;
    Side.draw(st); status();
    Side.bind(st.el.querySelector(".me-side"), st, hooks);
    window.MapEditInput.bind(st, hooks);
    bindTop();
  }

  const note = (t) => { const n = st.el.querySelector("#me-note"); if (n) n.textContent = t; };
  const hooks = {
    note,
    render() {
      const c = st.el.querySelector("#me-canvas");
      if (c && st.view) T.draw(c.getContext("2d"), st.ed, st.view, st.sel, st.cursor, new Set((st.problems || []).map((p) => p.place)));
    },
    side() { Side.draw(st); },
    changed() { // after any edit: unsaved, redraw the canvas and panel, check again on a pause
      st.dirty = true; note("Unsaved changes");
      hooks.render(); Side.draw(st);
      clearTimeout(st.timer); st.timer = setTimeout(check, 450);
    },
    tool(t) {
      st.tool = t;
      if (["#", "~", "w", "."].includes(t)) { st.tab = "terrain"; st.brush = t; }
      else st.tab = "entities";
      st.cursor = null; Side.draw(st); hooks.render();
    },
    tab(name) { // each tab has its own way of working: brushes, or picking up buildings
      if (name === "entities" && ["#", "~", "w", "."].includes(st.tool)) hooks.tool("select");
      else if (name === "terrain" && !st.ed.builtin && !["#", "~", "w", "."].includes(st.tool)) hooks.tool(st.brush || "#");
      st.tab = name; Side.draw(st);
    },
    size(n) { st.size = Math.max(1, Math.min(9, n)); const r = st.el.querySelector("#me-size"); if (r) { r.value = st.size; st.el.querySelector("#me-size-n").textContent = st.size; } },
    find(id) { // select a building and bring it to the middle of the view
      const r = T.rects(st.ed).find((x) => x.id === id), c = st.el.querySelector("#me-canvas");
      if (!r || !st.view) return;
      st.sel = id; st.tool = "select"; st.tab = "entities";
      st.view.ox = c.width / 2 - (r.x + r.w / 2) * st.view.s; st.view.oy = c.height / 2 - (r.y + r.h / 2) * st.view.s;
      hooks.render(); Side.draw(st);
    },
  };

  async function check() {
    try { st.problems = await call("/api/editor/maps/check", "POST", T.data(st.ed)); }
    catch (e) { st.problems = [{ place: null, text: e.message }]; }
    if (st.alive) { hooks.render(); Side.draw(st); status(); }
  }

  // Leaving or switching with unsaved changes asks first, in a popup.
  async function mayLeave() {
    if (!st.dirty) return true;
    if (!(await Confirm.leave("your changes to this map"))) return false;
    st.dirty = false;
    return true;
  }

  function bindTop() {
    const q = (s) => st.el.querySelector(s), ed = st.ed;
    q("#me-open").onchange = async (e) => { const to = e.target.value; e.target.value = ed.key; if (await mayLeave()) open(to); };
    q("#me-label").oninput = (e) => { ed.label = e.target.value; st.dirty = true; note("Unsaved changes"); };
    q("#me-undo").onclick = () => T.undo(ed) && hooks.changed();
    q("#me-redo").onclick = () => T.redo(ed) && hooks.changed();
    q("#me-fit").onclick = () => { window.MapEditInput.fit(st); st.moved = true; hooks.render(); };
    q("#back").onclick = async () => { if (await mayLeave()) { st.alive = false; st.back(); } };
    q("#me-share").onclick = async () => { try { const out = await Share.file("map", ed.key, ed.label); q("#me-note").textContent = out.saved ? `Saved ${out.saved}` : out.detail || ""; } catch (err) { q("#me-note").textContent = err.message; } };
    q("#me-copy").onclick = async () => (await mayLeave()) && made(call(`/api/editor/maps/${ed.key}/copy`, "POST", { name: `${ed.label} (copy)` }));
    q("#me-new").onclick = async () => { if (await mayLeave()) q("#me-dialog").classList.remove("hidden"); };
    q("#nm-cancel").onclick = () => q("#me-dialog").classList.add("hidden");
    q("#nm-make").onclick = () => made(call("/api/editor/maps", "POST", { name: q("#nm-name").value || "My map", width: Number(q("#nm-w").value), height: Number(q("#nm-h").value) }), "terrain");
    q("#me-save")?.addEventListener("click", async () => {
      try {
        await call(`/api/editor/maps/${ed.key}`, "PUT", T.data(ed));
        st.dirty = false;
        st.maps = await call("/api/editor/maps");
        q("#me-open").innerHTML = options();
        note(st.problems?.length ? "Saved as a draft. Fix the checks to play it." : "Saved. It is ready to play.");
      } catch (e) { note(`Not saved: ${e.message}`); }
    });
    q("#me-delete")?.addEventListener("click", async (e) => {
      if (!(await Confirm.ask({ title: `Delete ${ed.label}?`, text: "This map is removed from your library for good. Simulations that already use it keep their own copy.", yes: "Delete", danger: true }))) return;
      await call(`/api/editor/maps/${ed.key}`, "DELETE");
      st.maps = await call("/api/editor/maps"); st.dirty = false;
      open((st.maps.find((m) => !m.builtin) || st.maps[0]).key, `Deleted ${ed.label}`);
    });
  }

  async function made(request, tab = null) {
    try {
      const map = await request;
      st.maps = await call("/api/editor/maps");
      await open(map.key, `Made ${map.label}`, tab);
    } catch (e) { note(e.message); }
  }

  async function open(key, message = "", tab = null) {
    const data = await call(`/api/editor/maps/${key}`);
    const fresh = !Object.keys(data.places).length;
    Object.assign(st, { ed: T.open(data), sel: null, problems: null, dirty: false, cursor: null, view: null,
      moved: false, startClose: fresh,
      tool: data.builtin ? "select" : fresh ? "#" : "select", tab: tab || (fresh ? "terrain" : "entities") });
    draw(message);
    check();
  }

  async function show(el, back) {
    el.innerHTML = `<div class="menu-panel wide editor map-editor skeleton" aria-busy="true"><div class="sk sk-title"></div>
      <div class="me-main"><div class="sk" style="height:100%"></div><div class="sk" style="height:100%"></div></div></div>`;
    const [maps, kinds] = await Promise.all([call("/api/editor/maps"), call("/api/editor/places")]);
    st = { el, back, maps, kinds, size: 3, alive: true };
    open((maps.find((m) => m.key === "lemnos") || maps[0]).key); // always opens on Lemnos
  }

  window.MapEdit = { show };
})();
