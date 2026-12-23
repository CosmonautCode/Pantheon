// A pie (ring) chart for the Desk: one distinct colour per slice, the total in the middle, a
// tooltip that follows the mouse, and a legend that lights up its slice on hover.
"use strict";
(() => {
  const esc = (s) => Desk.esc(s);
  // Evenly spread hues, alternating light and dark, so neighbours never look alike. With the
  // colour-blind setting (comfort.js) the slices take its eight safe colours in turn.
  const safe = () => (window.Comfort?.read().colourSafe ? Comfort.SAFE : null);
  const colour = (i, n) => safe()?.[i % safe().length] ?? `hsl(${Math.round((i * 360) / Math.max(n, 1))}, ${i % 2 ? 62 : 72}%, ${i % 2 ? 42 : 55}%)`;

  function arc(cx, cy, r, inner, a0, a1) {
    const p = (a, rad) => [cx + rad * Math.sin(a), cy - rad * Math.cos(a)];
    const big = a1 - a0 > Math.PI ? 1 : 0;
    const [x0, y0] = p(a0, r), [x1, y1] = p(a1, r), [x2, y2] = p(a1, inner), [x3, y3] = p(a0, inner);
    return `M${x0},${y0} A${r},${r} 0 ${big} 1 ${x1},${y1} L${x2},${y2} A${inner},${inner} 0 ${big} 0 ${x3},${y3} Z`;
  }

  // items: [{label, value}]; opt.prefix for money.
  function pie(el, { title, items, prefix = "" }) {
    const rows = items.filter((r) => r.value > 0).sort((a, b) => b.value - a.value);
    const total = rows.reduce((s, r) => s + r.value, 0);
    const money = (v) => `${prefix}${Number(v).toLocaleString()}`;
    if (!total) { el.innerHTML = `<h3>${esc(title)}</h3><p class="muted">Nothing yet.</p>`; return; }
    const S = 240, C = S / 2, R = 112, IN = 66;
    let a = 0;
    const slices = rows.map((r, i) => {
      const span = (r.value / total) * Math.PI * 2;
      const d = rows.length === 1 ? arc(C, C, R, IN, 0, Math.PI * 2 - 0.0001) : arc(C, C, R, IN, a, a + span);
      a += span;
      return `<path data-i="${i}" d="${d}" fill="${colour(i, rows.length)}" stroke="#fff" stroke-width="1.5"/>`;
    }).join("");
    el.innerHTML = `<h3>${esc(title)}</h3><div class="pie-wrap"><div class="chart pie">
      <svg viewBox="0 0 ${S} ${S}">${slices}<text x="${C}" y="${C - 4}" text-anchor="middle" font-size="22" font-weight="700" fill="#16324a">${money(total)}</text>
        <text x="${C}" y="${C + 16}" text-anchor="middle" font-size="11" fill="#5f7d95">${rows.length} with cash</text></svg><div class="tt" hidden></div></div>
      <ul class="pie-legend">${rows.map((r, i) => `<li data-i="${i}"><i style="background:${colour(i, rows.length)}"></i><span>${esc(r.label)}</span><b>${money(r.value)}</b></li>`).join("")}</ul></div>`;
    const chart = el.querySelector(".pie"), tt = chart.querySelector(".tt");
    const light = (i, on) => {
      el.querySelectorAll(`[data-i="${i}"]`).forEach((n) => n.classList.toggle("on", on));
      el.querySelector(".pie svg").classList.toggle("focus", on);
    };
    const show = (i, ev) => {
      const r = rows[i];
      tt.innerHTML = `<b>${esc(r.label)}</b><br>${money(r.value)} <span class="muted">(${Math.round((100 * r.value) / total)}% of all cash)</span>`;
      tt.hidden = false;
      if (ev) {
        const box = chart.getBoundingClientRect();
        tt.style.left = `${ev.clientX - box.left + 12}px`;
        tt.style.top = `${ev.clientY - box.top + 12}px`;
      }
    };
    el.querySelectorAll("path[data-i], li[data-i]").forEach((n) => {
      const i = Number(n.dataset.i);
      n.onmouseenter = (ev) => { light(i, true); if (n.tagName === "path") show(i, ev); };
      n.onmousemove = (ev) => { if (n.tagName === "path") show(i, ev); };
      n.onmouseleave = () => { light(i, false); tt.hidden = true; };
    });
  }

  Charts.pie = pie;
})();
