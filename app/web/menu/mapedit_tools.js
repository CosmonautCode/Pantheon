// The map editor's working parts (plan 18), without any page: the map being edited, painting
// with a round brush, finding the place under the pointer, placing, moving and resizing
// buildings (with the checks a building must pass), resizing the map, undo, and drawing. The tiles live in a one-pixel-per-tile image that is
// scaled up when drawn, so even a 200 x 200 map redraws quickly.
"use strict";
(() => {
  const TILE = { "~": [15, 58, 87], "#": [95, 143, 74], w: [47, 127, 174], ".": [168, 152, 122] };
  const HOUSE = [3, 2];
  const FILL = Object.fromEntries(Object.entries(TILE).map(([k, c]) => [k, `rgb(${c.join(",")})`])); // made once
  const words = (k) => k.replace(/_/g, " ").replace(/^./, (c) => c.toUpperCase());

  // The map as the editor holds it: the mask as a grid of characters, plus a tile image.
  function open(data) {
    const ed = { ...data, places: structuredClone(data.places), homes: structuredClone(data.homes),
      cells: data.rows.map((r) => [...r]), undo: [], redo: [] };
    ed.image = document.createElement("canvas");
    repaint(ed);
    return ed;
  }

  function repaint(ed) {
    ed.image.width = ed.width; ed.image.height = ed.height;
    const ctx = ed.image.getContext("2d"), img = ctx.createImageData(ed.width, ed.height);
    ed.cells.forEach((row, y) => row.forEach((ch, x) => img.data.set([...TILE[ch], 255], (y * ed.width + x) * 4)));
    ctx.putImageData(img, 0, 0);
  }

  function data(ed) {
    const keep = ["key", "label", "width", "height", "places", "homes", "pier_dir", "pier_length", "tiles_per_minute", "based_on"];
    return { ...Object.fromEntries(keep.map((k) => [k, ed[k]])), rows: ed.cells.map((r) => r.join("")) };
  }

  // Undo keeps whole snapshots: a mask of 200 x 200 is small, and it keeps undo simple.
  const snap = (ed) => JSON.stringify({ cells: ed.cells.map((r) => r.join("")), places: ed.places, homes: ed.homes, width: ed.width, height: ed.height });
  function restore(ed, text) {
    const s = JSON.parse(text);
    Object.assign(ed, { places: s.places, homes: s.homes, width: s.width, height: s.height, cells: s.cells.map((r) => [...r]) });
    repaint(ed);
  }
  function remember(ed) { ed.undo.push(snap(ed)); if (ed.undo.length > 80) ed.undo.shift(); ed.redo = []; }
  function undo(ed) { if (!ed.undo.length) return false; ed.redo.push(snap(ed)); restore(ed, ed.undo.pop()); return true; }
  function redo(ed) { if (!ed.redo.length) return false; ed.undo.push(snap(ed)); restore(ed, ed.redo.pop()); return true; }

  // Paint a round brush of ``size`` tiles at (x, y); returns whether anything changed.
  function paint(ed, x, y, ch, size) {
    const r = (size - 1) / 2, ctx = ed.ctx || (ed.ctx = ed.image.getContext("2d"));
    ctx.fillStyle = FILL[ch];
    let changed = false;
    for (let dy = -Math.ceil(r); dy <= Math.ceil(r); dy++) {
      for (let dx = -Math.ceil(r); dx <= Math.ceil(r); dx++) {
        const tx = Math.round(x + dx), ty = Math.round(y + dy);
        if (dx * dx + dy * dy > r * r + 0.5 || tx < 0 || ty < 0 || tx >= ed.width || ty >= ed.height) continue;
        if (ed.cells[ty][tx] === ch) continue;
        ed.cells[ty][tx] = ch; changed = true;
        ctx.fillRect(tx, ty, 1, 1);
      }
    }
    return changed;
  }
  function stroke(ed, from, to, ch, size) { // every tile between two pointer positions
    const n = Math.max(1, Math.abs(to[0] - from[0]), Math.abs(to[1] - from[1]));
    for (let i = 0; i <= n; i++) paint(ed, from[0] + ((to[0] - from[0]) * i) / n, from[1] + ((to[1] - from[1]) * i) / n, ch, size);
  }

  // Every place and house as a rectangle: { id, label, x, y, w, h, house }.
  function rects(ed) {
    const named = Object.entries(ed.places).map(([k, [x, y, w, h]]) => ({ id: k, label: words(k), x, y, w, h, house: false }));
    return named.concat(ed.homes.map(([x, y], i) => ({ id: `home_${i + 1}`, label: `House ${i + 1}`, x, y, w: HOUSE[0], h: HOUSE[1], house: true })));
  }
  const hit = (ed, x, y) => rects(ed).reverse().find((r) => x >= r.x && x < r.x + r.w && y >= r.y && y < r.y + r.h);
  const grip = (r, x, y) => !r.house && x === r.x + r.w - 1 && y === r.y + r.h - 1; // the resize corner

  // Keep a place inside the map, with a row above (door frame) and one below (its door).
  const fit = (ed, x, y, w, h) => [Math.max(0, Math.min(ed.width - w, x)), Math.max(1, Math.min(ed.height - h - 1, y)), w, h];
  function place(ed, id, x, y, w, h) {
    if (id.startsWith("home_")) { const i = Number(id.slice(5)) - 1; [ed.homes[i][0], ed.homes[i][1]] = fit(ed, x, y, ...HOUSE); return; }
    ed.places[id] = fit(ed, x, y, Math.max(1, Math.min(20, w)), Math.max(1, Math.min(20, h)));
  }
  function addHome(ed, x, y) { ed.homes.push(fit(ed, x, y, ...HOUSE).slice(0, 2)); return `home_${ed.homes.length}`; }
  function addPlace(ed, key, x, y, w, h) { ed.places[key] = fit(ed, x, y, w, h); return key; }
  function remove(ed, id) {
    if (id.startsWith("home_")) ed.homes.splice(Number(id.slice(5)) - 1, 1);
    else delete ed.places[id];
  }

  // Why a building cannot go at (x, y), or "" if it can: inside the map, on dry land with its
  // door on land, and not on another building.
  function canPlace(ed, x, y, w, h, ignore = null) {
    if (x < 0 || y < 1 || x + w > ed.width || y + h + 1 > ed.height) return "Too close to the edge of the map";
    for (let ty = y; ty < y + h; ty++) for (let tx = x; tx < x + w; tx++) if ("~w".includes(ed.cells[ty][tx])) return "It must stand on dry land";
    if ("~w".includes(ed.cells[y + h][x + Math.floor(w / 2)])) return "Its door (below the middle) would open onto water";
    const other = rects(ed).find((r) => r.id !== ignore && x < r.x + r.w && r.x < x + w && y < r.y + r.h && r.y < y + h);
    return other ? `It would overlap ${other.label}` : "";
  }

  // Which way the Harbour's pier can point from its door to reach the sea within a pier's
  // length (down, left or right, nearest first), or null if the Harbour is not on the coast.
  // The game lays a pier pointing down a little longer, so that way reaches two tiles further.
  function pierFor(ed, x, y, w, h) {
    const dx = x + Math.floor(w / 2), dy = y + h, reach = ed.pier_length || 6;
    const far = (sx, sy, n) => { for (let i = 1; i <= n; i++) if (ed.cells[dy + sy * i]?.[dx + sx * i] === "~") return i; return Infinity; };
    const found = [["down", far(0, 1, reach + 2)], ["left", far(-1, 0, reach)], ["right", far(1, 0, reach)]]
      .filter(([, d]) => d < Infinity).sort((a, b) => a[1] - b[1]);
    return found.length ? found[0][0] : null;
  }

  // The tiles the game lays the Harbour's pier on (tiles.py, _pier): out from the door, two
  // planks wide. Down it runs pier_length + 3 rows; left, right or up it runs until it is
  // pier_length tiles out over the sea.
  function pierTiles(ed, x, y, w, h, dir) {
    const dx = x + Math.floor(w / 2), dy = y + h, len = ed.pier_length || 6, out = [];
    if (dir === "down") {
      for (let ty = dy; ty < Math.min(ed.height, dy + len + 3); ty++) out.push([dx, ty], [dx + 1, ty]);
      return out;
    }
    const step = { left: [-1, 0], right: [1, 0], up: [0, -1] }[dir];
    if (!step) return out;
    let tx = dx, ty = dy, wet = 0;
    while (tx >= 0 && tx < ed.width - 1 && ty >= 0 && ty < ed.height - 1) {
      wet += ed.cells[ty][tx] === "~";
      if (wet > len) break;
      out.push([tx, ty], [tx + Math.abs(step[1]), ty + Math.abs(step[0])]);
      tx += step[0]; ty += step[1];
    }
    return out;
  }

  // A dotted outline round the pier's tiles.
  function drawPier(ctx, view, tiles, colour) {
    if (!tiles.length) return;
    const { s, ox, oy } = view, xs = tiles.map((t) => t[0]), ys = tiles.map((t) => t[1]);
    const x0 = Math.min(...xs), y0 = Math.min(...ys), x1 = Math.max(...xs) + 1, y1 = Math.max(...ys) + 1;
    ctx.save();
    ctx.fillStyle = "rgba(233,246,251,0.12)"; ctx.fillRect(ox + x0 * s, oy + y0 * s, (x1 - x0) * s, (y1 - y0) * s);
    ctx.setLineDash([Math.max(3, s / 3), Math.max(3, s / 4)]); ctx.strokeStyle = colour; ctx.lineWidth = 2;
    ctx.strokeRect(ox + x0 * s, oy + y0 * s, (x1 - x0) * s, (y1 - y0) * s);
    ctx.restore();
  }

  // Grow (with sea) or crop the map. Refuses a crop that would cut off a place.
  function resize(ed, w, h) {
    const out = rects(ed).find((r) => r.x + r.w > w || r.y + r.h + 1 > h);
    if (out) return `${out.label} would be cut off: move it first`;
    ed.cells = Array.from({ length: h }, (_, y) => Array.from({ length: w }, (_, x) => ed.cells[y]?.[x] ?? "~"));
    ed.width = w; ed.height = h;
    repaint(ed);
    return "";
  }

  // Draw the map at ``view`` ({ s: pixels per tile, ox, oy }), the places, the selection, the
  // brush outline, the Harbour's pier (dotted) and any places named by a problem.
  function draw(ctx, ed, view, sel, cursor, bad) {
    const { s, ox, oy } = view, W = ctx.canvas.width, H = ctx.canvas.height;
    ctx.fillStyle = "#071018"; ctx.fillRect(0, 0, W, H);
    ctx.imageSmoothingEnabled = false;
    ctx.drawImage(ed.image, ox, oy, ed.width * s, ed.height * s);
    if (s >= 10) {
      ctx.strokeStyle = "rgba(0,0,0,0.18)"; ctx.lineWidth = 1; ctx.beginPath();
      for (let x = 0; x <= ed.width; x++) { ctx.moveTo(ox + x * s + 0.5, oy); ctx.lineTo(ox + x * s + 0.5, oy + ed.height * s); }
      for (let y = 0; y <= ed.height; y++) { ctx.moveTo(ox, oy + y * s + 0.5); ctx.lineTo(ox + ed.width * s, oy + y * s + 0.5); }
      ctx.stroke();
    }
    ctx.font = `${Math.max(10, Math.min(14, s * 1.2))}px Segoe UI, sans-serif`; ctx.textBaseline = "bottom";
    for (const r of rects(ed)) {
      const px = ox + r.x * s, py = oy + r.y * s;
      ctx.fillStyle = r.house ? "#e9e2d2" : "rgba(13,31,43,0.88)"; ctx.fillRect(px, py, r.w * s, r.h * s);
      ctx.fillStyle = "#f0a46c"; ctx.fillRect(px + Math.floor(r.w / 2) * s, py + r.h * s, s, Math.max(2, s / 3)); // the door
      if (bad.has(r.id)) { ctx.strokeStyle = "#f0a46c"; ctx.lineWidth = 2; ctx.strokeRect(px - 1, py - 1, r.w * s + 2, r.h * s + 2); }
      if (!r.house && s >= 3) { ctx.fillStyle = "#e9f6fb"; ctx.fillText(r.label, px, py - 2); }
    }
    const port = ed.places.port;
    if (port) drawPier(ctx, view, pierTiles(ed, ...port, ed.pier_dir), "#e9f6fb"); // where the pier will be
    const chosen = sel && rects(ed).find((r) => r.id === sel);
    if (chosen) {
      ctx.strokeStyle = "#5ec8e8"; ctx.lineWidth = 2;
      ctx.strokeRect(ox + chosen.x * s - 2, oy + chosen.y * s - 2, chosen.w * s + 4, chosen.h * s + 4);
      if (!chosen.house) { ctx.fillStyle = "#5ec8e8"; ctx.fillRect(ox + (chosen.x + chosen.w) * s - Math.max(6, s / 2), oy + (chosen.y + chosen.h) * s - Math.max(6, s / 2), Math.max(6, s / 2), Math.max(6, s / 2)); }
    }
    if (cursor?.ghost) { // where a new building would go: green if it can, red if not
      const g = cursor.ghost;
      ctx.fillStyle = g.ok ? "rgba(111,211,160,0.35)" : "rgba(240,100,80,0.35)"; ctx.fillRect(ox + g.x * s, oy + g.y * s, g.w * s, g.h * s);
      ctx.strokeStyle = g.ok ? "#6fd3a0" : "#f06450"; ctx.lineWidth = 2; ctx.strokeRect(ox + g.x * s, oy + g.y * s, g.w * s, g.h * s);
      if (g.pier) drawPier(ctx, view, pierTiles(ed, g.x, g.y, g.w, g.h, g.pier), "#6fd3a0"); // the Harbour's pier
    } else if (cursor) {
      ctx.strokeStyle = "rgba(255,255,255,0.7)"; ctx.lineWidth = 1; ctx.beginPath();
      ctx.arc(ox + (cursor.x + 0.5) * s, oy + (cursor.y + 0.5) * s, Math.max(2, (cursor.size / 2) * s), 0, Math.PI * 2); ctx.stroke();
    }
  }

  window.MapTools = { open, data, repaint, remember, undo, redo, paint, stroke, rects, hit, grip, place, addHome, addPlace, remove, canPlace, pierFor, pierTiles, resize, draw, words };
})();
