// The map editor's pointer and keys (plan 18): paint with the brush, place a building (a green
// or red outline shows whether it fits), select and drag buildings (the corner resizes them),
// zoom with the wheel, pan with the right button or Space held, and the shortcuts. One key
// listener serves whichever map editor is open. Nothing here redraws the page, only the canvas.
"use strict";
(() => {
  const T = window.MapTools;
  const PAINT = new Set(["#", "~", "w", "."]);
  const KEYS = { v: "select", l: "#", s: "~", k: "w", r: ".", h: "house" };
  let cur = null; // { st, hooks, space }

  // Show the whole map. A new, empty map starts closer in instead (about 48 tiles across), so
  // you can start painting at once rather than zooming into a small square of sea.
  function fit(st, close = false) {
    const c = st.el.querySelector("#me-canvas");
    if (!c || c.width < 50 || c.height < 50) return;
    let s = Math.max(1, Math.min(c.width / st.ed.width, c.height / st.ed.height) * 0.94);
    if (close) s = Math.max(s, Math.min(32, c.width / 48));
    st.view = { s, ox: c.width / 2 - (st.ed.width / 2) * s, oy: c.height / 2 - (st.ed.height / 2) * s };
  }

  // The building a placing tool would put down at tile (x, y), centred on the pointer.
  function ghost(st, x, y) {
    const kind = st.tool === "house" ? { w: 3, h: 2 } : st.kinds.find((k) => `place:${k.key}` === st.tool);
    if (!kind) return null;
    const g = { x: x - Math.floor(kind.w / 2), y: y - Math.floor(kind.h / 2), w: kind.w, h: kind.h };
    g.why = T.canPlace(st.ed, g.x, g.y, g.w, g.h);
    if (st.tool === "place:port") { // the pier it would get, drawn dotted
      g.pier = T.pierFor(st.ed, g.x, g.y, g.w, g.h);
      if (!g.why && !g.pier) g.why = "The Harbour must stand on the coast, with its door near open sea";
    }
    g.ok = !g.why;
    return g;
  }

  function bind(st, hooks) {
    cur = { st, hooks, space: false };
    const box = st.el.querySelector(".map-canvas"), canvas = st.el.querySelector("#me-canvas");
    const dpr = window.devicePixelRatio || 1;
    new ResizeObserver(() => {
      canvas.width = Math.max(1, box.clientWidth * dpr); canvas.height = Math.max(1, box.clientHeight * dpr);
      if (!st.view || !st.moved) fit(st, st.startClose); // refit until you zoom or pan yourself
      hooks.render();
    }).observe(box);
    const tile = (e) => {
      const r = canvas.getBoundingClientRect(), px = (e.clientX - r.left) * dpr, py = (e.clientY - r.top) * dpr;
      return [Math.floor((px - st.view.ox) / st.view.s), Math.floor((py - st.view.oy) / st.view.s), px, py];
    };
    let drag = null, queued = false;
    // At most one redraw per screen frame, however fast the pointer moves.
    const frame = () => {
      if (queued) return;
      queued = true;
      requestAnimationFrame(() => { queued = false; hooks.render(); });
    };
    canvas.oncontextmenu = (e) => e.preventDefault();
    canvas.onpointerdown = (e) => {
      if (!st.view) return;
      canvas.setPointerCapture(e.pointerId);
      const [x, y, px, py] = tile(e), ed = st.ed;
      if (e.button === 2 || e.button === 1 || cur.space) { st.moved = true; drag = { pan: true, px, py, ox: st.view.ox, oy: st.view.oy }; return; }
      if (ed.builtin && st.tool !== "select") return;
      if (PAINT.has(st.tool)) {
        T.remember(ed);
        drag = { paint: st.tool, last: [x, y], changed: T.paint(ed, x, y, st.tool, st.size) };
        hooks.render(); return;
      }
      // A building already on the map is picked up, whatever the Entities tool: drag to move it.
      const under = st.tool !== "select" && T.hit(ed, x, y);
      if (under && !ed.builtin) {
        if (st.tool !== "house") hooks.tool("select");
        st.sel = under.id; T.remember(ed);
        drag = { id: under.id, grip: T.grip(under, x, y), dx: x - under.x, dy: y - under.y, r: under, before: JSON.stringify([ed.places, ed.homes]) };
        canvas.style.cursor = "grabbing";
        hooks.render(); hooks.side(); return;
      }
      const g = ghost(st, x, y);
      if (g) {
        if (!g.ok) { hooks.note(g.why); return; }
        T.remember(ed);
        if (st.tool === "house") st.sel = T.addHome(ed, g.x, g.y);
        else {
          const key = st.tool.slice(6);
          st.sel = T.addPlace(ed, key, g.x, g.y, g.w, g.h);
          if (key === "port") ed.pier_dir = T.pierFor(ed, g.x, g.y, g.w, g.h);
          hooks.tool("select"); // one of each named building: back to moving things
        }
        hooks.changed(); return;
      }
      const r = T.hit(ed, x, y);
      st.sel = r ? r.id : null;
      if (r && !ed.builtin) {
        T.remember(ed); drag = { id: r.id, grip: T.grip(r, x, y), dx: x - r.x, dy: y - r.y, r, before: JSON.stringify([ed.places, ed.homes]) };
        canvas.style.cursor = drag.grip ? "nwse-resize" : "grabbing";
      }
      hooks.render(); hooks.side();
    };
    canvas.onpointermove = (e) => {
      if (!st.view) return;
      const [x, y, px, py] = tile(e);
      const over = !PAINT.has(st.tool) && !st.ed.builtin && !drag && T.hit(st.ed, x, y);
      const g = !st.ed.builtin && !over && ghost(st, x, y);
      st.cursor = g ? { ghost: g } : PAINT.has(st.tool) && !st.ed.builtin ? { x, y, size: st.size } : null;
      if (!drag) canvas.style.cursor = over ? (st.tool === "select" && T.grip(over, x, y) ? "nwse-resize" : "grab") : PAINT.has(st.tool) ? "crosshair" : "default";
      if (drag?.pan) { st.view.ox = drag.ox + px - drag.px; st.view.oy = drag.oy + py - drag.py; }
      else if (drag?.paint) {
        // Every point the browser saw since the last event, so a fast stroke has no gaps.
        for (const ev of e.getCoalescedEvents?.() || [e]) {
          const [cx, cy] = tile(ev);
          if (cx === drag.last[0] && cy === drag.last[1]) continue;
          T.stroke(st.ed, drag.last, [cx, cy], drag.paint, st.size);
          drag.last = [cx, cy]; drag.changed = true;
        }
      }
      else if (drag?.id) {
        const r = drag.r;
        if (drag.grip) T.place(st.ed, r.id, r.x, r.y, x - r.x + 1, y - r.y + 1);
        else T.place(st.ed, r.id, x - drag.dx, y - drag.dy, r.w, r.h);
      }
      frame();
    };
    canvas.onpointerup = () => {
      if (drag?.paint) { if (drag.changed) hooks.changed(); else st.ed.undo.pop(); } // a click that changed nothing
      if (drag?.id) { if (JSON.stringify([st.ed.places, st.ed.homes]) !== drag.before) hooks.changed(); else st.ed.undo.pop(); }
      drag = null;
      canvas.style.cursor = "default";
    };
    canvas.onpointerleave = () => { st.cursor = null; frame(); };
    canvas.onwheel = (e) => {
      e.preventDefault();
      if (!st.view) return;
      st.moved = true;
      const [, , px, py] = tile(e), k = e.deltaY < 0 ? 1.15 : 1 / 1.15, s = Math.max(1, Math.min(48, st.view.s * k));
      st.view.ox = px - ((px - st.view.ox) * s) / st.view.s; st.view.oy = py - ((py - st.view.oy) * s) / st.view.s; st.view.s = s;
      frame();
    };
  }

  window.addEventListener("keydown", (e) => {
    if (!cur || !cur.st.alive || !document.body.contains(cur.st.el.querySelector("#me-canvas"))) return;
    if (["INPUT", "SELECT", "TEXTAREA"].includes(e.target.tagName)) {
      if (e.key === "Escape") { e.preventDefault(); e.target.blur(); }  // the next Esc acts on the editor
      return;
    }
    const { st, hooks } = cur, ed = st.ed, k = e.key.toLowerCase();
    if (e.key === " ") { cur.space = true; e.preventDefault(); return; }
    if ((e.ctrlKey || e.metaKey) && (k === "z" || k === "y")) {
      e.preventDefault();
      if (k === "z" && !e.shiftKey ? T.undo(ed) : T.redo(ed)) hooks.changed();
      return;
    }
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    // Esc: first back to the select tool, then back one layer (Back asks about unsaved changes).
    if (e.key === "Escape") {
      e.preventDefault();  // handled here: the menu's own Esc (menu.js) must not go back again
      if (e.repeat) return;
      if (st.tool !== "select") hooks.tool("select");
      else st.el.querySelector("#back")?.click();
      return;
    }
    if (KEYS[k] && !(ed.builtin && k !== "v")) { hooks.tool(KEYS[k]); return; }
    if (e.key === "[" || e.key === "]") { hooks.size(st.size + (e.key === "]" ? 1 : -1)); return; }
    if (!st.sel || ed.builtin) return;
    const r = T.rects(ed).find((x) => x.id === st.sel);
    const step = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key];
    if (step && r) { e.preventDefault(); T.remember(ed); T.place(ed, r.id, r.x + step[0], r.y + step[1], r.w, r.h); hooks.changed(); }
    if ((e.key === "Delete" || e.key === "Backspace") && r) { T.remember(ed); T.remove(ed, r.id); st.sel = null; hooks.changed(); }
  });
  window.addEventListener("keyup", (e) => { if (e.key === " " && cur) cur.space = false; });

  window.MapEditInput = { bind, fit };
})();
