// The map editor's pointer and keys (plan 18): paint with the brush, select and drag
// buildings (the corner resizes them), add houses, zoom with the wheel, pan with the right
// button or Space held, and the keyboard shortcuts. One key listener serves whichever map
// editor is open.
"use strict";
(() => {
  const T = window.MapTools;
  const PAINT = new Set(["#", "~", "w", "."]);
  const KEYS = { v: "select", l: "#", s: "~", k: "w", r: ".", h: "house" };
  let cur = null; // { st, hooks, space }

  function fit(st) {
    const c = st.el.querySelector("#me-canvas");
    if (!c || !c.width) return;
    const s = Math.max(1, Math.min(c.width / st.ed.width, c.height / st.ed.height) * 0.95);
    st.view = { s, ox: (c.width - st.ed.width * s) / 2, oy: (c.height - st.ed.height * s) / 2 };
  }

  function bind(st, hooks) {
    cur = { st, hooks, space: false };
    const box = st.el.querySelector(".map-canvas"), canvas = st.el.querySelector("#me-canvas");
    const dpr = window.devicePixelRatio || 1;
    const size = () => {
      canvas.width = Math.max(1, box.clientWidth * dpr); canvas.height = Math.max(1, box.clientHeight * dpr);
      if (!st.view) fit(st);
      hooks.render();
    };
    new ResizeObserver(size).observe(box);
    const tile = (e) => {
      const r = canvas.getBoundingClientRect(), px = (e.clientX - r.left) * dpr, py = (e.clientY - r.top) * dpr;
      return [Math.floor((px - st.view.ox) / st.view.s), Math.floor((py - st.view.oy) / st.view.s), px, py];
    };
    let drag = null;
    canvas.oncontextmenu = (e) => e.preventDefault();
    canvas.onpointerdown = (e) => {
      canvas.setPointerCapture(e.pointerId);
      const [x, y, px, py] = tile(e), ed = st.ed;
      if (e.button === 2 || e.button === 1 || cur.space) { drag = { pan: true, px, py, ox: st.view.ox, oy: st.view.oy }; return; }
      if (PAINT.has(st.tool) && !ed.builtin) {
        T.remember(ed);
        drag = { paint: st.tool, last: [x, y], changed: T.paint(ed, x, y, st.tool, st.size) };
        hooks.render(); return;
      }
      const r = T.hit(ed, x, y);
      if (st.tool === "house" && !ed.builtin && !r) { T.remember(ed); st.sel = T.addHome(ed, x, y); hooks.changed(); return; }
      st.sel = r ? r.id : null;
      if (r && !ed.builtin) drag = { id: r.id, grip: T.grip(r, x, y), dx: x - r.x, dy: y - r.y, r, before: JSON.stringify([ed.places, ed.homes]) };
      if (r && !ed.builtin) T.remember(ed);
      hooks.render(); hooks.inspect();
    };
    canvas.onpointermove = (e) => {
      const [x, y, px, py] = tile(e);
      st.cursor = PAINT.has(st.tool) && !st.ed.builtin ? { x, y, size: st.size } : null;
      if (drag?.pan) { st.view.ox = drag.ox + px - drag.px; st.view.oy = drag.oy + py - drag.py; }
      else if (drag?.paint) { T.stroke(st.ed, drag.last, [x, y], drag.paint, st.size); drag.last = [x, y]; drag.changed = true; }
      else if (drag?.id) {
        const r = drag.r;
        if (drag.grip) T.place(st.ed, r.id, r.x, r.y, x - r.x + 1, y - r.y + 1);
        else T.place(st.ed, r.id, x - drag.dx, y - drag.dy, r.w, r.h);
      }
      hooks.render();
    };
    canvas.onpointerup = () => {
      if (drag?.paint && drag.changed) hooks.changed();
      else if (drag?.paint) st.ed.undo.pop(); // a click on tiles that were already that kind
      if (drag?.id) {
        if (JSON.stringify([st.ed.places, st.ed.homes]) !== drag.before) hooks.changed();
        else st.ed.undo.pop();
      }
      drag = null;
    };
    canvas.onpointerleave = () => { st.cursor = null; hooks.render(); };
    canvas.onwheel = (e) => {
      e.preventDefault();
      const [, , px, py] = tile(e), k = e.deltaY < 0 ? 1.15 : 1 / 1.15, s = Math.max(1, Math.min(48, st.view.s * k));
      st.view.ox = px - ((px - st.view.ox) * s) / st.view.s; st.view.oy = py - ((py - st.view.oy) * s) / st.view.s; st.view.s = s;
      hooks.render();
    };
  }

  window.addEventListener("keydown", (e) => {
    if (!cur || !cur.st.alive || !document.body.contains(cur.st.el.querySelector("#me-canvas"))) return;
    if (["INPUT", "SELECT", "TEXTAREA"].includes(e.target.tagName)) return;
    const { st, hooks } = cur, ed = st.ed, k = e.key.toLowerCase();
    if (e.key === " ") { cur.space = true; e.preventDefault(); return; }
    if ((e.ctrlKey || e.metaKey) && (k === "z" || k === "y")) {
      e.preventDefault();
      if (k === "z" && !e.shiftKey ? T.undo(ed) : T.redo(ed)) hooks.changed();
      return;
    }
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    if (KEYS[k] && !(ed.builtin && k !== "v")) { st.tool = KEYS[k]; st.el.querySelectorAll("[data-tool]").forEach((b) => b.classList.toggle("on", b.dataset.tool === st.tool)); return; }
    if (e.key === "[" || e.key === "]") {
      st.size = Math.max(1, Math.min(9, st.size + (e.key === "]" ? 1 : -1)));
      const r = st.el.querySelector("#me-size"); if (r) { r.value = st.size; st.el.querySelector("#me-size-n").textContent = st.size; }
      return;
    }
    if (!st.sel || ed.builtin) return;
    const r = T.rects(ed).find((x) => x.id === st.sel);
    const step = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key];
    if (step && r) { e.preventDefault(); T.remember(ed); T.place(ed, r.id, r.x + step[0], r.y + step[1], r.w, r.h); hooks.changed(); }
    if ((e.key === "Delete" || e.key === "Backspace") && r?.house) { T.remember(ed); T.removeHome(ed, r.id); st.sel = null; hooks.changed(); }
  });
  window.addEventListener("keyup", (e) => { if (e.key === " " && cur) cur.space = false; });

  window.MapEditInput = { bind, fit };
})();
