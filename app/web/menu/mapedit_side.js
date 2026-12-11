// The map editor's right-hand panel (plan 18): three tabs and the checks. Terrain picks the
// brush (land, sea, lake, road) and its size. Entities places the 17 buildings and houses, and
// edits the selected one. Map holds the size, the pier and the walking speed. The panel is
// rendered from the editor's state and bound once, by delegation, so redrawing it is cheap.
"use strict";
(() => {
  const { esc } = window.Editor, T = window.MapTools;
  const BRUSHES = [["#", "Land", "L", "#5f8f4a"], ["~", "Sea", "S", "#0f3a57"], ["w", "Lake", "K", "#2f7fae"], [".", "Road", "R", "#a8987a"]];

  function terrain(st) {
    return `<div class="swatches">${BRUSHES.map(([t, name, key, colour]) => `<button class="swatch ${st.tool === t ? "on" : ""}" data-tool="${t}" ${st.ed.builtin ? "disabled" : ""}>
        <i style="background:${colour}"></i><b>${name}</b><small>${key}</small></button>`).join("")}</div>
      <label class="brush">Brush size <input id="me-size" type="range" min="1" max="9" value="${st.size}"><b id="me-size-n">${st.size}</b></label>
      <p class="muted small">Paint with the left button; [ and ] change the size. When the map is played, each door gets a path to the nearest road.</p>`;
  }

  function selected(st) {
    const r = st.sel && T.rects(st.ed).find((x) => x.id === st.sel);
    if (!r) return "";
    const off = st.ed.builtin ? "disabled" : "";
    const num = (f, v, max, lock = false) => `<label>${f}<input data-i="${f}" type="number" min="0" max="${max}" value="${v}" ${off} ${lock ? "disabled" : ""}></label>`;
    return `<div class="sel-box"><h4>${esc(r.label)}</h4><div class="grid4">${num("x", r.x, st.ed.width)}${num("y", r.y, st.ed.height)}
      ${num("w", r.w, 20, r.house)}${num("h", r.h, 20, r.house)}</div>
      ${st.ed.builtin ? "" : `<button class="danger" data-remove="${r.id}">Remove ${r.house ? "this house" : "from the map"}</button>`}
      <p class="muted small">Drag to move${r.house ? "" : "; drag the corner to resize"}. The orange mark is the door.</p></div>`;
  }

  function entities(st) {
    const off = st.ed.builtin ? "disabled" : "", placed = st.kinds.filter((k) => st.ed.places[k.key]).length;
    return `<button class="swatch wide ${st.tool === "select" ? "on" : ""}" data-tool="select"><b>Select and move</b><small>V</small></button>
      <p class="muted small">Click any building on the map to pick it up, then drag it. Drag its corner to resize it.</p>
      ${selected(st)}
      <div class="section-head"><h3>Buildings</h3><span class="muted">${placed} of ${st.kinds.length} placed</span></div>
      <ul class="kinds">${st.kinds.map((k) => { const there = !!st.ed.places[k.key];
        return `<li class="${st.tool === `place:${k.key}` ? "on" : ""}" title="${esc(k.blurb)}"><span><b>${esc(T.words(k.key))}</b><small>${k.w} x ${k.h}${k.key === "port" ? ", on the coast" : ""}${k.optional ? ", optional" : ""}</small></span>
          ${there ? `<button data-find="${k.key}">Find</button>` : `<button class="primary" data-place="${k.key}" ${off}>Place</button>`}</li>`; }).join("")}</ul>
      <div class="section-head"><h3>Houses</h3><span class="muted">${st.ed.homes.length}</span></div>
      <button class="swatch wide ${st.tool === "house" ? "on" : ""}" data-tool="house" ${off}><b>Add houses</b><small>H</small></button>
      <p class="muted small">A house holds up to 4 agents. Click on land to add one; Delete removes the selected building.</p>`;
  }

  function mapTab(st) {
    const ed = st.ed, off = ed.builtin ? "disabled" : "";
    return `<div class="grid2s"><label>Width<input id="me-w" type="number" min="16" max="200" value="${ed.width}" ${off}></label>
        <label>Height<input id="me-h" type="number" min="16" max="200" value="${ed.height}" ${off}></label></div>
      ${ed.builtin ? "" : '<button id="me-resize">Resize map</button><p class="muted small">Growing adds sea on the right and bottom; shrinking crops them.</p>'}
      <label>Harbour pier points<select id="me-pier" ${off}>${["down", "left", "right"].map((d) => `<option ${d === ed.pier_dir ? "selected" : ""}>${d}</option>`).join("")}</select></label>
      <p class="muted small">Set for you when you place the Harbour.</p>
      <label title="Tiles an agent walks in a minute">Walking speed (tiles a minute)<input id="me-speed" type="number" min="1" max="8" value="${ed.tiles_per_minute}" ${off}></label>`;
  }

  const body = (st) => ({ terrain, entities, map: mapTab })[st.tab](st);

  function checks(st) {
    if (st.problems == null) return '<p class="muted small">Checking...</p>';
    if (!st.problems.length) return '<p class="ok-line">Ready to play</p>';
    return `<ul class="problems">${st.problems.map((p) => `<li data-go="${esc(p.place || "")}" data-need="${esc(p.need || "")}">
      <b>${esc(p.place ? T.words(p.place) : p.need ? "To do" : "Map")}</b> ${esc(p.text)}</li>`).join("")}</ul>`;
  }

  function draw(st) {
    st.el.querySelectorAll("[data-tab]").forEach((b) => b.classList.toggle("on", b.dataset.tab === st.tab));
    st.el.querySelector("#me-tab").innerHTML = body(st);
    st.el.querySelector("#me-checks").innerHTML = `<div class="section-head"><h3>Checks</h3><span class="muted">${st.problems?.length || ""}</span></div>${checks(st)}`;
  }

  // One set of listeners on the panel; the controls inside it are redrawn freely.
  function bind(aside, st, hooks) {
    aside.addEventListener("click", (e) => {
      const t = (sel) => e.target.closest(sel);
      if (t("[data-tab]")) { hooks.tab(t("[data-tab]").dataset.tab); return; }
      if (t("[data-tool]") && !t("[data-tool]").disabled) { hooks.tool(t("[data-tool]").dataset.tool); return; }
      if (t("[data-place]")) { hooks.tool(`place:${t("[data-place]").dataset.place}`); return; }
      if (t("[data-find]")) { hooks.find(t("[data-find]").dataset.find); return; }
      if (t("[data-remove]")) { T.remember(st.ed); T.remove(st.ed, t("[data-remove]").dataset.remove); st.sel = null; hooks.changed(); return; }
      if (t("[data-need]") && t("[data-need]").dataset.need) { st.tab = "entities"; hooks.tool(t("[data-need]").dataset.need === "home" ? "house" : `place:${t("[data-need]").dataset.need}`); return; }
      if (t("[data-go]") && t("[data-go]").dataset.go) { hooks.find(t("[data-go]").dataset.go); return; }
      if (t("#me-resize")) {
        const v = (id) => Math.max(16, Math.min(200, Number(aside.querySelector(id).value)));
        T.remember(st.ed);
        const why = T.resize(st.ed, v("#me-w"), v("#me-h"));
        if (why) { st.ed.undo.pop(); hooks.note(why); return; }
        window.MapEditInput.fit(st); hooks.changed();
      }
    });
    aside.addEventListener("input", (e) => {
      if (e.target.id === "me-size") hooks.size(Number(e.target.value));
    });
    aside.addEventListener("change", (e) => {
      const ed = st.ed, id = e.target.id;
      if (id === "me-pier") { ed.pier_dir = e.target.value; hooks.changed(); }
      if (id === "me-speed") { ed.tiles_per_minute = Number(e.target.value); hooks.changed(); }
      if (e.target.dataset.i) {
        const r = T.rects(ed).find((x) => x.id === st.sel), v = (f) => Number(aside.querySelector(`[data-i="${f}"]`).value);
        T.remember(ed); T.place(ed, r.id, v("x"), v("y"), v("w"), v("h")); hooks.changed();
      }
    });
  }

  window.MapEditSide = { draw, bind };
})();
