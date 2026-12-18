// What each place's structure is made of, for what grows on it (doc 35): the front faces a
// plant can climb ({a, b, z0, z1}: a wall from corner a to corner b, from height z0 to z1), the
// roof it can cover, the statue's figure, and whether it is a ruin. It follows buildings.js:
// a house's own walls and roof, the Hall's podium and colonnade, the Statue's plinth and
// figure, a ruin's broken walls. Keep the numbers here in step with the drawing there.
(() => {
"use strict";

// The two front faces of a box from z0 to z1.
function faces(x0, y0, x1, y1, z0, z1) {
  const c = [[x0, y0], [x1, y0], [x1, y1], [x0, y1]];
  return Buildings.frontWalls(c).map(([i, j]) => ({ a: c[i], b: c[j], z0, z1 }));
}

function statue(p, ruin) {
  const cx = p.x + p.w / 2, cy = p.y + p.h / 2, half = Math.min(p.w, p.h) / 2;
  if (ruin) {  // the old broken plinth (buildings.js)
    const walls = [...faces(cx - half + 0.2, cy - half + 0.2, cx + half - 0.2, cy + half - 0.2, 0, 4),
      ...faces(cx - half + 0.6, cy - half + 0.6, cx + half - 0.6, cy + half - 0.6, 4, 9)];
    return { walls, foot: 0, roof: null, ruin, centre: [cx, cy, 9], figure: null };
  }
  const walls = [...faces(cx - 0.75, cy - 0.55, cx + 0.75, cy + 0.55, 6.8, 10.8),  // model_civic.js
    ...faces(cx - 0.5, cy - 0.38, cx + 0.5, cy + 0.38, 10.8, 17.8)];
  return { walls, foot: 6, roof: null, ruin, centre: [cx, cy, 18.8], figure: { x: cx, y: cy, z: 18.8, h: 38 } };
}

function hall(p, st, ruin) {
  const [x0, y0, x1, y1] = [p.x + 0.05, p.y + 0.05, p.x + p.w - 0.05, p.y + p.h - 0.05];
  const top = 6 + st.h, columns = ruin ? 6 + (top - 9) * 0.3 : top;
  const walls = [...faces(x0 - 0.25, y0 - 0.25, x1 + 0.25, y1 + 0.25, 0, 3), ...faces(x0, y0, x1, y1, 3, 6),
    ...faces(x0, y0, x1, y1, 6, columns)];
  return { walls, foot: 0, roof: ruin ? null : { walls: faces(x0, y0, x1, y1, top, top), z: top, r: st.r }, ruin, centre: [(x0 + x1) / 2, (y0 + y1) / 2, 6] };
}

function of(p) {
  const st = Buildings.STYLE[p.kind] || Buildings.STYLE.home, ruin = Wear.rank(p) >= 4;
  if (st.statue) return statue(p, ruin);
  if (st.grand) return hall(p, st, ruin);
  let [x0, y0, x1, y1] = [p.x + 0.08, p.y + 0.08, p.x + p.w - 0.08, p.y + p.h - 0.08];
  if (st.tower && !ruin) [x0, y0, x1, y1] = [p.x + 0.9, p.y + 0.6, p.x + p.w - 0.9, p.y + p.h - 0.4];
  const top = 6 + (ruin ? st.h * (Wear.rank(p) >= 5 ? 0.45 : 0.75) * 0.6 : st.h);  // a ruin's walls are broken low
  return { walls: faces(x0, y0, x1, y1, 6, top), foot: 6, ruin, centre: [(x0 + x1) / 2, (y0 + y1) / 2, 6],
    roof: ruin || st.tower ? null : { walls: faces(x0, y0, x1, y1, top, top), z: top, r: st.r } };
}

window.Structure = { of };
})();
