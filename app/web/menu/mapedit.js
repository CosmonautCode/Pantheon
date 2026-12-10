// The map editor screen (plan 18): the maps on the left; a toolbar, the map and an inspector
// in the middle; Save, Duplicate, Delete and Back at the bottom. Paint land, sea, lakes and
// roads; select a building to drag it (its corner resizes it); add or remove houses. The checks
// run on the server as you work and list what would stop the map being played.
"use strict";
(() => {
  const { call, esc } = window.Editor, T = window.MapTools;
  const TOOLS = [["select", "Select", "v", "Click a building to select it; drag to move it; drag its corner to resize it"],
    ["#", "Land", "l", "Paint land"], ["~", "Sea", "s", "Paint sea"], ["w", "Lake", "k", "Paint fresh water"],
    [".", "Road", "r", "Paint roads"], ["house", "House", "h", "Click on land to add a house"]];
  let st = null; // the open editor: { el, back, maps, ed, tool, size, sel, view, problems, dirty, ... }

  const list = () => {
    const row = (m) => `<button class="ed-item ${m.key === st.ed?.key ? "on" : ""}" data-pick="${esc(m.key)}"><span>${esc(m.label)}</span>
      <small>${m.width}x${m.height}</small>${m.builtin ? '<small title="Built-in: read-only">&#128274;</small>' : ""}</button>`;
    const mine = st.maps.filter((m) => !m.builtin), base = st.maps.filter((m) => m.builtin);
    return `<div class="section-head"><h3>Yours</h3><span class="muted">${mine.length}</span></div>${mine.map(row).join("") || '<p class="muted small">None yet. Duplicate a built-in map to start.</p>'}
      <div class="section-head"><h3>Built-in</h3></div>${base.map(row).join("")}`;
  };

  function inspector() {
    const ed = st.ed, off = ed.builtin ? "disabled" : "", r = st.sel && T.rects(ed).find((x) => x.id === st.sel);
    const num = (f, v, min, max, dis = "") => `<label>${f}<input data-i="${f}" type="number" min="${min}" max="${max}" value="${v}" ${off} ${dis}></label>`;
    const body = r ? `<h4>${esc(r.label)}</h4><div class="grid4">${num("x", r.x, 0, ed.width)}${num("y", r.y, 1, ed.height)}
        ${num("w", r.w, 1, 20, r.house ? "disabled" : "")}${num("h", r.h, 1, 20, r.house ? "disabled" : "")}</div>
        ${r.house && !ed.builtin ? '<button id="me-unhouse" class="danger">Remove house</button>' : ""}<p class="muted small">The orange mark is its door.</p>`
      : `<h4>Map</h4><label>Name<input id="me-label" value="${esc(ed.label)}" maxlength="60" ${off}></label>
        <div class="grid2s"><label>Width<input id="me-w" type="number" min="16" max="200" value="${ed.width}" ${off}></label>
        <label>Height<input id="me-h" type="number" min="16" max="200" value="${ed.height}" ${off}></label></div>
        ${ed.builtin ? "" : '<button id="me-resize">Resize map</button>'}
        <label>Pier points<select id="me-pier" ${off}>${["down", "left", "up", "right"].map((d) => `<option ${d === ed.pier_dir ? "selected" : ""}>${d}</option>`).join("")}</select></label>
        <label title="Tiles a villager walks in a minute">Walking speed<input id="me-speed" type="number" min="1" max="8" value="${ed.tiles_per_minute}" ${off}></label>`;
    const probs = st.problems == null ? '<p class="muted small">Checking...</p>' : st.problems.length
      ? `<ul class="problems">${st.problems.map((p) => `<li data-go="${esc(p.place || "")}"><b>${esc(p.place ? T.words(p.place) : "Map")}</b> ${esc(p.text)}</li>`).join("")}</ul>`
      : '<p class="ok-line">Ready to play</p>';
    return `${body}<div class="section-head"><h3>Checks</h3></div>${probs}`;
  }

  function draw(note = "") {
    const ed = st.ed;
    st.el.innerHTML = `<div class="menu-panel wide editor"><div class="page-head"><h2>Map editor</h2><span class="count">${esc(ed.label)}</span></div>
      <div class="ed-layout"><aside class="card2 ed-list scroll"><button class="primary ed-new" id="me-new">+ New map</button>${list()}</aside>
      <section class="card2 map-work">
        ${ed.builtin ? '<p class="menu-hint">A built-in map is read-only. Press <b>Duplicate</b> to make your own copy to change.</p>' : ""}
        <div class="map-tools">${TOOLS.map(([k, label, key, tip]) => `<button data-tool="${k}" class="${st.tool === k ? "on" : ""}" title="${tip} (${key.toUpperCase()})" ${ed.builtin && k !== "select" ? "disabled" : ""}>${label}</button>`).join("")}
          <label class="brush">Brush <input id="me-size" type="range" min="1" max="9" value="${st.size}"><b id="me-size-n">${st.size}</b></label>
          <button id="me-undo" title="Undo (Ctrl+Z)">&#8630;</button><button id="me-redo" title="Redo (Ctrl+Y)">&#8631;</button>
          <button id="me-fit" title="Fit the map in view">Fit</button></div>
        <div class="map-stage"><div class="map-canvas"><canvas id="me-canvas"></canvas></div><aside class="map-inspect scroll" id="me-inspect">${inspector()}</aside></div>
        <p class="muted small map-help">Wheel: zoom. Right-drag or Space-drag: pan. [ and ]: brush size. Arrows: nudge. Delete: remove a house.</p></section></div>
      <div class="action-bar"><span class="grow" id="me-note">${esc(note)}</span>
        ${ed.builtin ? "" : '<button class="danger" id="me-delete">Delete</button>'}
        <button id="me-copy" class="${ed.builtin ? "primary" : ""}">Duplicate</button>
        ${ed.builtin ? "" : '<button class="primary" id="me-save">Save</button>'}
        <button class="back" id="back">Back</button></div></div>`;
    bindPage();
    window.MapEditInput.bind(st, { render, changed, inspect });
  }

  const note = (t) => { const n = st.el.querySelector("#me-note"); if (n) n.textContent = t; };
  function render() {
    const c = st.el.querySelector("#me-canvas");
    if (c && st.view) T.draw(c.getContext("2d"), st.ed, st.view, st.sel, st.cursor, new Set((st.problems || []).map((p) => p.place)));
  }
  function inspect() { st.el.querySelector("#me-inspect").innerHTML = inspector(); bindInspector(); }

  // After any edit: mark unsaved, redraw, and check again once you pause.
  function changed() {
    st.dirty = true; note("Unsaved changes");
    render(); inspect();
    clearTimeout(st.timer);
    st.timer = setTimeout(check, 500);
  }
  async function check() {
    try { st.problems = await call("/api/editor/maps/check", "POST", T.data(st.ed)); }
    catch (e) { st.problems = [{ place: null, text: e.message }]; }
    if (st.alive) { render(); inspect(); }
  }

  function bindInspector() {
    const q = (s) => st.el.querySelector(s), ed = st.ed;
    st.el.querySelectorAll("[data-i]").forEach((i) => (i.onchange = () => {
      const r = T.rects(ed).find((x) => x.id === st.sel), v = (f) => Number(q(`[data-i="${f}"]`).value);
      T.remember(ed); T.place(ed, r.id, v("x"), v("y"), v("w"), v("h")); changed();
    }));
    q("#me-unhouse")?.addEventListener("click", () => { T.remember(ed); T.removeHome(ed, st.sel); st.sel = null; changed(); });
    q("#me-label")?.addEventListener("input", (e) => { ed.label = e.target.value; st.dirty = true; note("Unsaved changes"); });
    q("#me-pier")?.addEventListener("change", (e) => { ed.pier_dir = e.target.value; changed(); });
    q("#me-speed")?.addEventListener("change", (e) => { ed.tiles_per_minute = Number(e.target.value); changed(); });
    q("#me-resize")?.addEventListener("click", () => {
      T.remember(ed);
      const why = T.resize(ed, Math.max(16, Math.min(200, Number(q("#me-w").value))), Math.max(16, Math.min(200, Number(q("#me-h").value))));
      if (why) { ed.undo.pop(); note(why); return; }
      changed(); window.MapEditInput.fit(st); render();
    });
    st.el.querySelectorAll("[data-go]").forEach((li) => (li.onclick = () => {
      const r = T.rects(ed).find((x) => x.id === li.dataset.go);
      if (!r) return;
      st.sel = r.id; st.tool = "select";
      const c = st.el.querySelector("#me-canvas");
      st.view.ox = c.width / 2 - (r.x + r.w / 2) * st.view.s; st.view.oy = c.height / 2 - (r.y + r.h / 2) * st.view.s;
      render(); inspect();
    }));
  }

  // Leaving or switching with unsaved changes takes a second click.
  function mayLeave() {
    if (!st.dirty || st.warned) return true;
    st.warned = true; note("Unsaved changes: click again to discard them, or Save first");
    return false;
  }

  function bindPage() {
    const q = (s) => st.el.querySelector(s), ed = st.ed;
    bindInspector();
    st.el.querySelectorAll("[data-pick]").forEach((b) => (b.onclick = () => mayLeave() && open(b.dataset.pick)));
    st.el.querySelectorAll("[data-tool]").forEach((b) => (b.onclick = () => { st.tool = b.dataset.tool; draw(); }));
    q("#me-size").oninput = (e) => { st.size = Number(e.target.value); q("#me-size-n").textContent = st.size; };
    q("#me-undo").onclick = () => T.undo(ed) && changed();
    q("#me-redo").onclick = () => T.redo(ed) && changed();
    q("#me-fit").onclick = () => { window.MapEditInput.fit(st); render(); };
    q("#back").onclick = () => { if (mayLeave()) { st.alive = false; st.back(); } };
    q("#me-new").onclick = () => mayLeave() && copy("halden", "New map");
    q("#me-copy").onclick = () => mayLeave() && copy(ed.key, `${ed.label} (copy)`);
    q("#me-save")?.addEventListener("click", async () => {
      try {
        await call(`/api/editor/maps/${ed.key}`, "PUT", T.data(ed));
        st.dirty = false; st.warned = false;
        st.maps = await call("/api/editor/maps");
        q(".ed-list").innerHTML = `<button class="primary ed-new" id="me-new">+ New map</button>${list()}`;
        bindPage();
        note(st.problems?.length ? `Saved. ${st.problems.length} problem(s) left: it cannot be played until they are fixed.` : "Saved");
      } catch (e) { note(`Not saved: ${e.message}`); }
    });
    q("#me-delete")?.addEventListener("click", async (e) => {
      if (!e.target.classList.contains("armed")) { e.target.classList.add("armed"); e.target.textContent = "Delete for good?"; return; }
      await call(`/api/editor/maps/${ed.key}`, "DELETE");
      st.maps = await call("/api/editor/maps"); st.dirty = false;
      open((st.maps.find((m) => !m.builtin) || st.maps[0]).key, `Deleted ${ed.label}`);
    });
  }

  async function copy(key, name) {
    try {
      const made = await call(`/api/editor/maps/${key}/copy`, "POST", { name });
      st.maps = await call("/api/editor/maps");
      open(made.key, `Made ${made.label}`);
    } catch (e) { note(e.message); }
  }

  async function open(key, message = "") {
    const data = await call(`/api/editor/maps/${key}`);
    Object.assign(st, { ed: T.open(data), sel: null, problems: null, dirty: false, warned: false, cursor: null,
      tool: data.builtin ? "select" : st.tool, view: null });
    draw(message);
    check();
  }

  async function show(el, back) {
    el.innerHTML = `<div class="menu-panel wide skeleton" aria-busy="true"><div class="sk sk-title"></div><div class="ed-layout">
      <div class="card2">${'<div class="sk sk-line"></div>'.repeat(6)}</div><div class="card2"><div class="sk" style="height:100%"></div></div></div></div>`;
    st = { el, back, maps: await call("/api/editor/maps"), tool: "select", size: 3, alive: true };
    open((st.maps.find((m) => !m.builtin) || st.maps.find((m) => m.key === "lemnos") || st.maps[0]).key);
  }

  window.MapEdit = { show };
})();
